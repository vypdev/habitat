# System architecture

Shared architecture for the [area specifications](../specs/README.md). The repository layout below includes planned product paths. See the [decision log](adr/README.md) for the rationale behind boundary choices.

## Container diagram

```mermaid
flowchart LR
  USER["Home Assistant user or browser"] --> IN["Ingress or authenticated proxy"]
  IN --> UI["Lit, Three.js, and API client"]
  UI --> API["FastAPI presentation"]
  API --> APP["Application use cases for one home"]
  APP --> DOMAIN["Domain and policy"]
  APP --> DB[("SQLite WAL")]
  APP --> FILE[("Artifact store")]
  APP --> CAT["Catalog and instances"]
  APP --> QUEUE["Durable queue"]
  QUEUE --> SUP["Process supervisor and leases"]
  SUP -->|JSON-RPC over stdio| CODEX["Codex App Server"]
  CODEX -->|Authorized inference| CLOUD["OpenAI"]
  CODEX -->|Scoped local MCP| BROKER["Architectural tool broker"]
  BROKER --> MODEL["Architecture and catalog use cases"]
  MODEL --> DOMAIN
  APP --> GEO["Isolated document workers and compiler"]
  API --> MAP["Manual binding and visual projection"]
  MAP --> AD["Native backend HA adapter"]
  AD <-->|WebSocket and limited REST| HA["Home Assistant Core"]
  MAP --> UI
```

Ingress or an authenticated proxy serves the UI and API. Application use cases own domain operations, persistence, the durable queue, and isolated workers. App Server reaches architectural and catalog use cases through the scoped MCP broker. Only the backend Home Assistant adapter connects to HA Core. UI bindings and projection consume that connection independently of the agent.

The backend keeps catalog and geometry independent of HA observations. Codex App Server is a managed child process, with private stdio, identity and isolated directories; does not listen in a port accessible from navegador/HA. The internal MCP only exposes cases of architectural use and a projector of models without bindings/estados. The HA adaptation API and its credentials warehouse are out of that process, workspace and agent access. Only cases of authorized use of Ui invoke HA; There is no generic proxy path for WebSocket/REST from browser or agent. The separation should be tested with environment canaries, filesystem, network and IPC, including reading paths. The editor and catalog are maintained even if HA or Codex are disconnected. No Gateway or external MCP.

## Responsibilities and repository layout

```text
habitat/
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
      instances.py            # instances, poses and active/revision relationship
      topology.py             # graph and portals
      behavior.py             # profiles and simulation
      evidence.py             # provenance and confidence
      revisions.py            # model and rules of change
      jobs.py                 # state machine
      spatial_mapping.py      # link objects to HA
      policy.py               # identity, scope, capability
    application/
      ports.py                # contracts segregated by capacity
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

Dependence rule: domain → standard and pure types; application → domain + ports; infrastructure → ports + implementations; presentation → use cases; composition imports implementations for injection. Domain/application no matter FastAPI, SQLite, PyMuPDF, Blender, HTTPX, Docker or SDK/protocolo Codex. Policies reside in cases of uso/dominioNot just middleware. The UI does not have direct access to the AI provider or Home Assistant credentials. The module application/agent It doesn't matter application/bind, application/observe or infrastructure/home_assistant; MCP tool DTOs never include domestic data. Architectural and egress testing to prevent indirect paths.

## Ports

| Port | Conceptual operations | Invariants |
| --- | --- | --- |
| SourceStore | put_stream, get_by_id, list, delete_or_gc | capability per home/source, hash and size |
| DocumentExtractor | inspect, extract_page, render_crop, extract_vectors | limited input, explicit transformations |
| EvidenceRepository | add, query, resolve, mark_conflict | immutable fonts, localized quote |
| GeometryEngine | calibrate, extract_candidates, validate, compute_metrics | determinism, unit m, tolerances |
| SceneCompiler | compile(model, options), verify_manifest | do not infer semantic, semantically reproducible output |
| RevisionRepository | get, propose, validate, publish_cas, restore | CAS, transaction and lineage |
| JobQueue | enqueue, lease, heartbeat, checkpoint, finish, cancel | fencing token, retry tapered |
| AgentRuntimePort | start, initialize, account_status, login, thread_start/resume, turn_start/interrupt, events | runtime Codex, protocol set, no tool loop own |
| AgentSessionRepository | link_thread, record_turn, reconcile, ledger | Durable premises, identity/lease per turn |
| BehaviorProjection | normalize, project, simulate | deterministic, unknown explicit; no HA writes |
| SpatialExporter | build_snapshot, validate_graph | Review and documented transformations |
| ToolBroker | dispatch(tool, args, identity, job) | authorisation, limits, sanitization |
| AssetCatalogRepository | search, get_revision, propose_version, pin, retire, references | immutable versions, same geometry for multiple instances |
| InstanceRepository | place_batch, move, duplicate, replace, upgrade_selected, delete | Stable ID, independent poses, CAS, no HA access from agent |
| AssetCompiler | compile_asset(definition, approved_params), validate_preview | Validated GLB, fixed code, hash and slots/pivot |
| HomeAssistantRead | connect, read_registries, subscribe_entities, read_snapshot, disconnect | Native WS, effective permissions, no mutations, inaccessible to the agent |
| HumanHomeAssistantActions (F7+) | execute_confirmed_action, reconcile | explicit human, allowlist, idempotency, never accessible to the agent or simulation |
| AuditSink | append, query_scoped | append-only logic, writing and retention |
| CredentialStore | resolve, rotate, revoke | No secret goes through domain/presentation |

## Technology choices

| Layer | Proposed decision | Reason/alternative |
| --- | --- | --- |
| Backend | Python 3.12 as candidate, FastAPI, Pydatic for DTO, pure types domain | align with Gateway; fix version after wheel matrix ARM64/AMD64 |
| PDF | PyMuPDF/alternativa with compatible license, OCR Tesseract optional, OpenCV | removes vectors first; check license AGPL/comercial PyMuPDF before distributing |
| EXP | ezdxf (F7+), legal opt-in DWG converter | not assume free access to DWG |
| Geometry | Shapely/GEOS for 2D, NumPy; Robust triangulation, Trimesh for Mesh | verifiable topology, not generative triangulation; explicit tolerances |
| Compilation | glTF 2.0/GLB using validated exporter | interoperable viewer; Blender headless optional out of process and without executable plugins |
| BIM | IFC/IfcOpenShell optional F7+ | swap mapped, not promising roundtrip without loss |
| Ui | Lit + TS + Vite + Three.js; pnpm fixed | consistency with Gateway and WebGL viewer, parsing worker |
| Persistance | SQLite WAL, migrations; blocks of content-addressed file per home | MVP a node; Postgres/cola distrib. only where there is a demonstrated need |
| Agent | Codex App Server fixed by version, JSON-RPC stdio, local typed MCP | do not reintroduce tool loop; proven contract and own supervisor |
| Communication | Local REST versioned + SSE of jobs/live; Local internal MCP; HA WebSocket/REST from backend | HA contract by version, reconnection and snapshot; Codex events translated into domain events; Non-public internal MCP |
| Tests | pytest, Ruff, pyright/mypy, Vitest/Node, Playwright, glTF validator | golden geometry and contract tests |

Do not impose Blender as a dependency on each facility; an extrusion mesh generator is sufficient to paredes/forjados/openings. Blender can render previews and advanced exports in worker with explicit profile. Do not download third-party scripts or assets during processing.
