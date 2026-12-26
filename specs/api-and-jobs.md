# HTTP API, jobs, and revisions

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-api-and-jobs
- Owners: Habitat maintainers (proposed)
- Scope: HTTP contracts, durable operations, publication, concurrency, and artifact consistency.
- Required review gates: Architecture, security and privacy, and operations
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Single home and architectural model](architecture-model.md), [Codex agent contract](agent-contract.md), [Reusable 3D asset catalog](asset-catalog.md), [Deployment and operations](deployment-and-operations.md).

Related decisions: [ADR-004](../docs/adr/004-local-durable-persistence.md).


## HTTP API, jobs, and consistency

Routes are relative to the configured base path. The UI uses relative URLs. Ingress and authenticated proxies must provide verified identity, with CSRF protection for mutations and authorization scoped to downloads and streams. Generate OpenAPI from DTOs and verify it through contract tests. These routes are proposed for the initial API.

| Method and route | Intent | Effect |
| --- | --- | --- |
| POST /api/v1/setup | Initialize the single home idempotently | 201, existing home, or conflict |
| GET /api/v1/home | Read home summary and state | Read |
| PATCH /api/v1/home | Update metadata while retaining `home_id` | CAS update |
| POST /api/v1/admin/home/reset | Confirm reset and backup | Authorized destructive operation |
| POST /api/v1/admin/home/restore | Validate and confirm backup import | Restore the single home |
| POST /api/v1/home/sources | Stream a multipart source upload | Create source and job |
| GET /api/v1/home/sources/{sid}/pages | Read paginated source metadata | Read |
| GET /api/v1/home/sources/{sid}/pages/{n}/preview | Read an authorized preview | Read |
| POST /api/v1/home/jobs | Request reconstruction, extraction, compilation, or comparison | 202 and `job_id` |
| GET /api/v1/home/jobs/{jid} | Read status, progress, and outcome | Read |
| GET /api/v1/home/jobs/{jid}/events | Resume job events from a cursor | SSE read |
| POST /api/v1/home/jobs/{jid}/input | Answer a structured question | Resume job |
| POST /api/v1/home/jobs/{jid}/cancel | Request cancellation | State transition |
| POST /api/v1/home/proposals | Submit a typed patch | Draft |
| GET /api/v1/home/proposals/{pid}/diff | Inspect diff and impact | Read |
| POST /api/v1/home/proposals/{pid}/validate | Check domain invariants | Validation report |
| POST /api/v1/home/revisions/publish | Publish with authorized human approval and `expected_revision` | CAS, 201 or 409 |
| POST /api/v1/home/revisions/{rid}/restore | Restore as a new revision with authorized human approval | CAS |
| GET /api/v1/home/revisions/{rid}/model | Read the semantic snapshot | Read |
| GET /api/v1/home/revisions/{rid}/manifest | Read the artifact manifest | Read |
| GET /api/v1/home/artifacts/{aid} | Download an authorized artifact | Read |
| POST /api/v1/home/bindings/propose | Preview a human-selected instance-slot and entity mapping | Local draft in F5 |
| PUT /api/v1/home/bindings/{bid} | Confirm a manual mapping | Local CAS update |
| GET /api/v1/home/observations | Read authorized observation projections | Read |
| GET /api/v1/home/observations/events | Read deltas and freshness | SSE read |
| POST /api/v1/admin/home-assistant/test | Verify credentials and read capabilities | Bounded upstream reads |
| GET /api/v1/home/home-assistant/inventory | Read normalized registries and allowed capabilities | Authorized UI read in F5 |
| GET /api/v1/home/home-assistant/connection | Read connection health and freshness | Authorized UI read in F5, without credentials |
| GET /api/v1/home/catalog/assets | Search by filter, category, and cursor, with usage counts | Read in F3/F4 |
| GET /api/v1/home/catalog/assets/{aid}/revisions/{av} | Read revision metadata and preview | Read |
| POST /api/v1/home/catalog/asset-proposals | Submit recipe, metadata, evidence, and expected revision | Draft |
| POST /api/v1/home/catalog/asset-proposals/{pid}/compile | Compile a validated preview | 202 job |
| POST /api/v1/home/catalog/asset-proposals/{pid}/approve | Approve after human review with `expected_asset_version` | Immutable asset revision |
| POST /api/v1/home/catalog/assets/{aid}/retire | Confirm retirement after dependency review | Change catalog status |
| POST /api/v1/home/drafts/{did}/instances/batch | Place, duplicate, move, upgrade, or replace with `expected_draft_version` | Atomic proposal and diff |
| GET /api/v1/home/catalog/assets/{aid}/usage | Count references by floor, room, and revision | Read |
| POST /api/v1/home/catalog/import | Stage a local import for validation, preview, and approval | Staged in F4–F6 |
| GET /api/v1/home/catalog/assets/{aid}/export | Read an authorized sanitized package | Read in F6 |
| GET /api/v1/agent/account | Read account status, model catalog, and reported limits | Read |
| POST /api/v1/admin/agent/login | Start the official login flow | Authentication flow |
| POST /api/v1/admin/agent/logout | Revoke grants and cancel affected turns | Authentication flow |
| POST /api/v1/home/conversations | Create an internal thread | Thread creation |
| GET /api/v1/home/conversations/{cid} | Read messages and local status | Read |
| POST /api/v1/home/conversations/{cid}/turns | Submit a message, consented source references, and `expected_version` | 202 job |
| POST /api/v1/home/conversations/{cid}/turns/{tid}/interrupt | Cancel the turn and revoke its grant | State transition |
| PUT /api/v1/home/profiles/{pid} | Confirm a declarative behavior profile | Local CAS in F5 |
| POST /api/v1/home/simulations | Initialize a simulation from an authorized snapshot | Isolated local state in F5 |
| POST /api/v1/home/simulations/{sid}/events | Apply events to the isolated simulation | Local state update in F5 |
| GET /api/v1/home/spatial-snapshot | Export a versioned spatial snapshot | Read in F6 |
| GET /healthz | Check process health | No sensitive data |
| GET /readyz | Check required stores, schema, and components | Readiness status; Home Assistant is optional |

