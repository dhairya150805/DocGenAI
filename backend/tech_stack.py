"""Tech stack extraction from project metadata and files."""

import json
import re
from pathlib import Path
from typing import Dict, List, Any


def extract_tech_stack(root_path: str, files: list, languages: Dict[str, int]) -> Dict[str, Any]:
    """
    Extract tech stack from dependency files, imports, and config files.
    Returns a dict with categories mapping to lists of technology names.
    """
    root = Path(root_path)
    stack: Dict[str, List[str]] = {
        "languages": [],
        "frameworks": [],
        "libraries": [],
        "tools": [],
        "ai_ml": [],
    }

    # Languages
    for lang, count in languages.items():
        stack["languages"].append(f"{lang} ({count} files)")

    # Collect all imports from files
    all_imports = set()
    for f in files:
        for imp in getattr(f, "imports", []):
            all_imports.add(imp.split(".")[0].strip())

    # Parse requirements.txt
    req_path = root / "requirements.txt"
    if req_path.exists():
        try:
            for line in req_path.read_text(errors="ignore").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    pkg = re.split(r"[>=<!\[\]]", line)[0].strip()
                    if pkg:
                        _classify_package(pkg, stack)
        except Exception:
            pass

    # Parse package.json
    pkg_path = root / "package.json"
    if pkg_path.exists():
        try:
            data = json.loads(pkg_path.read_text(errors="ignore"))
            for section in ("dependencies", "devDependencies"):
                for pkg in data.get(section, {}):
                    _classify_package(pkg, stack)
        except Exception:
            pass

    # Parse pyproject.toml (basic)
    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        try:
            content = pyproject.read_text(errors="ignore")
            for match in re.findall(r'"([a-zA-Z0-9_-]+)', content):
                _classify_package(match, stack)
        except Exception:
            pass

    # Classify imports
    for imp in all_imports:
        _classify_package(imp, stack)

    # Deduplicate all lists
    for key in stack:
        stack[key] = sorted(set(stack[key]))

    return stack


# Known package classifications
_FRAMEWORKS = {
    "fastapi", "flask", "django", "express", "next", "react", "vue", "angular",
    "svelte", "starlette", "tornado", "sanic", "spring", "vite", "nuxt",
}
_AI_ML = {
    "torch", "pytorch", "tensorflow", "keras", "transformers", "sentence-transformers",
    "sentence_transformers", "langchain", "openai", "ollama", "faiss", "faiss-cpu",
    "faiss-gpu", "scikit-learn", "sklearn", "numpy", "pandas", "scipy",
    "huggingface-hub", "huggingface_hub", "google-genai", "google-generativeai",
    "groq", "chromadb", "pinecone",
}
_TOOLS = {
    "uvicorn", "gunicorn", "pytest", "eslint", "prettier", "webpack", "vite",
    "docker", "nginx", "redis", "celery", "pydantic", "pydantic-settings",
    "axios", "tailwindcss", "@tailwindcss/vite", "mermaid",
}


def _classify_package(name: str, stack: Dict[str, List[str]]):
    low = name.lower().replace("-", "_")
    if low in {n.replace("-", "_") for n in _FRAMEWORKS}:
        stack["frameworks"].append(name)
    elif low in {n.replace("-", "_") for n in _AI_ML}:
        stack["ai_ml"].append(name)
    elif low in {n.replace("-", "_") for n in _TOOLS}:
        stack["tools"].append(name)
    elif low not in {"sys", "os", "re", "json", "pathlib", "typing", "datetime", "abc", "enum", "logging", "hashlib", "shutil", "tempfile", "dataclasses", "collections", "math", "io", "csv"}:
        stack["libraries"].append(name)
