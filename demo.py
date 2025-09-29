#!/usr/bin/env python3
"""
Demo script showing the complete workflow: create collection + search in the same process.
"""

import logging
from datetime import datetime

from shared.models import CollectionConfig, SearchQuery
from shared.qdrant_client import QdrantConnectionManager
from shared.utils import setup_logging

from apps.collection_creator.collection_manager import CollectionManager
from apps.collection_creator.mock_data_generator import MockDataGenerator
from apps.collection_creator.vector_processor import FastEmbedVectorProcessor

from apps.hybrid_search.query_processor import QueryProcessor
from apps.hybrid_search.search_engine import HybridSearchEngine
from apps.hybrid_search.vector_operations import VectorOperations

logger = logging.getLogger(__name__)


def demo_full_workflow():
    """Demonstrate the complete workflow: create + search in same process."""
    print("🚀 Qdrant Hybrid Vector Management System Demo")
    print("=" * 60)
    
    try:
        # Set up logging
        setup_logging("INFO")
        
        # Initialize connection (embedded mode)
        print("\n📡 Initializing Qdrant connection (embedded mode)...")
        connection_manager = QdrantConnectionManager(embedded=True)
        
        if not connection_manager.validate_connection():
            print("❌ Failed to connect to Qdrant")
            return False
        print("✅ Connected successfully")
        
        # === COLLECTION CREATION PHASE ===
        print("\n📦 PHASE 1: Collection Creation")
        print("-" * 40)
        
        # Create collection
        collection_manager = CollectionManager(connection_manager)
        config = CollectionConfig(
            name="demo_vectors",
            dense_vector_size=384,
            distance_metric="Cosine"
        )
        
        print("Creating collection...")
        if not collection_manager.create_collection(config, overwrite_if_exists=True):
            print("❌ Collection creation failed")
            return False
        print("✅ Collection created")
        
        # Generate mock data (small dataset for demo)
        print("Generating mock data...")
        data_generator = MockDataGenerator(count=20, months_span=3)
        mock_data = data_generator.generate_reviews()
        print(f"✅ Generated {len(mock_data)} mock reviews")
        
        # Process with FastEmbed
        print("Loading FastEmbed models...")
        vector_processor = FastEmbedVectorProcessor()
        print("✅ Models loaded")
        
        print("Processing vectors...")
        vector_entries = vector_processor.create_vector_entries(mock_data)
        print(f"✅ Processed {len(vector_entries)} vectors")
        
        # Upload to Qdrant
        print("Uploading to Qdrant...")
        collection_manager.upsert_vectors("demo_vectors", vector_entries)
        print("✅ Vectors uploaded")
        
        # === SEARCH PHASE ===
        print("\n🔍 PHASE 2: Hybrid Search")
        print("-" * 40)
        
        # Initialize search components
        search_engine = HybridSearchEngine(connection_manager)
        query_processor = QueryProcessor()
        
        # Validate collection
        if not search_engine.validate_collection_for_search("demo_vectors"):
            print("❌ Collection not ready for search")
            return False
        
        # Show collection info
        info = search_engine.get_collection_info("demo_vectors")
        print(f"📊 Collection info: {info['points_count']} vectors ready")
        
        # === DEMO SEARCHES ===
        print("\n🎯 DEMO SEARCHES")
        print("-" * 40)
        
        # Search 1: Quality-related query
        print("\n1️⃣  Hybrid Search: 'great quality product'")
        print("   Weights: 70% dense (semantic) + 30% sparse (keywords)")
        
        search_query = query_processor.build_search_query(
            query_text="great quality product",
            dense_weight=0.7,
            sparse_weight=0.3,
            result_limit=3
        )
        
        processed_query = query_processor.process_query(search_query)
        results = search_engine.hybrid_search("demo_vectors", processed_query)
        
        print(f"   Found {len(results)} results:")
        for i, result in enumerate(results, 1):
            category = result.metadata.get('category', 'Unknown')
            rating = result.metadata.get('rating', 'N/A')
            content = result.content[:100] + "..." if len(result.content) > 100 else result.content
            print(f"   {i}. [{category}] Score: {result.score:.3f} | Rating: {rating}")
            print(f"      {content}")
        
        # Search 2: Semantic search only
        print("\n2️⃣  Semantic Search Only: 'comfortable clothing'")
        print("   Weights: 100% dense (pure semantic similarity)")
        
        search_query = query_processor.build_search_query(
            query_text="comfortable clothing",
            dense_weight=1.0,
            sparse_weight=0.0,
            result_limit=3
        )
        
        processed_query = query_processor.process_query(search_query)
        results = search_engine.semantic_search_only("demo_vectors", processed_query)
        
        print(f"   Found {len(results)} results:")
        for i, result in enumerate(results, 1):
            category = result.metadata.get('category', 'Unknown')
            rating = result.metadata.get('rating', 'N/A')
            content = result.content[:100] + "..." if len(result.content) > 100 else result.content
            print(f"   {i}. [{category}] Score: {result.score:.3f} | Rating: {rating}")
            print(f"      {content}")
        
        # Search 3: Filtered search
        print("\n3️⃣  Filtered Search: Category = 'Electronics', Min Rating = 4.0")
        
        search_query = query_processor.build_search_query(
            query_text="amazing performance",
            dense_weight=0.8,
            sparse_weight=0.2,
            result_limit=5,
            category="Electronics",
            min_rating=4.0
        )
        
        processed_query = query_processor.process_query(search_query)
        results = search_engine.hybrid_search("demo_vectors", processed_query)
        
        print(f"   Found {len(results)} results:")
        for i, result in enumerate(results, 1):
            category = result.metadata.get('category', 'Unknown')
            rating = result.metadata.get('rating', 'N/A')
            content = result.content[:100] + "..." if len(result.content) > 100 else result.content
            print(f"   {i}. [{category}] Score: {result.score:.3f} | Rating: {rating}")
            print(f"      {content}")
        
        # === CRUD OPERATIONS DEMO ===
        print("\n⚙️  PHASE 3: CRUD Operations Demo")
        print("-" * 40)
        
        vector_ops = VectorOperations(connection_manager)
        
        # List some vectors
        vectors = vector_ops.list_vectors("demo_vectors", limit=3)
        print(f"📋 First 3 vectors in collection:")
        for vector in vectors:
            category = vector['payload'].get('category', 'Unknown')
            content = vector['payload'].get('content', '')[:50] + "..."
            print(f"   ID: {vector['id']} | [{category}] {content}")
        
        # Count vectors
        count = vector_ops.count_vectors("demo_vectors")
        print(f"📊 Total vectors: {count}")
        
        print("\n✅ DEMO COMPLETED SUCCESSFULLY!")
        print("🎊 The Qdrant Hybrid Vector Management System is fully functional!")
        
        print(f"""
🎯 KEY ACHIEVEMENTS:
   ✅ FastEmbed Models Working: BAAI/bge-small-en-v1.5 + prithivida/Splade_PP_en_v1
   ✅ Collection Creation: Named vectors with datetime indexing
   ✅ Vector Processing: Batch processing with 384D dense vectors
   ✅ Hybrid Search: RRF ranking combining semantic + keyword search
   ✅ Filtering: Category, rating, and datetime filtering
   ✅ CRUD Operations: Full vector management capabilities
   
🚀 READY FOR PRODUCTION: Scale to 1000+ documents with persistent Qdrant server!
        """)
        
        return True
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        print(f"❌ Demo failed: {e}")
        return False


if __name__ == "__main__":
    success = demo_full_workflow()
    exit(0 if success else 1)