In F1–F6, binding, profile, and simulation writes MUST remain in Habitat.
None of these endpoints can issue physical Home Assistant mutations.
Publication and asset approval are separately authorized human operations.

The `/api/v1/agent/*` routes are Core-owned control and status facades for the
paired Agent Worker. Core communicates only over the established private
worker channel; these routes MUST NOT expose a generic worker proxy, App
Server endpoint, provider credential, HA route, or arbitrary RPC. The exact
pairing wire format and worker transport are open choices in
[ADR-027](../docs/adr/027-independent-agent-worker.md). The Core API remains
authoritative for durable conversation/job state, grant revocation, and
recovery even when App Server threads are ephemeral.

HTTP handlers enforce the effective permissions used by the UI. A safe error includes `code`, `message_key`, `correlation_id`, `retryable`, and authorized invalid field details. Omit stack traces and upstream bodies. Use 400 for syntax, 401 for missing identity, 403 for denied access, 404 to avoid resource enumeration, 409 for CAS conflicts, 413 for size, 422 for invariants, 429 for quotas, and 503 for temporary unavailability. HTTP, tool, and job statuses have distinct semantics.

Domain patches use typed operations such as `CreateFloor`, `UpdateWallGeometry`, `AddOpening`, `SetMaterial`, `ReassignSpace`, `BindEvidence`, `CreateAssetProposal`, `PlaceInstances`, `MoveInstance`, `ReplaceInstanceAsset`, and `UpgradeSelectedInstances`. Domain commands validate ownership, references, preconditions, evidence, and dependencies in one transaction. Atomic batches are allowed. IDs are opaque and are never reused after deletion. Editing the same object preserves its ID. Deletion tombstones the binding. Architectural and catalog operations are separate from HA binding changes. If a change affects slots, validate both versions at publication and mark incompatible bindings `pending_review` in the authorized UI. The architectural agent cannot read or modify bindings.

## Job state machine

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running
  running --> awaiting_input
  awaiting_input --> queued: authorized resolution
  running --> awaiting_review
  awaiting_review --> queued: correction requested
  awaiting_review --> succeeded: proposal accepted
  running --> succeeded: artifact validated
  running --> retry_wait: reproducible technical failure
  retry_wait --> queued
  running --> recovery_required: lost App Server or uncertain outcome
  recovery_required --> queued: reconciled and authorized
  recovery_required --> failed: unrecoverable
  running --> failed
  queued --> cancelled
  running --> cancelling
  cancelling --> cancelled
  awaiting_input --> cancelled
  awaiting_review --> cancelled
