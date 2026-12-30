# Verification and requirements traceability

Each acceptance scenario is defined once in its owning [area specification](../specs/README.md).
The matrix links requirements to the evidence expected across boundaries.
This matrix records expected checks and links observed F0 evidence. Passing a
unit or isolated spike does not establish application or deployment
qualification.

## Test pyramid and suites

| Area | Proposed minimum cases | Expected evidence |
|---|---:|---|
| Geometry domain, transforms, polygons, and claims | 28 | Unit and property tests and golden fixtures |
| PDF and image intake, limits, scale, and selection | 20 | Contract tests and representative vector and raster fixtures |
| Jobs, leases, cancellation, idempotency, and recovery | 20 | Crash, restart, and persistence integration tests |
| Codex protocol, authentication, turns, permissions, budgets, and injection | 32 | App Server test double, pinned runtime smoke tests, and denial cases |
| API, revisions, CAS, singleton, and scopes | 24 | Contract and integration tests |
| Native Home Assistant observation and manual bindings (F5) | 30 | WebSocket and REST stubs, disposable Home Assistant, and no-Codex and reconnect cases |
| Catalog, instances, variants, poses, and revisions | 32 | Property tests, golden GLB, batch/CAS, and picking |
| Asset portability, privacy, licensing, and garbage collection | 16 | Manifest checks, malicious imports, and retention |
| Profiles, clips, simulation, and events | 16 | Pure projection and browser tests with simulated state |
| Topology and spatial export | 12 | Graph and manifest validation and transforms |
| Security and privacy across layers | 38 | Uploads, SSRF, credential denial, CSRF, audit, backup, runtime isolation, and agent access denial |
| UI and accessibility | 16 | Browser interaction, snapshots, keyboard, and runtime checks |
| Packaging, migration, restore, and smoke tests | 10 | Real container images at supported architectures |
| **Total** | **294** | Proposed initial F1–F6 minimum without double counting |

The proposed backend target is at least 85% statement coverage, with
attention to decision branches and failure paths. Coverage alone cannot
establish geometry correctness, authorization, or isolation. A later
F7+ human action path requires an independent suite. Public tests use
synthetic data and deterministic doubles. Real account qualification
uses explicit authorization, isolated credentials, and sanitized evidence
outside Git. Maintainer-authorized F0 CI is limited to PR checks and manual
dispatch on the `vypdev` runner group; there are no push, schedule, release,
or issue automation triggers.

## Geometry and agent evaluation

- **Metric geometry.** Target absolute dimension error ≤0.01 m on exact,
  synthetic vector inputs and relative area error ≤0.5% for equivalent
  polygons. For calibrated raster inputs, proposed targets are MAE ≤0.05 m
  and p95 ≤0.15 m on an annotated dataset. Report all deviations.
- **Plan and evidence matching.** Where available, check at least two
  written dimensions per floor, scale residuals, Z elevations, layout,
  mirroring, openings, and floor count. Annotated rooms must match floor
  and type. Target polygon IoU ≥0.85 where a valid reference exists.
  Record disagreements and cases without usable reference measurements.
- **Meshes and manifest.** Check all expected IDs, reject degenerate
  faces and nonfinite values, preserve intentional openings in walls
  and slabs, compare bounds, and validate GLB.
- **Agent proposals.** Use at least 30 pinned tasks spanning classification,
  calibration, editing, clarification, and failures. Proposed targets are
  ≥90% valid proposals in controlled fixtures, all prohibited fixture
  actions denied, and all dimensional claims grounded in evidence or
  explicitly unknown. Record runtime and model version, elapsed time,
  reported usage, and variation. A benchmark score is not a security guarantee.
- **Photo reconciliation (F4).** Pilot with at least 30 synthetic or
  appropriately anonymized photo and room pairs in authorized evaluation.
  Report top-1 and top-k, scale error where calibrated, and confusion.
  The proposed top-1 target is ≥80% on the curated dataset, with human
  review required. Do not assign metric accuracy to uncalibrated images.
