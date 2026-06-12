# PatchMind

PatchMind is a multi-agent Python bug-fixing system with a live frontend dashboard and a fully runnable backend pipeline.

## Included

- FastAPI API with WebSocket streaming
- LangGraph agent workflow: Diagnoser, Patcher, Critic, Explainer, Reflector
- Deterministic fallback patcher for immediate testing without API keys
- Optional live LLM mode via Groq or Ollama
- Validation gates: syntax, mypy, bandit, semgrep, pytest
- React + Vite frontend with timeline and gate report

## Local run

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Access

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs

## How live LLM mode works

By default, project runs in deterministic fallback mode and is fully testable.

To enable live LLM:

1. Open backend/.env
2. Set ENABLE_LIVE_LLM=true
3. Set DEFAULT_PROVIDER to groq or ollama
4. If groq is used, replace GROQ_API_KEY with your real key
5. If ollama is used, ensure local Ollama server is running and model names are valid

## Test quickly via UI

Use this sample in UI:

- Broken code

```python
def add(a, b):
	return a - b
```

- Error message

```text
Expected 5 but got -1
```

- Test code

```python
from target import add

def test_add():
	assert add(2, 3) == 5
```

Then click Run PatchMind. You will get agent timeline, diff, and gate results.
