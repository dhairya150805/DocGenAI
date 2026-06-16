# Viva Q&A Preparation Guide

## Generative Documentation Assistant for Software Projects

---

## Category 1: Conceptual Questions

### Q1: What is RAG (Retrieval Augmented Generation)?
**Answer**: RAG is a technique that combines information retrieval with text generation. Instead of relying solely on the LLM's training data, RAG first retrieves relevant documents/code from a knowledge base (using vector similarity search), then provides this context to the LLM for generation. This grounds the output in actual data, reducing hallucinations.

### Q2: Why use SentenceTransformers instead of simple word embeddings?
**Answer**: SentenceTransformers generate dense, semantic embeddings that capture meaning at the sentence/paragraph level. Unlike word embeddings (Word2Vec, GloVe) which treat words independently, SentenceTransformers understand context and produce fixed-size vectors suitable for similarity comparison. The model `all-MiniLM-L6-v2` offers a good balance of speed and quality.

### Q3: What is FAISS and why did you choose it?
**Answer**: FAISS (Facebook AI Similarity Search) is a library for efficient similarity search of dense vectors. Key advantages:
- Extremely fast (billions of vectors in milliseconds)
- Supports both exact and approximate search
- GPU acceleration available
- Open source and well-maintained
- Easily persists to disk

### Q4: Explain the difference between BLEU and ROUGE scores.
**Answer**:
- **BLEU** (Bilingual Evaluation Understudy): Measures precision - how many n-grams in generated text appear in reference. Good for translation/generation quality.
- **ROUGE** (Recall-Oriented Understudy for Gisting Evaluation): Measures recall - how many reference n-grams appear in generated text. Good for summarization tasks.
- We use both because documentation needs both precision (correct information) and recall (complete coverage).

### Q5: What is hallucination in LLMs?
**Answer**: Hallucination occurs when an LLM generates content that is factually incorrect or references non-existent entities. In our context, this means generating documentation that mentions functions, classes, or files that don't exist in the codebase. We mitigate this by validating generated references against the actual codebase.

---

## Category 2: Technical Implementation

### Q6: How does AST-based chunking work?
**Answer**: 
1. Parse source code into an Abstract Syntax Tree (AST)
2. Traverse the tree to identify semantic units (functions, classes)
3. Extract each unit with its metadata (name, docstring, line numbers)
4. Preserve relationships (methods belong to classes)
5. Handle large units by splitting at logical boundaries

Benefits over simple text splitting:
- Maintains semantic coherence
- Preserves function/class boundaries
- Retains important metadata

### Q7: Explain the embedding and indexing pipeline.
**Answer**:
```
Code Chunk → Build Text (name + docstring + code)
          → Encode with SentenceTransformer
          → 384-dimensional vector
          → Add to FAISS index with ID
          → Store metadata in parallel dictionary
```

Search:
```
Query → Encode with same model
      → FAISS similarity search
      → Return top-k chunks with scores
```

### Q8: How do you handle different programming languages?
**Answer**:
- **Python**: Use built-in `ast` module for accurate parsing
- **JavaScript/TypeScript**: Use regex patterns for function/class detection
- **Java**: Use regex patterns matching Java syntax

Each parser extracts:
- Function definitions
- Class definitions
- Import statements
- Docstrings/comments

### Q9: Describe the multi-level documentation feature.
**Answer**:
We define three documentation levels through prompt engineering:

| Level | Prompt Guidance |
|-------|-----------------|
| Beginner | Simple language, high-level overview, basic examples |
| Developer | Technical details, parameters, return types, edge cases |
| Architect | Design patterns, dependencies, scalability, system context |

The LLM adapts its output style based on these instructions.

### Q10: How does hallucination detection work?
**Answer**:
1. Parse generated documentation for code references:
   - Function calls: `function_name(`
   - Classes: CamelCase patterns
   - Files: `filename.py` patterns
2. Compare against registered codebase elements
3. Calculate hallucination score = unverified / total references
4. Flag or remove unverified references

---

## Category 3: Design Decisions

### Q11: Why Streamlit for the frontend?
**Answer**:
- Python-native (matches backend)
- Rapid prototyping (built in hours, not weeks)
- Interactive widgets out of the box
- Easy deployment (Streamlit Cloud)
- No JavaScript/frontend expertise needed
- Suitable for data/ML applications

### Q12: Why support multiple LLM providers?
**Answer**:
- **OpenAI**: Best quality, but requires API key and has costs
- **Ollama**: Free, runs locally, good for privacy-sensitive projects
- **HuggingFace**: Free tier available, open models

This flexibility allows users to choose based on their constraints (cost, privacy, quality).