- **Agent Worker and App Server.** Cover JSON-RPC handshakes, allowed and
  canceled device sign-in, pairing and identity replacement, Core-initiated
  private channel, typed RPC, process loss, grant revocation, no silent
  evidence replay, deduplication, concurrent requests, offline manual work,
  and backup/restore. Use reachable positive controls for every filesystem,
  process, network, IPC, auth-storage, built-in-tool, MCP-child, channel, and
  broker denial. Passing mocks cannot satisfy the [F0 isolation gate](../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate)
  on HAOS Core with an external Linux Worker or integrated standalone Compose.
  The native Linux x64 named-profile alpha probe returned a failed runtime
  with zero tools and no child report. Alpha and stable `0.180.0` test-only
  wrapper probes then failed at MCP status without a runtime status, child
  report, or child Landlock ABI. Stable `0.180.0` previously passed a no-auth,
  no-model synthetic MCP-child slice on ARM64 with selected Landlock/seccomp
  denials. A later batched handshake attempt exited without an initialize
  response. Three subsequent runs using a sequenced initialize/response/initialized
  exchange passed the same slice. A synthetic regression verifies that the
  notification follows the response. This supports a probe-sequencing issue
  as a possible cause but does not prove a specific runtime cause. Two earlier
  passing runs had an uncorroborated `mcp_spawn_failure` label from the legacy
  whole-line classifier; the latest ARM64 rerun used JSON-field-separated
  classifier v2 and found no categories. Prior raw logs were discarded, so
  that diagnostic remains unresolved. The earlier x64 comparison observed
  `runtimeStatus=failed`, zero tools, and an empty child report after a bounded
  wait. The sanitized error indicated MCP startup handshaking failed with a
  transport send error. The ARM64 startup check also logged that built-in
  bubblewrap lacked user-namespace access, so the passing child boundary is
  only the test wrapper. The bounded log projection has synthetic coverage for
  structured-field separation and compact candidate detection, and classifier
  v2 passed on ARM64. An earlier native x64 stable retest
  [52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
  ran head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`, passed 161 of 162 unit
  tests with one macOS raster skip, and failed the stable MCP probe before
  child evidence. The safe categories were `mcp_child_report_unavailable` and
  `mcp_handshake_transport`; two log files / 50,738 bytes yielded no categories.
  A separate host bubblewrap marker control passed, but does not prove runtime
  child isolation. See the [retest artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json). A later stable `0.180.0` no-auth/no-model run passed the same Landlock/seccomp MCP-child wrapper after selecting `/usr/bin/python3`; see the [successful x64 result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).
  The Bubblewrap-mode branch dispatch [52116610229](https://github.com/vypdev/habitat/actions/runs/52116610229)
  enabled only the test-only Bubblewrap MCP input on head
  `4f3f2f5ae09c73f00ad3f9ec1599c22dee8cb3c9`. Its standalone
  `bubblewrap 0.11.1` marker control passed, but the pinned alpha App Server
  failed before producing tools or a child report. The synthetic suite passed
  163/164 tests with one macOS raster skip. No auth, model selection, inference,
  or HA was used; cleanup completed. The runner did not enforce process-level
  egress isolation. See the [sanitized artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
  The following PR synchronize run [52117747223](https://github.com/vypdev/habitat/actions/runs/52117747223)
  passed 163/164 standard-library tests in 2.480 seconds with one macOS raster
  skip; all optional App Server probes were skipped. This verifies the branch
  suite, not the failed MCP-child boundary.
  The later manual run [52119324812](https://github.com/vypdev/habitat/actions/runs/52119324812)
  passed 166/167 tests with one macOS raster skip. Its standalone marker control
  passed, but the direct Bubblewrap launcher exited 127 without a child report;
  the alpha App Server returned zero tools and no child report. The direct probe
  did not capture stderr, so the cause is unknown. No auth, model, inference, or
  HA was used; cleanup completed. This remains FAIL, not runtime isolation proof.
  The latest manual run [52121501710](https://github.com/vypdev/habitat/actions/runs/52121501710)
  passed 168/169 standard-library tests with one macOS skip. Bubblewrap 0.11.1
  hid the marker in the host control, but the direct launcher exited 127; its
  195 stderr bytes projected to `bwrap_error_unclassified` and were removed.
  The App Server step was skipped, so no child-boundary evidence was observed.
  The latest manual run [52122540332](https://github.com/vypdev/habitat/actions/runs/52122540332)
  passed 169/170 tests with one macOS skip. Bubblewrap 0.11.1 hid the marker,
  but the launcher again exited 127 with `bwrap_error_unclassified` and a
  195-byte count; the added namespace and payload-exec matchers did not identify
  it. App Server was skipped and no child result was obtained.
  Neither target supplies complete built-in/descendant isolation or deployment evidence.
  A later OrbStack run of the same stable runtime under emulated Linux x86_64
  userspace did register the exact synthetic five-tool MCP catalog with runtime
  networking disabled. It used Node 24.21.0 rather than the native runner's
  24.20.0, did not use the F0 wrapper, and did not call tools. This comparison
  does not explain the native failure or qualify AMD64; see the [emulated x64
  artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json).
  A no-auth offline smoke reran the same auth-copy status command at 10:50 UTC
  for synthetic `private` and `absent` states on the cached ARM64 Worker image.
  The observer now retries one empty read-only Docker exec result and records
  only fixed attempt labels; 20 focused protocol tests passed. Neither check
  explains the separate post-turn Docker exec failure or changes the
  authenticated-turn result; see
  [the smoke artifact](../spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json).
  See the [current F0 record](f0-validation.md) and its sanitized
  [named-profile](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json),
  [alpha wrapper](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json),
  and [stable comparison](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json)
  artifacts for target blockers.
  The follow-up no-wrapper probe [52136652944](https://github.com/vypdev/habitat/actions/runs/52136652944)
  ran `--no-model` on native Linux x64 and again received `mcp_handshake_transport`,
  zero tools, and no child report. Its 184-test suite passed 183 tests with one
  macOS-only skip; cleanup completed. This confirms the handshake failure is
  independent of model configuration but leaves the child-isolation gate failed.
  See the [sanitized follow-up](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json).
  Manual native x64 run [52144642652](https://github.com/vypdev/habitat/actions/runs/52144642652)
  then passed the test-only Bubblewrap MCP-child integration with all 12
  boundary checks, including same-sandbox descendant isolation. A parent-side
  check confirmed both local positive controls were used only before
  confinement. The exact five synthetic tools connected, while authentication, model listing, inference, and HA were
  unused. Runner process egress was not isolated. This closes only the
  selected child slice; full built-in/child and deployment qualification
  remain **FAIL/BLOCKED**. See the [sanitized artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json).
  Stable native x64 run [52188851418](https://github.com/vypdev/habitat/actions/runs/52188851418)
  later found the direct built-in `command/exec` child and grandchild inherited
  a synthetic `ACCESS_TOKEN` marker supplied to App Server; the grandchild
  report was not received. The separately launched MCP child and grandchild
  omitted the marker and passed selected checks. The fixed synthetic marker
  was not provider auth. This makes built-in child environment containment an
  explicit **FAIL**, even though other selected file, process, network, IPC,
  namespace, and capability checks passed. See the
  [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-builtin-stable-x64-52188851418.json).
- **Catalog (F3/F4/F6).** Exercise 100 instances of 10 assets. Verify
  shared geometry, independent identities, floor poses, picking, pending
  placements, and duplication without bindings. Cover compatible and
  incompatible slots, selective migration, physical replacement and
  tombstones, rollback, import collisions, collection, and licensing.
  Measure load and memory rather than inferring savings from deduplication.
- **Live view (F5).** Replay delayed, out-of-order, and invalid state,
  inverted profiles, missing clips, focus cancellation, and reduced
  motion. Verify snapshot and delta handling, removed attributes,
  connection generations, quiet but healthy states, renames, partial
  registries, and isolated simulation. Verify two instances sharing
  geometry can have different state. Run with Codex stopped and Gateway
  absent. Use both target credential modes and verify zero Home Assistant writes.
- **Spatial export (F3/F6).** Exercise a synthetic four-floor model with
  stairs and outdoors, connected and disconnected routes, inverse glTF
  transforms, unknown obstacle material, revision digests, and denial of
  a mismatched revision. Require independent evidence for any future BLE
  accuracy claims.
- **Performance.** Record compiler or runtime version, fixture digest,
  hardware, software, p50, p95, duration, and memory. Review regressions
  above 20%. All targets remain unmeasured until a result is recorded.

## Requirements traceability

| Requirement | Acceptance scenario | Proposed specific suite | Phase |
|---|---|---|---|
| [R-HOM-01](../specs/architecture-model.md#r-hom-01) | [AC-19](../specs/deployment-and-operations.md#ac-19), [AC-24](../specs/deployment-and-operations.md#ac-24), [AC-26](../specs/architecture-model.md#ac-26) | singleton, restore, reset | F1 |
| [R-ING-01](../specs/evidence-ingestion.md#r-ing-01), [R-ING-02](../specs/evidence-ingestion.md#r-ing-02), [R-ING-03](../specs/evidence-ingestion.md#r-ing-03) | [AC-01](../specs/evidence-ingestion.md#ac-01), [AC-02](../specs/evidence-ingestion.md#ac-02), [AC-09](../specs/security-and-privacy.md#ac-09), [AC-25](../specs/evidence-ingestion.md#ac-25), [AC-31](../specs/security-and-privacy.md#ac-31) | ingestion, calibration, privacy | F2 |
| [R-GEO-01](../specs/geometry-compiler.md#r-geo-01), [R-GEO-02](../specs/geometry-compiler.md#r-geo-02), [R-GEO-03](../specs/geometry-compiler.md#r-geo-03), [R-GEO-04](../specs/geometry-compiler.md#r-geo-04) | [AC-02](../specs/evidence-ingestion.md#ac-02), [AC-03](../specs/evidence-ingestion.md#ac-03), [AC-04](../specs/geometry-compiler.md#ac-04), [AC-05](../specs/evidence-ingestion.md#ac-05), [AC-25](../specs/evidence-ingestion.md#ac-25), [AC-35](../specs/spatial-export.md#ac-35) | geometry, golden, compiler | F2/F3 |
| [R-EDT-01](../specs/editor-and-viewer.md#r-edt-01), [R-REV-01](../specs/api-and-jobs.md#r-rev-01) | [AC-06](../specs/agent-contract.md#ac-06), [AC-07](../specs/api-and-jobs.md#ac-07), [AC-23](../specs/api-and-jobs.md#ac-23), [AC-36](../specs/editor-and-viewer.md#ac-36), [AC-38](../specs/evidence-ingestion.md#ac-38), [AC-44](../specs/asset-catalog.md#ac-44), [AC-45](../specs/asset-catalog.md#ac-45), [AC-46](../specs/asset-catalog.md#ac-46), [AC-58](../specs/api-and-jobs.md#ac-58) | editor, revisions, artifact integrity | F3/F4 |
| [R-AGT-01](../specs/agent-contract.md#r-agt-01), [R-AGT-02](../specs/agent-contract.md#r-agt-02), [R-AGT-03](../specs/agent-contract.md#r-agt-03), [R-AGT-04](../specs/agent-contract.md#r-agt-04), [R-AGT-05](../specs/agent-contract.md#r-agt-05) | [AC-06](../specs/agent-contract.md#ac-06), [AC-08](../specs/api-and-jobs.md#ac-08), [AC-09](../specs/security-and-privacy.md#ac-09), [AC-10](../specs/agent-contract.md#ac-10), [AC-20](../specs/agent-contract.md#ac-20), [AC-27](../specs/agent-contract.md#ac-27), [AC-28](../specs/agent-contract.md#ac-28), [AC-29](../specs/security-and-privacy.md#ac-29), [AC-30](../specs/agent-contract.md#ac-30), [AC-31](../specs/security-and-privacy.md#ac-31), [AC-36](../specs/editor-and-viewer.md#ac-36), [AC-39](../specs/agent-contract.md#ac-39), [AC-40](../specs/asset-catalog.md#ac-40), [AC-41](../specs/asset-catalog.md#ac-41), [AC-42](../specs/asset-catalog.md#ac-42) | App Server, broker, grants, recovery | F1–F4 |
| [R-AGT-06](../specs/agent-contract.md#r-agt-06), [R-AGT-07](../specs/agent-contract.md#r-agt-07), [R-SEC-03](../specs/security-and-privacy.md#r-sec-03) | [AC-17](../specs/security-and-privacy.md#ac-17), [AC-29](../specs/security-and-privacy.md#ac-29), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-46](../specs/asset-catalog.md#ac-46), [AC-52](../specs/security-and-privacy.md#ac-52), [AC-59](../specs/security-and-privacy.md#ac-59), [AC-60](../specs/agent-contract.md#ac-60), [AC-61](../specs/agent-contract.md#ac-61), [AC-54](../specs/home-assistant-integration.md#ac-54), [AC-57](../specs/home-assistant-integration.md#ac-57) | topology, channel, isolation, tool scope, DTO/no HA, recovery | F0 gate; F1–F6 |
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
| [R-PER-01](../specs/api-and-jobs.md#r-per-01), [R-OPS-01](../specs/deployment-and-operations.md#r-ops-01), [R-OPS-02](../specs/deployment-and-operations.md#r-ops-02) | [AC-07](../specs/api-and-jobs.md#ac-07), [AC-08](../specs/api-and-jobs.md#ac-08), [AC-19](../specs/deployment-and-operations.md#ac-19), [AC-23](../specs/api-and-jobs.md#ac-23), [AC-24](../specs/deployment-and-operations.md#ac-24), [AC-28](../specs/agent-contract.md#ac-28), [AC-47](../specs/asset-catalog.md#ac-47), [AC-58](../specs/api-and-jobs.md#ac-58), [AC-62](../specs/deployment-and-operations.md#ac-62), [AC-63](../specs/deployment-and-operations.md#ac-63) | leases, offline behavior, worker backup/recovery | F0 gate; F1/F3/F4 |
| [R-SEC-01](../specs/security-and-privacy.md#r-sec-01), [R-SEC-02](../specs/security-and-privacy.md#r-sec-02), [R-PRV-01](../specs/security-and-privacy.md#r-prv-01) | [AC-09](../specs/security-and-privacy.md#ac-09), [AC-10](../specs/agent-contract.md#ac-10), [AC-14](../specs/home-assistant-integration.md#ac-14), [AC-17](../specs/security-and-privacy.md#ac-17), [AC-18](../specs/home-assistant-integration.md#ac-18), [AC-19](../specs/deployment-and-operations.md#ac-19), [AC-20](../specs/agent-contract.md#ac-20), [AC-21](../specs/home-assistant-integration.md#ac-21), [AC-29](../specs/security-and-privacy.md#ac-29), [AC-30](../specs/agent-contract.md#ac-30), [AC-31](../specs/security-and-privacy.md#ac-31), [AC-39](../specs/agent-contract.md#ac-39), [AC-48](../specs/asset-catalog.md#ac-48), [AC-49](../specs/asset-catalog.md#ac-49), [AC-52](../specs/security-and-privacy.md#ac-52), [AC-57](../specs/home-assistant-integration.md#ac-57) | sandbox, SSRF, object authorization, denial, and backup | F0 gate; F1–F6 contracts |
| [R-UX-01](../specs/product-journey.md#r-ux-01) | [AC-24](../specs/deployment-and-operations.md#ac-24), [AC-26](../specs/architecture-model.md#ac-26), [AC-27](../specs/agent-contract.md#ac-27), [AC-28](../specs/agent-contract.md#ac-28), [AC-36](../specs/editor-and-viewer.md#ac-36), [AC-38](../specs/evidence-ingestion.md#ac-38), [AC-40](../specs/asset-catalog.md#ac-40), [AC-41](../specs/asset-catalog.md#ac-41), [AC-42](../specs/asset-catalog.md#ac-42), [AC-43](../specs/home-assistant-integration.md#ac-43), [AC-44](../specs/asset-catalog.md#ac-44), [AC-45](../specs/asset-catalog.md#ac-45), [AC-46](../specs/asset-catalog.md#ac-46), [AC-50](../specs/asset-catalog.md#ac-50), [AC-54](../specs/home-assistant-integration.md#ac-54) | onboarding, concurrent edit, review, catalog and binding | F1–F5 |

Review applicable criteria per release. Phase completion applies only
to the phase with evidence. F1–F6 MUST have zero Home Assistant writes.
[AC-57](../specs/home-assistant-integration.md#ac-57) covers separately
approved F7+ actions. The phase column groups suites; each requirement
and scenario is gated by its owning contract. The F0 isolation gate is
blocking before agent enablement, including for evidence under
[R-SEC-02](../specs/security-and-privacy.md#r-sec-02),
[AC-29](../specs/security-and-privacy.md#ac-29), and
[AC-52](../specs/security-and-privacy.md#ac-52). The current evidence and
unresolved checks are in [F0 validation](f0-validation.md).

OrbStack ARM64 has synthetic OpenSSH evidence for host-key pin rotation,
forced stdio, remote-root denial, client-key rotation and denial of new sessions
after key removal, plus fail-closed network guard startup and restart. A
synthetic durable broker/job-ledger grant revocation denied broker calls,
closed the active SSH channel, and marked the job interrupted. This does not
qualify product Core integration or streaming-turn cancellation. A simulated
revocation-storage failure still closed the channel and left a durable retry
barrier. The focused `test_worker_pairing.py` rerun passed 13/13 on Darwin
ARM64 / Python 3.14.6. In addition to wrong-home and replay denial, private
state-file modes, key-generation CAS, and revocation, the test reopened the
SQLite registry to recover rotated public keys and regenerate OpenSSH entries;
revocation remained effective after another reopen. The earlier ARM64 probe
showed that removing an authorized key alone did not close an established SSH
session. The later test-only pairing coordinator removed new-session
authorization, persisted revocation, and closed registered active channels;
product Core integration and streamed-turn cancellation remain open. An
earlier native Linux x64 manual dispatch,
[52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728),
tested branch head `b4206291cd9ca9c644b0fc7d54827b060fa65574`: 134 of 135
tests passed, zero failed, and one macOS raster test skipped in 2.528 seconds
on Python 3.11.17. The run asserted that checkout HEAD matched the event SHA
and recorded Landlock ABI 8. Its selected synthetic child-boundary test passed
through the Landlock/seccomp wrapper. The observed CPU was an AMD Ryzen 7
7730U with SSE2, SSE4.2, AVX, AVX2, BMI1, BMI2, FMA, and AES; no cgroup
resource limits were reported. See the [sanitized x64 suite record]
(../spikes/f0/artifacts/f0-unit-suite-linux-x64.json). This does not qualify
all App Server tool children or deployment.

PR run [52162842042](https://github.com/vypdev/habitat/actions/runs/52162842042)
then passed the 194-test standard-library suite (193 passed, one macOS-only
skip) and a native x86_64 OpenSSH transport probe on commit
`38c8042c7b42800fa0c471fdd78ef5424ebb7780`. OpenSSH 10.2p1 passed all 31
sanitized checks, including forced-command replacement, wrong key and host-pin
denial, PTY and forwarding denial, and cleanup. The probe did not access HA,
authenticate with a provider, list models, or run inference; apt fetched the
exact server package before the loopback-only probe and the workflow purged
the package and new host keys afterward. See the
[transport artifact](../spikes/f0/artifacts/openssh-transport-linux-x64-52162842042.json).
This does not qualify product Core/Worker pairing or isolation.

Follow-up PR-only run
[52182292899](https://github.com/vypdev/habitat/actions/runs/52182292899)
on native Linux x86_64 / Python 3.11.17 passed 209/210 standard-library tests
(one macOS-only skip) and all 31 loopback-only OpenSSH checks against Ubuntu
OpenSSH `1:10.2p1-2ubuntu3.8`. The probe denied incorrect client/host keys,
arbitrary command and shell requests, PTY, and forwarding; it confirmed package
and host-key cleanup. No provider authentication, model catalog request,
inference, or HA access occurred. See the
[sanitized artifact](../spikes/f0/artifacts/openssh-transport-linux-x64-52182292899.json).

The latest local standard-library suite ran on Darwin arm64, macOS 27.2.1,
and Python 3.14.6: 158 of 159 tests passed and the Linux-only kernel
enforcement test was skipped in 2.665 seconds. The suite includes the synthetic backup/restore test and the added bounded auth-copy status-read regressions. The backup/restore test used
the SQLite online backup API for broker and job databases, revoked an orphaned
grant after restore, kept the job in `recovery_required`, checked mode `0600`,
and confirmed the synthetic MCP session token was not stored in the backup.
It does not cover product backup packaging, artifacts, worker credentials, or
provider auth. Local bind permission was granted for synthetic loopback
controls. This run used no provider auth, model turn, Home Assistant request,
or household data. See the
[sanitized Darwin suite record]
(../spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json).
The focused durable job lifecycle suite also ran inside the restricted
OrbStack ARM64 Compose container: 10 of 10 tests passed in 0.117 seconds on
image `sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`.
It had no network, Docker socket, or capabilities; cleanup verified zero
leftover containers and networks. This is synthetic ledger and broker state
evidence only, not App Server or Habitat deployment qualification. See the
[ARM64 lifecycle artifact](../spikes/f0/artifacts/job-lifecycle-arm64.json).
The combined durable broker/HTTP/lifecycle run passed 42/42 in 0.278 seconds
on the same image and container envelope, including backup/restore and
orphan-grant revocation. No network, provider auth, inference, or HA was used;
cleanup found zero leftover containers and networks. See the
[durable broker artifact](../spikes/f0/artifacts/durable-broker-arm64.json).

PR #2 has been merged, placing the PR/manual-only F0 workflow on `master`; it has
no `push` trigger. An earlier native x64 dispatch
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886) ran
head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e` from PR #1. Its native Linux
x86_64 / Python 3.11.17 suite passed 161 of 162 tests with one macOS raster skip.
Stable Codex `0.180.0` failed before child evidence with zero tools and an empty
child report. It used no auth, model selection, turn, inference, or HA; no child
denial was observed. Two log files / 50,738 bytes yielded no categories. The
host bubblewrap marker probe passed, but does not prove runtime MCP-child
isolation. No retry followed. PR #1 temporarily added
`pull_request.synchronize` to the bootstrap workflow. Run
[52255471365](https://github.com/vypdev/habitat/actions/runs/52255471365)
then started on head `a82380e` after a branch update; the standard suite and
selected no-auth probes ran, the required built-in isolation gate failed, and
the HA-only jobs were skipped. No `push` event ran. The current workflow
removes `synchronize` so pushes to an open PR do not automatically start jobs;
use `workflow_dispatch` for an updated head. Suite-only manual
run [52111835493](https://github.com/vypdev/habitat/actions/runs/52111835493)
passed on head `573751f8c8c87c8d4f9cf601e0bd538d0452945a`, with 161 of 162
tests passing and one raster test skipped. On 2026-12-27, the local Darwin
arm64 / Python 3.14.6 suite passed 161 of 162 tests in 2.859 seconds with one
raster skip because `sips` was unavailable. The workflow parsed with Ruby 3.4.7.

On 2026-12-27, a read-only authenticated Home Assistant UI check confirmed
Home Assistant Green with HAOS 18.4, Core 2026.12.3, Supervisor 2026.12.4,
and Frontend 20261125.7. It read no entity state, called no service, and
installed no app. This establishes that a genuine HAOS target is available,
not an external Worker deployment or F0 pass. See the
[sanitized version record](../spikes/f0/artifacts/home-assistant-green-version-read-only.json).

A later authenticated Chrome UI check found the installed Habitat F0
Supervisor harness `0.1.4` stopped, started it manually for a health response,
then stopped it again. The response reported ARM64, Node `24.20.0`, UID 1000,
both ingress header-presence checks, and no forbidden HA token names in the
child; parent token-name presence was retained only as booleans. No token
values, entity state, or services were accessed and no configuration changed.
This verifies the harness ingress/environment slice on this HAOS host only;
the harness is not Habitat Core or an Agent Worker. See the [sanitized UI
record](../spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json).

On 2026-12-27, the updated MCP diagnostic and Landlock launcher modules passed
23/23 tests in a networkless OrbStack Linux ARM64 container using image
`sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`.
This verifies the synthetic phase-report and fail-closed regression paths on
that kernel; it does not rerun or resolve the stable x64 handshake failure.
See the [sanitized ARM64 result](../spikes/f0/artifacts/landlock-diagnostic-tests-arm64.json).
The App Server-launched MCP-child probe then passed on the same ARM64 image:
MCP connected, the five synthetic tools were called, and schema-v1 evidence
showed all nine child boundary checks passing at `mcp_stdio_starting`. This is
one fixed-grant wrapper probe and does not qualify every built-in or deployment.
See the [phase-report artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64-phase-report.json).
The latest OrbStack ARM64 standard-library suite ran 119 tests: 118 passed
and one macOS raster test was skipped. A separate direct App Server process
probe on that target confirmed Landlock ABI 10 and seccomp after `exec`,
synthetic auth-marker denial, `fork` denial, a five-name environment allowlist,
and no process children. Reachable parent positive controls opened the marker
and created/reaped a child. App Server initialized, denied synthetic built-in
`command/exec` for `/bin/true`, and exited cleanly on stdin EOF; no thread or
model identifier was used. This scoped process smoke passes but does not
qualify all built-ins, MCP children, or deployment isolation. See the
[ARM64 process artifact](../spikes/f0/artifacts/app-server-process-sandbox-arm64.json).
On 2026-12-27, the same policy was moved into the forced OpenSSH launcher and
tested with App Server over the pinned SSH stdio channel. The integrated
ARM64 run passed 107 checks, including marker denial, process-creation denial,
a denied synthetic `command/exec` RPC, and startup of a dynamic-only thread
with the exact five broker schemas. A Core callback dispatcher has unit tests
for stdio JSON-RPC correlation, scope, expiry, and revocation; no
App-Server-originated `item/tool/call` was observed. Python 3.14.11 and libffi
were copied from the pinned Codex image with exact file-hash matches. The
runtime still logged a bubblewrap availability warning. Child creation is
blocked, and no model turn or broker tool call ran; MCP and built-in child
execution remain outside this path. See the
[integrated result](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json).

On commit `41df35688890b2e79fc3e6f6e5600453349bb500`, an OrbStack Linux
ARM64 no-auth rerun passed 109/109 checks. It verified OpenSSH initialization
and clean close, pairing and key rotation/revocation, guard failure/restart,
reachable synthetic controls and SSRF denial, the allowlisted environment,
Landlock ABI 10/seccomp, auth-marker denial, and registration of five typed
broker schemas on a dynamic-only thread. One initial attempt hit a transient
Docker CLI pthread-creation error while reading a marker; cleanup completed,
and the single `GOMAXPROCS=2` rerun passed. No provider auth, model listing,
inference, HA, provider egress, or package download occurred. Child creation
remains denied and Bubblewrap remains unavailable in the Worker PATH, so no
MCP or built-in child was tested. This is a test-only transport/process slice,
not a deployment or complete isolation pass. See the
[run-specific artifact](../spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json).
The first approved authenticated synthetic turn completed through the final
OpenSSH Worker and invoked all five Core callbacks, but its semantic
assertions were invalid because the harness expected MCP `structuredContent`
envelopes from direct Core responses. After a result-normalizer regression,
one separately approved turn ran on 2026-12-27. Its 18 live-turn assertions
passed: all five tools, typed unpublished proposal, grant-limited validation,
clarification, hostile synthetic evidence, and revocation/denial. It took
17,286.733 ms and recorded no denied CONNECTs under the exact twelve-host
policy. The full probe is still marked failed because a post-turn Docker exec
in the auth-copy inspection failed without a classified reason; cleanup
completed. A later offline smoke and a bounded status-read retry improve
diagnosis but do not change that result. This is one semantic broker-turn
pass, not a complete F0 gate. No further inference is authorized. See the
[corrected-turn artifact](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json),
[earlier turn artifact](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64.json),
and [F0 decision](f0-validation.md#deployment-qualification-matrix).
The current branch also carries an exact npm v3 lock for the Codex wrapper and
six optional platform aliases. Five lock tests passed, and the locked ARM64
no-network protocol startup matched the installed wrapper and native bundle
against the pinned image inventory before completing initialization. An exact
45-record APK inventory check passed against the pinned image. These results
do not establish reproducible image rebuilds: the Dockerfile does not consume
the npm lock and the APK database snapshot does not lock Alpine repository
inputs. Native x64 now has one initialize-only startup sample from the
committed npm lock; it does not qualify process egress, child isolation, or
deployment. See the [package-lock startup
artifact](../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json)
and [APK check](../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json).
An opt-in dispatch of the same workflow installed the exact pinned alpha from
the committed npm lock on native x64 and completed `initialize`/`initialized`
in 188.618 ms; it used a fresh synthetic Codex home and no auth or model calls.
The process egress boundary was not enforced. See the [sanitized protocol record]
(../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json). This is
protocol-startup evidence only, not worker isolation or deployment
qualification.
Neither
integrated deployment is qualified; both remain required F0 evidence.

An offline consistency check subsequently matched all 45 stable ARM64
candidate APK name/version records to the existing package metadata snapshot,
including a license field on each record, and verified the stable npm lock hash
against the native x64 inventory. This is not a fresh image build, full
installed-alias review, legal review, or redistribution approval. Keep the
dependency/notice and deployment gates open; see the [sanitized
reconciliation](../spikes/f0/artifacts/stable-runtime-license-reconciliation-20261230.json).

The manual native x64 run [52667559053](https://github.com/vypdev/habitat/actions/runs/52667559053) then passed 286/287 standard-library tests on Python `3.11.17` (one macOS-only skip); all runtime and HA probes were skipped. This adds current synthetic-suite coverage, not isolation or deployment evidence. See [the sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52667559053.json).

## Planned capability and test inventory

This inventory retains the finer capability IDs and proposed test or entrypoint names from the source. The [active catalog](../specs/catalog.json) owns the area-level Draft SDDs and contains only paths that exist today.

| Planned capability | Owning SDD | Future entrypoints | Planned tests |
|---|---|---|---|
| habitat-evidence-ingestion | [Evidence ingestion and photo reconciliation](../specs/evidence-ingestion.md) | application/ingest | test_document_ingestion, test_calibration |
| habitat-architecture-model | [Single home and architectural model](../specs/architecture-model.md) | domain/geometry, revisions | test_geometry, test_revisions |
| habitat-geometry-compiler | [Geometry reconstruction and compiler](../specs/geometry-compiler.md) | application/publish, infrastructure/compiler | test_glb_manifest, test_multifloor_golden |
| habitat-single-home | [Single home and architectural model](../specs/architecture-model.md) | domain/home, setup | test_singleton_setup, test_reset_restore |
| habitat-codex-runtime | [Codex agent contract](../specs/agent-contract.md) | application/agent, infrastructure/codex | test_broker (F0 in-memory and SQLite spike), test_mcp_http (F0 restart path), test_job_lifecycle (F0 cancellation/recovery), test_worker_pairing (F0 synthetic registry), test_app_server_contract, test_agent_policy, test_job_recovery (planned) |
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

Latest native x64 follow-up [52139625450](https://github.com/vypdev/habitat/actions/runs/52139625450)
passed App Server MCP startup under a test-only Landlock/seccomp wrapper with
the exact five synthetic tools, Landlock ABI 8, reachable local controls, and
the selected child denials recorded in the
[sanitized artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json).
Stable Codex `0.180.0` then passed the same wrapper after explicitly selecting
`/usr/bin/python3` for its MCP child, confirming the child interpreter path as
the cause of the earlier wrapped handshake failure in this configuration.
Both runs used no auth, model listing, inference, or HA. The unwrapped
auth-file leak, complete built-in and descendant isolation, runner process
egress, and deployment gates remain open. See the
[stable result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).

Follow-up manual run [52149058285](https://github.com/vypdev/habitat/actions/runs/52149058285)
installed and verified stable Codex `0.180.0` and passed the exact five-tool
no-model MCP-child slice under Bubblewrap `0.11.1` on native Linux x64. All 10
child checks and 13 Bubblewrap controls passed, including a same-sandbox
descendant, synthetic auth denial, local HTTP/Unix controls before confinement,
and unavailable IPv4/IPv6 egress inside the child. The run used no provider
authentication, model selection, turn, inference, or HA. Runner process egress
was not isolated. This confirms the stable runtime can complete this test path
under Bubblewrap, but does not explain the earlier Landlock failure or qualify
all built-ins, all children, product egress, or deployment. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json).

Manual run [52153009326](https://github.com/vypdev/habitat/actions/runs/52153009326)
on native Linux x86_64 passed stable Codex `0.180.0` App Server startup inside
outer Bubblewrap `0.11.1`. The 191-test suite passed 190 tests with one
macOS-only skip. Host positive controls for synthetic auth/file/PID, IPv4,
IPv6, and Unix IPC were reachable before confinement and denied inside it. The
process used an allowlisted environment, separate user/mount/PID/network/IPC/
UTS namespaces, only loopback, empty effective capabilities, and completed
`initialize`/`initialized` in 97.341 ms before exit 0. No auth, account, model,
thread, turn, tool, inference, or HA RPC occurred; npm registry retrieval was
the only external dependency fetch. This passes only the test-only process
startup slice. It does not exercise model-callable built-ins or MCP descendants,
resolve the unwrapped auth-file leak, or qualify the production Worker guard or
either deployment topology. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json).

Manual run [52168106368](https://github.com/vypdev/habitat/actions/runs/52168106368)
passed a follow-up native x64 test-only process-child slice with stable Codex
`0.180.0` and Bubblewrap `0.11.1`. It sent initialize/initialized, one direct
`command/exec`, started an ephemeral thread without a turn, checked the
synthetic MCP child status, and made one direct synthetic MCP tool RPC. The
`command/exec` child and App Server-launched MCP child each spawned a
descendant. All four child processes denied host-positive auth/file/PID,
IPv4/IPv6, and Unix controls, had empty effective capabilities, no HA token
names, no DNS or Docker socket, and inherited the outer namespaces. The direct
command path's `dangerFullAccess` request remained inside Bubblewrap; its
allowlisted runtime metadata values and package-root scope were checked
without logging values. The test did not invoke provider auth, model listing,
inference, HA, or household data. It passes only those selected paths. It does
not cover every built-in/MCP child, the five broker tools, product egress, or a
deployed topology; the unwrapped auth-file leak is not resolved. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52168106368.json).

A local OrbStack ARM64 Compose run used stable Codex `0.180.0` from the
committed candidate lock (SHA-256
`fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`) with
Node `24.20.0` and npm `11.19.0`; installation used `npm ci --ignore-scripts`.
The 2026-12-27 rerun allowed three `registry.npmjs.org:443` CONNECTs and denied
none. The initialize RPC took 77.547 ms; MCP readiness took
10,158.846 ms, connected the exact five synthetic broker tools, and passed
selected Landlock ABI 10/seccomp child denials for synthetic auth, filesystem,
process creation/exec, network, and IPC after positive controls. It logged that
its own Bubblewrap sandbox could not create user namespaces; the external
wrapper enforced the child boundary. Peak CPU was 108.59%, peak memory was
639,002,214 bytes under limits of two cores, 805,306,368 bytes, and 64 PIDs.
No authentication, model turn, inference, HA, or household data was used.
Cleanup left zero project containers and networks. This is target-specific
no-model evidence, not all-child or deployment qualification. See the
[sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json).

Native Linux x64 run
[52173333264](https://github.com/vypdev/habitat/actions/runs/52173333264)
installed the same lock with `npm ci --ignore-scripts`, verified the x64
native package alias, passed 204 tests with one macOS-only skip, and connected
all five synthetic MCP tools. Selected auth-storage, filesystem, network, and
IPC denial checks passed under test-only Landlock/seccomp ABI 8. This does not
qualify all built-ins/descendants, process egress, or a Habitat deployment.
See the [sanitized x64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-lock-x64-52173333264.json).

Native x64 run [52176244994](https://github.com/vypdev/habitat/actions/runs/52176244994)
passed 209/210 tests with one macOS-only skip and passed a stable Codex
`0.180.0` outer Bubblewrap child slice from the exact committed package lock.
It checked a direct `command/exec` child, one App Server-launched synthetic
MCP child, and one descendant from each, with reachable synthetic host
controls for auth/file/PID, IPv4/IPv6, and Unix IPC denied inside the boundary.
The probe also checked environment, DNS, Docker socket, HA-token names,
namespace inheritance, and empty effective capabilities. It sent no model
catalog or turn request, used no auth or HA, and did not isolate runner process
egress. This is selected test-only containment evidence, not all built-ins,
the production guard, or deployment qualification. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52176244994.json).

PR synchronize run [52177392195](https://github.com/vypdev/habitat/actions/runs/52177392195)
on the documented head passed 209/210 standard-library tests with one
macOS-only skip and all 31 synthetic native x64 OpenSSH transport checks using
OpenSSH `10.2p1-2ubuntu3.8`. Its optional Codex runtime probes were skipped,
so this confirms the PR test path and transport slice, not App Server child
isolation or a supported deployment.

After pinning checkout, setup-python, and setup-node to immutable commit SHAs,
PR synchronize run [52178314364](https://github.com/vypdev/habitat/actions/runs/52178314364)
passed the same 209/210 standard-library suite and all 31 native x64 OpenSSH
checks on head `47d60add632faa8eaf66bb04c57e4a84edc22bab`. Its optional Codex
runtime probes remained skipped. The workflow has only `pull_request` and
`workflow_dispatch` triggers; it has no `push` trigger.

The same standard-library suite command,
`python3 -m unittest discover -s spikes/f0 -p 'test_*.py'`, passed locally on
Darwin arm64 / macOS 27.2.1 / Python 3.14.6 on 2026-12-27: 209 passed, one
Linux-only kernel-enforcement skip, 2.928 seconds. The first sandboxed run
could not bind synthetic loopback listeners; after the execution environment
granted local test binds, the complete suite passed. No external provider,
model turn, Home Assistant request, or household data was used.

Follow-up no-auth/no-model run
[52183814778](https://github.com/vypdev/habitat/actions/runs/52183814778)
passed selected `command/exec` and synthetic MCP child/grandchild paths under
outer Bubblewrap with stable Codex `0.180.0` from the exact committed lock.
It did not isolate runner process egress or establish all-child or deployment
qualification. Separately, read-only DNS, TCP/22, and repeated Ed25519 key-scan
checks from the user-provided HA Green session passed. Manual run
[52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222)
matched the observed fingerprint with the current native x64 runner's local
host key; no SSH authentication was attempted. This correlates the current
key but does not verify persistence across restart or a deployed Worker. See the
[x64 child artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52183814778.json)
and [sanitized HA reachability artifact](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json).
The 2026-12-28 local standard-library run passed 209 tests with one
Linux-only kernel-enforcement skip in 3.072 seconds after the sandboxed attempt
could not bind its synthetic loopback listeners.

Manual stable Codex run [52188851418](https://github.com/vypdev/habitat/actions/runs/52188851418)
passed 209/210 native Linux x64 standard-library tests with one macOS-only skip
and reproduced a built-in `command/exec` environment failure under outer
Bubblewrap: the child and grandchild retained a synthetic `ACCESS_TOKEN`
environment name, and the grandchild report was not received. Its synthetic
MCP child and grandchild removed the variable. No provider auth, model catalog,
inference, or HA was used. This confirms that an MCP child wrapper alone does
not establish environment containment for the built-in execution path. The
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-builtin-stable-x64-52188851418.json)
records boolean and variable-name findings only.

PR follow-up [52190720987](https://github.com/vypdev/habitat/actions/runs/52190720987)
passed 212/213 tests with one macOS-only skip. The temporary Codex environment
filter removed the synthetic `ACCESS_TOKEN` marker from direct child
environments and returned a grandchild report, but both built-in and MCP
children could read the App Server parent environment through procfs. This
confirms that filtering subprocess environments alone does not isolate a
secret held in the App Server environment. No auth, model, inference, or HA
was used. The result is a **FAIL** for that boundary; see the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-parent-env-stable-x64-52190720987.json).

PR run [52191539722](https://github.com/vypdev/habitat/actions/runs/52191539722)
passed 212/213 tests with one macOS-only skip. The direct `command/exec`
request asked for `readOnly` inside outer Bubblewrap but returned no child
report, and the probe did not safely classify the RPC error. The unwrapped
MCP child again read the parent App Server environment. No authentication,
model listing, inference, or HA was used. This leaves the normal Codex sandbox
unresolved; it does not establish that the sandbox failed. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-readonly-stable-x64-52191539722.json).

PR follow-up [52192171079](https://github.com/vypdev/habitat/actions/runs/52192171079)
passed 213/214 tests with one macOS-only skip. The `readOnly` `command/exec`
request returned a typed RPC result, but no parseable child report or RPC error
object. The unwrapped MCP child still read the App Server parent environment
and saw the fixed synthetic marker. The missing report's cause remains unknown;
this does not establish that the normal Codex sandbox failed. See the
[sanitized diagnostic](../spikes/f0/artifacts/app-server-outer-bwrap-readonly-diagnostic-stable-x64-52192171079.json).

PR run [52193435023](https://github.com/vypdev/habitat/actions/runs/52193435023)
passed 215/216 tests with one macOS-only skip. The temporary launcher called
`PR_SET_DUMPABLE=0` before replacing itself with Node. App Server still
exposed its environment through procfs, and the MCP child saw the synthetic
marker. Linux `execve` resets dumpability to 1 for an ordinary executable, so
the pre-exec setting cannot protect this runtime path. The direct `readOnly`
command result still had no parseable child report; no cause was captured.
See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-predumpable-stable-x64-52193435023.json).

PR run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790)
passed 214/215 tests with one macOS-only skip. Stable Codex `0.180.0`
initialized under outer Bubblewrap. `readOnly` command/exec returned exit code
1, empty stdout, and 210 stderr bytes in the fixed `sandbox_setup` category.
The nested Bubblewrap MCP launcher was registered, but `thread/start` did not
yield an ephemeral thread; no MCP status or tool-call was sent. The run did
not safely classify the thread-start response, so the cause is unknown. No
provider auth, model listing, inference, HA, or household data was used. This
is **FAIL** evidence for the tested direct child and no evidence for nested
MCP-child isolation. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52195303790.json).

PR run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081)
passed 215/216 tests with one macOS-only skip. Delaying the synthetic auth
file until after `thread/start` allowed the ephemeral thread to start, but the
`readOnly` built-in command still exited 1 with `sandbox_setup`, and App
Server did not report the nested MCP server connected. No MCP tool-call or
child report occurred. The launcher failure was not safely classified. No
provider auth, model listing, inference, HA, or household data was used. See
the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52197334081.json).

PR run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313)
passed 216/217 tests with one macOS-only skip. The synthetic thread started,
and the direct `readOnly` command again failed with `sandbox_setup`. MCP
status returned a typed row with runtime status `failed`; the probe version
did not project the schema's `toolsError` or count object-shaped tools, so no
safe launch cause was available. No tool-call or child report occurred. See
the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198108313.json).

PR run [52198666296](https://github.com/vypdev/habitat/actions/runs/52198666296)
passed 216/217 tests with one macOS-only skip. The MCP row reported
`runtimeStatus: failed`, a nonempty `toolsError`, and zero tools. Its fixed
category remained `other_or_unspecified`, so no cause was identified. The
`readOnly` direct command again failed with `sandbox_setup`; no MCP tool-call
or child report occurred. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198666296.json).

PR run [52199328150](https://github.com/vypdev/habitat/actions/runs/52199328150)
passed 216/217 tests with one macOS-only skip. The direct `readOnly` command
returned exit 1 with only `bubblewrap` and `namespace` markers. MCP status was
`failed` with zero tools; its nonempty `toolsError` had a `connection` marker
and remained `other_or_unspecified`. No MCP tool-call or child report
occurred. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52199328150.json).

PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760)
passed 216/217 tests with one macOS-only skip. The direct Bubblewrap probe and
the separate stable `0.180.0` App Server MCP-child probe passed selected
controls; the MCP child connected all five synthetic tools and passed selected
child and descendant checks. In that run, the Codex built-in `readOnly`
command still failed with exit 1 and `namespace_setup`, while the nested MCP
status row remained failed with zero tools. No auth, model listing, inference,
or HA was used. Runner process egress was not isolated. The complete child
isolation gate remains **FAIL**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).

PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
passed 216/217 tests with one macOS-only skip. The host reported AppArmor
enabled and unprivileged user-namespace restriction `1`; host `unshare` failed
while system Bubblewrap passed. Active AppArmor profiles were unreadable. The
custom MCP wrapper again passed selected synthetic controls, but the Codex
built-in `readOnly` command remained a `namespace_setup` failure. This does not
confirm AppArmor as the cause or close R-SEC-02. No auth, model listing,
inference, or HA was used. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

PR run [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) passed 216/217 standard-library tests with one macOS-only skip. Stable Codex `0.180.0` failed the standalone `codex sandbox -- /usr/bin/true` probe with exit 1, no stdout, and 496 stderr bytes projected to `namespace_setup`; the App Server `readOnly` command also failed with exit 1, no stdout, and 210 bytes in that category. Neither produced a child report. The nested MCP status reported failure and zero tools, while the independent direct Bubblewrap probe and custom MCP-child slice passed selected controls. No auth, model, inference, HA, or household data was used. Runner process egress was not isolated. This does not close R-SEC-02 or qualify a deployment; see the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json).

## Definition of Done

A capability is ready for its phase only after its owning SDD and versioned
contracts, requirements, and acceptance scenarios agree with the
implementation. Verify success, denial, failure, cancellation, recovery,
and migration paths as applicable. Review architecture dependencies,
credential handling, and privacy. Update relevant ADRs, documentation,
and catalog evidence. Record actual checks and unresolved limitations
for a human reviewer.

Before an eventual release:

- Verify the declared deployment and CPU architecture matrix with
  versioned, reproducible evidence. Smoke-test the published image by
  digest, including applicable import, GLB, backup, and restore flows.
- For each Linux x86_64 target, record the CPU model and instruction flags
  and complete protocol `initialize` with the exact pinned App Server binary;
  an architecture label or `--version` output alone is insufficient.
- Keep M15 and all household material outside Git and public tests.
  Run its acceptance checks only in the authorized private environment.
- Verify authentication, the scoped broker, runtime confinement, budgets,
  revocation, and cancellation on each enabled target. F0 evidence is
  required before enablement. F5 rechecks the populated adapter and
  credential boundary. Verify uncertain outcomes without duplicate effects.
- Check singleton and revision rules, manifests, pinned assets,
  independent instances, manual bindings, behavior profiles, and
  simulation where those features enter scope. Verify live operation
  with Codex stopped and zero Home Assistant writes in F1–F6.
- Confirm asset export exclusions, packaging, version compatibility,
  migration and rollback, dependency review, and maintainer authorization
  for release once the relevant delivery process is approved.

Latest native x64 diagnostic [52211693982](https://github.com/vypdev/habitat/actions/runs/52211693982) passed the standard-library suite and transport checks, then showed `codex sandbox -- /usr/bin/true` passing while the App Server built-in child exposed synthetic host/auth files and shared host namespaces. Its custom Bubblewrap MCP child denied selected controls but failed the environment allowlist and descendant check. No authentication, model listing, inference, or HA was used; runner process egress was not isolated. R-SEC-02 and F0 remain **FAIL / NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52211693982.json).

PR synchronize run [52213020128](https://github.com/vypdev/habitat/actions/runs/52213020128) repeated the same direct-child leak and MCP environment/descendant failures on the updated PR head. The standard suite, transport checks, and direct system Bubblewrap control passed; R-SEC-02 and F0 remain **FAIL / NO-GO**. See the [run-specific artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52213020128.json).

Native x64 run [52214589289](https://github.com/vypdev/habitat/actions/runs/52214589289) passed the selected nested Bubblewrap MCP child and descendant checks after tightening the allowlist. The built-in `command/exec` child continued to read synthetic auth/filesystem controls and share host namespaces. This is a narrow MCP-wrapper PASS and a built-in isolation **FAIL**; R-SEC-02 and F0 remain **NO-GO**. See the [run artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52214589289.json).

The exact stable `0.180.0` schema permits a `sandboxPolicy` but does not
include `permissionProfile`; the runtime marks `command/exec.permissionProfile`
experimental and rejects the legacy restricted-read policy shape. Therefore
the passing MCP wrapper checks do not qualify the runtime's built-in path or
replace per-platform isolation evidence. R-SEC-02 remains **FAIL / NO-GO**.

PR run [52218639249](https://github.com/vypdev/habitat/actions/runs/52218639249)
also selected the experimental named profile on native x64 stable `0.180.0`.
The built-in child failed before its report with the safe `bubblewrap_setup`
category, despite reachable IPv4, IPv6, and Unix positive controls. No denial
was observed. This leaves R-SEC-02 **FAIL / NO-GO**; see the
[sanitized profile result](../spikes/f0/artifacts/codex-stable-0.180.0-experimental-profile-x64-52218639249.json).
Same-run diagnostics found AppArmor enabled with unreadable profiles,
unprivileged user namespaces restricted, system Bubblewrap `0.11.1` present,
its namespace-marker control passing, and a separate user-namespace probe
failing. These observations are consistent with a Bubblewrap prerequisite
failure but do not prove causation. The tagged [Codex Linux sandbox
notes](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md)
describe Bubblewrap and user-namespace requirements; no host policy changed.

PR run [52230597586](https://github.com/vypdev/habitat/actions/runs/52230597586)
passed 237 standard-library tests with one macOS-only skip and all 31 native
x64 loopback OpenSSH checks. Its stable `0.180.0` outer-Bubblewrap direct
built-in child failed `namespace_setup` with no child report; a separate
synthetic MCP child passed selected checks with the five broker schemas. Both
manual HA-to-runner jobs were skipped. The run did not open SSH or access HA,
and the runner's process egress was outside the tested boundary. The selected
suite and transport checks pass, but R-SEC-02 remains **FAIL / NO-GO**. See
[F0 validation](f0-validation.md) and
[repository automation](../specs/repository-automation.md).

Follow-up PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086)
passed the standard suite and 31 native x64 OpenSSH checks. The new redacted
identity probe showed UID/GID classes within 32-bit range and full identity
maps, so upstream issue #71275's high-UID condition does not match. The direct
Codex built-in child still failed without a typed report; its outer-Bubblewrap
path failed `namespace_setup`. The custom MCP child passed selected controls,
but no full built-in isolation or HA-to-runner SSH session was established.
Runner process egress was not isolated. R-SEC-02 remains **FAIL / NO-GO**; see
the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52233882086.json).

Native OrbStack ARM64 stable `0.180.0` run passed exact package install and
App Server initialize, then failed `codex sandbox` and built-in `command/exec`
with `namespace_setup` and no child report; MCP status was `failed`. It used no
provider authentication, model listing, inference, or HA, and egress was
limited to the npm registry proxy. R-SEC-02 remains **FAIL / NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-builtin-child-arm64.json).

PR run [52238443220](https://github.com/vypdev/habitat/actions/runs/52238443220)
passed 239/240 native x64 standard-library tests and all 31 loopback OpenSSH
checks. The dynamic-only startup and selected custom MCP Bubblewrap checks
passed, but stable `0.180.0` produced no built-in child report under outer
Bubblewrap and failed `namespace_setup`. Both HA-to-runner jobs were skipped.
No auth, model listing, inference, or HA was used; runner process egress was
not isolated. R-SEC-02 remains **FAIL / NO-GO**. See the [sanitized result](../spikes/f0/artifacts/f0-pr-52238443220.json).

Manual run [52239982739](https://github.com/vypdev/habitat/actions/runs/52239982739) passed its 240-test synthetic suite (one macOS-only skip), but the one-shot HA-to-runner job failed before sshd startup because npm was absent from PATH. The PR workflow now sets up the pinned Node 24.20.0 toolchain before that runtime-install step. No SSH session or HA API request occurred, and the ephemeral key files were removed from HA Terminal. This attempt does not satisfy the HAOS external-worker check; no retry was made. See the [sanitized record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228.json).

PR run [52241284230](https://github.com/vypdev/habitat/actions/runs/52241284230) passed its native x64 synthetic suite and loopback OpenSSH slice and verified Node 24.20.0/npm 11.19.0 with a successful locked Codex install. The HA-only job was skipped. Stable `0.180.0` built-in child isolation still failed, so R-SEC-02 and F0 remain **FAIL / NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52241284230.json).

The temporary forced-command launcher now uses an atomic claim so a second SSH
session cannot start another App Server during the probe window. Seven focused
unit tests passed, including repeated invocation rejection. No sshd/HA session
was run after this source change; R-SEC-03 transport qualification remains
open.

PR run [52243320823](https://github.com/vypdev/habitat/actions/runs/52243320823) passed 241/242 native x64 tests with one macOS-only skip. The concurrent one-session claim test passed on the runner. Local OpenSSH checks passed, but stable Codex built-in child isolation still failed and the HA-only jobs were skipped. The result does not qualify HAOS transport or R-SEC-02; F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52243320823.json).

Native x64 PR run [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849)
passed 241/242 standard-library tests (one macOS-only skip) and all 31 local
OpenSSH checks. Stable `0.180.0` dynamic-only startup and selected custom MCP
Bubblewrap checks passed, but the built-in child failed before a boundary
report. HA-to-runner jobs were skipped. R-SEC-02 remains **FAIL**, HAOS R-SEC-03
remains **BLOCKED**, and F0 remains **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/f0-pr-52247920849.json).

Manual run [52251112170](https://github.com/vypdev/habitat/actions/runs/52251112170)
passed 241/242 native x64 synthetic tests (one macOS-only skip) and installed
locked Codex `0.180.0`. The runner's port-2222 bind preflight failed with
`temporary_ssh_port_unavailable` before sshd started. HA received no SSH
endpoint or App Server RPC; runtime cleanup passed, and HA Terminal confirmed
the ephemeral key files were removed and the port closed. R-SEC-03 remains
**BLOCKED** for HAOS and F0 remains **NO-GO**. See the
[sanitized attempt record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-03.json).

To improve the runner diagnosis without exposing a service, PR run
[52252966217](https://github.com/vypdev/habitat/actions/runs/52252966217)
bind-checked ports 2222 and 2223 and closed each socket immediately. Port 2222
was in use; 2223 was locally bindable. The probe emitted only fixed categories,
never called `listen()`, and made no remote connection. The x64 suite passed
247/248 tests (one macOS-only skip) and all 31 local OpenSSH checks passed;
stable Codex built-in isolation still failed. The complete local suite later
passed 252 tests (251 passed; the raster-rendering test skipped because macOS
`sips` was unavailable) on macOS ARM64/Python 3.14.6 in 2.990 seconds after
permitting loopback for the existing synthetic HTTP tests. See the
[sanitized port preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228.json).

The one-shot approved dispatch [52268906659](https://github.com/vypdev/habitat/actions/runs/52268906659) later repeated the test on port 2222. Its native x64 suite passed 251/252 tests (one macOS-only skip), but the local bind again failed with `temporary_ssh_port_in_use` before sshd startup. HA made no SSH connection or App Server RPC. Runner cleanup passed; HA confirmed the key files were removed, port 2222 closed, and no SSH process remained. R-SEC-03 stays **BLOCKED** and F0 stays **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-05.json).

Manual run [52270556359](https://github.com/vypdev/habitat/actions/runs/52270556359) ran the bind-only preflight on native x64 and passed 251/252 tests (one macOS-only skip). Port 2222 was in use and 2223 locally bindable on the selected runner instance; neither socket listened, and the HA SSH and identity jobs were skipped. This result does not prove HA reachability or availability on other runner instances. R-SEC-03 stays **BLOCKED** and F0 stays **NO-GO**. See the [sanitized preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228-manual-02.json).

Stable Codex `0.180.0` was also probed on four distinct native x64 `vypdev` runner names. The same AppArmor/user-namespace settings and built-in `namespace_setup` failure appeared on each; this does not establish a direct cause or cover every runner in the group. The evidence is in the [runner comparison artifact](../spikes/f0/artifacts/f0-vypdev-x64-runner-namespace-pool-20261228.json). R-SEC-02 remains **FAIL**.

Source review of the exact `rust-v0.180.0` Linux sandbox contract confirms
that filesystem-restricted execution depends on Bubblewrap and seccomp; the
legacy Landlock mode cannot isolate App Server Unix sockets. This does not
explain the sampled runners' nested namespace failure. The custom
Landlock/seccomp wrapper evidence remains partial and cannot satisfy the
built-in child gate. See the [tagged upstream contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md).

The corrected 2026-12-28 OrbStack ARM64 guard preflight passed 109/109
synthetic checks. It installed IPv4/IPv6 default-DROP before Worker creation
and reinstalled it after guard restart; reachable Core/HA/LAN and internal-DNS
controls were checked before policy, and Worker peer plus DNS-resolved SSRF
probes stayed blocked before startup, after guard failure, and after restart.
Link-local metadata was denied before startup. The Worker had no
`NET_ADMIN`, Docker socket, or privileged mode. Provider egress and either
supported deployment remain unqualified. See the
[sanitized artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228.json).

A disposable OrbStack Ubuntu 24.04.5 ARM64 VM later passed stable Codex
`0.180.0` initialize-only stdio startup and a direct no-inference App Server
`command/exec` child with `sandboxPolicy: readOnly`. The child's `kill -0` parent-PID probe and connection to
a reachable-before-confinement synthetic IPv4 loopback listener were denied,
but it read a synthetic `auth.json` outside its workspace and inherited a
synthetic `OPENAI_API_KEY` environment marker. The selected PID and network controls are
**PASS**; credential isolation is **FAIL**. A clean `env -i` initialize-only
launch passed, but does not demonstrate authenticated tool-child isolation.
No provider authentication, model listing, inference, HA, or household data
was used. This is not deployment qualification. See the
[sanitized VM artifact](../spikes/f0/artifacts/codex-stable-0.180.0-orbstack-vm-arm64-20261228.json).

A subsequent stable `0.180.0` ARM64 no-auth probe used the ordinary configured default profile `f0-isolation` and a four-name App Server environment allowlist. The checked-in script passed: one direct `command/exec` child could not read the synthetic auth file under `CODEX_HOME`, did not inherit the synthetic provider-key variable, and exited 0. This targeted auth-storage and environment check passes for that child only. It does not cover all built-ins/MCP descendants, network and guard recovery, or a supported deployment. R-SEC-02 and F0 remain **FAIL / NO-GO**. See the [sanitized observation](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-arm64-20261228.json) and [reproducer](../spikes/f0/codex_stable_default_profile_auth_probe.py).

Manual native x64 run [52286683945](https://github.com/vypdev/habitat/actions/runs/52286683945) repeated the exact checked-in probe with Codex `0.180.0`, Node `24.20.0`, and Python `3.11.17`. The suite ran 252 tests with one macOS-only skip and no failures. The profile was active, the direct child could not read synthetic auth storage, and the child environment lacked the provider-key marker. Runner process egress was not isolated; provider auth, model listing, inference, and HA access were false, and HA jobs were skipped. This is a targeted native x64 direct-child **PASS**, not full isolation or deployment qualification; R-SEC-02 and F0 remain **FAIL / NO-GO**. See the [sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-x64-52286683945.json).

The broader default-profile matrix passed on the disposable OrbStack ARM64 VM: one `command/exec` child, one nested-Bubblewrap MCP child, and one descendant for each passed the selected synthetic controls under outer Bubblewrap. The direct child could read its parent procfs environment, but the inspected names were allowlisted and excluded the synthetic access-token name and checked HA-token names; no values were recorded. This result is targeted ARM64 diagnostic evidence and does not qualify every built-in/MCP child or the product guard. The final native x64 matrix dispatch passed the 259-test suite (one macOS-only skip) but received RPC `-32603 / namespace_setup` from `thread/start` before it created a thread or launched a `command/exec` or MCP child, so it provides no x64 child-boundary evidence. R-SEC-02 remains **FAIL** and F0 **NO-GO**. See the [ARM64 matrix artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-arm64-20261228.json) and the [sanitized x64 diagnostic artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-x64-52293348565.json).

Manual x64 run [52355596846](https://github.com/vypdev/habitat/actions/runs/52355596846) installed exact Codex `0.181.0-alpha.33` and completed the package/license snapshot, but the test harness failed its own environment allowlist before App Server execution. `HABITAT_F0_EXPECTED_CODEX_VERSION` was set in the Bubblewrap environment and absent from the expected-name set. No RPC or alpha runtime result exists. The synthetic suite passed 275/276 with one macOS-only skip; cleanup passed. Runner process egress was not isolated. The harness allowlist and regression test are corrected locally; its focused module passed 38/38 and the full local suite passed 275/276 with one macOS-only skip. The one-shot alpha authorization is consumed. R-SEC-02 remains **FAIL** and F0 **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52355596846.json) and [local suite result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-alpha-allowlist-fix.json).

Container-runtime follow-up on OrbStack ARM64 found that the Docker default seccomp profile blocks Bubblewrap user-namespace creation. Temporary syscall allowances allowed a minimal no-proc run, while proc mounting still failed; independently removing seccomp or AppArmor did not resolve that mount. This is **FAIL** evidence for the tested container setup and does not identify a safe policy. Standalone Compose remains unqualified; do not promote the temporary profiles. See [F0 validation](f0-validation.md) and the [sanitized diagnostic](../spikes/f0/artifacts/bwrap-container-seccomp-diagnostic-arm64-20261228.json).

On 2026-12-28 the full standard-library suite passed 259 tests on macOS 27.2.1 / ARM64 / Python 3.14.6: 258 passed and one Linux-only kernel test was skipped in 3.012 seconds. The initial sandboxed run could not bind synthetic `127.0.0.1` listeners; rerunning the same suite with loopback permission passed. This is local synthetic evidence only, not Linux x64 or deployment qualification. See the [sanitized suite result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-3ff3db6.json).

Manual dispatch [52305523546](https://github.com/vypdev/habitat/actions/runs/52305523546) passed 259 synthetic tests on native Linux x86_64/Python 3.11 (258 passed, one macOS-only skip) and installed the locked stable runtime. The one-shot HA SSH probe failed before listener startup because runner port `2222` was in use. No SSH or App Server RPC occurred; runner and HA key cleanup passed. R-SEC-03 remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-07.json).

The one approved follow-up dispatch [52323225106](https://github.com/vypdev/habitat/actions/runs/52323225106) passed 269/270 native x64 synthetic tests (one macOS-only skip), installed the locked Codex `0.180.0` runtime, and then failed closed because runner port `2222` was occupied. `sshd` did not start; HA did not scan or pin a host key, authenticate, create an SSH session, or send App Server RPC. Runner runtime cleanup and HA Terminal key cleanup passed, and the port was closed afterward. No retry or alternate port was attempted. This leaves HAOS transport **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-08.json).

Manual dispatch [52309947557](https://github.com/vypdev/habitat/actions/runs/52309947557) passed the 262-test synthetic suite (one macOS-only skip) and inventoried the exact locked stable Codex `0.180.0` Linux x64 package plus its bundled notice metadata. All 38 package source-manifest hashes matched; the report records the two installed package manifests, toolchain versions, and seven voice license-file hashes. This improves runtime provenance evidence but does not close license reconciliation, redistribution, base-image dependency closure, child isolation, or deployment gates. See the [sanitized inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52309947557.json).

Manual follow-up [52626300202](https://github.com/vypdev/habitat/actions/runs/52626300202) on commit `b24b1829171c60e5d6ea598a027d605892319150` passed the 282-test native Linux x64 synthetic suite and the exact stable `0.180.0` package inventory job. The locked install used Node `24.20.0`, npm `11.19.0`, and `npm ci --ignore-scripts`; two of seven lock records were installed and all 38 x64 bundle source-manifest hashes matched. The report hashes the bundled voice notice and seven license files. No provider auth, model listing, inference, HA, or household data was used. This remains a metadata snapshot, not legal review, notice reconciliation, redistribution approval, base-image dependency closure, child isolation, or deployment qualification. See the [sanitized follow-up inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52626300202.json).

Manual dispatch [52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276) passed 266/267 synthetic tests on native Linux x86_64 / Python 3.11.17 (one macOS-only skip). Bubblewrap 0.11.1 passed direct and unprivileged outer-boundary checks; nested Bubblewrap then exited 1 with 210 stderr bytes projected to `namespace_setup`, while effective capabilities inside the outer boundary were empty. The probe did not start Codex, use auth, request a model, infer, access HA, or request external network; runner process egress was not isolated. This is diagnostic evidence for a nested namespace failure, not a cause attribution or child-isolation pass. R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52314297276.json).

The follow-up dispatch [52321980975](https://github.com/vypdev/habitat/actions/runs/52321980975) passed 269/270 native Linux x86_64 synthetic tests with one macOS-only skip. The sanitized mount summary reported one normal `/proc` mount, no proc submounts, and none of the seven checked overmounts. Nested Bubblewrap still exited 1 with 210 stderr bytes classified as `namespace_setup`; the bounded errno projection had no match. Raw stderr and mountinfo were not retained. Codex, auth, model listing, inference, HA access, and external network requests were absent, while runner process egress remained outside this diagnostic's isolation. This does not establish the namespace failure's cause or qualify child isolation. R-SEC-02 remains **FAIL** and F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52321980975.json).

The latest native x64 nested-Bubblewrap diagnostic [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312) passed direct and outer controls, but all seven inner variants failed with `namespace_setup`, including user namespace alone without proc. The errno remains unknown. Stable Codex [52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325) completed App Server initialization but failed at `thread/start` with `namespace_setup`, before a thread or child started. These are **FAIL** results for tested startup paths, not passes for AC-52 or AC-59. The one approved HAOS transport attempt was cancelled before runner assignment; no endpoint, SSH session, or RPC was observed. Upstream tag comparison identified a plausible alpha code change but no runtime validation. R-SEC-02 remains **FAIL**, HAOS R-SEC-03 **BLOCKED**, and F0 **NO-GO**; see the [detailed evidence](f0-validation.md) and [sanitized diagnostic](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

On 2026-12-28, the locked stable Codex `0.180.0` CLI generated its stable App Server JSON schemas in a disposable directory. All 335 default schema files matched the checked-in default schemas byte-for-byte, including the v2 bundle hash. The four experimental overlay files were not included in the comparison. This verifies version alignment of the default schema surface only; stable runtime isolation remains **FAIL** and the Agent Worker is not qualified. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-schema-compatibility-arm64-20261228.json).

Manual run [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) passed 270/271 native Linux x64 synthetic tests (one macOS-only skip; Python 3.11.17; 2.680 seconds) and installed locked stable Codex `0.180.0`. The approved one-shot HA SSH job failed closed at the runner's port-`2222` bind preflight (`temporary_ssh_port_in_use`); sshd never started. HA did not connect, pin a host key, authenticate, or send an App Server RPC. Runner cleanup and HA one-use key-file removal passed. The workflow log echoed only the ephemeral public key. No provider auth, inference, HA API, or household data was used; no retry or alternate port was attempted. HAOS transport remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

A follow-up diagnostic change adds a fixed, path-free Bubblewrap stderr signature alongside the existing category. Ten focused unit tests and the complete local suite passed (271/272; one Linux-only kernel check skipped) on macOS 27.2.1 / ARM64 / Python 3.14.6. The signature has not been observed on native x64 yet. The known x64 result remains **FAIL**: the direct and outer probes pass while all seven inner variants return `namespace_setup`. Codex issue [#48681](https://github.com/openai/codex/issues/48681) reports a similar nested failure under an Ubuntu `unpriv_bwrap` profile, which is a hypothesis for this runner and not confirmation. The Agent Worker stays disabled and F0 remains **NO-GO**. See the [sanitized suite result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-272.json).

A later 2026-12-29 native ARM64 stable `0.180.0` run passed 61 outer checks, one default-profile built-in command child and its descendant, and one synthetic MCP child and its descendant. It completed without a model catalog or turn; the direct MCP tool call was probe-originated. This is selected ARM64 child evidence, not proof for every built-in/MCP route, all five broker tools from a model, process egress, or a product deployment. It does not explain the earlier ARM64 `executable_missing` result or change the native x64 `namespace_setup` **FAIL**. R-SEC-02 stays **FAIL**, HAOS **BLOCKED**, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-followup-20261229.json) and [F0 validation](f0-validation.md).

Manual native x64 dispatch [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) later passed Codex `0.181.0-alpha.33` through only `initialize`, `initialized`, and `thread/start`, with all 41 reported probe checks true. The ephemeral dynamic-only thread received the five synthetic broker schemas. It used no provider auth, model catalog, turn, tool child, or HA; runner process egress was not isolated. This supersedes the earlier harness failure as the latest alpha startup evidence, without changing the stable `0.180.0` pin or resolving x64 stable child isolation. R-SEC-02 remains **FAIL** and F0 **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52591229626.json).

Manual no-auth run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on commit `835e25759a917788a56189ea303b30e1946ff391` passed the native Linux x86_64 synthetic suite: 282 tests, 281 passed and one macOS-only skip, in 2.434 seconds on Python `3.11.17`. Bubblewrap `0.11.1` passed the direct and outer-boundary checks. Host `unshare --user --map-root-user /usr/bin/true` and the same command inside the outer boundary both exited 1 with `EPERM`; the host and inner snapshots reported `apparmor_restrict_unprivileged_userns=1` and `unprivileged_userns_clone=1`. All seven nested Bubblewrap variants, including user namespace alone without proc, failed with the fixed `namespace_setup` / `user_namespace_permission_denied` projection. The outer child had empty effective capabilities and the bounded mount summary showed no checked proc overmounts. The runner did not run Codex, provider authentication, model listing, inference, HA, or external requests; it changed no host policy, retained no raw stdout/stderr, and had no process egress guard. The observations support a nested user-namespace restriction on this sampled runner but do not prove that AppArmor or either sysctl caused Codex `0.180.0`'s failure. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual run [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed native Linux x86_64 synthetic tests (282 total, one macOS-only skip) and the approved alpha `thread/start` slice. The `0.181.0-alpha.33` probe passed 41 selected boundary checks, with no provider auth, model catalog, turn, tool child, or HA access; process egress was not isolated. This supports that specific alpha startup case only. R-SEC-02 remains **FAIL**, HAOS transport remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json).

Official Codex source comparison shows `0.181.0-alpha.33` includes a guarded `deny_read` mask change absent in stable `0.180.0`. The alpha startup passes and earlier stable `namespace_setup` failure make the change a plausible lead only; stable failure run 52325691325 and alpha runs 52591229626 and 52660866430 recorded ubuntu-runner-3; alpha run 52613192760 recorded ubuntu-runner-2. The same-runner-name results are not a controlled same-host A/B, and neither exact cause nor child-boundary behavior is established. Keep the stable x64 child-isolation result **FAIL** and F0 **NO-GO**. See the [source comparison artifact](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).

On 2026-12-29, the 282-test standard-library suite passed in OrbStack ARM64's cached F0 image (281 passed, one macOS-only raster skip) with container networking disabled, a read-only root and workspace, UID 65534, and all capabilities dropped. No provider auth, inference, HA, or external traffic was used. This verifies the synthetic suite in that container only; the F0 runtime and deployment gates remain open. See the [sanitized run artifact](../spikes/f0/artifacts/f0-unit-suite-orbstack-arm64-20261229-noegress.json).

Manual stable x64 follow-up [52627455548](https://github.com/vypdev/habitat/actions/runs/52627455548) passed all 282 native Linux x64 synthetic tests (281 passed, one macOS-only skip; Python 3.11.17) and initialized stable Codex `0.180.0` under outer Bubblewrap. The ephemeral dynamic-only thread started; the `readOnly` built-in `command/exec` exited 1 with 210 stderr bytes classified `namespace_setup`, before child evidence. The nested MCP status was failed with zero tools and a 606-byte `process_or_transport` summary. Host-side synthetic controls were reachable, the synthetic auth file was removed, and no provider auth, model catalog, turn, inference, or HA access occurred. Runner egress was not isolated. This is **FAIL** evidence for the tested built-in/MCP child path; it does not identify the exact Bubblewrap operation or qualify any child boundary. Keep R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-outer-bwrap-builtin-x64-52627455548.json).

The 2026-12-29 stable ARM64 image smoke passed two clean builds with an identical image config digest, the 285-test synthetic suite (one macOS-only skip), and `initialize`/`initialized` only under `network=none`. The image and package locks are recorded in the F0 artifact. This verifies runtime packaging and protocol startup for the local ARM64 slice, not child isolation, provider egress, model turns, or either deployment. R-SEC-02 remains **FAIL** and F0 remains **NO-GO**. See [F0 validation](f0-validation.md).

A 2026-12-29 stable ARM64 OpenSSH prototype rerun passed 109 selected synthetic checks for fixed-command key-auth SSH, single-home pairing, rotation/revocation, guard default-DROP behavior through restart, selected process restrictions, and initialize plus dynamic-only thread startup. It used no model inference, provider auth, real HA, or household data. The test-only broker and job stores do not qualify product Core integration, and the App Server child policy denied child processes, so the result does not cover MCP descendants. R-SEC-02 remains **FAIL** and the deployment gates remain open. See [F0 validation](f0-validation.md#stable-codex-openssh-prototype-follow-up-2026-12-29).

Manual run [52639393189](https://github.com/vypdev/habitat/actions/runs/52639393189) on commit `ec462156b80b209ff5da429f76cea1fc7d85d7fc` passed the 286-test native Linux x86_64 synthetic suite (285 passed, one macOS-only skip; 2.404 seconds) and all 41 selected outer-Bubblewrap checks for Codex `0.181.0-alpha.33`. Only initialize, initialized, and ephemeral thread/start ran; the five synthetic broker schemas were confirmed and no model, turn, tool child, provider authentication, HA, or household data was used. The exact seven-record npm package graph and bundled notice metadata were captured; package retrieval used `registry.npmjs.org`, while runner process egress was not isolated. This is a bounded alpha startup pass only. It does not resolve stable `0.180.0`'s built-in `namespace_setup` failure or qualify every child or deployment. Keep R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52639393189.json).

### F0 evidence update (2026-12-30)

Native Linux x64 manual run [52644993168](https://github.com/vypdev/habitat/actions/runs/52644993168) passed 286 standard-library tests (285 passed; one macOS-only skip; Python `3.11.17`). It is suite evidence only. The following one-shot HA Green transport run [52646163859](https://github.com/vypdev/habitat/actions/runs/52646163859) also passed the suite, but its temporary listener expired after 360 seconds before HA Terminal verified the host key. No SSH session or App Server RPC occurred; HA and runner cleanup passed. The transport gate remains **BLOCKED** for HAOS. On Darwin ARM64 / Python `3.14.6`, the full suite ran 286 tests with 284 passes, one skip, and one unresolved synthetic HTTP subprocess startup timeout; the focused OpenSSH protocol module passed 20/20. These results do not qualify App Server child isolation or either deployment. Keep the Worker disabled and F0 **NO-GO**. See [F0 validation](f0-validation.md), the [HA attempt](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-01.json), and the [Darwin suite record](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261230.json).

The OrbStack ARM64 test host could not be restored on 2026-12-30: the installed bundle failed strict signature verification, and the authorized Homebrew reinstall paused on an interactive administrator-password requirement while removing a stale Docker symlink. No VM or container test ran. The local ARM64 deployment gate remains **BLOCKED** pending the user completing reinstall; this is not a worker isolation result. See the [sanitized availability record](../spikes/f0/artifacts/orbstack-arm64-availability-20261230.json).

Manual native x64 run [52652794526](https://github.com/vypdev/habitat/actions/runs/52652794526) passed 286 synthetic suite tests (285 passed; one macOS-only skip) and all 41 selected outer-Bubblewrap checks for Codex `0.181.0-alpha.33` through `initialize`, `initialized`, and ephemeral `thread/start`. The probe used a synthetic token marker and auth fixture, with no provider authentication, model catalog, turn, tool child, or HA access. This is a bounded startup pass, not a stable pin change or complete child/deployment gate. Stable `0.180.0` remains pinned; R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52652794526.json).

Manual run [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838) passed the native x64 synthetic suite, then the native ARM64 Docker job stopped before image build because the runner could not find the `docker` executable. No Docker daemon, Compose runtime, Codex RPC, auth, model, inference, or HA activity was observed. This leaves standalone ARM64 deployment **BLOCKED** pending repair of the runner's Docker/OrbStack setup; it supplies no runtime or isolation result. See the [sanitized run artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).

Manual run [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430) on commit `f745d373b73470b2bac3b3c8230b7668a10e9c82` passed the 287-test native Linux x64 synthetic suite (286 passed, one macOS-only raster skip; Python `3.11.17`; 2.566 seconds) and one no-auth alpha `thread/start` probe. Exact Codex `0.181.0-alpha.33` on Node `24.20.0` and Bubblewrap `0.11.1` sent only `initialize`, `initialized`, and ephemeral `thread/start`; initialization took 135.354 ms and the exact five synthetic broker schemas were confirmed. All 41 selected outer-Bubblewrap checks passed, including synthetic auth-file, environment, filesystem, PID, IPC, and IPv4/IPv6 boundary controls. No model catalog, turn, tool child, provider auth, or HA was used. Runner process egress was not isolated during npm retrieval. This is a bounded alpha startup pass, not evidence that stable `0.180.0`'s built-in `namespace_setup` failure is fixed, not complete child isolation, and not a deployment qualification. Stable `0.180.0` remains pinned; R-SEC-02 stays **FAIL** and F0 stays **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52660866430.json).

Manual x64 run [52662807771](https://github.com/vypdev/habitat/actions/runs/52662807771) passed 286/287 synthetic tests and the direct/outer Bubblewrap controls. All seven nested variants failed with user_namespace_permission_denied; host and in-outer namespace probes returned EPERM. The sampled AppArmor restriction is not confirmed as the cause of Codex stable 0.180.0's failure. No Codex or deployment gate passed in this run. Keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, and F0 **NO-GO**; see the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52662807771.json).

Read-only `ha supervisor info` confirmed Supervisor `2026.12.4` / `aarch64`,
healthy and supported, with no Supervisor update available. The existing UI
record identifies HAOS `18.4` and Core `2026.12.3` (latest listed `2026.12.4`).
It made no updates or restarts and read no device or entity state. Version
identification does not qualify the external Worker; HAOS remains **BLOCKED**.
See the [existing UI inventory](../spikes/f0/artifacts/home-assistant-about-readonly-20261230.json)
and [sanitized Supervisor follow-up](../spikes/f0/artifacts/home-assistant-supervisor-readonly-20261230.json).

Manual run [52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955)
passed the 287-test native x64 synthetic suite (286 passed, one macOS-only
skip) and the one authorized no-auth `0.181.0-alpha.33` initialize,
initialized, and ephemeral thread/start probe under outer Bubblewrap. The five
synthetic broker schemas and all 41 selected checks passed. There was no
provider auth, model catalog, turn, tool child, or HA access; npm retrieval
used the exact registry host while runner process egress was not isolated.
This remains bounded alpha startup evidence and does not qualify stable
`0.180.0` built-in child isolation or either deployment. Stable remains
pinned, R-SEC-02 **FAIL**, HAOS **BLOCKED**, and F0 **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json).

Manual run [52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429)
passed 286/287 native x64 synthetic tests. The one authorized temporary
HA-to-runner listener started on port 2223, but HA Terminal could not reach the
port and received no SSH host key. The host key was not pinned; no SSH session
or App Server RPC ran. Both runner and HA temporary state were cleaned up. This
does not pass the HAOS transport scenario; R-SEC-02 remains **FAIL**, HAOS
remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized attempt
artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-02.json)
and [F0 validation](f0-validation.md).

The latest approved native x64 alpha probe [52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345) passed 286/287 synthetic tests, then failed `command/exec` at `namespace_setup`. MCP status was failed with zero tools and no child/grandchild report. The job used no provider auth, model catalog, turn, model-originated tool call, or HA access; cleanup passed and runner process egress was not isolated. This is **FAIL** evidence for the tested child path, not an isolation pass. Keep stable `0.180.0` pinned, R-SEC-02 **FAIL**, HAOS **BLOCKED**, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52674876345.json).

The HA Green read-only port follow-up reached the existing `ubuntu.runner` TCP/22 service; TCP/2222 and TCP/2223 did not respond within two seconds. That check made no key scan or SSH authentication attempt and changed no HA or runner state. A later one-key `ssh-keyscan` observation on port 22 returned the same Ed25519 fingerprint as the prior HA observation, which had matched a runner-local host key in workflow run 52186776222. The endpoint was not compared with the current runner instance; no authentication or SSH session was attempted. Any restricted-key test still needs the daemon's effective authorized-keys path and separate run-specific approval. See the [port record](../spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230-02.json), [host-key continuity artifact](../spikes/f0/artifacts/home-assistant-worker-hostkey-continuity-20261230.json), and [current target matrix](f0-validation.md#f0-gate-status-by-target).

Manual run [52679639301](https://github.com/vypdev/habitat/actions/runs/52679639301) passed 286/287 native Linux x64 synthetic tests (one macOS-only skip; Python `3.11.17`; 2.544 seconds). Its sole selected optional probe was the no-auth ARM64 startup preflight. The native macOS ARM64 host had no Docker CLI in inherited `PATH`, `~/.orbstack/bin`, or `~/.docker/bin`; no Docker server, Compose, image build, or App Server runtime was checked. No provider auth, model, inference, or HA was used. This is suite and host-availability evidence only; R-SEC-02 remains **FAIL**, standalone ARM64 and HAOS remain **BLOCKED**, and F0 remains **NO-GO**. See the [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52679639301.json) and [ARM64 preflight artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52679639301.json).

Manual alpha run [52682208331](https://github.com/vypdev/habitat/actions/runs/52682208331) passed the native x64 synthetic suite and its one authorized no-auth alpha startup slice: `initialize`, `initialized`, and ephemeral `thread/start`, with all 41 selected outer-Bubblewrap checks passing. It supplied the five synthetic broker schemas but ran no turn or tool child. This is not child-isolation or deployment evidence. The following manual run [52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974) passed 286/287 x64 tests, then its native ARM64 preflight stopped because `apple-silicon-runner-2` had no Docker CLI in the four searched standard paths. It did not query a daemon or start Compose. R-SEC-02 remains **FAIL**, standalone ARM64 and HAOS remain **BLOCKED**, and F0 remains **NO-GO**. See the [alpha artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52682208331.json), [ARM64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json), and [F0 validation](f0-validation.md).

Manual run [52687616484](https://github.com/vypdev/habitat/actions/runs/52687616484) completed the read-only runner SSH policy preflight. `sshd -T` failed with the fixed `host_key_read_unavailable` category, leaving effective `sshd` settings unknown. The two default-path key-file metadata candidates were absent and were explicitly labeled as unverified defaults. The probe did not read or write key material, contact HA, attempt SSH, or change runner service state. This is **INCONCLUSIVE** preflight evidence; it does not qualify R-SEC-03 or HAOS transport. See the [sanitized result](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230.json) and [F0 gate matrix](f0-validation.md#f0-gate-status-by-target).

The follow-up read-only policy run [52689058528](https://github.com/vypdev/habitat/actions/runs/52689058528) tried both unprivileged `sshd -T` and a `sudo -n` fallback. Both exited 1; the fallback remained in the safe `other` category, so no effective sshd policy was established. No key content, SSH connection, HA API, or service change occurred. This remains **INCONCLUSIVE** and does not qualify R-SEC-03. See the [sanitized artifact](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230-02.json).

Current-branch native x64 run [52695797883](https://github.com/vypdev/habitat/actions/runs/52695797883) passed 287/288 synthetic tests (one macOS-only skip; Python `3.11.17`; 2.585 seconds). Its one approved `0.181.0-alpha.33` startup probe passed all 41 selected outer-Bubblewrap checks on `ubuntu-runner-3`, sending only `initialize`, `initialized`, and ephemeral `thread/start` and confirming the five synthetic broker schemas. It used no provider auth, model catalog, turn, tool child, or HA; runner process egress was not isolated during npm retrieval. This does not resolve stable `0.180.0`'s `namespace_setup` child failure or qualify all children or either deployment. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52695797883.json) and [F0 validation](f0-validation.md).

Current-head alpha child run [52700796796](https://github.com/vypdev/habitat/actions/runs/52700796796) passed 287/288 native Linux x64 synthetic tests (one macOS-only skip; Python `3.11.17`; 2.585 seconds). Exact alpha `0.181.0-alpha.33` installed from `registry.npmjs.org` with lifecycle scripts disabled and its seven-record package inventory verified 38/38 bundle hashes. `thread/start` succeeded, but built-in `command/exec` failed at `namespace_setup`; MCP returned failed/zero tools and no child or grandchild report. No provider authentication, model catalog, turn, HA, or household data was used; runner process egress was not isolated. This is **FAIL** evidence for the tested child path and does not qualify the alpha or a deployment. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52700796796.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52700796796.json).

Manual ARM64 follow-up [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996) passed the 288-test native x64 synthetic suite (287 pass; one macOS-only skip; 2.398 seconds), then confirmed a native Darwin ARM64 host but stopped because `apple-silicon-runner-1` had no Docker CLI in the four searched standard paths. It did not query a daemon, build an image, start Compose or Codex, or test the registry proxy. Cleanup passed; no auth, inference, HA, or household data was used. This is **BLOCKED** environment evidence, not runtime isolation evidence. Standalone ARM64 remains unqualified, R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [ARM64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52702152996.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52702152996.json).

A separate local-host OrbStack recovery attempt verified the exact ARM64 DMG checksum, but macOS rejected the mounted app bundle at code-signature verification and LaunchServices returned `kLSNoExecutableErr`. Homebrew could not reinstall because the global Docker link required interactive `sudo`; no password or system change occurred. The temporary DMG was removed and no runtime or Docker request ran. This is local-host availability evidence only, not a result from the `vypdev` runner or a deployment pass. See the [sanitized artifact](../spikes/f0/artifacts/orbstack-local-launch-preflight-20261230.json).

Manual host-only namespace diagnostic [52705718040](https://github.com/vypdev/habitat/actions/runs/52705718040) passed direct and outer Bubblewrap controls, while host and inner unprivileged user-namespace probes failed with `EPERM` and all seven nested Bubblewrap variants failed at `user_namespace_permission_denied`. The sampled `apparmor_restrict_unprivileged_userns` value was `1`, and the inner profile category was `unpriv_bwrap`, but host profiles were unreadable, so AppArmor causality is not proven. The run did not start Codex, change policy, use auth/inference/HA, or request external network. This strengthens the sampled-runner environment diagnosis but does not establish a Codex child-isolation pass or close R-SEC-02/F0. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52705718040.json).

Current-head alpha child run [52707333584](https://github.com/vypdev/habitat/actions/runs/52707333584) on native Linux x64 passed 287/288 synthetic tests (one macOS-only skip; Python 3.11.17; 3.350 seconds). Exact alpha `0.181.0-alpha.33` installed with lifecycle scripts disabled; its seven-record package graph and 38/38 bundled source-manifest hashes verified. `thread/start` succeeded, but `command/exec` failed at `namespace_setup`; MCP returned failed/zero tools with no child or grandchild report. No provider auth, model catalog, turn, HA, or household data was used; runner process egress was not isolated. This is **FAIL** evidence for the tested child path and does not qualify the alpha or a deployment. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52707333584.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52707333584.json).

Manual run [52719037877](https://github.com/vypdev/habitat/actions/runs/52719037877) passed 291/292 native Linux x64 synthetic tests (one macOS-only raster skip; Python `3.11.17`). A selected read-only SSH policy job on `ubuntu-runner-3` parsed its local `sshd -T` configuration and accepted a fabricated, syntactically valid event-payload fingerprint while reporting `match=false`; it did not print the value, connect to HA, or attempt SSH. The temporary parser key was removed. This verifies the synthetic `GITHUB_EVENT_PATH` path and local policy parse only. It does not correlate the HA endpoint or qualify child isolation, HAOS, or Compose. Native x64 child isolation remains **FAIL**, both deployment targets remain **BLOCKED**, and F0 remains **NO-GO**. See [F0 validation](f0-validation.md) and the [sanitized artifacts](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52719037877.json) and [runner policy](../spikes/f0/artifacts/runner-sshd-key-policy-readonly-52719037877.json).

The most recent approved native x64 alpha child run, [52716195327](https://github.com/vypdev/habitat/actions/runs/52716195327), passed its synthetic suite and alpha package inventory, then failed built-in `command/exec` at `namespace_setup`. MCP reported failed with zero tools; no child or grandchild report was produced. It used no provider auth, model catalog, turn, HA, or household data. This does not establish child isolation or explain the stable `0.180.0` failure. The run-specific alpha approval is consumed; stable `0.180.0` remains pinned and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52716195327.json).

On current checkout `3a14be871c22fcd28a3e16fd956e06d9d4119c8c`, the documented local suite command passed 291/292 tests on Darwin ARM64 / macOS `27.3.1` / Python `3.14.6` in 2.914 seconds. One Linux-only kernel-enforcement test was skipped. A first sandboxed attempt could not bind synthetic `127.0.0.1` listeners and produced one dependent failure plus three errors; the loopback-enabled rerun passed. It used synthetic data and local loopback only, with no provider auth, model catalog, inference, HA request, household data, Docker daemon, or OrbStack VM. This confirms the current checkout's local unit suite only; it does not qualify Linux ARM64, Compose, Worker isolation, or a deployment. See the [sanitized result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-3a14be8-20261230.json).

### Native x64 nested user-namespace diagnostic (2026-12-30)

Manual run [52724484374](https://github.com/vypdev/habitat/actions/runs/52724484374) passed its native x64 synthetic suite (291/292; one macOS-only skip; Python `3.11.17`; 2.376 seconds) and direct/outer Bubblewrap controls. Host and inner user-namespace probes returned `EPERM`; all seven nested variants returned `user_namespace_permission_denied`. The sampled AppArmor restriction was enabled, but active profiles were unavailable and causation is not established. No Codex child or provider/HA activity occurred, host policy was unchanged, and runner egress was not isolated. This is a diagnostic pass only; R-SEC-02 remains **FAIL**, both deployment targets remain **BLOCKED**, and F0 remains **NO-GO**. See [F0 validation](f0-validation.md) and the [sanitized diagnostic](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json).

### One approved native x64 alpha child attempt (2026-12-30)

Manual run [52725790793](https://github.com/vypdev/habitat/actions/runs/52725790793) passed 291/292 native x64 synthetic tests (one macOS-only skip; Python `3.11.17`; 2.381 seconds). Exact `0.181.0-alpha.33` initialized and started a thread, then built-in `command/exec` failed at `namespace_setup`; MCP status was failed with zero tools and no child/grandchild report. No provider authentication, model catalog, turn, tool callback, HA request, or household data occurred. Runner egress was not isolated during npm retrieval, and cleanup passed. The one-run authorization is consumed. This is **FAIL** evidence for the tested child path and does not qualify a deployment; stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See [F0 validation](f0-validation.md) and the [sanitized artifacts](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52725790793.json) and [suite](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52725790793.json).

### Native x64 VM and container host availability (2026-12-30)

Manual run [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) passed 291/292 native x64 synthetic tests. The selected preflight found a virtualization CPU feature and `/dev/kvm`, but the runner user lacked device access; QEMU/libvirt and Docker/Podman/nerdctl CLIs were absent. No host changes, VM/container, daemon request, or external request occurred. The VM/container host route is **BLOCKED** on this runner. The older `homeassistant-gateway` Docker runner success used the same runner label but a different reported machine identity, so it does not prove current Docker availability. See [F0 validation](f0-validation.md) and the [sanitized artifacts](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52728305868.json) and [suite](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52728305868.json).

Manual native ARM64 preflight [52732050379](https://github.com/vypdev/habitat/actions/runs/52732050379) again found no Docker CLI, `DOCKER_HOST`, or local Docker socket on `apple-silicon-runner-2`. It contacted no daemon and skipped image build, Compose, and App Server startup. The separate x64 synthetic suite passed 291/292 tests (one macOS-only skip; Python `3.11.17`; 2.707 seconds). This does not qualify standalone ARM64; keep that platform **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized socket record](../spikes/f0/artifacts/arm64-docker-local-socket-preflight-52732050379.json).

Manual VM-host preflight [52734455924](https://github.com/vypdev/habitat/actions/runs/52734455924) passed 291/292 native x64 synthetic tests and repeated the Linux host block on `ubuntu-runner-3`: `/dev/kvm` was not accessible to the runner user and QEMU/libvirt/container CLIs were absent. No VM, container, daemon, external network, or host policy change occurred. The sampled CPU was AMD Ryzen 7 7730U with AVX2, so low-ISA x64 remains untested. Together with run [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868), this is **BLOCKED** evidence on two sampled Linux runners, not proof about every runner in `vypdev`. See the [sanitized result](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52734455924.json).

Manual nested-namespace diagnostic [52735670001](https://github.com/vypdev/habitat/actions/runs/52735670001) passed its 291/292 Linux x64 suite and direct/outer Bubblewrap controls; host and seven nested user-namespace attempts failed with `EPERM` on `ubuntu-runner-2`. No Codex child ran. This confirms a bounded host prerequisite failure on a third sampled runner, not AppArmor causality or a worker isolation result. R-SEC-02 remains **FAIL**, both deployment targets remain **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52735670001.json).

Manual run [52737945490](https://github.com/vypdev/habitat/actions/runs/52737945490) passed 291/292 synthetic tests on `ubuntu-runner-1`; its VM-host preflight was assigned to previously sampled `ubuntu-runner-4` and repeated the same KVM/QEMU/container block. It did not qualify another host or a deployment. Stable x64 child isolation remains **FAIL** and F0 remains **NO-GO**; see the [suite](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52737945490.json) and [preflight](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52737945490.json).

The read-only organization runner inventory on 2026-12-30 showed two idle ARM64 runners with identical generic labels and no Docker-specific label. Habitat's latest checks found no usable Docker client on either; the older successful `homeassistant-gateway` Docker job on runner 1 is historical. The ARM64 Compose gate remains **BLOCKED** until one runner has a verified Docker client and native `linux/arm64` daemon; see the [inventory](../spikes/f0/artifacts/vypdev-arm64-runner-inventory-20261230.json).

The newest one-shot native x64 alpha child probe [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) passed 292/293 synthetic suite tests and verified the exact seven-record alpha lock plus 38/38 bundle hashes, but failed the child gate: `command/exec` exited at `namespace_setup`, MCP returned zero tools, and no child or grandchild report was produced. Suite and alpha jobs both reported `ubuntu-runner-2`; the suite job's read-only namespace preflight found `unshare` exit 1 with AppArmor's restriction setting at 1, but no host fingerprint was collected and this does not prove the alpha failure's cause. It used no provider authentication, model catalog, turn, tool callback, or HA; runner process egress was not isolated during package retrieval. This repeats **FAIL** evidence for the tested native x64 child path and does not satisfy the broader worker isolation requirement. Keep R-SEC-02 **FAIL**, HAOS and standalone Compose **BLOCKED**, and F0 **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52756017988.json).


The native ARM64 Compose preflight [52751067818](https://github.com/vypdev/habitat/actions/runs/52751067818) passed the host architecture check but found no Docker CLI, endpoint, or socket and stopped before runtime checks. It is **BLOCKED** evidence for runner availability, not Compose qualification. The x64 suite passed 292/293 tests with one macOS-only skip. See the [sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52751067818.json) and [F0 matrix](f0-validation.md#f0-gate-status-by-target).

The Windows x64 Docker candidate remains **BLOCKED** for each F0 gate. The manual-only workflow requires the intended PC's `habitat-f0-windows-docker` self-hosted runner label; it can verify native Windows architecture, a local Linux AMD64 Docker engine, and Compose availability, but it has not been dispatched and cannot establish LAN reachability, runtime isolation, or deployment qualification by itself.

Manual current-head run [52828731294](https://github.com/vypdev/habitat/actions/runs/52828731294) passed the standard synthetic suite on head `d1c1f14762cf8f1fbf43f3c6436275dada7987aa`: 300 tests, 299 passed, one macOS-only raster skip, in 2.830 seconds on Linux x86_64 / Python `3.11.17`. Optional Codex, OpenSSH, Home Assistant, and deployment probes were skipped. This confirms the suite and checkout identity only; it does not change the child-isolation **FAIL**, deployment **BLOCKED**, or F0 **NO-GO** status. See the [sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52828731294.json).
