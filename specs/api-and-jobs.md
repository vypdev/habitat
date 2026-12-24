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
| POST /api/v1/setup | initialize singleton, idempotency | 201 or the same home/conflict |
| GET /api/v1/home | view summary/state | read |
| PATCH /api/v1/home | metadata and version, unchanged home_id | update CAS |
| POST /api/v1/admin/home/reset | confirmation of reset/backup | destructive operation |
| POST /api/v1/admin/home/restore | import validated and confirmed | unique restoration |
| POST /api/v1/home/sources | multipart streaming | source/job |
| GET /api/v1/home/sources/{sid}/pages | paged metadata | read |
| GET /api/v1/home/sources/{sid}/pages/{n}/preview | safe preview | read |
| POST /api/v1/home/jobs | reconstruct/extract/compile/compare | enqueue 202 + job_id |
| GET /api/v1/home/jobs/{jid} | status, progress and outcome | read |
| GET /api/v1/home/jobs/{jid}/events | Restartable SSE | read |
| POST /api/v1/home/jobs/{jid}/input | Answer structured question | resume |
| POST /api/v1/home/jobs/{jid}/cancel | cancel | transition |
| POST /api/v1/home/proposals | create typed patch | draft |
| GET /api/v1/home/proposals/{pid}/diff | diff and impact | read |
| POST /api/v1/home/proposals/{pid}/validate | check invariants | validation |
| POST /api/v1/home/revisions/publish | approve proposal + expected_revision | CAS, 201 or 409 |
| POST /api/v1/home/revisions/{rid}/restore | restore as new revision | CAS |
| GET /api/v1/home/revisions/{rid}/model | semantic snapshot | read |
| GET /api/v1/home/revisions/{rid}/manifest | artifacts | read |
| GET /api/v1/home/artifacts/{aid} | authorized download | read |
| POST /api/v1/home/bindings/propose | manual selection of instance/slot and entity (authorized UI, not AI), preview | local draft F5 |
| PUT /api/v1/home/bindings/{bid} | confirm mapping CAS | local write |
| GET /api/v1/home/observations | HA safe projection | read |
| GET /api/v1/home/observations/events | deltas and freshness | read |
| POST /api/v1/admin/home-assistant/test | proof of credentials and capabilities | bounded read |
| GET /api/v1/home/home-assistant/inventory | Standardized records and permits | read UI-only F5 |
| GET /api/v1/home/home-assistant/connection | health/freshness, without token | read UI-only F5 |
| GET /api/v1/home/catalog/assets | filters, cursor, category, usage accounts | read F3/F4 |
| GET /api/v1/home/catalog/assets/{aid}/revisions/{av} | details/preview and metadata | read |
| POST /api/v1/home/catalog/asset-proposals | recipe/metadata/evidence, specified revision | draft |
| POST /api/v1/home/catalog/asset-proposals/{pid}/compile | validated preview | job 202 |
| POST /api/v1/home/catalog/asset-proposals/{pid}/approve | expected_asset_version, human review | asset revision immutable |
| POST /api/v1/home/catalog/assets/{aid}/retire | confirm, analysis dependencies | status |
| POST /api/v1/home/drafts/{did}/instances/batch | place/duplicate/move/upgrade/replace, expected_draft_version | atomic proposal / diff |
| GET /api/v1/home/catalog/assets/{aid}/usage | count by floor/room/version, references | read |
| POST /api/v1/home/catalog/import | validate package local/previewapproval | staged F4–F6 |
| GET /api/v1/home/catalog/assets/{aid}/export | Sanitized package authorized | read F6 |
| GET /api/v1/agent/account | status, catalog and reported limits | read |
| POST /api/v1/admin/agent/login | start official login | authentication flow |
| POST /api/v1/admin/agent/logout | revoke, cancel grants | authentication flow |
| POST /api/v1/home/conversations | create internal thread | thread/start |
| GET /api/v1/home/conversations/{cid} | messages and local status | read |
| POST /api/v1/home/conversations/{cid}/turns | message, consenting sources and expected_version | 202 job |
| POST /api/v1/home/conversations/{cid}/turns/{tid}/interrupt | cancel and revoke the grant | transition |
| PUT /api/v1/home/profiles/{pid} | confirm declarative profile | local CAS F5 |
| POST /api/v1/home/simulations | start snapshot and run isolated | local F5 |
| POST /api/v1/home/simulations/{sid}/events | change status only in simulation | local F5 |
| GET /api/v1/home/spatial-snapshot | Revised export | read F6 |
| GET /healthz | healthy process | no sensitive data |
| GET /readyz | stores, schema, minimum components | status; HA optional |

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

A running job can wait for input, review, retries, or recovery. A validated artifact or accepted proposal completes the job, while terminal errors fail it. A known technical failure may retry. An uncertain outcome requires reconciliation before the next attempt. An owner can cancel queued or waiting work, or request cancellation of running work.

Persist the stage, attempt number, timestamp, `correlation_id`, `home_id`, any `thread_id` and `turn_id`, the fencing token, and artifact references. After an uncertain failure, reconcile upstream history and events against the operation ledger before starting another turn. Request a human decision when required. Deduplicate repeated tool calls by key and intent. Treat inference delivery as potentially duplicated.

## Durable jobs, transactions, and artifacts

Persist long-running jobs, including standalone asset modeling and batch placement, using SQLite WAL on a single node. Store jobs, attempts, leases, checkpoints, events, `asset_definitions`, `asset_revisions`, `asset_artifact_refs`, `instance_snapshots`, placements, binding versions, audit, and artifact records. Acquire leases transactionally with monotonic fencing tokens, heartbeat, and expiration. A restarted worker can reclaim an expired lease and verify checkpoints and digests. A stale worker cannot write after losing its fence. Local effects must be idempotent and publication uses CAS. External turns may run more than once. Record Habitat events, grants, the ledger, and thread and turn IDs. Reconcile an uncertain turn before retry, retaining the draft.

Stream artifacts to a bounded temporary file with a checksum. Sync according to policy and rename atomically on the same volume before inserting the database reference. A failure between the file write and database commit creates an orphan eligible for collection after a grace period. Verify metadata and permissions before serving. Deduplication is scoped to the home, with no cross-permission disclosure about artifact existence.

Validate blocking invariants, compile and verify the mesh and manifest, then change the home’s published pointer with CAS. Commit an immutable revision record, audit outbox, and artifact references transactionally. A failure leaves the prior revision available. Rollback creates a new revision from earlier content and retains lineage and evidence. It does not roll back external HA state.

Take a consistent online SQLite backup and collect referenced artifacts from the same generation. Include the schema and checksums, excluding secrets by default. Validate backup imports, safe extraction, migrations, and integrity. Reject traversal, symlinks, and ZIP bombs. Mark reachable sources, revisions, pinned assets, variants, approved previews, active jobs, and retained backups before collecting orphans after the grace period. Require explicit review to delete used assets or originals.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-rev-01"></a>R-REV-01 | F3 | Publish explicitly using CAS and retain history and restore. | A stale editor receives 409 and rollback preserves history. |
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
