# Codex agent contract

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-codex-runtime
- Owners: Habitat maintainers (proposed)
- Scope: App Server, authorized source access, typed tools, session lifecycle, and recovery.
- Required review gates: Architecture, security and privacy, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Evidence ingestion and photo reconciliation](evidence-ingestion.md), [HTTP API, jobs, and revisions](api-and-jobs.md), [Security and privacy](security-and-privacy.md), [Reusable 3D asset catalog](asset-catalog.md).

Related decisions: [ADR-003](../docs/adr/003-codex-app-server-runtime.md), [ADR-018](../docs/adr/018-app-server-transport-and-isolation.md), [ADR-023](../docs/adr/023-architectural-agent-only.md).


## AI agent design with Codex App Server

**Decision:** use App Server as agent harness, not as an LLM call per step. Habitat controls process lifecycle, visible conversation, permissions, jobs and commitments; Codex manages turns, model selection, context, and MCP calls. Reliable home memory lives in snapshots and Habitat evidence; Summarizing conversations does not replace claims. Runtime interface decoupled for testing and evolution, with no additional V1 provider.

```mermaid
sequenceDiagram
  participant U as Owner
  participant H as Habitat
  participant C as Codex App Server
  participant B as Local MCP broker
  participant D as Domain and workers
  H->>C: initialize
  C-->>H: capabilities and version
  H->>C: initialized
  U->>H: Connect Codex
  H->>C: account/read and account/login/start
  C-->>H: Device URL and code if permitted
  U->>U: Authorize in the official browser flow
  C-->>H: account/login/completed and account/updated
  H->>C: thread/start or thread/resume
  U->>H: Send a message and consented sources
  H->>H: Create job, lease, and scoped grant
  H->>C: turn/start with minimum context
  loop Codex planning
    C->>B: Typed MCP tool call
    B->>D: Check grant, schema, and revision, then execute
    D-->>B: Result and evidence
    B-->>C: Sanitized result
    C-->>H: Item and progress events
  end
  C-->>H: turn/completed
  H->>H: Reconcile the ledger and validate the proposal
  H-->>U: Diff, preview, and questions
  U->>H: Explicitly publish a revision
```

Habitat negotiates the protocol and the owner authenticates through the official flow. Each turn runs with a job, lease, and scoped grant. The tool broker checks each operation before dispatch. Habitat reconciles the results against its ledger and presents a proposal. Publication is a separate authorized operation.

**Illustrative protocol contract.** Pin the generated artifacts and test against the selected App Server version. See A1–A3.

| Operation | Purpose | Error or security behavior |
|---|---|---|
| `initialize` → `initialized` | Negotiate JSON-RPC over stdio. Distinguish responses, requests, and notifications. | Reject incompatible schemas. Set a timeout, monitor sanitized stderr, and reconcile before restart. |
| `account/read`, `account/login/start` | Read account status. Use `chatgptDeviceCode` where enabled, with an official key as an alternative. | Display the official `verificationUrl` and `userCode`. Keep cookies and tokens outside the UI. |
| `account/login/completed`, `account/updated` | Observe confirmation and check access with a harmless turn. | Follow the pinned cancellation and logout contract. Require separate consent for document egress. |
| `thread/start`, `thread/resume` | Maintain a persistent thread for the single home. | Map the upstream thread to a local conversation. Reject arbitrary upstream IDs from clients. |
| `turn/start` | Send text and, with consent, `localImage`. Scope the context and grant. | Enforce server-side permissions and sandboxing. Observe the outcome before retrying uncertain effects. |
| `item/*`, `turn/*` | Consume deltas, tool calls, events, and reported usage. | Normalize and redact. Track a local cursor and omit private reasoning and secrets. |
| `turn/interrupt` | Cancel a turn by correlated identity. | Revoke the grant immediately and close processes and leases according to policy. |
| Approval requests | Distinguish runtime approval from domain review. | Deny shell access, arbitrary network access, and privilege escalation. |
| MCP startup/status | Check the local server and its tools before accepting turns. | Fail closed on version or schema mismatch, any validation error, or a missing grant. |

