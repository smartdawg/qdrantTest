"""
FastEmbed integration for both dense and sparse models with BAAI/bge-small-en-v1.5 and prithivida/Splade_PP_en_v1.
"""

import logging
from typing import List, Dict, Tuple, Optional
import numpy as np
from fastembed import TextEmbedding, SparseTextEmbedding

from shared.models import VectorEntry, MockDataRecord
from shared.utils import validate_vector_dimensions, validate_sparse_vector

logger = logging.getLogger(__name__)


class FastEmbedVectorProcessor:
    """Processes text into dense and sparse vectors using FastEmbed models."""
    
    def __init__(self, 
                 dense_model_name: str = "BAAI/bge-small-en-v1.5",
                 sparse_model_name: str = "prithivida/Splade_PP_en_v1"):
        self.dense_model_name = dense_model_name
        self.sparse_model_name = sparse_model_name
        self.dense_model: Optional[TextEmbedding] = None
        self.sparse_model: Optional[SparseTextEmbedding] = None
        
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize FastEmbed models with error handling."""
        try:
            logger.info(f"Loading dense model: {self.dense_model_name}")
            self.dense_model = TextEmbedding(model_name=self.dense_model_name)
            logger.info("Dense model loaded successfully")
            
            logger.info(f"Loading sparse model: {self.sparse_model_name}")
            self.sparse_model = SparseTextEmbedding(model_name=self.sparse_model_name)
            logger.info("Sparse model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize FastEmbed models: {e}")
            raise RuntimeError(f"Model initialization failed: {e}")
    
    def generate_dense_vector(self, text: str) -> List[float]:
        """Generate dense vector (384 dimensions) from text using BGE model."""
        if not self.dense_model:
            raise RuntimeError("Dense model not initialized")
        
        try:
            # FastEmbed returns generator, get first result
            embeddings = list(self.dense_model.embed([text]))
            if not embeddings:
                raise ValueError("No embeddings generated")
            
            dense_vector = embeddings[0].tolist()
            
            # Validate dimensions
            if not validate_vector_dimensions(dense_vector, 384):
                raise ValueError(f"Invalid dense vector dimensions: {len(dense_vector)}")
            
            logger.debug(f"Generated dense vector with {len(dense_vector)} dimensions")
            return dense_vector
            
        except Exception as e:
            logger.error(f"Dense vector generation failed for text: {text[:100]}... Error: {e}")
            raise
    
    def generate_sparse_vector(self, text: str, max_indices: int = 10000) -> Dict[int, float]:
        """Generate sparse vector from text using Splade model."""
        if not self.sparse_model:
            raise RuntimeError("Sparse model not initialized")
        
        try:
            # FastEmbed sparse returns generator of sparse vectors
            sparse_embeddings = list(self.sparse_model.embed([text]))
            if not sparse_embeddings:
                raise ValueError("No sparse embeddings generated")
            
            sparse_result = sparse_embeddings[0]
            
            # Convert to dictionary format
            sparse_vector = {}
            for idx, value in zip(sparse_result.indices, sparse_result.values):
                if len(sparse_vector) >= max_indices:
                    break
                sparse_vector[int(idx)] = float(value)
            
            # Validate sparse vector
            if not validate_sparse_vector(sparse_vector, max_indices):
                raise ValueError("Invalid sparse vector format")
            
            logger.debug(f"Generated sparse vector with {len(sparse_vector)} non-zero indices")
            return sparse_vector
            
        except Exception as e:
            logger.error(f"Sparse vector generation failed for text: {text[:100]}... Error: {e}")
            raise
    
    def process_text(self, text: str) -> Tuple[List[float], Dict[int, float]]:
        """Generate both dense and sparse vectors for given text."""
        logger.debug(f"Processing text: {text[:100]}...")
        
        dense_vector = self.generate_dense_vector(text)
        sparse_vector = self.generate_sparse_vector(text)
        
        return dense_vector, sparse_vector
    
    def process_batch(self, texts: List[str], batch_size: int = 100) -> List[Tuple[List[float], Dict[int, float]]]:
        """Process multiple texts in batches for efficiency."""
        logger.info(f"Processing batch of {len(texts)} texts with batch size {batch_size}")
        
        results = []
        
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            batch_results = []
            
            logger.info(f"Processing batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
            
            try:
                # Process dense vectors for batch
                dense_embeddings = list(self.dense_model.embed(batch_texts))
                sparse_embeddings = list(self.sparse_model.embed(batch_texts))
                
                for j, (text, dense_emb, sparse_emb) in enumerate(zip(batch_texts, dense_embeddings, sparse_embeddings)):
                    try:
                        # Convert dense embedding
                        dense_vector = dense_emb.tolist()
                        if not validate_vector_dimensions(dense_vector, 384):
                            logger.warning(f"Invalid dense vector dimensions for batch item {i+j}")
                            continue
                        
                        # Convert sparse embedding
                        sparse_vector = {}
                        for idx, value in zip(sparse_emb.indices, sparse_emb.values):
                            if len(sparse_vector) >= 10000:
                                break
                            sparse_vector[int(idx)] = float(value)
                        
                        if not validate_sparse_vector(sparse_vector):
                            logger.warning(f"Invalid sparse vector for batch item {i+j}")
                            continue
                        
                        batch_results.append((dense_vector, sparse_vector))
                        
                    except Exception as e:
                        logger.error(f"Failed to process batch item {i+j}: {e}")
                        continue
                
                results.extend(batch_results)
                
            except Exception as e:
                logger.error(f"Batch processing failed: {e}")
                # Fall back to individual processing for this batch
                for text in batch_texts:
                    try:
                        result = self.process_text(text)
                        results.append(result)
                    except Exception as e2:
                        logger.error(f"Individual processing failed for text: {e2}")
                        continue
        
        logger.info(f"Successfully processed {len(results)}/{len(texts)} texts")
        return results
    
    def create_vector_entries(self, mock_data: List[MockDataRecord]) -> List[VectorEntry]:
        """Convert mock data records to vector entries with computed embeddings."""
        logger.info(f"Creating vector entries for {len(mock_data)} mock records")
        
        # Extract texts for batch processing
        texts = [record.content for record in mock_data]
        
        # Process all texts in batches
        vector_results = self.process_batch(texts)
        
        # Create VectorEntry objects
        vector_entries = []
        for i, (record, (dense_vector, sparse_vector)) in enumerate(zip(mock_data, vector_results)):
            try:
                vector_entry = record.to_vector_entry(dense_vector, sparse_vector)
                vector_entries.append(vector_entry)
                
            except Exception as e:
                logger.error(f"Failed to create vector entry for record {i}: {e}")
                continue
        
        logger.info(f"Created {len(vector_entries)} vector entries")
        return vector_entries
    
    def get_model_info(self) -> Dict[str, str]:
        """Get information about loaded models."""
        return {
            "dense_model": self.dense_model_name,
            "sparse_model": self.sparse_model_name,
            "dense_dimensions": "384",
            "distance_metric": "cosine"
        }