# DocGen AI — Complete Viva Presentation Explanation

---

# 📌 1. Project Overview

**DocGen AI** is an AI-powered repository documentation generator and code analyzer. It takes any software repository — uploaded as a GitHub URL, ZIP file, local folder, or single file — and automatically generates comprehensive documentation, visual diagrams, code quality reports, and evaluation metrics.

### What it does:
- Accepts a codebase as input through multiple methods (GitHub URL, ZIP upload, local path)
- Analyzes the entire codebase — parses files, detects languages, extracts functions, classes, and imports
- Generates professional documentation including README, tech stack analysis, DFD diagrams (Level 0, 1, 2), architecture diagrams, structure diagrams, and ER diagrams
- Provides code quality insights like improvement suggestions and missing documentation detection
- Evaluates the quality of its own generated documentation using BLEU and ROUGE scores

### What problem it solves:
In real-world software development, documentation is often the most neglected part. Developers spend weeks writing code but rarely document it properly. When new team members join, they struggle to understand the codebase. DocGen AI automates this entire process using AI — saving time, reducing manual effort, and ensuring documentation stays up to date.

### Why it is important:
- Over 60% of developer time is spent understanding code, not writing it
- Poorly documented projects lead to higher onboarding costs and more bugs
- Manual documentation becomes outdated as code evolves
- This project demonstrates a practical application of RAG (Retrieval-Augmented Generation) in software engineering

---

# 🎯 2. Problem Statement

### The problems we address:

1. **Manual documentation is time-consuming** — Writing README files, architecture descriptions, and tech stack summaries takes hours. Developers often skip it due to time pressure.

2. **Documentation becomes outdated quickly** — As code evolves, the documentation does not update automatically. Within weeks, the README no longer reflects the actual project.

3. **Difficulty understanding large codebases** — When a repository has 50+ files, new developers cannot easily understand the project structure, data flow, or module relationships. There is no quick way to get a high-level overview.

4. **No visual representation** — Most repositories lack Data Flow Diagrams, Architecture Diagrams, or ER Diagrams. Creating these manually requires deep expertise and significant effort.

5. **Missing code quality feedback** — Developers often do not know where their code has missing docstrings, overly complex functions, or potential security issues.

### How DocGen AI solves these:
- **Automated README generation** — Just upload the repo and get a complete README
- **Visual diagram generation** — DFD, Architecture, Structure, and ER diagrams auto-generated as Mermaid code
- **Code quality analysis** — Improvement suggestions and missing documentation detection happen instantly
- **Always based on actual code** — Uses RAG to ensure outputs are grounded in the real codebase, not hallucinated

---

# 🧠 3. Core Idea of the Project

The core idea is simple but powerful:

> **Take any code repository → Analyze it deeply → Use AI to generate accurate documentation and diagrams — all automatically.**

DocGen AI is three things in one:

1. **An AI-powered documentation generator** — It reads your code and writes professional README files, tech stack documentation, and structured explanations using a Large Language Model (LLM).

2. **A repository analyzer** — It parses every file, detects programming languages, counts lines of code, extracts functions/classes/imports, identifies frameworks and libraries, and builds a complete picture of the project.

3. **An intelligent code understanding assistant** — Using the RAG (Retrieval-Augmented Generation) architecture, it retrieves the most relevant code snippets and provides context-aware responses. This means the AI does not just guess — it bases every output on actual code from the repository.

The key innovation is combining **code analysis + vector embeddings + LLM generation** in a single pipeline that gives developers instant, accurate documentation for any repository.

---

# ⚙️ 4. Technologies Used

## Frontend
| Technology | Purpose |
|-----------|---------|
| **React 19** | UI framework for building the single-page application |
| **Vite 8** | Build tool and dev server — extremely fast hot module replacement |
| **Tailwind CSS 4** | Utility-first CSS framework for responsive, modern styling |
| **Axios** | HTTP client for communicating with the FastAPI backend |
| **Mermaid.js** | Renders DFD, Architecture, Structure, and ER diagrams from Mermaid code |
| **React Markdown** | Renders generated README content with proper Markdown formatting |
| **Lucide React** | Icon library for UI elements |

## Backend
| Technology | Purpose |
|-----------|---------|
| **FastAPI** | High-performance Python web framework for REST API endpoints |
| **Uvicorn** | ASGI server that runs FastAPI with auto-reload during development |
| **Pydantic** | Data validation and settings management (request/response schemas) |
| **Python Multipart** | Handles file uploads (ZIP and single file) |
| **python-dotenv** | Loads environment variables from `.env` file |

