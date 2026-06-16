# 📚 Generative Documentation Assistant for Software Projects

<div align="center">

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![React](https://img.shields.io/badge/React-19-61DAFB.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen.svg)

*An AI-powered documentation generation system using RAG (Retrieval Augmented Generation)*

[Features](#-features) • [Installation](#-installation) • [Usage](#-usage) • [Architecture](#-architecture) • [API](#-api-reference) • [Contributing](#-contributing)

</div>

---

## 🎯 Overview

The **Generative Documentation Assistant** is a production-ready system that automatically generates structured documentation for software projects. It leverages:

- **React + Tailwind CSS** modern frontend with dark-themed sidebar
- **FastAPI** high-performance REST API backend
- **SentenceTransformers** for semantic code embeddings
- **FAISS** for efficient vector similarity search
- **RAG (Retrieval Augmented Generation)** for context-aware documentation
- **Multi-LLM Support** (OpenAI GPT, Ollama, Groq, HuggingFace)

### Key Capabilities

| Feature | Description |
|---------|-------------|
| 📥 **Smart Ingestion** | Parse GitHub repos or local folders (Python/JS/Java) |
| ✂️ **AST Chunking** | Intelligent code chunking preserving semantic boundaries |
| 🧠 **Vector Embeddings** | SentenceTransformers with caching |
| 🔍 **RAG Retrieval** | Context-aware documentation generation |
| 📊 **Multi-Level Docs** | Beginner, Developer, and Architect levels |
| 🛡️ **Hallucination Reduction** | Validates generated references against codebase |
| 📈 **Quality Metrics** | BLEU, ROUGE scores for evaluation |
| 📉 **Architecture Diagrams** | Auto-generated Mermaid diagrams |

---

## 🚀 Features

### 📥 Project Ingestion
- GitHub repository cloning
- Local folder parsing
- ZIP file upload
- Support for Python, JavaScript, and Java

### 📝 Documentation Types
- **README Generation** - Complete project documentation
- **Module Documentation** - Detailed module descriptions
- **Function Explanations** - Parameter and return type docs
- **API Documentation** - Endpoint documentation
- **Class Documentation** - OOP-focused documentation

### 📊 Documentation Levels

| Level | Target Audience | Focus |
|-------|-----------------|-------|
| 🟢 Beginner | New developers | Simple explanations, basic usage |
| 🟡 Developer | Regular contributors | Implementation details, parameters |
| 🔴 Architect | System designers | Design patterns, scalability |

### 🛡️ Quality Assurance
- **Hallucination Detection**: Validates mentioned functions/classes exist
- **BLEU Score**: Measures n-gram precision
- **ROUGE Score**: Measures recall and F1
- **Coverage Analysis**: Checks code element coverage

---

## 📦 Installation

### Prerequisites
- Python 3.9+
- Node.js 18+
- pip

### Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/doc-assistant.git
cd doc-assistant

# Create virtual environment & install Python dependencies
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Install frontend dependencies
cd frontend
npm install --legacy-peer-deps
cd ..

# Set up environment variables (optional — you can also enter API keys in the UI)
cp .env.example .env
# Edit .env to add your keys, e.g.:
#   GROQ_API_KEY=gsk_...        (get from https://console.groq.com/keys)
#   OPENAI_API_KEY=sk-...       (if using OpenAI)

# Start both servers
# Terminal 1 — Backend
uvicorn app.api:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend && npm run dev
```

Then open **http://localhost:5173** in your browser.

### Key Dependencies

**Backend (Python)**
```
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
sentence-transformers>=2.2.2
faiss-cpu>=1.7.4
openai>=1.0.0
langchain>=0.1.0
networkx>=3.2
rouge-score>=0.1.2
GitPython>=3.1.40
pydantic>=2.5.0
```

**Frontend (Node.js)**
```
react, react-dom
axios
react-markdown, remark-gfm
mermaid
tailwindcss v4
lucide-react, react-icons
```

---

## 💻 Usage

### Web Interface (React)

```bash
# Terminal 1: Start FastAPI backend
uvicorn app.api:app --reload --port 8000

# Terminal 2: Start React dev server
cd frontend && npm run dev
```

1. **Select Input**: Choose GitHub URL, local folder path, or upload a ZIP file in the sidebar
2. **Configure**: Pick documentation level (Beginner/Developer/Architect) and LLM provider
3. **Process**: Click "Process Project" to ingest, chunk, embed, and index the codebase
4. **Generate**: Switch between README / Modules / Functions tabs and click Generate
5. **Review**: View rendered Markdown, Mermaid diagrams, and quality evaluation metrics
6. **Export**: Copy to clipboard or download as `.md` / `.svg`

### Programmatic Usage

```python
from backend.ingestion import ingest_project
from backend.chunking import CodeChunker
from backend.embeddings import EmbeddingGenerator
from backend.vector_store import FAISSVectorStore
from backend.retrieval import RAGRetriever
from backend.generation import DocumentationGenerator

# 1. Ingest project
metadata = ingest_project("./my_project")

# 2. Chunk code
chunker = CodeChunker()
chunks = chunker.chunk_files(metadata.files)

# 3. Generate embeddings
embedder = EmbeddingGenerator()
embedded_chunks = embedder.embed_chunks(chunks)

# 4. Store in vector database
store = FAISSVectorStore(dimension=embedder.get_dimension())
store.add_chunks(embedded_chunks)

# 5. Retrieve relevant context
retriever = RAGRetriever(store, embedder)
result = retriever.retrieve("How does authentication work?")

# 6. Generate documentation
generator = DocumentationGenerator(provider="openai")
doc = generator.generate_readme(result.context, metadata.__dict__)
print(doc.content)
```

---

## ⚡ Using Groq

[Groq](https://groq.com/) provides ultra-fast inference for open-source LLMs. To use Groq as your LLM provider:

1. **Get a Groq API key** at [console.groq.com/keys](https://console.groq.com/keys)
2. **Add the key to `.env`**:
   ```
   GROQ_API_KEY=gsk_your_key_here
   ```
3. **Start the app** and select **Groq** in the LLM Provider dropdown
4. The default model is `llama3-70b-8192` — you can change it in the UI dropdown

Available Groq models:
| Model | Context Window |
|-------|---------------|
| `llama3-70b-8192` | 8,192 tokens |
| `llama3-8b-8192` | 8,192 tokens |
| `mixtral-8x7b-32768` | 32,768 tokens |
| `gemma-7b-it` | 8,192 tokens |
| `gemma2-9b-it` | 8,192 tokens |

> **Note:** The Groq API key is read from the backend `.env` file. You do **not** need to paste it into the UI.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     REACT + TAILWIND UI                          │
│  ┌─────────┐ ┌─────────────┐ ┌──────────┐ ┌─────────────────┐  │
│  │ Sidebar │ │  Tab Panel  │ │ Generate │ │ Download/Copy  │  │
│  └────┬────┘ └──────┬──────┘ └────┬─────┘ └────────┬────────┘  │
└───────┼─────────────┼─────────────┼────────────────┼───────────┘
        │        Axios /api proxy   │                │
        ▼             ▼             ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   FASTAPI REST BACKEND                           │
│                                                                  │
│  ┌──────────┐    ┌──────────┐    ┌───────────┐    ┌──────────┐ │
│  │Ingestion │───▶│ Chunking │───▶│ Embeddings│───▶│  FAISS   │ │
│  └──────────┘    └──────────┘    └───────────┘    └──────────┘ │
│       │                                                  │      │
│       ▼                                                  ▼      │
│  ┌──────────┐    ┌──────────┐    ┌───────────┐    ┌──────────┐ │
│  │  GitHub  │    │   AST    │    │ Sentence  │    │ Retrieval│ │
│  │  Local   │    │  Parser  │    │Transformers│   │   RAG    │ │
│  └──────────┘    └──────────┘    └───────────┘    └──────────┘ │
│                                                          │      │
│                                                          ▼      │
│  ┌──────────┐    ┌──────────┐    ┌───────────┐    ┌──────────┐ │
│  │ Diagram  │◀───│Evaluation│◀───│ Validator │◀───│Generation│ │
│  │ Mermaid  │    │BLEU/ROUGE│    │Hallucinate│    │   LLM    │ │
│  └──────────┘    └──────────┘    └───────────┘    └──────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Project Structure

```
SGP project/
├── app/
│   ├── api.py               # FastAPI REST backend
│   └── config.py            # Configuration & API key helpers
├── frontend/                # React + Vite app
│   ├── src/
│   │   ├── App.jsx          # Main component & state
│   │   ├── api.js           # Axios API client
│   │   ├── index.css        # Tailwind theme & styles
│   │   └── components/
│   │       ├── Sidebar.jsx      # Config sidebar
│   │       ├── Header.jsx       # Title & process button
│   │       ├── StatsBar.jsx     # Project metrics
│   │       ├── TabPanel.jsx     # Tab navigation
│   │       ├── DocTab.jsx       # Markdown doc view
│   │       ├── DiagramTab.jsx   # Mermaid diagrams
│   │       ├── EvalTab.jsx      # Quality metrics
│   │       └── EmptyState.jsx   # Welcome screen
│   ├── vite.config.js       # Vite + Tailwind + proxy
│   └── package.json
├── backend/
│   ├── ingestion.py         # GitHub/folder parsing
│   ├── chunking.py          # Smart code chunking
│   ├── embeddings.py        # SentenceTransformers
│   ├── vector_store.py      # FAISS operations
│   ├── retrieval.py         # RAG retrieval
│   ├── generation.py        # LLM documentation
│   ├── evaluation.py        # BLEU/ROUGE metrics
│   └── diagram.py           # Mermaid architecture diagrams
├── utils/
│   ├── validators.py        # Hallucination detection
│   ├── parsers.py           # Language parsers
│   └── file_utils.py        # File operations
├── models/
│   └── schemas.py           # Pydantic models
├── tests/
│   └── sample_repo/         # Test repository
├── docs/
│   └── academic/            # Academic documentation
├── storage/
│   └── faiss_indexes/       # Persisted indexes
├── requirements.txt
└── README.md
```

---

## 📖 API Reference

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/status` | Project processing status & results |
| POST | `/api/process` | Ingest & index a project (GitHub URL or local path) |
| POST | `/api/upload-zip` | Upload & process a ZIP file |
| POST | `/api/generate` | Generate documentation (README, Module, Functions) |
| POST | `/api/reset` | Clear project state |

### Core Classes

#### `CodeChunker`
```python
chunker = CodeChunker(config={"max_chunk_size": 1500})
chunks = chunker.chunk_file("main.py", content, "python")
```

#### `EmbeddingGenerator`
```python
embedder = EmbeddingGenerator(model_name="all-MiniLM-L6-v2")
embedding = embedder.embed_text("def hello(): pass")
```

#### `FAISSVectorStore`
```python
store = FAISSVectorStore(dimension=384)
store.add_chunks(embedded_chunks)
results = store.search(query_embedding, top_k=5)
store.save("my_index")
```

#### `RAGRetriever`
```python
retriever = RAGRetriever(vector_store, embedding_generator)
result = retriever.retrieve("authentication logic")
print(result.context)
```

#### `DocumentationGenerator`
```python
generator = DocumentationGenerator(provider="openai", api_key="...")
response = generator.generate_readme(context, project_info, level)
```

---

## 🧪 Testing

```bash
# Run with sample repository
python -m backend.ingestion tests/sample_repo

# Test chunking
python -m backend.chunking

# Test embeddings
python -m backend.embeddings

# Start the full application
uvicorn app.api:app --reload --port 8000  # Terminal 1
cd frontend && npm run dev                 # Terminal 2
```

---

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | LLM provider (openai/ollama/huggingface) | openai |
| `OPENAI_API_KEY` | OpenAI API key | - |
| `EMBEDDING_MODEL` | SentenceTransformer model | all-MiniLM-L6-v2 |
| `FAISS_INDEX_PATH` | Path for FAISS indexes | ./storage/faiss_indexes |

API keys can also be entered directly in the React UI sidebar.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [SentenceTransformers](https://www.sbert.net/) for embeddings
- [FAISS](https://github.com/facebookresearch/faiss) for vector search
- [React](https://react.dev/) + [Tailwind CSS](https://tailwindcss.com/) for the UI
- [FastAPI](https://fastapi.tiangolo.com/) for the REST backend
- [LangChain](https://langchain.com/) for LLM integrations

---

<div align="center">

**Built with ❤️ for AIML SGP**

</div>
