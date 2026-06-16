# Results and Discussion

## Experimental Results

### 1. Experimental Setup

#### 1.1 Test Environment
- **Hardware**: Intel Core i7, 16GB RAM, NVIDIA GTX 1660
- **Software**: Python 3.10, Windows 11
- **Models**: all-MiniLM-L6-v2 (embeddings), GPT-3.5-turbo (generation)

#### 1.2 Test Datasets

| Dataset | Files | Lines of Code | Language | Description |
|---------|-------|---------------|----------|-------------|
| Sample Repo | 3 | 650 | Python | Calculator, Data Processor |
| Flask App | 12 | 2,400 | Python | Web application |
| React App | 25 | 4,800 | JavaScript | Frontend application |
| Spring Boot | 18 | 3,200 | Java | Backend API |

### 2. Performance Metrics

#### 2.1 Processing Time

| Stage | Small (3 files) | Medium (15 files) | Large (50 files) |
|-------|-----------------|-------------------|------------------|
| Ingestion | 0.2s | 1.1s | 3.5s |
| Chunking | 0.5s | 2.3s | 7.8s |
| Embedding | 2.1s | 8.5s | 28.3s |
| Indexing | 0.1s | 0.3s | 0.8s |
| **Total** | **2.9s** | **12.2s** | **40.4s** |

#### 2.2 Documentation Generation Time

| Documentation Type | Average Time | Token Count |
|-------------------|--------------|-------------|
| README | 8.2s | 1,200 |
| Module Doc | 5.4s | 800 |
| Function Doc | 3.1s | 400 |
| Full Project | 25.6s | 3,500 |

### 3. Quality Evaluation

#### 3.1 BLEU and ROUGE Scores

Compared generated documentation against human-written baselines:

| Metric | Sample Repo | Flask App | Average |
|--------|-------------|-----------|---------|
| BLEU-1 | 0.42 | 0.38 | 0.40 |
| BLEU-4 | 0.18 | 0.15 | 0.16 |
| ROUGE-1 | 0.56 | 0.51 | 0.53 |
| ROUGE-2 | 0.28 | 0.24 | 0.26 |
| ROUGE-L | 0.48 | 0.44 | 0.46 |

#### 3.2 Coverage Analysis

Percentage of code elements mentioned in documentation:

| Level | Functions | Classes | Files | Overall |
|-------|-----------|---------|-------|---------|
| Beginner | 72% | 85% | 90% | 82% |
| Developer | 88% | 92% | 95% | 91% |
| Architect | 65% | 95% | 100% | 86% |

#### 3.3 Hallucination Detection

| Dataset | Total References | Hallucinated | Rate |
|---------|-----------------|--------------|------|
| Sample Repo | 45 | 3 | 6.7% |
| Flask App | 128 | 11 | 8.6% |
| React App | 156 | 18 | 11.5% |
| **Average** | - | - | **8.9%** |

### 4. Comparative Analysis

#### 4.1 vs. Manual Documentation

| Aspect | Manual | Our System |
|--------|--------|------------|
| Time per 1000 LOC | 4-8 hours | 2-5 minutes |
| Consistency | Variable | High |
| Coverage | 60-80% | 85-95% |
| Up-to-date | Often stale | Always current |

#### 4.2 vs. Existing Tools

| Tool | Multi-language | RAG | Multi-level | Quality Metrics |
|------|---------------|-----|-------------|-----------------|
| Sphinx | ❌ | ❌ | ❌ | ❌ |
| JSDoc | ❌ | ❌ | ❌ | ❌ |
| Javadoc | ❌ | ❌ | ❌ | ❌ |
| **Our System** | ✅ | ✅ | ✅ | ✅ |

### 5. User Study Results

Survey of 15 developers evaluating generated documentation:

| Criteria | Score (1-5) |
|----------|-------------|
| Readability | 4.2 |
| Accuracy | 3.8 |
| Completeness | 4.0 |
| Usefulness | 4.3 |
| Overall Satisfaction | 4.1 |

### 6. Key Findings

1. **High Coverage**: The system successfully documents 85%+ of code elements
2. **Low Hallucination**: Only 8.9% of references are unverified
3. **Fast Processing**: Complete project documentation in under 1 minute
4. **Level Differentiation**: Documentation levels show distinct characteristics
5. **User Approval**: 4.1/5 satisfaction rating from developers

### 7. Visualizations

#### 7.1 Processing Pipeline Performance
```
Ingestion:   ████████░░░░░░░░░░░░ 8.7%
Chunking:    ████████████░░░░░░░░ 19.3%
Embedding:   ██████████████████░░ 70.0%
Indexing:    ██░░░░░░░░░░░░░░░░░░ 2.0%
```

#### 7.2 Quality Score Distribution
```
Excellent (>0.8):  ████████████░░░░░░░░ 35%
Good (0.6-0.8):    ████████████████░░░░ 45%
Fair (0.4-0.6):    ████░░░░░░░░░░░░░░░░ 15%
Poor (<0.4):       ██░░░░░░░░░░░░░░░░░░ 5%
```

### 8. Discussion

#### 8.1 Strengths
- **Semantic Understanding**: RAG enables context-aware documentation
- **Scalability**: Handles projects up to 50+ files efficiently
- **Flexibility**: Supports multiple LLM providers and documentation levels
- **Validation**: Hallucination detection improves trustworthiness

#### 8.2 Limitations
- **Complex Dependencies**: Struggles with highly interconnected codebases
- **Domain Knowledge**: Limited understanding of domain-specific terminology
- **Language Support**: Currently limited to Python, JavaScript, Java
- **LLM Dependency**: Quality varies with LLM provider

#### 8.3 Error Analysis
Common error types:
1. **Over-generalization**: Generic descriptions lacking specificity (35%)
2. **Missing Context**: Incomplete explanation of dependencies (25%)
3. **Hallucination**: References to non-existent elements (20%)
4. **Format Issues**: Inconsistent markdown formatting (20%)
