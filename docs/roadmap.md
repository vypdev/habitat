# Release roadmap and review gates

These phases are proposed. Use the [area specifications](../specs/README.md) for contracts and the [verification plan](verification.md) for evidence required before release.

## Release increments

| Phase and target version | Scope | Exit evidence |
|---|---|---|
| F0 / Discovery | App Server stdio POC, official login, isolation on HAOS and Compose on AMD64 and ARM64, two-floor fixture, licensing, internal MCP contract | Verified POC with scoped tools and denial of access to HA and secrets. |
| F1 / 0.1 | App and Compose, single-home setup, Codex login and status, threads, permissions, process supervisor, chat, jobs | Clean install, authentication, process restart, thread recovery, cancellation, and a basic manual editor. |
| F2 / 0.2 | PDF and image sources, extraction, evidence, selection, calibration, consented crops, clarification | Analyze a multipage PDF and images, reject unauthorized sources, and retain citations and checkpoints. |
| F3 / 0.3 | Construct, topology, editor, GLB, floor views, review, export and restore, minimum asset and instance contract | Four-floor synthetic home, private M15 fixture, validated GLB, and unique instances of one repeated asset type. |
| F4 / 0.4 | Local 3D catalog, import and modeling from photos, search and reuse, revisions and variants, batch placement, refinement | Demonstrate repeated lamps, TVs, or sofas, independent instances, selective upgrade, and preserved IDs and dimensions. |
| F5 / 0.5 | Native HA Core client, subscription, manual bindings per instance slot, profiles, live view, simulation | Disposable HA without Gateway or running Codex. Validate deltas, reconnect, stale and unknown states, and zero physical writes. |
| F6 / 0.6 | Spatial export, portable asset import and export, optional HA dashboard card with separate review | Export without private home data, reimport with ID mapping, no external MCP endpoint. |
| F7+ | IFC, DXF and RoomPlan, remote worker, advanced rendering, optional explicit human actions, independent BLE presence | Separate ADR, security review, and evidence appropriate to each feature. |

F1–F3 are the initial construction MVP. F1–F4 support a full acquisition, catalog, and refinement demo. Import photographs as sources in F2. Schedule advanced visual reconstruction later. Set release dates after checking hardware, licensing, and acceptance evidence.

## Implementation sequence

| Epic | Scope/deliverable | Depends on | Phase |
| --- | --- | --- | --- |
| H0 | ADRs, authorized repo setup, synthetic fixture, POC App Server/sandbox HAOS, wheel/licencias | SDD revision | F0 |
| H1 | Core domain single-home, schema, identity, setup and auth, SQLite | H0 | F1 |
| H2 | Lifecycle App Server, official auth, supervisor, JSON-RPC and fake | H0, H1 | F1 |
| H3 | Durable queue, grant broker, replay ledger and API/SSE | H1, H2 | F1 |
| H4 | UI chat, status, cancel and recovery, App/Compose smoke | H1–H3 | F1 |
| H5 | PDF/photos, upload, extraction, evidence, calibration and consent | H1–H4 | F2 |
| H6 | Geometric model, transforms, junctions/portales, anchors, stairs and minimum contract asset/instance | H5 | F3 |
| H7 | Editor 2D and MCP construct common, diff, CAS, preview and GLB compiler | H3,H6 | F3 |
| H8 | Revisions/publication, backup/restore and golden private M15 | H6,H7 | F3 |
| H9 | Local 3D catalog, recipes, safe import, versions, search and thumbnails; array with instances, variants, batch, GC, photo | H6–H8 | F4 |
| H10 | Native HA Client WebSocket/REST, isolated credentials, records, manual binding and standardization of perfiles/clip | H8,H9 | F5 |
| H11 | Live Viewer, Insulated Simulation, Visual Events and Performance | H10 | F5 |
| H12 | SpatialSnapshot, import/export optional catalog holder and HA card (without external MCP) | H6,H9,H11 | F6 |
| H13 | Metric capture/IFC/CADremote worker, advanced renderer | H9ADR | F7+ |
| H14 | BLE presence as an independent consumer and opt-in | H12, consented data, ADR | F7+ |
| H15 | Explicit human HA actions, local policy, audit and security review | H11, ADR/gates | F7+ |

