"""
Mock data generator for 1000 realistic product review documents.
"""

import logging
import random
from typing import List
from datetime import datetime

from shared.models import MockDataRecord
from shared.utils import generate_datetime_range, PRODUCT_CATEGORIES, generate_product_review_text

logger = logging.getLogger(__name__)


class MockDataGenerator:
    """Generates realistic product review data for testing."""
    
    def __init__(self, count: int = 1000, months_span: int = 12):
        self.count = count
        self.months_span = months_span
    
    def generate_reviews(self) -> List[MockDataRecord]:
        """Generate specified number of mock product reviews."""
        logger.info(f"Generating {self.count} mock product reviews")
        
        # Generate realistic datetime distribution
        timestamps = generate_datetime_range(
            start_months_ago=self.months_span,
            end_months_ago=0,
            count=self.count
        )
        
        reviews = []
        
        for i in range(self.count):
            try:
                # Random category
                category = random.choice(PRODUCT_CATEGORIES)
                
                # Rating distribution (weighted toward positive)
                rating = self._generate_realistic_rating()
                
                # Generate review text based on category and rating
                content = generate_product_review_text(category, rating)
                
                # Create record
                record = MockDataRecord(
                    id=i + 1,
                    content=content,
                    category=category,
                    rating=rating,
                    timestamp=timestamps[i]
                )
                
                reviews.append(record)
                
                if (i + 1) % 100 == 0:
                    logger.info(f"Generated {i + 1}/{self.count} reviews")
                    
            except Exception as e:
                logger.error(f"Failed to generate review {i + 1}: {e}")
                continue
        
        logger.info(f"Successfully generated {len(reviews)} mock reviews")
        return reviews
    
    def _generate_realistic_rating(self) -> float:
        """Generate realistic rating distribution (most reviews are positive)."""
        # Distribution: 60% positive (4-5), 25% neutral (3-3.9), 15% negative (1-2.9)
        rand = random.random()
        
        if rand < 0.60:  # Positive reviews (60%)
            return round(random.uniform(4.0, 5.0), 1)
        elif rand < 0.85:  # Neutral reviews (25%)
            return round(random.uniform(3.0, 3.9), 1)
        else:  # Negative reviews (15%)
            return round(random.uniform(1.0, 2.9), 1)
    
    def generate_category_distribution(self) -> dict:
        """Get statistics about category distribution in generated data."""
        reviews = self.generate_reviews()
        
        distribution = {}
        for review in reviews:
            category = review.category
            if category not in distribution:
                distribution[category] = {
                    'count': 0,
                    'avg_rating': 0.0,
                    'ratings': []
                }
            
            distribution[category]['count'] += 1
            distribution[category]['ratings'].append(review.rating)
        
        # Calculate averages
        for category, stats in distribution.items():
            if stats['ratings']:
                stats['avg_rating'] = round(sum(stats['ratings']) / len(stats['ratings']), 2)
        
        return distribution
    
    def preview_samples(self, num_samples: int = 5) -> List[MockDataRecord]:
        """Generate a small sample for preview/testing purposes."""
        logger.info(f"Generating {num_samples} sample reviews for preview")
        
        original_count = self.count
        self.count = num_samples
        
        samples = self.generate_reviews()
        
        # Restore original count
        self.count = original_count
        
        return samples