# Qdrant Hybrid Vector Management System

A dual-application vector management system built for Qdrant that combines semantic similarity search with keyword-based search using FastEmbed models. The system provides two specialized CLI applications: a Collection Creator for initializing vector databases with realistic mock data, and a Hybrid Search App for performing advanced vector operations and searches.

This implementation uses the BAAI/bge-small-en-v1.5 model for dense semantic embeddings and prithivida/Splade_PP_en_v1 for sparse keyword vectors, combining results using Reciprocal Rank Fusion (RRF) to deliver highly relevant search results. The system supports local development with embedded Qdrant, datetime-indexed payload filtering, and comprehensive CRUD operations for production vector database management.

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Create a collection with 100 sample documents
QDRANT_EMBEDDED=true python -m apps.collection_creator.main --count 100

# Search the collection
QDRANT_EMBEDDED=true python -m apps.hybrid_search.main --interactive

# Run complete demo
python demo.py
```

## 📋 Table of Contents

- [Installation](#installation)
- [System Architecture](#system-architecture)
- [Collection Creator App](#collection-creator-app)
- [Hybrid Search App](#hybrid-search-app)
- [Configuration](#configuration)
- [Advanced Usage](#advanced-usage)
- [Production Deployment](#production-deployment)

## Installation

### Prerequisites
- Python 3.11+
- 4GB+ RAM (for FastEmbed models)
- Optional: Docker for standalone Qdrant server

### Dependencies Installation

```bash
# Clone or initialize the project
git clone <repository-url>
cd qdrantTest

# Install Python dependencies
pip install -r requirements.txt

# Verify FastEmbed models can be downloaded
python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')"
```

### Qdrant Setup Options

**Option 1: Embedded Qdrant (Recommended for Development)**
```bash
export QDRANT_EMBEDDED=true
# No additional setup required
```

**Option 2: Standalone Qdrant Server**
```bash
# Using Docker (if available)
docker run -p 6333:6333 qdrant/qdrant

# Or download Qdrant binary from https://github.com/qdrant/qdrant/releases
./qdrant --config-path config/production.yaml
```

## System Architecture

The system follows a dual-application architecture with shared utilities:

```
apps/
├── collection_creator/          # App 1: Collection initialization
│   ├── main.py                 # CLI entry point
│   ├── collection_manager.py   # Qdrant collection setup
│   ├── mock_data_generator.py  # Realistic data generation
│   ├── vector_processor.py     # FastEmbed integration
│   └── config.py               # App configuration
├── hybrid_search/              # App 2: Search and management
│   ├── main.py                 # CLI entry point
│   ├── search_engine.py        # Hybrid search with RRF
│   ├── query_processor.py      # Query parsing and validation
│   ├── vector_operations.py    # CRUD operations
│   └── config.py               # App configuration
└── shared/                     # Shared utilities
    ├── qdrant_client.py        # Connection management
    ├── models.py               # Data structures
    └── utils.py                # RRF algorithm, logging
```

### FastEmbed Models
- **Dense Vectors**: BAAI/bge-small-en-v1.5 (384 dimensions, cosine distance)
- **Sparse Vectors**: prithivida/Splade_PP_en_v1 (keyword-based features)
- **Hybrid Search**: Reciprocal Rank Fusion with configurable weighting

## Collection Creator App

The Collection Creator App initializes Qdrant collections with realistic mock data and proper vector embeddings.

### Basic Usage

```bash
# Create collection with default settings (1000 documents)
QDRANT_EMBEDDED=true python -m apps.collection_creator.main

# Create smaller test collection
QDRANT_EMBEDDED=true python -m apps.collection_creator.main --count 100

# Create custom collection
QDRANT_EMBEDDED=true python -m apps.collection_creator.main \
  --collection my_vectors --count 500 --months 6

# Preview sample data without creating collection
python -m apps.collection_creator.main --preview
```

### Command Line Options

```bash
Options:
  -h, --help            Show help message
  -c, --collection NAME Collection name (default: hybrid_vectors)
  -n, --count COUNT     Number of documents (default: 1000)
  -m, --months MONTHS   Datetime span in months (default: 12)
  -o, --overwrite       Overwrite existing collection
  -p, --preview         Preview sample data only
  -l, --log-level LEVEL Logging level (DEBUG, INFO, WARNING, ERROR)
