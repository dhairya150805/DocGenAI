"""
Backend Module for Generative Documentation Assistant
======================================================
Contains all core processing modules for the documentation generation pipeline.

Modules:
    - ingestion: Repository and folder parsing
    - chunking: Smart code chunking with AST parsing
    - embeddings: SentenceTransformers embedding generation
    - vector_store: FAISS vector storage and retrieval
    - retrieval: RAG retrieval pipeline
    - generation: LLM-based documentation generation
    - evaluation: BLEU/ROUGE quality metrics
    - diagram: Architecture diagram generation
"""

from .ingestion import GitHubIngester, LocalFolderIngester
from .chunking import CodeChunker
from .embeddings import EmbeddingGenerator
from .vector_store import FAISSVectorStore
from .retrieval import RAGRetriever
from .generation import DocumentationGenerator
from .tech_stack import extract_tech_stack

__all__ = [
    "GitHubIngester",
    "LocalFolderIngester",
    "CodeChunker",
    "EmbeddingGenerator",
    "FAISSVectorStore",
    "RAGRetriever",
    "DocumentationGenerator",
    "extract_tech_stack",
]