Habitat owns the runtime MCP configuration. Use local stdio and an authenticated IPC broker. The supervisor delivers short-lived grants outside the prompt. Verify real turn scoping, isolation across threads, permission invalidation, and restart. If transport cannot bind a turn identity, isolate the process or session for each job. Keep the broker off the LAN. V1 serializes mutating agent turns. Editor and agent operations share the same application use cases.

For each job, Habitat creates a grant with source scope, `home_id`, draft or `base_revision`, allowed operations, expiry, quotas, and a fencing token. The broker validates strict schemas, actor and scope, authorization and idempotency, draft version, evidence, and sizes. It denies identity changes, publication, and HA control. Each response records a result code and durable references. `request_clarification` pauses the job. A human response starts or resumes an authorized turn after reconciliation. Agent prose never executes as a command.

| Proposed internal tool | Essential input | Effect or output |
|---|---|---|
| `list_sources` | filters, cursor | Read metadata for enabled sources. |
| `inspect_page` / `render_crop` | `source_id`, page, bbox, dpi | Read consented text, vectors, or an image crop. |
| `search_evidence` | query, section, limit | Read citations with provenance and sensitivity. |
| `get_home_model` / `inspect_draft` | revision or draft | Read authorized architectural and catalog DTOs, dependencies, and version. HA data is inaccessible. |
| `propose_calibration` | dimension references, control points, units | Draft a transform matrix and residuals. |
| `detect_layout` | `calibrated_page`, floor | Draft segmented candidates. |
| `apply_layout_batch` | draft, `expected_version`, typed operations, evidence | Draft changes to walls, junctions, openings, and portals with an atomic diff. |
| `compare_floor_to_source` | `draft_id`, evidence | Read discrepancies and an overlay. |
| `validate_model` | `draft_id` | Read a report with severity levels. |
| `suggest_photo_location` / `compare_photo_to_model` | `image_id`, `room_id`, optional pose | Draft candidates or hypotheses. |
| `search_catalog` / `get_asset_revision` | query, category, filter, `asset_revision_id` | Read approved definitions and architectural metadata. |
| `propose_asset_definition` / `propose_asset_revision` | base, version, typed recipe, dimensions, materials, slots, evidence | Draft a new design or improvements as a new version (F4). |
| `compile_asset_preview` | `proposed_asset_revision_id` | Produce a validated, unpublished GLB and thumbnail. |
| `propose_asset_variants` | `base_asset_revision_id`, typed changes, evidence | Draft explicit variants. Similarity alone cannot replace an asset. |
| `propose_place_instances` | `draft_id`, `expected_version`, `asset_revision_id`, count, placements, evidence, `operation_key` | Draft N instances with identities and either poses or `placement_pending` status. |
| `propose_move_instance` / `propose_replace_instance_asset` | `instance_id`, `expected_version`, pose or revision, evidence | Draft a diff. Preserve identity for the same physical object. |
| `propose_upgrade_asset_instances` | `asset_revision_id`, `instance_ids`, `expected_version` | Draft a selective migration without reading bindings. |
| `compare_instance_photo` | `image_id`, `instance_id`, region | Read or draft similarity candidates and discrepancies (F4). |
| `propose_patch` | `base_revision`, typed operations, `evidence_ids` | Draft a diff. |
| `compile_preview` | validated `draft_id`, allowlisted options | Compile an unpublished mesh. |
| `request_clarification` | question, choices, blockers | Move the job to `awaiting_input`. |

The broker can neither publish revisions nor delete originals. It has no HA API, registries, entity data, services, observations, or bindings. When a proposed change affects a slot, a separate backend use case computes the binding impact for the authorized UI. Codex receives only architectural validation and instance references. Restrict filesystem, network, environment, IPC, DTOs, and broker permissions. The broker exposes no shell, eval, Blender commands, or arbitrary fetch. F0 must test the actual runtime sandbox and its built-in tools with filesystem, subprocess, and network canaries, including prompts and approval attempts. Deny `/config`, the database, secrets, other host files, writes outside the workspace, and arbitrary egress. A built-in capability that cannot be disabled is acceptable only if effective confinement is demonstrated. Disable the agent when confinement fails. Separate private authentication storage from tool inputs.

