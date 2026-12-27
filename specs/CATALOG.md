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
| `habitat-evidence-ingestion` | Proposed | Document intake, calibration, photographs, metric scans, and provenance. | [Evidence ingestion and photo reconciliation](./evidence-ingestion.md) | 3 paths · 2026-12-25 |
| `habitat-geometry-compiler` | Proposed | Floor topology, structure reconstruction, validation, and reproducible 2D and GLB artifacts. | [Geometry reconstruction and compiler](./geometry-compiler.md) | 10 paths · 2026-12-26 |
| `habitat-codex-runtime` | Proposed | Independent Agent Worker, App Server, authorized source access, typed tools, pairing, session lifecycle, and recovery. | [Codex agent contract](./agent-contract.md) | 115 paths · 2026-12-27 |
| `habitat-ha-native-observation` | Proposed | Native HA Core observation, manual bindings, behaviors, simulation, and later human actions. | [Home Assistant integration](./home-assistant-integration.md) | 5 paths · 2026-12-27 |
| `habitat-asset-catalog` | Proposed | Asset definitions, immutable revisions, independent instances, and portable exchange. | [Reusable 3D asset catalog](./asset-catalog.md) | 3 paths · 2026-12-25 |
| `habitat-spatial-export` | Proposed | Versioned navigable topology, obstacles, anchors, and the optional future presence interface. | [Spatial export and future presence](./spatial-export.md) | 2 paths · 2026-12-24 |
| `habitat-editor-and-viewer` | Proposed | Editing, publication review, navigation, visualization, and accessible fallbacks. | [Editor and viewer](./editor-and-viewer.md) | 2 paths · 2026-12-24 |
| `habitat-api-and-jobs` | Proposed | HTTP contracts, durable operations, publication, concurrency, and artifact consistency. | [HTTP API&#44; jobs&#44; and revisions](./api-and-jobs.md) | 2 paths · 2026-12-24 |
| `habitat-privacy-operations` | Proposed | Threats, roles, data consent, credential isolation, worker channel, and confinement. | [Security and privacy](./security-and-privacy.md) | 33 paths · 2026-12-27 |
| `habitat-deployment-operations` | Proposed | Core and Agent Worker topologies, observability, budgets, failure recovery, and migrations. | [Deployment and operations](./deployment-and-operations.md) | 17 paths · 2026-12-27 |
| `habitat-repository-automation` | Proposed | PR-only synthetic F0 tests and opt-in native x64 App Server protocol, MCP-child, and outer Bubblewrap process-startup diagnostics, including a stable 0.180.0 comparison, on the vypdev runner group; packaging, release, and repository documentation. | [Repository automation](./repository-automation.md) | 36 paths · 2026-12-27 |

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
- Last verified: 2026-12-25
- Specifications: [`specs/evidence-ingestion.md`](./evidence-ingestion.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/verification.md`](../docs/verification.md) · [`docs/f0-validation.md`](../docs/f0-validation.md)

### `habitat-geometry-compiler` — Geometry reconstruction and compiler

- Owner: Habitat maintainers
- Last verified: 2026-12-26
- Specifications: [`specs/geometry-compiler.md`](./geometry-compiler.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: [`spikes/f0/test_geometry.py`](../spikes/f0/test_geometry.py)
- User documentation: [`specs/README.md`](./README.md) · [`docs/verification.md`](../docs/verification.md) · [`docs/f0-validation.md`](../docs/f0-validation.md) · [`spikes/f0/artifacts/geometry-results.json`](../spikes/f0/artifacts/geometry-results.json) · [`spikes/f0/artifacts/geometry-linux-arm64.json`](../spikes/f0/artifacts/geometry-linux-arm64.json) · [`spikes/f0/artifacts/khronos-glb-validation.json`](../spikes/f0/artifacts/khronos-glb-validation.json) · [`spikes/f0/artifacts/synthetic-two-floor-home.glb`](../spikes/f0/artifacts/synthetic-two-floor-home.glb) · [`spikes/f0/artifacts/synthetic-two-floor-home-modified.glb`](../spikes/f0/artifacts/synthetic-two-floor-home-modified.glb) · [`spikes/f0/artifacts/f0-unit-suite-arm64.json`](../spikes/f0/artifacts/f0-unit-suite-arm64.json)

### `habitat-codex-runtime` — Codex agent contract

- Owner: Habitat maintainers
- Last verified: 2026-12-27
- Specifications: [`specs/agent-contract.md`](./agent-contract.md)
- Workflows: [`.github/workflows/f0-pr-tests.yml`](../.github/workflows/f0-pr-tests.yml)
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: [`spikes/f0/test_broker.py`](../spikes/f0/test_broker.py) · [`spikes/f0/test_job_lifecycle.py`](../spikes/f0/test_job_lifecycle.py) · [`spikes/f0/test_mcp_stdio.py`](../spikes/f0/test_mcp_stdio.py) · [`spikes/f0/test_app_server_mcp_probe.py`](../spikes/f0/test_app_server_mcp_probe.py) · [`spikes/f0/test_app_server_bwrap_startup_probe.py`](../spikes/f0/test_app_server_bwrap_startup_probe.py) · [`spikes/f0/test_mcp_bwrap_launcher_probe.py`](../spikes/f0/test_mcp_bwrap_launcher_probe.py) · [`spikes/f0/test_mcp_http.py`](../spikes/f0/test_mcp_http.py) · [`spikes/f0/test_worker_pairing.py`](../spikes/f0/test_worker_pairing.py) · [`spikes/f0/test_mcp_landlock_launcher.py`](../spikes/f0/test_mcp_landlock_launcher.py) · [`spikes/f0/test_registry_connect_proxy.py`](../spikes/f0/test_registry_connect_proxy.py) · [`spikes/f0/test_restricted_connect_proxy.py`](../spikes/f0/test_restricted_connect_proxy.py) · [`spikes/f0/test_codex_stable_runtime_probe.py`](../spikes/f0/test_codex_stable_runtime_probe.py) · [`spikes/f0/test_app_server_process_sandbox.py`](../spikes/f0/test_app_server_process_sandbox.py) · [`spikes/f0/supervisor-harness/run.py`](../spikes/f0/supervisor-harness/run.py) · [`spikes/f0/app_server_process_sandbox_probe.py`](../spikes/f0/app_server_process_sandbox_probe.py) · [`spikes/f0/openssh_process_sandbox_launcher.py`](../spikes/f0/openssh_process_sandbox_launcher.py) · [`spikes/f0/openssh_app_server_protocol_probe.py`](../spikes/f0/openssh_app_server_protocol_probe.py) · [`spikes/f0/test_apk_package_lock.py`](../spikes/f0/test_apk_package_lock.py) · [`spikes/f0/test_codex_runtime_lock.py`](../spikes/f0/test_codex_runtime_lock.py) · [`spikes/f0/verify_apk_package_lock.py`](../spikes/f0/verify_apk_package_lock.py)
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/018-app-server-transport-and-isolation.md`](../docs/adr/018-app-server-transport-and-isolation.md) · [`docs/adr/026-supervisor-admin-token-isolation.md`](../docs/adr/026-supervisor-admin-token-isolation.md) · [`docs/roadmap.md`](../docs/roadmap.md) · [`docs/verification.md`](../docs/verification.md) · [`docs/f0-validation.md`](../docs/f0-validation.md) · [`spikes/f0/README.md`](../spikes/f0/README.md) · [`spikes/f0/supervisor-harness/README.md`](../spikes/f0/supervisor-harness/README.md) · [`spikes/f0/artifacts/supervisor-harness-compose-arm64.json`](../spikes/f0/artifacts/supervisor-harness-compose-arm64.json) · [`spikes/f0/artifacts/supervisor-harness-compose-amd64.json`](../spikes/f0/artifacts/supervisor-harness-compose-amd64.json) · [`spikes/f0/artifacts/app-server-isolated-dynamic-turn-results.json`](../spikes/f0/artifacts/app-server-isolated-dynamic-turn-results.json) · [`spikes/f0/artifacts/compose-identity-isolation-arm64.json`](../spikes/f0/artifacts/compose-identity-isolation-arm64.json) · [`spikes/f0/artifacts/app-server-dynamic-only-linux-smoke.json`](../spikes/f0/artifacts/app-server-dynamic-only-linux-smoke.json) · [`spikes/f0/artifacts/app-server-linux-userns-diagnostic-arm64.json`](../spikes/f0/artifacts/app-server-linux-userns-diagnostic-arm64.json) · [`spikes/f0/artifacts/app-server-worker-identity-compose-arm64.json`](../spikes/f0/artifacts/app-server-worker-identity-compose-arm64.json) · [`spikes/f0/artifacts/app-server-broker-compose-arm64.json`](../spikes/f0/artifacts/app-server-broker-compose-arm64.json) · [`spikes/f0/artifacts/app-server-broker-host-bridge-compose-arm64.json`](../spikes/f0/artifacts/app-server-broker-host-bridge-compose-arm64.json) · [`spikes/f0/artifacts/app-server-remote-mcp-compose-arm64.json`](../spikes/f0/artifacts/app-server-remote-mcp-compose-arm64.json) · [`spikes/f0/artifacts/app-server-ws-remote-mcp-worker-arm64.json`](../spikes/f0/artifacts/app-server-ws-remote-mcp-worker-arm64.json) · [`spikes/f0/artifacts/ha-ui-harness-status.json`](../spikes/f0/artifacts/ha-ui-harness-status.json) · [`spikes/f0/artifacts/haos-harness-result.json`](../spikes/f0/artifacts/haos-harness-result.json) · [`spikes/f0/artifacts/app-server-catalog-proxy-diagnostic-arm64.json`](../spikes/f0/artifacts/app-server-catalog-proxy-diagnostic-arm64.json) · [`spikes/f0/artifacts/app-server-catalog-proxy-diagnostic-two-host-arm64.json`](../spikes/f0/artifacts/app-server-catalog-proxy-diagnostic-two-host-arm64.json) · [`spikes/f0/artifacts/app-server-one-inference-compose-arm64.json`](../spikes/f0/artifacts/app-server-one-inference-compose-arm64.json) · [`spikes/f0/artifacts/app-server-one-broker-turn-compose-arm64.json`](../spikes/f0/artifacts/app-server-one-broker-turn-compose-arm64.json) · [`spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64.json`](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64.json) · [`spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json`](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json) · [`spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json`](../spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json) · [`spikes/f0/artifacts/openssh-app-server-channel-evidence-arm64.json`](../spikes/f0/artifacts/openssh-app-server-channel-evidence-arm64.json) · [`spikes/f0/artifacts/app-server-ws-isolated-worker-arm64.json`](../spikes/f0/artifacts/app-server-ws-isolated-worker-arm64.json) · [`spikes/f0/artifacts/job-lifecycle-arm64.json`](../spikes/f0/artifacts/job-lifecycle-arm64.json) · [`spikes/f0/artifacts/durable-broker-arm64.json`](../spikes/f0/artifacts/durable-broker-arm64.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-arm64.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-arm64-384m.json`](../spikes/f0/artifacts/codex-stable-0.180.0-arm64-384m.json) · [`spikes/f0/artifacts/runtime-license-inventory-arm64.json`](../spikes/f0/artifacts/runtime-license-inventory-arm64.json) · [`spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json`](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json) · [`spikes/f0/artifacts/app-server-mcp-landlock-child-arm64-phase-report.json`](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64-phase-report.json) · [`spikes/f0/artifacts/landlock-diagnostic-tests-arm64.json`](../spikes/f0/artifacts/landlock-diagnostic-tests-arm64.json) · [`spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json`](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json) · [`spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json`](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json) · [`spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json`](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json) · [`spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json`](../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-x64.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json) · [`spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json`](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json) · [`spikes/f0/app_server_bwrap_startup_probe.py`](../spikes/f0/app_server_bwrap_startup_probe.py) · [`spikes/f0/mcp_bwrap_launcher_probe.py`](../spikes/f0/mcp_bwrap_launcher_probe.py) · [`spikes/f0/mcp_bwrap_launcher.py`](../spikes/f0/mcp_bwrap_launcher.py) · [`spikes/f0/mcp_bwrap_child_probe.py`](../spikes/f0/mcp_bwrap_child_probe.py) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json) · [`spikes/f0/artifacts/app-server-process-sandbox-arm64.json`](../spikes/f0/artifacts/app-server-process-sandbox-arm64.json) · [`spikes/f0/artifacts/f0-unit-suite-arm64.json`](../spikes/f0/artifacts/f0-unit-suite-arm64.json) · [`spikes/f0/artifacts/f0-unit-suite-linux-x64.json`](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json) · [`spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json`](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json) · [`spikes/f0/openssh-prototype.Dockerfile`](../spikes/f0/openssh-prototype.Dockerfile) · [`spikes/f0/openssh_app_server_launcher.sh`](../spikes/f0/openssh_app_server_launcher.sh) · [`spikes/f0/run_openssh_app_server_protocol_arm64.sh`](../spikes/f0/run_openssh_app_server_protocol_arm64.sh) · [`spikes/f0/run_auth_copy_status_smoke.py`](../spikes/f0/run_auth_copy_status_smoke.py) · [`spikes/f0/worker_pairing.py`](../spikes/f0/worker_pairing.py) · [`spikes/f0/artifacts/openssh-app-server-transport-arm64.json`](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json) · [`spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json`](../spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json) · [`spikes/f0/artifacts/openssh-app-server-preflight-arm64.json`](../spikes/f0/artifacts/openssh-app-server-preflight-arm64.json) · [`spikes/f0/openssh_network_directionality_probe.py`](../spikes/f0/openssh_network_directionality_probe.py) · [`spikes/f0/run_openssh_network_directionality_arm64.sh`](../spikes/f0/run_openssh_network_directionality_arm64.sh) · [`spikes/f0/artifacts/openssh-network-directionality-arm64.json`](../spikes/f0/artifacts/openssh-network-directionality-arm64.json) · [`spikes/f0/run_app_server_protocol_startup_arm64.sh`](../spikes/f0/run_app_server_protocol_startup_arm64.sh) · [`spikes/f0/artifacts/app-server-protocol-startup-arm64.json`](../spikes/f0/artifacts/app-server-protocol-startup-arm64.json) · [`spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json`](../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json) · [`spikes/f0/run_app_server_process_sandbox_arm64.sh`](../spikes/f0/run_app_server_process_sandbox_arm64.sh) · [`docs/adr/027-independent-agent-worker.md`](../docs/adr/027-independent-agent-worker.md) · [`specs/agent-contract.md`](./agent-contract.md) · [`spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json`](../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json) · [`spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json`](../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json) · [`spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json`](../spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json) · [`spikes/f0/codex-runtime/package-lock.json`](../spikes/f0/codex-runtime/package-lock.json) · [`spikes/f0/codex-runtime/package.json`](../spikes/f0/codex-runtime/package.json) · [`spikes/f0/run_locked_codex_startup_arm64.sh`](../spikes/f0/run_locked_codex_startup_arm64.sh) · [`spikes/f0/run_verify_apk_package_lock_arm64.sh`](../spikes/f0/run_verify_apk_package_lock_arm64.sh) · [`spikes/f0/test_apk_package_lock.py`](../spikes/f0/test_apk_package_lock.py) · [`spikes/f0/test_codex_runtime_lock.py`](../spikes/f0/test_codex_runtime_lock.py) · [`spikes/f0/verify_apk_package_lock.py`](../spikes/f0/verify_apk_package_lock.py) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json) · [`spikes/f0/codex_stable_mcp_runtime_probe.py`](../spikes/f0/codex_stable_mcp_runtime_probe.py) · [`spikes/f0/compose/codex-stable-mcp-runtime.override.yaml`](../spikes/f0/compose/codex-stable-mcp-runtime.override.yaml) · [`spikes/f0/compose/run-codex-stable-mcp-runtime.sh`](../spikes/f0/compose/run-codex-stable-mcp-runtime.sh) · [`spikes/f0/test_app_server_mcp_probe.py`](../spikes/f0/test_app_server_mcp_probe.py) · [`spikes/f0/test_app_server_bwrap_startup_probe.py`](../spikes/f0/test_app_server_bwrap_startup_probe.py) · [`spikes/f0/codex_stable_runtime_probe.py`](../spikes/f0/codex_stable_runtime_probe.py) · [`spikes/f0/test_codex_stable_runtime_probe.py`](../spikes/f0/test_codex_stable_runtime_probe.py) · [`spikes/f0/app_server_mcp_landlock_probe.py`](../spikes/f0/app_server_mcp_landlock_probe.py)

### `habitat-ha-native-observation` — Home Assistant integration

- Owner: Habitat maintainers
- Last verified: 2026-12-27
- Specifications: [`specs/home-assistant-integration.md`](./home-assistant-integration.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/024-home-assistant-websocket-subscriptions.md`](../docs/adr/024-home-assistant-websocket-subscriptions.md) · [`docs/f0-validation.md`](../docs/f0-validation.md) · [`spikes/f0/supervisor-harness/README.md`](../spikes/f0/supervisor-harness/README.md) · [`spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json`](../spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json)

### `habitat-asset-catalog` — Reusable 3D asset catalog

- Owner: Habitat maintainers
- Last verified: 2026-12-25
- Specifications: [`specs/asset-catalog.md`](./asset-catalog.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/021-local-3d-asset-catalog.md`](../docs/adr/021-local-3d-asset-catalog.md) · [`docs/f0-validation.md`](../docs/f0-validation.md)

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
- Last verified: 2026-12-27
- Specifications: [`specs/security-and-privacy.md`](./security-and-privacy.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: [`spikes/f0/test_broker.py`](../spikes/f0/test_broker.py) · [`spikes/f0/test_mcp_stdio.py`](../spikes/f0/test_mcp_stdio.py) · [`spikes/f0/test_app_server_mcp_probe.py`](../spikes/f0/test_app_server_mcp_probe.py) · [`spikes/f0/test_app_server_bwrap_startup_probe.py`](../spikes/f0/test_app_server_bwrap_startup_probe.py) · [`spikes/f0/test_mcp_http.py`](../spikes/f0/test_mcp_http.py) · [`spikes/f0/test_mcp_landlock_launcher.py`](../spikes/f0/test_mcp_landlock_launcher.py) · [`spikes/f0/test_restricted_connect_proxy.py`](../spikes/f0/test_restricted_connect_proxy.py)
- User documentation: [`specs/README.md`](./README.md) · [`docs/adr/006-local-first-data-isolation.md`](../docs/adr/006-local-first-data-isolation.md) · [`docs/f0-validation.md`](../docs/f0-validation.md) · [`spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json`](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json) · [`spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json`](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json) · [`spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json`](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json) · [`spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json`](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-x64.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json) · [`spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json`](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json) · [`spikes/f0/artifacts/f0-unit-suite-arm64.json`](../spikes/f0/artifacts/f0-unit-suite-arm64.json) · [`spikes/f0/artifacts/f0-unit-suite-linux-x64.json`](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json) · [`spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json`](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json) · [`spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json`](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json) · [`spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json`](../spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json) · [`spikes/f0/run_auth_copy_status_smoke.py`](../spikes/f0/run_auth_copy_status_smoke.py) · [`docs/adr/027-independent-agent-worker.md`](../docs/adr/027-independent-agent-worker.md) · [`specs/security-and-privacy.md`](./security-and-privacy.md) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json) · [`spikes/f0/test_app_server_mcp_probe.py`](../spikes/f0/test_app_server_mcp_probe.py) · [`spikes/f0/codex_stable_mcp_runtime_probe.py`](../spikes/f0/codex_stable_mcp_runtime_probe.py) · [`spikes/f0/codex_stable_runtime_probe.py`](../spikes/f0/codex_stable_runtime_probe.py) · [`spikes/f0/test_codex_stable_runtime_probe.py`](../spikes/f0/test_codex_stable_runtime_probe.py)

### `habitat-deployment-operations` — Deployment and operations

- Owner: Habitat maintainers
- Last verified: 2026-12-27
- Specifications: [`specs/deployment-and-operations.md`](./deployment-and-operations.md)
- Workflows: Not applicable for this capability.
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: Not yet implemented (proposed capability).
- User documentation: [`specs/README.md`](./README.md) · [`docs/configuration.md`](../docs/configuration.md) · [`docs/f0-validation.md`](../docs/f0-validation.md) · [`spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json`](../spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-arm64.json) · [`spikes/f0/artifacts/codex-stable-0.180.0-arm64-384m.json`](../spikes/f0/artifacts/codex-stable-0.180.0-arm64-384m.json) · [`spikes/f0/artifacts/openssh-network-directionality-arm64.json`](../spikes/f0/artifacts/openssh-network-directionality-arm64.json) · [`spikes/f0/artifacts/openssh-app-server-transport-arm64.json`](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json) · [`spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json`](../spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json) · [`spikes/f0/artifacts/openssh-app-server-preflight-arm64.json`](../spikes/f0/artifacts/openssh-app-server-preflight-arm64.json) · [`docs/adr/027-independent-agent-worker.md`](../docs/adr/027-independent-agent-worker.md) · [`specs/deployment-and-operations.md`](./deployment-and-operations.md) · [`spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json`](../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json) · [`spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json`](../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json) · [`spikes/f0/artifacts/runtime-license-inventory-arm64.json`](../spikes/f0/artifacts/runtime-license-inventory-arm64.json) · [`spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json`](../spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json) · [`spikes/f0/run_verify_apk_package_lock_arm64.sh`](../spikes/f0/run_verify_apk_package_lock_arm64.sh)

### `habitat-repository-automation` — Repository automation

- Owner: Habitat maintainers
- Last verified: 2026-12-27
- Specifications: [`specs/repository-automation.md`](./repository-automation.md)
- Workflows: [`.github/workflows/f0-pr-tests.yml`](../.github/workflows/f0-pr-tests.yml)
- Entrypoints: Not yet implemented (proposed capability).
- Core code: Not yet implemented (proposed capability).
- Tests: [`spikes/f0/test_apk_package_lock.py`](../spikes/f0/test_apk_package_lock.py) · [`spikes/f0/test_codex_runtime_lock.py`](../spikes/f0/test_codex_runtime_lock.py) · [`spikes/f0/verify_apk_package_lock.py`](../spikes/f0/verify_apk_package_lock.py) · [`spikes/f0/test_app_server_bwrap_startup_probe.py`](../spikes/f0/test_app_server_bwrap_startup_probe.py)
- User documentation: [`specs/README.md`](./README.md) · [`AGENTS.md`](../AGENTS.md) · [`.github/workflows/f0-pr-tests.yml`](../.github/workflows/f0-pr-tests.yml) · [`spikes/f0/artifacts/f0-unit-suite-linux-x64.json`](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json) · [`spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json`](../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json) · [`spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json`](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json) · [`spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json`](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json) · [`spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json`](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-x64.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json) · [`spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json`](../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json) · [`spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json`](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json) · [`spikes/f0/app_server_bwrap_startup_probe.py`](../spikes/f0/app_server_bwrap_startup_probe.py) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json) · [`spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json`](../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json) · [`spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json`](../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json) · [`spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json`](../spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json) · [`spikes/f0/codex-runtime/package-lock.json`](../spikes/f0/codex-runtime/package-lock.json) · [`spikes/f0/codex-runtime/package.json`](../spikes/f0/codex-runtime/package.json) · [`spikes/f0/run_locked_codex_startup_arm64.sh`](../spikes/f0/run_locked_codex_startup_arm64.sh) · [`spikes/f0/run_verify_apk_package_lock_arm64.sh`](../spikes/f0/run_verify_apk_package_lock_arm64.sh) · [`spikes/f0/test_apk_package_lock.py`](../spikes/f0/test_apk_package_lock.py) · [`spikes/f0/test_codex_runtime_lock.py`](../spikes/f0/test_codex_runtime_lock.py) · [`spikes/f0/verify_apk_package_lock.py`](../spikes/f0/verify_apk_package_lock.py) · [`spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json) · [`spikes/f0/test_app_server_mcp_probe.py`](../spikes/f0/test_app_server_mcp_probe.py) · [`spikes/f0/codex_stable_mcp_runtime_probe.py`](../spikes/f0/codex_stable_mcp_runtime_probe.py) · [`spikes/f0/codex_stable_runtime_probe.py`](../spikes/f0/codex_stable_runtime_probe.py) · [`spikes/f0/test_codex_stable_runtime_probe.py`](../spikes/f0/test_codex_stable_runtime_probe.py) · [`spikes/f0/compose/codex-stable-mcp-runtime.override.yaml`](../spikes/f0/compose/codex-stable-mcp-runtime.override.yaml) · [`spikes/f0/compose/run-codex-stable-mcp-runtime.sh`](../spikes/f0/compose/run-codex-stable-mcp-runtime.sh)

## Maintenance contract

1. Read the relevant SDD before changing a catalogued capability.
2. Change the SDD, catalog evidence, tests, and user documentation together when
   behavior or an architecture boundary changes.
3. Use repository-relative paths in `catalog.json`; each path is validated and every
   top-level product SDD must have exactly one capability owner.
4. Validate specification structure, catalog ownership/evidence, and this generated
   view with tooling verified for the selected repository. Command declarations
   and structural validation are not proof that product tests have executed.
