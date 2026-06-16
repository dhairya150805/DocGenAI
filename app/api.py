"""
FastAPI Backend for DocGen AI — Simplified Repository Analyzer
"""

import os
os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "0"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import sys
import shutil
import tempfile
import zipfile
import re
import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional
import logging

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import get_settings, resolve_api_key, validate_api_key
from models.schemas import DocumentationLevel
from backend.ingestion import LocalFolderIngester, GitHubIngester
from backend.chunking import CodeChunker
from backend.embeddings import EmbeddingGenerator
from backend.vector_store import FAISSVectorStore
from backend.retrieval import RAGRetriever
from backend.generation import DocumentationGenerator
from backend.tech_stack import extract_tech_stack
from backend.evaluation import evaluate_text
from backend.code_analysis import analyze_improvements, detect_missing_documentation
from backend.entity_analyzer import analyze_entities, build_er_analysis_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="DocGen AI", version="3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory project state ─────────────────────────────────────────────────
_state = {
    "metadata": None,
    "chunks": [],
    "vector_store": None,
    "embedder": None,
    "github_ingester": None,
    "temp_dir": None,
}

_GITHUB_RE = re.compile(r"^https?://github\.com/[\w.\-]+/[\w.\-]+(/.*)?$", re.IGNORECASE)


def _cleanup():
    if _state.get("github_ingester"):
        try:
            _state["github_ingester"].cleanup()
        except Exception:
            pass
    if _state.get("temp_dir") and Path(_state["temp_dir"]).exists():
        shutil.rmtree(_state["temp_dir"], ignore_errors=True)


def _reset():
    _cleanup()
    _state.update({
        "metadata": None,
        "chunks": [],
        "vector_store": None,
        "embedder": None,
        "github_ingester": None,
        "temp_dir": None,
    })


# ── Request / Response schemas ───────────────────────────────────────────────
class ProcessRequest(BaseModel):
    github_url: Optional[str] = None
    local_path: Optional[str] = None
    doc_level: str = "Developer"
    llm_provider: str = "ollama"
    groq_model: Optional[str] = None
    ollama_url: Optional[str] = None
    ollama_model: Optional[str] = None
    gemini_model: Optional[str] = None


