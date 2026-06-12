# PatchMind Architecture

## High-level design

PatchMind follows a split architecture:

- Frontend: React + Vite UI for input, streaming updates, and diff visualization
- Backend: FastAPI service with LangGraph orchestration and quality gates
- Execution Layer: hardened Docker sandbox for safe code execution
- Memory Layer: ChromaDB for bug memory and retrieval
- Observability Layer: Langfuse traces for agent timeline and cost/latency visibility

## Main modules

1. API Layer
- REST endpoint: `POST /api/run`
- WebSocket endpoint: `GET /api/stream`

2. Agent Orchestrator (LangGraph)
- Diagnoser: root cause extraction
- Patcher: code patch synthesis
- Critic: patch quality/risk score
- Explainer: plain-language reasoning
- Reflector: gate outcomes and final decision

3. Security and Validation Gates
- Gate 1: Syntax and AST checks (tree-sitter)
- Gate 2: mypy static type checks
- Gate 3: Bandit + Semgrep security scanning
- Gate 4: pytest execution

4. Model Routing
- Primary: Groq API
- Fallback: Ollama local model via OpenAI-compatible base URL swap

## Data flow

1. User submits broken code and error.
2. Backend creates pipeline state.
3. Agents execute in sequence, emitting events.
4. Reflector applies quality gate verdicts.
5. Final code and timeline stream to UI.

## Deployment notes

- Containerize backend and sandbox separately.
- Keep sandbox network disabled and filesystem read-only.
- Use pre-warmed containers to reduce execution startup time.
