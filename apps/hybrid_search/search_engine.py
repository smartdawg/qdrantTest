"""
Hybrid search engine implementing RRF ranking with dense and sparse vector search.
"""

import logging
import time
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from qdrant_client.http import models

from shared.models import SearchResult, SearchQuery
from shared.qdrant_client import QdrantConnectionManager
from shared.utils import reciprocal_rank_fusion, normalize_scores, measure_performance

logger = logging.getLogger(__name__)


class HybridSearchEngine:
    """Implements hybrid search combining dense and sparse results using RRF."""
    
    def __init__(self, connection_manager: QdrantConnectionManager):
        self.connection_manager = connection_manager
        self.client = connection_manager.get_client()
    
    @measure_performance
    def hybrid_search(self, collection_name: str, 
                     processed_query: Dict[str, Any]) -> List[SearchResult]:
        """Execute hybrid search combining dense and sparse results."""
        logger.info(f"Executing hybrid search on collection '{collection_name}'")
        logger.info(f"Query: {processed_query['query_text'][:100]}...")
        logger.info(f"Weights: {processed_query['dense_weight']:.1%} dense, {processed_query['sparse_weight']:.1%} sparse")
        
        try:
            start_time = time.time()
            
            # Execute dense vector search
            dense_results = self._search_dense_vectors(collection_name, processed_query)
            dense_time = time.time() - start_time
            
            # For now, simulate sparse search since we're using single vectors
            # In future: implement actual sparse search when named vectors are fully supported
            sparse_results = self._simulate_sparse_search(collection_name, processed_query)
            sparse_time = time.time() - start_time - dense_time
            
            # Combine results using RRF
            combined_results = self._combine_results_rrf(
                dense_results, sparse_results,
                processed_query['dense_weight'],
                processed_query['sparse_weight'],
                processed_query['result_limit']
            )
            
            total_time = time.time() - start_time
            logger.info(f"Search completed: {len(combined_results)} results in {total_time*1000:.2f}ms")
            logger.info(f"  Dense: {dense_time*1000:.2f}ms, Sparse: {sparse_time*1000:.2f}ms")
            
            return combined_results
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            raise
    
    def _search_dense_vectors(self, collection_name: str, 
                             processed_query: Dict[str, Any]) -> List[Tuple[Any, float]]:
        """Execute dense vector similarity search."""
        try:
            # Build filter if provided
            filter_query = None
            if processed_query.get('filter_conditions'):
                filter_conditions = []
                for condition in processed_query['filter_conditions']['must']:
                    if 'match' in condition:
                        filter_conditions.append(
                            models.FieldCondition(
                                key=condition['key'],
                                match=models.MatchValue(value=condition['match']['value'])
                            )
                        )
                    elif 'range' in condition:
                        range_condition = condition['range']
                        filter_conditions.append(
                            models.FieldCondition(
                                key=condition['key'],
                                range=models.Range(**range_condition)
                            )
                        )
                
                if filter_conditions:
                    filter_query = models.Filter(must=filter_conditions)
            
            # Execute dense vector search
            search_results = self.client.search(
                collection_name=collection_name,
                query_vector=processed_query['dense_vector'],
                query_filter=filter_query,
                limit=processed_query['result_limit'] * 2,  # Get more for RRF combination
                with_payload=True,
                with_vectors=False
            )
            
            # Convert to (id, score) tuples
            dense_results = [(result.id, result.score) for result in search_results]
            logger.debug(f"Dense search found {len(dense_results)} results")
            
            return dense_results
            
        except Exception as e:
            logger.error(f"Dense vector search failed: {e}")
            return []
    
    def _simulate_sparse_search(self, collection_name: str,
                               processed_query: Dict[str, Any]) -> List[Tuple[Any, float]]:
        """Simulate sparse search using keyword matching on content."""
        try:
            # For now, use text-based filtering to simulate sparse search
            # This is a simplified approach until full sparse vector support is implemented
            
            query_words = set(processed_query['query_text'].lower().split())
            if not query_words:
                return []
            
            # Get vectors with content matching query words
            vectors, _ = self.client.scroll(
                collection_name=collection_name,
                limit=processed_query['result_limit'] * 2,
                with_payload=True,
                with_vectors=False
            )
            
            # Score based on keyword overlap
            sparse_results = []
            for vector in vectors:
                content = vector.payload.get('content', '').lower()
                
                # Simple keyword scoring
                matches = sum(1 for word in query_words if word in content)
                if matches > 0:
                    score = matches / len(query_words)  # Normalized by query length
                    sparse_results.append((vector.id, score))
            
            # Sort by score descending
            sparse_results.sort(key=lambda x: x[1], reverse=True)
            
            logger.debug(f"Sparse simulation found {len(sparse_results)} results")
            return sparse_results
            
        except Exception as e:
            logger.error(f"Sparse search simulation failed: {e}")
            return []
    
    def _combine_results_rrf(self, dense_results: List[Tuple[Any, float]],
                            sparse_results: List[Tuple[Any, float]],
                            dense_weight: float,
                            sparse_weight: float,
                            result_limit: int) -> List[SearchResult]:
        """Combine dense and sparse results using Reciprocal Rank Fusion."""
        try:
            # Apply RRF algorithm
            combined_scores = reciprocal_rank_fusion(
                dense_results, sparse_results,
                k=60,  # Standard RRF k value
                dense_weight=dense_weight,
                sparse_weight=sparse_weight
            )
            
            # Limit results
            top_results = combined_scores[:result_limit]
            
            # Convert to SearchResult objects
            search_results = []
            result_ids = [result_id for result_id, _ in top_results]
            
            if result_ids:
                # Retrieve detailed information for top results
                detailed_results = self.client.retrieve(
                    collection_name=collection_name,  # Use parameter instead of self.collection_name
                    ids=result_ids,
                    with_payload=True,
                    with_vectors=False
                )
                
                # Create SearchResult objects maintaining RRF order
                id_to_result = {result.id: result for result in detailed_results}
                
                for result_id, rrf_score in top_results:
                    if result_id in id_to_result:
                        result = id_to_result[result_id]
                        
                        # Get individual scores
                        dense_score = next((score for rid, score in dense_results if rid == result_id), 0.0)
                        sparse_score = next((score for rid, score in sparse_results if rid == result_id), 0.0)
                        
                        search_result = SearchResult(
                            id=result.id,
                            score=rrf_score,
                            content=result.payload.get('content', ''),
                            datetime_payload=datetime.fromisoformat(result.payload.get('datetime')),
                            metadata={k: v for k, v in result.payload.items() 
                                    if k not in ['content', 'datetime']},
                            dense_score=dense_score,
                            sparse_score=sparse_score
                        )
                        search_results.append(search_result)
            
            return search_results
            
        except Exception as e:
            logger.error(f"Result combination failed: {e}")
            return []
    
    def semantic_search_only(self, collection_name: str,
                           processed_query: Dict[str, Any]) -> List[SearchResult]:
        """Execute dense semantic search only (no hybrid)."""
        logger.info(f"Executing semantic-only search on collection '{collection_name}'")
        
        try:
            dense_results = self._search_dense_vectors(collection_name, processed_query)
            
            # Convert to SearchResult objects
            search_results = []
            if dense_results:
                result_ids = [result_id for result_id, _ in dense_results[:processed_query['result_limit']]]
                
                detailed_results = self.client.retrieve(
                    collection_name=collection_name,
                    ids=result_ids,
                    with_payload=True,
                    with_vectors=False
                )
                
                id_to_result = {result.id: result for result in detailed_results}
                
                for result_id, score in dense_results[:processed_query['result_limit']]:
                    if result_id in id_to_result:
                        result = id_to_result[result_id]
                        
                        search_result = SearchResult(
                            id=result.id,
                            score=score,
                            content=result.payload.get('content', ''),
                            datetime_payload=datetime.fromisoformat(result.payload.get('datetime')),
                            metadata={k: v for k, v in result.payload.items() 
                                    if k not in ['content', 'datetime']},
                            dense_score=score,
                            sparse_score=None
                        )
                        search_results.append(search_result)
            
            return search_results
            
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return []
    
    def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """Get information about the collection for search."""
        try:
            collection_info = self.client.get_collection(collection_name)
            
            return {
                "name": collection_name,
                "vectors_count": collection_info.vectors_count or 0,
                "points_count": collection_info.points_count or 0,
                "indexed_vectors_count": collection_info.indexed_vectors_count or 0,
                "vector_size": getattr(collection_info.config.params.vectors, 'size', 'unknown'),
                "distance": str(getattr(collection_info.config.params.vectors, 'distance', 'unknown')),
                "status": collection_info.status
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection info: {e}")
            return {}
    
    def validate_collection_for_search(self, collection_name: str) -> bool:
        """Validate that collection exists and is suitable for search."""
        try:
            info = self.get_collection_info(collection_name)
            
            if not info:
                logger.error(f"Collection '{collection_name}' not found")
                return False
            
            if info.get('points_count', 0) == 0:
                logger.warning(f"Collection '{collection_name}' is empty")
                return False
            
            logger.info(f"Collection '{collection_name}' ready for search: {info['points_count']} vectors")
            return True
            
        except Exception as e:
            logger.error(f"Collection validation failed: {e}")
            return False