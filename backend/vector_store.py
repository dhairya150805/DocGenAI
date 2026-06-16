"""
Vector Store Module for Generative Documentation Assistant
===========================================================
FAISS-based vector storage for efficient similarity search.
Supports persistence and incremental updates.
"""

import os
import json
import pickle
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
import logging
import numpy as np

try:
    import faiss
    FAISS_AVAILABLE = True
    faiss.omp_set_num_threads(1)
except ImportError:
    FAISS_AVAILABLE = False

import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.schemas import CodeChunk

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Default storage path
DEFAULT_STORAGE_PATH = Path(__file__).parent.parent / "storage" / "faiss_indexes"


class FAISSVectorStore:
    """
    FAISS-based vector store for code chunks.
    
    Features:
    - Efficient similarity search
    - Persistence to disk
    - Incremental updates
    - Metadata storage
    
    Attributes:
        dimension: Embedding dimension
        index: FAISS index
        chunks: Stored code chunks
        
    Example:
        >>> store = FAISSVectorStore(dimension=384)
        >>> store.add_chunks(embedded_chunks)
        >>> results = store.search("authentication function", top_k=5)
    """
    
    def __init__(
        self,
        dimension: int = 384,
        index_type: str = "flat",
        storage_path: Optional[Path] = None
    ):
        """
        Initialize FAISS vector store.
        
        Args:
            dimension: Embedding dimension
            index_type: Type of FAISS index ('flat', 'ivf', 'hnsw')
            storage_path: Path for persistence
        """
        if not FAISS_AVAILABLE:
            raise ImportError(
                "faiss-cpu is required for vector storage. "
                "Install with: pip install faiss-cpu"
            )
        
        self.dimension = dimension
        self.index_type = index_type
        self.storage_path = storage_path or DEFAULT_STORAGE_PATH
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize index
        self.index = self._create_index()
        
        # Store chunks with their IDs
        self.chunks: Dict[int, CodeChunk] = {}
        self.chunk_id_map: Dict[str, int] = {}  # Maps chunk.id to FAISS index
        self.next_id = 0
        
        # Metadata
        self.metadata = {
            "created_at": datetime.now().isoformat(),
            "dimension": dimension,
            "index_type": index_type,
            "total_chunks": 0
        }
        
        logger.info(f"Initialized FAISS vector store (dim={dimension}, type={index_type})")
    
    def _create_index(self) -> faiss.Index:
        """Create FAISS index based on type."""
        if self.index_type == "flat":
            # Exact search, good for small datasets
            base = faiss.IndexFlatL2(self.dimension)
            return faiss.IndexIDMap(base)
        
        elif self.index_type == "ivf":
            # Approximate search, good for large datasets
            quantizer = faiss.IndexFlatL2(self.dimension)
            nlist = 100  # Number of clusters
            index = faiss.IndexIVFFlat(quantizer, self.dimension, nlist)
            return faiss.IndexIDMap(index)
        
        elif self.index_type == "hnsw":
            # Hierarchical navigable small world graphs
            index = faiss.IndexHNSWFlat(self.dimension, 32)
            return faiss.IndexIDMap(index)
        
        else:
            logger.warning(f"Unknown index type {self.index_type}, using flat")
            base = faiss.IndexFlatL2(self.dimension)
            return faiss.IndexIDMap(base)
    
    def add_chunks(self, chunks: List[CodeChunk]) -> List[int]:
        """
        Add code chunks to the vector store.
        
        Args:
            chunks: List of CodeChunks with embeddings
            
        Returns:
            List of assigned IDs
        """
        if not chunks:
            return []
        
        # Validate embeddings
        valid_chunks = []
        for chunk in chunks:
            if chunk.embedding is None:
                logger.warning(f"Chunk {chunk.id} has no embedding, skipping")
                continue
            if len(chunk.embedding) != self.dimension:
                logger.warning(
                    f"Chunk {chunk.id} has wrong dimension "
                    f"({len(chunk.embedding)} vs {self.dimension}), skipping"
                )
                continue
            valid_chunks.append(chunk)
        
        if not valid_chunks:
            return []
        
        # Convert embeddings to numpy array
        embeddings = np.array(
            [chunk.embedding for chunk in valid_chunks],
            dtype=np.float32
        )
        
        # Train index if needed (for IVF)
        if self.index_type == "ivf" and not self.index.is_trained:
            logger.info("Training IVF index...")
            self.index.train(embeddings)
        
        # Add to index
        start_id = self.next_id
        ids = np.arange(start_id, start_id + len(valid_chunks), dtype=np.int64)
        
        if hasattr(self.index, 'add_with_ids'):
            self.index.add_with_ids(embeddings, ids)
        else:
            self.index.add(embeddings)
        
        # Store chunks
        assigned_ids = []
        for i, chunk in enumerate(valid_chunks):
            idx = start_id + i
            self.chunks[idx] = chunk
            self.chunk_id_map[chunk.id] = idx
            assigned_ids.append(idx)
        
        self.next_id = start_id + len(valid_chunks)
        self.metadata["total_chunks"] = len(self.chunks)
        
        logger.info(f"Added {len(valid_chunks)} chunks to vector store")
        return assigned_ids
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_func: Optional[callable] = None
    ) -> List[Tuple[CodeChunk, float]]:
        """
        Search for similar chunks.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            filter_func: Optional filter function
            
        Returns:
            List of (CodeChunk, distance) tuples
        """
        if self.index.ntotal == 0:
            logger.warning("Vector store is empty")
            return []
        
        # Convert to numpy
        query = np.array([query_embedding], dtype=np.float32)
        
        # Search
        k = min(top_k * 3, self.index.ntotal)  # Get extra for filtering
        distances, indices = self.index.search(query, k)
        
        # Get chunks
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0:  # Invalid index
                continue
            
            chunk = self.chunks.get(int(idx))
            if chunk is None:
                continue
            
            # Apply filter
            if filter_func and not filter_func(chunk):
                continue
            
            # Convert L2 distance to similarity score (0-1)
            similarity = 1 / (1 + dist)
            results.append((chunk, similarity))
            
            if len(results) >= top_k:
                break
        
        return results
    
    def search_by_text(
        self,
        query_text: str,
        embedding_generator,
        top_k: int = 5
    ) -> List[Tuple[CodeChunk, float]]:
        """
        Search using text query.
        
        Args:
            query_text: Text query
            embedding_generator: EmbeddingGenerator instance
            top_k: Number of results
            
        Returns:
            List of (CodeChunk, score) tuples
        """
        query_embedding = embedding_generator.embed_text(query_text)
        return self.search(query_embedding, top_k)
    
    def get_chunk(self, chunk_id: str) -> Optional[CodeChunk]:
        """Get chunk by its original ID."""
        idx = self.chunk_id_map.get(chunk_id)
        if idx is not None:
            return self.chunks.get(idx)
        return None
    
    def get_all_chunks(self) -> List[CodeChunk]:
        """Get all stored chunks."""
        return list(self.chunks.values())
    
    def remove_chunk(self, chunk_id: str) -> bool:
        """
        Remove a chunk from the store.
        
        Note: FAISS doesn't support direct removal, so we mark it as removed.
        """
        idx = self.chunk_id_map.get(chunk_id)
        if idx is not None:
            del self.chunks[idx]
            del self.chunk_id_map[chunk_id]
            self.metadata["total_chunks"] = len(self.chunks)
            return True
        return False
    
    def clear(self):
        """Clear all data from the store."""
        self.index = self._create_index()
        self.chunks = {}
        self.chunk_id_map = {}
        self.next_id = 0
        self.metadata["total_chunks"] = 0
        logger.info("Vector store cleared")
    
    def save(self, name: str = "default"):
        """
        Save vector store to disk.
        
        Args:
            name: Name for the saved index
        """
        index_path = self.storage_path / f"{name}.faiss"
        chunks_path = self.storage_path / f"{name}_chunks.pkl"
        metadata_path = self.storage_path / f"{name}_metadata.json"
        
        # Save FAISS index
        faiss.write_index(self.index, str(index_path))
        
        # Save chunks
        with open(chunks_path, 'wb') as f:
            pickle.dump({
                'chunks': self.chunks,
                'chunk_id_map': self.chunk_id_map,
                'next_id': self.next_id
            }, f)
        
        # Save metadata
        self.metadata["last_saved"] = datetime.now().isoformat()
        with open(metadata_path, 'w') as f:
            json.dump(self.metadata, f, indent=2)
        
        logger.info(f"Saved vector store to {self.storage_path / name}")
    
    def load(self, name: str = "default") -> bool:
        """
        Load vector store from disk.
        
        Args:
            name: Name of the saved index
            
        Returns:
            True if loaded successfully
        """
        index_path = self.storage_path / f"{name}.faiss"
        chunks_path = self.storage_path / f"{name}_chunks.pkl"
        metadata_path = self.storage_path / f"{name}_metadata.json"
        
        if not index_path.exists():
            logger.warning(f"Index not found: {index_path}")
            return False
        
        try:
            # Load FAISS index
            self.index = faiss.read_index(str(index_path))
            
            # Load chunks
            with open(chunks_path, 'rb') as f:
                data = pickle.load(f)
                self.chunks = data['chunks']
                self.chunk_id_map = data['chunk_id_map']
                self.next_id = data['next_id']
            
            # Load metadata
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    self.metadata = json.load(f)
            
            logger.info(
                f"Loaded vector store: {len(self.chunks)} chunks, "
                f"{self.index.ntotal} vectors"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to load vector store: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics."""
        return {
            "total_chunks": len(self.chunks),
            "total_vectors": self.index.ntotal,
            "dimension": self.dimension,
            "index_type": self.index_type,
            "is_trained": getattr(self.index, 'is_trained', True),
            **self.metadata
        }


def create_vector_store(
    dimension: int = 384,
    index_type: str = "flat",
    load_existing: Optional[str] = None
) -> FAISSVectorStore:
    """
    Create or load a vector store.
    
    Args:
        dimension: Embedding dimension
        index_type: FAISS index type
        load_existing: Name of existing index to load
        
    Returns:
        FAISSVectorStore instance
    """
    store = FAISSVectorStore(dimension=dimension, index_type=index_type)
    
    if load_existing:
        store.load(load_existing)
    
    return store


if __name__ == "__main__":
    # Test vector store
    import numpy as np
    
    # Create store
    store = FAISSVectorStore(dimension=384)
    
    # Create test chunks with random embeddings
    test_chunks = []
    for i in range(10):
        chunk = CodeChunk(
            id=f"chunk_{i}",
            content=f"def function_{i}(): pass",
            file_path=f"test_{i}.py",
            start_line=1,
            end_line=1,
            language="python",
            embedding=np.random.rand(384).tolist()
        )
        test_chunks.append(chunk)
    
    # Add chunks
    ids = store.add_chunks(test_chunks)
    print(f"Added {len(ids)} chunks")
    
    # Search
    query = np.random.rand(384).tolist()
    results = store.search(query, top_k=3)
    print(f"\nSearch results:")
    for chunk, score in results:
        print(f"  {chunk.id}: {score:.4f}")
    
    # Save and load
    store.save("test_index")
    
    new_store = FAISSVectorStore(dimension=384)
    new_store.load("test_index")
    print(f"\nLoaded store: {new_store.get_stats()}")