### Q13: How do you ensure documentation stays up-to-date?
**Answer**:
- **Change Detection**: Hash-based file change tracking
- **Incremental Updates**: Only re-index changed files
- **Fresh Context**: RAG retrieves from latest indexed state
- **Future**: CI/CD integration for automatic updates

### Q14: Why not fine-tune an LLM specifically for documentation?
**Answer**:
Fine-tuning would require:
- Large dataset of code-documentation pairs
- Significant compute resources
- Ongoing maintenance as LLMs evolve

RAG approach advantages:
- Works with any LLM without modification
- Adapts to any codebase immediately
- No training cost
- Easy to update knowledge base

---

## Category 4: Results & Evaluation

### Q15: What metrics did you use to evaluate the system?
**Answer**:
1. **BLEU Score**: Measures generation precision (0.40 average)
2. **ROUGE-L Score**: Measures recall using LCS (0.46 average)
3. **Coverage**: % of code elements mentioned (85-95%)
4. **Hallucination Rate**: % of unverified references (<10%)
5. **Processing Time**: Seconds per project size
6. **User Satisfaction**: Survey score (4.1/5)

### Q16: How did you collect the baseline documentation for comparison?
**Answer**:
- Used existing well-documented open-source projects
- Manually wrote reference documentation for sample repo
- Compared generated output against human-written docs
- Ensured fair comparison by using similar detail levels

### Q17: What is the processing time for different project sizes?
**Answer**:
| Size | Files | Time |
|------|-------|------|
| Small | 3 | ~3s |
| Medium | 15 | ~12s |
| Large | 50 | ~40s |

Bottleneck is embedding generation (~70% of time).

---

## Category 5: Challenges & Limitations

### Q18: What were the main challenges you faced?
**Answer**:
1. **Chunking Complexity**: Balancing chunk size with semantic coherence
2. **Context Window**: Fitting relevant context in LLM token limits
3. **Hallucination**: LLMs confidently generating non-existent references
4. **Multi-language**: Different languages require different parsing strategies
5. **Evaluation**: No standard benchmark for documentation quality

### Q19: What are the current limitations?
**Answer**:
- Language support limited to Python/JS/Java
- Requires LLM API access (cost/internet)
- Complex cross-file dependencies may be missed
- ~9% hallucination residue
- No real-time CI/CD integration yet

### Q20: How would you improve the system in the future?
**Answer**:
1. **Language Expansion**: Add C++, Go, Rust using tree-sitter
2. **Local LLMs**: Better Ollama integration with CodeLlama
3. **CI/CD**: GitHub Actions for automatic documentation updates
4. **Multi-modal**: Generate UML diagrams, video tutorials
5. **Fine-tuning**: Domain-specific model adaptation

---

## Category 6: Advanced Questions

### Q21: Compare your approach with GitHub Copilot's documentation features.
**Answer**:
| Aspect | Our System | GitHub Copilot |
|--------|------------|----------------|
| Scope | Full project documentation | Inline code completion |
| Context | Entire codebase (RAG) | Current file + AI training |
| Customization | Multi-level, configurable | Limited |
| Evaluation | Built-in metrics | None |
| Cost | API-based | Subscription |

### Q22: How would you scale this to enterprise codebases (millions of LOC)?
**Answer**:
1. Use FAISS IVF index for approximate search (faster at scale)
2. Implement incremental indexing (only process changes)
3. Distribute embedding generation across GPU cluster
4. Partition vector store by module/package
5. Add caching layers for frequent queries

### Q23: Can this system generate documentation in languages other than English?
**Answer**:
Yes, with modifications:
1. Use multilingual embedding model (paraphrase-multilingual)
2. Add language parameter to LLM prompts
3. Adjust evaluation metrics for target language
4. Consider language-specific documentation conventions

---

## Quick Reference Formulas

### BLEU Score
```
BLEU = BP × exp(Σ wₙ log pₙ)
BP = min(1, exp(1 - r/c))
```

### ROUGE-L
```
LCS = Longest Common Subsequence
R = |LCS| / |Reference|
P = |LCS| / |Generated|
F1 = 2PR / (P + R)
```

### Cosine Similarity
```
similarity = (A · B) / (||A|| × ||B||)
```

---

## Tips for Viva

1. **Understand the flow**: Input → Chunking → Embedding → Indexing → Retrieval → Generation → Validation
2. **Know your numbers**: 85% coverage, <10% hallucination, 4.1/5 satisfaction
3. **Be honest about limitations**: Shows maturity and deeper understanding
4. **Relate to industry**: Mention similar systems (Copilot, Tabnine)
5. **Demonstrate working system**: Have it ready for live demo
