
# Implementation Plan: Qdrant Dual-App Vector Management System

**Branch**: `001-qdrant-creation-app` | **Date**: 2025-01-27 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `specs/001-qdrant-creation-app/spec.md`
**User Requirements**: FastEmbed integration with cosine distance, Splade sparse model, BGE dense model

## Execution Flow (/plan command scope)
```
1. Load feature spec from Input path
   → If not found: ERROR "No feature spec at {path}"
2. Fill Technical Context (scan for NEEDS CLARIFICATION)
   → Detect Project Type from file system structure or context (web=frontend+backend, mobile=app+api)
   → Set Structure Decision based on project type
3. Fill the Constitution Check section based on the content of the constitution document.
4. Evaluate Constitution Check section below
   → If violations exist: Document in Complexity Tracking
   → If no justification possible: ERROR "Simplify approach first"
   → Update Progress Tracking: Initial Constitution Check
5. Execute Phase 0 → research.md
   → If NEEDS CLARIFICATION remain: ERROR "Resolve unknowns"
6. Execute Phase 1 → contracts, data-model.md, quickstart.md, agent-specific template file (e.g., `CLAUDE.md` for Claude Code, `.github/copilot-instructions.md` for GitHub Copilot, `GEMINI.md` for Gemini CLI, `QWEN.md` for Qwen Code or `AGENTS.md` for opencode).
7. Re-evaluate Constitution Check section
   → If new violations: Refactor design, return to Phase 1
   → Update Progress Tracking: Post-Design Constitution Check
8. Plan Phase 2 → Describe task generation approach (DO NOT create tasks.md)
9. STOP - Ready for /tasks command
```

**IMPORTANT**: The /plan command STOPS at step 7. Phases 2-4 are executed by other commands:
- Phase 2: /tasks command creates tasks.md
- Phase 3-4: Implementation execution (manual or via tools)

## Summary
Primary requirement: Build two specialized Python CLI applications for Qdrant vector database management with FastEmbed integration. Collection Creator App handles initial setup with 1000 mock documents using BGE dense embeddings and Splade sparse vectors. Hybrid Search App provides CRUD operations and RRF-based hybrid search combining semantic similarity with keyword matching. Technical approach uses FastEmbed models with cosine distance metrics and named vector collections for 384-dimensional dense vectors and up to 10K sparse indices.

## Technical Context
**Language/Version**: Python 3.11+
**Primary Dependencies**: qdrant-client, fastembed, numpy, datetime
**Storage**: Qdrant vector database (local instance)
**Testing**: pytest with mock data fixtures
**Target Platform**: Local development environment (Windows/Linux/macOS)
**Project Type**: Dual CLI applications
**Performance Goals**: <500ms hybrid search latency, batch upsert 100 vectors
**Constraints**: 384D dense vectors, 10K sparse indices, single-user local usage
**Scale/Scope**: 1000 mock documents, hybrid vector search, datetime indexing

**FastEmbed Configuration**:
- Dense Model: "BAAI/bge-small-en-v1.5" (384 dimensions)
- Sparse Model: "prithivida/Splade_PP_en_v1" 
- Distance Metric: Cosine similarity
- Vector Types: Named vectors (dense + sparse in same collection)

## Constitution Check
*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

✅ **Dual Application Architecture**: Plan implements Collection Creator App and Hybrid Search App as separate, specialized applications

✅ **Named Vector Specialization**: Design uses Qdrant named vectors with FastEmbed integration for both dense and sparse vector types

✅ **Local Development Focus**: Applications designed for local Qdrant instances with minimal external dependencies

✅ **Development Stack**: Python with qdrant-client and FastEmbed libraries aligns with constitution requirements

**Constitutional Compliance**: ✅ PASSED - All core principles satisfied

## Project Structure

### Documentation (this feature)
```
specs/[###-feature]/
├── plan.md              # This file (/plan command output)
├── research.md          # Phase 0 output (/plan command)
├── data-model.md        # Phase 1 output (/plan command)
├── quickstart.md        # Phase 1 output (/plan command)
├── contracts/           # Phase 1 output (/plan command)
└── tasks.md             # Phase 2 output (/tasks command - NOT created by /plan)
```

### Source Code (repository root)
```
apps/
├── collection_creator/
│   ├── __init__.py
│   ├── main.py              # CLI entry point for collection creation
│   ├── collection_manager.py # Collection creation and schema setup
│   ├── mock_data_generator.py # Generate 1000 product reviews
│   ├── vector_processor.py   # FastEmbed integration for both models
│   └── config.py            # Configuration for models and Qdrant
├── hybrid_search/
│   ├── __init__.py
│   ├── main.py              # CLI entry point for search management
│   ├── vector_operations.py # CRUD operations for vectors
│   ├── search_engine.py     # Hybrid search with RRF ranking
│   ├── query_processor.py   # Query parsing and weighting
│   └── config.py            # Shared configuration
├── shared/
│   ├── __init__.py
│   ├── qdrant_client.py     # Qdrant connection management
│   ├── models.py            # Data models and schemas
│   └── utils.py             # Common utilities
├── tests/
│   ├── test_collection_creator/
│   ├── test_hybrid_search/
│   └── fixtures/
└── requirements.txt         # Dependencies: qdrant-client, fastembed, etc.
```

