from typing import Literal

from pydantic import BaseModel, Field


class BugFixRequest(BaseModel):
    filename: str
    language: Literal["python"] = "python"
    broken_code: str
    error_message: str = ""
    test_code: str | None = None


class AgentResult(BaseModel):
    role: str
    summary: str
    output: str
    score: float | None = None


class GateResult(BaseModel):
    name: str
    status: Literal["passed", "failed", "skipped"]
    output: str
    blocking: bool = False


class PipelineState(BaseModel):
    request: BugFixRequest
    provider: str = "mock"
    model_used: str = "heuristic"
    diagnosis: str = ""
    patch: str = ""
    critique: str = ""
    explanation: str = ""
    reflection: str = ""
    final_code: str = ""
    accepted: bool = False
    retry_count: int = 0
    constraints: str = ""
    hypotheses: list[str] = Field(default_factory=list)
    gate_results: list[GateResult] = Field(default_factory=list)
    history: list[AgentResult] = Field(default_factory=list)
