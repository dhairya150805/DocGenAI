"""
Embedding Module for Generative Documentation Assistant
========================================================
Generates vector embeddings using SentenceTransformers.
Supports caching and batch processing for efficiency.
"""

import os
import json
import hashlib
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.schemas import CodeChunk

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Default model
DEFAULT_MODEL = "all-MiniLM-L6-v2"

# Cache directory
CACHE_DIR = Path(__file__).parent.parent / "storage" / "cache"


class EmbeddingGenerator:
    """
    Generates vector embeddings for code chunks using SentenceTransformers.
    
    Features:
    - Automatic model loading
    - Batch processing
    - Embedding caching
    - Multiple model support
    - Singleton model reuse across instances
    
    Attributes:
        model_name: Name of the SentenceTransformer model
        model: Loaded model instance
        cache_enabled: Whether to cache embeddings
        
    Example:
        >>> generator = EmbeddingGenerator()
        >>> chunks = [CodeChunk(...), CodeChunk(...)]
        >>> embedded_chunks = generator.embed_chunks(chunks)
        >>> print(embedded_chunks[0].embedding[:5])
    """

    # Class-level singleton: avoids reloading the heavy model on every request
    _shared_models: Dict[str, Any] = {}
    
    def __init__(
        self, 
        model_name: str = DEFAULT_MODEL,
        cache_enabled: bool = True,
        cache_dir: Optional[Path] = None
    ):
        """
        Initialize the embedding generator.
        
        Args:
            model_name: SentenceTransformer model name
            cache_enabled: Whether to cache embeddings
            cache_dir: Custom cache directory
        """
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "sentence-transformers is required for embeddings. "
                "Install with: pip install sentence-transformers"
            )
        
        self.model_name = model_name
        self.cache_enabled = cache_enabled
        self.cache_dir = cache_dir or CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Reuse already-loaded model (singleton per model_name)
        if model_name in EmbeddingGenerator._shared_models:
            self.model = EmbeddingGenerator._shared_models[model_name]
            logger.info(f"Reusing cached embedding model: {model_name}")
        else:
            import torch
            logger.info(f"Loading embedding model: {model_name}")
            try:
                self.model = SentenceTransformer(model_name, device="cpu", local_files_only=True)
            except Exception:
                logger.info("Local model not found, downloading from HuggingFace...")
                self.model = SentenceTransformer(model_name, device="cpu")
            EmbeddingGenerator._shared_models[model_name] = self.model
            logger.info(f"Model loaded and cached. Embedding dimension: {self.model.get_sentence_embedding_dimension()}")

        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        
        # Initialize cache
        self._cache: Dict[str, List[float]] = {}
        self._load_cache()
    
    def _get_cache_key(self, content: str) -> str:
        """Generate a cache key for content."""
        return hashlib.md5(f"{self.model_name}:{content}".encode()).hexdigest()
    
    def _get_cache_path(self) -> Path:
        """Get path to cache file."""
        return self.cache_dir / f"embeddings_{self.model_name.replace('/', '_')}.json"
    
    def _load_cache(self):
        """Load embedding cache from disk."""
        cache_path = self._get_cache_path()
        if cache_path.exists():
            try:
                with open(cache_path, 'r') as f:
                    self._cache = json.load(f)
                logger.info(f"Loaded {len(self._cache)} cached embeddings")
            except Exception as e:
                logger.warning(f"Failed to load cache: {e}")
                self._cache = {}
    
    def _save_cache(self):
        """Save embedding cache to disk."""
        if not self.cache_enabled:
            return
            
        cache_path = self._get_cache_path()
        try:
            with open(cache_path, 'w') as f:
                json.dump(self._cache, f)
            logger.debug("Cache saved")
        except Exception as e:
            logger.warning(f"Failed to save cache: {e}")
    
    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        # Check cache
        if self.cache_enabled:
            cache_key = self._get_cache_key(text)
            if cache_key in self._cache:
                return self._cache[cache_key]
        
        # Generate embedding
        embedding = self.model.encode(text, convert_to_numpy=True)
        embedding_list = embedding.tolist()
        
        # Cache result
        if self.cache_enabled:
            self._cache[cache_key] = embedding_list
        
        return embedding_list
    
    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            batch_size: Batch size for processing
            
        Returns:
            List of embedding vectors
        """
        embeddings = []
        texts_to_embed = []
        indices_to_embed = []
        
        # Check cache for each text
        for i, text in enumerate(texts):
            if self.cache_enabled:
                cache_key = self._get_cache_key(text)
                if cache_key in self._cache:
                    embeddings.append((i, self._cache[cache_key]))
                    continue
            
            texts_to_embed.append(text)
            indices_to_embed.append(i)
        
        # Generate embeddings for uncached texts
        if texts_to_embed:
            logger.info(f"Generating embeddings for {len(texts_to_embed)} texts...")
            
            new_embeddings = self.model.encode(
                texts_to_embed,
                batch_size=batch_size,
                show_progress_bar=True,
                convert_to_numpy=True
            )
            
            for idx, embedding in zip(indices_to_embed, new_embeddings):
                embedding_list = embedding.tolist()
                embeddings.append((idx, embedding_list))
                
                # Cache result
                if self.cache_enabled:
                    cache_key = self._get_cache_key(texts[idx])
                    self._cache[cache_key] = embedding_list
            
            # Save cache
            self._save_cache()
        
        # Sort by original index and extract embeddings
        embeddings.sort(key=lambda x: x[0])
        return [e[1] for e in embeddings]
    
    def embed_chunk(self, chunk: CodeChunk) -> CodeChunk:
        """
        Generate embedding for a code chunk.
        
        Args:
            chunk: CodeChunk to embed
            
        Returns:
            CodeChunk with embedding field populated
        """
        # Build embedding text from chunk content and metadata
        embed_text = self._build_embed_text(chunk)
        embedding = self.embed_text(embed_text)
        
        # Create new chunk with embedding
        chunk_dict = chunk.model_dump()
        chunk_dict['embedding'] = embedding
        return CodeChunk(**chunk_dict)
    
    def embed_chunks(
        self, 
        chunks: List[CodeChunk],
        batch_size: int = 32
    ) -> List[CodeChunk]:
        """
        Generate embeddings for multiple code chunks.
        
        Args:
            chunks: List of CodeChunks to embed
            batch_size: Batch size for processing
            
        Returns:
            List of CodeChunks with embeddings
        """
        # Build embedding texts
        texts = [self._build_embed_text(chunk) for chunk in chunks]
        
        # Generate embeddings
        embeddings = self.embed_texts(texts, batch_size)
        
        # Create new chunks with embeddings
        embedded_chunks = []
        for chunk, embedding in zip(chunks, embeddings):
            chunk_dict = chunk.model_dump()
            chunk_dict['embedding'] = embedding
            embedded_chunks.append(CodeChunk(**chunk_dict))
        
        logger.info(f"Embedded {len(embedded_chunks)} chunks")
        return embedded_chunks
    
    def _build_embed_text(self, chunk: CodeChunk) -> str:
        """
        Build text representation for embedding.
        
        Combines code content with metadata for richer embeddings.
        
        Args:
            chunk: CodeChunk to process
            
        Returns:
            Text for embedding
        """
        parts = []
        
        # Add chunk type and name
        if chunk.name:
            parts.append(f"{chunk.chunk_type}: {chunk.name}")
        
        # Add docstring if available
        if chunk.docstring:
            parts.append(f"Description: {chunk.docstring}")
        
        # Add file path for context
        parts.append(f"File: {chunk.file_path}")
        
        # Add code content
        parts.append(f"Code:\n{chunk.content}")
        
        return '\n'.join(parts)
    
    def compute_similarity(
        self, 
        query_embedding: List[float], 
        embeddings: List[List[float]]
    ) -> List[float]:
        """
        Compute cosine similarity between query and embeddings.
        
        Args:
            query_embedding: Query embedding vector
            embeddings: List of embedding vectors to compare
            
        Returns:
            List of similarity scores
        """
        query_np = np.array(query_embedding)
        embeddings_np = np.array(embeddings)
        
        # Normalize
        query_norm = query_np / np.linalg.norm(query_np)
        embeddings_norm = embeddings_np / np.linalg.norm(embeddings_np, axis=1, keepdims=True)
        
        # Compute cosine similarity
        similarities = np.dot(embeddings_norm, query_norm)
        
        return similarities.tolist()
    
    def get_dimension(self) -> int:
        """Get embedding dimension."""
        return self.embedding_dim
    
    def clear_cache(self):
        """Clear the embedding cache."""
        self._cache = {}
        cache_path = self._get_cache_path()
        if cache_path.exists():
            cache_path.unlink()
        logger.info("Cache cleared")


# Singleton instance for reuse
_generator_instance: Optional[EmbeddingGenerator] = None


def get_embedding_generator(
    model_name: str = DEFAULT_MODEL,
    cache_enabled: bool = True
) -> EmbeddingGenerator:
    """
    Get or create embedding generator instance.
    
    Args:
        model_name: Model name to use
        cache_enabled: Whether to enable caching
        
    Returns:
        EmbeddingGenerator instance
    """
    global _generator_instance
    
    if _generator_instance is None or _generator_instance.model_name != model_name:
        _generator_instance = EmbeddingGenerator(
            model_name=model_name,
            cache_enabled=cache_enabled
        )
    
    return _generator_instance


if __name__ == "__main__":
    # Test embedding generation
    generator = EmbeddingGenerator()
    
    # Test single text
    text = "def hello_world(): print('Hello, World!')"
    embedding = generator.embed_text(text)
    print(f"Embedding dimension: {len(embedding)}")
    print(f"First 5 values: {embedding[:5]}")
    
    # Test batch
    texts = [
        "def add(a, b): return a + b",
        "class Calculator: pass",
        "import numpy as np"
    ]
    embeddings = generator.embed_texts(texts)
    print(f"\nBatch embeddings: {len(embeddings)} x {len(embeddings[0])}")
    
    # Test similarity
    similarities = generator.compute_similarity(embeddings[0], embeddings)
    print(f"Similarities: {similarities}")