class GenerateRequest(BaseModel):
    doc_level: str = "Developer"
    llm_provider: str = "ollama"
    api_key: Optional[str] = None
    groq_model: Optional[str] = None
    ollama_url: Optional[str] = None
    ollama_model: Optional[str] = None
    gemini_model: Optional[str] = None


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/provider-info")
def provider_info():
    settings = get_settings()
    return {
        "groq_key_set": bool(settings.groq_api_key or os.environ.get("GROQ_API_KEY")),
        "gemini_key_set": bool(settings.gemini_api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")),
        "default_ollama_model": settings.ollama_model,
        "default_ollama_url": settings.ollama_base_url,
    }


@app.get("/api/status")
def get_status():
    meta = _state["metadata"]
    if not meta:
        return {"processed": False}
    return {
        "processed": True,
        "project_name": meta.name,
        "total_files": meta.total_files,
        "total_lines": meta.total_lines,
        "languages": dict(meta.languages),
        "language_lines": dict(meta.language_lines),
        "chunks_count": len(_state["chunks"]),
        "module_names": [
            {"name": f.path, "type": "file", "language": f.language, "lines": f.line_count}
            for f in meta.files
        ],
        "file_stats": [
            {"path": f.path, "language": f.language, "lines": f.line_count}
            for f in meta.files
        ],
        "tech_stack": extract_tech_stack(meta.root_path, meta.files, meta.languages),
    }


async def _run_pipeline(metadata):
    """Core pipeline: chunk -> embed -> vector-store. Runs CPU-heavy work off the event loop."""
    import time
    _state["metadata"] = metadata
    loop = asyncio.get_event_loop()

    t0 = time.time()
    chunker = CodeChunker()
    chunks = await loop.run_in_executor(None, chunker.chunk_files, metadata.files)
    _state["chunks"] = chunks
    logger.info(f"Chunking done: {len(chunks)} chunks in {time.time()-t0:.1f}s")

    t1 = time.time()
    embedder = EmbeddingGenerator()

    def _embed():
        return embedder.embed_chunks(chunks, batch_size=64)

    embedded = await loop.run_in_executor(None, _embed)
    _state["embedder"] = embedder
    logger.info(f"Embedding done: {len(embedded)} chunks in {time.time()-t1:.1f}s")

    t2 = time.time()
    vs = FAISSVectorStore(dimension=embedder.embedding_dim)
    vs.add_chunks(embedded)
    vs.save("project_index")
    _state["vector_store"] = vs
    logger.info(f"FAISS indexing done in {time.time()-t2:.1f}s")

    tech_stack = extract_tech_stack(metadata.root_path, metadata.files, metadata.languages)
    logger.info(f"Total pipeline: {time.time()-t0:.1f}s")

    return {
        "success": True,
        "project_name": metadata.name,
        "total_files": metadata.total_files,
        "total_lines": metadata.total_lines,
        "languages": metadata.languages,
        "language_lines": metadata.language_lines,
        "chunks_count": len(chunks),
        "module_names": [
            {"name": f.path, "type": "file", "language": f.language, "lines": f.line_count}
            for f in metadata.files
        ],
        "file_stats": [
            {"path": f.path, "language": f.language, "lines": f.line_count}
            for f in metadata.files
        ],
        "tech_stack": tech_stack,
    }


@app.post("/api/process")
async def process_project(req: ProcessRequest):
    _reset()

    if req.github_url:
        url = req.github_url.strip()
        if not _GITHUB_RE.match(url):
            raise HTTPException(400, "Invalid GitHub URL format.")
        try:
            ingester = GitHubIngester(url)
            metadata = ingester.ingest()
            _state["github_ingester"] = ingester
        except ImportError:
            raise HTTPException(400, "GitPython is required. Install with: pip install GitPython")
        except Exception as e:
            raise HTTPException(400, f"Failed to clone repository: {e}")
    elif req.local_path:
        p = Path(req.local_path)
        if not p.is_dir():
            raise HTTPException(400, f"Directory not found: {req.local_path}")
        try:
            metadata = LocalFolderIngester(str(p)).ingest()
        except Exception as e:
            raise HTTPException(400, f"Ingestion failed: {e}")
    else:
        raise HTTPException(400, "Provide github_url or local_path.")

    return await _run_pipeline(metadata)


@app.post("/api/upload-zip")
async def upload_zip(
    file: UploadFile = File(...),
    doc_level: str = Form("Developer"),
    llm_provider: str = Form("ollama"),
    groq_model: Optional[str] = Form(None),
    ollama_url: Optional[str] = Form(None),
    ollama_model: Optional[str] = Form(None),
    gemini_model: Optional[str] = Form(None),
):
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(400, "Please upload a .zip file.")

    _reset()
    tmp = tempfile.mkdtemp(prefix="docgen_zip_")
    _state["temp_dir"] = tmp

    zip_path = Path(tmp) / "upload.zip"
    content = await file.read()
    if len(content) > 100 * 1024 * 1024:
        shutil.rmtree(tmp, ignore_errors=True)
        raise HTTPException(400, "File too large. Max 100 MB.")

    with open(zip_path, "wb") as f:
        f.write(content)

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for name in zf.namelist():
                if ".." in name or name.startswith("/"):
                    shutil.rmtree(tmp, ignore_errors=True)
                    raise HTTPException(400, "Invalid paths in ZIP file.")
            zf.extractall(tmp)
    except zipfile.BadZipFile:
        shutil.rmtree(tmp, ignore_errors=True)
        raise HTTPException(400, "Invalid ZIP file.")

    zip_path.unlink()
    dirs = [d for d in Path(tmp).iterdir() if d.is_dir() and not d.name.startswith(("__", "."))]
    project_root = str(dirs[0]) if len(dirs) == 1 else tmp

    try:
        metadata = LocalFolderIngester(project_root).ingest()
    except Exception as e:
        raise HTTPException(400, f"Ingestion failed: {e}")

    return await _run_pipeline(metadata)


_UPLOAD_EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".ipynb"}


