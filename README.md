# Test a LangGraph agent without calling an LLM

This restaurant reservation demo uses scripted model responses to test how an agent handles permissions, timeouts, approvals and duplicate bookings. The workflow runs against in-memory data. **No API key is required.**

[![The application supplies tenant A and the model proposes reservation A1.](docs/langgraph-agent-data-flow-og.png)](docs/agent-data-flow.md)

## Run the tests

With Python 3.12 and [uv](https://docs.astral.sh/uv/) installed, run these commands from the project root.

```bash
uv sync --locked
uv run --locked pytest -q
```

The first command installs dependencies. The second runs the unit, graph and integration tests offline. Pytest excludes the optional live model test by default.

## Try the demo

On macOS or Linux, open the interactive menu.

```bash
./run.sh
```

Choose **6** and press Enter to see a cancellation pause for approval. Watch the `changes` counter.

```text
pending_approval | result=- | plans=1 | tools=0 [none] | changes=0
completed | result=A1 cancelled | plans=1 | tools=1 [cancel_reservation] | changes=1
```

The demo simulates a second user approving the request. Only then does the agent cancel A1.

Choose **A** to run all seven scenarios or **0** to exit. **PASS** means the agent behaved as expected, including when it blocked an unauthorized request.

[Testing guide](docs/testing-strategy.md) · [Data flow](docs/agent-data-flow.md) · [Architecture](docs/architecture.md) · [Security](docs/security-boundaries.md) · [MIT license](LICENSE)