## AI / LLM Layer
| Technology | Purpose |
|-----------|---------|
| **Ollama + LLaMA 3.1** | Primary LLM — runs locally, no API key needed. Used for README, diagrams, tech stack generation |
| **Groq API** | Cloud LLM alternative — uses LLaMA 3.3-70B-Versatile with auto-fallback to LLaMA 3.1-8B-Instant on rate limit |
| **Google Gemini** | Cloud LLM alternative — uses Gemini 2.5 Flash via `google-genai` SDK |

## Embeddings & Vector Store
| Technology | Purpose |
|-----------|---------|
| **Sentence Transformers** | Generates 384-dimensional dense vector embeddings using the `all-MiniLM-L6-v2` model |
| **FAISS (Facebook AI Similarity Search)** | Efficient vector similarity search — stores and retrieves code chunk embeddings. Supports flat, IVF, and HNSW index types |

## Code Analysis
| Technology | Purpose |
|-----------|---------|
| **Python `ast` module** | Parses Python source code into Abstract Syntax Trees for accurate function/class/import extraction |
| **Regex-based parsers** | Extracts functions, classes, and imports from JavaScript, TypeScript, and Java files |
| **GitPython** | Clones GitHub repositories (shallow clone, depth=1) for analysis |

## Evaluation
| Technology | Purpose |
|-----------|---------|
| **Custom BLEU implementation** | Computes BLEU score (1-gram to 4-gram precision with brevity penalty) |
| **Custom ROUGE implementation** | Computes ROUGE-1, ROUGE-2 (n-gram overlap) and ROUGE-L (longest common subsequence) |

---

# 🔥 5. RAG Architecture (VERY IMPORTANT)

## What is RAG?

**RAG stands for Retrieval-Augmented Generation.** It is a technique that combines the power of information retrieval with the language generation ability of Large Language Models (LLMs).

**In simple words:** Instead of sending the entire codebase to the LLM (which would exceed token limits and cause errors), we first retrieve only the most relevant code snippets, and then send those relevant pieces as context to the LLM. This way, the LLM generates documentation that is **grounded in actual code**, not hallucinated.

## Why RAG is used in this project:

1. **Token limits** — LLMs like LLaMA 3.1 have context window limits. A repository might have 100,000+ lines of code. We cannot send all of that to the model.
2. **Relevance** — When generating a README, we need code about project structure and features. When generating a DFD, we need code about data flow and API routes. RAG lets us retrieve the right context for each task.
3. **Accuracy** — By providing the actual relevant code to the LLM, we drastically reduce hallucination. The model generates documentation based on real code, not imagination.
4. **Efficiency** — Instead of processing everything, we only process what matters, making the system faster and cheaper.

## How RAG is Implemented in THIS Project:

### Step 1: Repository Ingestion (`backend/ingestion.py`)
The user provides a codebase via GitHub URL, ZIP upload, or local path. The `LocalFolderIngester` walks through the directory, identifies all supported files (`.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.java`, `.ipynb`), and skips irrelevant directories like `node_modules`, `__pycache__`, `.git`.

For each file, it extracts:
- Language (detected from file extension)
- Line count (non-empty lines only)
- Functions (using Python AST for `.py` files, regex for JS/Java)
- Classes (same approach)
- Imports (same approach)
- File hash (MD5 — used for change detection)

The output is a `ProjectMetadata` object containing all `FileInfo` objects.

### Step 2: File Parsing (`utils/parsers.py`)
Language-specific parsers extract structural information:
- **PythonParser** uses the `ast` module for accurate parsing of functions (with arguments, decorators, async flags), classes (with base classes and methods), and imports
- **JavaScriptParser** uses regex patterns to extract regular functions, arrow functions, async functions, and classes
- **JavaParser** uses regex patterns for methods (with return types), classes (with extends/implements), and imports

### Step 3: Code Chunking (`backend/chunking.py`)
The source files are split into smaller, semantically meaningful chunks. This is critical because we need chunks that are small enough for embeddings but meaningful enough to preserve code context.

**For Python files:** The chunker uses AST to extract module docstrings, import blocks, individual functions (with their decorators, arguments, and body), and classes (with their methods) as separate chunks. Each chunk includes metadata like arguments, decorators, and async status.

**For JavaScript files:** Regex-based extraction of import blocks, function declarations, arrow functions, and class definitions. Uses brace-matching to determine scope boundaries.

