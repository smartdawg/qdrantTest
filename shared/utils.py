"""
Common utilities for logging, datetime handling, and vector operations.
"""

import logging
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
import numpy as np


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Set up logging configuration for both applications."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    logger = logging.getLogger("qdrant_apps")
    logger.info(f"Logging initialized at {level} level")
    return logger


def generate_datetime_range(start_months_ago: int = 12, 
                          end_months_ago: int = 0,
                          count: int = 1000) -> List[datetime]:
    """Generate realistic datetime distribution over specified month span."""
    end_date = datetime.now() - timedelta(days=30 * end_months_ago)
    start_date = end_date - timedelta(days=30 * start_months_ago)
    
    # Generate timestamps with realistic distribution (more recent = more frequent)
    timestamps = []
    total_seconds = int((end_date - start_date).total_seconds())
    
    for _ in range(count):
        # Weighted toward more recent dates (exponential distribution)
        weight = random.expovariate(2.0)  # Lambda=2 for moderate recency bias
        weight = min(weight, 1.0)  # Cap at 1.0
        
        seconds_offset = int(weight * total_seconds)
        timestamp = end_date - timedelta(seconds=seconds_offset)
        timestamps.append(timestamp)
    
    return sorted(timestamps)


def validate_vector_dimensions(vector: List[float], expected_dim: int) -> bool:
    """Validate vector dimensions match collection schema."""
    if not isinstance(vector, list):
        return False
    if len(vector) != expected_dim:
        return False
    if not all(isinstance(x, (int, float)) for x in vector):
        return False
    return True


def validate_sparse_vector(sparse_vector: Dict[int, float], max_indices: int = 10000) -> bool:
    """Validate sparse vector format and constraints."""
    if not isinstance(sparse_vector, dict):
        return False
    if len(sparse_vector) > max_indices:
        return False
    if not all(isinstance(k, int) and isinstance(v, (int, float)) 
              for k, v in sparse_vector.items()):
        return False
    if any(k < 0 for k in sparse_vector.keys()):
        return False
    return True


def reciprocal_rank_fusion(dense_results: List[Tuple[Any, float]], 
                          sparse_results: List[Tuple[Any, float]],
                          k: int = 60,
                          dense_weight: float = 0.7,
                          sparse_weight: float = 0.3) -> List[Tuple[Any, float]]:
    """
    Combine dense and sparse search results using Reciprocal Rank Fusion.
    
    Args:
        dense_results: List of (id, score) tuples from dense search
        sparse_results: List of (id, score) tuples from sparse search
        k: RRF constant (typically 60)
        dense_weight: Weight for dense component (default 0.7)
        sparse_weight: Weight for sparse component (default 0.3)
    
    Returns:
        List of (id, combined_score) tuples sorted by combined score descending
    """
    # Create rank maps
    dense_ranks = {id_val: rank + 1 for rank, (id_val, _) in enumerate(dense_results)}
    sparse_ranks = {id_val: rank + 1 for rank, (id_val, _) in enumerate(sparse_results)}
    
    # Get all unique IDs
    all_ids = set(dense_ranks.keys()) | set(sparse_ranks.keys())
    
    # Calculate RRF scores
    combined_scores = {}
    for id_val in all_ids:
        dense_score = dense_weight / (k + dense_ranks.get(id_val, len(dense_results) + 1))
        sparse_score = sparse_weight / (k + sparse_ranks.get(id_val, len(sparse_results) + 1))
        combined_scores[id_val] = dense_score + sparse_score
    
    # Sort by combined score (descending)
    sorted_results = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
    return sorted_results


def normalize_scores(scores: List[float]) -> List[float]:
    """Normalize scores to 0-1 range."""
    if not scores:
        return []
    
    min_score = min(scores)
    max_score = max(scores)
    
    if max_score == min_score:
        return [1.0] * len(scores)
    
    return [(score - min_score) / (max_score - min_score) for score in scores]


