# Product journey

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-product-journey
- Owners: Habitat maintainers (proposed)
- Scope: Onboarding, modeling, review, publishing, and optional live use.
- Required review gates: Product and UX
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Single home and architectural model](architecture-model.md), [Editor and viewer](editor-and-viewer.md), [Codex agent contract](agent-contract.md), [Reusable 3D asset catalog](asset-catalog.md), [Home Assistant integration](home-assistant-integration.md).

Related decisions: [ADR-019](../docs/adr/019-progressive-construction.md).


## Executive summary

Habitat is a single-home, local-first, agent-first application. Each installation represents one residence and runs either as a Home Assistant OS/Supervisor app or as a standalone container. The owner starts with an empty home and builds it through conversations with Codex, providing floor plans, photographs, measurements, and corrections. The architectural state and source material persist independently of the conversation and agent process. Separate installations represent separate homes. A home can span multiple floors, outdoor areas, and outbuildings.

The initial AI runtime is Codex App Server, a managed process that Habitat calls through its documented protocol. Codex owns conversation and planning. Habitat owns the architectural domain, jobs, permissions, scoped MCP tools, validation, and published revisions. The agent uses one runtime and one tool loop. Model inference runs on OpenAI infrastructure even when App Server and source files are local. Habitat must verify authentication, eligibility, and account limits.

The primary deliverable is a semantic, metric digital twin with stable identifiers, explicit transforms, supporting evidence, confidence, revision history, and reproducible exports. The canonical model produces 2D views, GLB meshes, spatial navigation data, and, in a later phase, inputs for a separate presence engine. Geometry, rendering, Home Assistant bindings, behavior profiles, and observations have separate responsibilities. Home Assistant owns automation logic.

```text
Install → connect Codex → add plans or photos → build and review each floor
→ arrange and refine each room → publish a revision → optionally connect live state
```

The owner can continue refining the model after publication. They can create reusable assets, place independent instances, and later bind each instance to Home Assistant entities in the application. The editor, catalog, and viewer work without Home Assistant. Published geometry and native Home Assistant synchronization work with Codex stopped.

The proposed architecture uses FastAPI, Lit, SQLite, durable jobs, ports and adapters, auditing, and separate authenticated boundaries for Ingress and the internal MCP server. Developers may use Codex to build Habitat. The in-product Codex runtime works only with consented evidence, geometry, reusable assets, and instances. It cannot change Habitat source code or Git, or access the Home Assistant inventory, entity IDs, states, registries, bindings, profiles, credentials, or services.

### Changes from version 0.2 to 0.3

| Area | Superseded in 0.2 | Proposed contract in 0.3 |
|---|---|---|
| Home automation integration | MCP Gateway and polling | Direct connection to HA Core with a native WebSocket subscription and targeted REST requests. Gateway is outside the design. |
| Agent scope | Possible binding suggestions and external MCP | Codex models architecture and objects only. It has no access to HA inventory, states, bindings, or services. |
| Catalog | Assets as an extension of Arrange | A local 3D asset catalog. Define one asset, then place any number of instances with independent IDs and poses. |
| Authoring | Edit objects | Model and review an asset, place or duplicate instances, confirm placement, then bind manually in the application. |
| Revisions | Stable object IDs | Immutable definitions and versions, a pinned revision per instance, and explicit migration of selected instances. |
| States | Poll every 10 seconds | Native initial snapshot and deltas. Connection status and freshness are separate. |
| Actions | Future Approval Gateway | A later, explicit human action path governed by a UI/backend policy and an allowlist. |
| Interoperability | External spatial MCP in F6 | Geometry and asset export, with an optional dashboard card. No external MCP server. |

Version 0.3 retains one home per installation, Codex App Server as the only initial runtime, evidence-based modeling, Clean Architecture, a semantic metric model, and explicit revisions. The local asset library is independent of home automation and does not provide a remote marketplace or execute arbitrary scripts.

### Normative language