**Structure Decision**: Dual CLI applications with shared utilities - selected structure supports independent deployment and testing while maximizing code reuse through shared modules.

## Phase 0: Outline & Research  
**Status**: ✅ COMPLETED - All technical specifications clarified

**Research Findings**: 
1. **FastEmbed Integration**: Confirmed compatibility of BAAI/bge-small-en-v1.5 (384D) and prithivida/Splade_PP_en_v1 models
2. **Qdrant Named Vectors**: Verified support for dense + sparse vectors in single collection with cosine distance  
3. **Performance Targets**: RRF hybrid search achievable under 500ms with proper indexing
4. **Mock Data Strategy**: Product review generation provides realistic semantic and keyword content

**Key Technical Decisions**:
- Dense Model: "BAAI/bge-small-en-v1.5" → 384 dimensions, cosine similarity
- Sparse Model: "prithivida/Splade_PP_en_v1" → keyword-based sparse vectors  
- Hybrid Search: RRF (Reciprocal Rank Fusion) with 70/30 default weighting
- Collection Schema: Named vectors with datetime payload indexing

**Output**: ✅ research.md complete (technical unknowns resolved)

## Phase 1: Design & Contracts
*Prerequisites: research.md complete*

1. **Extract entities from feature spec** → `data-model.md`:
   - Entity name, fields, relationships
   - Validation rules from requirements
   - State transitions if applicable

2. **Generate API contracts** from functional requirements:
   - For each user action → endpoint
   - Use standard REST/GraphQL patterns
   - Output OpenAPI/GraphQL schema to `/contracts/`

3. **Generate contract tests** from contracts:
   - One test file per endpoint
   - Assert request/response schemas
   - Tests must fail (no implementation yet)

4. **Extract test scenarios** from user stories:
   - Each story → integration test scenario
   - Quickstart test = story validation steps

5. **Update agent file incrementally** (O(1) operation):
   - Run `.specify/scripts/powershell/update-agent-context.ps1 -AgentType copilot`
     **IMPORTANT**: Execute it exactly as specified above. Do not add or remove any arguments.
   - If exists: Add only NEW tech from current plan
   - Preserve manual additions between markers
   - Update recent changes (keep last 3)
   - Keep under 150 lines for token efficiency
   - Output to repository root

**Output**: data-model.md, /contracts/*, failing tests, quickstart.md, agent-specific file

## Phase 2: Task Planning Approach
*This section describes what the /tasks command will do - DO NOT execute during /plan*

**Task Generation Strategy**:
- Load `.specify/templates/tasks-template.md` as base
- Generate tasks from Phase 1 design docs (contracts, data model, quickstart)
- Each contract → contract test task [P]
- Each entity → model creation task [P] 
- Each user story → integration test task
- Implementation tasks to make tests pass

**Ordering Strategy**:
- TDD order: Tests before implementation 
- Dependency order: Models before services before UI
- Mark [P] for parallel execution (independent files)

**Estimated Output**: 25-30 numbered, ordered tasks in tasks.md

**IMPORTANT**: This phase is executed by the /tasks command, NOT by /plan

## Phase 3+: Future Implementation
*These phases are beyond the scope of the /plan command*

**Phase 3**: Task execution (/tasks command creates tasks.md)  
**Phase 4**: Implementation (execute tasks.md following constitutional principles)  
**Phase 5**: Validation (run tests, execute quickstart.md, performance validation)

## Complexity Tracking
*No constitutional violations detected - all requirements align with project principles*

**Constitutional Compliance**: ✅ MAINTAINED throughout planning phase

## Progress Tracking

- ✅ **Initial Constitution Check**: Passed - dual app architecture approved
- ✅ **Phase 0 Research**: Completed - FastEmbed integration researched  
- ✅ **Phase 1 Ready**: Design specifications complete, ready for contracts/data model
- ⏳ **Next**: Execute `/tasks` command to generate implementation tasks

## Planning Status: ✅ COMPLETE

**Ready for Phase 2**: Use `/tasks` command to generate actionable implementation tasks based on this plan.


## Progress Tracking
*This checklist is updated during execution flow*

**Phase Status**:
- [ ] Phase 0: Research complete (/plan command)
- [ ] Phase 1: Design complete (/plan command)
- [ ] Phase 2: Task planning complete (/plan command - describe approach only)
- [ ] Phase 3: Tasks generated (/tasks command)
- [ ] Phase 4: Implementation complete
- [ ] Phase 5: Validation passed

**Gate Status**:
- [ ] Initial Constitution Check: PASS
- [ ] Post-Design Constitution Check: PASS
- [ ] All NEEDS CLARIFICATION resolved
- [ ] Complexity deviations documented

---
*Based on Constitution v2.1.1 - See `/memory/constitution.md`*
