# How a request moves through the graph

[Workflow](../src/agent_testing_demo/agent/graph.py) binds a single trusted requester to a compiled LangGraph StateGraph. Each start needs a new thread ID. The application supplies a stable request ID for the business operation. Two threads can intentionally replay the same operation.

```mermaid
flowchart TD
    Start --> Plan
    Plan -->|JSON| Validate
    Plan -->|temporary failure| Retry
    Validate -->|tool| Authorize
    Validate -->|question or finish| End
    Authorize -->|allowed| Approval
    Approval -->|lookup or create| Execute
    Approval -->|cancel| Wait
    Wait -->|interrupt| Paused
    Paused -->|trusted resume| Wait
    Wait -->|approved| Execute
    Wait -->|rejected| End
    Execute -->|read timeout| Retry
    Retry -->|provider| Plan
    Retry -->|lookup| Execute
    Retry -->|exhausted| End
    Execute -->|success| Handle
    Handle --> End
    Validate -->|invalid| End
    Authorize -->|denied| End
    Plan -->|permanent failure| End
    Execute -->|other failure| End
```

## One lookup

The scripted provider returns `{"action":"lookup_reservation","params":{"reservation_id":"A1"}}`. The [parser](../src/agent_testing_demo/domain/models.py) selects the action by its discriminator. The [nodes](../src/agent_testing_demo/agent/nodes.py) store validated JSON so checkpoints contain ordinary values. Sensitive boundaries reparse it into typed objects. The dispatcher binds the requester's tenant to the repository call. The result for the seeded record is `A1 active`.

A temporary lookup failure returns to execution with the same decision. A temporary planning failure returns to planning. Each operation allows three attempts including the first. The injected sleeper receives 0.1 and 0.2 seconds for the two possible delays. A timed-out mutation ends with `outcome_unknown`. Reconcile the ledger before deciding whether to submit a new request.

## One cancellation

The approval node records a trusted pending reference before the wait node calls interrupt. The first wait entry is charged in advance because interrupt discards that node's unfinished updates. The application verifies a second actor and the pending operation before passing a resume command to the same thread. The restarted node checks them again. Rejection terminates without a tool call. Approval grants access to this cancellation only. The write occurs in the following execution node.

A successful cancellation uses eight entries, including wait and resume. The 20-entry limit applies across resume. A smaller injected limit lets tests exercise the boundary. Execution reserves space for result handling before issuing a write.

## Where to change behavior

| Concern | Implementation |
|---|---|
| Planner substitution | [Provider protocol](../src/agent_testing_demo/providers/base.py) and the scripted or optional OpenAI implementation |
| Decision and booking validation | [Domain](../src/agent_testing_demo/domain/) |
| Retry, permission, approval and request identity | [Policies](../src/agent_testing_demo/policies/) |
| Allowed calls | [Dispatcher](../src/agent_testing_demo/tools/dispatch.py) and three reservation tools |
| Storage | [Repository protocol](../src/agent_testing_demo/repositories/base.py) and a serial in-memory store |
| Branches and public outcomes | [Routing](../src/agent_testing_demo/agent/routing.py) and [state](../src/agent_testing_demo/agent/state.py) |

The CLI and tests inject the clock, planning responses, storage, sleeper and call recorder. The graph factory also accepts an approval reference generator, retry policy and checkpoint saver. The domain has no dependency on LangGraph or the provider SDK.
