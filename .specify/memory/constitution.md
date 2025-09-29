# QdrantTest Constitution
<!-- Two-app architecture for Qdrant hybrid vector operations -->

## Core Principles

### I. Dual Application Architecture
The project consists of exactly two specialized applications:
1. **Collection Creator App** - Creates collections with dense and sparse named vectors, handles initial data upserting
2. **Hybrid Search App** - Adds new vectors to existing collections and performs hybrid searches combining dense and sparse vectors

### II. Named Vector Specialization  
All applications must work exclusively with Qdrant's named vector feature, supporting both dense and sparse vector types within the same collection. Each vector type must be properly named and configured for optimal hybrid search performance.

## Application Requirements

### Collection Creator App
- Create collections with named dense and sparse vector configurations
- Define proper vector dimensions and distance metrics for each named vector
- Implement batch upsert operations for initial dataset population
- Provide collection schema validation and metadata management
- Support configurable indexing options for both vector types

### Hybrid Search App
- Add new vectors (both dense and sparse) to existing named vector collections
- Implement hybrid search combining dense semantic similarity with sparse keyword matching
- Support weighted search results from multiple named vectors
- Provide configurable result ranking and fusion algorithms
- Enable real-time vector addition without collection recreation

## Technical Standards

### Development Stack
- Python with qdrant-client library as the primary development stack
- Support for both embedded Qdrant and standalone server connections
- Implement proper error handling for connection failures and vector operations
- Include comprehensive logging for debugging hybrid search operations

### Local Development Focus
- Applications must run locally without external dependencies beyond Qdrant server
- Provide clear configuration for local development environments
- Enable testing with sample datasets containing both dense and sparse vectors
- Support development with mock hybrid search scenarios

## Development Workflow

### Implementation Standards
- Each app must be independently deployable and testable
- Support both synchronous and asynchronous operations where beneficial
- Implement proper separation of concerns between collection management and search operations
- Provide clear APIs for inter-app communication when needed

## Governance

Constitution supersedes all other development practices. All implementations must demonstrate:
1. **Collection Creator App**: Successful named vector collection creation and batch upsert capability
2. **Hybrid Search App**: Working vector addition and functional hybrid search with relevant results
3. Both apps must work with the same collection schema and named vector structure
4. Local deployment and testing capability for both applications

Complexity must be justified by hybrid search performance requirements or named vector functionality.

**Version**: 1.1.0 | **Ratified**: 2025-01-27 | **Last Amended**: 2025-01-27