- **MUST** and **MUST NOT** identify requirements for the stated scope or phase.
- **SHOULD** identifies a recommendation. Record the reason for a deviation.
- **MAY** identifies an optional extension.
- Metrics are proposed acceptance criteria. [Release increments](../docs/roadmap.md#release-increments) defines F1–F6 and groups later work under F7+. There is no implemented Habitat baseline.

## Problem

Habitat is a greenfield project. No existing product flow or implementation is available to audit. Retrospective classification is therefore inapplicable. The evidence below establishes the rationale for the proposed design.

A floor plan records design intent. A photograph captures visible conditions, with depth and scale unresolved unless independently calibrated. Home Assistant registries and state describe logical devices, areas, and entities. Habitat connects these records while preserving their different authority and provenance.

The owner needs to know which room an entity belongs to, which dimensions were used to model a floor, which lights are on, and how an office might look with different furniture. Habitat needs an explicit record of an object’s type, position, appearance, and entity binding. State changes can update that object through deterministic rules. Repeated fixtures can reuse one design.

## Actors, surfaces, and terminology

| Actor | Liability/surface |
| --- | --- |
| Propietario/administrador | single home; configures installation, Codex, HA connection, consent, permissions, backups and publication |
| Editor | provides data, corrects geometry, resolves pending and requests publication |
| Viewer | consultation published revisions and states allowed |
| Codex embedded | persistent session interpreting, asking, proposing and using limited architectural tools |
| Catalogador/editor | creates, validates and versions 3D models; place instances and manually confirm authorized bindings |
| Home Assistant Core | inventory source, records, statements and services; apply your own permissions |
| Habitat HA Adapter | maintains connection, normalizes events and executes only permitted human actions at a later stage; inaccessible to Codex |
| Geometric worker | processes authorized artifacts; does not know HA or LLM credentials |
| Supervisory App Server | manage process, lifecycle, protocol, authentication, events, thread mapping |
| OpenAI Provider | Inference according to authentication and consent; is not an authoritative warehouse of geometry |
| System Operator | maintain resources, storage, updates, health and networks |

**Terminology.** A **home** is the single persistent model in one installation. It can contain several building volumes, floors, and outdoor areas. A **floor** is an architectural level with a Z elevation. An **HA area** is an administrative grouping and may not correspond to a room. A **revision** is an immutable model snapshot. An **observation** is time-bound HA state. A **source** is an immutable file or capture. **Evidence** locates material within that source. A **claim** records a geometric or semantic value with provenance. A **hypothesis** awaits confirmation. A **proposal** is a set of validatable operations. **Publication** explicitly adopts a revision. The **manifest** inventories assets and derived geometry. Codex **threads** and **turns** are conversation and request records, independent of jobs and revisions. **As-designed** denotes original design intent. **As-observed** records current evidence. **As-built** does not imply professional certification.

An `AssetDefinition` identifies a reusable design. An `AssetRevision` is an immutable version of geometry, materials, and slots. An `ObjectInstance` is a physical object with an ID, pinned asset revision, and independent pose. A **slot** is a semantic visual channel. A **binding** is a manually configured association between an instance slot and an HA entity. A **profile** defines a versioned visual interpretation of that entity’s state. A **portal** is a traversable topological connection between spaces.

## Goals, non-goals, and fixed invariants

### Goals

1. **[R-HOM-01](architecture-model.md#r-hom-01).** Initialize one home per installation with a stable ID, explicit reset or import, and support for multiple authorized users and conversations.
2. **[R-ING-01](evidence-ingestion.md#r-ing-01).** Import vector and scanned PDFs, PNG and JPEG, manual measurements, and textual descriptions. Retain originals, digests, pages, orientation, and provenance. Defer CAD and IFC to extensions.
3. **[R-GEO-01](geometry-compiler.md#r-geo-01).** Interpret floor plans and sections in a consistent metric system. Distinguish documented measurements, observations, and estimates.
4. **[R-GEO-02](geometry-compiler.md#r-geo-02).** Reconstruct interiors, the multilevel building envelope, traversable topology, and semantics. Support incremental edits and previews.
5. **[R-AGT-01](agent-contract.md#r-agt-01).** Integrate Codex App Server as the only initial runtime, with durable threads and turns, authentication, cancellation, recovery, and internal MCP tools.
6. **[R-VIS-01](editor-and-viewer.md#r-vis-01).** Provide an interactive 2D and 3D viewer with floor selection, section cuts, exploded and lightweight views, and export of GLB plus its semantic descriptor.
7. **[R-PHT-01](evidence-ingestion.md#r-pht-01).** Accept photographs from initial acquisition onward. Use them to refine materials, objects, and discrepancies. Keep confirmed dimensions until a user reviews a proposed revision.
8. **[R-HA-01](home-assistant-integration.md#r-ha-01).** Connect the backend directly to HA Core with a native subscription and verified compatibility. Bind entities manually and interpret observations through declarative profiles.
9. **[R-CAT-01](asset-catalog.md#r-cat-01).** Maintain a local 3D catalog with versioned definitions. Create assets from photographs and measurements, the editor, or safe import. Reuse geometry across any number of instances.
10. **[R-PER-01](api-and-jobs.md#r-per-01).** Persist sources, evidence, models, bindings, revisions, jobs, conversations, and audit records with backups independent of Codex history.
11. **[R-SEC-01](security-and-privacy.md#r-sec-01).** Store data locally by default. Apply effective isolation, least privilege, secret redaction, and a denial of arbitrary execution.
12. **[R-SPA-01](spatial-export.md#r-spa-01).** Export spatial data and support navigation through portals and stairs, with sensor anchors to support a future BLE extension.
13. **[R-LIVE-01](home-assistant-integration.md#r-live-01).** Keep real and simulated observations separate, with explicit provenance for interpolated and computed values. Simulation has no HA write path.
14. **[R-UX-01](#r-ux-01).** Support conversational construction and refinement, review by floor and room, and a workflow that requires neither CAD expertise nor JSON editing.

### Initial non-goals

Initial exclusions include multi-home installations and project selectors, multitenant SaaS, multiple model providers, agents that modify product code, arbitrary shell, structural calculations or certification, full professional BIM, built-in BLE positioning, a Gateway dependency, external MCP servers, agent access to HA, automatic bindings, autonomous home automation control, public marketplaces or cross-home sync, undocumented routes, cloud telemetry, automatic photorealism, certified thermal, RF or solar calculations, DWG without compatible licensing, and access to private HA files or configuration. The editor and viewer work offline without Codex authentication. The agent requires connectivity and a supported account.

### Fixed product and safety invariants

- The semantic model is authoritative. Meshes, renders, and dashboards are derived artifacts. Codex threads and Blender files never own architectural state.
- Persist exactly one `home_id` per installation. Setup is idempotent and restore is atomic.
- Use metric dimensions with explicit precision, provenance, and consistency across 2D, 3D, and source plans. Unknown and zero have separate meanings.
- Preserve the distinction between an inference and a confirmation. Uncalibrated photographs cannot establish dimensions. Symmetry and orthogonality require evidence.
- Preserve identifiers for walls, openings, rooms, devices, and slots across compatible corrections. Openings belong to walls. Derive junctions and portals from topology.
- Publish revisions explicitly, atomically, and immutably. Proposals edit drafts with CAS.
- Codex and the UI share validated architectural use cases. The agent cannot edit the database, source code, scripts, or GLB files directly.
- HA states are temporary observations. Bindings and profiles are separate records. Only authorized application use cases and users can read state or bind entities. Codex receives no HA inventory, history, entity IDs, services, bindings, tokens, or endpoints. A physical action requires a fresh observation before Habitat presents it as observed.
- An asset can have N instances with independent IDs, floors, rooms, and transforms. The asset has no household pose, HA entity, or live state. Instances pin immutable asset revisions and upgrades require explicit selection and review. Duplication does not copy bindings. Deletion, movement, and recompilation cannot silently reassign them.
- The in-product agent has no HA credentials, product source access, or nonconsented sources. The host enforces tools and sandbox restrictions.
- Simulation cannot execute HA actions. Future positioning is opt-in. Position confidence alone does not authorize actions.

## Onboarding and building a home

A new installation starts with no home model. The proposed stages are Setup, Construct, Review, Arrange, Publish, and optionally Connect and Live. The owner can proceed with manual editing whenever Codex is unavailable. Home Assistant synchronization is independent of model authoring.

1. Install the Supervisor app or Compose distribution and open Habitat. Set up a single home idempotently with a name, storage settings, and optional units and floor count. An unknown floor count is valid. Setup does not require a postal address.
2. Connect Codex in the agent settings. Use the official device code or another supported flow, then verify the account, model access, consent for remote inference, and limits. Verify the sandbox and MCP tools before enabling Build. Manual editing and viewing remain available offline.
3. Home Assistant is optional. From F5, the backend can connect directly to HA Core. A backup may replace the configured home only after confirmation.
4. Start “Build my home.” Add PDFs, floor plans, photographs, or descriptions with dimensions. Files can be added in any turn and remain durable sources. Select exactly which extracts may be sent to OpenAI.
5. Codex uses tools to classify pages, identify variants and floors, and propose scale and geometry. If no plan is available, use photographs and measurements and ask for scale. Display an unscaled schematic when metric evidence is missing.
6. **Construct.** Generate and review an unfurnished draft per floor. Align floors vertically, validate walls, openings, and stairs, and overlay the source plan. The user approves each floor before furnishing. Missing essential scale blocks metric publication. Progress persists when the browser closes.
7. **Arrange and refine.** Add room photographs, finishes, and approximate objects with evidence for materials, pose, and scale. The agent proposes reusing an existing asset or preparing a new catalog design with a standalone preview. The user confirms the design and number of instances, then places or duplicates them with independent poses. Missing poses remain pending placement. Structural edits reopen affected reviews. A basic revision can be published before furnishing is complete.
8. Validate assets, instances, and geometry. The user publishes the revision and the compiler produces 2D and GLB artifacts with a manifest independent of HA state. The viewer opens in orbit mode with an active floor and optional section cut.
9. Continue the conversation with corrections such as “Move the sofa,” “The wall measures 3.42 m,” or “Here’s a new photo of the kitchen.” Inspect the diff and preview before accepting or rejecting a revision. A new thread keeps the current model. Apply changes incrementally.
10. **Connect and Live (F5).** The native backend adapter discovers authorized floors, areas, registries, and states. The user manually selects an entity per instance slot with deterministic filters by domain, area, or device. Update the live projection from observations, show offline quality, and keep simulation isolated from writes. F6 offers spatial export for the UI and export tools.

```mermaid
flowchart TD
  SET["Set up one home"] --> LOGIN["Configure Codex and grant consent"]
  LOGIN --> CHAT["Home conversation"]
  CHAT --> DOC["Attachments and measurements"]
  DOC --> IDX["Local sources and evidence"]
  IDX --> AG["Codex App Server"]
  AG --> TOOL["Internal MCP use cases"]
  TOOL --> DRAFT["Construct one floor"]
  DRAFT --> REVIEW{"Review"}
  REVIEW -->|Correct| CHAT
  REVIEW -->|Approve| ARR["Arrange one room"]
  ARR --> CAT["Find or model an asset"]
  CAT --> PLACE["Place and review instances"]
  PLACE --> VALID["Validate geometry and assets"]
  VALID --> REV["Publish a revision explicitly"]
  REV --> UI["2D and GLB viewer"]
  UI --> CHAT
  REV --> CON["Connect with bindings and profiles"]
  HA["Native HA Core API"] --> CON
  CON --> LIVE["Live and simulation views"]
  REV --> EXPORT["Spatial and catalog exports in F6"]
```

The owner sets up a home, supplies evidence, and reviews the floor draft. They can return to the conversation to correct it or approve it and arrange rooms. Publication unlocks the viewer and exports. The optional HA connection supplies live observations through manual bindings and profiles.

Without Codex, manual editing and export continue. AI is not required to visualize an already published model, place existing assets, or link or synchronize entities. The user decides to exit sources and can revoke it. A single photo does not force the agent to invent size, and there is no need to upload a PDF of hundreds of pages to the model.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-ux-01"></a>R-UX-01 | F1–F4 | Support conversational onboarding for one home, shared editing, and review by floor and room. | UI closure preserves jobs. CAS and review stay available. |

## Related acceptance scenarios

[AC-24](deployment-and-operations.md#ac-24), [AC-26](architecture-model.md#ac-26), [AC-36](editor-and-viewer.md#ac-36), [AC-40](asset-catalog.md#ac-40), [AC-54](home-assistant-integration.md#ac-54).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