```

### What It Does

1. **Connects to Qdrant** (embedded or server mode)
2. **Creates Collection** with 384D dense vector configuration
3. **Generates Mock Data** - realistic product reviews across 10 categories
4. **Processes Vectors** - converts text to embeddings using FastEmbed models
5. **Upserts to Qdrant** - stores vectors with datetime payload indexing

### Sample Output
```bash
✅ Collection 'hybrid_vectors' created successfully!
   - 1000 documents processed
   - 12 months datetime span
   - FastEmbed models: BAAI/bge-small-en-v1.5 + prithivida/Splade_PP_en_v1

Next steps:
   - Use hybrid search app to search the collection
   - Run: python -m apps.hybrid_search.main --collection hybrid_vectors
```

## Hybrid Search App

The Hybrid Search App provides vector search capabilities and CRUD operations for existing collections.

### Interactive Search Mode

```bash
# Start interactive mode
QDRANT_EMBEDDED=true python -m apps.hybrid_search.main --interactive

# Interactive commands:
> search great quality product
> search battery life --dense 0.9 --limit 3
> search comfortable clothing --category Clothing
> semantic amazing performance
> info
> quit
```

### Direct Search Commands

```bash
# Basic hybrid search
QDRANT_EMBEDDED=true python -m apps.hybrid_search.main \
  --search "great product quality" --limit 5

# Semantic search only (100% dense)
QDRANT_EMBEDDED=true python -m apps.hybrid_search.main \
  --semantic "comfortable clothes" --dense 1.0

# Filtered search
QDRANT_EMBEDDED=true python -m apps.hybrid_search.main \
  --search "battery life" --category Electronics --min-rating 4.0

# Date-filtered search  
QDRANT_EMBEDDED=true python -m apps.hybrid_search.main \
  --search "quality issues" --from-date 2024-01-01 --to-date 2024-06-30
```

### Search Options

```bash
Options:
  -h, --help              Show help message
  -c, --collection NAME   Collection name (default: hybrid_vectors)
  -s, --search QUERY      Execute hybrid search
  --semantic QUERY        Execute semantic search only
  -i, --interactive       Start interactive mode
  -d, --dense WEIGHT      Dense weight 0.0-1.0 (default: 0.7)
  -l, --limit COUNT       Result limit (default: 10)
  --category CAT          Filter by category
  --min-rating RATING    Filter by minimum rating
  --from-date DATE        Filter from date (YYYY-MM-DD)
  --to-date DATE          Filter to date (YYYY-MM-DD)
  --info                  Show collection information
```

### Search Result Format

```
🔍 Found 3 results:
================================================================================
1. ID: 42 | Score: 0.8234
   Dense: 0.7123 | Sparse: 0.6891
   Date: 2024-03-15 14:22
   Category: Electronics | Rating: 4.5
   Content: Amazing performance and sleek design. Highly recommend for anyone...
--------------------------------------------------------------------------------
```

### Hybrid Search Weighting

The system combines dense (semantic) and sparse (keyword) search results:

- **Default**: 70% dense + 30% sparse (balanced semantic + keyword)
- **Semantic Focus**: 90% dense + 10% sparse (prioritize meaning)
- **Keyword Focus**: 30% dense + 70% sparse (prioritize exact terms)
- **Pure Semantic**: 100% dense (semantic similarity only)

## Configuration

### Environment Variables

```bash
# Qdrant connection
export QDRANT_HOST=localhost        # Qdrant server host
export QDRANT_PORT=6333            # Qdrant server port  
export QDRANT_EMBEDDED=true        # Use embedded Qdrant

# FastEmbed models
export DENSE_MODEL_NAME="BAAI/bge-small-en-v1.5"
export SPARSE_MODEL_NAME="prithivida/Splade_PP_en_v1"

# Collection defaults
export DEFAULT_COLLECTION_NAME="hybrid_vectors"
export DEFAULT_DATA_COUNT=1000
export BATCH_SIZE=100

# Search defaults
export DEFAULT_DENSE_WEIGHT=0.7
export DEFAULT_RESULT_LIMIT=10
export SEARCH_TIMEOUT_MS=500
```

### Model Configuration

The system uses specific FastEmbed models optimized for hybrid search:

```python
# Dense embeddings for semantic similarity
DENSE_MODEL = "BAAI/bge-small-en-v1.5"  # 384 dimensions
- Excellent English text understanding
- Fast inference (~100ms for batch of 10)
- Cosine distance for similarity