**For other languages:** A sliding-window approach with configurable overlap (800 characters max chunk size, 80 characters overlap) ensures no context is lost between chunks.

**Configuration:** `max_chunk_size=800`, `chunk_overlap=80`, `min_chunk_size=40`

### Step 4: Embedding Generation (`backend/embeddings.py`)
Each code chunk is converted into a 384-dimensional dense vector using the **Sentence Transformers** model `all-MiniLM-L6-v2`.

Before embedding, the system builds a rich text representation of each chunk by combining:
- Chunk type (function, class, module)
- Name (function/class name)
- Docstring (if present)
- File path
- Actual code content

This rich representation improves embedding quality. The embeddings are cached to disk (`storage/cache/embeddings_all-MiniLM-L6-v2.json`) so re-processing the same code is instant.

**Singleton pattern** is used to avoid reloading the heavy model on every request.

### Step 5: Storing Embeddings in FAISS Vector Database (`backend/vector_store.py`)
The embeddings are stored in a FAISS (Facebook AI Similarity Search) index. FAISS enables extremely fast vector similarity search — even with thousands of chunks, retrieval takes milliseconds.

The system supports three index types:
- **Flat** (default) — Exact L2 distance search, best for small-medium repositories
- **IVF** — Approximate search with clustering, faster for large repositories
- **HNSW** — Graph-based approximate search, excellent recall

The index is persisted to disk (`storage/faiss_indexes/project_index.faiss`) along with chunk metadata (JSON) so we do not need to re-embed between requests.

### Step 6: User Requests a Feature
When the user clicks "Generate README" or "Generate DFD" or any other feature, the frontend sends a request to the corresponding API endpoint with the LLM configuration (provider, model, documentation level).

### Step 7: Retrieval of Relevant Chunks (`backend/retrieval.py`)
The `RAGRetriever` performs **multi-query retrieval**:

For example, when generating a README, it sends these retrieval queries:
- "project overview main functionality purpose"
- "installation setup requirements dependencies configuration"
- "usage examples API endpoints entry points"

Each query is embedded using the same Sentence Transformers model, and FAISS finds the most similar code chunks (top-k per query, typically 3-4).

Key features of the retrieval:
- **Deduplication** — Chunks appearing in multiple query results are merged (Jaccard word similarity > 0.90)
- **Relevance filtering** — Chunks below a minimum relevance score (0.2) are discarded
- **Context building** — Retrieved chunks are formatted as markdown with file paths, chunk types, and code content, then truncated to a maximum context length (6000 characters)

### Step 8: Sending Context to LLaMA 3.1 (`backend/generation.py`)
The `DocumentationGenerator` builds a carefully crafted prompt that includes:
- System instructions (role, rules, output format)
- Documentation level guidance (Beginner/Developer/Architect)
- Project metadata (name, total files, languages, dependencies)
- Retrieved code context from Step 7

This prompt is sent to the LLM (Ollama/Groq/Gemini depending on user selection). The model generates the documentation based on the provided context.

**For Groq (cloud API):** Context is further trimmed to 2000-3000 characters to stay within the free tier token limits. A 5-second cooldown is enforced between calls to avoid rate limits. If the primary model is rate-limited, it auto-falls back to a smaller model.

### Step 9: Generation of Final Output
The LLM response is post-processed:
- For README/Tech Stack — returned as clean Markdown
- For DFD diagrams — parsed using `===LEVEL0===`, `===LEVEL1===`, `===LEVEL2===` markers, then each level's Mermaid code is extracted and sanitized
- For Architecture/Structure diagrams — Mermaid code extracted from code fences
- For ER diagrams — validated as proper `erDiagram` syntax

The **Mermaid sanitizer** (`_sanitize_mermaid()`) performs extensive regex-based cleanup of common LLM mistakes: stray characters, missing node IDs, broken arrow syntax, HTML tags, missing flowchart directives.

---

# 🔄 6. Data Flow (End-to-End Pipeline)

Here is the complete data flow from user input to final output:

### Step 1: User Input
The user opens the React frontend at `http://localhost:5173` and provides a repository through one of four methods:
- **GitHub URL** — e.g., `https://github.com/user/repo`
- **ZIP Upload** — drag and drop or browse for a `.zip` file
- **Local Path** — absolute path to a folder on the machine
- **Single File** — upload a single `.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.java`, or `.ipynb` file

