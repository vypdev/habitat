# Product specifications

Habitat's area specifications are derived from the unified
*Habitat Software Design Document (SDD)*, version **0.3.0-draft**,
dated December 24, 2026. All 13 area specifications are drafts. Preserve
requirement and acceptance scenario identifiers and their single
authoritative definitions. Use [AGENTS.md](../AGENTS.md) for repository
rules and the [shared terminology](product-journey.md#actors-surfaces-and-terminology)
for technical terms and normative language.

| Area specification | Owns |
|---|---|
| [Product journey](product-journey.md) | Onboarding, modeling, review, publishing, and optional live use. |
| [Single home and architectural model](architecture-model.md) | Home identity, metric coordinates, semantic entities, evidence, and revision records. |
| [Evidence ingestion and photo reconciliation](evidence-ingestion.md) | Document intake, calibration, photographs, metric scans, and provenance. |
| [Geometry reconstruction and compiler](geometry-compiler.md) | Floor topology, structure reconstruction, validation, and reproducible 2D and GLB artifacts. |
| [Codex agent contract](agent-contract.md) | Independent Agent Worker, App Server, authorized source access, typed tools, pairing, session lifecycle, and recovery. |
| [Home Assistant integration](home-assistant-integration.md) | Native HA Core observation, manual bindings, behaviors, simulation, and later human actions. |
| [Reusable 3D asset catalog](asset-catalog.md) | Asset definitions, immutable revisions, independent instances, and portable exchange. |
| [Spatial export and future presence](spatial-export.md) | Versioned navigable topology, obstacles, anchors, and the optional future presence interface. |
| [Editor and viewer](editor-and-viewer.md) | Editing, publication review, navigation, visualization, and accessible fallbacks. |
| [HTTP API, jobs, and revisions](api-and-jobs.md) | HTTP contracts, durable operations, publication, concurrency, and artifact consistency. |
| [Security and privacy](security-and-privacy.md) | Threats, roles, data consent, credential isolation, and worker confinement. |
| [Deployment and operations](deployment-and-operations.md) | Deployment targets, observability, operational budgets, failure recovery, and migrations. |
| [Repository automation](repository-automation.md) | Proposed CI, packaging qualifications, release workflow, and repository documentation. |

## Supporting documents

- [System architecture](../docs/architecture.md) covers shared boundaries, ports, and the planned repository layout.
- [Configuration](../docs/configuration.md) owns settings and the reference configuration.
- [Roadmap and open gates](../docs/roadmap.md) owns release increments, epics, risks, and review prerequisites.
- [Verification and traceability](../docs/verification.md) links requirements to the acceptance scenarios maintained in each area.
- [Architecture decision records](../docs/adr/README.md) explain individual choices and their consequences.
- [Design evidence and references](../docs/research.md) records the source's precedents and citations.

## What to update

| Change | Update |
|---|---|
| Product behavior, contract, or acceptance scenario | Owning SDD and its links in the verification plan. |
| An architectural choice, including why it changed | An ADR. Link it from the affected specification and supersede the old ADR if applicable. |
| Phase order, dependency, or approval gate | Roadmap. |
| Existing implementation, verification, or documentation evidence | [Capability catalog](catalog.json), then regenerate its [readable view](CATALOG.md). |

Use the [specification template](_template.md) for new area SDDs. The
catalog follows the version 1 structure from
[vypdev/copilot](https://github.com/vypdev/copilot/blob/cb82a5f1c/specs/README.md).
The catalog's `lastVerified` date for a proposed entry tracks document
and metadata review. Paths in its documentation list are references to
existing documents, not implemented entry points or runtime results.
Add implementation and test evidence only when it exists.
