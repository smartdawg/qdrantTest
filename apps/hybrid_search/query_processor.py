"""
Query processor for handling and validating search queries with weighting.
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from shared.models import SearchQuery, VectorEntry
from shared.utils import validate_vector_dimensions, validate_sparse_vector
from apps.collection_creator.vector_processor import FastEmbedVectorProcessor

logger = logging.getLogger(__name__)


class QueryProcessor:
    """Processes and validates search queries with weighting and filtering."""
    
    def __init__(self):
        self.vector_processor: Optional[FastEmbedVectorProcessor] = None
    
    def _ensure_vector_processor(self):
        """Lazy initialization of FastEmbed processor."""
        if self.vector_processor is None:
            logger.info("Initializing FastEmbed processor for query processing")
            self.vector_processor = FastEmbedVectorProcessor(
                dense_model_name="BAAI/bge-small-en-v1.5",
                sparse_model_name="prithivida/Splade_PP_en_v1"
            )
    
    def process_query(self, query: SearchQuery) -> Dict[str, Any]:
        """Process search query into vectorized format."""
        logger.info(f"Processing search query: {query.query_text[:100]}...")
        
        # Validate query
        if not query.validate():
            raise ValueError("Invalid search query parameters")
        
        try:
            self._ensure_vector_processor()
            
            # Generate vectors for query text
            dense_vector, sparse_vector = self.vector_processor.process_text(query.query_text)
            
            # Build Qdrant filter conditions
            filter_conditions = self._build_filter_conditions(query)
            
            processed_query = {
                "query_text": query.query_text,
                "dense_vector": dense_vector,
                "sparse_vector": sparse_vector,
                "dense_weight": query.dense_weight,
                "sparse_weight": query.sparse_weight,
                "result_limit": query.result_limit,
                "filter_conditions": filter_conditions,
                "datetime_filter": query.datetime_filter,
                "metadata_filters": query.metadata_filters
            }
            
            logger.info("Query processed successfully")
            return processed_query
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            raise
    
    def _build_filter_conditions(self, query: SearchQuery) -> Optional[Dict[str, Any]]:
        """Build Qdrant filter conditions from query parameters."""
        conditions = []
        
        # Datetime filters
        if query.datetime_filter:
            datetime_conditions = []
            
            if "from" in query.datetime_filter:
                datetime_conditions.append({
                    "key": "datetime",
                    "range": {"gte": query.datetime_filter["from"].isoformat()}
                })
            
            if "to" in query.datetime_filter:
                datetime_conditions.append({
                    "key": "datetime", 
                    "range": {"lte": query.datetime_filter["to"].isoformat()}
                })
            
            conditions.extend(datetime_conditions)
        
        # Metadata filters
        if query.metadata_filters:
            for key, value in query.metadata_filters.items():
                if isinstance(value, (str, int, float, bool)):
                    conditions.append({
                        "key": key,
                        "match": {"value": value}
                    })
                elif isinstance(value, dict) and "range" in value:
                    conditions.append({
                        "key": key,
                        "range": value["range"]
                    })
        
        if not conditions:
            return None
        
        # Build filter structure
        if len(conditions) == 1:
            return {"must": [conditions[0]]}
        else:
            return {"must": conditions}
    
    def validate_search_parameters(self, dense_weight: float, sparse_weight: float,
                                 result_limit: int) -> bool:
        """Validate search parameters."""
        if not (0 <= dense_weight <= 1):
            logger.error(f"Invalid dense weight: {dense_weight}")
            return False
        
        if not (0 <= sparse_weight <= 1):
            logger.error(f"Invalid sparse weight: {sparse_weight}")
            return False
        
        if abs(dense_weight + sparse_weight - 1.0) > 0.001:
            logger.error(f"Weights don't sum to 1.0: {dense_weight} + {sparse_weight}")
            return False
        
        if result_limit <= 0 or result_limit > 1000:
            logger.error(f"Invalid result limit: {result_limit}")
            return False
        
        return True
    
    def parse_datetime_filter(self, datetime_str: str) -> datetime:
        """Parse datetime string into datetime object."""
        try:
            # Support multiple datetime formats
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
                "%Y/%m/%d %H:%M:%S",
                "%Y/%m/%d %H:%M",
                "%Y/%m/%d"
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(datetime_str, fmt)
                except ValueError:
                    continue
            
            # Try ISO format
            return datetime.fromisoformat(datetime_str)
            
        except Exception as e:
            logger.error(f"Failed to parse datetime '{datetime_str}': {e}")
            raise ValueError(f"Invalid datetime format: {datetime_str}")
    
    def build_search_query(self, query_text: str,
                          dense_weight: float = 0.7,
                          sparse_weight: float = 0.3,
                          result_limit: int = 10,
                          from_date: Optional[str] = None,
                          to_date: Optional[str] = None,
                          category: Optional[str] = None,
                          min_rating: Optional[float] = None) -> SearchQuery:
        """Build SearchQuery object from parameters."""
        
        # Parse datetime filters
        datetime_filter = {}
        if from_date:
            datetime_filter["from"] = self.parse_datetime_filter(from_date)
        if to_date:
            datetime_filter["to"] = self.parse_datetime_filter(to_date)
        
        # Build metadata filters
        metadata_filters = {}
        if category:
            metadata_filters["category"] = category
        if min_rating is not None:
            metadata_filters["rating"] = {"range": {"gte": min_rating}}
        
        query = SearchQuery(
            query_text=query_text,
            dense_weight=dense_weight,
            sparse_weight=sparse_weight,
            result_limit=result_limit,
            datetime_filter=datetime_filter if datetime_filter else None,
            metadata_filters=metadata_filters if metadata_filters else None
        )
        
        if not query.validate():
            raise ValueError("Invalid search query parameters")
        
        return query
    
    def suggest_query_improvements(self, query_text: str) -> List[str]:
        """Suggest improvements for search queries."""
        suggestions = []
        
        if len(query_text.strip()) < 3:
            suggestions.append("Query too short - add more descriptive terms")
        
        if len(query_text.strip()) > 200:
            suggestions.append("Query very long - consider using key terms only")
        
        if not any(char.isalpha() for char in query_text):
            suggestions.append("Query contains no letters - add descriptive words")
        
        # Check for common search patterns
        words = query_text.lower().split()
        if len(words) == 1:
            suggestions.append("Single word search - consider adding context words")
        
        if any(word in ["good", "bad", "best", "worst"] for word in words):
            suggestions.append("Quality terms detected - hybrid search will find semantic matches")
        
        return suggestions
    
    def get_query_info(self) -> Dict[str, Any]:
        """Get information about query processing capabilities."""
        return {
            "supported_datetime_formats": [
                "YYYY-MM-DD HH:MM:SS",
                "YYYY-MM-DD HH:MM", 
                "YYYY-MM-DD",
                "YYYY/MM/DD HH:MM:SS",
                "YYYY/MM/DD HH:MM",
                "YYYY/MM/DD",
                "ISO format (YYYY-MM-DDTHH:MM:SS)"
            ],
            "supported_filters": [
                "datetime range (from/to)",
                "category exact match",
                "rating range (min/max)",
                "custom metadata fields"
            ],
            "weight_constraints": {
                "dense_weight": "0.0 to 1.0",
                "sparse_weight": "0.0 to 1.0", 
                "total": "must sum to 1.0"
            },
            "result_limits": "1 to 1000 results",
            "models": {
                "dense": "BAAI/bge-small-en-v1.5",
                "sparse": "prithivida/Splade_PP_en_v1"
            }
        }