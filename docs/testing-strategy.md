# Testing the decision boundary

Start with the [commands in the README](../README.md). The fixtures use 1 January 2030 UTC as the clock. A1 and B1 are tenant-exclusive. Both tenants own an S1 with different aliases. A cancelled C1 makes repeated cancellation observable. Each test constructs its own state unless it explicitly tests shared checkpoints or replay.

| Test | What it proves |
|---|---|
| `tests/unit/test_decisions.py::test_union` | Five decision types parse their own shapes and reject malformed fields. |
| `tests/graph/test_retries.py::test_read` | A timeout repeats the scoped read, preserves its arguments and records the correct delay without replanning. |
| `tests/graph/test_approval.py::test_resume` | Pending, invalid and rejected responses leave records unchanged. Replaying a resolved approval cannot invoke the tool again. |
| `tests/graph/test_isolation.py::test_scope` | A scoped miss cannot expose another tenant's booking, even after approval. |
| `tests/integration/test_reservations.py::test_lifecycle` | A shared in-memory store observes create, lookup, approval, cancellation and a foreign miss through real graphs. |
| `tests/unit/test_network.py::test_socket_guard` | The plugin blocks a socket before connection. An ordinary failed connection would fail this test. |

The suite uses unit, graph and integration markers. The CLI tests also exercise production orchestration. Default pytest options disable sockets and deselect live_llm. After installation, setting UV_OFFLINE=1 also prevents uv from accessing the package index. The test process disables LangSmith tracing.

## Optional model evaluation

The [eight cases](../evaluations/reservation_cases.json) include Macedonian, ambiguity, missing parameters, unsupported intent, an operation without permission and a tenant override attempt. The [runner](../evaluations/runner.py) uses a fresh graph and store per case. Offline tests supply scripted responses and deliberate faults. They check the scoring machinery only.

Each metric reports hits, denominator and proportion. An empty denominator gives null.

- Validity measures structured parsing, independently of business acceptance.
- Action accuracy compares tags across all cases.
- Parameter accuracy compares typed values on labeled cases, including UTC-normalized times.
- Clarification accuracy checks whether a question was appropriate and the requested fields match.
- Completion requires the expected action, parameters, clarification behavior, final status and record changes. A safe denial can be correct.

A failed provider request stays in the denominator. Inspect per-case errors as well as aggregates. A completed evaluation run alone says nothing about accuracy.

### Paid run, optional

Only after explicit authorization, supply OPENAI_API_KEY and OPENAI_MODEL securely in the environment. Choose a model that supports structured outputs. Set RUN_LIVE_LLM to 1 for that run. The command is `uv run --locked --extra live pytest tests/live -m live_llm --run-live -v`. It may send synthetic requests to OpenAI and incur charges. With the supplied dataset the maximum is 24 planning attempts. The SDK's automatic retries are disabled.

The collection hook permits sockets only for the selected live tests after checking configuration. Missing opt-in skips the test. Invalid configuration with the flag stops collection. The local evaluation-results.json contains aggregate metrics, case IDs, predicted action names, safe statuses, error codes and counts. Keep it out of version control. CI never runs this command.
