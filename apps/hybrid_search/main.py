#!/usr/bin/env python3
"""
Hybrid Search CLI - Main entry point for search management app.
Provides CRUD operations and hybrid search functionality.
"""

import argparse
import sys
import logging
from datetime import datetime
from typing import Optional, List

from shared.models import SearchQuery
from shared.qdrant_client import get_default_connection
from shared.utils import setup_logging

from .query_processor import QueryProcessor
from .search_engine import HybridSearchEngine
from .vector_operations import VectorOperations
from .config import HybridSearchConfig

logger = logging.getLogger(__name__)


def format_search_results(results: List, show_details: bool = False) -> str:
    """Format search results for display."""
    if not results:
        return "No results found."
    
    output = f"\n🔍 Found {len(results)} results:\n"
    output += "=" * 80 + "\n"
    
    for i, result in enumerate(results, 1):
        # Handle both SearchResult objects and dict format
        if hasattr(result, 'id'):
            result_id = result.id
            score = result.score
            content = result.content
            datetime_payload = result.datetime_payload
            metadata = result.metadata or {}
            dense_score = getattr(result, 'dense_score', None)
            sparse_score = getattr(result, 'sparse_score', None)
        else:
            result_id = result.get('id', 'unknown')
            score = result.get('score', 0.0)
            content = result.get('content', '')
            datetime_payload = result.get('datetime_payload', datetime.now())
            metadata = result.get('metadata', {})
            dense_score = result.get('dense_score')
            sparse_score = result.get('sparse_score')
        
        output += f"{i}. ID: {result_id} | Score: {score:.4f}\n"
        
        if show_details and dense_score is not None:
            output += f"   Dense: {dense_score:.4f}"
            if sparse_score is not None:
                output += f" | Sparse: {sparse_score:.4f}"
            output += "\n"
        
        output += f"   Date: {datetime_payload.strftime('%Y-%m-%d %H:%M')}\n"
        
        if metadata:
            category = metadata.get('category', 'Unknown')
            rating = metadata.get('rating', 'N/A')
            output += f"   Category: {category} | Rating: {rating}\n"
        
        # Truncate content for display
        display_content = content[:200] + "..." if len(content) > 200 else content
        output += f"   Content: {display_content}\n"
        output += "-" * 80 + "\n"
    
    return output