def create_datetime_filter(from_date: datetime = None, 
                         to_date: datetime = None) -> Dict[str, Any]:
    """Create Qdrant datetime filter for payload filtering."""
    filter_conditions = []
    
    if from_date:
        filter_conditions.append({
            "key": "datetime",
            "range": {
                "gte": from_date.isoformat()
            }
        })
    
    if to_date:
        filter_conditions.append({
            "key": "datetime", 
            "range": {
                "lte": to_date.isoformat()
            }
        })
    
    if not filter_conditions:
        return {}
    
    if len(filter_conditions) == 1:
        return {"must": filter_conditions[0]}
    else:
        return {"must": filter_conditions}


def measure_performance(func):
    """Decorator to measure function execution time."""
    import time
    import functools
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        logger = logging.getLogger(func.__module__)
        duration_ms = (end_time - start_time) * 1000
        logger.info(f"{func.__name__} completed in {duration_ms:.2f}ms")
        
        return result
    return wrapper


# Product categories for mock data generation
PRODUCT_CATEGORIES = [
    "Electronics", "Clothing", "Books", "Home & Garden", "Sports & Outdoors",
    "Health & Beauty", "Toys & Games", "Automotive", "Food & Beverages", "Music"
]


def generate_product_review_text(category: str, rating: float) -> str:
    """Generate realistic product review text based on category and rating."""
    
    # Positive review templates (rating >= 4.0)
    positive_templates = {
        "Electronics": [
            "This device exceeded my expectations! Great battery life and excellent build quality.",
            "Amazing performance and sleek design. Highly recommend for anyone looking for reliability.",
            "Outstanding features and user-friendly interface. Worth every penny!"
        ],
        "Clothing": [
            "Perfect fit and excellent quality fabric. The color is exactly as shown in pictures.",
            "Comfortable and stylish. Great for both casual and formal occasions.",
            "Love the design and material quality. Fast shipping and great packaging."
        ],
        "Books": [
            "Compelling storyline and well-developed characters. Couldn't put it down!",
            "Informative and well-written. Learned a lot from this excellent resource.",
            "Engaging content with practical insights. Highly recommended reading."
        ]
    }
    
    # Negative review templates (rating < 3.0)
    negative_templates = {
        "Electronics": [
            "Poor battery life and several software bugs. Disappointed with this purchase.",
            "Build quality feels cheap and performance is sluggish. Not worth the price.",
            "Multiple connectivity issues and unreliable performance. Would not recommend."
        ],
        "Clothing": [
            "Size runs small and fabric quality is poor. Color fading after first wash.",
            "Uncomfortable fit and cheap material. Not as described in the product details.",
            "Poor stitching quality and fabric feels rough. Returning this item."
        ],
        "Books": [
            "Poorly written with confusing plot. Had to force myself to finish it.",
            "Outdated information and difficult to follow. Not helpful at all.",
            "Boring content with repetitive ideas. Waste of time and money."
        ]
    }
    
    # Neutral review templates (rating 3.0-3.9)
    neutral_templates = {
        "Electronics": [
            "Average performance with some nice features. Could be better for the price.",
            "Decent build quality but nothing exceptional. Works as expected.",
            "Good basic functionality but lacks advanced features. Acceptable purchase."
        ],
        "Clothing": [
            "Okay quality and fit. Not bad but not great either. Average purchase.",
            "Decent fabric but design could be improved. Fair value for money.",
            "Acceptable quality for the price range. Nothing special but functional."
        ],
        "Books": [
            "Interesting topic but could be better organized. Some useful information.",
            "Average writing style with decent content. Not bad but not exceptional.",
            "Some good points but overall presentation could be improved."
        ]
    }
    
    # Select appropriate template based on rating
    if rating >= 4.0:
        templates = positive_templates.get(category, positive_templates["Electronics"])
    elif rating < 3.0:
        templates = negative_templates.get(category, negative_templates["Electronics"])
    else:
        templates = neutral_templates.get(category, neutral_templates["Electronics"])
    
    return random.choice(templates)