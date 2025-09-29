# Tasks: Qdrant Dual-App Vector Management System

**Input**: Design documents from `specs/001-qdrant-creation-app/`
**Prerequisites**: plan.md (✅), research.md (✅), spec.md (✅)

## Setup & Dependencies

### T001: Project Structure Setup
- **Type**: Setup
- **Parallel**: [P] (independent files)
- **Description**: Create directory structure according to plan.md
- **Files**:
  - Create `apps/collection_creator/` with __init__.py, main.py, config.py
  - Create `apps/hybrid_search/` with __init__.py, main.py, config.py  
  - Create `shared/` with __init__.py, qdrant_client.py, models.py, utils.py
  - Create `tests/` with subdirectories for each app
- **Definition of Done**: Directory structure matches plan.md, all __init__.py files exist

### T002: Dependencies Installation
- **Type**: Setup
- **Parallel**: [P] (independent of file creation)
- **Description**: Set up Python dependencies and requirements
- **Files**: requirements.txt
- **Dependencies**: None
- **Tasks**:
  - Create requirements.txt with qdrant-client, fastembed, numpy, pytest, datetime
  - Test installation in clean virtual environment
  - Verify FastEmbed models can be loaded (BAAI/bge-small-en-v1.5, prithivida/Splade_PP_en_v1)
- **Definition of Done**: All dependencies install without errors, FastEmbed models download successfully

## Shared Components

### T003: Qdrant Client Module
- **Type**: Core
- **Parallel**: [P] (foundational module)
- **Description**: Implement shared Qdrant connection management
- **Files**: shared/qdrant_client.py
- **Dependencies**: T002 (dependencies)
- **Tasks**:
  - Create QdrantConnectionManager class
  - Support both embedded and remote Qdrant instances
  - Implement connection validation and retry logic
  - Add configuration loading (host, port, API key if needed)
- **Definition of Done**: Can connect to local Qdrant, handles connection errors gracefully

### T004: Data Models
- **Type**: Core  
- **Parallel**: [P] (schema definitions)
- **Description**: Define data models and schemas for vector operations
- **Files**: shared/models.py
- **Dependencies**: None
- **Tasks**:
  - Create VectorEntry model (ID, dense vector, sparse vector, datetime, metadata)
  - Create SearchQuery model (query text, weights, datetime filters)
  - Create SearchResult model (ID, score, content, metadata)
  - Create CollectionConfig model (name, vector dimensions, distance metric)
- **Definition of Done**: All data classes defined with proper type hints and validation

### T005: Utility Functions
- **Type**: Core
- **Parallel**: [P] (helper functions)
- **Description**: Common utilities for logging, datetime handling, and vector operations
- **Files**: shared/utils.py
- **Dependencies**: T004 (models)
- **Tasks**:
  - Implement logging setup with configurable levels
  - Create datetime utilities for mock data generation (12-month span)
  - Add vector validation utilities (dimension checking)
  - Create RRF (Reciprocal Rank Fusion) algorithm implementation
- **Definition of Done**: All utility functions tested and documented

## Collection Creator App

### T006: FastEmbed Vector Processor
- **Type**: Core
- **Parallel**: No (integrates with FastEmbed)
- **Description**: Implement FastEmbed integration for both dense and sparse models
- **Files**: apps/collection_creator/vector_processor.py
- **Dependencies**: T002 (FastEmbed), T004 (models)
- **Tasks**:
  - Initialize dense model (BAAI/bge-small-en-v1.5)
  - Initialize sparse model (prithivida/Splade_PP_en_v1)
  - Implement batch vector generation (100 vectors per batch)
  - Add error handling for model loading failures
- **Definition of Done**: Can generate both dense (384D) and sparse vectors from text

### T007: Mock Data Generator
- **Type**: Core
- **Parallel**: [P] (data generation)
- **Description**: Generate 1000 realistic product review documents
- **Files**: apps/collection_creator/mock_data_generator.py
- **Dependencies**: T005 (datetime utils)
- **Tasks**:
  - Generate 1000 product review texts with varied categories
  - Create realistic datetime distribution over 12 months
  - Include product metadata (category, rating, etc.)
  - Support configurable data volume and time ranges
