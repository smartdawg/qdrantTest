"""
Data models and schemas for vector operations.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import numpy as np


@dataclass
class VectorEntry:
    """Individual record containing ID, named vectors, datetime payload, and metadata."""
    id: Union[str, int]
    dense_vector: List[float]  # 384 dimensions
    sparse_vector: Dict[int, float]  # Sparse indices with values
    datetime_payload: datetime
    content: str
    metadata: Optional[Dict[str, Any]] = None
    
    def to_qdrant_point(self) -> Dict[str, Any]:
        """Convert to Qdrant point format with single dense vector (temporarily simplified)."""
        return {
            "id": self.id,
            "vector": self.dense_vector,  # Use single vector for now
            "payload": {
                "datetime": self.datetime_payload.isoformat(),
                "content": self.content,
                **(self.metadata or {})
            }
        }


@dataclass
class SearchQuery:
    """Hybrid search request combining dense similarity, sparse keyword terms, and filters."""
    query_text: str
    dense_weight: float = 0.7  # Default 70% dense
    sparse_weight: float = 0.3  # Default 30% sparse
    datetime_filter: Optional[Dict[str, datetime]] = None  # {"from": datetime, "to": datetime}
    result_limit: int = 10
    metadata_filters: Optional[Dict[str, Any]] = None
    
    def validate(self) -> bool:
        """Validate query parameters."""
        if not self.query_text:
            return False
        if abs(self.dense_weight + self.sparse_weight - 1.0) > 0.001:
            return False
        if self.result_limit <= 0:
            return False
        return True


@dataclass
class SearchResult:
    """Search result with ID, score, content, and metadata."""
    id: Union[str, int]
    score: float
    content: str
    datetime_payload: datetime
    metadata: Optional[Dict[str, Any]] = None
    dense_score: Optional[float] = None
    sparse_score: Optional[float] = None
    
    @classmethod
    def from_qdrant_result(cls, result: Any) -> 'SearchResult':
        """Create SearchResult from Qdrant search result."""
        payload = result.payload
        return cls(
            id=result.id,
            score=result.score,
            content=payload.get("content", ""),
            datetime_payload=datetime.fromisoformat(payload.get("datetime")),
            metadata={k: v for k, v in payload.items() 
                     if k not in ["content", "datetime"]}
        )


@dataclass
class CollectionConfig:
    """Configuration for Qdrant collection with named vectors."""
    name: str = "hybrid_vectors"
    dense_vector_size: int = 384
    distance_metric: str = "Cosine"  # Cosine, Dot, Euclid
    sparse_vector_config: Optional[Dict[str, Any]] = None
    enable_payload_index: bool = True
    datetime_index: bool = True
    
    def to_qdrant_config(self) -> Dict[str, Any]:
        """Convert to Qdrant collection configuration."""
        from qdrant_client.http import models
        
        vectors_config = {
            "dense": models.VectorParams(
                size=self.dense_vector_size,
                distance=getattr(models.Distance, self.distance_metric.upper())
            ),
            "sparse": models.SparseVectorParams()
        }
        
        return {
            "collection_name": self.name,
            "vectors_config": vectors_config
        }


@dataclass 
class MockDataRecord:
    """Generated test data record for product reviews."""
    id: int
    content: str
    category: str
    rating: float
    timestamp: datetime
    
    def to_vector_entry(self, dense_vector: List[float], 
                       sparse_vector: Dict[int, float]) -> VectorEntry:
        """Convert to VectorEntry with computed vectors."""
        return VectorEntry(
            id=self.id,
            dense_vector=dense_vector,
            sparse_vector=sparse_vector,
            datetime_payload=self.timestamp,
            content=self.content,
            metadata={
                "category": self.category,
                "rating": self.rating
            }
        )