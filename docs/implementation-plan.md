# Implementation Plan

## Phase 1 (Current scaffold)

- Project structure created
- Backend FastAPI service created
- LangGraph workflow skeleton created
- Frontend dashboard created
- Architecture and workflow docs added

## Phase 2 (Functional integration)

- Add real prompts and structured outputs for each agent
- Implement parallel branches where useful (Critic and Explainer)
- Connect tree-sitter error node extraction
- Connect real sandbox command execution

## Phase 3 (Production hardening)

- Add full quality gates and result aggregation
- Add Chroma retrieval and similarity scoring
- Integrate Langfuse tracing end-to-end
- Add retries, backoff, and timeout guardrails

## Phase 4 (Evaluation)

- Expand golden dataset to 30+ cases
- Add automated regression metrics
- Add latency/cost dashboards
- Add CI pipeline for tests, lint, and type checks