The user also selects LLM settings: provider (Ollama/Groq/Gemini), model name, and documentation level (Beginner/Developer/Architect).

### Step 2: Backend Receives Request
The frontend sends a POST request to `/api/process` (or `/api/upload-zip` or `/api/upload-file`). The FastAPI backend validates the input (URL format, file type, file size limit: 100MB for ZIP, 50MB for single file).

### Step 3: Repository Ingestion
For **GitHub URLs**: GitPython performs a shallow clone (depth=1) to a temp directory, then scans it.
For **ZIP uploads**: The file is extracted to a temp directory, validated (no path traversal), then scanned.
For **Local paths**: The directory is scanned directly.

The `LocalFolderIngester` walks through all files, skipping ignored directories (`node_modules`, `.git`, `__pycache__`, `venv`, etc.) and ignored files (`package-lock.json`, `.DS_Store`, etc.).

### Step 4: Metadata Extraction
For each supported file, the system extracts:
- Language, line count, file hash
- Functions (with arguments, decorators, async flags)
- Classes (with base classes, methods)
- Imports

This creates a `ProjectMetadata` object with all `FileInfo` entries.

### Step 5: Chunking
The `CodeChunker` splits files into semantic chunks:
- Python: AST-based (functions, classes, imports as separate chunks)
- JavaScript: regex-based (functions, classes, imports)
- Other: sliding window with overlap

### Step 6: Embedding & Indexing
`EmbeddingGenerator` (Sentence Transformers, `all-MiniLM-L6-v2`) converts each chunk into a 384-dim vector. `FAISSVectorStore` indexes these vectors for fast similarity search. Both the index and cache are saved to disk.

### Step 7: Frontend Displays Analysis Results
The backend returns project statistics to the frontend: total files, total lines, language distribution, module list, and detected tech stack. The user sees this in the dashboard with 12 tabs.

### Step 8: User Selects a Feature
The user clicks a "Generate" button (or "Generate All" for everything at once). For example, clicking "Generate README" sends a POST to `/api/generate`.

### Step 9: RAG Retrieval
The `RAGRetriever` embeds task-specific queries, searches FAISS for the most relevant chunks, deduplicates them, filters by relevance score, and builds a formatted context string.

### Step 10: LLM Generation
The `DocumentationGenerator` builds a prompt combining system instructions + project metadata + retrieved context, sends it to the selected LLM provider, and receives the generated text.

### Step 11: Post-Processing
The raw LLM output is cleaned:
- Mermaid code is extracted and sanitized
- Markdown is formatted properly
- ER diagram syntax is validated

### Step 12: Result Sent to Frontend
The API returns the generated content as JSON. The React frontend renders it:
- README → rendered as Markdown with `react-markdown`
- Diagrams → rendered as SVG using `mermaid.js`
- Analysis results → displayed as categorized cards with expand/collapse

---

# 🧩 7. System Modules

## 1. Ingestion Module (`backend/ingestion.py`)
**What it does:** Accepts repository input (GitHub URL, local path, ZIP file) and scans all supported source files. Extracts structural metadata: functions, classes, imports, line counts, language detection, and file hashes.

**Key classes:** `GitHubIngester` (clones repos via GitPython), `LocalFolderIngester` (walks directories, parses files using AST/regex).

## 2. Parsing Module (`utils/parsers.py`)
**What it does:** Provides language-specific code parsing. Uses Python's `ast` module for `.py` files (most accurate), and compiled regex patterns for JavaScript and Java.

**Key classes:** `PythonParser`, `JavaScriptParser`, `JavaParser` — all implementing a common `BaseParser` interface. Factory function `get_parser(language)` returns the right parser.

## 3. Chunking Module (`backend/chunking.py`)
**What it does:** Splits source code into semantically meaningful chunks. Python files are chunked by AST (each function, class, and import block becomes a separate chunk). JavaScript uses regex-based extraction. Other files use a sliding window.

**Key class:** `CodeChunker` with configurable `max_chunk_size=800`, `chunk_overlap=80`.

## 4. Embedding Module (`backend/embeddings.py`)
**What it does:** Converts code chunks into 384-dimensional dense vectors using the `all-MiniLM-L6-v2` Sentence Transformers model. Uses disk caching to avoid re-computing embeddings.

**Key class:** `EmbeddingGenerator` with singleton model loading and batch embedding support.

## 5. Vector Store Module (`backend/vector_store.py`)
**What it does:** Manages the FAISS vector index. Supports adding chunks, searching by embedding, persisting to disk, and retrieving chunks by ID. Converts L2 distance to similarity scores.

