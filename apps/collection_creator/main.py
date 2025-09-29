#!/usr/bin/env python3
"""
Collection Creator CLI - Main entry point for collection creation app.
Creates Qdrant collections with mock data using FastEmbed models.
"""

import argparse
import sys
import logging
from datetime import datetime
from typing import Optional

from shared.models import CollectionConfig
from shared.qdrant_client import get_default_connection
from shared.utils import setup_logging, measure_performance

from .collection_manager import CollectionManager
from .mock_data_generator import MockDataGenerator
from .vector_processor import FastEmbedVectorProcessor

logger = logging.getLogger(__name__)


@measure_performance
def create_collection_with_data(collection_name: str = "hybrid_vectors",
                               data_count: int = 1000,
                               months_span: int = 12,
                               overwrite: bool = False) -> bool:
    """Main workflow: create collection and populate with mock data."""
    
    logger.info("Starting collection creation workflow")
    logger.info(f"Collection: {collection_name}, Data count: {data_count}, Months span: {months_span}")
    
    try:
        # Initialize components
        logger.info("Initializing Qdrant connection...")
        connection_manager = get_default_connection()
        
        if not connection_manager.validate_connection():
            logger.error("Failed to connect to Qdrant")
            return False
        
        collection_manager = CollectionManager(connection_manager)
        
        # Create collection
        logger.info("Creating collection configuration...")
        config = CollectionConfig(
            name=collection_name,
            dense_vector_size=384,
            distance_metric="Cosine",
            enable_payload_index=True,
            datetime_index=True
        )
        
        logger.info("Creating collection...")
        if not collection_manager.create_collection(config, overwrite_if_exists=overwrite):
            logger.error("Collection creation failed")
            return False
        
        # Validate schema
        if not collection_manager.validate_collection_schema(collection_name):
            logger.error("Collection schema validation failed")
            return False
        
        # Generate mock data
        logger.info("Generating mock data...")
        data_generator = MockDataGenerator(count=data_count, months_span=months_span)
        mock_data = data_generator.generate_reviews()
        
        if len(mock_data) < data_count:
            logger.warning(f"Only generated {len(mock_data)}/{data_count} records")
        
        # Initialize FastEmbed processor
        logger.info("Initializing FastEmbed models...")
        vector_processor = FastEmbedVectorProcessor(
            dense_model_name="BAAI/bge-small-en-v1.5",
            sparse_model_name="prithivida/Splade_PP_en_v1"
        )
        
        # Process vectors
        logger.info("Processing text into vectors...")
        vector_entries = vector_processor.create_vector_entries(mock_data)
        
        if len(vector_entries) < len(mock_data):
            logger.warning(f"Only processed {len(vector_entries)}/{len(mock_data)} vectors")
        
        # Upsert to collection
        logger.info("Upserting vectors to collection...")
        if not collection_manager.upsert_vectors(collection_name, vector_entries):
            logger.error("Vector upsert failed")
            return False
        
        # Get final stats
        stats = collection_manager.get_collection_stats(collection_name)
        logger.info("Collection creation completed successfully!")
        logger.info(f"Final stats: {stats}")
        
        return True
        
    except Exception as e:
        logger.error(f"Collection creation workflow failed: {e}")
        return False


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Create Qdrant collection with FastEmbed vectors and mock data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m apps.collection_creator.main --collection my_vectors --count 500
  python -m apps.collection_creator.main --overwrite --months 6
  python -m apps.collection_creator.main --preview
        """)
    
    parser.add_argument("--collection", "-c", 
                       default="hybrid_vectors",
                       help="Collection name (default: hybrid_vectors)")
    
    parser.add_argument("--count", "-n",
                       type=int, 
                       default=1000,
                       help="Number of mock documents to generate (default: 1000)")
    
    parser.add_argument("--months", "-m",
                       type=int,
                       default=12, 
                       help="Months span for datetime distribution (default: 12)")
    
    parser.add_argument("--overwrite", "-o",
                       action="store_true",
                       help="Overwrite existing collection without prompting")
    
    parser.add_argument("--preview", "-p",
                       action="store_true",
                       help="Preview 5 sample records without creating collection")
    
    parser.add_argument("--log-level", "-l",
                       choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO",
                       help="Logging level (default: INFO)")
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(args.log_level)
    logger.info("Collection Creator CLI started")
    logger.info(f"Arguments: {vars(args)}")
    
    try:
        if args.preview:
            # Preview mode - just show sample data
            logger.info("Running in preview mode")
            data_generator = MockDataGenerator(count=5, months_span=args.months)
            samples = data_generator.preview_samples(5)
            
            print("\nSample Mock Data:")
            print("-" * 80)
            for i, record in enumerate(samples, 1):
                print(f"{i}. [{record.category}] Rating: {record.rating}")
                print(f"   Date: {record.timestamp.strftime('%Y-%m-%d %H:%M')}")
                print(f"   Content: {record.content}")
                print()
            
            print("Preview completed. Use without --preview to create collection.")
            return 0
        
        # Full collection creation
        success = create_collection_with_data(
            collection_name=args.collection,
            data_count=args.count,
            months_span=args.months,
            overwrite=args.overwrite
        )
        
        if success:
            print(f"\n✅ Collection '{args.collection}' created successfully!")
            print(f"   - {args.count} documents processed")
            print(f"   - {args.months} months datetime span") 
            print(f"   - FastEmbed models: BAAI/bge-small-en-v1.5 + prithivida/Splade_PP_en_v1")
            print(f"\nNext steps:")
            print(f"   - Use hybrid search app to search the collection")
            print(f"   - Run: python -m apps.hybrid_search.main --collection {args.collection}")
            return 0
        else:
            print(f"\n❌ Collection creation failed. Check logs for details.")
            return 1
            
    except KeyboardInterrupt:
        logger.info("Collection creation cancelled by user")
        print("\nOperation cancelled.")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"\nUnexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())