@app.post("/api/upload-file")
async def upload_file(
    file: UploadFile = File(...),
    doc_level: str = Form("Developer"),
    llm_provider: str = Form("ollama"),
    groq_model: Optional[str] = Form(None),
    ollama_url: Optional[str] = Form(None),
    ollama_model: Optional[str] = Form(None),
    gemini_model: Optional[str] = Form(None),
):
    if not file.filename:
        raise HTTPException(400, "No file provided.")

    ext = Path(file.filename).suffix.lower()
    if ext not in _UPLOAD_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type '{ext}'.")

    _reset()
    tmp = tempfile.mkdtemp(prefix="docgen_file_")
    _state["temp_dir"] = tmp

    dest = Path(tmp) / file.filename
    raw = await file.read()
    if len(raw) > 50 * 1024 * 1024:
        shutil.rmtree(tmp, ignore_errors=True)
        raise HTTPException(400, "File too large. Max 50 MB.")
    dest.write_bytes(raw)

    try:
        metadata = LocalFolderIngester(tmp).ingest()
    except Exception as e:
        raise HTTPException(400, f"Ingestion failed: {e}")

    return await _run_pipeline(metadata)


@app.post("/api/generate")
async def generate_readme(req: GenerateRequest):
    """Generate README using RAG pipeline."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    generator = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
    level = DocumentationLevel(req.doc_level)

    try:
        project_info = {
            "name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
            "dependencies": _extract_deps(meta),
        }

        result = retriever.retrieve_multi_query([
            "project overview main functionality purpose",
            "installation setup requirements dependencies configuration",
            "usage examples API endpoints entry points",
            "architecture structure modules components",
        ], top_k_per_query=4)

        response = generator.generate_readme(result.context, project_info, level)

        return {"success": True, "content": response.content}

    except Exception as e:
        logger.error(f"Generation failed: {e}", exc_info=True)
        raise HTTPException(500, f"Generation failed: {e}")


@app.post("/api/generate-tech-stack")
async def generate_tech_stack(req: GenerateRequest):
    """Generate tech stack documentation using LLM."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    generator = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
    level = DocumentationLevel(req.doc_level)

    try:
        project_info = {
            "name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
            "dependencies": _extract_deps(meta),
        }

        result = retriever.retrieve_multi_query([
            "imports dependencies libraries frameworks",
            "configuration settings environment setup",
            "database vector store model AI ML",
        ], top_k_per_query=4)

        response = generator.generate_tech_stack(result.context, project_info, level)

        return {"success": True, "content": response.content}

    except Exception as e:
        logger.error(f"Tech stack generation failed: {e}", exc_info=True)
        raise HTTPException(500, f"Tech stack generation failed: {e}")


@app.post("/api/generate-dfd")
async def generate_dfd(req: GenerateRequest):
    """Generate DFD Level 0, 1, 2 diagrams using LLM."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    generator = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)

    try:
        project_info = {
            "name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
            "dependencies": _extract_deps(meta),
        }

        # Build structured repository analysis for richer DFD prompts
        dfd_analysis = DocumentationGenerator.build_dfd_analysis(meta)

        # Broader retrieval queries for comprehensive code context
        result = retriever.retrieve_multi_query([
            "API routes endpoints request response handling FastAPI frontend backend interaction",
            "data processing pipeline ingestion chunking embedding generation vector store FAISS",
            "architecture structure imports entry points configuration LLM provider model Ollama Groq Gemini",
            "file parsing AST code analysis retrieval RAG pipeline README DFD documentation",
        ], top_k_per_query=4)

        dfd_results = generator.generate_dfd(result.context, project_info, dfd_analysis=dfd_analysis)

        return {"success": True, **dfd_results}

    except Exception as e:
        logger.error(f"DFD generation failed: {e}", exc_info=True)
        raise HTTPException(500, f"DFD generation failed: {e}")


@app.post("/api/generate-architecture")
async def generate_architecture(req: GenerateRequest):
    """Generate Architecture Diagram using LLM."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    generator = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)

    try:
        project_info = {
            "name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
            "dependencies": _extract_deps(meta),
        }

        dfd_analysis = DocumentationGenerator.build_dfd_analysis(meta)

        result = retriever.retrieve_multi_query([
            "architecture structure imports entry points configuration setup",
            "API routes endpoints request response handling",
            "frontend backend interaction components data flow",
            "database storage vector store cache operations",
            "LLM provider model generation pipeline",
        ], top_k_per_query=3)

        arch_results = generator.generate_architecture_diagram(result.context, project_info, dfd_analysis=dfd_analysis)

        return {"success": True, **arch_results}

    except Exception as e:
        logger.error(f"Architecture diagram generation failed: {e}", exc_info=True)
        raise HTTPException(500, f"Architecture diagram generation failed: {e}")


