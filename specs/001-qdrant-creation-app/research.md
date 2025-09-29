# Research: FastEmbed + Qdrant Hybrid Vector Architecture

## FastEmbed Model Selection

### Dense Vector Model: BAAI/bge-small-en-v1.5
**Decision**: Use BAAI/bge-small-en-v1.5 as dense embedding model  
**Rationale**: 
- 384 dimensions (optimal balance of quality vs performance)
- Strong English text understanding for product reviews/descriptions
- Excellent semantic similarity capabilities for search
- Well-supported in FastEmbed ecosystem

**Alternatives Considered**:
- sentence-transformers/all-MiniLM-L6-v2 (384D) - good but BGE performs better
- BAAI/bge-base-en-v1.5 (768D) - higher quality but 2x dimensions, slower
- text-embedding-ada-002 - requires OpenAI API, not local

### Sparse Vector Model: prithivida/Splade_PP_en_v1  
**Decision**: Use Splade++ English v1 for sparse keyword vectors
**Rationale**:
- State-of-the-art sparse representation learning
- Effective for keyword/exact match scenarios
- Complements dense semantic search well
- Supported natively in FastEmbed

**Alternatives Considered**:  
- TF-IDF vectorization - simpler but less effective
- BM25 features - good for exact match but lacks learned representations
- ColBERT - requires more complex setup

## Qdrant Configuration

### Named Vector Architecture
**Decision**: Single collection with two named vectors ("dense" + "sparse")
**Rationale**:
- Efficient storage and indexing
- Native hybrid search support
- Single collection management
- Consistent datetime payload across vector types

### Distance Metric: Cosine Similarity
**Decision**: Use cosine distance for dense vectors
**Rationale**:
- Standard for semantic similarity tasks
- Normalized vectors prevent magnitude bias
- Excellent for text embeddings
- Widely adopted pattern

## Hybrid Search Strategy

### Ranking Algorithm: RRF (Reciprocal Rank Fusion)
**Decision**: Implement RRF for combining dense + sparse results
**Rationale**:
- Proven effective for hybrid search scenarios
- Handles different score scales gracefully  
- Simple to implement and tune
- Better than simple weighted averaging

**Formula**: `RRF_score = 1/(k + dense_rank) + weight * 1/(k + sparse_rank)`
- Default k=60, weight=0.3 for sparse component

### Default Weighting: 70% Dense / 30% Sparse
**Decision**: Favor semantic similarity with keyword support
**Rationale**:
- Product reviews benefit more from semantic understanding
- Sparse vectors provide precision for specific terms
- User-configurable for different query types

## Performance Optimization

### Vector Dimensions & Indexing
- Dense: 384 dimensions with HNSW indexing
- Sparse: Up to 10,000 indices with appropriate pruning
- Target: <500ms search latency for hybrid queries

### Batch Processing
- Upsert operations: batches of 100 vectors
- Memory management for large mock data generation
- Progress tracking for long operations

## Mock Data Generation Strategy

### Content Type: Product Reviews
**Decision**: Generate product review/description text
**Rationale**:
- Rich semantic content for dense embeddings
- Varied vocabulary for sparse vector diversity
- Realistic business use case
- Natural datetime progression

### Volume & Distribution
- 1,000 documents total
- 12-month timestamp distribution  
- Balanced product categories
- Varied review lengths and sentiment

## Technical Integration Points

### FastEmbed Integration
```python
from fastembed import TextEmbedding, SparseTextEmbedding

# Dense embeddings
dense_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")

# Sparse embeddings  
sparse_model = SparseTextEmbedding(model_name="prithivida/Splade_PP_en_v1")
```

### Qdrant Collection Schema
```python
# Named vector configuration
vectors_config = {
    "dense": VectorParams(size=384, distance=Distance.COSINE),
    "sparse": SparseVectorParams()
}

# Payload indexing
payload_schema = {
    "datetime": PayloadSchemaType.DATETIME,
    "category": PayloadSchemaType.KEYWORD,
    "content": PayloadSchemaType.TEXT
}
```

## Development Environment

### Dependencies
- qdrant-client >= 1.7.0 (named vector support)
- fastembed >= 0.2.0 (latest models)
- numpy >= 1.24.0 (vector operations)
- pytest >= 7.0 (testing framework)

### Local Qdrant Setup
- Docker: `docker run -p 6333:6333 qdrant/qdrant`
- Or embedded: `pip install qdrant-client[fastembed]`
- Storage: local disk persistence recommended