# Sparse embeddings for keyword matching  
SPARSE_MODEL = "prithivida/Splade_PP_en_v1"
- State-of-the-art sparse representations
- Effective keyword/exact match scenarios
- Complements dense semantic search
```

## Advanced Usage

### Custom Data Import

Replace the mock data generator with your own data:

```python
from apps.collection_creator.vector_processor import FastEmbedVectorProcessor
from shared.models import VectorEntry
from datetime import datetime

# Your custom data
documents = [
    {"id": 1, "text": "Your document text", "metadata": {...}},
    # ... more documents
]

# Process with FastEmbed
processor = FastEmbedVectorProcessor()
vector_entries = []

for doc in documents:
    dense_vector, sparse_vector = processor.process_text(doc["text"])
    entry = VectorEntry(
        id=doc["id"],
        dense_vector=dense_vector,
        sparse_vector=sparse_vector,
        datetime_payload=datetime.now(),
        content=doc["text"],
        metadata=doc["metadata"]
    )
    vector_entries.append(entry)
```

### Performance Tuning

```bash
# Batch size optimization (balance memory vs. speed)
export BATCH_SIZE=50          # Smaller batches for limited memory
export BATCH_SIZE=200         # Larger batches for faster processing

# Search performance
export SEARCH_TIMEOUT_MS=1000 # Increase timeout for large collections
export DEFAULT_RESULT_LIMIT=5 # Reduce for faster searches

# Model loading
export FASTEMBED_CACHE_PATH=/path/to/models  # Cache models locally
```

### Production Scaling

For production deployments with 10,000+ documents:

1. **Use Standalone Qdrant Server**
   ```bash
   # Deploy Qdrant with proper resources
   docker run -p 6333:6333 -v $(pwd)/qdrant_storage:/qdrant/storage qdrant/qdrant
   ```

2. **Optimize Collection Settings**
   ```python
   # Enable payload indexing for faster filtering
   collection_config.enable_payload_index = True
   collection_config.datetime_index = True
   ```

3. **Batch Processing**
   ```bash
   # Process large datasets in chunks
   python -m apps.collection_creator.main --count 10000 --batch-size 500
   ```

4. **Memory Management**
   ```bash
   # Monitor memory usage during processing
   python -m apps.collection_creator.main --log-level DEBUG
   ```

## Production Deployment

### Server Setup

```bash
# 1. Install dependencies in production environment
pip install -r requirements.txt

# 2. Configure Qdrant server
export QDRANT_HOST=your-qdrant-server.com
export QDRANT_PORT=6333

# 3. Create production collection
python -m apps.collection_creator.main \
  --collection production_vectors \
  --count 50000 \
  --log-level INFO

# 4. Verify search performance
python -m apps.hybrid_search.main \
  --collection production_vectors \
  --search "test query" \
  --log-level INFO
```

### Health Checks

```bash
# Collection status
python -m apps.hybrid_search.main --collection production_vectors --info

# Search performance test  
time python -m apps.hybrid_search.main --search "performance test" --limit 1

# Connection validation
python -c "from shared.qdrant_client import get_default_connection; print(get_default_connection().validate_connection())"
```

### Monitoring

Key metrics to monitor in production:
- **Search latency**: Target <500ms for hybrid searches
- **Memory usage**: FastEmbed models use ~2GB RAM
- **Vector count**: Track collection growth
- **Error rates**: Monitor failed searches and CRUD operations

---

## 🎯 Examples & Use Cases

### E-commerce Product Search
```bash
# Create product catalog
python -m apps.collection_creator.main --count 5000 --collection products

# Search for products
python -m apps.hybrid_search.main --search "wireless headphones" --category Electronics
```

### Document Search System  
```bash
# Interactive document exploration
python -m apps.hybrid_search.main --interactive --collection documents

# Commands in interactive mode:
> search project requirements --dense 0.9
> search budget analysis --from-date 2024-01-01
> semantic user feedback analysis
```

### Content Recommendation
```bash
# Find similar content
python -m apps.hybrid_search.main --semantic "machine learning tutorial" --limit 20
```

---

**🎉 You now have a production-ready hybrid vector management system with FastEmbed and Qdrant!**