# System architecture

Shared architecture for the [area specifications](../specs/README.md). The repository layout below includes planned product paths. See the [decision log](adr/README.md) for the rationale behind boundary choices.

## Container diagram

This is a proposed runtime flow. The [dependency rules](#dependency-rules)
below govern source imports independently of the direction of requests.

```mermaid
flowchart LR
  USER["Authorized operator or editor"] --> IN["Ingress or authenticated standalone entry point"]
  IN --> UI["Editor and viewer"]
  UI --> API["Habitat HTTP presentation"]
  API --> APP["Application use cases for one home"]
  APP --> DOMAIN["Semantic model and policies"]
  APP --> STORE["Persistence, artifacts, catalog, and durable jobs"]
  APP --> WORKER["Isolated ingestion and compilation workers"]
  APP --> BROKER["Core architectural MCP broker"]
  APP -->|Core-initiated private authenticated encrypted channel; typed RPC| WORKER_ENDPOINT
  subgraph Worker["Independent Agent Worker; isolated identity, storage and network"]
    WORKER_ENDPOINT["Worker channel endpoint"]
    SUP["App Server supervisor"] -->|Private JSON-RPC over stdio| CODEX["Codex App Server"]
    AUTH["Private official auth storage"] --> CODEX
  end
  CODEX -->|Explicit approved inference/auth egress| CLOUD["OpenAI"]
  CODEX -->|Scoped tool request over established worker channel| WORKER_ENDPOINT
  WORKER_ENDPOINT -->|Typed scoped RPC| BROKER
  BROKER -->|Validated use cases| DOMAIN
  BROKER --> DRAFT["Untrusted architectural and catalog proposal"]
  DRAFT -->|Human review and separate publication| DOMAIN
  API --> LIVE["Authorized manual binding and visual projection"]
  LIVE --> AD["Trusted HA Adapter; sole HA credential holder"]
  AD <-->|Native WebSocket and targeted REST| HA["Home Assistant Core"]
  APP -->|Bounded work package without HA authority| GEO["Geometry Worker"]
  LIVE -->|Local observations and profiles| UI
```

The UI uses Habitat's HTTP API. Core owns the semantic model, durable
conversation and job state, broker, grants, validation, and human publication.
Core initiates a private authenticated encrypted channel to the independent
Agent Worker. App Server and its private official authentication storage live
there; only minimum consented architectural DTOs and scoped grants cross the
channel. Agent output remains an untrusted proposal and publication is a
separate human-authorized Core operation. The bounded Geometry Worker has no
Home Assistant authority. The trusted HA Adapter is the only Habitat
component connected to Home Assistant. The live path operates with the Agent
Worker stopped, and modeling works without Home Assistant.

The [security specification](../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate)
defines the blocking isolation gate. On HAOS, the Supervisor app hosts Core
and the HA Adapter while the Agent Worker is on a separate Linux host or VM.
Standalone Compose uses distinct identities, private volumes, containers,
and networks. App Server runs with private stdio and official auth storage,
an allowlisted environment without `SUPERVISOR_TOKEN` or HA credentials,
restricted filesystem/process/network/IPC access, and no Docker socket.
These are requirements, not passing evidence. Broker authorization and DTO
validation apply even when source material contains prompt injection. The
browser has no provider credentials or generic HA proxy. See [ADR-027](adr/027-independent-agent-worker.md).

## Responsibilities and repository layout

```text
habitat/
  AGENTS.md
  README.md
  specs/                     # area SDDs and capability catalog
  docs/
    adr/                     # one record per architecture decision
    architecture.md
    configuration.md
    roadmap.md
    research.md
    verification.md
    consumer/                # planned user documentation
  src/habitat/
    domain/
      home.py                 # singleton and lifecycle
      geometry.py             # entities, units, invariants
      catalog.py              # definitions and versions, visual slots, variants
      instances.py            # instance identity, pose, and asset revision pin
      topology.py             # graph and portals
      behavior.py             # profiles and simulation
      evidence.py             # provenance and confidence
      revisions.py            # model state and change rules
      jobs.py                 # state machine
      spatial_mapping.py      # instance-slot binding contracts
      policy.py               # identity, scope, capability
    application/
      ports.py                # contracts grouped by capability
      ingest/
      reconstruct/
      agent/
      edit/
      catalog/
      bind/                  # separated from agent/
      publish/
      observe/
      export/
    infrastructure/
      persistence/
      artifact_store/
      queue/
      document/
      vision/
      geometry/
      compiler/
      codex/                  # supervisor, JSON-RPC, auth, MCP bridge
      home_assistant/         # client WS/REST, auth by deployment
      security/
    presentation/
      http/
      agent_mcp/              # scoped internal broker
      ingress/
      static/
    composition.py
    main.py
  frontend/
    src/
      models/
      ports/
      adapters/
      controllers/
      components/
      editor2d/
      viewer3d/
      asset_catalog/
      binding_editor/
      workers/
  apps/habitat/               # HA packaging, config and translations
  deploy/compose/
  scripts/
  tests/
    unit/
    contract/
    golden/
    integration/
    security/
    e2e/
    fixtures/synthetic/
```

## Dependency rules

| Layer | Allowed dependency direction |
|---|---|
| Domain | Pure types, policies, and invariants. Domain code MUST NOT depend on application, infrastructure, presentation, or composition. |
| Application | Domain types and application-owned ports. Application code MUST NOT import concrete adapters or infrastructure frameworks. |
| Infrastructure | Implements ports and maps provider, storage, and worker contracts. Dependencies point inward to the port and required domain types. |
| Presentation | Adapts HTTP, Ingress, MCP, and UI inputs to application use cases. Domain authorization and validation still run in application or domain policy. |
| Composition | Wires application use cases to concrete adapters and entry points. Other layers MUST NOT use composition as a service locator. |

Domain and application code MUST NOT import FastAPI, SQLite clients or
adapters, PyMuPDF, Blender, HTTPX, Docker APIs, or Codex SDK and protocol
implementations. The `application/agent` package MUST NOT import or depend
on `application/bind`, `application/observe`, or
`infrastructure/home_assistant`. Agent DTOs MUST NOT contain Home Assistant
identifiers, state, registry records, bindings, or behavioral profiles.
Enforce the dependency boundary through import checks and the runtime
boundary through [F0 isolation evidence](../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate).

## Ports

| Port | Conceptual operations | Invariants |
|---|---|---|
| SourceStore | put_stream, get_by_id, list, delete_or_gc | Authorize per home and source. Verify digest and size. |
| DocumentExtractor | inspect, extract_page, render_crop, extract_vectors | Bound input and record transforms explicitly. |
| EvidenceRepository | add, query, resolve, mark_conflict | Evidence sources are immutable. Citations identify a location within the source. |
| GeometryEngine | calibrate, extract_candidates, validate, compute_metrics | Deterministic operations, meters, and explicit tolerances. |
| SceneCompiler | compile(model, options), verify_manifest | Use the semantic snapshot as input. Produce reproducible artifacts. |
| RevisionRepository | get, propose, validate, publish_cas, restore | Transactional compare-and-swap and lineage. |
| JobQueue | enqueue, lease, heartbeat, checkpoint, finish, cancel | Leases, fencing tokens, and bounded retries. |
| AgentRuntimePort | start, initialize, account_status, login, thread_start/resume, turn_start/interrupt, events | Use Codex App Server and a pinned protocol. Habitat manages lifecycle and domain authorization. |
| AgentSessionRepository | link_thread, record_turn, reconcile, ledger | Durable local state and identity and lease per turn. |
| BehaviorProjection | normalize, project, simulate | Deterministic projection with explicit unknown state. No Home Assistant writes. |
| SpatialExporter | build_snapshot, validate_graph | Revision-specific export and documented transforms. |
| ToolBroker | dispatch(tool, args, identity, job) | Authorization, schema validation, quotas, sanitization, and audit. |
| AssetCatalogRepository | search, get_revision, propose_version, pin, retire, references | Immutable revisions and geometry reuse across instances. |
| InstanceRepository | place_batch, move, duplicate, replace, upgrade_selected, delete | Stable identities, independent poses, compare-and-swap, and no agent access to bindings. |
| AssetCompiler | compile_asset(definition, approved_params), validate_preview | Fixed compiler, validated GLB, artifact digest, and stable slots and pivot. |
| HomeAssistantRead | connect, read_registries, subscribe_entities, read_snapshot, disconnect | Native read operations, effective permissions, and no agent access. |
| HumanHomeAssistantActions (F7+) | execute_confirmed_action, reconcile | Separately approved human actions with allowlisting, authorization, idempotency, and reconciliation. The agent and simulation cannot reach this port. |
| AuditSink | append, query_scoped | Logically append-only, with redaction and retention. |
| CredentialStore | resolve, rotate, revoke | Keep secrets inside the trusted credential and adapter boundary. |

## Technology choices

These are candidates or design constraints from the source SDD. Version
selection, licensing, hardware support, and approval remain open where
specified in the [roadmap](roadmap.md#decisions-that-require-approval-or-evidence).

| Layer | Candidate or design constraint | Decision evidence |
|---|---|---|
| Backend | Python 3.11 or 3.12, FastAPI at the HTTP boundary, Pydantic for DTOs, pure domain types | Check wheels and runtime on AMD64 and ARM64 before pinning versions. |
| PDF | PyMuPDF or a license-compatible alternative, optional Tesseract OCR, OpenCV as a candidate | Extract embedded vectors first. Review PyMuPDF's licensing terms before deciding on distribution. |
| CAD | ezdxf in F7+, with an opt-in DWG converter only if licensed | Review formats and redistribution rights separately. |
| Geometry | Shapely/GEOS and NumPy for 2D operations, robust triangulation, and Trimesh for meshes | Qualify topology, tolerances, and the roof model with golden fixtures. |
| Compilation | glTF 2.0/GLB through a validated exporter and fixed procedural compilation | Headless Blender MAY run fixed, audited scripts in an isolated worker. Blender is optional. |
| BIM | IFC and IfcOpenShell as F7+ candidates | Define mapped exchange and document round-trip limitations. |
| UI | Lit, TypeScript, Vite, Three.js, and a pinned pnpm version | Verify WebGL and accessible 2D fallback across supported clients. |
| Persistence | SQLite WAL, ordered migrations, and content-addressed artifacts per home | Keep the initial design on one node. Revisit distributed storage only for a demonstrated need. |
| Agent | Codex App Server over JSON-RPC stdio and typed local MCP | Pin the runtime after F0 verification. Preserve lifecycle ownership and the official agent loop. |
| Communication | Versioned local REST and SSE, private MCP, native Home Assistant WebSocket and REST | Verify the upstream contract and recovery behavior at selected versions. |
| Verification | pytest, Ruff, pyright or mypy, Vitest/Node, Playwright, and a glTF validator as candidates | Select and verify tools before documenting commands. |

Procedural extrusion can produce the initial meshes for walls, slabs, and
openings. Processing MUST NOT fetch arbitrary third-party scripts or
resources. The fixed compiler MUST NOT execute code generated by the agent.
