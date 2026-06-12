# PatchMind Tech Stack (from provided guidance)

## Backend

- LangGraph: multi-agent state-machine orchestration
- FastAPI + WebSocket: async API and real-time event streaming
- Groq API: primary high-speed inference
- Ollama: local/offline fallback model host
- Pydantic v2: strict typed schemas and state
- tree-sitter + tree-sitter-python: syntax/AST analysis
- pytest: test execution gate
- mypy: static type gate
- Bandit + Semgrep: security gates
- ChromaDB: persistent bug memory store
- Langfuse: tracing and observability

## Frontend

- React + Vite: fast modern UI delivery
- Tailwind CSS: utility-first styling foundation
- Zustand: lightweight state management
- react-diff-viewer-continued: patch diff rendering
- react-syntax-highlighter: code display

## Infrastructure

- Docker hardened sandbox profile:
  - `--network=none`
  - `--read-only`
  - `--cap-drop=ALL`
  - memory and PID limits

## Language models in plan

- Qwen 2.5 Coder 32B: patch generation
- Llama 3.1 8B Instant: diagnosis/review/explanation/reflection
