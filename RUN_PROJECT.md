# PatchMind Run Guide (Complete)

This guide includes every required file change and run command.

## 0) Files you must configure before run

1. Backend env file:
- File: backend/.env
- Create from: backend/.env.example

2. Frontend env file:
- File: frontend/.env
- Create from: frontend/.env.example

## 1) Backend installation

Open terminal in backend folder and run:

```bash
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Notes:
- requirements.txt already exists at backend/requirements.txt
- On Windows, semgrep is auto-skipped by design in requirements.txt

## 2) Backend API and model configuration

Edit file backend/.env and set values as needed.

Minimum values for immediate local run (no paid API needed):

```env
ENABLE_LIVE_LLM=false
DEFAULT_PROVIDER=groq
GROQ_API_KEY=sample_replace_with_real_groq_key
```

For real Groq usage:

```env
ENABLE_LIVE_LLM=true
DEFAULT_PROVIDER=groq
GROQ_API_KEY=YOUR_REAL_GROQ_KEY
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_MODEL=qwen2.5-coder-32b
GROQ_FAST_MODEL=llama-3.1-8b-instant
```

For Ollama usage:

```env
ENABLE_LIVE_LLM=true
DEFAULT_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen2.5-coder:14b
OLLAMA_FAST_MODEL=llama3.1:8b
```

Optional observability keys in same file (leave blank if unused):
- LANGFUSE_PUBLIC_KEY
- LANGFUSE_SECRET_KEY
- LANGFUSE_HOST

## 3) Frontend installation and websocket configuration

Open terminal in frontend folder and run:

```bash
npm install
copy .env.example .env
```

If backend runs on default port, keep frontend/.env as:

```env
VITE_WS_URL=ws://localhost:8000/api/stream
```

If backend port/host changes, update VITE_WS_URL in frontend/.env.

## 4) Start backend

In backend folder:

```bash
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

Verify:
- http://localhost:8000/health
- http://localhost:8000/docs

## 5) Start frontend

In frontend folder:

```bash
npm run dev
```

Open:
- http://localhost:5173

## 6) Use the app (exact product contract)

Input:
1. Upload one .py file OR paste Python code in UI

Output:
1. Final corrected code
2. Diff view with red removed lines, green added lines, and add/remove counts
3. Reasoning explaining why the fix was applied

## 7) Quick sample input

Filename: target.py

Code:

```python
def add(a, b):
    return a - b
```

Expected result:
- Final code changes to return a + b
- Diff shows line removed/added
- Reasoning section explains logic-fix cause

## 8) Optional backend API call (without UI)

POST http://localhost:8000/api/run with:

```json
{
  "filename": "target.py",
  "language": "python",
  "broken_code": "def add(a, b):\n    return a - b\n"
}
```