- **Definition of Done**: Generates 1000 diverse product reviews with proper datetime distribution

### T008: Collection Manager
- **Type**: Core
- **Parallel**: No (depends on Qdrant client)
- **Description**: Handle Qdrant collection creation and schema setup
- **Files**: apps/collection_creator/collection_manager.py
- **Dependencies**: T003 (Qdrant client), T004 (models)
- **Tasks**:
  - Create collection with named vectors (dense: 384D cosine, sparse: indices)
  - Implement existing collection conflict handling (user confirmation)
  - Set up datetime payload indexing
  - Validate collection schema after creation
- **Definition of Done**: Creates collections with proper named vector configuration

### T009: Collection Creator CLI
- **Type**: Integration
- **Parallel**: No (orchestrates other components)
- **Description**: Main CLI entry point for collection creation app
- **Files**: apps/collection_creator/main.py
- **Dependencies**: T006, T007, T008
- **Tasks**:
  - Implement CLI argument parsing (collection name, data volume, etc.)
  - Orchestrate: collection creation → mock data generation → vector processing → upsert
  - Add progress tracking for long operations (batch upsert)
  - Provide summary statistics (vectors created, time taken)
- **Definition of Done**: CLI runs end-to-end, creates collection with 1000 mock documents

### T010: Collection Creator Tests
- **Type**: Test
- **Parallel**: [P] (test files)
- **Description**: Unit and integration tests for collection creator
- **Files**: tests/test_collection_creator/
- **Dependencies**: T006, T007, T008, T009
- **Tasks**:
  - Test vector processor with sample text
  - Test mock data generation quality and distribution
  - Test collection creation with mock Qdrant
  - Integration test: full collection creation workflow
- **Definition of Done**: All tests pass, >80% code coverage

## Hybrid Search App

### T011: Vector Operations Module
- **Type**: Core
- **Parallel**: [P] (CRUD operations)
- **Description**: Implement vector CRUD operations
- **Files**: apps/hybrid_search/vector_operations.py
- **Dependencies**: T003 (Qdrant client), T004 (models)
- **Tasks**:
  - Implement add_vector (with dense + sparse components)
  - Implement update_vector (amend existing by ID)
  - Implement delete_vector (with confirmation)
  - Add batch operations support (up to 100 vectors)
- **Definition of Done**: All CRUD operations work with named vectors, maintain datetime indexing

### T012: Query Processor
- **Type**: Core
- **Parallel**: [P] (query handling)
- **Description**: Process and validate search queries with weighting
- **Files**: apps/hybrid_search/query_processor.py
- **Dependencies**: T004 (models), T006 (vector processor)
- **Tasks**:
  - Parse user queries into dense and sparse components
  - Support configurable weighting (default 70% dense / 30% sparse)
  - Handle datetime range filters
  - Validate query parameters and vector dimensions
- **Definition of Done**: Processes queries with proper weighting and filtering

### T013: Hybrid Search Engine
- **Type**: Core
- **Parallel**: No (integrates multiple components)
- **Description**: Implement hybrid search with RRF ranking
- **Files**: apps/hybrid_search/search_engine.py
- **Dependencies**: T003 (Qdrant), T005 (RRF utils), T012 (query processor)
- **Tasks**:
  - Execute dense vector similarity search
  - Execute sparse vector keyword search
  - Combine results using RRF algorithm
  - Apply datetime filtering and result limiting
  - Target <500ms search latency
- **Definition of Done**: Returns ranked results combining dense + sparse search under 500ms

### T014: Hybrid Search CLI
- **Type**: Integration
- **Parallel**: No (orchestrates search operations)
- **Description**: Main CLI entry point for search management
- **Files**: apps/hybrid_search/main.py
- **Dependencies**: T011, T012, T013
- **Tasks**:
  - Implement search command with query and weight parameters
  - Implement add/update/delete vector commands
  - Add interactive search mode
  - Display formatted search results with scores and metadata
- **Definition of Done**: CLI provides all CRUD operations and hybrid search functionality

