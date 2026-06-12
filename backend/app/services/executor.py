import ast
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from app.schemas.state import GateResult


@dataclass
class ExecutionResult:
    passed: bool
    output: str
    gate_results: list[GateResult]


def _run_command(command: list[str], cwd: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        command,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    combined = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode == 0, combined.strip() or "No output"


def run_checks_in_sandbox(code: str, test_code: str | None = None) -> ExecutionResult:
    gate_results: list[GateResult] = []

    try:
        ast.parse(code)
        gate_results.append(
            GateResult(
                name="syntax",
                status="passed",
                output="Python AST parse succeeded",
                blocking=True,
            )
        )
    except SyntaxError as exc:
        gate_results.append(
            GateResult(
                name="syntax",
                status="failed",
                output=f"SyntaxError: {exc}",
                blocking=True,
            )
        )
        return ExecutionResult(False, "Syntax gate failed", gate_results)

    with tempfile.TemporaryDirectory(prefix="patchmind_") as tmp:
        root = Path(tmp)
        target = root / "target.py"
        target.write_text(code, encoding="utf-8")

        if test_code:
            test_path = root / "test_target.py"
            test_path.write_text(test_code, encoding="utf-8")

        ok_mypy, out_mypy = _run_command(
            [sys.executable, "-m", "mypy", str(target), "--hide-error-context"],
            cwd=root,
        )
        gate_results.append(
            GateResult(
                name="mypy",
                status="passed" if ok_mypy else "failed",
                output=out_mypy,
                blocking=False,
            )
        )

        ok_bandit, out_bandit = _run_command(
            [sys.executable, "-m", "bandit", "-q", str(target)],
            cwd=root,
        )
        gate_results.append(
            GateResult(
                name="bandit",
                status="passed" if ok_bandit else "failed",
                output=out_bandit,
                blocking=False,
            )
        )

        ok_semgrep, out_semgrep = _run_command(
            [
                sys.executable,
                "-m",
                "semgrep",
                "scan",
                "--config=auto",
                str(target),
            ],
            cwd=root,
        )
        semgrep_status = "passed" if ok_semgrep else "failed"
        if "No module named semgrep" in out_semgrep:
            semgrep_status = "skipped"
        gate_results.append(
            GateResult(
                name="semgrep",
                status=semgrep_status,
                output=out_semgrep,
                blocking=False,
            )
        )

        if test_code:
            ok_pytest, out_pytest = _run_command(
                [sys.executable, "-m", "pytest", "-q", "test_target.py"],
                cwd=root,
            )
            gate_results.append(
                GateResult(
                    name="pytest",
                    status="passed" if ok_pytest else "failed",
                    output=out_pytest,
                    blocking=True,
                )
            )
        else:
            gate_results.append(
                GateResult(
                    name="pytest",
                    status="skipped",
                    output="No test_code provided by request",
                    blocking=True,
                )
            )

    blocking_failures = [g for g in gate_results if g.blocking and g.status == "failed"]
    summary = "All blocking gates passed" if not blocking_failures else "Blocking gates failed"
    return ExecutionResult(not blocking_failures, summary, gate_results)
