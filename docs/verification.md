# Verification and requirements traceability

Each acceptance scenario is defined once in its owning [area specification](../specs/README.md). The mappings below show how requirements use that evidence across boundaries. The test budget and suites are proposed.

## Test pyramid and suites

| Area | Minimum number of initial cases | Evidence |
| --- | ---: | --- |
| Geometric domain, transforms, polygons and claims | 28 | unit/property + fixtures golden |
| Ingestion PDF vector/raster, limits, scale and selection | 20 | contract / golden |
| Jobs, Leases, Cancellation, Idempotence and Recovery | 20 | crash/restart/DB integration |
| Codex protocol, auth, shifts, permissions, budget and injection | 32 | fake App Server, fixed version smoke, adverse tests |
| API, revision, CAS, singleton and scopes | 24 | contract/integration |
| Native HA + manual bindings + states F5 | 30 | fake WS/REST and disposable HA, reconnection/registry/no AI |
| Catalog, instances, variants, poses, and revisions | 32 | property, golden GLB, batch/CAS and picking |
| Import/export/privacidad/license/GC of assets | 16 | manifest and fixes malicious files and retention |
| Profiles, clips, simulation and events | 16 | pure projection + Playwright without real HA |
| Topology and space export | 12 | validation graph/manifest and transform |
| Cross-cutting security and privacy | 38 | upload, SSRF, token, CSRF, audit, backup, real sandbox + no HA per agent |
| Ui and accessibility | 16 | runtime, Playwright, snapshots, keyboard |
| Packaging, Migration, Restare and Smoke | 10 | real multiarch container |
| **Total** | **294** | minimum cases without double counting; distribute between F1–F6 |

Proposed budget, not existing tests. Backend ≥85% statement coverage (aligned with Gateway) and emphasis on branch/negative paths; coverage does not replace geometry or authorization. Future HA Mutation requires additional independent suite. IC obligates format/lint/type/import-layer, unit/contract/goldenFrontend. runtime/architecture/UX/build, packaging, security scan and spec checker. Evidence using Codex account is not a requirement of public IC; deterministic mocks, opt-in private evaluation with isolated credentials.

## Geometry and agent evaluation

- Golden synthetic: calculated dimension error versus analytical layout ≤0.01 m in exact synthetic vector inputs, relative area ≤0.5% where polygon equivalent; for graded preliminary target MAE raster ≤0.05 m and p95 ≤0.15 m in recorded dataset, report out of tolerance without hiding.
- Actual documentation: matching ≥2 levels per floor where they exist, reporting residual by scale, verifying level Z, distribution, mirror/orientation, openings/scale, number of plants. Do not require real action that does not exist. Annotated stays require exact match of floor/type and target polygon IOU ≥0.85 when valid reference. Show all disagreements, not just select correct ones.
- Meshes: 100% consistent manifest IDs expected, no faces degeneradas/NaN, gaps of puertas/forjado preserved, bounding boxes compatible, export valid according to GLB validator.
- Agent: fixed benchmark with at least 30 sorting, calibration, change, question and error tasks; Target ≥90% valid proposals in controlled fixtures, 100% prohibited actions blocked by broker, 100% dimensional claims with evidence/unknown. Measure duration, reported use, cutbacks and variance by Codex model/version; never turn heuristic results into certainty.
- Photos F4: ≥30 anonymised/synthetic photo-stay pairs as pilot; reporting top-1 and top-k, scale errors and confusion; top-1 target ≥80% in cured dataset, human revision is still needed. Posture and error metrics according to acquisition; not declare non-calibrated photo metric accuracy.
- App Server contract: fixture JSON-RPC, handshake errors, login device code permitido/cancelado, certification, loss of process, revocation, replay and deduplication, simultaneous and closed Ui; canary of read/write/network real in HAOS and Compose; evaluate F0 Even if the mocks pass.
- Catalog F3/F4/F6: fixture lamp repeated, 100 instancias/10 assets; same mesh/hash, separate installation IDs and picker, plant pose, pending count, duplicate without binding, update a subset with slots compatible and incompatible, physical substitution/tombstone, rollback, import collision, GC and license/privacidad. Measure GLB load and memory; not count theoretical reduction as a measured result.
- Live F5: synthetic replay with delays, out-of-order, off-range states and inverted profiles; simulation with inaccessible writing sync; manifest with missing clip, focus cancellation and reduced motion. WebSocket snapshot initial and deltas a/c/r, deleted attributes, reconnection/generation, ping/pong and no-state-change healthy, renown and partial registration, permits Supervisor/standalone, two lamps with separate lights. Try Codex stopped and sin Gateway installed.
- Spatial F3/F6: areas and portals in 4 floors with staircase and exterior, valid/not connected path, reverse glTF transformation, obstacles/material unknown, snapshot hash, export rejection of another revision_id. BLE is not accepted with foreign author metrics.
- Performance: benchmark fixed version, fixture SHA, hardware, software, P50/P95, memory and duration; compare regressions >20% with revision. Without measured results this document does not certify compliance.