**Attachments and egress.** Extract the minimum local source pages and regions, redact personal information, and obtain consent for the scope. Stage approved images in temporary bounded storage with validated paths. Never give the agent full document paths, secret paths, or access to nonconsented data. Treat model-visible text and MCP output as remote egress. Architectural truth resides in the model and its evidence. Revocation interrupts active turns, revokes grants, and prevents future reads and transfers. Explain the provider’s retention limitations and offer a fresh sanitized conversation when appropriate.

**Authentication and budgets.** Use verified App Server-managed ChatGPT authentication and device codes where supported, or a separate official API key configuration with opt-in billing. Poll account eligibility and record only reported usage. The proposed host limits are 80 tools per turn and one active mutating turn. Worker attempts and deadlines have separate limits. Pause with a checkpoint when a quota is reached. The visible history retains results and references. App Server owns its private runtime data.

**Recovery.** When a process is lost, reconcile the thread, turn, local state, and tool ledger. Validate the effects of any completed turn before recording a successful job. If the result is uncertain, set `recovery_required`, show the last checkpoint, and ask the user to resume. Deduplicate effects by turn, operation key, and intent hash. A reused key with a different intent is a conflict. UI closure leaves the job and agent running.

## Conversation and turn state

Conversation states are `creating, ready, active, interrupted, auth_required, archived, recovery_required`. App Server reports Codex turn state separately from Habitat job state. A successful `turn/completed` report alone grants no permission to publish and supplies no validation evidence.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-agt-04"></a>R-AGT-04 | F1 | Pin App Server and handle handshake, login, account status, model and reasoning selection, and revocation. | Show cancellation and ineligibility safely without automatic fallback. |
| <a name="r-agt-05"></a>R-AGT-05 | F1 | Correlate persistent threads, turns, interrupt requests, and sanitized events. | UI closure or restart preserves the thread and reconciles uncertain turns. |
| <a name="r-agt-02"></a>R-AGT-02 | F1–F3 | Use scoped internal MCP, pausing, checkpoints, review, and typed tool schemas within the App Server loop. | Runtime failure preserves progress. Requests for privilege are denied. |
| <a name="r-agt-03"></a>R-AGT-03 | F3/F4 | Provide evidence, diff, preview, and human confirmation in architectural and catalog conversations. | “Add a window” and “Repeat this lamp” produce proposals only. |
| <a name="r-agt-01"></a>R-AGT-01 | F1 | Keep a durable Codex agent with manual fallback, source consent, and visible status. | Authenticate, cancel, and model without HA. |
| <a name="r-agt-06"></a>R-AGT-06 | F1–F6 | Restrict Codex to source evidence, geometry, and catalog operations. Deny HA data and tools, including live bindings and profiles. | Deny canaries for inventory, the binding database, credentials, and HA network endpoints, including under prompt injection. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-06"></a>AC-06 | A wall edit requested in chat | Process it through the agent | Show a typed diff, affected dependencies, and evidence. The published revision remains available. |
| <a name="ac-10"></a>AC-10 | Codex or document egress disabled | Start a document turn | Send no private sources. Offer the manual local path. |
| <a name="ac-20"></a>AC-20 | A job exceeding its budget | A limit is reached | Pause at a checkpoint and require confirmation of a new budget. |
| <a name="ac-27"></a>AC-27 | Compatible App Server and an authorized device code flow | Complete official login | Verify the account without exposing credentials in the UI or logs or granting consent to document egress. |
| <a name="ac-28"></a>AC-28 | An active turn with a draft and an MCP response | Close and reopen the UI or lose the runtime | Retain jobs and drafts, reconcile uncertain results, and require an explicit retry of the turn. |
| <a name="ac-30"></a>AC-30 | A repeated operation key or an expired grant | Submit the batch | The same intent digest is idempotent, a different digest conflicts, and revoked or expired grants deny the operation. |
| <a name="ac-39"></a>AC-39 | A revoked runtime session with prior history | Start another task | Show expired permissions, require authentication again, and explain retention of already transferred data. |

## Related acceptance scenarios

[AC-09](security-and-privacy.md#ac-09), [AC-17](security-and-privacy.md#ac-17), [AC-29](security-and-privacy.md#ac-29), [AC-31](security-and-privacy.md#ac-31), [AC-52](security-and-privacy.md#ac-52).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
