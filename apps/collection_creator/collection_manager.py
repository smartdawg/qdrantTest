"""
Handle Qdrant collection creation and schema setup with named vectors.
"""

import logging
from typing import List, Optional, Dict, Any
from qdrant_client.http import models

from shared.models import VectorEntry, CollectionConfig
from shared.qdrant_client import QdrantConnectionManager

logger = logging.getLogger(__name__)


class CollectionManager:
    """Manages Qdrant collection creation and schema setup."""
    
    def __init__(self, connection_manager: QdrantConnectionManager):
        self.connection_manager = connection_manager
        self.client = connection_manager.get_client()
    
    def create_collection(self, config: CollectionConfig, 
                         overwrite_if_exists: bool = False) -> bool:
        """Create collection with named vectors configuration."""
        logger.info(f"Creating collection '{config.name}' with named vectors")
        
        try:
            # Check if collection exists
            if self._collection_exists(config.name):
                if not overwrite_if_exists:
                    response = input(f"Collection '{config.name}' already exists. Overwrite? (y/N): ")
                    if response.lower() != 'y':
                        logger.info("Collection creation cancelled by user")
                        return False
                
                logger.info(f"Deleting existing collection '{config.name}'")
                self.client.delete_collection(config.name)
            
            # Create collection with dense vectors first (simpler approach)
            from qdrant_client.http import models as client_models
            
            # For now, let's create a single dense vector collection to test
            # TODO: Add named vectors support once we verify the client version
            vectors_config = client_models.VectorParams(
                size=config.dense_vector_size,
                distance=client_models.Distance.COSINE
            )
            
            self.client.create_collection(
                collection_name=config.name,
                vectors_config=vectors_config
            )
            
            logger.info(f"Collection '{config.name}' created successfully")
            
            # Set up payload indexing
            if config.enable_payload_index:
                self._setup_payload_indexing(config.name, config.datetime_index)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to create collection '{config.name}': {e}")
            raise
    
    def _collection_exists(self, collection_name: str) -> bool:
        """Check if collection already exists."""
        try:
            collections = self.client.get_collections()
            return any(col.name == collection_name for col in collections.collections)
        except Exception as e:
            logger.error(f"Failed to check collection existence: {e}")
            return False
    
    def _setup_payload_indexing(self, collection_name: str, datetime_index: bool = True):
        """Set up payload field indexing for efficient filtering."""
        try:
            # Index datetime field for temporal queries
            if datetime_index:
                self.client.create_payload_index(
                    collection_name=collection_name,
                    field_name="datetime",
                    field_schema=models.PayloadSchemaType.DATETIME
                )
                logger.info("Created datetime payload index")
            
            # Index category field for categorical filtering
            self.client.create_payload_index(
                collection_name=collection_name,
                field_name="category", 
                field_schema=models.PayloadSchemaType.KEYWORD
            )
            logger.info("Created category payload index")
            
            # Index rating field for numerical filtering
            self.client.create_payload_index(
                collection_name=collection_name,
                field_name="rating",
                field_schema=models.PayloadSchemaType.FLOAT
            )
            logger.info("Created rating payload index")
            
        except Exception as e:
            logger.warning(f"Failed to set up payload indexing: {e}")
    
    def validate_collection_schema(self, collection_name: str) -> bool:
        """Validate that collection has proper vector schema."""
        try:
            collection_info = self.client.get_collection(collection_name)
            
            # Check vectors configuration
            vectors_config = collection_info.config.params.vectors
            
            # For single vector collections
            if hasattr(vectors_config, 'size') and hasattr(vectors_config, 'distance'):
                # Single vector configuration
                if vectors_config.size != 384:
                    logger.error(f"Vector size is {vectors_config.size}, expected 384")
                    return False
                
                logger.info(f"Collection '{collection_name}' schema validation passed (single vector)")
                return True
            
            # For named vectors (future enhancement)
            elif isinstance(vectors_config, dict):
                if "dense" not in vectors_config:
                    logger.error("Collection missing 'dense' named vector")
                    return False
                
                dense_config = vectors_config["dense"]
                if dense_config.size != 384:
                    logger.error(f"Dense vector size is {dense_config.size}, expected 384")
                    return False
                
                logger.info(f"Collection '{collection_name}' schema validation passed (named vectors)")
                return True
            
            else:
                logger.error("Unknown vector configuration format")
                return False
            
        except Exception as e:
            logger.error(f"Schema validation failed: {e}")
            return False
    
    def upsert_vectors(self, collection_name: str, 
                      vector_entries: List[VectorEntry],
                      batch_size: int = 100) -> bool:
        """Upsert vector entries to collection in batches."""
        logger.info(f"Upserting {len(vector_entries)} vectors to '{collection_name}'")
        
        try:
            total_upserted = 0
            
            for i in range(0, len(vector_entries), batch_size):
                batch = vector_entries[i:i + batch_size]
                
                # Convert to Qdrant points format
                points = []
                for entry in batch:
                    point_data = entry.to_qdrant_point()
                    points.append(models.PointStruct(**point_data))
                
                # Upsert batch
                self.client.upsert(
                    collection_name=collection_name,
                    points=points
                )
                
                total_upserted += len(batch)
                logger.info(f"Upserted {total_upserted}/{len(vector_entries)} vectors")
            
            logger.info(f"Successfully upserted all {total_upserted} vectors")
            return True
            
        except Exception as e:
            logger.error(f"Failed to upsert vectors: {e}")
            raise
    
    def get_collection_stats(self, collection_name: str) -> Dict[str, Any]:
        """Get collection statistics and information."""
        try:
            collection_info = self.client.get_collection(collection_name)
            
            stats = {
                "name": collection_name,
                "vectors_count": collection_info.vectors_count,
                "indexed_vectors_count": collection_info.indexed_vectors_count,
                "points_count": collection_info.points_count,
                "segments_count": collection_info.segments_count,
                "disk_data_size": collection_info.disk_data_size,
                "ram_data_size": collection_info.ram_data_size,
                "config": {
                    "distance": str(collection_info.config.params.vectors.get("dense", {}).distance),
                    "vector_size": collection_info.config.params.vectors.get("dense", {}).size
                }
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {}
    
    def delete_collection(self, collection_name: str, confirm: bool = True) -> bool:
        """Delete collection with confirmation."""
        if confirm:
            response = input(f"Are you sure you want to delete collection '{collection_name}'? (y/N): ")
            if response.lower() != 'y':
                logger.info("Collection deletion cancelled")
                return False
        
        try:
            self.client.delete_collection(collection_name)
            logger.info(f"Collection '{collection_name}' deleted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete collection: {e}")
            return False