### T015: Hybrid Search Tests
- **Type**: Test
- **Parallel**: [P] (test files)
- **Description**: Unit and integration tests for hybrid search app
- **Files**: tests/test_hybrid_search/
- **Dependencies**: T011, T012, T013, T014
- **Tasks**:
  - Test CRUD operations with sample vectors
  - Test query processing with various inputs
  - Test hybrid search ranking and performance
  - Integration test: full search workflow with existing collection
- **Definition of Done**: All tests pass, search performance under 500ms validated

## Integration & Polish

### T016: End-to-End Integration Test
- **Type**: Integration Test
- **Parallel**: No (requires both apps)
- **Description**: Test complete workflow from creation to search
- **Files**: tests/test_integration.py
- **Dependencies**: T009 (creator), T014 (search)
- **Tasks**:
  - Run collection creator to build test collection
  - Execute various hybrid searches on created data
  - Test vector CRUD operations on collection
  - Validate performance targets (<500ms search, batch operations)
- **Definition of Done**: Full workflow works, performance targets met

### T017: Configuration Management
- **Type**: Polish
- **Parallel**: [P] (config files)
- **Description**: Centralized configuration for both apps
- **Files**: apps/collection_creator/config.py, apps/hybrid_search/config.py
- **Dependencies**: T003 (Qdrant client)
- **Tasks**:
  - Define Qdrant connection settings (host, port, embedded vs remote)
  - Configure FastEmbed model names and parameters
  - Set default search parameters (weights, result limits)
  - Support environment variable overrides
- **Definition of Done**: Both apps use centralized, configurable settings

### T018: Documentation & Examples
- **Type**: Documentation
- **Parallel**: [P] (documentation files)
- **Description**: Create usage documentation and examples
- **Files**: README.md, docs/examples/
- **Dependencies**: T016 (working system)
- **Tasks**:
  - Write installation and setup instructions
  - Create example usage for both apps
  - Document FastEmbed model requirements
  - Add troubleshooting guide for common issues
- **Definition of Done**: Clear documentation enables new users to run both apps

### T019: Performance Optimization
- **Type**: Polish
- **Parallel**: No (requires working system)
- **Description**: Optimize for target performance requirements
- **Files**: Multiple (optimization across components)
- **Dependencies**: T016 (baseline performance)
- **Tasks**:
  - Profile search performance and identify bottlenecks
  - Optimize vector processing batch sizes
  - Tune Qdrant collection parameters for best performance
  - Add performance monitoring and logging
- **Definition of Done**: Hybrid searches consistently under 500ms, batch operations optimized

### T020: Error Handling & Validation
- **Type**: Polish
- **Parallel**: [P] (error handling across apps)
- **Description**: Comprehensive error handling and user-friendly messages
- **Files**: All modules (add error handling)
- **Dependencies**: All core tasks (T006-T014)
- **Tasks**:
  - Add graceful handling for Qdrant connection failures
  - Validate vector dimensions before operations
  - Provide clear error messages for configuration issues
  - Handle FastEmbed model loading errors
- **Definition of Done**: Apps provide clear error messages, fail gracefully

## Task Dependencies & Execution Strategy

### Dependency Graph
```
T001, T002 (Setup) → T003, T004, T005 (Shared) → 
├── T006, T007, T008 → T009 → T010 (Collection Creator)
└── T011, T012, T013 → T014 → T015 (Hybrid Search)
└── T016 (Integration) → T017, T018, T019, T020 (Polish)
```

### Parallel Execution Examples
- **Wave 1**: T001, T002 (setup can run in parallel)
- **Wave 2**: T003, T004, T005 (shared components, after setup)
- **Wave 3**: T006+T007, T011+T012 (app components in parallel)
- **Wave 4**: T010, T015, T017 (testing and config in parallel)

### Estimated Timeline
- **Total Tasks**: 20 numbered tasks
- **Estimated Effort**: 15-20 hours (with parallel execution)
- **Critical Path**: Setup → Shared → Creator CLI → Search CLI → Integration
- **Validation**: Performance targets (<500ms search) and functional requirements

## Ready for Implementation

All tasks are defined with clear dependencies, success criteria, and parallel execution opportunities. The task list supports Test-Driven Development (TDD) with tests defined before implementation where appropriate.

**Status**: ✅ Ready for `/implement` command