```

A running job may wait for input, review, retries, or recovery. A validated
artifact or accepted proposal completes the corresponding job. Accepting
a proposal is separate from publishing an architectural revision. Terminal
errors fail the job. Retry only transient technical failures. Reconcile
uncertain outcomes before retry. The diagram shows the named baseline
transitions. The precise retry budget and transitions from delayed retry
or recovery on cancellation are [open contract questions](../docs/roadmap.md#open-contract-questions).

Persist the stage, attempt number, timestamp, `correlation_id`, `home_id`, any `thread_id` and `turn_id`, the fencing token, and artifact references. After an uncertain failure, reconcile upstream history and events against the operation ledger before starting another turn. Request a human decision when required. Deduplicate repeated tool calls by key and intent. Treat inference delivery as potentially duplicated.

## Durable jobs, transactions, and artifacts

Persist long-running jobs, including standalone asset modeling and batch placement, using SQLite WAL on a single node. Store jobs, attempts, leases, checkpoints, events, `asset_definitions`, `asset_revisions`, `asset_artifact_refs`, `instance_snapshots`, placements, binding versions, audit, and artifact records. Acquire leases transactionally with monotonic fencing tokens, heartbeat, and expiration. A restarted worker can reclaim an expired lease and verify checkpoints and digests. A stale worker cannot write after losing its fence. Local effects must be idempotent and publication uses CAS. External turns may run more than once. Record Habitat events, grants, the ledger, and thread and turn IDs. Reconcile an uncertain turn before retry, retaining the draft.

Stream artifacts to a bounded temporary file with a checksum. Sync according to policy and rename atomically on the same volume before inserting the database reference. A failure between the file write and database commit creates an orphan eligible for collection after a grace period. Verify metadata and permissions before serving. Deduplication is scoped to the home, with no cross-permission disclosure about artifact existence.

Before publication, validate blocking invariants and compile and verify
the mesh and manifest. Only after explicit authorized human approval may
Habitat change the published pointer through CAS. Commit the immutable
revision record, audit outbox, and artifact references transactionally.
A failure leaves the prior revision available. Rollback creates a new
revision from earlier content and retains lineage and evidence. It does
not roll back external Home Assistant state.

Take a consistent online SQLite backup and collect referenced artifacts from the same generation. Include the schema and checksums, excluding secrets by default. Validate backup imports, safe extraction, migrations, and integrity. Reject traversal, symlinks, and ZIP bombs. Mark reachable sources, revisions, pinned assets, variants, approved previews, active jobs, and retained backups before collecting orphans after the grace period. Require explicit review to delete used assets or originals.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-rev-01"></a>R-REV-01 | F3 | Publication MUST require explicit authorized human approval and use CAS. Retain revision history and support restore. | A stale editor receives 409 and rollback preserves history. |
| <a name="r-per-01"></a>R-PER-01 | F1/F3 | Persist the database, artifacts, jobs, and revisions with CAS and checksums. | Restart and restore without duplicate effects. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-07"></a>AC-07 | Two editors starting from the same revision | Both attempt publication | The second request receives a CAS conflict and the first publication remains intact. |
| <a name="ac-08"></a>AC-08 | A restart midway through extraction | The worker recovers | Resume from the checkpoint using leases, with no duplicate publication. |
| <a name="ac-23"></a>AC-23 | Disk capacity exhausted during publication | Compile the draft | The previous published revision remains available and intact. |
| <a name="ac-58"></a>AC-58 | Asset and instance revisions with manual bindings and a disk or worker failure during compilation | Restore or recover | Preserve prior revision pins, blobs, and IDs. Reconcile the binding without HA writes. |

## Related acceptance scenarios

[AC-19](deployment-and-operations.md#ac-19), [AC-24](deployment-and-operations.md#ac-24), [AC-28](agent-contract.md#ac-28), [AC-30](agent-contract.md#ac-30), [AC-47](asset-catalog.md#ac-47), [AC-55](asset-catalog.md#ac-55).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
