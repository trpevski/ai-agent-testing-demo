# ai-agent-testing-demo

Test a LangGraph restaurant reservation agent in CI without calling an LLM. The model response is the test input. The graph decides whether to validate, authorize, pause, retry or execute a tool.

A useful first experiment is a read that times out once. A correct agent should call the model once, try the lookup twice and leave the reservation unchanged. The CLI shows all three counts.

## Quick start

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). Run these commands from the repository root. Installation may download dependencies. The examples and deterministic tests require no credentials.

```bash
uv sync --locked
uv run python -m agent_testing_demo.cli retry_success
uv run pytest -q
```

The retry example prints

```text
Retry scheduled after 0.1s (simulated)
completed | result=A1 active | plans=1 | tools=2 [lookup_reservation, lookup_reservation] | changes=0
```

## What runs for real?

Mocking the whole agent would hide bugs such as cancelling a booking before approval. Instead, a scripted provider supplies JSON decisions or raises specific errors. Tests inspect the actual route, scoped tool arguments, invocation counts and records before and after execution.

| Component | Mocked in deterministic tests | Real implementation |
|---|---|---|
| Model provider | Yes | Optional live provider |
| Agent orchestration | No | LangGraph |
| Authorization | No | Application code |
| Business rules | No | Application code |
| Repository | In-memory implementation | Repository interface |

```mermaid
flowchart LR
    A[Trusted caller] --> B[LangGraph planner]
    B --> C[Scripted provider]
    C --> D[Pydantic validation]
    D -->|tool proposal| E[Authorization]
    D -->|clarify or finish| R[Outcome]
    E -->|read or create| T[Reservation tools]
    E -->|cancel| H[Human approval]
    H -->|approved| T
    T --> S[Scoped repository]
    S --> R
    E -->|denied| R
    H -->|rejected| R
```

The [architecture guide](docs/architecture.md) traces retries, failures and checkpoint resume. The implementation uses Python 3.12, LangGraph StateGraph, Pydantic v2 and a synchronous provider protocol.

## Seven reproducible scenarios

Each script runs the same graph as the CLI. A demonstrated denial or exhausted retry is a successful example when the expected behavior occurs.

| Script in [examples](examples/) | What to observe |
|---|---|
| successful_lookup.py | A1 is active, one lookup |
| unauthorized_tool.py | No read permission, zero calls |
| invalid_output.py | An injected tenant ID fails validation |
| retry_success.py | One plan, two reads |
| retry_failure.py | Three reads, then retry_limit_exceeded |
| approval_workflow.py | Pending with zero changes, then one authorized cancellation |
| duplicate_protection.py | Two creation calls return N1, one insertion |

```bash
uv run python examples/successful_lookup.py
uv run python -m agent_testing_demo.cli approval_workflow
make examples
```

The approval example simulates a separate human approver in the caller. LangGraph actually interrupts and resumes on the same thread.

```text
pending_approval | result=- | plans=1 | tools=0 [none] | changes=0
completed | result=A1 cancelled | plans=1 | tools=1 [cancel_reservation] | changes=1
```

## Verification

Run the individual checks below or use the Makefile on a system with Make. Unit tests cover isolated contracts. Graph tests run the compiled workflow. Integration tests connect the graph to real business rules, authorization and an in-memory store. All three groups use synthetic data.

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run pytest -m unit -v
uv run pytest -m graph -v
uv run pytest -m integration -v
uv run pytest --disable-socket --cov=agent_testing_demo --cov-report=term-missing --cov-report=xml --cov-report=html --cov-fail-under=85
make check
```

Local verification on Python 3.12.13 recorded **127 passed, one live test deselected and 98.65% application statement coverage**. Open `htmlcov/index.html` for line-level details. The XML report is `coverage.xml`.

[GitHub Actions](.github/workflows/ci.yml) runs on pull requests and pushes to main. It synchronizes the lockfile, checks formatting, lint and types, runs the deterministic suites, enforces 85% coverage, uploads both reports and exercises the examples. No provider secret is needed. pytest-socket disables network access during deterministic tests.

### What about model quality?

A scripted decision cannot tell you whether a live model understands Macedonian or asks the right follow-up question. The [testing guide](docs/testing-strategy.md) explains the eight synthetic evaluation cases, scoring and optional paid configuration. Live execution requires a separate dependency, explicit selection, a flag and environment settings. The offline results above measure application behavior only.

## Security and limits

The caller supplies identity, permissions and request IDs. The model cannot grant access, approve a cancellation or select a tenant. Lookups, creations and cancellations each require their own permission. Cancellation also requires a different authorized user from the same tenant. Invalid approvals preserve the pending request.

Planning and safe lookups get up to three attempts each. The graph enforces a 20-entry budget across resume. Replays of a matching mutation key return the original result. A conflicting payload fails. Uncertain writes stop for reconciliation.

The demo assumes serial execution. The repository and checkpointer lose state on restart. A deployed service would need authenticated identities, durable checkpoints, transactional idempotency, concurrency controls and protected logs. See [security boundaries](docs/security-boundaries.md).

Companion article title — *How to Test AI Agents Without Calling an LLM in CI*.

[MIT license](LICENSE)