**Key class:** `FAISSVectorStore` supporting flat, IVF, and HNSW index types.

## 6. Retrieval Module (`backend/retrieval.py`)
**What it does:** The heart of the RAG system. Takes a user query (or multiple queries for multi-query retrieval), embeds them, searches the vector store, deduplicates results, filters by relevance, and builds a formatted context string for the LLM.

**Key class:** `RAGRetriever` with `retrieve_multi_query()` for batch retrieval and deduplication.

## 7. Generation Module (`backend/generation.py`)
**What it does:** Handles all LLM interaction. Supports three providers (Ollama, Groq, Gemini) through an abstract `LLMProvider` interface. Builds specialized prompts for each feature (README, DFD, Architecture, Structure, ER Diagram, Tech Stack). Includes Mermaid syntax sanitization.

**Key class:** `DocumentationGenerator` with methods for each output type. `GroqProvider` includes rate-limit handling, cooldown, and auto-fallback.

## 8. Code Analysis Module (`backend/code_analysis.py`)
**What it does:** Performs static code analysis without any LLM. `analyze_improvements()` scans for large files, complex functions, bare exception handling, hardcoded values, missing tests, and configuration issues. `detect_missing_documentation()` finds undocumented functions, classes, and modules.

## 9. Entity Analyzer Module (`backend/entity_analyzer.py`)
**What it does:** Detects data entities, attributes, and relationships for ER diagram generation. Recognizes patterns from SQLAlchemy, Django ORM, Pydantic models, dataclasses, Mongoose schemas, Prisma models, and raw SQL.

## 10. Tech Stack Module (`backend/tech_stack.py`)
**What it does:** Deterministic (no LLM) extraction of technologies. Scans `requirements.txt`, `package.json`, `pyproject.toml`, and all file imports. Classifies into frameworks, libraries, AI/ML tools, and dev tools.

## 11. Evaluation Module (`backend/evaluation.py`)
**What it does:** Computes BLEU and ROUGE scores to evaluate the quality of generated documentation against a reference text. Implemented from scratch with no external NLP dependency.

## 12. API Layer (`app/api.py`)
**What it does:** The central orchestrator. Defines 17+ REST endpoints using FastAPI. Manages in-memory project state. Wires together all backend modules. Handles file uploads, validation, error handling, and the complete RAG pipeline.

## 13. Frontend UI (`frontend/src/`)
**What it does:** React-based single-page application with 12 tabbed views. Features include: repository input (GitHub/ZIP/local), generated README viewer, Mermaid diagram rendering with fullscreen mode, language distribution charts, LOC statistics, tech stack visualization, improvement suggestions, missing documentation cards, and BLEU/ROUGE evaluation panel.

---

# 🤖 8. Chatbot Feature (RAG-based Q&A)

> **Note:** The current version of DocGen AI does not have a dedicated chatbot/conversational interface. However, the RAG infrastructure fully supports it, and every generation feature works on the same principle as a RAG chatbot.

### How the system understands the repository:
After processing, the entire codebase is indexed as vector embeddings in FAISS. This means the system has a "semantic understanding" of every function, class, and module in the repository. When any feature is requested, the system retrieves the most relevant code context.

### How it retrieves relevant chunks:
The `RAGRetriever.retrieve_multi_query()` embeds the query using the same `all-MiniLM-L6-v2` model, searches FAISS for similar chunks, and returns the top-k most relevant ones. For multi-query retrieval, it batch-embeds all queries and deduplicates across results.

### How it generates answers:
The retrieved code context is injected into a carefully crafted prompt that instructs the LLM to base its response **strictly on the provided code context**. The prompt includes explicit rules like:
- "Do NOT invent features, files, endpoints, or class names that are not in the context"
- "If something is unclear or missing from the context, write 'Not found in codebase'"

### How it avoids hallucination:
1. **Context grounding** — Every prompt explicitly instructs the LLM to only use provided context
2. **Trimmed context** — Only relevant chunks are sent, reducing noise
3. **Relevance filtering** — Chunks below a minimum similarity score (0.2) are discarded
4. **Documentation levels** — Beginner/Developer/Architect levels adjust the detail and technical depth of responses

---

# 📊 9. Generated Features