@app.post("/api/generate-structure")
async def generate_structure(req: GenerateRequest):
    """Generate Structure Diagram using LLM."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    generator = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)

    try:
        project_info = {
            "name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
            "dependencies": _extract_deps(meta),
        }

        dfd_analysis = DocumentationGenerator.build_dfd_analysis(meta)

        result = retriever.retrieve_multi_query([
            "project structure folders directories modules organization",
            "imports dependencies between files modules",
            "configuration setup entry points main files",
            "frontend components pages source files",
            "backend services handlers processing modules",
        ], top_k_per_query=3)

        struct_results = generator.generate_structure_diagram(result.context, project_info, dfd_analysis=dfd_analysis)

        return {"success": True, **struct_results}

    except Exception as e:
        logger.error(f"Structure diagram generation failed: {e}", exc_info=True)
        raise HTTPException(500, f"Structure diagram generation failed: {e}")


@app.post("/api/generate-er-diagram")
async def generate_er_diagram(req: GenerateRequest):
    """Generate ER Diagram using entity analysis + LLM."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    generator = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)

    try:
        project_info = {
            "name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
            "dependencies": _extract_deps(meta),
        }

        # Run entity/schema analysis on the repository
        entity_analysis = analyze_entities(meta, _state["chunks"])
        er_analysis_text = build_er_analysis_text(entity_analysis)

        # RAG retrieval focused on data models, schemas, database code
        result = retriever.retrieve_multi_query([
            "database model schema entity class table ORM SQLAlchemy Django",
            "Pydantic BaseModel dataclass data structure fields attributes",
            "foreign key relationship one-to-many many-to-many migration",
            "CREATE TABLE column type primary key index constraint",
            "schema definition Prisma Mongoose Sequelize TypeORM",
            "data store storage serialization persistence cache",
        ], top_k_per_query=3)

        er_results = generator.generate_er_diagram(result.context, project_info, er_analysis=er_analysis_text)

        return {"success": True, **er_results}

    except Exception as e:
        logger.error(f"ER diagram generation failed: {e}", exc_info=True)
        raise HTTPException(500, f"ER diagram generation failed: {e}")


