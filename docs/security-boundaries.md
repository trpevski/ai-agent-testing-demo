# Trust and failure boundaries

The caller is responsible for authentication. The demo uses synthetic identities. In an application, derive the tenant, user and permissions from authenticated server records. Treat the text and the model's response as untrusted. Never expose the graph's internal state, Python grant constructors or repository directly to clients.

| Operation | Permission | Additional checks |
|---|---|---|
| Read | reservations:read | Tenant and reference match |
| Create | reservations:create | Future offset-aware time, alias and party size 1–12 |
| Cancel | reservations:cancel | Grant for the pending target and request |
| Approve or reject | reservations:approve | Same tenant, distinct actor and matching pending reference |

Unknown actions and extra keys, including nested identity or approval fields, fail validation. A create proposal missing a time fails. A valid request_clarification decision can ask the user for that time without executing a tool. A finish decision never proves a booking was changed.

Authorization runs before dispatch and tools check permissions on direct calls. Each repository operation requires a tenant. A foreign-only reference and an absent reference both produce reservation_unavailable. Approval references bind thread, tenant, requester, operation request and target. Invalid actors leave the interrupt pending. The original requester remains the principal for the write.

## Replays and storage

The mutation key combines tenant, operation and application request ID. A matching replay returns the first result. Reusing a key with changed parameters fails with conflict. The same target cannot transition to cancelled twice. The ledger and checkpoints exist only in memory. The demo assumes serial execution in one process and makes no database concurrency or durability claim.

For production, use authenticated resume endpoints, current permission checks, a persistent access-controlled checkpointer and a transactional repository with a unique scoped request key. Commit the mutation and replay result atomically. Coordinate simultaneous approvals and reconcile unknown outcomes. Protect checkpoint data and set expiry and retention policies.

## Data handling

The scripted provider keeps synthetic arguments in memory for assertions. Checkpoint history can contain the entire request, model output and identities. Limit access to diagnostic state. Never log raw prompts or SDK exceptions. Treat clarification text as untrusted when rendering. The CLI prints synthetic identifiers and counts. The optional live adapter sends request text to an external service. Keep credentials in environment variables and external tracing disabled.