## 1. README Generation
**How it works:** Multi-query retrieval fetches chunks about project overview, installation, usage, and architecture. The LLM generates a complete README with sections: Overview, Features, Project Structure, Tech Stack, Installation, Usage, API Reference, Configuration, Contributing, License.
**Endpoint:** `POST /api/generate`

## 2. DFD Diagrams (Level 0, 1, 2)
**How it works:** A single LLM call generates all three DFD levels. A static `build_dfd_analysis()` method first creates a structured repository analysis (directory structure, API endpoints, data stores, external services, import relationships). This analysis + RAG context is sent to the LLM with strict Mermaid syntax rules. The response is parsed using `===LEVEL0===`/`===LEVEL1===`/`===LEVEL2===` markers.
- **Level 0** — Context Diagram: entire system as one process with external entities
- **Level 1** — Major Process Decomposition: internal subsystems (ingestion, chunking, embedding, retrieval, generation)
- **Level 2** — Deep Decomposition: detailed sub-processes within the pipeline
**Endpoint:** `POST /api/generate-dfd`

## 3. Architecture Diagram
**How it works:** Retrieves code about architecture, frontend/backend interaction, and storage. Generates a Mermaid flowchart showing system layers (Frontend, API, Business Logic, Data/Storage, External Services) with labeled interaction arrows.
**Endpoint:** `POST /api/generate-architecture`

## 4. Structure Diagram
**How it works:** Retrieves code about project organization and file dependencies. Generates a hierarchical Mermaid flowchart showing folders, key files, and import relationships. Files are annotated with their roles (API Routes, React Components, LLM Providers).
**Endpoint:** `POST /api/generate-structure`

## 5. ER Diagram
**How it works:** The `entity_analyzer.py` first performs static analysis to detect entities (Pydantic models, dataclasses, ORM models, SQL tables) and their attributes/relationships. This analysis + RAG context is sent to the LLM, which generates a Mermaid `erDiagram` with proper cardinality.
**Endpoint:** `POST /api/generate-er-diagram`

## 6. Tech Stack Detection
**How it works:** Two-phase approach:
1. **Deterministic** (`tech_stack.py`) — Scans dependency files and imports, classifies into frameworks/libraries/tools/AI-ML
2. **LLM-enhanced** — RAG context is used to generate a detailed tech stack documentation explaining each technology's role
**Endpoint:** `POST /api/generate-tech-stack`

## 7. LOC (Lines of Code) Analysis
**How it works:** Completely deterministic — computed during ingestion. The frontend displays summary cards (Total Lines, Total Files, Languages), per-language bar charts, and top-15 largest files list.
**No separate endpoint — data comes from `/api/status`**

## 8. Module/File Extraction
**How it works:** Extracted during ingestion. Each file's path, language, and line count are returned. The frontend provides a searchable, filterable list grouped by language.
**No separate endpoint — data comes from `/api/status`**

## 9. Improvement Suggestions
**How it works:** Pure static analysis in `code_analysis.py`. Analyzes for: large files (>300 lines), complex functions (>50 lines, >6 parameters), bare exception handling, hardcoded values/URLs/secrets, missing tests, missing `__init__.py`, missing README. Returns up to 15 prioritized suggestions with problem description, explanation, recommendation, affected files, and expected benefit.
**Endpoint:** `GET /api/improvement-suggestions`

## 10. Missing Documentation Detection
**How it works:** Static AST analysis for Python, regex for JS/Java. Scans for functions without docstrings, classes without class-level documentation, and modules without module docstrings. Uses `_infer_purpose()` to provide context-aware recommendations based on function/class names.
**Endpoint:** `GET /api/missing-documentation`

---

# ⚡ 10. Optimization Techniques

## 1. Context Trimming (Token Management)
The biggest optimization is **never sending the full codebase to the LLM**. Each generation method has strict context limits:
- Non-Groq providers: context capped at 6,000–8,000 characters
- Groq (free tier): context capped at 2,000–3,000 characters
- Token budgets per generation: 1,536 (Groq) to 4,096 (Ollama/Gemini)

This prevents "out of token" errors that would occur if we sent the entire repository.

## 2. Chunk-Based Retrieval (RAG)
Instead of processing the entire codebase during generation, we:
- Chunk the code into ~800-character semantic pieces
- Retrieve only the top 3-4 most relevant chunks per query
- Use multi-query retrieval with deduplication to cover different aspects

## 3. Embedding Cache
Embeddings are cached to disk (`storage/cache/embeddings_all-MiniLM-L6-v2.json`), keyed by MD5 hash of model name + content. Re-analyzing the same file does not recompute embeddings.