Each epic is divided into small changes: spec/contract + failing tests → domain → use case → adaptor → Ui → docs. A PR doesn't mix Refactor Gateway with Habitat. First demo F1: clean installation → single home → login → chat → reconnection. F2/F3: synthetic two-floor plan → modelo/overlay reproducible → four levels and private case M15. F4: model lamp from image, reuse four times on several floors and refine only one; F5: live twin without Codex, manually link two lamps and observe independent states. F6: export the asset without housing. Do not wait for the full product to prove value.

### Project risks

| Risk | Probability / approximate impact | Response |
| --- | --- | --- |
| App Server or incompatible isolation HAOS/ARM64 | High / High | Real POC, pin version, fail-closed and manual mode; no bypass |
| Auth/entitlement/protocolo Codex changes | Medium/high | Versed contract, smoke, visible errors; no silent alternative provider |
| Diversity of PDF symbolology and scans | High / High | vector-first, manual fallback, heterogeneous goldens |
| Misinference of variante/reflejo | High / High | mandatory selection due to ambiguity, evidence and overlay |
| Insufficient photos for metrics | High / High | visual separation of metrics, calibrated captures and revision |
| Native Dependencies ARM64/licencia | Medium/high | POC multiarch and license review before fixing |
| cost/latencia of inference | Medium/high | local extraction, cuts, cuotas/timeoutevaluation |
| Load to HA host | Medium/high | limited worker, optional homelab, degraded mode |
| HA Core command drift and permissions | Average / average | matrix per version, WS snapshot/deltas, contract fixtures, degraded/no bypass |
| Statement of credential admin supervisor | Medium/high | canaries env/FS/network, no HA agent, fail-closed, RBAC backend and alternative dedicated user |
| Confound similar assets, duplicate or change all by mistake | Medium/high | human review, immutable pin, selected migration, CAS and counting |
| Excessive catalog, low quality meshes or licenses | Medium/high | re-use, LODs, bangs and evidence, cuotas/dedup/GC and license |
| Domestic documentation leak | Medium/high | local-first, ACL/egress, sandbox, scopes per turn |
| Too ambitious model | High / High | F1–F3 vertical and minimum scheme, IFC/BLE Out. |
| 3D Edition UX Problems | Average / average | 2D editor as truth, 3D preview, keyboard/mobile |
| Mix states simulados/reales | Medium/high | separate ports and sessions, mocks, zero spells F1–F6 |
| Insufficient BLE accuracy | High / medium | semantic export today; optional monitoring and future evaluation |
| Licencias/privacidad of draft benchmarks | Medium/high | own design, no code/private assets; verify unit license |

## Decisions that require approval or evidence

| Gate | Decision or evidence required |
|---|---|
| F0 | Decide the license after reviewing dependencies and assets. MIT is a candidate. Select reference hardware, Python, the PDF parser, exact Codex distribution and protocol, eligible authentication, deployment isolation, Ingress identity, MCP grants, and cost and egress limits. If App Server isolation cannot be verified on a target, disable it there and revisit the deployment ADR. A separately isolated worker is a later option. |
| F2 | Approve document selection, calibration rules, and consent behavior. |
| F3 | Validate topology and reproducible compilation and agree on the minimum asset and instance schema. |
| F4 | Approve the photo and catalog dataset, declarative formats, pivot and anchor conventions, slots, limits, and licensing. |
| F5 | Verify the HA Core compatibility matrix, schemas, permissions, subscription and reconnection behavior, and isolation of the Supervisor administrator credential. |
| F6 | Validate the spatial export and sanitization of portable asset packages. |
| F7+ | Review consented BLE evidence and privacy, human-action authorization and physical risks, and the CAD and mobile capture contracts. |

Exact Codex billing, IFC, photorealism, BLE presence, a distributed scheduler, native mobile apps, a marketplace, and a reusable network client are follow-up decisions. Runtime protocol, authentication, and isolation remain F0 gates.
