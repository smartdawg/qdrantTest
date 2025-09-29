"""
Configuration for Hybrid Search App.
"""

import os
from typing import Dict, Any


class HybridSearchConfig:
    """Configuration settings for hybrid search app."""
    
    # Qdrant connection settings
    QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT = int(os.getenv("QDRANT_PORT", 6333))
    QDRANT_EMBEDDED = os.getenv("QDRANT_EMBEDDED", "false").lower() == "true"
    
    # FastEmbed model settings (same as collection creator for consistency)
    DENSE_MODEL_NAME = os.getenv("DENSE_MODEL_NAME", "BAAI/bge-small-en-v1.5")
    SPARSE_MODEL_NAME = os.getenv("SPARSE_MODEL_NAME", "prithivida/Splade_PP_en_v1")
    
    # Search settings
    DEFAULT_COLLECTION_NAME = os.getenv("DEFAULT_COLLECTION_NAME", "hybrid_vectors")
    DEFAULT_DENSE_WEIGHT = float(os.getenv("DEFAULT_DENSE_WEIGHT", 0.7))
    DEFAULT_SPARSE_WEIGHT = float(os.getenv("DEFAULT_SPARSE_WEIGHT", 0.3))
    DEFAULT_RESULT_LIMIT = int(os.getenv("DEFAULT_RESULT_LIMIT", 10))
    
    # RRF settings
    RRF_K = int(os.getenv("RRF_K", 60))
    
    # Performance settings
    SEARCH_TIMEOUT_MS = int(os.getenv("SEARCH_TIMEOUT_MS", 500))
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", 100))
    
    # Vector operation settings
    DENSE_VECTOR_SIZE = int(os.getenv("DENSE_VECTOR_SIZE", 384))
    MAX_SPARSE_INDICES = int(os.getenv("MAX_SPARSE_INDICES", 10000))
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "qdrant": {
                "host": cls.QDRANT_HOST,
                "port": cls.QDRANT_PORT,
                "embedded": cls.QDRANT_EMBEDDED
            },
            "models": {
                "dense_model": cls.DENSE_MODEL_NAME,
                "sparse_model": cls.SPARSE_MODEL_NAME,
                "dense_vector_size": cls.DENSE_VECTOR_SIZE
            },
            "search": {
                "default_collection": cls.DEFAULT_COLLECTION_NAME,
                "default_dense_weight": cls.DEFAULT_DENSE_WEIGHT,
                "default_sparse_weight": cls.DEFAULT_SPARSE_WEIGHT,
                "default_result_limit": cls.DEFAULT_RESULT_LIMIT,
                "rrf_k": cls.RRF_K,
                "timeout_ms": cls.SEARCH_TIMEOUT_MS
            },
            "operations": {
                "batch_size": cls.BATCH_SIZE,
                "max_sparse_indices": cls.MAX_SPARSE_INDICES
            }
        }
    
    @classmethod
    def validate_weights(cls, dense_weight: float, sparse_weight: float) -> bool:
        """Validate that weights sum to approximately 1.0."""
        return abs(dense_weight + sparse_weight - 1.0) < 0.001