## 4. Singleton Model Loading
The Sentence Transformers model (`all-MiniLM-L6-v2`) is loaded once and shared across all requests using a class-level singleton pattern. This avoids the expensive model reload on every API call.

## 5. Sequential Generation with Delays (Generate All)
The "Generate All" feature generates each output sequentially (not all at once), with 5-second delays between Groq API calls. This prevents rate-limiting and token exhaustion.

## 6. Groq Rate Limit Handling
The `GroqProvider` implements:
- Class-level cooldown (3-second minimum gap between calls)
- Auto-retry on short rate limits (≤15 seconds)
- Automatic fallback from `llama-3.3-70b-versatile` to `llama-3.1-8b-instant` when rate-limited
- Reduced context and token budgets for free tier

## 7. Combined LLM Calls
DFD generation uses a **single LLM call** to generate all three levels (0, 1, 2) instead of three separate calls. This reduces API calls and avoids rate limits.

## 8. FAISS Vector Index Persistence
The FAISS index is saved to disk after initial processing. Subsequent feature generations reuse the same index without re-embedding.

## 9. Shallow Git Cloning
GitHub repositories are cloned with `depth=1` (shallow clone), downloading only the latest commit. This dramatically reduces clone time and disk usage.

## 10. Deterministic Analysis Where Possible
Features like Tech Stack Detection, Improvement Suggestions, Missing Documentation, LOC Analysis, and Module Extraction are done **without any LLM call** — using only deterministic code analysis. This makes them instant and free.

---

# 🧪 11. Evaluation (ROUGE & BLEU)

## What is BLEU?

**BLEU (Bilingual Evaluation Understudy)** is a metric originally designed for machine translation that measures how many words and phrases in the generated text also appear in a reference text.

- It computes **n-gram precision** for 1-gram, 2-gram, 3-gram, and 4-gram
- A **brevity penalty** is applied if the generated text is shorter than the reference
- The final score is the geometric mean of all n-gram precisions multiplied by the brevity penalty
- Score ranges from 0 to 1 (higher is better)

**In simple words:** BLEU checks "how many chunks of words from the generated text match the reference."

## What is ROUGE?

**ROUGE (Recall-Oriented Understudy for Gisting Evaluation)** is a family of metrics that measure the overlap between generated text and reference text, with more focus on recall.

- **ROUGE-1** — Unigram (single word) overlap F1 score
- **ROUGE-2** — Bigram (two-word) overlap F1 score
- **ROUGE-L** — Longest Common Subsequence (LCS) based F1 score. This measures the longest sequence of words that appear in the same order in both texts

**In simple words:** ROUGE checks "how much of the reference content is captured by the generated text."

## Why Used in This Project?

To **quantitatively evaluate** the quality of generated documentation. When DocGen AI generates a README, we need a way to measure:
- Is the generated text accurate? (BLEU — precision)
- Does it cover the important content? (ROUGE — recall)
- Are the key phrases preserved in order? (ROUGE-L — sequence matching)

## How Used in This Project

The **Evaluate tab** in the frontend lets the user:
1. Paste a reference text (e.g., a manually written README)
2. The generated README (already loaded from the README tab) is used as the generated text
3. Click "Evaluate" → sends both texts to `POST /api/evaluate-text`
4. The backend computes BLEU, ROUGE-1, ROUGE-2, ROUGE-L using custom implementations (no external NLP library)
5. Results are displayed as colored score cards with progress bars:
   - Green (≥0.70) — Good quality
   - Amber (≥0.40) — Moderate quality
   - Red (<0.40) — Needs improvement

The implementation in `backend/evaluation.py`:
- `compute_bleu()` — Corpus-level BLEU with clipped n-gram counts and brevity penalty
- `_rouge_n()` — N-gram overlap with precision, recall, and F1
- `_rouge_l()` — Space-optimized dynamic programming LCS algorithm

---

# 🚀 12. Advantages of the System

1. **Saves significant time** — What takes hours of manual documentation work is done in seconds. A complete README, DFD diagrams, architecture diagram, and code quality report are generated automatically.

2. **Reduces manual effort** — Developers no longer need to write documentation from scratch. They can generate a solid first draft and refine it.

3. **Improves code understanding** — Visual diagrams (DFD, Architecture, Structure, ER) give developers an instant high-level view of any codebase. This is especially valuable for large, unfamiliar projects.

