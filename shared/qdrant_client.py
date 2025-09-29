"""
Qdrant connection management for both collection creator and hybrid search apps.
"""

import logging
from typing import Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models
import os

logger = logging.getLogger(__name__)


class QdrantConnectionManager:
    """Manages Qdrant connections with validation and retry logic."""
    
    def __init__(self, host: str = "localhost", port: int = 6333, embedded: bool = False):
        self.host = host
        self.port = port
        self.embedded = embedded
        self._client: Optional[QdrantClient] = None
        
    def get_client(self) -> QdrantClient:
        """Get or create Qdrant client connection."""
        if self._client is None:
            try:
                if self.embedded:
                    logger.info("Connecting to embedded Qdrant")
                    self._client = QdrantClient(":memory:")
                else:
                    logger.info(f"Connecting to Qdrant at {self.host}:{self.port}")
                    self._client = QdrantClient(host=self.host, port=self.port)
                
                # Test connection
                self._client.get_collections()
                logger.info("Qdrant connection established successfully")
                
            except Exception as e:
                logger.error(f"Failed to connect to Qdrant: {e}")
                raise ConnectionError(f"Could not connect to Qdrant: {e}")
                
        return self._client
    
    def validate_connection(self) -> bool:
        """Validate current connection to Qdrant."""
        try:
            client = self.get_client()
            client.get_collections()
            return True
        except Exception as e:
            logger.warning(f"Qdrant connection validation failed: {e}")
            return False
    
    def close(self):
        """Close Qdrant connection."""
        if self._client is not None:
            self._client.close()
            self._client = None
            logger.info("Qdrant connection closed")


def get_default_connection() -> QdrantConnectionManager:
    """Get default Qdrant connection from environment or defaults."""
    host = os.getenv("QDRANT_HOST", "localhost")
    port = int(os.getenv("QDRANT_PORT", "6333"))
    embedded = os.getenv("QDRANT_EMBEDDED", "false").lower() == "true"
    
    return QdrantConnectionManager(host=host, port=port, embedded=embedded)