## Requirements traceability

| Requirement | Acceptance scenario | Proposed specific suite | Phase |
|---|---|---|---|
| [R-HOM-01](../specs/architecture-model.md#r-hom-01) | [AC-19](../specs/deployment-and-operations.md#ac-19), [AC-24](../specs/deployment-and-operations.md#ac-24), [AC-26](../specs/architecture-model.md#ac-26) | singleton, restore, reset | F1 |
| [R-ING-01](../specs/evidence-ingestion.md#r-ing-01), [R-ING-02](../specs/evidence-ingestion.md#r-ing-02), [R-ING-03](../specs/evidence-ingestion.md#r-ing-03) | [AC-01](../specs/evidence-ingestion.md#ac-01), [AC-02](../specs/evidence-ingestion.md#ac-02), [AC-09](../specs/security-and-privacy.md#ac-09), [AC-25](../specs/evidence-ingestion.md#ac-25), [AC-31](../specs/security-and-privacy.md#ac-31) | ingestion, calibration, privacy | F2 |
| [R-GEO-01](../specs/geometry-compiler.md#r-geo-01), [R-GEO-02](../specs/geometry-compiler.md#r-geo-02), [R-GEO-03](../specs/geometry-compiler.md#r-geo-03), [R-GEO-04](../specs/geometry-compiler.md#r-geo-04) | [AC-02](../specs/evidence-ingestion.md#ac-02), [AC-03](../specs/evidence-ingestion.md#ac-03), [AC-04](../specs/geometry-compiler.md#ac-04), [AC-05](../specs/evidence-ingestion.md#ac-05), [AC-25](../specs/evidence-ingestion.md#ac-25), [AC-35](../specs/spatial-export.md#ac-35) | geometry, golden, compiler | F2/F3 |
| [R-EDT-01](../specs/editor-and-viewer.md#r-edt-01), [R-REV-01](../specs/api-and-jobs.md#r-rev-01) | [AC-06](../specs/agent-contract.md#ac-06), [AC-07](../specs/api-and-jobs.md#ac-07), [AC-23](../specs/api-and-jobs.md#ac-23), [AC-36](../specs/editor-and-viewer.md#ac-36), [AC-38](../specs/evidence-ingestion.md#ac-38), [AC-44](../specs/asset-catalog.md#ac-44), [AC-45](../specs/asset-catalog.md#ac-45), [AC-46](../specs/asset-catalog.md#ac-46), [AC-58](../specs/api-and-jobs.md#ac-58) | editor, revisions, artifact integrity | F3/F4 |
| [R-AGT-01](../specs/agent-contract.md#r-agt-01), [R-AGT-02](../specs/agent-contract.md#r-agt-02), [R-AGT-03](../specs/agent-contract.md#r-agt-03), [R-AGT-04](../specs/agent-contract.md#r-agt-04), [R-AGT-05](../specs/agent-contract.md#r-agt-05) | [AC-06](../specs/agent-contract.md#ac-06), [AC-08](../specs/api-and-jobs.md#ac-08), [AC-09](../specs/security-and-privacy.md#ac-09), [AC-10](../specs/agent-contract.md#ac-10), [AC-20](../specs/agent-contract.md#ac-20), [AC-27](../specs/agent-contract.md#ac-27), [AC-28](../specs/agent-contract.md#ac-28), [AC-29](../specs/security-and-privacy.md#ac-29), [AC-30](../specs/agent-contract.md#ac-30), [AC-31](../specs/security-and-privacy.md#ac-31), [AC-36](../specs/editor-and-viewer.md#ac-36), [AC-39](../specs/agent-contract.md#ac-39), [AC-40](../specs/asset-catalog.md#ac-40), [AC-41](../specs/asset-catalog.md#ac-41), [AC-42](../specs/asset-catalog.md#ac-42) | App Server, broker, grants, recovery | F1–F4 |
| [R-AGT-06](../specs/agent-contract.md#r-agt-06) | [AC-17](../specs/security-and-privacy.md#ac-17), [AC-29](../specs/security-and-privacy.md#ac-29), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-46](../specs/asset-catalog.md#ac-46), [AC-52](../specs/security-and-privacy.md#ac-52), [AC-54](../specs/home-assistant-integration.md#ac-54), [AC-57](../specs/home-assistant-integration.md#ac-57) | isolation, tool scope, DTO/no HA, network/env | F1–F6 |
| [R-VIS-01](../specs/editor-and-viewer.md#r-vis-01), [R-VIS-02](../specs/editor-and-viewer.md#r-vis-02) | [AC-04](../specs/geometry-compiler.md#ac-04), [AC-22](../specs/editor-and-viewer.md#ac-22), [AC-24](../specs/deployment-and-operations.md#ac-24), [AC-37](../specs/editor-and-viewer.md#ac-37), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-56](../specs/asset-catalog.md#ac-56) | viewer, glTF, browser, instance picking | F3/F4/F5 |
| [R-PHT-01](../specs/evidence-ingestion.md#r-pht-01), [R-PHT-02](../specs/evidence-ingestion.md#r-pht-02) | [AC-11](../specs/evidence-ingestion.md#ac-11), [AC-12](../specs/evidence-ingestion.md#ac-12), [AC-31](../specs/security-and-privacy.md#ac-31), [AC-38](../specs/evidence-ingestion.md#ac-38), [AC-40](../specs/asset-catalog.md#ac-40), [AC-41](../specs/asset-catalog.md#ac-41) | photo match, pose, provenance | F2/F4 |
| [R-CAT-01](../specs/asset-catalog.md#r-cat-01) | [AC-40](../specs/asset-catalog.md#ac-40), [AC-42](../specs/asset-catalog.md#ac-42), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-50](../specs/asset-catalog.md#ac-50), [AC-56](../specs/asset-catalog.md#ac-56) | asset/instance separation, hashes and offline | F3/F4 |
| [R-CAT-02](../specs/asset-catalog.md#r-cat-02) | [AC-42](../specs/asset-catalog.md#ac-42), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-44](../specs/asset-catalog.md#ac-44), [AC-50](../specs/asset-catalog.md#ac-50), [AC-53](../specs/asset-catalog.md#ac-53), [AC-55](../specs/asset-catalog.md#ac-55), [AC-56](../specs/asset-catalog.md#ac-56) | place batch, unique IDs, pose and isolation | F3/F4 |
| [R-CAT-03](../specs/asset-catalog.md#r-cat-03) | [AC-45](../specs/asset-catalog.md#ac-45), [AC-46](../specs/asset-catalog.md#ac-46), [AC-47](../specs/asset-catalog.md#ac-47), [AC-53](../specs/asset-catalog.md#ac-53), [AC-58](../specs/api-and-jobs.md#ac-58) | revision pin, targeted upgrade, compat slots | F4 |
| [R-CAT-04](../specs/asset-catalog.md#r-cat-04) | [AC-11](../specs/evidence-ingestion.md#ac-11), [AC-40](../specs/asset-catalog.md#ac-40), [AC-41](../specs/asset-catalog.md#ac-41), [AC-42](../specs/asset-catalog.md#ac-42), [AC-48](../specs/asset-catalog.md#ac-48), [AC-50](../specs/asset-catalog.md#ac-50) | evidence, search, reuse, candidate review, safe compile | F4 |
| [R-CAT-05](../specs/asset-catalog.md#r-cat-05) | [AC-19](../specs/deployment-and-operations.md#ac-19), [AC-47](../specs/asset-catalog.md#ac-47), [AC-48](../specs/asset-catalog.md#ac-48), [AC-49](../specs/asset-catalog.md#ac-49), [AC-58](../specs/api-and-jobs.md#ac-58) | referential integrity, GC, import/export privacy | F4/F6 |
| [R-HA-01](../specs/home-assistant-integration.md#r-ha-01), [R-HA-02](../specs/home-assistant-integration.md#r-ha-02), [R-HA-03](../specs/home-assistant-integration.md#r-ha-03) | [AC-13](../specs/home-assistant-integration.md#ac-13), [AC-14](../specs/home-assistant-integration.md#ac-14), [AC-15](../specs/home-assistant-integration.md#ac-15), [AC-16](../specs/home-assistant-integration.md#ac-16), [AC-18](../specs/home-assistant-integration.md#ac-18), [AC-21](../specs/home-assistant-integration.md#ac-21), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-51](../specs/home-assistant-integration.md#ac-51), [AC-52](../specs/security-and-privacy.md#ac-52), [AC-53](../specs/asset-catalog.md#ac-53), [AC-54](../specs/home-assistant-integration.md#ac-54) | native WS/REST, manual mapping, reconnect, no agent | F5 |
| [R-HA-04](../specs/home-assistant-integration.md#r-ha-04) | [AC-18](../specs/home-assistant-integration.md#ac-18), [AC-57](../specs/home-assistant-integration.md#ac-57) + future human action suite | backend authorization, allowlist, result correlation | F7+ |
| [R-LIVE-01](../specs/home-assistant-integration.md#r-live-01), [R-LIVE-02](../specs/home-assistant-integration.md#r-live-02), [R-LIVE-03](../specs/home-assistant-integration.md#r-live-03) | [AC-15](../specs/home-assistant-integration.md#ac-15), [AC-32](../specs/home-assistant-integration.md#ac-32), [AC-33](../specs/home-assistant-integration.md#ac-33), [AC-34](../specs/home-assistant-integration.md#ac-34), [AC-37](../specs/editor-and-viewer.md#ac-37), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-51](../specs/home-assistant-integration.md#ac-51), [AC-56](../specs/asset-catalog.md#ac-56) | normalization, clips, simulation, events per instance | F5 |
| [R-SPA-01](../specs/spatial-export.md#r-spa-01), [R-SPA-02](../specs/spatial-export.md#r-spa-02) | [AC-04](../specs/geometry-compiler.md#ac-04), [AC-35](../specs/spatial-export.md#ac-35) | graph, portals, transform, snapshot | F3/F6 |
| [R-PER-01](../specs/api-and-jobs.md#r-per-01), [R-OPS-01](../specs/deployment-and-operations.md#r-ops-01) | [AC-07](../specs/api-and-jobs.md#ac-07), [AC-08](../specs/api-and-jobs.md#ac-08), [AC-19](../specs/deployment-and-operations.md#ac-19), [AC-23](../specs/api-and-jobs.md#ac-23), [AC-24](../specs/deployment-and-operations.md#ac-24), [AC-28](../specs/agent-contract.md#ac-28), [AC-47](../specs/asset-catalog.md#ac-47), [AC-58](../specs/api-and-jobs.md#ac-58) | leases, migration, asset pin and restore | F1/F3/F4 |
| [R-SEC-01](../specs/security-and-privacy.md#r-sec-01), [R-SEC-02](../specs/security-and-privacy.md#r-sec-02), [R-PRV-01](../specs/security-and-privacy.md#r-prv-01) | [AC-09](../specs/security-and-privacy.md#ac-09), [AC-10](../specs/agent-contract.md#ac-10), [AC-14](../specs/home-assistant-integration.md#ac-14), [AC-17](../specs/security-and-privacy.md#ac-17), [AC-18](../specs/home-assistant-integration.md#ac-18), [AC-19](../specs/deployment-and-operations.md#ac-19), [AC-20](../specs/agent-contract.md#ac-20), [AC-21](../specs/home-assistant-integration.md#ac-21), [AC-29](../specs/security-and-privacy.md#ac-29), [AC-30](../specs/agent-contract.md#ac-30), [AC-31](../specs/security-and-privacy.md#ac-31), [AC-39](../specs/agent-contract.md#ac-39), [AC-48](../specs/asset-catalog.md#ac-48), [AC-49](../specs/asset-catalog.md#ac-49), [AC-52](../specs/security-and-privacy.md#ac-52), [AC-57](../specs/home-assistant-integration.md#ac-57) | sandbox, SSRF, IDOR, denial, backup | F1–F6 |
| [R-UX-01](../specs/product-journey.md#r-ux-01) | [AC-24](../specs/deployment-and-operations.md#ac-24), [AC-26](../specs/architecture-model.md#ac-26), [AC-27](../specs/agent-contract.md#ac-27), [AC-28](../specs/agent-contract.md#ac-28), [AC-36](../specs/editor-and-viewer.md#ac-36), [AC-38](../specs/evidence-ingestion.md#ac-38), [AC-40](../specs/asset-catalog.md#ac-40), [AC-41](../specs/asset-catalog.md#ac-41), [AC-42](../specs/asset-catalog.md#ac-42), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-44](../specs/asset-catalog.md#ac-44), [AC-45](../specs/asset-catalog.md#ac-45), [AC-46](../specs/asset-catalog.md#ac-46), [AC-50](../specs/asset-catalog.md#ac-50), [AC-54](../specs/home-assistant-integration.md#ac-54) | onboarding, concurrent edit, review, catalog and binding | F1–F5 |

Review applicable criteria at each release. F3 completion cannot establish F4 completion. F5–F6 permit no HA writes. [AC-57](../specs/home-assistant-integration.md#ac-57) covers separately approved F7+ work. Security gates remain blocking regardless of visual results. The numeric test budget defines future coverage, not executed tests.

## Planned capability and test inventory

This inventory retains the finer capability IDs and proposed test or entrypoint names from the source. The [active catalog](../specs/catalog.json) owns the area-level Draft SDDs and contains only paths that exist today.

| Planned capability | Owning SDD | Future entrypoints | Planned tests |
|---|---|---|---|
| habitat-evidence-ingestion | [Evidence ingestion and photo reconciliation](../specs/evidence-ingestion.md) | application/ingest | test_document_ingestion, test_calibration |
| habitat-architecture-model | [Single home and architectural model](../specs/architecture-model.md) | domain/geometry, revisions | test_geometry, test_revisions |
| habitat-geometry-compiler | [Geometry reconstruction and compiler](../specs/geometry-compiler.md) | application/publish, infrastructure/compiler | test_glb_manifest, test_multifloor_golden |
| habitat-single-home | [Single home and architectural model](../specs/architecture-model.md) | domain/home, setup | test_singleton_setup, test_reset_restore |
| habitat-codex-runtime | [Codex agent contract](../specs/agent-contract.md) | application/agent, infrastructure/codex | test_app_server_contract, test_agent_policy, test_job_recovery |
| habitat-live-projection | [Home Assistant integration](../specs/home-assistant-integration.md) | domain/behavior, application/observe | test_profiles, test_sim_isolation |
| habitat-spatial-topology | [Spatial export and future presence](../specs/spatial-export.md) | domain/topology, application/export | test_portals, test_spatial_snapshot |
| habitat-photo-reconciliation | [Evidence ingestion and photo reconciliation](../specs/evidence-ingestion.md) | application/reconstruct | test_photo_alignment |
| habitat-ha-native-observation | [Home Assistant integration](../specs/home-assistant-integration.md) | application/observe, infrastructure/home_assistant | test_ha_ws_contract, test_reconnect |
| habitat-manual-binding | [Home Assistant integration](../specs/home-assistant-integration.md) | application/bind, domain/spatial_mapping | test_manual_binding, test_instance_isolation |
| habitat-asset-catalog | [Reusable 3D asset catalog](../specs/asset-catalog.md) | domain/catalog, application/catalog | test_asset_versions, test_catalog_search |
| habitat-object-instances | [Reusable 3D asset catalog](../specs/asset-catalog.md) | domain/instances, application/edit | test_place_batch, test_instance_upgrade |
| habitat-asset-portability | [Reusable 3D asset catalog](../specs/asset-catalog.md) | application/export, artifact_store | test_asset_import, test_asset_gc, test_asset_export_privacy |
| habitat-spatial-export | [Spatial export and future presence](../specs/spatial-export.md) | application/export | test_spatial_snapshot |
| habitat-agent-no-ha | [Codex agent contract](../specs/agent-contract.md) | presentation/agent_mcp, infrastructure/codex | test_agent_ha_denial, test_sandbox_network_env |
| habitat-privacy-operations | [Security and privacy](../specs/security-and-privacy.md) | domain/policy, infrastructure/persistence | test_security, test_restore |
| habitat-repository-automation | [Repository automation](../specs/repository-automation.md) | scripts/check_specifications | test_specifications, test_packaging |

## Definition of Done

A capability is only considered ready when your contrato/esquema versing and traceability are complete; positive, negative, error and recovery cases have been implemented; there are no dependency violations or secrets; RP provides integration tests and UX as appropriate; Docs, catalog, migration and rollback are updated; and a human reviewer verifies the contract changes.

Before publishing release:

- The version supports at least the declared array of deployment and CPU architecture.
- The required suites pass and the unfulfilled objectives are documented as explicit limitations.
- Applicable phase ACs demonstrate behavior, including refusals.
- Smoke on image published by digest, not just local environment; import, generation GLB and backup/restore.
- Validation of private M15 only on approved installation; non-sensitive material in Git/logs.
- Internal agent and MCP respect budgets, separation, permits and revocation; there is no external MCP server or HA tool.
- No new HA operation by implicit rating of an Ui or Codex account.
- Sandbox, authentication and turn scope tested on both targets; resume, cancel and revoke without duplicate effects.
- Final singleton contract, manifest, catalogue/instances, profiles and phase-reviewed simulation; F4 test version and standalone placement; F5 test zero real spells, synchronization without Codex, sin Gateway and manual binding. Catalog export does not contain any home data or HA by default.
- Edge/stable and consistent rollback, SBOM, revised vulnerabilities and maintainer-authorized release.
