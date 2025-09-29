"""
Configuration for Collection Creator App.
"""

import os
from typing import Dict, Any


class CollectionCreatorConfig:
    """Configuration settings for collection creator."""
    
    # Qdrant connection settings
    QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT = int(os.getenv("QDRANT_PORT", 6333))
    QDRANT_EMBEDDED = os.getenv("QDRANT_EMBEDDED", "false").lower() == "true"
    
    # FastEmbed model settings
    DENSE_MODEL_NAME = os.getenv("DENSE_MODEL_NAME", "BAAI/bge-small-en-v1.5")
    SPARSE_MODEL_NAME = os.getenv("SPARSE_MODEL_NAME", "prithivida/Splade_PP_en_v1")
    
    # Collection settings
    DEFAULT_COLLECTION_NAME = os.getenv("DEFAULT_COLLECTION_NAME", "hybrid_vectors")
    DENSE_VECTOR_SIZE = int(os.getenv("DENSE_VECTOR_SIZE", 384))
    DISTANCE_METRIC = os.getenv("DISTANCE_METRIC", "Cosine")
    
    # Data generation settings
    DEFAULT_DATA_COUNT = int(os.getenv("DEFAULT_DATA_COUNT", 1000))
    DEFAULT_MONTHS_SPAN = int(os.getenv("DEFAULT_MONTHS_SPAN", 12))
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", 100))
    
    # Performance settings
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
                "dense_vector_size": cls.DENSE_VECTOR_SIZE,
                "distance_metric": cls.DISTANCE_METRIC
            },
            "collection": {
                "default_name": cls.DEFAULT_COLLECTION_NAME,
                "batch_size": cls.BATCH_SIZE
            },
            "data_generation": {
                "default_count": cls.DEFAULT_DATA_COUNT,
                "default_months_span": cls.DEFAULT_MONTHS_SPAN,
                "max_sparse_indices": cls.MAX_SPARSE_INDICES
            }
        }