# PatchMind — Final Architecture
## Code Generation + Debug Assistant | Capgemini AgentifAI Buildathon 2026

> **One-line positioning:** Other AI tools propose fixes. PatchMind proves them — by running every patch through a hardened sandbox with auto-generated tests and a diff-based security regression check before the user ever sees it.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Complete Workflow — External View](#2-complete-workflow--external-view)
3. [Complete Pipeline — Internal View](#3-complete-pipeline--internal-view)
4. [The 5 LLM Agents — Deep Specification](#4-the-5-llm-agents--deep-specification)
5. [The 7 Deterministic Tools](#5-the-7-deterministic-tools)
6. [Core Techniques — How They Work](#6-core-techniques--how-they-work)
7. [Multi-Model Strategy](#7-multi-model-strategy)
8. [Sandboxing and Isolation](#8-sandboxing-and-isolation)
9. [Language Support](#9-language-support)
10. [Security — 5-Layer Defense](#10-security--5-layer-defense)
11. [Latency Budget — Honest Numbers](#11-latency-budget--honest-numbers)
12. [Technology Stack](#12-technology-stack)
13. [Data Flow — Step by Step](#13-data-flow--step-by-step)
14. [Error Handling and Edge Cases](#14-error-handling-and-edge-cases)
15. [Unique Differentiators](#15-unique-differentiators)
16. [Repository Structure](#16-repository-structure)

---

## 1. System Overview

### What PatchMind Does

PatchMind is a closed-loop multi-agent debug assistant. A developer pastes buggy code or uploads a file, says anything from "fix this" to nothing at all, and receives:

- A minimal unified diff (the patch)
- A failing test that proves the bug existed
- A reasoning trace explaining why the fix works
- A semantic explanation of what changed in behavior
- A 5-layer security review of the patch
- Downstream impact warnings for callers and callees

The patch only reaches the developer after passing all validation gates. PatchMind does not propose — it proves.

### Architecture at a Glance

```
5 LLM Agents      — Diagnoser, Patcher, Critic, Explainer, Reflector
7 Deterministic   — Smart Input, Context Builder, Validator,
  Tools             Sandbox, Bug Memory, Diff Regression, AST Patterns
1 Sandbox         — Hardened Docker with network=none, cap-drop=ALL
2 Models          — Llama 3.1 8B (fast classification) +
                    Qwen 2.5 Coder 32B (code generation)
2 LLM Providers   — Groq (primary, fast) + Ollama (local fallback)
Target Latency    — Under 10s wall-clock, streaming begins at ~5s
Languages         — 6 Tier-1, 9 Tier-2, 100+ Tier-3 via DefaultAdapter
```

### Design Principles

| Principle | What It Means |
|---|---|
| Prove, Don't Propose | Every patch is tested before the user sees it |
| Evidence Over Speculation | LLM sees runtime trace and scanner output, not just raw code |
| Right Tool for the Right Job | LLMs for reasoning; deterministic code for everything else |
| Latency Is a Feature | Streaming begins at 5s; wall-clock under 10s |
| Multi-Layer Safety | 5 independent safety checks, each catching what others miss |
| Honest Failure Modes | Low confidence is surfaced, not hidden |
| Compound Value | System improves with every bug it fixes via bug memory |

---

## 2. Complete Workflow — External View

### How Users Interact With PatchMind

Users interact exactly like they use ChatGPT or Claude — paste code, say what they want (or nothing), and get results. The interface accepts four input modes:

**Mode 1 — Code + Error Message (richest input)**
```
User pastes code AND error:
  def calculate(numbers):
      return sum(numbers) / len(numbers)

  ZeroDivisionError: division by zero at line 2

PatchMind: Has full context, goes straight to diagnosis.
```

**Mode 2 — Code Only, No Error (most common)**
```
User pastes code, says "fix this" or "check for bugs":
  def calculate(numbers):
      return sum(numbers) / len(numbers)

PatchMind: Runs the code itself, catches ZeroDivisionError,
           proceeds with full context.
```

**Mode 3 — File Upload**
```
User uploads: main.py, utils.py, handler.py
Says: "something breaks when I call process_user()"

PatchMind: Reads all files, builds cross-file call graph,
           finds the issue across file boundaries.
```

**Mode 4 — Screenshot of Error**
```
User uploads screenshot of terminal showing stack trace.

PatchMind: OCR extracts error text, proceeds normally.
```

### What the User Sees — UI Flow

```
1. User pastes code + optional error in the input panel

2. Live agent progress stream appears immediately:
   ⚙️  Reading your code...               (0.2s)
   🔍  Building context and tracing...    (1.2s)
   🧠  Diagnosing root cause...           (2.2s)
   🔧  Generating patch...                (4.1s)
   ✅  Validating fix (5 gates)...        (7.6s)
   📝  Preparing explanation...           (streaming from 7.9s)

3. Three output tabs appear as content streams in:

   [DIFF VIEW]
   - Git-style unified diff with syntax highlighting
   - Lines changed count ("Only 3 lines changed")
   - Accept Patch / Reject / Create PR buttons
   - Confidence score with color indicator

   [REASONING]
   - Why the bug existed (root cause)
   - Which hypothesis was used and why
   - What the fix does semantically
   - What callers/callees might be affected

   [TESTS]
   - Generated failing test (now passing)
   - Existing test suite results if provided
   - "Regression test saved — this bug cannot silently return"

   [SAFETY]
   - 5-layer security report
   - Security posture: improved / neutral / review needed
   - Specific vulnerabilities introduced or fixed

4. Agent Timeline panel (sidebar):
   - Visual timeline of all 5 agents and 7 tools
   - Real timing per stage
   - Powered by Langfuse traces
```

### Supported Languages

| Tier | Languages | What Works |
|---|---|---|
| Tier 1 (Full Depth) | Python, JavaScript, TypeScript, Java, Go, Rust | All 7 features |
| Tier 2 (Strong) | Ruby, PHP, C#, Kotlin, C, C++, Swift, Scala, Dart | 5 of 7 features |
| Tier 3 (Core) | Any tree-sitter language (~100+) | 4 of 7 via DefaultAdapter |

**The system never returns "language not supported."**

---

## 3. Complete Pipeline — Internal View

### Architecture Diagram

```
                        USER INPUT
            (code ± error ± file upload ± screenshot)
                              │
                              ▼
            ┌──────────────────────────────────────┐
            │     TOOL 1: SMART INPUT HANDLER      │  deterministic
            │  • Language auto-detection            │  ~0.2s
            │  • Auto-execute if no error           │
            │  • OCR if screenshot                  │
            │  • Fast-path classifier               │
            │  • Multi-file mode routing            │
            └─────────────────┬────────────────────┘
                              │
                   ┌──────────▼──────────┐
                   │  FAST PATH?         │
                   │  (clear error +     │
                   │   small snippet)    │
                   └──┬──────────────┬──┘
                   YES│              │NO
                      │              ▼
                      │  ┌───────────────────────────────┐
                      │  │   TOOL 2: CONTEXT BUILDER     │  deterministic
                      │  │   Four subtasks in parallel:  │  ~1.0s
                      │  │                               │
                      │  │  ┌──────────────────────────┐ │
                      │  │  │ Execution Tracer          │ │
                      │  │  │ sys.settrace → captures   │ │
                      │  │  │ runtime variable values   │ │
                      │  │  └──────────────────────────┘ │
                      │  │  ┌──────────────────────────┐ │
                      │  │  │ Call Graph (tree-sitter)  │ │
                      │  │  │ 3 callers + 2 callees    │ │
                      │  │  └──────────────────────────┘ │
                      │  │  ┌──────────────────────────┐ │
                      │  │  │ AST Extraction            │ │
                      │  │  │ 10 lines + function sig   │ │
                      │  │  └──────────────────────────┘ │
                      │  │  ┌──────────────────────────┐ │
                      │  │  │ Bug Memory Search         │ │
                      │  │  │ ChromaDB top-2 similar    │ │
                      │  │  └──────────────────────────┘ │
                      │  └───────────────┬───────────────┘
                      │                  │
                      │  Context Package (~150 lines, high signal)
                      │                  │
                      └──────────►───────┘
                                  │
                                  ▼
            ┌──────────────────────────────────────┐
            │     AGENT 1: DIAGNOSER               │  LLM #1
            │     Model: Llama 3.1 8B (Groq)       │  ~1.0s
            │                                      │
            │  • 3 ranked hypotheses with evidence  │
            │  • Auto-generated failing test        │
            │  • Root cause in one sentence         │
            │  • Affected scope classification      │
            │  • risk_if_wrong per hypothesis       │
            └─────────────────┬────────────────────┘
                              │
                              ▼
            ┌──────────────────────────────────────┐
            │     AGENT 2: PATCHER                 │  LLM #2
            │     Model: Qwen 2.5 Coder 32B (Groq) │  ~2-3s
            │                                      │
            │  • Takes top hypothesis (H1)          │
            │  • Receives generated failing test    │
            │  • Receives similar past fix          │
            │  • Produces minimal unified diff      │
            │  • Structured JSON output (Pydantic)  │
            └─────────────────┬────────────────────┘
                              │
            ┌─────────────────▼────────────────────┐
            │     TOOL 3: VALIDATOR (5 Gates)      │  deterministic
            │                                      │  ~3.5s
            │  Gate 1: SYNTAX (tree-sitter)  0.1s  │
            │  └── fail-fast: skip rest if broken  │
            │                                      │
            │  Gates 2-4 IN PARALLEL:        3.0s  │
            │  ├── Gate 2: TYPE CHECK               │
            │  ├── Gate 3: SECURITY SCAN            │
            │  └── Gate 4: TESTS (sandbox)          │
            │                                      │
            │  Gate 5: DIFF REGRESSION       0.3s  │
            │  └── reject if patch worsens          │
            │      security posture                 │
            └──────────┬───────────────┬────────────┘
                       │               │
                     PASS            FAIL
                       │               │
                       │   ┌───────────▼──────────┐
                       │   │  AGENT 5: REFLECTOR  │  LLM #5
                       │   │  Llama 3.1 8B (Groq) │  ~0.6s
                       │   │  (conditional only)   │  (only on fail)
                       │   │                       │
                       │   │  Decides:             │
                       │   │  • refine H1          │
                       │   │  • escalate to H2     │
                       │   │  • escalate to H3     │
                       │   │  • give_up            │
                       │   └───────────┬───────────┘
                       │               │
                       │   (loops to Patcher, max 2 retries)
                       │
                       ▼
            ┌─────────────────────────────────────────────┐
            │      PARALLEL DUET — ZERO ADDED LATENCY     │
            │                                              │
            │  ┌───────────────┐   ┌────────────────────┐  │
            │  │ AGENT 3:      │   │ AGENT 4: EXPLAINER  │  │
            │  │ CRITIC        │   │ Llama 3.1 8B        │  │
            │  │ Llama 3.1 8B  │   │ STREAMS to UI       │  │
            │  │ ~0.7s         │   │ ~1.1s               │  │
            │  │               │   │                     │  │
            │  │ Scores 0-10   │   │ Reasoning trace     │  │
            │  │ Accept/Reject │   │ Semantic diff       │  │
            │  │ Safety review │   │ Downstream impact   │  │
            │  └───────┬───────┘   └──────────────────┬─┘  │
            │          │                               │    │
            │  If reject: cancel Explainer stream       │    │
            │  If accept: Explainer already streaming  │    │
            └─────────────────────┬───────────────────┘
                                  │ max(0.7, 1.1) = 1.1s
                                  ▼
            ┌──────────────────────────────────────┐
            │         REACT UI OUTPUT              │
            │  • Diff view + syntax highlighting   │
            │  • Reasoning panel (streamed)         │
            │  • Test results                       │
            │  • Safety trace (5-layer)             │
            │  • Agent timeline (Langfuse)          │
            │  • Accept / Reject / Create PR        │
            └──────────────────────────────────────┘

HAPPY PATH:        ~9-10s wall-clock, ~8s perceived (streaming)
WITH ONE RETRY:    ~15-16s
FAST PATH:         ~7s (bypasses Diagnoser for obvious errors)
```

### LangGraph State Machine

```python
# The shared state passed between all agents and tools
class PatchMindState(BaseModel):
    # Input
    raw_input:          RawInput
    language:           str
    
    # Context
    context_package:    ContextPackage | None = None
    
    # Diagnosis
    hypotheses:         list[Hypothesis] = []
    generated_test:     str | None = None
    root_cause:         str | None = None
    
    # Patch
    current_patch:      PatcherOutput | None = None
    hypothesis_used:    str | None = None   # H1, H2, or H3
    
    # Validation
    validator_report:   ValidatorReport | None = None
    retry_count:        int = 0             # hard limit: 2
    failed_hypotheses:  list[str] = []
    
    # Quality
    critic_verdict:     CriticVerdict | None = None
    explanation:        ExplainerOutput | None = None
    reflector_decision: ReflectorDecision | None = None
    
    # Flags
    fast_path:          bool = False
    human_review_flag:  bool = False
    confidence_level:   Literal["high", "medium", "low"] = "medium"

# Routing logic
def route_after_validator(state: PatchMindState) -> str:
    if state.validator_report.overall_passed:
        return "parallel_critic_explainer"
    if state.retry_count >= 2:
        state.human_review_flag = True
        return "explainer"          # explain what we tried
    return "reflector"

def route_after_reflector(state: PatchMindState) -> str:
    decision = state.reflector_decision
    if decision.strategy == "give_up":
        state.human_review_flag = True
        return "explainer"
    return "patcher"                # retry with new hypothesis/constraint

def route_after_critic(state: PatchMindState) -> str:
    if state.critic_verdict.action == "reject":
        if state.retry_count < 2:
            return "reflector"
        return "explainer_with_flag"
    return "done"                   # explainer already streamed
```

---

## 4. The 5 LLM Agents — Deep Specification

### Agent 1 — Diagnoser

**Purpose:** Generate ranked competing hypotheses about the root cause + write a failing test that proves the bug exists. All in one structured LLM call.

**Model:** Llama 3.1 8B Instant on Groq
**Latency:** ~1.0s
**Temperature:** 0.2 (slight diversity in hypotheses, mostly deterministic)
**Token budget:** 3000 in / 600 out

**Why 8B for this task:** Hypothesis generation is classification and structured reasoning, not creative code generation. 8B handles it reliably at 750 tokens/second on Groq. Using 32B here would add 1.5 seconds for no quality gain.

**Why test generation is merged here (not a separate agent):**
The information needed to write a failing test is identical to the information needed to diagnose the bug — same context package, same reasoning. Separating them would cost one full LLM call (~1.5s) for zero quality gain. One structured JSON output delivers both.

**How Hypothesis Ranking Works Internally:**

```
INPUT: Context Package (runtime trace + call graph + AST + past fixes)

INTERNAL REASONING (ReAct pattern):
  Step 1: Read execution trace — what actually happened at runtime?
  Step 2: Read call graph — could this be the caller's fault?
  Step 3: Read AST — any static patterns that explain the error?
  Step 4: Read past fixes — have we seen something similar?
  Step 5: Form 3 competing theories, score each by evidence weight

OUTPUT (structured JSON):
  Hypothesis 1 (confidence 0.82): transform() doesn't handle empty list
    evidence: ["runtime trace shows data=[] at call",
               "result=[] after transform — confirms empty propagation"]
    fix_direction: "add empty list guard in transform()"
    risk_if_wrong: "caller may still send bad data types"

  Hypothesis 2 (confidence 0.45): caller passes unvalidated input
    evidence: ["main() calls process(user_data) with no type check"]
    fix_direction: "add input validation at caller boundary"
    risk_if_wrong: "other callers may need same fix"

  Hypothesis 3 (confidence 0.21): type mismatch in data pipeline
    evidence: ["metrics dict accessed without type assertion"]
    fix_direction: "assert or convert data type before passing"
    risk_if_wrong: "may need wider refactor"

  generated_test: "def test_process_handles_empty_input():
                       result = process([])
                       assert result is not None"
```

**Output Schema:**
```python
class DiagnoserOutput(BaseModel):
    root_cause:             str
    affected_scope:         Literal["local", "caller", "callee",
                                    "cross_file", "ambient"]
    hypotheses:             list[Hypothesis]   # exactly 3, ranked
    generated_test:         str                # idiomatic for language
    test_assertion_summary: str                # one-liner
    requires_clarification: bool               # only if ALL confidence < 0.25
    clarification_question: str | None

class Hypothesis(BaseModel):
    id:           str                          # "H1", "H2", "H3"
    theory:       str
    evidence:     list[str]                    # cites specific trace lines
    confidence:   float                        # 0.0-1.0
    fix_direction:str
    risk_if_wrong:str                          # what breaks if wrong
```

**Clarification Policy:**
- `requires_clarification` is True ONLY when all 3 hypothesis confidence scores are below 0.25
- When triggered: pipeline pauses, UI shows question, user answer re-injected as context
- Maximum 1 clarification round — after that, proceed with best hypothesis and flag as low confidence

---

### Agent 2 — Patcher

**Purpose:** Generate a minimal, correct, style-compliant unified diff. Must make the generated failing test pass.

**Model:** Qwen 2.5 Coder 32B on Groq
**Latency:** ~2-3s (honest range depending on patch complexity)
**Temperature:** 0.1 (near-deterministic — bug fixes should be consistent)
**Token budget:** 4500 in / 800 out

**Why Qwen 2.5 Coder 32B:**
Qwen 2.5 Coder 32B outperforms Llama 3.3 70B on HumanEval, MBPP, and SWE-bench. Code-specialized beats general-purpose even at smaller size. This is the hardest task in the pipeline — generating code that is correct, minimal, readable, and secure simultaneously — so it gets the strongest model.

**Why not 70B:** The 32B code specialist beats 70B general on code tasks AND is faster. 70B would add 3+ seconds for worse output on code-specific benchmarks.

**What the Patcher receives:**
```
- Top hypothesis: {theory, evidence, fix_direction, confidence}
- Generated failing test: "must make THIS pass"
- Exact buggy function only (not full file)
- Coding style constraints (from .editorconfig or auto-detected)
- Public API constraint: "cannot change function signatures"
- Similar past fix from bug memory (few-shot example)
- Blocked patterns: "never use shell=True, never eval user input"
```

**How Structured Output Prevents Hallucination:**

Instead of asking "return a fix in JSON format" (vague, error-prone), the Patcher receives a Pydantic class definition and fills it:

```python
class PatcherOutput(BaseModel):
    unified_diff:               str
    confidence:                 float
    lines_changed:              int          # flagged if > 15
    approach:                   str          # one sentence
    hypothesis_used:            str          # H1, H2, or H3
    potential_side_effects:     list[str]
    safety_constraints_respected: list[str]
    api_signature_preserved:    bool         # hard rule
    new_imports_required:       list[str]
    blocked_reason:             str | None   # if cannot fix safely
    alternative_approach:       str | None   # if blocked

# blocked_reason routing:
# if blocked_reason is not None:
#   → Reflector receives it, decides: escalate_h2 or give_up
#   → give_up → Explainer runs with "human review" flag
```

**Hard Constraints in System Prompt:**
```
RULES (never violate):
1. Change MINIMUM lines — if you need more than 15, explain why
2. Do NOT change public function signatures
3. Do NOT add imports unless strictly required
4. Your patch MUST make this test pass: [test]
5. Match this coding style: [style rules]
6. NEVER use: eval(), exec(), shell=True, hardcoded credentials
7. Output ONLY the JSON schema. No markdown. No preamble.
```

---

### Agent 3 — Critic (Parallel with Explainer)

**Purpose:** Score the patch against an anchored rubric. Catch semantic issues that deterministic validators cannot — missing authorization checks, IDOR vulnerabilities, business-logic violations, patches that technically pass tests but are logically wrong.

**Model:** Llama 3.1 8B Instant on Groq
**Latency:** ~0.7s
**Temperature:** 0.0 (deterministic verdicts — no randomness in security decisions)
**Token budget:** 3500 in / 400 out

**Why the Critic exists (not just the Validator):**
Deterministic validators catch ~70% of bad patches — syntax failures, type errors, test failures, known vulnerability patterns. The remaining ~30% are semantic issues: a patch that passes all 5 gates but removes an authorization check, or fixes the bug but introduces a race condition, or works correctly but violates the team's domain logic. These require LLM reasoning. The Critic provides it.

**Why it runs in parallel with Explainer (zero latency cost):**
```python
async def post_validation(state):
    critic_task    = asyncio.create_task(critic_agent(state))
    explainer_task = asyncio.create_task(explainer_agent(state))

    # Critic finishes first (0.7s < 1.1s)
    verdict = await critic_task

    if verdict.action == "reject":
        explainer_task.cancel()     # don't waste compute on rejected patch
        return await reflector(verdict)

    # Explainer has been running for 0.7s already
    # Only 0.4s more to wait for full explanation
    explanation = await explainer_task
    return finalize(state, explanation, verdict)

# Wall-clock cost: max(0.7, 1.1) = 1.1s
# Without Critic: 1.1s
# With Critic:    1.1s
# Difference:     zero
```

**Output Schema:**
```python
class CriticVerdict(BaseModel):
    score:                  int    # 0-10
    action:                 Literal["accept", "regenerate",
                                    "reject", "ask_user"]
    confidence:             float
    safety_concerns:        list[str]
    correctness_concerns:   list[str]
    minimality_concerns:    list[str]
    feedback_for_patcher:   str | None  # if regenerate
    user_question:          str | None  # if ask_user (rare)

# ask_user policy: only when score < 3/10 AND specific failure
# cannot be identified. Limit: 1 ask per session.
```

**What the Critic checks (rubric):**
```
CORRECTNESS (40% of score):
  - Does the patch address the diagnosed root cause (not a symptom)?
  - Are there callsites the patch breaks that tests didn't cover?
  - Is there a simpler correct approach?

SAFETY (40% of score):
  - Did the patch remove any authorization/authentication check?
  - Does it introduce IDOR, TOCTOU, or race conditions?
  - Are there any business-logic violations the static scanners missed?

QUALITY (20% of score):
  - Is the patch minimal (< 15 lines preferred)?
  - Is it idiomatic for the language?
  - Will a future developer understand this change?
```

---

### Agent 4 — Explainer (Streams to UI in Parallel with Critic)

**Purpose:** Generate three human-readable outputs in one call: reasoning trace, semantic diff, downstream impact. Streams to UI so the developer sees text immediately.

**Model:** Llama 3.1 8B Instant on Groq
**Latency:** ~1.1s full / ~0.3s to first streamed token
**Temperature:** 0.3 (slight variation for natural prose)
**Token budget:** 3000 in / 800 out, streamed

**Why it streams:** Wall-clock might be 9-10 seconds but the developer sees the first explanation words at ~8 seconds. Psychologically, streaming output at 8 seconds feels dramatically faster than a spinner that resolves at 10 seconds. Perceived latency is the metric that matters for UX.

**Why it runs after validation (not during):** The Explainer's explanation is grounded in real validated results — actual test pass/fail, actual security findings, actual diff. If it ran before validation, it would be narrating unproven output. Running after means it cannot hallucinate about test outcomes because those are facts, not predictions.

**Three Outputs in One Call:**

**Output 1 — Reasoning Trace:**
```
ROOT CAUSE:
transform() was called with an empty list. It returned [],
and result[0] then raised IndexError because index 0 doesn't
exist on an empty list.

WHY H1 WAS CHOSEN:
Runtime trace confirmed data=[] at the transform() call.
Result was confirmed empty [] before the crash.
2 similar past fixes in bug memory had this exact pattern.
H1 confidence: 0.82.

WHAT THE FIX DOES:
Added empty list guard at the start of transform(). If input
is empty, returns empty string immediately before any list
operations are attempted. 3 lines changed.
```

**Output 2 — Semantic Diff:**
```
WHAT CHANGED (behavior level, not code level):
Before: transform() assumed non-empty input — crashed on []
After:  transform() handles empty input gracefully → returns ""

BEHAVIOR CHANGE:
Return type expanded: str → str | None (returns "" for empty)
This is a backward-compatible change for callers expecting str.
```

**Output 3 — Downstream Impact:**
```
CALLERS THAT MAY BE AFFECTED:
• main.py:23 — calls process() — receives "" instead of crashing
  Severity: info — no change needed unless "" is semantically wrong
• handler.py:67 — calls process() — same
  Severity: info

CALLERS THAT BENEFIT:
• api.py:145 — previously would crash on empty user input
  Now handles gracefully
```

**Output Schema:**
```python
class ExplainerOutput(BaseModel):
    reasoning_trace:        str
    semantic_diff:          str
    downstream_impact:      list[Impact]
    apply_recommendation:   Literal["safe", "review_recommended",
                                    "needs_human"]
    confidence_summary:     str

class Impact(BaseModel):
    file:        str
    line:        int
    description: str
    severity:    Literal["info", "warning", "critical"]
```

---

### Agent 5 — Reflector (Conditional — Only on Failure)

**Purpose:** When the Validator rejects a patch, reason about what went wrong and decide whether to refine the current hypothesis or escalate to the next one. Structured strategic retry, not blind retry.

**Model:** Llama 3.1 8B Instant on Groq
**Latency:** ~0.6s
**Temperature:** 0.0 (deterministic — retry decisions must be consistent)
**Token budget:** 2500 in / 300 out
**Triggered:** Only when Validator fails — zero cost on happy path

**Why it exists (not just "retry Patcher"):**
Naive retry: "That patch didn't work. Try again."
Result: LLM often produces a similar patch with minor variations.

Structured retry: "Your H1 patch introduced a type mismatch at line 31 in main.py. The function signature cannot change. You can either fix the type issue within H1's approach, or I will escalate to H2 which attacks the bug from the caller boundary."
Result: Agent makes an informed strategic decision, producing a fundamentally different fix when needed.

**The Four Strategies:**

```
"refine_current": H1 approach is right, patch had a specific error.
                  Give Patcher the exact error + constraint to fix it.

"escalate_h2":    H1 approach is wrong or cannot work.
                  Give Patcher H2's hypothesis and fix direction.

"escalate_h3":    H1 and H2 both failed.
                  Give Patcher H3's hypothesis as last attempt.

"give_up":        All approaches exhausted or fundamentally blocked.
                  Trigger human review with full context of what was tried.
```

**What the Reflector receives:**
```
- Original hypothesis used: H1
- Patch that failed: [diff]
- Specific gate that failed: types (not tests — syntax was fine)
- Specific error: "return type Optional[str] incompatible with str"
- Constraint: function signature cannot change (public API)
- Next hypothesis available: H2 (caller validation approach)
- Retry count: 1 of 2 maximum
```

**Output Schema:**
```python
class ReflectorDecision(BaseModel):
    strategy:                   Literal["refine_current", "escalate_h2",
                                        "escalate_h3", "give_up"]
    failure_root_cause:         str    # what actually went wrong
    constraint_for_next_attempt:str    # do/don't list for Patcher
    confidence_in_strategy:     float
    abandoning_hypothesis:      str | None
    new_hypothesis_to_try:      str | None
```

**Maximum 2 Retries (Hard Limit):**
After 2 failed attempts, `give_up` is forced regardless of remaining hypotheses. The Explainer runs with `apply_recommendation: "needs_human"` and shows the developer all three hypotheses and what was tried. A system that knows when to stop is more trustworthy than one that loops indefinitely.

---

## 5. The 7 Deterministic Tools

Tools do not call LLMs. They execute logic, produce structured outputs, and run faster and more reliably than any LLM could.

### Tool 1 — Smart Input Handler (~0.2s)

**What it does:** Decides what kind of input arrived and routes it correctly.

**Decision logic:**
```python
def handle_input(raw_input) -> ProcessedInput:
    # Step 1: Language detection (cascading, cheapest first)
    if file_extension: language = detect_from_extension(raw_input)
    elif shebang:      language = detect_from_shebang(raw_input)
    else:              language = tree_sitter_detect(raw_input)

    # Step 2: Screenshot? Run OCR
    if is_image(raw_input):
        text = tesseract_ocr(raw_input)
        raw_input = extract_code_and_error(text)

    # Step 3: Fast-path check
    # If error is clear (NameError, SyntaxError) and snippet is small:
    # Skip Diagnoser, synthesize hypothesis from error type
    if is_fast_path(raw_input, language):
        return ProcessedInput(fast_path=True, ...)

    # Step 4: No error message? Auto-execute to find one
    if not raw_input.error_message:
        result = sandbox.execute(raw_input.code, language)
        raw_input.error_message = result.stderr

    return ProcessedInput(fast_path=False, ...)
```

**Fast path triggers (~30% of queries):**
- Error type is clear: NameError, SyntaxError, ImportError
- Snippet is < 50 lines
- Single function in scope
- Saves ~1.0s by bypassing Diagnoser

### Tool 2 — Context Builder (~1.0s parallel)

**What it does:** Engineers the perfect context package before any LLM sees a token. The Feedforward half of Harness Engineering.

**Why this exists:**
Without it: LLM receives entire 500-line file. Token waste. Hallucination risk. Slow inference.
With it: LLM receives 150 lines of precisely relevant, evidence-grounded context.

**Four parallel subtasks (using ThreadPoolExecutor for CPU-bound tasks):**

```python
async def build_context(code, language, error) -> ContextPackage:
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor(max_workers=3) as executor:
        # CPU-bound tasks → ThreadPoolExecutor (bypasses Python GIL)
        trace_future   = loop.run_in_executor(executor,
                             execution_tracer, code, error, language)
        graph_future   = loop.run_in_executor(executor,
                             build_call_graph, code, language)
        ast_future     = loop.run_in_executor(executor,
                             extract_ast_context, code, error)

        # I/O-bound task → native asyncio
        memory_future  = bug_memory.search(error, language)

        results = await asyncio.gather(
            trace_future, graph_future,
            ast_future, memory_future
        )
    return assemble_package(*results)
```

**Subtask 1 — Execution Tracer:**
```python
# Runs buggy code under sys.settrace (Python) or equivalent
# Captures actual variable values at every line
# Output: {line_18: {data: [], result: None}, crash: {type: IndexError}}

def trace_execution(func, test_inputs, language):
    if language == "python":
        return python_settrace(func, test_inputs)
    elif language == "ruby":
        return ruby_tracepoint(func, test_inputs)
    else:
        # Generic: parse stderr for variable hints
        return parse_stack_trace_for_locals(func, test_inputs)

# Result for Diagnosis Agent:
# "At line 23, data was [] (empty list).
#  At line 24, result was [] after transform().
#  At line 25, IndexError raised on result[0]."
# This is ground truth. Not inference. Not speculation.
```

**Subtask 2 — Call Graph (tree-sitter):**
```
Extract for the buggy function:
  - 3 functions that CALL it (callers — could be sending wrong input)
  - 2 functions it CALLS (callees — could be returning unexpected output)

Why: Most bugs involve interaction between functions.
     Naive similarity search misses this.
     Call graph retrieval is causally relevant, not just textually similar.
```

**Subtask 3 — AST Extraction:**
```
- 10 lines surrounding the error point
- Containing function signature (with type hints if present)
- Top-level imports (what's available in scope)
- Error node type (NameError / TypeError / IndexError etc.)
```

**Subtask 4 — Bug Memory Search:**
```python
# Fingerprint the current bug
fingerprint = embed(f"{error_type} {function_pattern} {language}")

# Query ChromaDB for top 2 most similar past fixes
similar = chroma.query(
    query_embeddings=[fingerprint],
    n_results=2,
    where={"language": language}
)
# Inject as few-shot examples in Diagnoser prompt
```

**Final Context Package (Pydantic):**
```python
class ContextPackage(BaseModel):
    error_node:         str               # 10-line snippet
    function_signature: str
    runtime_trace:      RuntimeTrace      # actual variable values
    callers:            list[FunctionRef] # up to 3
    callees:            list[FunctionRef] # up to 2
    similar_past_fixes: list[FixExample]  # up to 2 from bug memory
    language:           str
    coding_constraints: list[str]         # no public API changes, etc.
    token_count:        int               # stays under 150 lines
```

### Tool 3 — Validator (5 Gates, ~3.5s)

**What it does:** The Feedback half of Harness Engineering. Catches bad patches before they reach the developer.

**Gate 1 — Syntax Check (tree-sitter, 0.1s):**
```
Apply patch to code in memory.
Parse with tree-sitter.
If parse error → FAIL IMMEDIATELY.
  return {gate: "syntax", error: "unexpected token at line 23"}
Why first: Fastest check. No point running sandbox on unparseable code.
```

**Gates 2-4 — Run in Parallel (asyncio.gather, ~3.0s):**

```
Gate 2 — TYPE CHECK:
  Python:     mypy --strict
  TypeScript: tsc --noEmit
  Java:       javac with --enable-preview
  Go:         go vet + staticcheck
  Rust:       cargo check
  Others:     LLM-powered type analysis

Gate 3 — SECURITY SCAN (parallel within gate):
  All languages: Semgrep --config=p/security-audit (universal)
  Python:        + Bandit
  JavaScript/TS: + ESLint security plugin
  Go:            + gosec
  Java:          + SpotBugs
  Rust:          + cargo-audit

Gate 4 — TEST EXECUTION (sandbox):
  Run: generated_test (from Diagnoser) — MUST pass
  Run: existing tests (if provided) — track pass/fail delta
  Environment: hardened Docker container
```

**Gate 5 — Diff Regression Check (0.3s):**
```python
# Compare security posture BEFORE vs AFTER the patch
# This is the unique differentiator — nobody else does this

def diff_regression(original_findings, patched_findings) -> SafetyDiff:
    orig = {(f.rule, f.severity) for f in original_findings}
    new  = {(f.rule, f.severity) for f in patched_findings}

    return SafetyDiff(
        introduced = list(new - orig),  # patch ADDED vulnerabilities → REJECT
        fixed      = list(orig - new),  # patch RESOLVED vulnerabilities → BONUS
        unchanged  = list(orig & new),  # pre-existing, not caused by patch
        verdict = (
            "improvement" if not (new - orig) and (orig - new) else
            "neutral"     if not (new - orig)                  else
            "regression"  if (new - orig)                      else
            "tradeoff"
        )
    )

# If verdict == "regression": patch is rejected at Gate 5
# Even if Gates 1-4 all passed.
```

**Validator Output:**
```python
class ValidatorReport(BaseModel):
    overall_passed:   bool
    gate_results:     dict[str, GateResult]
    safety_diff:      SafetyDiff
    summary:          str    # consumed by Critic and Explainer
    detailed_failures:list[str]  # consumed by Reflector if failed
```

### Tool 4 — Sandbox (Hardened Docker)

**What it does:** Every code execution funnels through here — tracer, type checks, test execution. No exceptions.

**Why hardened Docker (not subprocess):**
- `subprocess` runs on the host — malicious LLM output could damage the machine
- Docker with these flags makes even `rm -rf` harmless — read-only filesystem, no network, dropped capabilities

**Docker flags:**
```python
docker_args = [
    "docker", "run",
    "--rm",                              # cleanup after execution
    "--network=none",                    # no data exfiltration
    "--read-only",                       # no filesystem writes
    "--tmpfs=/tmp:size=64m,exec",        # writable scratch space only
    "--memory=512m",                     # no memory exhaustion
    "--memory-swap=512m",                # no swap either
    "--cpus=1.0",                        # no CPU exhaustion
    "--pids-limit=64",                   # fork bomb prevention
    "--security-opt=no-new-privileges",  # no privilege escalation
    "--cap-drop=ALL",                    # no kernel capabilities
    "--user=1000:1000",                  # non-root always
    "--ulimit=nofile=64:64",             # limited file descriptors
    f"debug-agent-sandbox-{language}",
    *cmd
]
```

**Pre-warmed Container Pool (removes 1s from every execution):**
```python
class SandboxPool:
    # Containers started when PatchMind boots
    # docker exec instead of docker run = no startup cost
    pools = {
        "python":     PrewarmedPool("sandbox-python", size=3),
        "javascript": PrewarmedPool("sandbox-node",   size=3),
        "java":       PrewarmedPool("sandbox-java",   size=2),
        "go":         PrewarmedPool("sandbox-go",     size=2),
    }

    async def execute(self, language, code, cmd, timeout=20):
        pool = self.pools.get(language, self.pools["multi"])
        container = await pool.acquire()
        try:
            result = await container.exec(code, cmd, timeout)
            return result
        finally:
            await container.reset()       # clean filesystem between uses
            await pool.release(container)
```

### Tool 5 — Bug Memory (ChromaDB, ~0.3s)

**What it does:** Persistent vector store of every successfully-applied fix. Provides few-shot examples to the Diagnoser. Gets smarter over time.

**Pre-seeded on initialization:**
```python
# On first run, load 200 curated golden cases
# Day 1 is NOT empty — system starts with institutional knowledge
def initialize_bug_memory():
    if chroma.count() == 0:
        with open("golden_dataset/pre_seed.json") as f:
            cases = json.load(f)
        for case in cases:
            bug_memory.add(
                fingerprint=case["fingerprint"],
                successful_fix=case["fix"],
                embedding=embed(case["fingerprint_text"])
            )
        print(f"Bug memory initialized with {len(cases)} cases")
```

**On every successful patch accepted by user:**
```python
def store_fix(bug_fingerprint, fix, accepted_by_user):
    if accepted_by_user:
        bug_memory.add(
            fingerprint=bug_fingerprint,
            successful_fix={
                "original": original_code,
                "patched":  patched_code,
                "hypothesis": hypothesis_used,
                "test":     generated_test,
                "user_accepted": True,
            },
            embedding=embed(f"{bug_fingerprint.error_type}
                             {bug_fingerprint.function_pattern}")
        )
```

**Compound value over time:**
```
Day 1:  200 pre-seeded cases. Immediate value.
Day 30: ~300 cases (team's own fixes added).
Day 90: ~500 cases. Bug memory is the biggest quality driver.
```

### Tool 6 — Diff Regression Checker (~0.3s)

**What it does:** Powers Gate 5 of the Validator. The unique differentiator.

**Full implementation:**
```python
def diff_regression(original_code, patched_code, language) -> SafetyDiff:
    # Run security scanner on ORIGINAL code
    original_findings = security_scan(original_code, language)

    # Run security scanner on PATCHED code
    patched_findings  = security_scan(patched_code, language)

    # Compute delta (set difference)
    orig = {(f.rule, f.severity, f.line) for f in original_findings}
    new  = {(f.rule, f.severity, f.line) for f in patched_findings}

    introduced = new - orig   # patch ADDED vulnerabilities
    fixed      = orig - new   # patch RESOLVED vulnerabilities

    # Gate: reject if any HIGH/MEDIUM introduced
    should_reject = any(
        sev in ["HIGH", "MEDIUM"]
        for (_, sev, _) in introduced
    )

    return SafetyDiff(
        introduced=list(introduced),
        fixed=list(fixed),
        verdict="regression" if should_reject else "improvement"
                if fixed else "neutral"
    )
```

**Why this is the most unique differentiator:**
Other tools ask: "Is the patched code secure?"
PatchMind asks: "Did the patch make the code more or less secure?"

These are fundamentally different questions. The second is correct for a debug tool. A patch that "passes security scans" might have introduced a new SQL injection vulnerability. The diff regression catches that by measuring the security delta, not the absolute security state.

### Tool 7 — AST Pattern Matcher

**What it does:** Custom tree-sitter queries for patterns that standard scanners miss.

**Examples of what it catches:**
```python
# Pattern 1: subprocess with shell=True via **kwargs (obfuscated)
# Scanners see: subprocess.run(args, **options) — looks clean
# AST sees: options dict contains shell=True — flagged

# Pattern 2: eval/exec on user-controlled input traced through variables
# Scanners see: eval(result) — may miss if 'result' came from user
# AST traces: result ← parse(user_input) ← request.body — flagged

# Pattern 3: hardcoded credentials as actual string literals
# Scanners flag comments containing "password" (false positive)
# AST only flags actual string assignments with credential patterns
```

**Why AST over regex:**
Regex matches in comments and strings. AST only matches actual code structure. Result: ~30% fewer false positives.

---

## 6. Core Techniques — How They Work

### Technique 1 — Context Engineering (Feedforward Harness)

**What:** Engineer the precise context the LLM receives before it sees anything.

**How it works:**
```
Naive approach: paste entire file (500 lines, mostly irrelevant)
PatchMind:      build 150-line package of only what matters

Result:
- 70% fewer tokens → faster inference
- Less hallucination (LLM not distracted by irrelevant code)
- More focused output
- Free models benefit MORE from good context than paid models
  (they have less reasoning capacity to filter noise themselves)
```

### Technique 2 — Execution Trace (Runtime Ground Truth)

**What:** Run buggy code under a tracer and capture actual variable values at crash time.

**Why it beats static analysis:**
```
Static analysis: "result might be empty"     ← speculation
Execution trace: "result was [] at line 24"  ← ground truth

These lead to completely different and differently-accurate patches.
```

**Implementation (Python):**
```python
def trace_execution(code_string, inputs):
    trace_log = []
    exec_globals = {}

    def tracer(frame, event, arg):
        if event in ('line', 'exception'):
            trace_log.append({
                "line":     frame.f_lineno,
                "function": frame.f_code.co_name,
                "locals":   {k: repr(v)
                             for k, v in frame.f_locals.items()},
                "event":    event
            })
        return tracer

    sys.settrace(tracer)
    try:
        exec(code_string, exec_globals)
    except Exception as e:
        trace_log.append({"error": str(e), "type": type(e).__name__})
    finally:
        sys.settrace(None)

    return trace_log  # actual variable values at every line
```

### Technique 3 — Hypothesis-Driven Diagnosis (Tree of Thought)

**What:** Generate multiple competing theories about the bug's root cause, rank by evidence, pursue in order.

**Why single-guess fails:**
```
Single guess: "The bug is X" → LLM confident → often wrong
Three hypotheses: "Most likely X (82%), possibly Y (45%), maybe Z (21%)"
→ When X fails → try Y (different theory, not reformulation of X)
→ Convergence is faster AND more reliable
```

**How evidence scoring works internally:**
```
Evidence sources weighted:
  Runtime trace match:     +0.35 (highest — ground truth)
  Similar past fix match:  +0.25 (historical pattern)
  AST structural match:    +0.20 (static pattern)
  Caller/callee analysis:  +0.15 (contextual)
  Error type pattern:      +0.05 (weakest — just the error class)

Hypothesis confidence = sum of matching evidence weights
Hypotheses ranked by confidence, highest first
```

### Technique 4 — Test Generation Before Fix (TDD Applied to AI)

**What:** Write a failing test that proves the bug exists BEFORE writing the fix. The fix must make that test pass.

**Why this transforms the quality of patches:**
```
Without test: Fix is "plausible looking code that addresses the symptom"
With test:    Fix is "code that makes a specific, runnable, binary assertion pass"

The test defines success. The patch must earn it.
```

**The test becomes a permanent regression artifact:**
```python
# After user accepts patch:
# Test is committed alongside the fix
# Bug memory stores both together
# That bug can NEVER silently return
# The codebase becomes safer with every PatchMind session
```

### Technique 5 — Harness Engineering (Feedforward + Feedback)

**Concept (from Martin Fowler, 2026):** Build controls around an AI agent — one layer that guides it before generation, one that checks it after.

**Feedforward (before generation):**
```
Context Builder = feedforward
Purpose: ensure LLM receives only high-signal, pre-validated context
Result: fewer first-attempt failures (~40% reduction)
```

**Feedback (after generation):**
```
Validator (5 gates) = feedback
Purpose: catch bad outputs with specific structured error messages
Result: specific failure context fed to Reflector → smarter retry
```

**Why structured failure messages matter:**
```
Bad feedback:  "The patch failed. Try again."
               → LLM produces similar patch with minor variation

Good feedback: "Gate 2 failed. mypy error: return type Optional[str]
               incompatible with caller at main.py:23 expecting str.
               Constraint: cannot change function signature."
               → LLM understands exactly what to fix and what constraint
                 to respect. Converges in 1 retry instead of 3.
```

### Technique 6 — Bug Pattern Memory (Compound Intelligence)

**What:** Store every successful fix as a vector embedding. Retrieve similar past fixes as few-shot examples for new bugs.

**How it compounds:**
```
New bug arrives → fingerprint embedded → ChromaDB queried
→ Similar past fix found → injected as few-shot example
→ LLM sees: "Here's a similar bug we fixed before: [example]"
→ Diagnosis and patching quality improves dramatically
→ This fix stored → future bugs benefit from it

Effect: not a static system. A learning system.
```

### Technique 7 — Pydantic Schema Prompting (Structured Output)

**What:** Show the LLM a class definition and tell it to fill an instance. More reliable than describing output in natural language.

**Why it works:**
```
LLMs trained on millions of Python files including Pydantic models.
When they see a BaseModel class definition, they switch from
"creative text generation" to "schema compliance mode."
They've seen this pattern millions of times.

Result: exact field names, correct types, no markdown wrappers,
        no extra text, no missing fields.
```

**Applied to every agent:**
```python
# Every agent prompt ends with:
"Respond ONLY with valid JSON matching this exact schema.
No markdown. No preamble. No explanation outside the JSON.

class [AgentName]Output(BaseModel):
    field_one: str = Field(description="...")
    field_two: float = Field(ge=0.0, le=1.0)
    ..."
```

---

## 7. Multi-Model Strategy

### Model Selection Per Agent

| Agent | Model | Why This Model |
|---|---|---|
| Diagnoser | Llama 3.1 8B Instant | Classification + structured ranking. Speed > depth. 750 tok/s. |
| Patcher | Qwen 2.5 Coder 32B | Code generation. Beats Llama 70B on HumanEval/SWE-bench. Specialist wins. |
| Critic | Llama 3.1 8B Instant | Scoring against rubric. Parallel execution makes speed critical. |
| Explainer | Llama 3.1 8B Instant | Prose synthesis. Quality good enough at 8B. Streaming hides latency. |
| Reflector | Llama 3.1 8B Instant | Small decision: 4-way enum choice. Tiny I/O, needs speed. |

**Total distinct models: 2** (8B + 32B code). Right-sized, not over-engineered.

### Groq Primary + Ollama Fallback

```python
# Zero code change between primary and fallback
class LLMClient:
    def __init__(self, use_local=False):
        self.client = OpenAI(
            api_key  = LOCAL_KEY if use_local else GROQ_API_KEY,
            base_url = "http://localhost:11434/v1" if use_local
                       else "https://api.groq.com/openai/v1"
        )
        # Identical interface — same code works for both

    async def complete(self, model, messages, schema):
        try:
            return await self._call(model, messages, schema)
        except RateLimitError:
            # Auto-fallback to Ollama
            self.client.base_url = "http://localhost:11434/v1"
            return await self._call(
                model.replace("llama-3.1-8b-instant", "llama3.1:8b"),
                messages, schema
            )
```

**Why Groq:**
- Free tier, generous limits (~30 RPM per model)
- 5-15x faster than other free providers
- 750 tokens/second on 8B models
- Pre-deployed models — no model loading time

**Why Ollama fallback:**
- Demos cannot fail — if Groq rate-limits, Ollama takes over silently
- Air-gap capable — code never leaves the machine
- Enterprise story: "deployable inside any firewall with zero code change"

**Rate limit protection:**
```python
# Best-of-N mode: OFF by default for demo safety
# 3 simultaneous 32B calls would exhaust Groq free tier rapidly
BEST_OF_N_ENABLED = False  # enable only in settings, never during demo
```

---

## 8. Sandboxing and Isolation

### Why a Hardened Sandbox (Not subprocess)

Every code execution in PatchMind — including the execution tracer, type checks, and test runs — goes through the hardened Docker sandbox. No exceptions.

```
Without sandbox: LLM generates rm -rf / → damages developer's machine
With sandbox:    LLM generates rm -rf / → read-only filesystem, nothing happens
                 LLM generates curl exfiltrate.com → network=none, blocked
                 LLM generates fork bomb → pids-limit=64, contained
```

### Pre-warmed Pool (Removes 1s Per Execution)

```
Without pool: docker run on each request → ~1s container startup
With pool:    containers already running → docker exec → ~0.1s dispatch

Pool sizes:
  Python:     3 containers (most common)
  JavaScript: 3 containers
  Java:       2 containers
  Go:         2 containers
  Default:    1 multi-language container
```

### Execution Isolation Per Request

```python
# Between every execution, container filesystem is reset
async def execute_safely(language, code, timeout=20):
    container = await pool.acquire(language)
    try:
        # Write code to /workspace (tmpfs, wiped on reset)
        await container.write("/workspace/code", code)
        result = await container.exec(["run_code.sh"], timeout)
        return result
    finally:
        await container.reset()   # wipe /workspace
        await pool.release(container)  # return to pool
```

---

## 9. Language Support

### Three-Tier Architecture

```
TIER 1 — FULL DEPTH (6 languages)
  Python, JavaScript, TypeScript, Java, Go, Rust
  All 7 features:
    ✅ AI Diagnosis + Patching
    ✅ Execution trace
    ✅ Syntax check (tree-sitter)
    ✅ Type check (language-native tool)
    ✅ Security scan (language-native + Semgrep)
    ✅ Test generation + execution
    ✅ Reasoning trace

TIER 2 — STRONG SUPPORT (9 languages)
  Ruby, PHP, C#, Kotlin, Swift, C, C++, Scala, Dart
  5 of 7 features:
    ✅ AI Diagnosis + Patching
    ⚠️ Execution trace (partial — stderr parsing)
    ✅ Syntax check (tree-sitter)
    ⚠️ Type check (limited)
    ✅ Security scan (Semgrep universal)
    ✅ Test generation (LLM generates idiomatic test)
    ✅ Reasoning trace

TIER 3 — CORE SUPPORT (100+ languages via DefaultAdapter)
  Any language tree-sitter can parse
  4 of 7 features:
    ✅ AI Diagnosis + Patching (LLM knows dozens of languages)
    ❌ Execution trace (honest — not supported)
    ✅ Syntax check (tree-sitter universal)
    ❌ Type check (honest — not supported)
    ✅ Security scan (Semgrep auto-config)
    ❌ Test runner (honest — not supported)
    ✅ Reasoning trace
```

### Adapter Interface

```python
class LanguageAdapter(Protocol):
    name:            str
    tier:            int
    file_extensions: list[str]
    sandbox_image:   str

    async def syntax_check(self, code: str) -> ToolResult: ...
    async def type_check(self, code: str)   -> ToolResult | None: ...
    async def security_scan(self, code: str)-> ToolResult: ...
    async def runtime_trace(self, code: str)-> RuntimeTrace | None: ...
    async def run_tests(self, code, tests)  -> TestResult: ...
    def prompt_hints(self)                  -> str: ...

# Adding a new language = implement this interface + add sandbox image
# New Tier-1 language: ~1 week
# New Tier-2 language: ~3 days
# New Tier-3 language: automatic via DefaultAdapter
```

### The DefaultAdapter Pattern

```python
class DefaultAdapter(LanguageAdapter):
    """Handles ANY language tree-sitter can parse.
    The system never says 'language not supported.'"""

    async def syntax_check(self, code):
        # tree-sitter has 100+ grammars
        return tree_sitter_parse(code, language=self.detected_language)

    async def type_check(self, code):
        return None  # honest — not available for unknown languages

    async def security_scan(self, code):
        # Semgrep auto-config covers dozens of languages
        return semgrep_scan(code, config="auto")

    async def runtime_trace(self, code):
        return None  # honest — not available for unknown languages

    async def run_tests(self, code, tests):
        # Try to execute in sandbox, parse stderr
        return sandbox.execute_and_parse(code, tests)

    def prompt_hints(self):
        return f"This is {self.detected_language} code."
```

---

## 10. Security — 5-Layer Defense

Every layer catches what the others miss. Defense in depth applied to LLM output.

```
Layer 1 — PROMPT BLOCKLIST
  The Patcher system prompt explicitly forbids:
  - eval(), exec() on user-controlled input
  - subprocess with shell=True
  - Hardcoded credentials, API keys, passwords
  - os.system() calls
  - SQL string concatenation
  Catches: ~50% of dangerous patterns before generation

Layer 2 — STATIC SCANNERS (Gate 3)
  Bandit + Semgrep + language-native tools running in parallel
  Each scanner catches different vulnerability classes
  Catches: known vulnerability patterns in patched code

Layer 3 — DIFF REGRESSION (Gate 5) ← UNIQUE
  Compare security scan of original vs patched code
  Reject if patch introduces any new HIGH/MEDIUM finding
  Even if the patched code "passes" scans, reject if it's worse
  Catches: patches that sneak in new vulnerabilities while fixing bugs

Layer 4 — AST PATTERN MATCHER (Tool 7)
  Custom tree-sitter queries for obfuscated dangerous patterns
  Catches: eval via variable, shell=True via kwargs, traced taint
  ~30% fewer false positives vs regex

Layer 5 — CRITIC AGENT SEMANTIC REVIEW (Agent 3)
  LLM reviews for: missing authz checks, IDOR, TOCTOU,
  business-logic violations, removed security controls
  Catches: logical security issues no scanner can detect
```

**What each layer catches that others miss:**
```
Scanner finds SQL injection pattern → Layer 2
Patch introduces SQL injection (original also had it) → Layer 3
SQL injection via obfuscated variable chain → Layer 4
Patch removes auth check (tests still pass) → Layer 5
```

---

## 11. Latency Budget — Honest Numbers

### Happy Path (No Retry)

| Stage | Wall-clock | Cumulative | Notes |
|---|---|---|---|
| Smart Input Handler | 0.2s | 0.2s | Deterministic, always fast |
| Context Builder (parallel) | 1.0s | 1.2s | Needs ThreadPoolExecutor |
| Diagnoser (LLM #1, 8B) | 1.0s | 2.2s | Groq 750 tok/s |
| Patcher (LLM #2, 32B) | 2.0-3.0s | 4.2-5.2s | Honest range |
| Validator (fail-fast + parallel) | 3.0-4.0s | 7.2-9.2s | Test exec dominates |
| Critic ∥ Explainer (parallel) | 1.1s | 8.3-10.3s | First token at ~7-8s |
| **P50 realistic** | | **~9-10s** | **Streaming from ~5s** |

### With One Reflector Retry

| Stage | Wall-clock |
|---|---|
| (same up to Validator) | ~8s |
| Reflector | 0.6s |
| Patcher retry | 2-3s |
| Validator retry | 3-4s |
| Critic ∥ Explainer | 1.1s |
| **P95 realistic** | **~15-17s** |

### Fast Path (~30% of Queries)

| Stage | Wall-clock |
|---|---|
| Smart Input Handler | 0.2s |
| Context Builder | 1.0s |
| ~~Diagnoser~~ (skipped) | 0s |
| Patcher | 2.0s |
| Validator | 3.0s |
| Critic ∥ Explainer | 1.1s |
| **Fast path total** | **~7.3s** |

### Latency Claims for the Pitch

```
✅ SAY: "Under 10 seconds end-to-end on the happy path"
✅ SAY: "Streaming output begins at approximately 5 seconds"
✅ SAY: "Fast path for simple errors completes in under 8 seconds"
❌ DON'T SAY: "~6 seconds" — this is P10, not P50
❌ DON'T SAY: "8.7 seconds" — too precise, looks fabricated
```

---

## 12. Technology Stack

### Complete Stack (100% Free)

```
ORCHESTRATION
  FastAPI (async, Python-native, WebSocket streaming)
  LangGraph (state machine, conditional routing, typed state)
  asyncio (parallel agent/tool execution)
  Pydantic (typed state + schema-enforced LLM output)

LLM LAYER
  Primary:  Groq API (free tier)
            - llama-3.1-8b-instant (Diagnoser, Critic, Explainer, Reflector)
            - qwen-2.5-coder-32b (Patcher)
  Fallback: Ollama (local, same OpenAI-compatible API)
            - llama3.1:8b (Diagnoser, Critic, Explainer, Reflector)
            - qwen2.5-coder:14b (Patcher — 14B local vs 32B cloud)

EMBEDDINGS AND MEMORY
  Embeddings:  sentence-transformers/all-MiniLM-L6-v2 (local, 80MB)
  Vector DB:   ChromaDB (persistent, file-backed, free)
  Multi-file:  FAISS in-memory (for cross-file call graph only)

DETERMINISTIC TOOLING
  AST:         tree-sitter + py-tree-sitter-languages (100+ grammars)
  Tracing:     sys.settrace (Python), TracePoint API (Ruby)
  Type checks: mypy, tsc, javac, go vet + staticcheck, cargo check
  Security:    Bandit, Semgrep, ESLint security, gosec, SpotBugs,
               cargo-audit, rubocop
  Test runners:pytest, jest, JUnit, go test, cargo test, rspec,
               phpunit, NUnit

SANDBOXING
  Docker (network=none, cap-drop=ALL, read-only, non-root, pids=64)
  Pre-warmed container pool per language
  Optional: gVisor for kernel-level isolation in multi-tenant deploy

OBSERVABILITY
  Langfuse (self-hosted, free, LLM-native tracing)
  Prometheus-compatible /metrics endpoint
  Structured JSON logs to stdout

FRONTEND
  React + Vite + Tailwind CSS
  react-diff-viewer-continued (git-style diff rendering)
  react-syntax-highlighter (Prism backend)
  WebSocket (streaming Explainer tokens)
  Zustand (lightweight state management)

EVALUATION
  200+ golden cases (JSON, organized by language + category)
  GitHub Actions CI runs full dataset on every PR
  Alerts if pass rate drops > 2%

DEPLOYMENT
  Docker Compose (local full-stack in one command)
  Multi-stage Docker builds (~600MB final image)
  Helm chart (Kubernetes production deployment)
  GitHub Actions (CI/CD pipeline)
```

---

## 13. Data Flow — Step by Step

Complete data flow from user input to output:

```
STEP 1: User submits input (code ± error ± file ± screenshot)
  → HTTP POST to FastAPI /analyze endpoint
  → WebSocket connection opened for streaming

STEP 2: Smart Input Handler
  → Detects language (extension → shebang → tree-sitter)
  → If screenshot: OCR via Tesseract → extract text
  → If no error: auto-execute in sandbox → capture stderr
  → If fast-path: flag and skip to Step 4 with synthesized hypothesis
  → Emits: "Reading your code..." to WebSocket

STEP 3: Context Builder (4 parallel subtasks via ThreadPoolExecutor)
  → Execution tracer runs buggy code, captures variable values
  → tree-sitter builds call graph (callers + callees)
  → AST extraction: 10 lines + function signature + imports
  → ChromaDB query: top-2 similar past fixes
  → Assembles ContextPackage (~150 lines, high signal)
  → Emits: "Building context and tracing..." to WebSocket

STEP 4: Diagnoser (LLM #1 — Llama 3.1 8B on Groq)
  → Receives: ContextPackage + error + past fixes as few-shot examples
  → Outputs (structured JSON):
    - 3 ranked hypotheses with evidence citations
    - Auto-generated failing test
    - Root cause sentence
    - Affected scope (local/caller/callee/cross_file)
  → LangGraph state updated with hypotheses + generated_test
  → Emits: "Diagnosing root cause..." to WebSocket

STEP 5: Patcher (LLM #2 — Qwen 2.5 Coder 32B on Groq)
  → Receives: H1 hypothesis + buggy function + generated_test +
              past similar fix + coding constraints + blocked patterns
  → Outputs (structured JSON): unified_diff + confidence + approach
  → If blocked_reason not None: → Reflector
  → LangGraph state updated with patch
  → Emits: "Generating patch..." to WebSocket

STEP 6: Validator (5 gates, deterministic)
  → Gate 1: tree-sitter syntax check → fail-fast if broken
  → Gates 2-4 in parallel: type check + security scan + test execution
  → Gate 5: diff regression check (original vs patched security posture)
  → Output: ValidatorReport {overall_passed, gate_results, safety_diff}
  → Emits: "Validating fix (5 gates)..." to WebSocket

STEP 6a [FAIL PATH]: Reflector (LLM #5 — Llama 3.1 8B)
  → Receives: which gate failed + specific error + constraint
  → Decides: refine_current / escalate_h2 / escalate_h3 / give_up
  → If give_up: human_review_flag = True → skip to Explainer
  → If retry: retry_count += 1 → back to Patcher with new constraint
  → Maximum 2 retries enforced by LangGraph routing

STEP 7 [PASS PATH]: Critic + Explainer in parallel
  → Critic (LLM #3, 8B, 0.7s):
    Reviews patch for semantic issues: missing authz, IDOR, TOCTOU
    Outputs: score 0-10 + action (accept/regenerate/reject)
    If reject: cancel Explainer stream → Reflector

  → Explainer (LLM #4, 8B, 1.1s, STREAMING):
    Generates: reasoning trace + semantic diff + downstream impact
    Streams tokens to WebSocket from ~0.3s into this step
    User sees text appearing immediately
    If Critic rejects: stream cancelled mid-way
    If Critic accepts: stream continues to completion

STEP 8: Final output assembled
  → UI renders:
    [DIFF VIEW]    — react-diff-viewer with unified diff
    [REASONING]    — Explainer streaming text
    [TESTS]        — generated test + existing test results
    [SAFETY]       — 5-layer report + security delta
    [TIMELINE]     — agent timeline from Langfuse traces

STEP 9: User decision
  → Accept Patch → patch stored in bug memory + test committed
  → Reject       → next hypothesis option shown
  → Create PR    → GitHub API creates branch + PR with reasoning trace
  → Edit         → code editor opens with diff applied

STEP 10: Bug memory updated
  → If accepted: fix fingerprinted + embedded + stored in ChromaDB
  → Future similar bugs now have one more high-quality example
```

---

## 14. Error Handling and Edge Cases

### When Diagnoser Needs Clarification
```
Trigger: all 3 hypothesis confidence scores < 0.25
Action:  pipeline pauses, UI shows specific question
Example: "The error could come from 3 different places.
          Can you tell me which code path calls process_user()
          with the failing input?"
Timeout: if no response in 60s, proceed with best hypothesis (H1)
         and mark output as "low confidence"
Max clarifications: 1 per session
```

### When Patcher Is Blocked
```
Trigger: patch would require changing public API signature,
         or fix would introduce a known dangerous pattern
Action:  blocked_reason sent to Reflector
Reflector: escalate_h2 (try different approach)
           or give_up (if all approaches require blocked changes)
Output: "PatchMind could not auto-fix this safely.
         Here's what was found: [root_cause]
         Here are the approaches considered: [hypotheses]
         Recommended: [human review guidance]"
```

### When All Retries Exhaust
```
Trigger: retry_count >= 2 and Validator still failing
Action:  human_review_flag = True
         Explainer runs with apply_recommendation: "needs_human"
Output:  Full transparency — what was tried, what failed, why
         Developer gets hypotheses + failed patches as starting point
```

### When Groq Rate-Limits
```
Trigger: RateLimitError from Groq API
Action:  Automatic fallback to Ollama (same base_url swap)
         No code change required
         User sees no difference except slightly slower response
         (~15-20s instead of ~10s on Ollama local)
Logged:  Langfuse records the fallback event for monitoring
```

### When Language Is Unknown
```
Trigger: language not in Tier 1 or Tier 2
Action:  DefaultAdapter handles it
         AI diagnosis + patching still work (LLM knows most languages)
         Syntax check via tree-sitter universal grammar
         Security scan via Semgrep auto-config
         Execution trace: not available (honest)
         UI shows: "Tier 3 language — AI diagnosis active,
                    native tooling not available"
```

### When Input Has No Reproducible Error
```
Trigger: code runs without crashing (no runtime error found)
Action:  Static analysis mode
         tree-sitter AST patterns checked
         LLM reviews for: logic bugs, edge cases, performance issues
         Diagnoser frames hypotheses as "potential issues" not "confirmed bugs"
         Confidence scores lower, flagged as "code review" not "bug fix"
```

---

## 15. Unique Differentiators

### What Competitors Cannot Claim

| What We Do | Competitors | Why It Matters |
|---|---|---|
| Prove patches with sandboxed tests | ChatGPT, Copilot, Cursor, Aider: propose only | Binary truth vs educated guess |
| Diff regression check | Nobody | Catches patches that fix bugs but introduce vulnerabilities |
| Hypothesis ranking with structured retry | Nobody (Aider: blind retry) | Convergence vs oscillation |
| Test generation co-located with diagnosis | Nobody | Zero cost, permanent regression artifact |
| Parallel Critic + Explainer | Nobody | Quality check at zero latency cost |
| Execution tracer (runtime variable values) | Nobody | Ground truth vs speculation |
| Right-sized models per agent | Nobody at this granularity | 50% cost reduction, faster on easy tasks |
| Air-gapped local deployment | Nobody mainstream | Enterprise deployable on day 1 |
| Bug memory (compounding intelligence) | Nobody for personal/team use | Gets smarter every session |
| DefaultAdapter (100+ languages, never crashes) | Nobody (explicit per-language or fail) | Always responds, honest about depth |

### The 30-Second Pitch

> *"Every AI tool today — ChatGPT, Copilot, Cursor, Aider — proposes fixes and asks you to trust them. PatchMind proves them. Every patch runs through a hardened Docker sandbox where we execute the auto-generated test, scan for security regressions by comparing the original code's security posture to the patched code's posture, and have a Critic agent review for semantic issues. The patch only reaches you if all five gates pass. Five agents, seven deterministic tools, one sandbox. Under ten seconds. Hundred percent free and open-weights. Air-gapped capable. We don't generate code — we prove it."*

### Mapped to Evaluation Criteria

| Criterion | Our Answer |
|---|---|
| Bug-fix correctness | Auto-generated failing test + sandboxed validation = binary correctness proof |
| Patch quality | Minimality constraint + Critic ceiling (>15 lines flagged) + AST diff |
| Reasoning trace | Dedicated Explainer agent with 3 structured outputs, streamed |
| Safety | 5-layer defense including unique diff regression check |
| Developer UX | Streaming React UI, diff viewer, agent timeline, Accept/Reject/PR buttons |

---

## 16. Repository Structure

```
patchmind/
├── README.md
├── PATCHMIND_FINAL_ARCHITECTURE.md    # this document
├── pyproject.toml
├── docker-compose.yml
├── .env.example
│
├── backend/
│   ├── main.py                        # FastAPI app + WebSocket
│   ├── orchestrator/
│   │   ├── graph.py                   # LangGraph state machine
│   │   ├── state.py                   # Pydantic state types
│   │   └── routing.py                 # Conditional edge logic
│   ├── agents/
│   │   ├── diagnoser.py               # LLM #1 — Llama 3.1 8B
│   │   ├── patcher.py                 # LLM #2 — Qwen 2.5 Coder 32B
│   │   ├── critic.py                  # LLM #3 — Llama 3.1 8B (parallel)
│   │   ├── explainer.py               # LLM #4 — Llama 3.1 8B (streaming)
│   │   └── reflector.py               # LLM #5 — Llama 3.1 8B (conditional)
│   ├── tools/
│   │   ├── smart_input.py             # Tool 1: language detect + route
│   │   ├── context_builder.py         # Tool 2: parallel context assembly
│   │   ├── validator.py               # Tool 3: 5-gate validation
│   │   ├── sandbox/
│   │   │   ├── pool.py                # Pre-warmed container pool
│   │   │   ├── executor.py            # docker exec wrapper
│   │   │   └── images/                # Dockerfile per language
│   │   │       ├── Dockerfile.python
│   │   │       ├── Dockerfile.node
│   │   │       ├── Dockerfile.java
│   │   │       └── Dockerfile.go
│   │   ├── bug_memory.py              # Tool 5: ChromaDB persistence
│   │   ├── diff_regression.py         # Tool 6: security delta check
│   │   └── ast_patterns.py            # Tool 7: tree-sitter custom queries
│   ├── adapters/
│   │   ├── base.py                    # LanguageAdapter Protocol
│   │   ├── python.py                  # Tier 1
│   │   ├── javascript.py              # Tier 1
│   │   ├── typescript.py              # Tier 1
│   │   ├── java.py                    # Tier 1
│   │   ├── go.py                      # Tier 1
│   │   ├── rust.py                    # Tier 1
│   │   ├── ruby.py                    # Tier 2
│   │   ├── php.py                     # Tier 2
│   │   ├── csharp.py                  # Tier 2
│   │   ├── c.py                       # Tier 2
│   │   ├── cpp.py                     # Tier 2
│   │   └── default.py                 # Tier 3: DefaultAdapter
│   ├── llm/
│   │   ├── client.py                  # Groq + Ollama unified client
│   │   ├── fallback.py                # Rate limit auto-fallback
│   │   └── prompts/                   # Jinja2 prompt templates
│   │       ├── diagnoser.j2
│   │       ├── patcher.j2
│   │       ├── critic.j2
│   │       ├── explainer.j2
│   │       └── reflector.j2
│   └── observability/
│       ├── langfuse_client.py
│       └── metrics.py
│
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── CodeInput.tsx          # Multi-mode input panel
│   │   │   ├── DiffViewer.tsx         # react-diff-viewer-continued
│   │   │   ├── ReasoningPanel.tsx     # Streaming Explainer output
│   │   │   ├── TestResults.tsx        # Generated + existing tests
│   │   │   ├── SafetyTrace.tsx        # 5-layer security report
│   │   │   └── AgentTimeline.tsx      # Langfuse-powered timeline
│   │   ├── hooks/
│   │   │   └── useStreamingExplainer.ts
│   │   └── api/
│   │       └── client.ts              # WebSocket + REST client
│   └── tailwind.config.js
│
├── evaluation/
│   ├── golden_dataset/
│   │   ├── python/                    # 80 cases
│   │   ├── javascript/                # 50 cases
│   │   ├── java/                      # 30 cases
│   │   ├── go/                        # 20 cases
│   │   └── multi/                     # 20 cases
│   ├── pre_seed.json                  # 200 cases for bug memory init
│   ├── run_all.py
│   ├── compare.py
│   └── baseline.json
│
├── infra/
│   ├── docker/
│   │   ├── Dockerfile.backend
│   │   ├── Dockerfile.frontend
│   │   └── Dockerfile.sandbox-*
│   └── monitoring/
│       └── prometheus.yml
│
└── tests/
    ├── unit/
    ├── integration/
    └── e2e/
```

---

## Build Order (Agent by Agent, Language by Language)

Each step delivers a fully working, independently demoable system. No big-bang integration.

```
Step 1 — Foundation
  FastAPI scaffold + LangGraph state machine + Pydantic schemas
  Groq client + Ollama fallback client
  Sandbox base image (Python only)
  Deliverable: "server starts and accepts requests"

Step 2 — First Vertical (Python only)
  Smart Input Handler + Context Builder (Python tracer + tree-sitter)
  Diagnoser + Patcher → end-to-end "fix one Python bug" works
  Basic React UI with code input and text output
  Deliverable: "fixes a Python ZeroDivisionError end-to-end"

Step 3 — Validation
  Validator with all 5 gates (syntax + type + security + tests + diff regression)
  Docker sandbox with pre-warmed pool
  Deliverable: "patches are now provably correct before showing user"

Step 4 — Quality Layer
  Critic agent (parallel with Explainer)
  Reflector agent (conditional on failure)
  Retry routing in LangGraph
  Deliverable: "system self-corrects when patches fail"

Step 5 — UX
  Streaming Explainer → React diff viewer + reasoning panel
  WebSocket integration
  Agent timeline panel (Langfuse)
  Deliverable: "demo looks professional with streaming output"

Step 6 — Intelligence
  ChromaDB bug memory + pre-seeding from golden dataset
  Bug memory search in Context Builder
  Similarity retrieval working
  Deliverable: "system improves with every session"

Step 7 — Languages
  JavaScript + TypeScript adapters (Tier 1)
  Java + Go + Rust adapters (Tier 1)
  DefaultAdapter for Tier 3
  Deliverable: "handles all major languages"

Step 8 — Observability
  Langfuse full integration
  Agent timeline in UI
  Prometheus metrics
  Deliverable: "production-grade observability"

Step 9 — Evaluation
  200-case golden dataset (with pre-seeding for bug memory)
  GitHub Actions CI running eval on every PR
  Deliverable: "quality is continuously protected"

Step 10 — Production Grade
  PR creation via GitHub API
  VS Code extension (optional)
  Multi-modal input (screenshot OCR)
  Confidence calibration
  Deliverable: "a real product, not a demo"
```

---

*PatchMind — Built for the Capgemini Exceller AgentifAI Buildathon 2026*
*Architecture Version: 3.0 — Final Unified*
*5 agents · 7 tools · 1 sandbox · Under 10 seconds · 100% free*
