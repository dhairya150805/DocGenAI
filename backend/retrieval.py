"""
Retrieval Module for Generative Documentation Assistant
========================================================
RAG (Retrieval Augmented Generation) retrieval pipeline.
Fetches relevant code chunks for documentation generation.
"""

from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
import logging

import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.schemas import CodeChunk, RetrievalResult
from backend.vector_store import FAISSVectorStore
from backend.embeddings import EmbeddingGenerator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RAGRetriever:
    """
    Retrieval-Augmented Generation retriever for code documentation.
    
    Combines vector similarity search with contextual augmentation
    to provide relevant code context for LLM-based documentation generation.
    
    Features:
    - Semantic similarity search
    - Multi-query retrieval
    - Context window building
    - Relevance filtering
    
    Attributes:
        vector_store: FAISS vector store instance
        embedding_generator: Embedding generator instance
        
    Example:
        >>> retriever = RAGRetriever(vector_store, embedding_generator)
        >>> result = retriever.retrieve("How does authentication work?", top_k=5)
        >>> print(result.context)
    """
    
    def __init__(
        self,
        vector_store: FAISSVectorStore,
        embedding_generator: EmbeddingGenerator,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the RAG retriever.
        
        Args:
            vector_store: FAISS vector store with indexed chunks
            embedding_generator: Embedding generator for queries
            config: Optional configuration dictionary
        """
        self.vector_store = vector_store
        self.embedding_generator = embedding_generator
        
        self.config = {
            "default_top_k": 8,
            "max_context_length": 6000,
            "min_relevance_score": 0.2,
            "include_file_context": True,
            "dedup_threshold": 0.90,
            **(config or {})
        }
        logger.info(f"RAGRetriever initialized: top_k={self.config['default_top_k']}, max_context={self.config['max_context_length']}")

    
    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_language: Optional[str] = None,
        filter_file: Optional[str] = None,
        filter_type: Optional[str] = None
    ) -> RetrievalResult:
        """
        Retrieve relevant code chunks for a query.
        
        Args:
            query: Natural language query
            top_k: Number of chunks to retrieve
            filter_language: Filter by programming language
            filter_file: Filter by file path
            filter_type: Filter by chunk type (function, class, etc.)
            
        Returns:
            RetrievalResult with chunks and context
        """
        top_k = top_k or self.config["default_top_k"]
        
        # Generate query embedding
        query_embedding = self.embedding_generator.embed_text(query)
        
        # Build filter function
        filter_func = self._build_filter(filter_language, filter_file, filter_type)
        
        # Search vector store
        results = self.vector_store.search(
            query_embedding,
            top_k=top_k * 2,  # Get extra for filtering
            filter_func=filter_func
        )
        
        # Filter by relevance score
        filtered_results = [
            (chunk, score) for chunk, score in results
            if score >= self.config["min_relevance_score"]
        ][:top_k]
        
        # Deduplicate similar chunks
        deduped_results = self._deduplicate(filtered_results)
        
        # Build context string
        context = self._build_context(deduped_results)
        
        return RetrievalResult(
            chunks=[chunk for chunk, _ in deduped_results],
            query=query,
            scores=[score for _, score in deduped_results],
            context=context
        )
    
    def retrieve_for_file(
        self,
        file_path: str,
        top_k: int = 10
    ) -> RetrievalResult:
        """
        Retrieve all chunks for a specific file.
        
        Args:
            file_path: Path to the file
            top_k: Maximum chunks to return
            
        Returns:
            RetrievalResult with file's chunks
        """
        # Get all chunks for this file
        all_chunks = self.vector_store.get_all_chunks()
        file_chunks = [
            chunk for chunk in all_chunks
            if chunk.file_path == file_path or file_path in chunk.file_path
        ]
        
        # Sort by line number
        file_chunks.sort(key=lambda c: c.start_line)
        
        # Limit
        file_chunks = file_chunks[:top_k]
        
        # Build context
        context = self._build_context([(c, 1.0) for c in file_chunks])
        
        return RetrievalResult(
            chunks=file_chunks,
            query=f"file:{file_path}",
            scores=[1.0] * len(file_chunks),
            context=context
        )
    
    def retrieve_for_function(
        self,
        function_name: str,
        include_related: bool = True
    ) -> RetrievalResult:
        """
        Retrieve chunks for a specific function.
        
        Args:
            function_name: Name of the function
            include_related: Include related functions
            
        Returns:
            RetrievalResult with function chunks
        """
        # Direct search for function
        query = f"function {function_name}"
        result = self.retrieve(query, filter_type="function")
        
        if include_related and result.chunks:
            # Get the file and find related chunks
            main_chunk = result.chunks[0]
            file_result = self.retrieve_for_file(main_chunk.file_path)
            
            # Combine results, prioritizing the main function
            seen_ids = {main_chunk.id}
            additional = [
                c for c in file_result.chunks
                if c.id not in seen_ids
            ][:3]
            
            result.chunks.extend(additional)
            result.context = self._build_context(
                [(c, 1.0) for c in result.chunks]
            )
        
        return result
    
    def retrieve_for_class(
        self,
        class_name: str,
        include_methods: bool = True
    ) -> RetrievalResult:
        """
        Retrieve chunks for a specific class.
        
        Args:
            class_name: Name of the class
            include_methods: Include class methods
            
        Returns:
            RetrievalResult with class chunks
        """
        query = f"class {class_name}"
        result = self.retrieve(query, filter_type="class")
        
        if include_methods and result.chunks:
            # Find methods of this class
            class_chunk = result.chunks[0]
            all_chunks = self.vector_store.get_all_chunks()
            
            methods = [
                c for c in all_chunks
                if c.file_path == class_chunk.file_path
                and c.chunk_type == "method"
                and c.name and c.name.startswith(f"{class_name}.")
            ]
            
            result.chunks.extend(methods)
            result.context = self._build_context(
                [(c, 1.0) for c in result.chunks]
            )
        
        return result
    
    def retrieve_multi_query(
        self,
        queries: List[str],
        top_k_per_query: int = 3
    ) -> RetrievalResult:
        """
        Retrieve using multiple queries and combine results.
        Batch-embeds all queries at once for speed.
        
        Args:
            queries: List of queries
            top_k_per_query: Results per query
            
        Returns:
            Combined RetrievalResult
        """
        all_chunks = []
        all_scores = []
        seen_ids = set()
        
        # Batch-embed all queries at once (much faster than one-by-one)
        query_embeddings = self.embedding_generator.embed_texts(queries)
        
        for query, q_emb in zip(queries, query_embeddings):
            # Build filter function
            filter_func = None
            
            # Search vector store with pre-computed embedding
            results = self.vector_store.search(
                q_emb,
                top_k=top_k_per_query * 2,
                filter_func=filter_func
            )
            
            # Filter by relevance score
            filtered_results = [
                (chunk, score) for chunk, score in results
                if score >= self.config["min_relevance_score"]
            ][:top_k_per_query]
            
            for chunk, score in filtered_results:
                if chunk.id not in seen_ids:
                    all_chunks.append(chunk)
                    all_scores.append(score)
                    seen_ids.add(chunk.id)
        
        # Sort by score
        sorted_results = sorted(
            zip(all_chunks, all_scores),
            key=lambda x: x[1],
            reverse=True
        )
        
        chunks = [c for c, _ in sorted_results]
        scores = [s for _, s in sorted_results]
        context = self._build_context(sorted_results)
        
        return RetrievalResult(
            chunks=chunks,
            query=" | ".join(queries),
            scores=scores,
            context=context
        )
    
    def _build_filter(
        self,
        language: Optional[str],
        file_path: Optional[str],
        chunk_type: Optional[str]
    ) -> Optional[callable]:
        """Build filter function from criteria."""
        if not any([language, file_path, chunk_type]):
            return None
        
        def filter_func(chunk: CodeChunk) -> bool:
            if language and chunk.language != language:
                return False
            if file_path and file_path not in chunk.file_path:
                return False
            if chunk_type and chunk.chunk_type != chunk_type:
                return False
            return True
        
        return filter_func
    
    def _deduplicate(
        self,
        results: List[Tuple[CodeChunk, float]]
    ) -> List[Tuple[CodeChunk, float]]:
        """Remove near-duplicate chunks."""
        if len(results) <= 1:
            return results
        
        deduped = [results[0]]
        
        for chunk, score in results[1:]:
            is_duplicate = False
            
            for existing_chunk, _ in deduped:
                # Check content similarity
                if self._content_similarity(chunk.content, existing_chunk.content) > self.config["dedup_threshold"]:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                deduped.append((chunk, score))
        
        return deduped
    
    def _content_similarity(self, text1: str, text2: str) -> float:
        """Calculate simple content similarity."""
        # Use Jaccard similarity on words
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0
    
    def _build_context(
        self,
        results: List[Tuple[CodeChunk, float]]
    ) -> str:
        """
        Build context string from retrieved chunks.
        
        Args:
            results: List of (chunk, score) tuples
            
        Returns:
            Formatted context string
        """
        context_parts = []
        total_length = 0
        max_length = self.config["max_context_length"]
        
        for chunk, score in results:
            # Format chunk
            chunk_text = self._format_chunk(chunk, score)
            chunk_length = len(chunk_text)
            
            # Check if we have room
            if total_length + chunk_length > max_length:
                # Truncate last chunk if needed
                remaining = max_length - total_length
                if remaining > 200:  # Only add if meaningful
                    chunk_text = chunk_text[:remaining] + "\n... (truncated)"
                    context_parts.append(chunk_text)
                break
            
            context_parts.append(chunk_text)
            total_length += chunk_length
        
        return "\n\n---\n\n".join(context_parts)
    
    def _format_chunk(self, chunk: CodeChunk, score: float) -> str:
        """Format a single chunk for context."""
        parts = [
            f"**File:** {chunk.file_path}",
            f"**Type:** {chunk.chunk_type}",
        ]
        
        if chunk.name:
            parts.append(f"**Name:** {chunk.name}")
        
        parts.append(f"**Lines:** {chunk.start_line}-{chunk.end_line}")
        parts.append(f"**Relevance:** {score:.2f}")
        
        if chunk.docstring:
            parts.append(f"**Description:** {chunk.docstring}")
        
        parts.append(f"\n```{chunk.language}\n{chunk.content}\n```")
        
        return "\n".join(parts)
    
    def get_project_overview(self) -> Dict[str, Any]:
        """
        Get overview of indexed project.
        
        Returns:
            Dictionary with project statistics
        """
        chunks = self.vector_store.get_all_chunks()
        
        # Aggregate statistics
        files = set()
        languages = {}
        chunk_types = {}
        functions = []
        classes = []
        
        for chunk in chunks:
            files.add(chunk.file_path)
            
            lang = chunk.language
            languages[lang] = languages.get(lang, 0) + 1
            
            ctype = chunk.chunk_type
            chunk_types[ctype] = chunk_types.get(ctype, 0) + 1
            
            if chunk.chunk_type == "function" and chunk.name:
                functions.append(chunk.name)
            elif chunk.chunk_type == "class" and chunk.name:
                classes.append(chunk.name)
        
        return {
            "total_chunks": len(chunks),
            "total_files": len(files),
            "files": list(files),
            "languages": languages,
            "chunk_types": chunk_types,
            "functions": functions[:50],  # Limit list size
            "classes": classes[:50]
        }


if __name__ == "__main__":
    # Test retrieval (requires indexed data)
    print("RAGRetriever module loaded successfully")
    print("Use with FAISSVectorStore and EmbeddingGenerator")
