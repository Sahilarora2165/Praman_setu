import re

from app.core.config import settings
from app.schemas.state import AgentResult, PipelineState
from app.services.executor import run_checks_in_sandbox
from app.services.llm import invoke_llm, should_use_live_llm


RETURN_SUBTRACT = "return a - b"


def _heuristic_patch(code: str, error_message: str) -> str:
    patched = code

    if "Expected" in error_message and RETURN_SUBTRACT in patched:
        patched = patched.replace(RETURN_SUBTRACT, "return a + b")

    if "ZeroDivisionError" in error_message and "return a / b" in patched:
        patched = patched.replace(
            "return a / b",
            "if b == 0:\n        return 0\n    return a / b",
        )

    if RETURN_SUBTRACT in patched and "def add(" in patched:
        patched = patched.replace(RETURN_SUBTRACT, "return a + b")

    if "yaml.load(" in patched and "yaml.safe_load(" not in patched:
        patched = patched.replace("yaml.load(", "yaml.safe_load(")

    patched = re.sub(r"subprocess\.run\(([^)]*?)shell\s*=\s*True", r"subprocess.run(\1shell=False", patched)

    if patched == code:
        patched = code + "\n# patchmind: no deterministic fix found; manual review suggested\n"
    return patched


def _strip_code_fences(text: str) -> str:
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text).strip()
    match = re.search(r"```(?:python)?\n([\s\S]*?)```", cleaned)
    return match.group(1).strip() if match else cleaned.strip()


def _clean_llm_text(text: str) -> str:
    return re.sub(r"<think>[\s\S]*?</think>", "", text).strip()



def diagnoser(state: PipelineState) -> PipelineState:
    error_context = state.request.error_message or "No explicit error provided by user."
    if should_use_live_llm():
        prompt = (
            "You are Diagnoser in a bug-fix pipeline. "
            "Analyze the bug and return a short diagnosis with likely root cause.\n\n"
            f"Error:\n{error_context}\n\n"
            f"Code:\n{state.request.broken_code}"
        )
        reply = invoke_llm(prompt, fast=True)
        diagnosis = _clean_llm_text(reply.text)
        state.provider = reply.provider
        state.model_used = reply.model
    else:
        diagnosis = (
            "Heuristic diagnosis: probable logic or safety issues were inferred from code patterns."
        )
        state.provider = "mock"
        state.model_used = "heuristic"

    state.diagnosis = diagnosis
    state.history.append(
        AgentResult(role="diagnoser", summary="Root cause located", output=diagnosis)
    )
    return state


def patcher(state: PipelineState) -> PipelineState:
    error_context = state.request.error_message or "No explicit error provided by user."
    if should_use_live_llm():
        prompt = (
            "You are Patcher. Return only corrected python code, no explanation. "
            "Preserve function signatures and keep patch minimal.\n\n"
            f"Diagnosis:\n{state.diagnosis}\n\n"
            f"Error:\n{error_context}\n\n"
            f"Code:\n{state.request.broken_code}"
        )
        if state.constraints:
            prompt += f"\n\nIMPORTANT: A previous patch attempt failed. Please resolve it by adhering to these feedback constraints:\n{state.constraints}"
        reply = invoke_llm(prompt, fast=False)
        patched = _strip_code_fences(reply.text)
        state.provider = reply.provider
        state.model_used = reply.model
    else:
        patched = _heuristic_patch(state.request.broken_code, error_context)

    state.patch = patched
    state.history.append(
        AgentResult(role="patcher", summary="Patch generated", output=patched)
    )
    return state


def critic(state: PipelineState) -> PipelineState:
    if should_use_live_llm():
        prompt = (
            "You are Critic. Score the patch from 0 to 1 and explain risks briefly.\n"
            "Respond as: SCORE:<float>\\nCOMMENT:<text>.\n\n"
            f"Original code:\n{state.request.broken_code}\n\n"
            f"Patched code:\n{state.patch}"
        )
        reply = invoke_llm(prompt, fast=True)
        critique = _clean_llm_text(reply.text)
        score_match = re.search(r"SCORE\s*:\s*(\d*\.?\d+)", critique)
        score = float(score_match.group(1)) if score_match else 0.8
    else:
        critique = "Heuristic critic: patch appears minimal and safe for validation gates."
        score = 0.82

    state.critique = critique
    state.history.append(
        AgentResult(role="critic", summary="Review complete", output=critique, score=score)
    )
    return state


def explainer(state: PipelineState) -> PipelineState:
    if should_use_live_llm():
        prompt = (
            "You are Explainer. Explain what changed in plain language in 3 short bullets.\n\n"
            f"Diagnosis:\n{state.diagnosis}\n\n"
            f"Patch:\n{state.patch}"
        )
        reply = invoke_llm(prompt, fast=True)
        explanation = _clean_llm_text(reply.text)
    else:
        explanation = (
            "- Applied deterministic bug and security hardening fixes based on code patterns.\n"
            "- Kept edits minimal to preserve original behavior and structure.\n"
            "- Returned corrected code with a diff-ready output for review."
        )

    state.explanation = explanation
    state.history.append(
        AgentResult(role="explainer", summary="Explanation generated", output=explanation)
    )
    return state


def validator(state: PipelineState) -> PipelineState:
    result = run_checks_in_sandbox(state.patch, state.request.test_code)
    state.accepted = result.passed
    state.gate_results = result.gate_results
    state.reflection = "\n".join(
        [
            f"{gate.name}: {gate.status}"
            for gate in state.gate_results
        ]
    )
    state.final_code = state.patch if result.passed else state.request.broken_code
    state.history.append(
        AgentResult(role="validator", summary="Gates evaluation complete", output=result.output)
    )
    return state


def reflector(state: PipelineState) -> PipelineState:
    # Compile the validation results and output errors
    errors = []
    for gate in state.gate_results:
        if gate.status == "failed":
            errors.append(f"Gate '{gate.name}' failed:\n{gate.output}")
    
    errors_str = "\n\n".join(errors)
    
    if should_use_live_llm():
        prompt = (
            "You are Reflector in a self-correcting bug-fix pipeline. "
            "A generated patch failed one or more validation gates (syntax, mypy, bandit, semgrep, pytest).\n\n"
            f"Original Code:\n{state.request.broken_code}\n\n"
            f"Attempted Patch:\n{state.patch}\n\n"
            f"Validation Failures:\n{errors_str}\n\n"
            "Analyze these failures. What went wrong? "
            "Output clear, actionable constraints/instructions for the patcher on the next attempt. "
            "Be precise (e.g. 'Fix the type signature of X', 'Ensure division by zero is handled', 'Do not use insecure library Y'). "
            "Keep it under 3-4 bullet points."
        )
        reply = invoke_llm(prompt, fast=True)
        feedback = _clean_llm_text(reply.text)
    else:
        feedback = "Reflector fallback: please ensure syntax is valid and all unit tests pass."

    state.constraints = feedback
    state.retry_count += 1
    state.history.append(
        AgentResult(role="reflector", summary=f"Retry attempt {state.retry_count} planned", output=feedback)
    )
    return state