@app.post("/api/generate-all")
async def generate_all(req: GenerateRequest):
    """Generate all documentation — parallel for Ollama/Gemini, paced for Groq."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    level = DocumentationLevel(req.doc_level)
    is_groq = req.llm_provider == "groq"

    project_info = {
        "name": meta.name,
        "total_files": meta.total_files,
        "total_lines": meta.total_lines,
        "languages": meta.languages,
        "dependencies": _extract_deps(meta),
    }

    results = {}
    import time

    # ── Pre-compute all retrieval contexts & analyses (fast, no LLM) ────
    t_start = time.time()

    dfd_analysis = DocumentationGenerator.build_dfd_analysis(meta)
    entity_analysis = analyze_entities(meta, _state["chunks"])
    er_analysis_text = build_er_analysis_text(entity_analysis)

    ctx_readme = retriever.retrieve_multi_query([
        "project overview main functionality purpose",
        "installation setup requirements dependencies configuration",
        "usage examples API endpoints entry points",
    ], top_k_per_query=3)
    ctx_tech = retriever.retrieve_multi_query([
        "imports dependencies libraries frameworks",
        "configuration settings environment setup",
    ], top_k_per_query=3)
    ctx_dfd = retriever.retrieve_multi_query([
        "API routes endpoints request response handling",
        "data processing pipeline ingestion chunking embedding generation",
        "architecture structure imports entry points configuration",
    ], top_k_per_query=3)
    ctx_arch = retriever.retrieve_multi_query([
        "architecture structure imports entry points configuration",
        "frontend backend interaction components data flow",
        "database storage vector store cache operations",
    ], top_k_per_query=3)
    ctx_struct = retriever.retrieve_multi_query([
        "project structure folders directories modules organization",
        "imports dependencies between files modules",
        "configuration setup entry points main files",
    ], top_k_per_query=3)
    ctx_er = retriever.retrieve_multi_query([
        "database model schema entity class table ORM",
        "Pydantic BaseModel dataclass data structure fields",
        "data store storage serialization persistence cache",
    ], top_k_per_query=3)

    logger.info(f"Generate-all: retrieval done in {time.time()-t_start:.1f}s")

    # ── Non-LLM analysis (run immediately) ──────────────────────────────
    try:
        results["improvements"] = analyze_improvements(meta, _state["chunks"])
        logger.info("Generate-all: Improvements done")
    except Exception as e:
        logger.error(f"Generate-all Improvements failed: {e}")
        results["improvements"] = None

    try:
        results["missing_docs"] = detect_missing_documentation(meta)
        logger.info("Generate-all: Missing Docs done")
    except Exception as e:
        logger.error(f"Generate-all Missing Docs failed: {e}")
        results["missing_docs"] = None

    # ── LLM generation tasks ────────────────────────────────────────────
    def _gen_readme():
        gen = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
        r = gen.generate_readme(ctx_readme.context, project_info, level)
        return r.content

    def _gen_tech():
        gen = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
        r = gen.generate_tech_stack(ctx_tech.context, project_info, level)
        return r.content

    def _gen_dfd():
        gen = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
        return gen.generate_dfd(ctx_dfd.context, project_info, dfd_analysis=dfd_analysis)

    def _gen_arch():
        gen = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
        return gen.generate_architecture_diagram(ctx_arch.context, project_info, dfd_analysis=dfd_analysis)

    def _gen_struct():
        gen = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
        return gen.generate_structure_diagram(ctx_struct.context, project_info, dfd_analysis=dfd_analysis)

    def _gen_er():
        gen = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)
        return gen.generate_er_diagram(ctx_er.context, project_info, er_analysis=er_analysis_text)

    loop = asyncio.get_event_loop()

    if is_groq:
        # Groq: sequential with minimal sleep to respect rate limits
        tasks = [
            ("readme", _gen_readme),
            ("tech_stack", _gen_tech),
            ("dfd", _gen_dfd),
            ("architecture", _gen_arch),
            ("structure", _gen_struct),
            ("er_diagram", _gen_er),
        ]
        for key, fn in tasks:
            try:
                results[key] = await loop.run_in_executor(None, fn)
                logger.info(f"Generate-all: {key} done")
            except Exception as e:
                logger.error(f"Generate-all {key} failed: {e}")
                results[key] = None
            await asyncio.sleep(2)  # minimal pause for Groq rate limits
    else:
        # Ollama / Gemini: run all LLM calls in parallel
        tasks = {
            "readme": _gen_readme,
            "tech_stack": _gen_tech,
            "dfd": _gen_dfd,
            "architecture": _gen_arch,
            "structure": _gen_struct,
            "er_diagram": _gen_er,
        }
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {key: loop.run_in_executor(pool, fn) for key, fn in tasks.items()}
            for key, fut in futures.items():
                try:
                    results[key] = await fut
                    logger.info(f"Generate-all: {key} done")
                except Exception as e:
                    logger.error(f"Generate-all {key} failed: {e}")
                    results[key] = None

    logger.info(f"Generate-all: total {time.time()-t_start:.1f}s")
    return {"success": True, **results}


@app.post("/api/reset")
def reset_project():
    _reset()
    return {"success": True}


# ── Chatbot endpoint ─────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    question: str
    llm_provider: str = "ollama"
    api_key: Optional[str] = None
    groq_model: Optional[str] = None
    ollama_url: Optional[str] = None
    ollama_model: Optional[str] = None
    gemini_model: Optional[str] = None


@app.post("/api/chat")
async def chat_with_repo(req: ChatRequest):
    """RAG-based repository Q&A chatbot."""
    if not _state["vector_store"]:
        raise HTTPException(400, "No project processed yet. Please upload or process a repository first.")

    question = (req.question or "").strip()
    if not question:
        raise HTTPException(400, "Question cannot be empty.")
    if len(question) > 2000:
        raise HTTPException(400, "Question is too long. Please keep it under 2000 characters.")

    resolved_key = resolve_api_key(req.llm_provider, req.api_key)
    ok, msg = validate_api_key(req.llm_provider, resolved_key)
    if not ok:
        raise HTTPException(400, msg)

    meta = _state["metadata"]
    embedder = _state["embedder"] or EmbeddingGenerator()
    retriever = RAGRetriever(_state["vector_store"], embedder)

    provider_kwargs = {"api_key": resolved_key}
    if req.llm_provider == "groq" and req.groq_model:
        provider_kwargs["model"] = req.groq_model
    if req.llm_provider == "ollama":
        if req.ollama_url:
            provider_kwargs["base_url"] = req.ollama_url
        if req.ollama_model:
            provider_kwargs["model"] = req.ollama_model
    if req.llm_provider == "gemini" and req.gemini_model:
        provider_kwargs["model"] = req.gemini_model

    generator = DocumentationGenerator(provider=req.llm_provider, **provider_kwargs)

    try:
        project_info = {
            "name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
        }

        result = retriever.retrieve_multi_query([
            question,
            question.split("?")[0] if "?" in question else question,
        ], top_k_per_query=5)

        answer = generator.generate_chat_answer(question, result.context, project_info)

        sources = []
        seen = set()
        for chunk in result.chunks:
            fp = chunk.file_path
            if fp and fp not in seen:
                seen.add(fp)
                sources.append(fp)

        return {"success": True, "answer": answer.strip(), "sources": sources[:8]}

    except Exception as e:
        logger.error(f"Chat failed: {e}", exc_info=True)
        raise HTTPException(500, f"Chat failed: {e}")


@app.get("/api/improvement-suggestions")
def get_improvement_suggestions():
    """Analyze codebase and return practical improvement suggestions."""
    if not _state["metadata"]:
        raise HTTPException(400, "No project processed yet.")
    try:
        suggestions = analyze_improvements(_state["metadata"], _state["chunks"])
        return {"success": True, "improvement_suggestions": suggestions}
    except Exception as e:
        logger.error(f"Improvement analysis failed: {e}", exc_info=True)
        raise HTTPException(500, f"Improvement analysis failed: {e}")


@app.get("/api/missing-documentation")
def get_missing_documentation():
    """Detect missing documentation in the codebase."""
    if not _state["metadata"]:
        raise HTTPException(400, "No project processed yet.")
    try:
        missing = detect_missing_documentation(_state["metadata"])
        return {"success": True, "missing_documentation": missing}
    except Exception as e:
        logger.error(f"Missing docs detection failed: {e}", exc_info=True)
        raise HTTPException(500, f"Missing docs detection failed: {e}")


class EvaluateRequest(BaseModel):
    generated_text: str
    reference_text: str


@app.post("/api/evaluate-text")
async def evaluate_text_endpoint(req: EvaluateRequest):
    """Evaluate generated text against reference using BLEU and ROUGE."""
    gen = (req.generated_text or "").strip()
    ref = (req.reference_text or "").strip()

    if not gen:
        raise HTTPException(400, "generated_text cannot be empty.")
    if not ref:
        raise HTTPException(400, "reference_text cannot be empty.")

    try:
        scores = evaluate_text(gen, ref)
        return {"success": True, "evaluation": scores}
    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=True)
        raise HTTPException(500, f"Evaluation failed: {e}")


def _extract_deps(meta) -> dict:
    deps = {}
    root = Path(meta.root_path)
    dep_files = {
        "requirements.txt": "Python (pip)",
        "pyproject.toml": "Python (pyproject)",
        "package.json": "Node.js (npm)",
        "Cargo.toml": "Rust (cargo)",
        "go.mod": "Go (modules)",
        "Gemfile": "Ruby (bundler)",
        "composer.json": "PHP (composer)",
        "pom.xml": "Java (Maven)",
        "build.gradle": "Java (Gradle)",
    }
    for fname, label in dep_files.items():
        p = root / fname
        if p.exists():
            try:
                deps[label] = p.read_text(errors="ignore")[:500]
            except Exception:
                deps[label] = "(found)"
    return deps


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.api:app", host="0.0.0.0", port=8000, reload=True)
