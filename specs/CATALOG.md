# Product capability specification catalog

> Generated from [`catalog.json`](./catalog.json). Do not edit this table by hand.
> Regenerate this view after metadata changes using verified repository specification tooling.

This catalog answers which product contract owns a capability and where its
implementation, verification, workflow, and user-documentation evidence lives.
An **As-built baseline** records verified current behavior; it does not hide known
debt or convert unknown historic intent into a design decision.

| Capability ID | Status | Scope | Primary SDD | Evidence |
|---|---|---|---|---|
| `habitat-product-journey` | Proposed | Onboarding, modeling, review, publishing, and optional live use. | [Product journey](./product-journey.md) | 2 paths · 2026-12-24 |
| `habitat-architecture-model` | Proposed | Home identity, metric coordinates, semantic entities, evidence, and revision records. | [Single home and architectural model](./architecture-model.md) | 2 paths · 2026-12-24 |
| `habitat-evidence-ingestion` | Proposed | Document intake, calibration, photographs, metric scans, and provenance. | [Evidence ingestion and photo reconciliation](./evidence-ingestion.md) | 2 paths · 2026-12-24 |
| `habitat-geometry-compiler` | Proposed | Floor topology, structure reconstruction, validation, and reproducible 2D and GLB artifacts. | [Geometry reconstruction and compiler](./geometry-compiler.md) | 2 paths · 2026-12-24 |
| `habitat-codex-runtime` | Proposed | App Server, authorized source access, typed tools, session lifecycle, and recovery. | [Codex agent contract](./agent-contract.md) | 2 paths · 2026-12-24 |
| `habitat-ha-native-observation` | Proposed | Native HA Core observation, manual bindings, behaviors, simulation, and later human actions. | [Home Assistant integration](./home-assistant-integration.md) | 2 paths · 2026-12-24 |
| `habitat-asset-catalog` | Proposed | Asset definitions, immutable revisions, independent instances, and portable exchange. | [Reusable 3D asset catalog](./asset-catalog.md) | 2 paths · 2026-12-24 |
| `habitat-spatial-export` | Proposed | Versioned navigable topology, obstacles, anchors, and the optional future presence interface. | [Spatial export and future presence](./spatial-export.md) | 2 paths · 2026-12-24 |
| `habitat-editor-and-viewer` | Proposed | Editing, publication review, navigation, visualization, and accessible fallbacks. | [Editor and viewer](./editor-and-viewer.md) | 2 paths · 2026-12-24 |
| `habitat-api-and-jobs` | Proposed | HTTP contracts, durable operations, publication, concurrency, and artifact consistency. | [HTTP API&#44; jobs&#44; and revisions](./api-and-jobs.md) | 2 paths · 2026-12-24 |
| `habitat-privacy-operations` | Proposed | Threats, roles, data consent, credential isolation, and worker confinement. | [Security and privacy](./security-and-privacy.md) | 2 paths · 2026-12-24 |
| `habitat-deployment-operations` | Proposed | Deployment targets, observability, operational budgets, failure recovery, and migrations. | [Deployment and operations](./deployment-and-operations.md) | 2 paths · 2026-12-24 |
| `habitat-repository-automation` | Proposed | Proposed CI, packaging qualifications, release workflow, and repository documentation. | [Repository automation](./repository-automation.md) | 2 paths · 2026-12-24 |

## Evidence map

### `habitat-product-journey` — Product journey

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/product-journey.md`](./product-journey.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/roadmap.md`](../docs/roadmap.md)

### `habitat-architecture-model` — Single home and architectural model

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/architecture-model.md`](./architecture-model.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/architecture.md`](../docs/architecture.md)

### `habitat-evidence-ingestion` — Evidence ingestion and photo reconciliation

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/evidence-ingestion.md`](./evidence-ingestion.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/verification.md`](../docs/verification.md)

### `habitat-geometry-compiler` — Geometry reconstruction and compiler

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/geometry-compiler.md`](./geometry-compiler.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/verification.md`](../docs/verification.md)

### `habitat-codex-runtime` — Codex agent contract

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/agent-contract.md`](./agent-contract.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/018-app-server-transport-and-isolation.md`](../docs/adr/018-app-server-transport-and-isolation.md)

### `habitat-ha-native-observation` — Home Assistant integration

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/home-assistant-integration.md`](./home-assistant-integration.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/024-home-assistant-websocket-subscriptions.md`](../docs/adr/024-home-assistant-websocket-subscriptions.md)

### `habitat-asset-catalog` — Reusable 3D asset catalog

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/asset-catalog.md`](./asset-catalog.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/021-local-3d-asset-catalog.md`](../docs/adr/021-local-3d-asset-catalog.md)

### `habitat-spatial-export` — Spatial export and future presence

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/spatial-export.md`](./spatial-export.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/017-spatial-export-and-presence.md`](../docs/adr/017-spatial-export-and-presence.md)

### `habitat-editor-and-viewer` — Editor and viewer

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/editor-and-viewer.md`](./editor-and-viewer.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/verification.md`](../docs/verification.md)

### `habitat-api-and-jobs` — HTTP API&#44; jobs&#44; and revisions

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/api-and-jobs.md`](./api-and-jobs.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/004-local-durable-persistence.md`](../docs/adr/004-local-durable-persistence.md)

### `habitat-privacy-operations` — Security and privacy

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/security-and-privacy.md`](./security-and-privacy.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/006-local-first-data-isolation.md`](../docs/adr/006-local-first-data-isolation.md)

### `habitat-deployment-operations` — Deployment and operations

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/deployment-and-operations.md`](./deployment-and-operations.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/configuration.md`](../docs/configuration.md)

### `habitat-repository-automation` — Repository automation

- Owner: Habitat maintainers
- Last verified: 2026-12-24
- Specifications: [`specs/repository-automation.md`](./repository-automation.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`AGENTS.md`](../AGENTS.md)

## Maintenance contract

1. Read the relevant SDD before changing a catalogued capability.
2. Change the SDD, catalog evidence, tests, and user documentation together when
   behavior or an architecture boundary changes.
3. Use repository-relative paths in `catalog.json`; each path is validated and every
   top-level product SDD must have exactly one capability owner.
4. Validate specification structure, catalog ownership/evidence, and this generated
   view with tooling verified for the selected repository. Command declarations
   and structural validation are not proof that product tests have executed.
