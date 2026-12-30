# Architecture decision records

An architecture decision record (ADR) explains a specific decision, the problem it addresses, and what follows from it. The [area specifications](../../specs/README.md) describe the behavior Habitat must deliver and its acceptance scenarios. Link a decision to its specification rather than repeating the contract.

These records carry decisions and proposals from the 0.3.0-draft.
**Selected in the source draft** records a choice made in that draft.
**Proposed** awaits the relevant maintainer decision or evidence.
**Deferred** belongs to a later phase. These statuses do not certify
implementation or runtime verification. Keep the ID when clarifying a
record. If a reviewed decision is replaced, add a new ADR and link both
records. Use the [ADR template](_template.md) for a new decision.

| ID | Decision | Status | Primary specification |
|---|---|---|---|
| [ADR-001](001-native-home-assistant-api.md) | Native Home Assistant API | Selected in the source draft; evidence pending | [Home Assistant integration](../../specs/home-assistant-integration.md) |
| [ADR-002](002-metric-semantic-model.md) | Metric semantic model | Proposed | [Single home and architectural model](../../specs/architecture-model.md) |
| [ADR-003](003-codex-app-server-runtime.md) | Codex App Server runtime | Proposed; partial host proof, target qualification pending | [Codex agent contract](../../specs/agent-contract.md) |
| [ADR-004](004-local-durable-persistence.md) | Local durable persistence | Proposed | [HTTP API, jobs, and revisions](../../specs/api-and-jobs.md) |
| [ADR-005](005-web-and-deployment-stack.md) | Web and deployment stack | Proposed | [Editor and viewer](../../specs/editor-and-viewer.md) |
| [ADR-006](006-local-first-data-isolation.md) | Local data and execution isolation | Proposed | [Security and privacy](../../specs/security-and-privacy.md) |
| [ADR-007](007-observation-before-actuation.md) | Observe before introducing device actions | Proposed | [Home Assistant integration](../../specs/home-assistant-integration.md) |
| [ADR-008](008-visual-versus-metric-evidence.md) | Visual and metric evidence | Proposed | [Evidence ingestion and photo reconciliation](../../specs/evidence-ingestion.md) |
| [ADR-009](009-asset-and-parser-licensing.md) | Parser and asset licensing | Proposed; licensing review and proof of concept pending | [Repository automation](../../specs/repository-automation.md) |
| [ADR-010](010-home-assistant-contract-and-auth.md) | Home Assistant contract and authentication | Proposed; deployed evidence pending | [Home Assistant integration](../../specs/home-assistant-integration.md) |
| [ADR-011](011-geometry-and-roof-stack.md) | Geometry and roof model stack | Proposed; limited fixture spike, stack choice pending | [Geometry reconstruction and compiler](../../specs/geometry-compiler.md) |
| [ADR-012](012-deployment-identity-and-rbac.md) | Deployment identity and authorization | Proposed; platform verification pending | [Security and privacy](../../specs/security-and-privacy.md) |
| [ADR-013](013-remote-worker-and-mobile-capture.md) | Remote worker and mobile capture | Partially superseded by ADR-027; mobile capture and other remote workers deferred to F7+ | [Evidence ingestion and photo reconciliation](../../specs/evidence-ingestion.md) |
| [ADR-014](014-one-home-per-installation.md) | One home per installation | Proposed | [Single home and architectural model](../../specs/architecture-model.md) |
| [ADR-015](015-separate-live-projection.md) | Separate live projection from geometry | Proposed | [Home Assistant integration](../../specs/home-assistant-integration.md) |
| [ADR-016](016-isolated-simulation.md) | Isolated simulation | Proposed | [Home Assistant integration](../../specs/home-assistant-integration.md) |
| [ADR-017](017-spatial-export-and-presence.md) | Spatial export and optional presence | Proposed | [Spatial export and future presence](../../specs/spatial-export.md) |
| [ADR-018](018-app-server-transport-and-isolation.md) | App Server transport and isolation | Proposed; F0 isolation gate pending | [Codex agent contract](../../specs/agent-contract.md) |
| [ADR-019](019-progressive-construction.md) | Progressive construction and review | Proposed | [Product journey](../../specs/product-journey.md) |
| [ADR-020](020-fixed-geometry-compiler.md) | Fixed geometry compiler | Proposed | [Geometry reconstruction and compiler](../../specs/geometry-compiler.md) |
| [ADR-021](021-local-3d-asset-catalog.md) | Local 3D asset catalog | Selected in the source draft | [Reusable 3D asset catalog](../../specs/asset-catalog.md) |
| [ADR-022](022-pinned-asset-revisions.md) | Pinned asset revisions | Proposed | [Reusable 3D asset catalog](../../specs/asset-catalog.md) |
| [ADR-023](023-architectural-agent-only.md) | Architectural agent only | Selected in the source draft | [Codex agent contract](../../specs/agent-contract.md) |
| [ADR-024](024-home-assistant-websocket-subscriptions.md) | Home Assistant WebSocket subscriptions | Proposed; proof of concept pending | [Home Assistant integration](../../specs/home-assistant-integration.md) |
| [ADR-025](025-private-portable-asset-packages.md) | Private portable asset packages | Proposed | [Reusable 3D asset catalog](../../specs/asset-catalog.md) |
| [ADR-026](026-supervisor-admin-token-isolation.md) | Supervisor administrator token isolation | Proposed; F0 and F5 isolation evidence pending | [Security and privacy](../../specs/security-and-privacy.md) |
| [ADR-027](027-independent-agent-worker.md) | Independent Agent Worker | Selected for F0 design; implementation and qualification pending | [Codex agent contract](../../specs/agent-contract.md) |
| [ADR-028](028-capability-closed-agent-worker.md) | Capability-closed Agent Worker proposal | Proposed; maintainer approval required before changing F0 criteria | [Codex agent contract](../../specs/agent-contract.md) |