def interactive_search_mode(search_engine: HybridSearchEngine, 
                          query_processor: QueryProcessor,
                          collection_name: str):
    """Interactive search mode for exploring the collection."""
    print(f"\n🔍 Interactive Search Mode - Collection: '{collection_name}'")
    print("Type 'help' for commands, 'quit' to exit")
    
    while True:
        try:
            user_input = input("\n> ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if user_input.lower() in ['help', 'h']:
                print("""
Available commands:
  search <query>                    - Basic hybrid search
  search <query> --dense 0.8       - Adjust dense weight (sparse auto-calculated)
  search <query> --limit 5         - Limit results
  search <query> --category Books   - Filter by category
  search <query> --min-rating 4.0  - Filter by minimum rating
  semantic <query>                  - Dense semantic search only
  info                             - Collection information
  help                             - Show this help
  quit                             - Exit
  
Examples:
  search great quality product
  search battery life --dense 0.9 --limit 3
  search comfortable clothing --category Clothing
  semantic amazing performance
                """)
                continue
            
            if user_input.lower() == 'info':
                info = search_engine.get_collection_info(collection_name)
                print(f"\nCollection Info:")
                for key, value in info.items():
                    print(f"  {key}: {value}")
                continue
            
            # Parse search commands
            if user_input.startswith(('search ', 'semantic ')):
                parts = user_input.split()
                command = parts[0]
                
                # Extract query and parameters
                query_parts = []
                dense_weight = 0.7
                result_limit = 10
                category = None
                min_rating = None
                
                i = 1
                while i < len(parts):
                    if parts[i] == '--dense' and i + 1 < len(parts):
                        dense_weight = float(parts[i + 1])
                        i += 2
                    elif parts[i] == '--limit' and i + 1 < len(parts):
                        result_limit = int(parts[i + 1])
                        i += 2
                    elif parts[i] == '--category' and i + 1 < len(parts):
                        category = parts[i + 1]
                        i += 2
                    elif parts[i] == '--min-rating' and i + 1 < len(parts):
                        min_rating = float(parts[i + 1])
                        i += 2
                    else:
                        query_parts.append(parts[i])
                        i += 1
                
                query_text = ' '.join(query_parts)
                
                if not query_text:
                    print("Please provide a search query")
                    continue
                
                # Build search query
                search_query = query_processor.build_search_query(
                    query_text=query_text,
                    dense_weight=dense_weight,
                    sparse_weight=1.0 - dense_weight,
                    result_limit=result_limit,
                    category=category,
                    min_rating=min_rating
                )
                
                # Execute search
                processed_query = query_processor.process_query(search_query)
                
                if command == 'semantic':
                    results = search_engine.semantic_search_only(collection_name, processed_query)
                else:
                    results = search_engine.hybrid_search(collection_name, processed_query)
                
                # Display results
                print(format_search_results(results, show_details=(command == 'search')))
            
            else:
                print(f"Unknown command: {user_input}")
                print("Type 'help' for available commands")
        
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Hybrid Search CLI - Search and manage Qdrant vector collections",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive search mode
  python -m apps.hybrid_search.main --collection hybrid_vectors --interactive
  
  # Direct search
  python -m apps.hybrid_search.main --search "great product quality" --limit 5
  
  # Semantic search only
  python -m apps.hybrid_search.main --semantic "comfortable clothes" --dense 1.0
  
  # Filtered search
  python -m apps.hybrid_search.main --search "battery life" --category Electronics --min-rating 4.0
  
  # Collection info
  python -m apps.hybrid_search.main --collection hybrid_vectors --info
        """)
    
    parser.add_argument("--collection", "-c",
                       default=HybridSearchConfig.DEFAULT_COLLECTION_NAME,
                       help=f"Collection name (default: {HybridSearchConfig.DEFAULT_COLLECTION_NAME})")
    
    parser.add_argument("--search", "-s",
                       help="Execute hybrid search with query")
    
    parser.add_argument("--semantic",
                       help="Execute semantic search only with query")
    
    parser.add_argument("--interactive", "-i",
                       action="store_true",
                       help="Start interactive search mode")
    
    parser.add_argument("--dense", "-d",
                       type=float,
                       default=HybridSearchConfig.DEFAULT_DENSE_WEIGHT,
                       help=f"Dense weight for hybrid search (default: {HybridSearchConfig.DEFAULT_DENSE_WEIGHT})")
    
    parser.add_argument("--limit", "-l",
                       type=int,
                       default=HybridSearchConfig.DEFAULT_RESULT_LIMIT,
                       help=f"Result limit (default: {HybridSearchConfig.DEFAULT_RESULT_LIMIT})")
    
    parser.add_argument("--category",
                       help="Filter by category")
    
    parser.add_argument("--min-rating",
                       type=float,
                       help="Filter by minimum rating")
    
    parser.add_argument("--from-date",
                       help="Filter from date (YYYY-MM-DD)")
    
    parser.add_argument("--to-date",
                       help="Filter to date (YYYY-MM-DD)")
    
    parser.add_argument("--info",
                       action="store_true",
                       help="Show collection information")
    
    parser.add_argument("--log-level",
                       choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO",
                       help="Logging level (default: INFO)")
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(args.log_level)
    logger.info("Hybrid Search CLI started")
    logger.info(f"Arguments: {vars(args)}")
    
    try:
        # Initialize components
        logger.info("Initializing Qdrant connection...")
        connection_manager = get_default_connection()
        
        if not connection_manager.validate_connection():
            print("❌ Failed to connect to Qdrant")
            print("   Make sure Qdrant is running or set QDRANT_EMBEDDED=true")
            return 1
        
        search_engine = HybridSearchEngine(connection_manager)
        query_processor = QueryProcessor()
        vector_operations = VectorOperations(connection_manager)
        
        # Validate collection
        if not search_engine.validate_collection_for_search(args.collection):
            print(f"❌ Collection '{args.collection}' is not ready for search")
            print("   Make sure the collection exists and contains vectors")
            return 1
        
        # Handle different modes
        if args.info:
            info = search_engine.get_collection_info(args.collection)
            print(f"\n📊 Collection '{args.collection}' Information:")
            print("=" * 50)
            for key, value in info.items():
                print(f"{key:20}: {value}")
            return 0
        
        if args.interactive:
            interactive_search_mode(search_engine, query_processor, args.collection)
            return 0
        
        # Direct search modes
        query_text = args.search or args.semantic
        if query_text:
            # Build search query
            sparse_weight = 1.0 - args.dense
            if not HybridSearchConfig.validate_weights(args.dense, sparse_weight):
                print(f"❌ Invalid weights: dense={args.dense}, sparse={sparse_weight}")
                return 1
            
            search_query = query_processor.build_search_query(
                query_text=query_text,
                dense_weight=args.dense,
                sparse_weight=sparse_weight,
                result_limit=args.limit,
                from_date=args.from_date,
                to_date=args.to_date,
                category=args.category,
                min_rating=args.min_rating
            )
            
            # Execute search
            processed_query = query_processor.process_query(search_query)
            
            if args.semantic:
                print(f"🔍 Semantic Search: {query_text}")
                results = search_engine.semantic_search_only(args.collection, processed_query)
            else:
                print(f"🔍 Hybrid Search: {query_text}")
                print(f"   Weights: {args.dense:.1%} dense, {sparse_weight:.1%} sparse")
                results = search_engine.hybrid_search(args.collection, processed_query)
            
            # Display results
            print(format_search_results(results, show_details=True))
            return 0
        
        # No specific action - show help
        print("Hybrid Search CLI - No action specified")
        print("Use --help for available options or --interactive for interactive mode")
        return 0
        
    except KeyboardInterrupt:
        print("\nOperation cancelled.")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())