# PatchMind Workflow

## End-to-end flow

1. Intake
- Receive `filename`, `broken_code`, `error_message`, and optional tests.

2. Diagnoser
- Parse code context and identify probable bug class.
- Return structured diagnosis payload.

3. Patcher
- Generate candidate patch.
- Preserve original style and behavior where possible.

4. Critic
- Score patch correctness, safety, and maintainability.
- Flag risky edits.

5. Explainer
- Produce concise explanation for user confidence.

6. Reflector
- Run syntax, typing, security, and tests in sandbox.
- Accept or reject patch.

7. Memory Update
- Save successful fixes and bug signature into ChromaDB.

8. Stream UI Output
- Show per-agent events and final unified diff.

## Quality criteria

- Correctness: patch passes tests and preserves intended behavior.
- Safety: no high-severity static security findings.
- Stability: deterministic outputs under same input where feasible.
- Explainability: each patch has machine- and human-readable rationale.