4. **Helps new developers onboard faster** — When a new team member joins, they can upload the codebase and instantly get a README, module list, tech stack, and architecture overview.

5. **Scalable multi-language support** — Supports Python, JavaScript, TypeScript, JSX, TSX, Java, and Jupyter Notebooks. The architecture is designed to easily add more languages.

6. **Multiple LLM providers** — Users can choose between Ollama (free, local), Groq (free tier cloud), or Gemini (Google cloud). This flexibility means the system works in different environments.

7. **Documentation quality evaluation** — Built-in BLEU and ROUGE scoring lets users quantitatively assess generated documentation quality.

8. **Code quality insights** — Improvement suggestions and missing documentation detection provide value beyond just documentation — they help improve the actual code.

9. **No vendor lock-in** — The abstract `LLMProvider` interface means switching between LLMs is seamless. The system is not tied to any single provider.

10. **Privacy-friendly** — With Ollama, everything runs locally. No code is sent to external servers unless the user explicitly chooses Groq or Gemini.

---

# ⚠️ 13. Limitations

1. **Depends on code quality** — If the codebase has poorly named variables, no comments, and convoluted logic, the generated documentation will be less accurate. The AI can only work with what the code provides.

2. **May miss implicit logic** — Business logic that is not clearly expressed in function names, comments, or structure may not be captured by the documentation generator. The system understands syntax, not intent.

3. **Requires good chunking** — The quality of generated output is directly tied to chunk quality. If a function spans 500 lines, the chunk may be truncated, losing important context.

4. **Limited by model context window** — Even with RAG, the context sent to the LLM is limited (6,000-8,000 chars for non-Groq). For very large projects with complex interactions, some details may be omitted.

5. **Groq rate limits on free tier** — The free Groq tier has strict token-per-minute limits. When generating all features at once, delays are required, and the system may need to fall back to a smaller model.

6. **Mermaid diagram quality varies** — LLMs sometimes generate slightly incorrect Mermaid syntax. While the sanitizer fixes many issues, some diagrams may still need minor manual adjustments.

7. **No real-time sync** — Documentation is generated as a one-time snapshot. If the code changes, the user must re-process the repository to update documentation.

8. **Single-user in-memory state** — The backend stores project state in memory. This means only one project can be analyzed at a time, and it is lost when the server restarts.

9. **Limited language support** — Currently supports Python, JavaScript/TypeScript, JSX/TSX, Java, and Jupyter Notebooks. Languages like Go, Rust, C++, Ruby are not supported yet.

10. **No authentication** — The system does not have user authentication. Anyone with access to the URL can use it.

---

# 🔮 14. Future Scope

1. **Real-time sync with Git** — Integrate with Git hooks or CI/CD pipelines so documentation is automatically regenerated on every commit or pull request. This would keep documentation always up-to-date.

2. **Interactive chatbot interface** — Add a RAG-based conversational chatbot where developers can ask questions about the codebase: "What does the `generate_dfd` function do?" or "How is the FAISS index built?" The retrieval infrastructure already supports this.

3. **Better visualization** — Replace Mermaid.js with interactive diagram libraries (like D3.js or ReactFlow) that support zoom, pan, click-to-navigate, and live editing of diagrams.

4. **Multi-model support** — Allow users to compare outputs from different LLMs side by side. For example, generate a README with both LLaMA 3.1 and Gemini and compare quality.

5. **Cloud deployment** — Deploy the system on AWS/GCP/Azure with a proper database (PostgreSQL) for persistent project storage, user accounts, and multi-project management.

6. **CI/CD integration** — Create GitHub Actions or GitLab CI plugins that automatically run DocGen AI on repositories and commit generated documentation back to the repository.

7. **More language support** — Add parsers for Go, Rust, C/C++, Ruby, PHP, Kotlin, Swift using tree-sitter or language-specific AST libraries for better accuracy.

8. **Incremental updates** — Use file hashing (already implemented via MD5) to detect which files changed and only re-process those chunks, instead of re-analyzing the entire repository.

9. **Export options** — Allow exporting documentation as PDF, Word document, or Confluence pages for enterprise use.

10. **Team collaboration** — Add multi-user support with shared projects, annotations, and review workflows for documentation generated by the system.

11. **Fine-tuned models** — Train or fine-tune smaller, specialized models specifically for code documentation, which could produce higher quality output than general-purpose LLMs.

12. **Automated testing integration** — Generate test cases from code analysis and suggest testing strategies based on code complexity and coverage gaps.
