# Methodology

## System Design and Implementation Methodology

### 1. Research Methodology

#### 1.1 Literature Review
- Studied existing documentation generation tools (Sphinx, JSDoc, Javadoc)
- Analyzed RAG architectures in code understanding (CodeBERT, GraphCodeBERT)
- Reviewed hallucination reduction techniques in LLMs
- Examined evaluation metrics for text generation (BLEU, ROUGE, BERTScore)

#### 1.2 Requirements Analysis
- **Functional Requirements**: Code parsing, embedding generation, vector storage, retrieval, generation, evaluation
- **Non-Functional Requirements**: Scalability, response time <30s, accuracy >80%
- **User Requirements**: Intuitive UI, multiple output formats, quality metrics

### 2. System Architecture

#### 2.1 Overall Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    USER INTERFACE (Streamlit)               │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                   INGESTION LAYER                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ GitHub Clone │  │ Local Folder │  │ ZIP Upload       │  │
│  └───────┬──────┘  └───────┬──────┘  └────────┬─────────┘  │
│          └─────────────────┼──────────────────┘            │
│                            ▼                                │
│               ┌────────────────────────┐                   │
│               │   File Scanner         │                   │
│               │   (Python/JS/Java)     │                   │
│               └────────────┬───────────┘                   │
└────────────────────────────┼────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                   PROCESSING LAYER                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ AST Parser   │  │ Code Chunker │  │ Metadata Extract │  │
│  └───────┬──────┘  └───────┬──────┘  └────────┬─────────┘  │
│          └─────────────────┼──────────────────┘            │
│                            ▼                                │
│               ┌────────────────────────┐                   │
│               │ SentenceTransformer    │                   │
│               │ Embedding Generation   │                   │
│               └────────────┬───────────┘                   │
└────────────────────────────┼────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                   STORAGE LAYER                             │
│               ┌────────────────────────┐                   │
│               │ FAISS Vector Store     │                   │
│               │ (IndexFlatL2)          │                   │
│               └────────────┬───────────┘                   │
│                            │                                │
│               ┌────────────────────────┐                   │
│               │ Metadata Store (JSON)  │                   │
│               └────────────────────────┘                   │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                   GENERATION LAYER                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ RAG Retriever│  │ LLM Provider │  │ Prompt Templates │  │
│  └───────┬──────┘  └───────┬──────┘  └────────┬─────────┘  │
│          └─────────────────┼──────────────────┘            │
│                            ▼                                │
│               ┌────────────────────────┐                   │
│               │ Documentation Output   │                   │
│               └────────────────────────┘                   │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                   VALIDATION LAYER                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Hallucination│  │ BLEU/ROUGE   │  │ Coverage Analysis│  │
│  │ Detector     │  │ Scorer       │  │                  │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 3. Implementation Details

#### 3.1 Code Ingestion (ingestion.py)
```python
# Algorithm: Project Ingestion
1. Accept input source (GitHub URL or local path)
2. Clone repository if GitHub URL
3. Scan directory recursively for supported files (.py, .js, .java)
4. Filter out ignored directories (node_modules, __pycache__, etc.)
5. Extract metadata for each file:
   - File path, size, modification time
   - Language detection
   - Hash for change detection
6. Return ProjectMetadata object
```

#### 3.2 Code Chunking (chunking.py)
```python
# Algorithm: AST-Based Chunking
1. Parse code using language-specific parser
   - Python: ast module
   - JavaScript: regex patterns
   - Java: regex patterns
2. Extract semantic units:
   - Module docstrings
   - Import statements
   - Function definitions
   - Class definitions with methods
3. Preserve metadata (name, line numbers, docstrings)
4. Handle oversized chunks by splitting at logical boundaries
5. Return list of CodeChunk objects
```

#### 3.3 Embedding Generation (embeddings.py)
```python
# Algorithm: Semantic Embedding
1. Load SentenceTransformer model (all-MiniLM-L6-v2)
2. For each code chunk:
   a. Build embedding text (name + docstring + code)
   b. Check cache for existing embedding
   c. If not cached, generate embedding
   d. Cache the result
3. Return chunks with embedding vectors
```

#### 3.4 Vector Storage (vector_store.py)
```python
# Algorithm: FAISS Indexing
1. Initialize FAISS index (IndexFlatL2 for exact search)
2. Validate embedding dimensions
3. Add embeddings to index with IDs
4. Store chunk metadata in parallel dictionary
5. Persist to disk for reuse
```

#### 3.5 RAG Retrieval (retrieval.py)
```python
# Algorithm: Context Retrieval
1. Encode query using embedding model
2. Search FAISS index for top-k similar chunks
3. Filter by relevance score threshold
4. Deduplicate near-identical chunks
5. Build context string with formatting
6. Return RetrievalResult with chunks and context
```

#### 3.6 Documentation Generation (generation.py)
```python
# Algorithm: LLM Generation
1. Select prompt template based on documentation type
2. Inject documentation level guidelines
3. Build prompt with retrieved context
4. Call LLM API (OpenAI/Ollama/HuggingFace)
5. Parse and format response
6. Return DocumentationResponse
```

#### 3.7 Hallucination Detection (validators.py)
```python
# Algorithm: Reference Validation
1. Extract code references from generated text
   - Function calls: pattern matching
   - Class names: CamelCase detection
   - File names: extension matching
2. Compare against registered codebase elements
3. Calculate hallucination score
4. Flag or remove unverified references
```

#### 3.8 Evaluation Metrics (evaluation.py)
```python
# Algorithm: Quality Evaluation
1. BLEU Score Calculation:
   - Tokenize generated and reference text
   - Calculate n-gram precisions (n=1,2,3,4)
   - Apply brevity penalty
   - Compute geometric mean

2. ROUGE Score Calculation:
   - ROUGE-1: Unigram overlap
   - ROUGE-2: Bigram overlap
   - ROUGE-L: Longest common subsequence

3. Coverage Analysis:
   - Check mention of known functions/classes
   - Calculate coverage percentage
```

### 4. Technologies Used

| Component | Technology | Justification |
|-----------|------------|---------------|
| Frontend | Streamlit | Rapid prototyping, Python-native |
| Embeddings | SentenceTransformers | State-of-the-art semantic embeddings |
| Vector Store | FAISS | Efficient similarity search |
| LLM | OpenAI/Ollama | Flexible provider support |
| Code Parsing | Python AST | Accurate structure extraction |
| Visualization | NetworkX | Graph-based diagrams |

### 5. Development Process

1. **Phase 1**: Research and design (1 week)
2. **Phase 2**: Backend module development (2 weeks)
3. **Phase 3**: Frontend implementation (1 week)
4. **Phase 4**: Integration and testing (1 week)
5. **Phase 5**: Documentation and refinement (1 week)

### 6. Testing Strategy

- **Unit Tests**: Individual module testing
- **Integration Tests**: Pipeline testing
- **User Acceptance**: Manual evaluation with sample projects
- **Performance Testing**: Latency and throughput measurement
