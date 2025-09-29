"""
Vector CRUD operations for the hybrid search app.
"""

import logging
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from qdrant_client.http import models

from shared.models import VectorEntry, SearchResult
from shared.qdrant_client import QdrantConnectionManager
from shared.utils import validate_vector_dimensions, validate_sparse_vector

logger = logging.getLogger(__name__)


class VectorOperations:
    """Handles CRUD operations for vectors in Qdrant collections."""
    
    def __init__(self, connection_manager: QdrantConnectionManager):
        self.connection_manager = connection_manager
        self.client = connection_manager.get_client()
    
    def add_vector(self, collection_name: str, vector_entry: VectorEntry) -> bool:
        """Add new vector to collection."""
        logger.info(f"Adding vector {vector_entry.id} to collection '{collection_name}'")
        
        try:
            # Validate vector dimensions
            if not validate_vector_dimensions(vector_entry.dense_vector, 384):
                logger.error(f"Invalid dense vector dimensions: {len(vector_entry.dense_vector)}")
                return False
            
            # Convert to Qdrant point format
            point_data = vector_entry.to_qdrant_point()
            point = models.PointStruct(**point_data)
            
            # Upsert single point
            self.client.upsert(
                collection_name=collection_name,
                points=[point]
            )
            
            logger.info(f"Successfully added vector {vector_entry.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add vector {vector_entry.id}: {e}")
            return False
    
    def update_vector(self, collection_name: str, vector_entry: VectorEntry) -> bool:
        """Update existing vector by ID."""
        logger.info(f"Updating vector {vector_entry.id} in collection '{collection_name}'")
        
        try:
            # Check if vector exists
            if not self.get_vector_by_id(collection_name, vector_entry.id):
                logger.error(f"Vector {vector_entry.id} not found for update")
                return False
            
            # Validate vector dimensions
            if not validate_vector_dimensions(vector_entry.dense_vector, 384):
                logger.error(f"Invalid dense vector dimensions: {len(vector_entry.dense_vector)}")
                return False
            
            # Convert to Qdrant point format
            point_data = vector_entry.to_qdrant_point()
            point = models.PointStruct(**point_data)
            
            # Upsert (update) point
            self.client.upsert(
                collection_name=collection_name,
                points=[point]
            )
            
            logger.info(f"Successfully updated vector {vector_entry.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update vector {vector_entry.id}: {e}")
            return False
    
    def delete_vector(self, collection_name: str, vector_id: Union[str, int], 
                     confirm: bool = True) -> bool:
        """Delete vector by ID with optional confirmation."""
        if confirm:
            response = input(f"Are you sure you want to delete vector {vector_id}? (y/N): ")
            if response.lower() != 'y':
                logger.info("Vector deletion cancelled by user")
                return False
        
        logger.info(f"Deleting vector {vector_id} from collection '{collection_name}'")
        
        try:
            self.client.delete(
                collection_name=collection_name,
                points_selector=models.PointIdsList(
                    points=[vector_id]
                )
            )
            
            logger.info(f"Successfully deleted vector {vector_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete vector {vector_id}: {e}")
            return False
    
    def get_vector_by_id(self, collection_name: str, 
                        vector_id: Union[str, int]) -> Optional[Dict[str, Any]]:
        """Retrieve vector by ID."""
        try:
            results = self.client.retrieve(
                collection_name=collection_name,
                ids=[vector_id],
                with_payload=True,
                with_vectors=True
            )
            
            if results:
                result = results[0]
                return {
                    "id": result.id,
                    "vector": result.vector,
                    "payload": result.payload
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to retrieve vector {vector_id}: {e}")
            return None
    
    def add_vectors_batch(self, collection_name: str, 
                         vector_entries: List[VectorEntry],
                         batch_size: int = 100) -> int:
        """Add multiple vectors in batches. Returns count of successfully added vectors."""
        logger.info(f"Adding {len(vector_entries)} vectors to collection '{collection_name}'")
        
        total_added = 0
        
        try:
            for i in range(0, len(vector_entries), batch_size):
                batch = vector_entries[i:i + batch_size]
                
                # Validate and convert batch
                points = []
                for entry in batch:
                    if not validate_vector_dimensions(entry.dense_vector, 384):
                        logger.warning(f"Skipping vector {entry.id} - invalid dimensions")
                        continue
                    
                    try:
                        point_data = entry.to_qdrant_point()
                        points.append(models.PointStruct(**point_data))
                    except Exception as e:
                        logger.warning(f"Skipping vector {entry.id} - conversion failed: {e}")
                        continue
                
                if points:
                    # Upsert batch
                    self.client.upsert(
                        collection_name=collection_name,
                        points=points
                    )
                    total_added += len(points)
                    logger.info(f"Added batch: {total_added}/{len(vector_entries)} vectors")
            
            logger.info(f"Successfully added {total_added} vectors")
            return total_added
            
        except Exception as e:
            logger.error(f"Batch add failed: {e}")
            return total_added
    
    def list_vectors(self, collection_name: str, limit: int = 10,
                    offset: Optional[str] = None) -> List[Dict[str, Any]]:
        """List vectors in collection with pagination."""
        try:
            # Use scroll for listing vectors
            vectors, next_offset = self.client.scroll(
                collection_name=collection_name,
                limit=limit,
                offset=offset,
                with_payload=True,
                with_vectors=False  # Don't include vectors for listing (too large)
            )
            
            results = []
            for vector in vectors:
                results.append({
                    "id": vector.id,
                    "payload": vector.payload
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to list vectors: {e}")
            return []
    
    def count_vectors(self, collection_name: str) -> int:
        """Get total vector count in collection."""
        try:
            collection_info = self.client.get_collection(collection_name)
            return collection_info.points_count or 0
            
        except Exception as e:
            logger.error(f"Failed to count vectors: {e}")
            return 0
    
    def filter_vectors_by_datetime(self, collection_name: str,
                                  from_date: Optional[datetime] = None,
                                  to_date: Optional[datetime] = None,
                                  limit: int = 10) -> List[Dict[str, Any]]:
        """Filter vectors by datetime range."""
        try:
            filter_conditions = []
            
            if from_date:
                filter_conditions.append({
                    "key": "datetime",
                    "range": {"gte": from_date.isoformat()}
                })
            
            if to_date:
                filter_conditions.append({
                    "key": "datetime",
                    "range": {"lte": to_date.isoformat()}
                })
            
            filter_query = None
            if filter_conditions:
                if len(filter_conditions) == 1:
                    filter_query = models.Filter(must=[models.FieldCondition(**filter_conditions[0])])
                else:
                    filter_query = models.Filter(must=[
                        models.FieldCondition(**cond) for cond in filter_conditions
                    ])
            
            vectors, _ = self.client.scroll(
                collection_name=collection_name,
                scroll_filter=filter_query,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
            
            results = []
            for vector in vectors:
                results.append({
                    "id": vector.id,
                    "payload": vector.payload
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to filter vectors by datetime: {e}")
            return []