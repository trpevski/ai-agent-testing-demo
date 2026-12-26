# How data moves through the LangGraph agent

Where does the agent get the two values it needs to look up a booking? **The model proposes the reservation ID `A1`. The application supplies the tenant ID `A`.** They come together in the lookup tool, after the permission check.

Run `./run.sh` from the project root and choose **1** to follow the lookup below. Choose **6** to see what changes when a cancellation needs approval.

## 1. Follow a lookup from the menu to the record

The arrows show the data that crosses each boundary. The boxes group related work. For the graph's conditional edges, see the [architecture guide](architecture.md).

```mermaid
flowchart TD
    CLI["CLI · option 1"] -->|"successful_lookup"| Plan["plan"]
    CLI -->|"tenant A, user guest, permissions"| Context["Trusted ExecutionContext"]
    Plan -->|"request_text"| Provider["ScriptedModelProvider"]
    Provider -->|"raw_json"| Validate["validate · Pydantic"]
    Validate -->|"Lookup with reservation_id A1"| Auth{"authorize"}
    Context -->|"reservations:read"| Auth
    Auth -->|"denied"| Denied["unauthorized · zero tool calls"]
    Auth -->|"allowed"| Policy["approval · lookup needs no pause"]
    Policy -->|"validated decision"| Execute["execute · Dispatcher"]
    Context -->|"tenant A"| Execute
    Execute -->|"LookupReservationTool"| Store[("Repository lookup by A and A1")]
    Store -->|"Reservation"| Handle["execute formats the result, then handle completes"]
    Handle -->|"A1 active"| Output["Outcome returned to CLI"]
```

The [CLI](../src/agent_testing_demo/cli.py) selects a predefined response for each scenario. In this example, it passes the scenario name `successful_lookup` as the request text. The scripted provider records that string and returns the next response in its queue. No live model interprets the text.

```json
{
  "action": "lookup_reservation",
  "params": {
    "reservation_id": "A1"
  }
}
```

### What each node reads and writes

[Workflow.start](../src/agent_testing_demo/agent/graph.py) creates an [AgentState](../src/agent_testing_demo/agent/state.py) with empty results and zero counters. LangGraph gives each [node](../src/agent_testing_demo/agent/nodes.py) the current state and merges the fields it returns. The [router](../src/agent_testing_demo/agent/routing.py) reads `next_node`. An empty value ends the run.

| Step | Data read | Change to state |
|---|---|---|
| 1. `plan` | `request_text` | Stores the provider response in `raw_json`. Sets `provider_attempts` to 1. |
| 2. `validate` | `raw_json` | Parses a typed `Lookup`, saves its validated JSON in `decision` and clears `raw_json`. |
| 3. `authorize` | `decision` and the requester's trusted permissions | Sets `next_node` to `approval` when the user has read access. |
| 4. `approval` | The action in `decision` | Routes this read directly to `execute`. |
| 5. `execute` | The validated action and trusted context | Calls the [lookup tool](../src/agent_testing_demo/tools/lookup.py) once. Stores `A1 active` in `result`. |
| 6. `handle` | `result` | Sets `status` to `completed` and clears `next_node`. |

The [repository](../src/agent_testing_demo/repositories/in_memory.py) looks up the pair `("A", "A1")`. A request for tenant B's exclusive booking `B1` would search for `("A", "B1")` and return `reservation_unavailable`. The repository never searches B to explain the miss.

The graph returns selected fields through `project()`. The CLI combines that outcome with the provider history, recorded tool calls and a comparison of the store before and after the run.

```text
completed | result=A1 active | plans=1 | tools=1 [lookup_reservation] | changes=0
```

One plan produced one read. The record stayed active, so the number of changes is zero.

## 2. Follow a cancellation across a pause

Option **6** starts with the same record. The proposal now says `cancel_reservation`. The requester needs `reservations:cancel`, and a different user in tenant A must have `reservations:approve`. The CLI simulates that second user, `manager`. LangGraph performs the actual pause and resume.

```mermaid
sequenceDiagram
    participant C as CLI
    participant G as LangGraph
    participant S as InMemorySaver
    participant R as Reservation store
    C->>G: Start thread first, request booking-request
    G->>G: Validate cancellation of A1 and check guest permissions
    G->>S: Save pending reference and bound target
    G->>G: wait calls interrupt
    G-->>C: pending_approval, zero tool calls
    Note over S,R: The checkpoint holds the pending decision. A1 is still active.
    C->>G: Resume first with reference, choice and actor
    G->>S: Read pending state for first
    alt Wrong actor or reference
        G-->>C: AuthorizationError, still pending
    else Authorized rejection
        G->>G: Restart wait and verify rejection
        G-->>C: rejected, zero changes
    else Authorized approval
        G->>G: Restart wait and issue a grant for A1
        G->>R: Cancel A1 in tenant A using the request key
        R-->>G: Cancelled reservation
        G-->>C: completed, one change
    end
```

The [approval policy](../src/agent_testing_demo/policies/approval.py) checks the pending operation before the application sends `Command(resume=...)`. The restarted wait node checks it again. Only the approved path passes a grant to the [cancellation tool](../src/agent_testing_demo/tools/cancel.py). The original requester remains the user performing the cancellation.

| Identifier | What it connects |
|---|---|
| `thread_id = first` | Finds the saved workflow so the application can continue from the pause. |
| `request_id = booking-request` | Identifies the business operation. The repository combines it with tenant and operation to prevent duplicate writes. |
| `pending.reference` | Links the approver's reply to one specific pending cancellation. The application generates it before the pause. |

The checkpoint stores workflow progress. The repository stores bookings and the results of previous writes. Both live in memory and disappear when the process exits. Each menu scenario starts with fresh data.

## 3. Compare the other menu options

| Option | Where the data flow changes | What to look for |
|---|---|---|
| **2** | The requester lacks read permission. `authorize` stops the run. | `unauthorized`, zero tool calls |
| **3** | The proposal includes `tenant_id`. The schema rejects the extra field before authorization. | `invalid_output`, zero tool calls |
| **4** | The first read times out. `retry` sends the saved decision back to `execute`. | One plan, two lookups, zero changes |
| **5** | All three reads time out. The attempt limit ends the run. | `retry_limit_exceeded`, one plan, three lookups |
| **7** | Two threads submit the same create request. The second call finds the first result in the repository's replay ledger. | Two calls return `N1 active`, one insertion |

A temporary provider failure sends `retry` back to `plan` because the agent still needs a decision. A read timeout keeps the decision. A timed-out write ends with `outcome_unknown` because the store may already have applied the change.
