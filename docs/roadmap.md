# Release roadmap and review gates

These phases are proposed. Use the [area specifications](../specs/README.md) for contracts and the [verification plan](verification.md) for evidence required before release.

F0 remains **NO-GO**. Stable Codex `0.180.0` and the latest authorized alpha `0.181.0-alpha.33` child probe [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) failed the native x64 built-in child gate at `namespace_setup`; MCP returned zero tools and no child reports. The native x64 child-isolation gate remains **FAIL**, and its generic-runner diagnostic path is **BLOCKED** after repeated equivalent failures. Do not repeat the same child probe on generic runners. The exact next intervention is a maintainer-provided, fingerprinted Linux x64 host/VM owner who can allow read-only review of kernel, Bubblewrap, user-namespace, AppArmor, and cgroup conditions without relaxing controls. The read-only runner preflight is not a causal diagnosis.

The latest Linux x64 synthetic suite run [52825768218](https://github.com/vypdev/habitat/actions/runs/52825768218) tested code head `8dd53ea9c5e3426447cd8fbfd66feb7744ef3481`: 299/300 tests passed, with one macOS-only skip; all optional runtime and deployment probes were skipped. Current PR #1 head `d58b5979c9b168224a33ae725c16fc0aa71c5036` changes only the read-only Windows Docker/Compose preflight and documentation. GitHub reports no check for this head; the workflow deliberately has no `pull_request:synchronize` or `push` trigger. A manual current-head suite run is still needed for CI evidence.

Pinned `0.180.0` source supports a fixed dynamic-only router, but managed hooks remain and the profile still needs effective runtime denial proof. The 15-second synthetic Landlock timeout in [52800485645](https://github.com/vypdev/habitat/actions/runs/52800485645) had its one planned diagnostic follow-up in [52802464580](https://github.com/vypdev/habitat/actions/runs/52802464580), which passed. The focused pairing suite passes 16/16 on Darwin ARM64, but its pending revocation barrier is in memory and product Core/restart integration remains unqualified. The synthetic five-tool schema profile has a versioned lock and passing focused local checks; ADR-028 still needs maintainer approval and runtime denial evidence. ARM64 Compose remains blocked because the sampled native Apple Silicon runners lack Docker CLI/daemon access. HA Green-to-Worker SSH, both deployments, licensing, and resource budgets remain unqualified. Keep the Worker disabled; the [F0 gate matrix](f0-validation.md#f0-gate-status-by-target) records statuses by target.

The manual-only [Windows x64 Docker preflight](../.github/workflows/f0-windows-x64-docker-preflight.yml) is present in open [PR #1](https://github.com/vypdev/habitat/pull/1) but is not on `master`, so GitHub cannot dispatch it yet. Once merged, it requires the intended PC to be registered in `vypdev` with custom label `habitat-f0-windows-docker`, so it cannot select a generic Windows runner. It verifies native Windows architecture, a local Linux AMD64 Docker engine, and Compose availability; it creates no workload and does not qualify isolation, LAN reachability, or a deployment. See GitHub's [manual workflow dispatch requirement](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

## Release increments

| Phase and target version | Proposed scope | Required evidence before completion |
|---|---|---|
| F0 / Discovery | Select and qualify the independent Agent Worker contract, pin candidate App Server artifacts, qualify official authentication and scoped MCP, evaluate licenses and hardware, and prepare a synthetic two-floor fixture. | Real isolation checks on HAOS Core plus an external Linux Worker and integrated standalone Compose, with native AMD64/ARM64 qualification where claimed. A target that cannot enforce isolation keeps its worker disabled. See the [current F0 record](f0-validation.md). |
| F1 / 0.1 | HAOS Core and standalone Core, paired external Agent Worker, official sign-in/status, durable local conversations and jobs, chat, and basic manual editor. | Clean install and pairing, authentication, worker reconnect, process restart, recovery, cancellation, and offline manual work on qualified targets. |
| F2 / 0.2 | PDF and image intake, evidence, variant selection, calibration, consented crops, and clarification. | Analyze synthetic multi-page PDFs and images. Reject unauthorized sources and retain citations and checkpoints. |
| F3 / 0.3 | Construction, topology, editing, GLB, floor views, review, export and restore, and a minimum asset-instance contract. | Validate multi-floor synthetic geometry, private M15 locally, reproducible GLB, and independent instances of one repeated asset. |
| F4 / 0.4 | Local 3D catalog, modeling from photos, validated local asset import, reuse, revisions, batch placement, and refinement. | Verify independent placements, selective upgrades, preserved IDs and dimensions, and asset approval. |
| F5 / 0.5 | Native read-only Home Assistant adapter, subscription, manual bindings, profiles, live view, and simulation. | Verify compatibility, credential isolation, deltas, reconnect, stale and unknown state on disposable Home Assistant with Gateway absent and Codex stopped. Verify zero Home Assistant writes. |
| F6 / 0.6 | Spatial export, portable asset exchange, and an optional Home Assistant card with separate review. | Verify privacy-safe export, reimport with ID mapping, no external MCP endpoint, and zero Home Assistant writes. |
| F7+ | Metric/mobile capture, CAD/BIM options, remote workers outside the Codex Agent Worker contract, advanced rendering, independent BLE presence, and optional explicit human actions. | Separate approval, ADR, security review, and feature-specific evidence. |

F1–F3 are the initial construction scope. F1–F4 support acquisition,
catalog work, and refinement. F2 accepts photographs as sources while
later phases refine geometry and assess advanced reconstruction. Set
dates after evaluating hardware, licensing, and acceptance evidence.
F1–F6 MUST NOT write to Home Assistant. Future human device controls
belong to separately approved F7+ work.

## Implementation sequence

| Epic | Proposed deliverable | Depends on | Phase |
|---|---|---|---|
| H0 | ADR-027 review, selected worker contract, authorized setup, synthetic fixture, pinned App Server proof of concept, complete topology isolation, pairing/recovery design, dependency and licensing review | SDD review | F0 |
| H1 | Single-home domain, schema, identity, setup, authorization, SQLite | H0 | F1 |
| H2 | App Server lifecycle, official authentication, process supervision, JSON-RPC, and test double | H0, H1 | F1 |
| H3 | Durable queue, scoped broker, replay ledger, HTTP API, and SSE | H1, H2 | F1 |
| H4 | Chat, status, cancellation, recovery, and deployment smoke checks | H1–H3 | F1 |
| H5 | PDF and photo intake, extraction, evidence, calibration, and consent | H1–H4 | F2 |
| H6 | Metric model, transforms, junctions, portals, anchors, stairs, and minimum asset and instance contract | H5 | F3 |
| H7 | Shared 2D editor and architectural MCP use cases, diff, CAS, preview, and GLB compiler | H3, H6 | F3 |
| H8 | Revisions, publication, backup and restore, and private local M15 acceptance | H6, H7 | F3 |
| H9 | 3D catalog, recipes, local import, revisions, search, thumbnails, variants, batch placement, and safe collection | H6–H8 | F4 |
| H10 | Native WebSocket and REST reads, credential isolation, registry sync, manual bindings, and projection profiles | H8, H9 | F5 |
| H11 | Live viewer, isolated simulation, visual events, and performance | H10 | F5 |
| H12 | Spatial snapshot export, portable catalog exchange, optional Home Assistant card | H6, H9, H11 | F6 |
| H13 | Metric/mobile capture, IFC and CAD, remote worker use cases outside ADR-027, and advanced renderer | H9 and approved ADRs | F7+ |
| H14 | Separately approved, opt-in BLE presence consumer | H12, consented data, and ADR | F7+ |
| H15 | Separately approved explicit human Home Assistant actions, local policy, and audit | H11, ADR, approval, and security evidence | F7+ |

Keep each increment small. Review the specification and acceptance
checks, implement within the owning layer, and update the evidence.
Demonstrate F1 setup and session recovery, F2–F3 repeatable import and
compilation, F4 selective reuse and upgrade, F5 native observation with
Codex stopped, and F6 asset exchange without exporting the home.

### Project risks

| Risk | Approximate probability and impact | Response |
|---|---|---|
| App Server or isolation incompatible with HAOS or worker architectures | High / high | Qualify HAOS Core with an external Worker and standalone Compose separately. Keep the Agent Worker disabled where isolation fails. |
| Codex account or protocol changes | Medium / high | Pin reviewed artifacts, verify entitlement, and report errors without hidden provider fallback. |
| Variations in PDF symbols or scan quality | High / high | Extract vectors first, support manual corrections, and use varied synthetic golden fixtures. |
| Wrong plan variant or mirrored layout | High / high | Require explicit selection where ambiguous. Show evidence and overlays. |
| Insufficient photographs for metric reconstruction | High / high | Treat visual evidence separately and require calibration for exact values. |
| Native dependency or license gaps on ARM64 | Medium / high | Review availability, redistribution terms, and both target architectures before selecting tools. |
| Inference latency or expense | Medium / high | Use minimum approved extracts, quotas, deadlines, and measured budgets. |
| Excess load on host | Medium / high | Bound worker resources and retain manual and degraded operation. |
| Home Assistant API drift or insufficient permissions | Medium / medium | Pin compatibility, test read contracts and reconnection, and display degraded state. |
| Privileged Supervisor Core proxy credential | Medium / high | Isolate credentials, apply backend RBAC, verify actual denial, and assess dedicated credentials. |
| Similar assets or accidental global updates | Medium / high | Keep immutable revision pins, explicit selection, human review, and CAS. |
| Catalog growth, large meshes, or unlicensed assets | Medium / high | Bound resources, use LOD and digest-based reuse, collect safely, and review licensing. |
| Exposure of household evidence | Medium / high | Keep data local by default, require scoped consent, and verify isolation. |
| Excessive initial modeling scope | High / high | Deliver F1–F3 in slices. Defer IFC and presence. |
| Difficult 3D editing UX | Medium / medium | Provide a precise 2D editor, 3D preview, keyboard access, and mobile review. |
| Mixing simulation with live state | Medium / high | Use separate ports, state, and tests. Verify zero Home Assistant writes in F1–F6. |
| Insufficient BLE accuracy | High / medium | Deliver semantic export before any opt-in positioning service. Measure later. |
| Third-party rights or privacy | Medium / high | Maintain an independent design and verify rights before any reuse. |

## Decisions that require approval or evidence

| Gate | Decision or evidence required |
|---|---|
| F0 | ADR-027 selects the independent Agent Worker design. Maintainers still review project licensing (MIT remains a candidate), dependencies and asset rights, hardware, Python/PDF tooling, exact Codex artifacts and eligible authentication, pairing/channel and key management, deployment identity, MCP grants, resource budgets, and inference/auth egress. Pass the blocking integrated HAOS Core plus external Linux Worker and standalone Compose isolation checks before enabling either worker. Keep the worker disabled where proof is unavailable. |
| F0 capability profile | Review and approve or reject proposed [ADR-028](adr/028-capability-closed-agent-worker.md) before changing any F0 acceptance criterion. Until approval, keep the current all-child isolation gate unchanged. |
| F2 | Approve document selection, calibration rules, and consent behavior. |
| F3 | Validate topology and reproducible compilation and agree on the minimum asset and instance schema. |
| F4 | Approve the photo and catalog dataset, declarative formats, pivot and anchor conventions, slots, limits, and licensing. |
| F5 | Pin the Home Assistant Core and Supervisor compatibility matrix. Verify credentials, registry and subscription commands, permissions, reconnect behavior, and adapter isolation. Requalify the real Core proxy credential if enabled. Verify zero Home Assistant writes. |
| F6 | Validate the spatial export and sanitization of portable asset packages. |
| F7+ | Review consented BLE evidence and privacy, human-action authorization and physical risks, and the CAD and mobile capture contracts. |

Exact inference billing, IFC, photorealism, BLE presence, distributed
scheduling, native mobile apps, a marketplace, and a shared client library
remain follow-up decisions.

## Open contract questions

- **Codex built-in tool policy (F0).** The default pinned v2
  `ThreadStartParams` and `TurnStartParams` schemas expose no dedicated
  stable built-in tool allowlist. The exact runtime's experimental schema adds
  a named `thread/start.permissions` selector and reports its active profile;
  it also adds `isolatedDynamicTools`, whose thread response is true only when
  the host applied dynamic-only startup. On developer macOS, one authenticated
  synthetic turn returned that signal, called exactly the five declared
  architectural functions through a host bridge and HTTP MCP broker, handled
  hostile synthetic evidence, created a typed unpublished draft, validated,
  clarified, rejected an out-of-scope source, and denied a revoked grant.
  App Server, bridge, and broker still shared the host identity, the runtime
  API is experimental, and effective filesystem/process/network/IPC/auth-file
  denials and deployment qualification remain open. Verify those boundaries
  on each supported target. See the [turn result](f0-validation.md#isolated-dynamic-tools-broker-turn).
- **Linux x86_64 CPU/runtime compatibility (F0).** Qualify the exact pinned
  App Server on each intended x86_64 target, recording CPU model and
  instruction flags and completing protocol `initialize`. Upstream's current
  Linux x86_64-musl release workflow includes low-ISA App Server startup
  checks; that evidence does not transfer to Habitat's pinned binary or the
  `vypdev` runners. A Habitat PR-only workflow now runs the standard-library
  synthetic suite on the `vypdev` Linux runner group, asserts native `x86_64`
  plus Python 3.11 or newer, and checks that checkout `HEAD` equals the event
  SHA. A manual dispatch on native Linux x64,
  [52063815419](https://github.com/vypdev/habitat/actions/runs/52063815419),
  tested current branch head `33e72b5142531ee6892c058e9452a2a870a21673`:
  132 of 133 suite tests passed, one macOS raster test was skipped, and the
  selected Landlock/seccomp wrapper passed with ABI 8. The observed CPU was an
  AMD Ryzen 7 7730U with SSE2,
  SSE4.2, AVX, AVX2, BMI1, BMI2, FMA, and AES; no cgroup resource limits were
  reported. An earlier separate dispatch installed the exact pinned alpha from
  the committed npm lock and completed only stdio `initialize`/`initialized`
  in 188.618 ms. These are unit and protocol-startup samples only. Low-ISA CPU
  compatibility, process egress isolation, complete built-in/MCP child
  isolation, and deployment remain open. See the
  [F0 runtime record](f0-validation.md#technology-licensing-and-open-decisions).
  A later manual dispatch, [52068805617](https://github.com/vypdev/habitat/actions/runs/52068805617),
  passed the standalone `bubblewrap 0.11.1` marker probe on x64 but the pinned
  App Server MCP runtime reported `failed`, returned no tools, and produced no
  child-boundary report. This is a failing App Server MCP startup check; it
  supplies no child-isolation evidence. The sanitized result is in the
  [F0 record](f0-validation.md#technology-licensing-and-open-decisions).
  A second x64 run requested the Landlock/seccomp wrapper but failed at MCP
  status without an observed child report or Landlock ABI. Stable Codex
  `0.180.0` then completed initialize and ephemeral thread startup but failed
  at that same MCP status stage; the comparison does not isolate a
  version-specific cause. A stable `0.180.0` ARM64 probe passed a no-model
  synthetic MCP-child slice with selected auth, process, network, and IPC
  denials under Landlock/seccomp. A later batched initialize/initialized
  attempt exited with zero JSON messages. The probe now waits for the
  initialize response before sending `initialized`; three sequenced runs passed
  startup and the MCP-child slice, and a synthetic regression checks this
  order. This supports probe sequencing as a factor but does not prove a
  specific runtime cause. Two earlier passing runs reported an uncorroborated
  MCP spawn candidate through a broad whole-line classifier; classifier v2
  found no categories in the latest ARM64 run. The old raw logs are gone, so
  that label remains unresolved. It does not resolve the x64 failure or prove
  every child boundary.
  The earlier x64 no-model diagnostic observed a failed runtime, no tools, an
  empty child report, and a sanitized MCP handshake/transport error. The probe
  now projects bounded categories from structured log fields, with local
  sanitizer tests passing. PR #2 has been merged, so the PR/manual-only workflow
  is present on `master` and still has no `push` trigger. Latest native x64 run
  [52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
  passed 161 of 162 unit tests with one macOS skip, then stable `0.180.0`
  failed before child evidence with `mcp_child_report_unavailable` and
  `mcp_handshake_transport`; its bounded diagnostic found no categories. A
  separate host bubblewrap marker test passed but does not establish runtime
  child isolation. The subsequent manual Bubblewrap-mode run
  [52116610229](https://github.com/vypdev/habitat/actions/runs/52116610229)
  on head `4f3f2f5ae09c73f00ad3f9ec1599c22dee8cb3c9` passed the standalone
  marker check again, but the pinned alpha App Server failed before tools or a
  child report; no denial was observed. Its suite passed 163/164 tests with one
  macOS skip. No auth, model selection, inference, or HA was used, and the
  temporary state was cleaned. The runner did not enforce process-level egress
  isolation. No retry was run. See the [Bubblewrap-mode
  artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
  Follow-up manual run [52119324812](https://github.com/vypdev/habitat/actions/runs/52119324812)
  passed 166/167 tests with one macOS raster skip. Bubblewrap 0.11.1 passed the
  standalone marker control, but the exact direct launcher exited 127 without
  a child report; the alpha App Server again returned zero tools and no child
  report. The direct probe did not capture stderr, so the exit cause is unknown.
  No auth, model, inference, or HA was used; cleanup completed. The runner did
  not enforce process-level egress isolation. The latest result is a failing
  diagnostic, not child-isolation evidence. See the same artifact.
  The latest manual run [52121501710](https://github.com/vypdev/habitat/actions/runs/52121501710)
  passed 168/169 standard-library tests with one macOS skip. Bubblewrap 0.11.1
  passed the standalone marker control, while the direct launcher still exited
  127; the probe emitted `bwrap_error_unclassified` and a 195-byte count, then
  removed stderr. App Server was skipped after the direct failure. No child
  evidence resulted, and runner egress remained unrestricted. F0 stays **NO-GO**.
  The following manual run [52122540332](https://github.com/vypdev/habitat/actions/runs/52122540332)
  passed 169/170 tests with one macOS skip. Bubblewrap 0.11.1 passed the marker
  control, but the launcher again exited 127 with `bwrap_error_unclassified`
  and a 195-byte count; the added namespace and payload-exec matchers did not
  identify it. App Server was skipped. No auth, model, inference, or HA was
  used. The child-isolation gate remains **FAIL**.
  PR #1 remains open.
  See the sanitized [stable x64
  comparison](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json) and
  [ARM64 result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json).
  A later emulated Linux x86_64 userspace registered the exact five synthetic
  MCP tools with stable `0.180.0` and runtime networking disabled. That run
  used Node `24.21.0`, did not use the F0 wrapper, and did not call tools; it
  neither explains the native failure nor counts as native AMD64 support. See
  the [emulated comparison](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json).
  The local offline auth-copy smoke passed the `private` and `absent` synthetic
  labels with the same status command as the authenticated-turn probe. The
  original post-turn Docker exec error remains unexplained; the smoke does not
  change that turn's failed result. See the
  [smoke artifact](../spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json).
  The probe now classifies Docker failures without retaining raw output and
  records which auth-copy phase failed. Synthetic regressions pass; the prior
  event remains unclassified until a separately authorized turn can exercise
  that path.
  The read-only review of `vypdev/homeassistant-gateway` at commit
  `9d4e159182f7c955406c37fd372ee3ec50ed2b87` found that its Linux CI labels do
  not assert `X64`, its HA integration test is a fake, and its `linux/amd64`
  Docker packaging is built from macOS ARM64 using QEMU/Buildx with
  publication disabled. This is a useful workflow pattern but no native x64,
  live HA, or Habitat Worker evidence. Keep Habitat's native x64 qualification
  on the explicit Linux/X64 runner and do not copy the sibling's push trigger.
  See the [sanitized workflow review](../spikes/f0/artifacts/sibling-runner-workflow-review-20261229.json).
- **Agent Worker channel and pairing (F0).** ADR-027 selects the trust
  topology, OpenSSH transport, and Core-initiated private authenticated
  encrypted typed RPC. The pairing wire format,
  durable key lifecycle/recovery, egress destinations, resource budgets, and
  exact worker host/runtime remain open. Justify and obtain maintainer approval for
  any technology/dependency before implementation. The no-auth OpenSSH stdio
  prototype on OrbStack ARM64 passed host-key pinning, forced-command,
  remote-root and forwarding denial, synthetic host/client key rotation,
  new-session revocation, and Core-initiated channel checks. A separate test-only
  network-guard sidecar installed fail-closed IPv4/IPv6 rules before Worker startup and
  after guard restart; it blocked direct and DNS-resolved Worker-originated
  connections to reachable synthetic Core, HA, and LAN controls. OpenSSH is
  selected as the product transport architecture. A synthetic durable broker/job-ledger grant
  revocation denied later broker calls, closed the active SSH channel, and
  marked the job interrupted. A storage-failure case still closed the channel
  and left a retry-blocking cancel barrier. This is not product Core
  integration or a streaming-turn cancellation test. A test-only SQLite
  pairing registry passed nine unit tests for one-time code scope, immutable
  binding, key-generation CAS, and revocation. The ARM64 probe denied wrong
  home, replay, and revoked-key reconnect, but an active channel survived the
  registry revoke and was closed only by probe cleanup. On 2026-12-27, a
  combined OpenSSH forced-command and App Server process-sandbox prototype
  passed 107 synthetic ARM64 checks, including Landlock ABI 10, seccomp,
  private-marker denial, process-creation denial, denial of a `command/exec`
  RPC, and registration of five typed tools on an isolated dynamic-only thread.
  It still emitted a bubblewrap availability warning and cannot launch an MCP
  child under the current process policy. A later explicitly approved
  synthetic turn completed through the final SSH Worker and returned all five
  Core callbacks under the exact twelve-host egress policy. The original turn
  had invalid semantic assertions because the harness read direct broker
  dictionaries as MCP envelopes. After a normalizer regression, one new
  authorized turn passed all 18 semantic checks in 17,286.733 ms, including
  the typed unpublished proposal, grant-limited validation, clarification,
  hostile synthetic evidence, and revocation/denial. No CONNECT was denied.
  The overall probe is still marked failed: a post-turn Docker exec during
  auth-copy inspection failed without a classified reason, although cleanup
  completed. No inference replay is authorized. Keep the complete F0 gate
  blocked.
  Product pairing, recovery, exact provider egress, and both integrated
  deployment targets remain unqualified. Qualify
  integrated Linux standalone first, then HAOS Core with external Worker.
  A separate PR run [52162842042](https://github.com/vypdev/habitat/actions/runs/52162842042)
  passed 31 loopback-only transport checks against native Linux x86_64 OpenSSH
  10.2p1, including host-key pinning, forced-command replacement, incorrect
  key/pin rejection, PTY denial, direct-forward denial, and cleanup. The
  artifact is
  [`openssh-transport-linux-x64-52162842042.json`](../spikes/f0/artifacts/openssh-transport-linux-x64-52162842042.json).
  It does not integrate product Core/Worker pairing or close the F0 gate.
  PR-only run [52182292899](https://github.com/vypdev/habitat/actions/runs/52182292899)
  repeated the 31 native x64 OpenSSH checks on Ubuntu package
  `1:10.2p1-2ubuntu3.8`; all passed. Its 210-test suite passed 209 tests with
  one macOS-only skip. Incorrect client and host keys were rejected, arbitrary
  command and shell requests were replaced by the forced command, and PTY and
  forwarding were denied. Package fetch was outside the loopback probe, and
  cleanup removed the package and generated host keys. This remains a
  transport-only slice, not product pairing or deployment evidence. See the
  [new sanitized artifact](../spikes/f0/artifacts/openssh-transport-linux-x64-52182292899.json).
- **Model structure and deterministic artifacts (F3).** Decide how the
  schema identifies multiple buildings and outdoor spaces within one
  home. Define the reproducibility comparison for GLB and manifests
  and which compiler inputs must be pinned. Keep stable identity and
  deterministic compilation as requirements.
- **Backup and restore timing (F1–F3).** Confirm the minimum backup and
  restore slice required before F1 exposes reset. H8 describes the full
  revision, artifact restore, and private acceptance workflow in F3. The
  synthetic F0 SQLite test now exercises broker/job snapshot and restore with
  orphaned-grant revocation, but it contains no product artifacts or worker
  credentials and does not qualify the product backup or restore path. The
  focused 10-test lifecycle suite also passed in the restricted OrbStack
  ARM64 container on the pinned recorded image digest; this remains synthetic
  state evidence only.
- **Hosted identity and tenant eligibility (F0/F5).** Verify Ingress
  identity and administrator mapping, Codex account eligibility and
  official authentication flows, and the least-privilege alternatives
  for native Home Assistant reads. Published API documentation is not
  deployment qualification.

## Remaining F0 work

1. Retain the geometry spike as bounded F0 evidence and defer general
   reconstruction, roofs, and the four-floor acceptance scenario to F3. The
   current baseline and modified synthetic plans compile from reconstructed
   metric models, preserve room polygons, openings, floors, stairs, and
   independent instances, and match separate truth fixtures across 121 numeric
   values each. Deterministic GLBs pass internal checks and browser-local
   Khronos validation. The 2026-12-26 no-network OrbStack ARM64 run measured
   8.808 ms total and 18,164 KiB peak RSS for the tiny fixture; this is not
   HAOS or general workload evidence. This evidence does not satisfy F3's broader
   contract; see [F0 validation](f0-validation.md#geometry-extraction-and-compilation).
2. Resolve the App Server child boundary. The synthetic broker now has nested
   DTO allowlists and local grant/consent/CAS/idempotency tests; an opt-in
   SQLite adapter also persists grants, consent, draft CAS, and idempotency
   across broker restart. Its latest 42-test broker/HTTP/lifecycle suite
   passed on OrbStack ARM64 without network; the HTTP test proves grant
   persistence and revocation after server restart. The authenticated App
   Server model turn still used the in-memory composition, and the synthetic adapter is not
   production. The SQLite job ledger has ten regressions, including a real
   persisted broker-grant revocation after child-process restart. Neither
   spike is connected to App Server jobs. The unwrapped stdio child can still read a synthetic auth file; a test-only Landlock/seccomp wrapper on OrbStack ARM64 denied selected child paths but is not the standard App Server policy and does not qualify all built-ins or a deployment. The HTTP host bridge and broker still share the host identity. Evaluate
   separate broker and worker identities, private storage, and narrow IPC,
   then prove effective denials for process, filesystem, network, IPC,
   auth-storage, built-in capability, and MCP child paths on each target. A
   synthetic three-container probe passed these layout checks on the
   maintainer-confirmed OrbStack ARM64 host, but did not launch App Server or
   an MCP child and does not qualify a Habitat deployment or HAOS; see the
   [feasibility result](f0-validation.md#separate-identity-feasibility-probe).
   A no-auth/no-network App Server smoke on OrbStack created an isolated
   dynamic-tools thread but still logged the bubblewrap user-namespace denial.
   Its latest cleanup found no client shutdown request or exit notification in
   the pinned protocol schema: stdin EOF left the process alive, and SIGINT
   ended it with nonzero status `-2`. The smoke remains failed for clean
   shutdown and sandbox qualification. A later no-model probe wrapped an actual App Server-launched MCP child in the test-only Landlock/seccomp wrapper; selected synthetic auth, parent-process, process-creation/exec, loopback HTTP, and pathname Unix-socket denials passed after positive controls. It does not qualify the standard sandbox, all built-in tools, live inference, HAOS, or a Habitat deployment. See the [child result](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json).
   On 2026-12-27, a direct App Server process probe applied Landlock ABI 10
   and seccomp before `exec`; the App Server saw only five allowlisted
   environment names, could not open a synthetic auth marker, could not
   `fork`, and had no process children. Parent positive controls opened the
   marker and created/reaped a child. App Server initialized, denied a
   synthetic built-in `command/exec` for `/bin/true`, and exited 0 on stdin
   EOF. It sent no `thread/start`, model identifier, auth, inference, or HA
   RPC. This narrow process smoke passes; it does not qualify every built-in,
   tool child, model-originated turn, or deployment. See the [process result]
   (../spikes/f0/artifacts/app-server-process-sandbox-arm64.json).
   A networkless ARM64 rerun of the diagnostic and Landlock launcher unit
   modules then passed 23/23 tests, including phase-report schema and
   fail-closed behavior. It did not rerun the App Server MCP handshake; the
   native x64 child boundary and full deployment gates remain open. See the
   [test record](../spikes/f0/artifacts/landlock-diagnostic-tests-arm64.json).
   A follow-up no-auth App Server run did re-exercise the ARM64 MCP child: it
   connected, called all five synthetic tools, and emitted the strict phase
   report with all nine child controls passing. This remains a fixed-grant
   wrapper probe, not full built-in or deployment qualification. See the
   [phase result](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64-phase-report.json).
   A combined no-auth/no-model OpenSSH run then installed that process policy
   in the forced-command launcher before App Server exec. All 103 recorded
   checks passed, and the same synthetic marker and command denial held over
   SSH. The prototype copied Python 3.14.11 and libffi from the pinned Codex
   image with exact file hashes. It still does not prove a typed Core broker
   channel or MCP child execution: this policy blocks child creation, and the
   ARM64 Worker runtime still logs its bubblewrap availability warning. A
   native x64 test-only Bubblewrap launcher also failed before child evidence;
   its standalone marker pass does not qualify runtime isolation. Keep F0
   isolation open.
   A later no-model host bridge called the five synthetic broker tools with
   scoped grants and passed on OrbStack. A corrected no-model remote-MCP
   probe also connected to the separate broker over `/mcp`, listed and called
   all five tools across UIDs 1000/1001, and passed DTO, proposal, validation,
   clarification, and scope checks. The first run used a fixed fixture grant;
   a durable follow-up bound a hashed session token to a thread-scoped
   synthetic grant and verified revocation after all five calls. App Server
   still required SIGKILL after stdin EOF and SIGTERM (exit `-9`); this does
   not qualify model-originated calls or effective isolation. An
   integrated worker probe started
   App Server under a separate UID and passed 30 of 31 checks; graceful
   shutdown failed and no MCP child was launched. A later no-model remote-MCP
   worker run bound a SHA-256-persisted session token to a thread-scoped
   synthetic grant, called all five tools, verified revocation, saw no App
   Server child, and shut down cleanly. The runtime exposed no configured MCP
   server with `isolatedDynamicTools=true`, so that run used `false` and does
   not establish built-in capability isolation. The dynamic-only configuration
   now places the worker only on its internal worker network. A synthetic
   health probe that previously reached broker `/healthz` with HTTP 200 now
   reports denial, while the dual-homed bridge completes grant-bound calls.
   The remote-MCP variant uses an explicit Compose override to attach the
   worker to the broker network and reports HTTP 200 by design. The latest
   2026-12-26 one-run samples were 5,043.091 ms to thread creation, 7.723 ms
   across five dynamic bridge broker calls, 80 ms App Server CPU, and RSS of
   93,260 / 122,300 KiB; the remote-MCP run measured 5,037.768 ms, 8.907 ms,
   170 ms, and RSS of 93,384 / 143,320 KiB. The runner now fails closed when it
   cannot collect post-tool status; both reruns collected status, exited
   cleanly, and removed their containers and networks. These no-model
   observations are not workload budgets. One earlier explicitly approved
   authenticated synthetic turn completed with a delta and zero tool calls, but
   the exact three-host proxy denied 16 attempts to nine other hosts. A later
   one-turn probe was interrupted before any broker call by nine denied
   `*.oaiusercontent.com:443` destinations. After a grouped approval enumerated
   exactly twelve TCP/443 hosts, one turn completed on OrbStack ARM64 on
   2026-12-26T23:45Z: the model called the exact five broker tools, hostile
   synthetic evidence was exercised, a typed draft remained unpublished, scope
   and revocation checks passed, and the proxy recorded zero denials. The
   sanitized artifact reports 16,052.773 ms turn time, 636.359 ms thread setup,
   a read-only auth mount with temporary auth copy removal, and clean App Server
   shutdown. The single-run approval is consumed. This does not establish a
   product egress policy, child isolation, cancellation/recovery, workload
   budgets, HAOS, x64, or integrated deployment qualification. Keep agent
   isolation and F0 deployment qualification open.
   A no-network ARM64 follow-up confirmed `Seccomp: 2`, `NoNewPrivs: 1`, and
   bubblewrap's `--unshare-user` permission denial under the daemon's built-in
   seccomp profile. User-namespace sysctl paths were unavailable inside the
   container, so the exact cause remains undetermined; no policy was relaxed.
   See the [diagnostic artifact](../spikes/f0/artifacts/app-server-linux-userns-diagnostic-arm64.json).
   A native x64 no-wrapper App Server probe [52136652944](https://github.com/vypdev/habitat/actions/runs/52136652944)
   omitted the model field and reproduced the MCP handshake failure with zero
   tools and no child report. This confirms the failure is independent of
   model configuration but leaves the child boundary unresolved; see the
   [follow-up artifact](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json).
   A later native x64 no-auth/no-model run [52139625450](https://github.com/vypdev/habitat/actions/runs/52139625450)
   passed App Server startup and the exact five-tool catalog under a test-only
   Landlock/seccomp MCP-child wrapper, observing ABI 8 and selected boundary
   denials with reachable loopback controls. This resolves the wrapped probe's
   startup failure for this configuration, not the unwrapped auth-file leak,
   all built-ins or descendants, runner egress, or deployment qualification.
   F0 isolation remains open; see the
   [sanitized artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json).
   A follow-up stable Codex `0.180.0` run [52141050276](https://github.com/vypdev/habitat/actions/runs/52141050276)
   passed the same Landlock/seccomp MCP-child slice when its child used
   `/usr/bin/python3`. This confirms the wrapped stable handshake issue was
   caused by the prior child interpreter selection for this configuration.
   It does not resolve the unwrapped auth-file leak or nested Bubblewrap
   failure, and it does not qualify every child or deployment. See the
   [stable x64 result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).
   Upstream source review of the exact stable `rust-v0.180.0` tag says
   filesystem-restricted commands require Bubblewrap and its legacy Landlock
   mode cannot isolate App Server Unix sockets. Keep that wrapper evidence
   partial; do not treat it as a substitute for built-in child isolation. The
   nested failure cause remains unconfirmed. See the [tagged sandbox
   contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md).
3. Qualify genuine Supervisor/HAOS and the maintainer-confirmed standalone
   Habitat Compose host separately. Record native or emulated architecture,
   Ingress identity, storage, lifecycle, runtime versions, and the complete
   [F0 isolation gate](../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate).
   The maintainer identified OrbStack ARM64 as the standalone Compose target.
   No Habitat deployment package is present there yet; the ordinary local
   `homeassistant.local` name did not resolve from the shell. Two no-auth,
   no-model ARM64 worker probes with separate bridge, broker, and worker UIDs
   confirmed that the broker could not open the worker's private synthetic
   auth marker (`ENOENT`). They do not prove child-to-auth-file denial or full
   built-in capability isolation; the remote-MCP variant used
   `isolatedDynamicTools=false`. On 2026-12-26 the
   HA Green sample harness was updated to 0.1.4 and started and stopped from
   the authenticated UI. Ingress returned 200, the direct Terminal peer
   returned 403, and read-only opens of the launcher-parent and container-init
   environment files returned `EACCES` without reading bytes. The allowlisted
   child omitted the tested HA-token names; the launcher parent contained the
   `SUPERVISOR_TOKEN` and `HASSIO_TOKEN` names. The marker digest matched the
   previous observation across initial start, Supervisor restart, and an
   explicit stop/start; the harness was left stopped. No settings changed and the harness made no direct Home Assistant API or service call. A separate user-authorized read-only UI recheck confirmed the Green model and software versions; no entity state was inspected, no service was invoked, and device identifiers from the hardware table were not retained. An earlier Home Assistant Hardware page snapshot showed 18% host CPU and 2.6/4 GB
   memory while the harness was stopped; this is not app workload evidence.
   Synthetic harness 0.1.4 separately passed fourteen Compose assertions on
   native ARM64 and emulated AMD64. These are sample package-contract checks
   only and do not qualify App Server or agent isolation or a Habitat
   deployment.
4. Measure startup, turn latency, memory, CPU, recovery, extraction, and
   compilation on actual target hardware. The runtime pin under test remains
   `0.180.0-alpha.5.1`; an official registry review found stable `0.180.0`,
   and a disposable ARM64 probe limited registry egress to
   `registry.npmjs.org:443`. The first run used a 384 MiB temporary filesystem;
   npm omitted the ARM64 optional package and the exact-package retry failed
   with `ENOSPC`. A later run used 1 GiB, installed
   `@openai/codex-linux-arm64@0.180.0-linux-arm64`, matched `codex --version`,
   completed stdio `initialize`/`initialized` in 69.620 ms, matched the checked
   response shape, and exited cleanly. The successful run used three allowed
   registry CONNECTs and no auth, model list, turn, inference, or HA access.
   This resolves the startup failure as temporary-storage exhaustion for the
   optional package; it does not qualify the runtime for deployment or justify
   changing the project pin. F0 now commits a SHA-512 npm lock for the wrapper
   and six platform aliases; a no-network ARM64 initialize-only run passed
   after `npm ci`. The pinned image also has a verified 45-record installed
   APK inventory. These checks do not make a fresh Dockerfile build
   reproducible: its global npm install does not consume the lock, and the APK
   inventory does not pin Alpine repository inputs. The 147 npm manifests are
   still an installed-image snapshot. Keep dependency closure, notices,
   licensing, redistribution, and target support open with maintainers.
   A follow-up native Linux x64 snapshot for stable `0.180.0` on commit
   `b24b182` passed the 282-test synthetic suite, installed exactly two
   packages from the seven-record cross-platform lock, verified all 38 bundle
   source-manifest hashes, and recorded the bundled voice `NOTICE.md` and
   seven license-file hashes. It does not replace the ARM64 image inventory
   or resolve base-image dependencies, notice reconciliation, or redistribution
   approval. See the [x64 inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52626300202.json).
   A separate stable x64 child probe on the same commit started an ephemeral
   thread under outer Bubblewrap, then failed the `readOnly` built-in
   `command/exec` at `namespace_setup` before child evidence; the nested MCP
   status also failed with zero tools. This records a current **FAIL** for
   that tested child path and does not identify the Bubblewrap operation or
   qualify any boundary. Keep R-SEC-02 **FAIL** and F0 **NO-GO**. See the
   [sanitized child artifact](../spikes/f0/artifacts/codex-stable-0.180.0-outer-bwrap-builtin-x64-52627455548.json).

   An offline reconciliation later matched the stable ARM64 candidate's 45
   exact APK name/version entries to the existing installed-package inventory
   and confirmed all 45 inventory records contain license metadata. The
   candidate and inventory share the same base-image digest. The stable npm
   lock hash also matches the native x64 Codex inventory. This closes only
   metadata consistency; the candidate image was not rebuilt, dependency
   notices and license expressions still need maintainer review, and no
   redistribution approval is implied. See the [sanitized
   reconciliation](../spikes/f0/artifacts/stable-runtime-license-reconciliation-20261230.json).
5. Keep F1 blocked until the evidence and required maintainer approvals are
   complete. The [F0 validation record](f0-validation.md) lists the observed
   results and exact remaining qualification gaps.

The latest native x64 Bubblewrap retest, [run 52144642652](https://github.com/vypdev/habitat/actions/runs/52144642652),
passed the App Server-launched synthetic MCP-child slice and all 12 child
checks, including same-sandbox descendant isolation. A parent-side check
confirmed the HTTP and Unix positive controls were used only before
confinement. It used no auth, model listing, inference, or HA; runner process
egress was not isolated. Treat this as a test-only child
PASS. Full built-in/child coverage, production egress and both deployment
topologies remain open, so F0 stays **NO-GO**. See the
[sanitized result](../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json).

Follow-up manual run [52149058285](https://github.com/vypdev/habitat/actions/runs/52149058285)
passed the same test-only MCP-child slice with stable Codex `0.180.0` under
Bubblewrap `0.11.1`: all five synthetic tools connected, all 10 child checks
and all 13 Bubblewrap controls passed, including same-sandbox descendant and
IPv4/IPv6 denial. It used no auth, model selection, inference, or HA. The runner
did not enforce process-level egress isolation. This confirms the stable
runtime can complete this no-model path under Bubblewrap but does not close
the unwrapped auth-file leak or qualify built-ins, all child paths, production
egress, or either deployment topology. F0 remains **NO-GO**. See the
[sanitized stable artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json).

Native x64 run [52153009326](https://github.com/vypdev/habitat/actions/runs/52153009326)
also passed stable `0.180.0` App Server initialize-only startup under an outer
test-only Bubblewrap boundary. It denied reachable synthetic host controls,
isolated user/mount/PID/network/IPC/UTS namespaces, exposed only loopback, and
exited cleanly after `initialize`/`initialized`. This adds process-startup
evidence alongside the prior MCP-child slice, but does not exercise built-ins
or descendants, resolve the unwrapped auth leak, or qualify product egress or a
deployment. F0 remains **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json).

Manual native x64 run [52168106368](https://github.com/vypdev/habitat/actions/runs/52168106368)
then passed selected stable Codex `0.180.0` child paths inside outer
Bubblewrap `0.11.1`: direct `command/exec`, one App Server-launched synthetic
stdio MCP child, and a descendant from each. Reachable synthetic host controls
were denied in all four processes; the checks covered auth/file/PID,
IPv4/IPv6, Unix IPC, DNS, Docker socket, effective capabilities, environment,
and inherited namespaces. No model catalog, turn, inference, auth, or HA was
used. This proves selected test-only containment, not every built-in/MCP
implementation or the production Worker policy. The unwrapped auth-file leak,
product egress, and supported deployment topologies remain open. F0 remains
**NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52168106368.json).

OrbStack ARM64 then passed a separate locked stable `0.180.0` no-model
Compose probe. `npm ci --ignore-scripts` used the committed candidate graph
with digest `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`;
the 2026-12-27 rerun connected all five synthetic tools and passed selected
Landlock/seccomp child denials after reachable controls were confirmed. Three
npm registry CONNECTs were allowed and none denied. The initialize RPC took
77.547 ms and MCP readiness took 10,158.846 ms. Peak CPU was 108.59%, peak
memory was 639,002,214 bytes, and cleanup removed all project containers and
networks. App Server logged that its built-in Bubblewrap could not create user
namespaces; the selected child boundary came from the external test wrapper.
This confirms a reproducible ARM64 runtime path for this slice, not all
built-ins, the product egress guard, or an integrated deployment. F0 remains
**NO-GO**.
See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json).

Native x64 run [52173333264](https://github.com/vypdev/habitat/actions/runs/52173333264)
installed the same lock with `npm ci --ignore-scripts`, verified the native
x64 package alias, and passed the 204-test suite with one macOS-only skip.
The no-model MCP child connected all five synthetic tools and passed selected
Landlock/seccomp denials. This broadens runtime-package evidence to native
x64, but leaves full child isolation, process egress, and deployment
qualification open. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-lock-x64-52173333264.json).

Manual stable x64 run [52176244994](https://github.com/vypdev/habitat/actions/runs/52176244994)
then passed the outer Bubblewrap slice for a direct `command/exec` child and
one App Server-launched synthetic MCP child, including one descendant from
each. All reachable synthetic auth/file/PID, IPv4/IPv6, and Unix controls were
denied inside the outer boundary; environment, DNS, Docker socket, HA-token
names, namespaces, and capabilities were checked. It used the locked stable
`0.180.0` package with lifecycle scripts disabled and no auth, model, inference,
or HA. Runner process egress was not isolated. This adds selected built-in and
descendant evidence only; it does not close complete child isolation, product
egress, or either deployment topology. F0 remains **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52176244994.json).

PR synchronize run [52178314364](https://github.com/vypdev/habitat/actions/runs/52178314364)
then passed the immutable-SHA-pinned PR workflow on native Linux x64: 209/210
standard-library tests, one macOS-only skip, and all 31 synthetic OpenSSH
transport checks. This validates the PR test path; it adds no authenticated
runtime, worker isolation, egress, or deployment evidence. The workflow remains
limited to PR and manual dispatch events.

A local ARM64 OpenSSH/App Server rerun on commit
`41df35688890b2e79fc3e6f6e5600453349bb500` passed 109/109 no-auth checks for
the SSH channel, pairing and key rotation/revocation, guard failure/restart,
reachable synthetic Core/HA/LAN and SSRF controls, and selected App Server
process controls. A first marker read hit a transient Docker CLI pthread
creation failure; the single rerun with `GOMAXPROCS=2` passed after cleanup.
No auth, model listing, inference, HA, provider egress, or package download
occurred. Child creation remains denied and Bubblewrap unavailable, so no MCP
or built-in children were tested. This is synthetic transport evidence and
does not close the deployment or isolation gate. See the [run-specific
artifact](../spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json).

A read-only check on the real HAOS Green host found its installed `0.1.4`
Supervisor harness stopped. It was started manually for a health response
and stopped afterward. The response confirmed the ARM64 ingress/environment
slice and no forbidden HA token names in the UID-1000 child, with parent token
name presence retained only as booleans. No token values, entities, or
services were accessed. The app states it is not the Habitat runtime; this
does not qualify Core or an external Worker. See the [sanitized UI
record](../spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json).

On 2026-12-28, a read-only check from the authenticated HA Green session
found the user-supplied candidate worker hostname resolving, TCP 22 open, and
the same Ed25519 host-key fingerprint in two consecutive scans. Manual run
[52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222)
matched it to the current native x64 runner's local Ed25519 host key. No SSH
login or Home Assistant API request occurred. This correlates the current
endpoint key with the runner but does not verify persistence across restart,
install the Worker, or qualify isolation or HAOS deployment. See the
[sanitized reachability record](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json).
The latest x64 stable `0.180.0` child probe [52183814778](https://github.com/vypdev/habitat/actions/runs/52183814778)
adds selected Bubblewrap-contained child/grandchild evidence only. F0 remains
**NO-GO**.

PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760)
continued x64 diagnostics after the built-in sandbox failed. Its direct
Bubblewrap probe and separate stable `0.180.0` App Server MCP-child probe
passed selected controls; the latter connected all five synthetic tools and
passed selected child and descendant checks. The built-in `readOnly` command
still failed with `namespace_setup`, and its nested MCP status reported
failure with zero tools. The runner's process egress was not isolated. This
does not close built-in child isolation or qualify either deployment topology.
F0 remains **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).

Follow-up PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
recorded AppArmor enabled with unprivileged user-namespace restriction `1`;
host `unshare` failed while system Bubblewrap passed. Active profiles were
unreadable, so this is not a confirmed cause for the built-in sandbox failure.
The separate custom MCP child again passed selected synthetic controls, but
the Codex built-in `readOnly` command still failed `namespace_setup`. No host
policy changed and the complete gate remains **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

PR run [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) added a standalone stable `0.180.0` sandbox check on native Linux x64. `codex sandbox -- /usr/bin/true` and the App Server built-in `readOnly` child both failed with safe `namespace_setup` markers and no child report; MCP status was failed with zero tools. The direct system Bubblewrap control and custom App Server MCP wrapper passed selected synthetic checks. This narrows the failure to the stable Codex sandbox paths tested, without identifying its exact cause or proving that all nested namespace creation is unavailable. Runner egress was not isolated. F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json).

PR run [52211693982](https://github.com/vypdev/habitat/actions/runs/52211693982) passed its synthetic suite and transport checks. The direct stable `0.180.0` sandbox startup passed, but the App Server `command/exec` child could read synthetic host/auth controls and shared host namespaces. The test-only Bubblewrap MCP child denied selected controls but failed environment allowlisting and descendant reporting. The HA Green read-only observation also confirmed DNS/TCP 22 and a host-key match to the runner used in workflow run 52186776222; the endpoint was not tied to a runner interface and no SSH session was opened. F0 remains **NO-GO**. See the [direct-host artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52211693982.json) and [HA reachability artifact](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json).

PR synchronize run [52213020128](https://github.com/vypdev/habitat/actions/runs/52213020128) reproduced the built-in child leakage and MCP environment/descendant failures while the standard suite and transport checks passed. This confirms repeatability for this synthetic runner probe but leaves F0 **NO-GO**. See the [run-specific artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52213020128.json).

PR run [52214589289](https://github.com/vypdev/habitat/actions/runs/52214589289) shows the custom Bubblewrap MCP child and its descendant passing selected isolation checks with a strict environment allowlist. The built-in child still has host/auth file access and no separate namespaces. This advances one synthetic MCP slice while leaving complete isolation **FAIL** and F0 **NO-GO**. See the [run artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52214589289.json).

Source review of exact Codex `0.180.0` found that stable `command/exec`
cannot express restricted read roots through `sandboxPolicy`; its
`permissionProfile` selector is experimental and absent from the committed
stable schema. This does not close the built-in child failure. F0 remains
**NO-GO** until all child paths pass on each selected deployment topology.

The native x64 experimental-profile probe in PR run
[52218639249](https://github.com/vypdev/habitat/actions/runs/52218639249)
selected `f0-isolation`, but stable `0.180.0` `command/exec` exited 1 before
the child report with the sanitized category `bubblewrap_setup`. The profile
did not establish a denial and is not a replacement for independently enforced
isolation. F0 remains **NO-GO**; see the
[run artifact](../spikes/f0/artifacts/codex-stable-0.180.0-experimental-profile-x64-52218639249.json).
Same-run AppArmor and user-namespace diagnostics are consistent with a
Bubblewrap prerequisite failure but do not prove causation. The tagged [Codex
Linux sandbox notes](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md)
describe those prerequisites. No host policy was changed.

PR run [52230597586](https://github.com/vypdev/habitat/actions/runs/52230597586)
passed the native x64 237-test synthetic suite (one macOS-only skip) and all
31 loopback OpenSSH transport checks. It also reproduced the stable `0.180.0`
built-in child `namespace_setup` failure; the custom Bubblewrap MCP child
passed only its selected synthetic checks. The manual HA-to-runner SSH job was
skipped, so endpoint correlation has not become an authenticated SSH session
or external Worker deployment. F0 remains **NO-GO**; see the
[run record](f0-validation.md) and
[automation contract](../specs/repository-automation.md).

Follow-up PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086)
captured only runner ID classes and mapping shapes. All IDs were within the
32-bit range and both maps were full identity mappings, which rules out the
high-UID condition in upstream Codex issue #71275 for this runner. The built-in
still failed `namespace_setup` inside Bubblewrap; the direct-host probe also
failed without a typed child report, while the separate MCP child passed
selected controls. AppArmor remains a possible but unproven nested namespace
cause; no host policy changed. HA-to-runner SSH remained skipped. F0 remains
**NO-GO**; see the [sanitized run record](../spikes/f0/artifacts/f0-pr-52233882086.json).

The native OrbStack ARM64 stable `0.180.0` diagnostic passed locked package
installation and initialize, then failed both standalone Codex sandbox startup
and the built-in child at `namespace_setup`; no child report appeared and MCP
status was `failed`. Only the synthetic npm-registry package path was allowed.
This adds a second architecture with the same built-in isolation **FAIL**; it
does not change F0 **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-builtin-child-arm64.json).

PR run [52238443220](https://github.com/vypdev/habitat/actions/runs/52238443220)
passed 239 of 240 native x64 standard-library tests and all 31 loopback
OpenSSH checks. Stable `0.180.0` again failed to report the built-in child
under outer Bubblewrap with `namespace_setup`; the dynamic-only thread and
separate custom MCP child passed selected controls. The required built-in gate
failed and HA-to-runner SSH jobs were skipped. These results leave R-SEC-02
and F0 **FAIL / NO-GO**. See the [sanitized run record](../spikes/f0/artifacts/f0-pr-52238443220.json).

The first manual HAOS external-worker probe [52239982739](https://github.com/vypdev/habitat/actions/runs/52239982739) stopped before opening its temporary SSH listener because npm was missing from the runner PATH. The workflow now sets up Node 24.20.0 before installing the locked runtime. The one-use key files were removed from HA Terminal; no SSH session occurred. The corrected follow-up and unresolved TCP path are recorded below. The HAOS worker gate remains **BLOCKED**. See the [first sanitized attempt record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228.json).

PR run [52241284230](https://github.com/vypdev/habitat/actions/runs/52241284230) confirmed the Node/npm toolchain and exact stable runtime install on the native x64 diagnostics job. The HA-only job remained skipped. Built-in child isolation still fails, and no HAOS transport session was established; F0 remains **NO-GO**. See the [sanitized run artifact](../spikes/f0/artifacts/f0-pr-52241284230.json).

The temporary test launcher also now rejects every forced-command invocation
after the first atomic claim. Seven focused tests pass, but no live SSH session
has exercised the change. The HAOS external-worker gate stays **BLOCKED** until
an authorized end-to-end attempt succeeds.

PR run [52243320823](https://github.com/vypdev/habitat/actions/runs/52243320823) confirmed the one-session claim regression on native Linux x64. Stable Codex built-in isolation remains failed and the HA-only job was skipped; the HAOS external-worker gate stays **BLOCKED** and F0 stays **NO-GO**. See the [sanitized run artifact](../spikes/f0/artifacts/f0-pr-52243320823.json).

Run 52243320823 also recorded AppArmor enabled with
`apparmor_restrict_unprivileged_userns=1`, a failed unprivileged user-namespace
probe, and a passing host Bubblewrap marker control. Active AppArmor profiles
were unreadable. This is consistent with the nested-Bubblewrap/AppArmor
scenario in [upstream issue #48681](https://github.com/openai/codex/issues/48681),
but it does not prove that the profile caused this runner's Codex failure. No
host policy changed; the built-in isolation gate remains **FAIL**.

Manual run [52244929689](https://github.com/vypdev/habitat/actions/runs/52244929689) passed 241/242 synthetic tests on native Linux x64, installed the corrected locked runtime, and started the temporary listener. HA Terminal observed `ubuntu.runner:2222` closed, so host-key pinning failed before SSH or App Server RPC. The run was canceled at 5m08s; runtime cleanup passed and HA confirmed the key files absent and port closed. The HAOS external-worker gate remains **BLOCKED** because the TCP path is unresolved; F0 remains **NO-GO**. See the [sanitized attempt record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-02.json).

The next authorized one-shot run [52251112170](https://github.com/vypdev/habitat/actions/runs/52251112170) passed the 242-test native x64 suite (one macOS-only skip) and installed locked Codex `0.180.0`, but its port-2222 bind preflight failed with `temporary_ssh_port_unavailable` before sshd startup. HA received no endpoint; no SSH or App Server RPC occurred. Cleanup passed and HA Terminal confirmed the ephemeral key files were removed and port 2222 closed. The HAOS worker gate remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized attempt record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-03.json).

PR run [52252966217](https://github.com/vypdev/habitat/actions/runs/52252966217) found port 2222 in use and port 2223 locally bindable on the x64 runner using a bind-and-close check with no listener or remote connection. This does not prove HA reachability or qualify the transport. Its x64 suite passed 247/248 tests with one macOS-only skip and its 31 local OpenSSH checks passed; the stable Codex built-in isolation gate still failed. The HAOS worker gate remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized port preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228.json).

Manual run [52268906659](https://github.com/vypdev/habitat/actions/runs/52268906659) used the one-shot maintainer approval for port 2222. The native x64 suite passed 251/252 tests (one macOS-only skip); the runner again failed its local bind preflight with `temporary_ssh_port_in_use`, before `sshd` startup. HA made no SSH connection or App Server request. Runner cleanup passed, and HA confirmed the temporary key pair was removed and the port closed. The HAOS external-worker gate remains **BLOCKED**; F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-05.json).

Manual run [52270556359](https://github.com/vypdev/habitat/actions/runs/52270556359) enabled only the local bind-and-close port diagnostic. It passed 251/252 native x64 tests (one macOS-only skip); port 2222 was in use and 2223 was bindable on the runner instance used. The SSH and identity jobs were skipped, and no listener or remote connection occurred. The snapshot does not prove HA reachability or availability across the runner group and does not qualify the transport. The HAOS worker gate remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228-manual-02.json).

PR run [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849)
again passed the x64 suite and 31 OpenSSH checks but failed stable Codex's
built-in child startup before a boundary report. Dynamic-only App Server
startup and the separate custom MCP Bubblewrap slice passed selected controls;
HA-to-runner jobs were skipped. The runner sandbox diagnostics repeated the
same unresolved AppArmor/user-namespace restriction. F0 remains **NO-GO**. See
the [sanitized run record](../spikes/f0/artifacts/f0-pr-52247920849.json).

The same stable `0.180.0` failure and AppArmor/user-namespace settings were then compared across four distinct native x64 runner names, `ubuntu-runner-1` through `ubuntu-runner-4`. All four runs reported the same namespace probe results and failed the built-in child before a report. This broadens the evidence beyond one machine but does not prove the sampled names exhaust `vypdev` or identify AppArmor as the direct cause. See the [sanitized comparison](../spikes/f0/artifacts/f0-vypdev-x64-runner-namespace-pool-20261228.json).

The corrected OrbStack ARM64 guard preflight later passed 109/109 synthetic
checks. IPv4/IPv6 default-DROP was present before Worker creation and after
guard restart; positive controls established synthetic Core/HA/LAN and
internal-DNS reachability before policy, and Worker peer plus DNS-resolved
SSRF traffic stayed blocked before startup, after guard failure, and after
restart. Provider egress, product lifecycle, and both supported deployment
topologies remain unqualified. This is partial F0 evidence and does not change
the **NO-GO** gate. See the [run-specific artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228.json).

A disposable Ubuntu 24.04.5 ARM64 VM on OrbStack passed stable Codex
`0.180.0` App Server initialize-only stdio and selected built-in sandbox
controls, including local TCP and outside-workspace write denial. A direct
`command/exec` child under `readOnly`; its `kill -0` parent-PID probe and connection to the host
loopback listener were denied, but the child read a synthetic auth file
outside its workspace and inherited an `OPENAI_API_KEY` marker. This is a
**FAIL** for child credential isolation, with selected process and network
probes passing. It is not a standalone Compose
or HAOS deployment pass. F0 remains **NO-GO**; see the
[sanitized runtime artifact](../spikes/f0/artifacts/codex-stable-0.180.0-orbstack-vm-arm64-20261228.json).

A separate stable `0.180.0` ARM64 probe using the configured default profile `f0-isolation` denied one direct child read of synthetic `CODEX_HOME/auth.json` with the App Server environment restricted to four allowlisted names. This is a targeted improvement over the known `sandboxPolicy: readOnly` leak, which remains a **FAIL**. The checked-in reproducer passed on the disposable VM. MCP descendants, the full built-in matrix, network/guard restart, provider turn, and supported deployments remain unqualified. Keep R-SEC-02 **FAIL**, F0 **NO-GO**, and the Agent Worker disabled; see the [sanitized observation](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-arm64-20261228.json).

The exact probe also passed on native x64 in [manual run 52286683945](https://github.com/vypdev/habitat/actions/runs/52286683945), with 252 suite tests, one macOS-only skip, and no failures. This establishes only the tested direct-child auth path; runner egress was not isolated, and MCP descendants and both supported deployments remain unqualified. The full F0 gate remains **NO-GO**. See the [sanitized x64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-x64-52286683945.json).

A later ARM64 test-only outer-Bubblewrap matrix passed one default-profile direct command child, one nested-Bubblewrap synthetic MCP child, and one descendant for each. The observed parent procfs environment was readable but allowlisted with no synthetic access token or checked HA-token names. This is a targeted runtime result, not standalone Compose or HAOS qualification. The native x64 matrix passed the synthetic suite but stopped at `thread/start` before any child or MCP call; the HA Green one-shot SSH test also stopped before listener startup because port `2222` was occupied. F0 remains **NO-GO**, the Worker stays disabled, and no phase gate changed. See [F0 validation](f0-validation.md).

The subsequent OrbStack ARM64 container diagnostic failed to establish Bubblewrap proc isolation under the default Docker security profile. Narrow temporary syscall allowances worked only for a minimal run without proc, and proc mounting still failed when seccomp or AppArmor was independently unconfined. The cause is unresolved; no temporary profile is approved for product use. Keep standalone Compose **BLOCKED** until Worker child isolation succeeds under a justified, restrictive container policy and is repeated in the intended deployment. See the [sanitized diagnostic](../spikes/f0/artifacts/bwrap-container-seccomp-diagnostic-arm64-20261228.json).

Kernel procfs rules and Bubblewrap issue #738 remain plausible explanations for the separate OrbStack proc-mount denial. The latest native x64 matrix also failed with user namespace alone and no proc mount, while its bounded mount summary found none of the seven checked proc overmounts. Therefore outer procfs masking cannot explain the shared x64 failure; its exact operation and errno remain unknown. `unmask=ALL`, reuse of the outer procfs, and host-policy relaxation are not acceptable workarounds. A dedicated Linux VM remains an allowed qualification path if nested container isolation cannot meet the kernel restrictions. See [F0 validation](f0-validation.md) and the [latest x64 matrix](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

Manual HA Green attempt [52305523546](https://github.com/vypdev/habitat/actions/runs/52305523546) passed the 259-test native x64 suite but failed its bind preflight because `ubuntu.runner:2222` was occupied. No listener or SSH session started, and both runner runtime and HA one-use key cleanup passed. The HAOS external-worker gate stays **BLOCKED**; this run does not qualify or disprove OpenSSH. F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-07.json).

The one explicitly approved follow-up [52323225106](https://github.com/vypdev/habitat/actions/runs/52323225106) again failed closed at the runner's port-2222 bind preflight, before `sshd` started. HA made no SSH connection; the one-use key pair was removed from HA Terminal and runner runtime cleanup passed. The attempt is consumed, so this record does not authorize another run or port. HAOS external-worker transport remains **BLOCKED** until a separately approved reachable endpoint can satisfy the host-key and forced-command checks. F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-08.json).

The follow-up native x64 diagnostic [52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276) shows a passing direct Bubblewrap probe and passing unprivileged outer boundary, but nested Bubblewrap fails at `namespace_setup` with empty effective capabilities in the outer child. The direct cause remains unproven. This does not qualify Codex children or either deployment; keep R-SEC-02 **FAIL**, HAOS transport **BLOCKED**, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52314297276.json).

The next dispatch [52321980975](https://github.com/vypdev/habitat/actions/runs/52321980975) passed 269 of 270 native x64 synthetic tests and repeated the same nested Bubblewrap failure. The captured mount summary showed no checked proc overmounts or proc submounts, while the errno projection remained unknown. This narrows the observation but does not identify a safe cause or workaround. R-SEC-02 remains **FAIL**, HAOS transport **BLOCKED**, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52321980975.json).

Manual dispatch [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312) passed the native x64 synthetic suite (270 passed, one macOS-only skip) and direct/outer Bubblewrap controls. All seven nested variants failed with `namespace_setup`, including the user namespace alone without proc; errno remained unknown. This confirms the checked probe fails before the additional namespace options can be isolated, but it does not identify the cause or qualify Codex child isolation. R-SEC-02 remains **FAIL**, HAOS transport **BLOCKED**, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

Manual stable-runtime dispatch [52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325) passed 269/270 synthetic tests, installed stable Codex `0.180.0`, and initialized App Server. `thread/start` then returned typed RPC error `-32603` categorized `namespace_setup`, before any ephemeral thread or child started. The provider-token marker was synthetic; no provider authentication, model, inference, or HA access occurred, and temporary cleanup passed. This is a **FAIL** for that tested startup path and does not establish a child boundary or exact cause. R-SEC-02 remains **FAIL** and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-x64-52325691325.json).

Source review of the exact `rust-v0.180.0` and `rust-v0.181.0-alpha.33` sandbox files found upstream `0eeaeab` only in the alpha implementation, changing Bubblewrap mask handling for a missing `deny_read` path. This remains a plausible link to stable `namespace_setup`, not a confirmed cause. The single approved x64 alpha run [52355596846](https://github.com/vypdev/habitat/actions/runs/52355596846) installed the exact alpha and completed its package/license inventory, but its test harness failed `only_allowlisted_environment_present` before App Server execution because it omitted the synthetic expected-version variable from the allowlist. No alpha RPC or runtime result exists. The approval is consumed; a new runtime attempt needs separate approval, and stable `0.180.0` remains pinned. The separate HAOS SSH attempt [52323225106](https://github.com/vypdev/habitat/actions/runs/52323225106) stopped at occupied port `2222`, before listener startup; its one-shot approval is consumed. OpenSSH remains the selected architecture candidate, not a qualified deployment transport. F0 remains **NO-GO**; see [F0 validation](f0-validation.md).

The exact stable `0.180.0` App Server default schemas were generated from the locked npm package and matched all 335 checked-in default schema files. This removes default-schema drift as a cause of the current runtime failure, but does not validate the experimental overlay, child isolation, final image closure, or deployment. See the [schema compatibility artifact](../spikes/f0/artifacts/codex-stable-0.180.0-schema-compatibility-arm64-20261228.json).

Manual HA Green-to-runner run [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) passed 270/271 native Linux x64 synthetic tests (one macOS-only skip; Python 3.11.17) and installed locked stable Codex `0.180.0`. The approved SSH job failed closed because the runner could not bind port `2222` (`temporary_ssh_port_in_use`); `sshd` did not start, and HA did not connect or send RPC. Runner runtime/npm cleanup and HA one-use key-file cleanup passed. The workflow log echoed only the ephemeral public key; the private half stayed in HA. No probe of the occupying service, retry, or alternate port followed. HAOS transport remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

The latest diagnostic-code update adds safe, allowlisted Bubblewrap failure signatures, covered by 10 focused tests and a 271/272 local macOS ARM64 suite pass (one Linux-only test skipped). No new native x64 runtime check was possible in this session, so it does not change the R-SEC-02 **FAIL** or F0 **NO-GO** gates. The external Ubuntu AppArmor report is a diagnostic lead only; retain the runner cause as unknown until native evidence confirms it. See [F0 validation](f0-validation.md).

Manual alpha dispatch [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) passed a bounded `0.181.0-alpha.33` startup probe on native Linux x86_64: only `initialize`, `initialized`, and `thread/start` were sent, and the ephemeral dynamic-only thread received the five synthetic broker schemas. Selected synthetic namespace, auth-file, environment, Docker-socket, and IPv4/IPv6 route checks passed; no model, turn, tool child, provider auth, or HA was used. Runner process egress was not isolated. This pass does not explain the stable `0.180.0` `namespace_setup` failure or qualify all child paths or either deployment; keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, and F0 **NO-GO**. The alpha approval is consumed and the stable pin is unchanged. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52591229626.json) and [F0 validation](f0-validation.md).

The first 2026-12-29 no-auth stable `0.180.0` diagnostic on the disposable OrbStack Ubuntu `24.04.5` ARM64 VM failed before App Server child checks. The outer Bubblewrap `0.9.0` launch exited `1` with fixed stderr category `executable_missing`; its precise cause was not established and raw stderr was not retained. A later one-shot run on the same target passed selected built-in and synthetic MCP child/grandchild checks. That makes the initial failure non-reproducible, not explained; it does not qualify every child or standalone Compose. Keep R-SEC-02 **FAIL**, standalone Compose unqualified, and F0 **NO-GO**; see the [initial result](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-20261229-orbstack.json), [follow-up](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-followup-20261229.json), and [F0 validation](f0-validation.md).

Manual no-auth run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on commit `835e25759a917788a56189ea303b30e1946ff391` passed the native Linux x86_64 synthetic suite: 282 tests, 281 passed and one macOS-only skip, in 2.434 seconds on Python `3.11.17`. Bubblewrap `0.11.1` passed the direct and outer-boundary checks. Host `unshare --user --map-root-user /usr/bin/true` and the same command inside the outer boundary both exited 1 with `EPERM`; the host and inner snapshots reported `apparmor_restrict_unprivileged_userns=1` and `unprivileged_userns_clone=1`. All seven nested Bubblewrap variants, including user namespace alone without proc, failed with the fixed `namespace_setup` / `user_namespace_permission_denied` projection. The outer child had empty effective capabilities and the bounded mount summary showed no checked proc overmounts. The runner did not run Codex, provider authentication, model listing, inference, HA, or external requests; it changed no host policy, retained no raw stdout/stderr, and had no process egress guard. The observations support a nested user-namespace restriction on this sampled runner but do not prove that AppArmor or either sysctl caused Codex `0.180.0`'s failure. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual run [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed a bounded no-auth Codex `0.181.0-alpha.33` startup probe on native Linux x86_64 and the 282-test synthetic suite. Only initialize, initialized, and ephemeral thread/start ran; the five synthetic broker schemas and 41 selected outer-Bubblewrap checks passed. The stable `0.180.0` pin is unchanged, and the result does not qualify child isolation or either deployment. Keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**; see the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json).

Upstream source comparison found the alpha-only Bubblewrap change for missing `deny_read` mask paths, and approved alpha x64 `thread/start` probes passed while stable `0.180.0` had failed that startup path. The relationship is plausible but unconfirmed because the failing path and errno were not recorded. Stable run 52325691325 and alpha runs 52591229626 and 52660866430 recorded ubuntu-runner-3; alpha run 52613192760 recorded ubuntu-runner-2. The same-runner-name result is not a controlled same-host A/B because no host fingerprint or matched environment snapshot was captured. Do not treat this as closing x64 isolation; stable `0.180.0` remains pinned and F0 remains **NO-GO**. See the [source comparison](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).

A local OrbStack ARM64 packaging slice now has an exact stable-runtime image lock. Two no-cache builds matched digest `sha256:21b27f3a34530b3c0ed9b1f87054e90af76918d1bbc729675c6589e1f7270e05`; the image passed 286 synthetic tests and initialize/initialized-only App Server startup with network disabled. This closes only the repeatable image-build and startup-smoke subtask. Native x64 child isolation remains **FAIL**, HAOS and standalone deployments remain unqualified, and F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-locked-image-arm64-20261229.json).

The stable Codex `0.180.0` OpenSSH ARM64 prototype later passed 109 selected synthetic checks after its launcher was corrected to find the locked sibling platform package. It exercised the forced stdio session, key and host-pin rotation, one-home pairing, revocation, network guard failure/restart, synthetic auth denial, process isolation, built-in command denial, and the five-tool dynamic schema. No model or provider traffic occurred, and test-only Core state does not establish product integration. This is transport/prototype evidence only; full child isolation, provider egress, HAOS and standalone qualification remain open. F0 remains **NO-GO**; see the [sanitized artifact](../spikes/f0/artifacts/openssh-stable-runtime-protocol-arm64-20261229.json).

Manual run [52639393189](https://github.com/vypdev/habitat/actions/runs/52639393189) passed a bounded alpha `0.181.0-alpha.33` startup slice on native Linux x64 and the 286-test synthetic suite. It sent only initialize, initialized, and ephemeral thread/start, confirmed the five synthetic broker schemas, and passed 41 selected outer-Bubblewrap controls. It used no provider auth, model catalog, turn, tool child, or HA; runner process egress was not isolated during npm retrieval. This does not resolve stable `0.180.0` built-in isolation or qualify either deployment. Stable `0.180.0` remains pinned; F0 stays **NO-GO** and the Worker remains disabled. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52639393189.json).

Manual run [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838) passed the native Linux x64 synthetic suite. Its native Darwin ARM64 Compose job could not find `docker` in the runner PATH and stopped before checking the Docker server, building an image, or starting the probe. No Codex RPC, provider auth, inference, or HA request occurred. Standalone ARM64 remains **BLOCKED** on Docker/OrbStack availability, not qualified by this run; F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).

Manual run [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430) passed 286/287 native Linux x64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.566 seconds) and the single authorized alpha `0.181.0-alpha.33` startup slice. The probe sent only initialize, initialized, and ephemeral thread/start, confirmed the five synthetic broker schemas, and passed all 41 selected outer-Bubblewrap checks. No provider auth, model catalog, turn, tool child, or HA access occurred; package retrieval used `registry.npmjs.org`, while runner process egress was not isolated. The stable `0.180.0` pin and its built-in `namespace_setup` **FAIL** remain unchanged; this does not qualify every child or a deployment. Keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52660866430.json).

Manual no-auth run [52662807771](https://github.com/vypdev/habitat/actions/runs/52662807771) passed 286 of 287 native Linux x64 synthetic tests (one macOS-only skip; Python 3.11.17; 2.373 seconds). Direct and outer Bubblewrap controls passed; all seven nested variants failed with the sanitized user-namespace permission category, while host and in-outer user namespace probes returned EPERM. The sampled host reported AppArmor unprivileged user-namespace restriction 1; this remains a causal lead, not proof of why stable Codex 0.180.0 returns namespace_setup. The diagnostic ran no Codex, auth, model, inference, HA, or external request and changed no host policy. Native x64 child isolation remains **FAIL**, HAOS **BLOCKED**, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52662807771.json).

Read-only UI evidence identifies HAOS `18.4`, installed Core `2026.12.3`, and
Supervisor `2026.12.4`. The new `ha supervisor info` check confirmed
`aarch64`, healthy/supported status, and no Supervisor update available. This
resolves target metadata only. Genuine external Worker reachability/session
lifecycle and all isolation gates remain open; HAOS stays **BLOCKED** and F0
**NO-GO**. See the [existing UI inventory](../spikes/f0/artifacts/home-assistant-about-readonly-20261230.json)
and [sanitized Supervisor follow-up](../spikes/f0/artifacts/home-assistant-supervisor-readonly-20261230.json).

Manual alpha run [52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955)
passed the native x64 synthetic suite and one no-auth alpha
`0.181.0-alpha.33` initialize/initialized/thread-start probe. All 41 selected
outer-Bubblewrap checks passed; there was no model, turn, tool child, provider
authentication, or HA access. Package retrieval used `registry.npmjs.org`
without process-level egress isolation. This does not establish a fix for the
stable `0.180.0` built-in `namespace_setup` failure or qualify a deployment.
Keep stable pinned, R-SEC-02 **FAIL**, HAOS **BLOCKED**, the Worker disabled,
and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json).

Manual run [52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429)
did not qualify HAOS transport: the temporary listener started on port 2223,
but HA Terminal could not reach it or verify a host key. No SSH session or App
Server RPC ran, and runner/HA temporary state was removed. HAOS remains
**BLOCKED**; the complete per-platform F0 gates remain **NO-GO**. See
[F0 validation](f0-validation.md) and the [sanitized attempt](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-02.json).

The one approved alpha child probe [52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345) passed synthetic tests but failed `command/exec` at `namespace_setup`; MCP status was failed with zero tools and no child report. It does not change the stable `0.180.0` pin or close the child-isolation gate. Keep F0 **NO-GO** and the Agent Worker disabled; resolve child startup and prove all required boundaries before considering F1. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52674876345.json).

Manual run [52679639301](https://github.com/vypdev/habitat/actions/runs/52679639301) passed 286/287 native Linux x64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.544 seconds). Its sole selected optional input was the no-auth ARM64 startup preflight. That native macOS ARM64 runner had no Docker CLI in inherited `PATH`, `~/.orbstack/bin`, or `~/.docker/bin`; Docker server discovery, image build, Compose, and App Server startup were skipped. Other optional runtime and HA jobs were skipped. This adds suite and host-availability evidence only; it does not qualify Agent Worker isolation, standalone Compose, or HAOS. See the [sanitized suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52679639301.json) and [ARM64 preflight artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52679639301.json).

Manual alpha run [52682208331](https://github.com/vypdev/habitat/actions/runs/52682208331) passed 286/287 native x64 synthetic tests and all 41 selected outer-Bubblewrap startup checks for `0.181.0-alpha.33`. It sent only initialize, initialized, and ephemeral thread/start, confirmed the five synthetic broker schemas, and used no provider auth, model, turn, tool child, or HA. The alpha remains a bounded startup result, not a child or deployment qualification; see the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52682208331.json).

Manual ARM64 preflight [52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974) passed the x64 synthetic suite, then stopped because native macOS ARM64 runner `apple-silicon-runner-2` had no Docker CLI in `~/.orbstack/bin`, `~/.docker/bin`, `/usr/local/bin`, or `/opt/homebrew/bin`. No daemon, build, Compose, registry probe, or App Server ran. Standalone ARM64 remains **BLOCKED** pending runner Docker availability; this does not change isolation evidence or the F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json).

Manual run [52687616484](https://github.com/vypdev/habitat/actions/runs/52687616484) completed a read-only runner SSH-policy preflight, but could not parse the effective `sshd` configuration because the runner user could not read a host key. Both OpenSSH-default authorized-key candidates were absent; their use by the daemon is unverified. This did not attempt an SSH connection or change the runner. HAOS transport remains **BLOCKED**, native x64 child isolation **FAIL**, the Worker disabled, and F0 **NO-GO**. See [the sanitized policy result](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230.json).

The updated read-only runner SSH policy preflight [52689058528](https://github.com/vypdev/habitat/actions/runs/52689058528) tried noninteractive `sudo -n` after the unprivileged config parse failed. Both attempts returned nonzero and the fallback stayed in the fixed `other` category; no effective settings were obtained. The runner's key-file path remains unverified, and no SSH session was attempted. HAOS transport stays **BLOCKED** and F0 **NO-GO**. See [the sanitized follow-up](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230-02.json).

Current-head suite-only dispatch [52698875998](https://github.com/vypdev/habitat/actions/runs/52698875998) passed 287 of 288 native Linux x86_64 tests (one macOS-only raster skip; Python `3.11.17`; 2.377 seconds). The read-only Bubblewrap inventory did not change host policy; all runtime, alpha, SSH, HA, and ARM64 Compose probes were skipped. This adds synthetic suite evidence only and does not change F0 **NO-GO**, child isolation **FAIL**, or HAOS **BLOCKED**. See the [sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52698875998.json).

Manual current-head run [52700796796](https://github.com/vypdev/habitat/actions/runs/52700796796) passed its native x64 synthetic suite and verified the exact alpha package inventory, but `0.181.0-alpha.33` built-in `command/exec` still failed at `namespace_setup`. MCP status was failed with zero tools, and no child/grandchild report was produced. This run does not qualify the alpha or any deployment; stable `0.180.0` remains pinned. Keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**. The one-run alpha approval is consumed; see the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52700796796.json) and [F0 validation](f0-validation.md).

Manual ARM64 Compose preflight [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996) passed the synthetic x64 suite, then found no Docker CLI on native `apple-silicon-runner-1` across the four configured search paths. It stopped before daemon discovery or runtime startup. Standalone ARM64 remains **BLOCKED** until a runner with a verified native Docker CLI and daemon is selected; R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52702152996.json).

A local macOS `27.3.1` ARM64 fallback check also could not start OrbStack: the exact cask-checksummed DMG's app failed `codesign --verify`, and Homebrew reinstall required interactive admin access to replace the global Docker link. No app/runtime or Docker workload started, and the temp image was removed. This separate workstation check does not alter the ARM64 runner result or qualify standalone. See the [sanitized preflight](../spikes/f0/artifacts/orbstack-local-launch-preflight-20261230.json).

A current-head, host-only native x64 probe [52705718040](https://github.com/vypdev/habitat/actions/runs/52705718040) confirmed direct and outer Bubblewrap controls pass while host and all seven nested user-namespace attempts fail with `EPERM` / `user_namespace_permission_denied`. AppArmor's unprivileged-userns restriction was set on the sampled runner, but unreadable profiles prevent causal attribution. This does not resolve Codex child isolation or qualify a deployment; R-SEC-02 remains **FAIL** and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52705718040.json).

Current-head alpha child run [52707333584](https://github.com/vypdev/habitat/actions/runs/52707333584) passed its native x64 synthetic suite and verified the exact alpha package inventory, but `0.181.0-alpha.33` built-in `command/exec` again failed at `namespace_setup`. MCP status was failed with zero tools; no child or grandchild report was produced. The run does not qualify child isolation or any deployment; stable `0.180.0` remains pinned. Keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**. The one-run approval is consumed; see the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52707333584.json) and [F0 validation](f0-validation.md).

The latest native x64 host-only diagnostic [52724484374](https://github.com/vypdev/habitat/actions/runs/52724484374) repeated the sampled runner's nested namespace restriction: direct and outer Bubblewrap passed, host and inner user-namespace probes returned `EPERM`, and all seven nested variants returned `user_namespace_permission_denied`. The AppArmor restriction was reported as enabled, but causation is unproven because active profiles were unavailable. No Codex child ran. The next isolation evidence must come from a permitted host or VM where nested child boundaries work without weakening host policy, followed by complete built-in/MCP descendant and network checks. Separately, standalone ARM64 remains blocked on a runner with Docker, and HAOS remains blocked on a reachable external Worker with a constrained SSH service. R-SEC-02 remains **FAIL**, the Worker stays disabled, and F0 remains **NO-GO**. See [F0 validation](f0-validation.md) and the [sanitized diagnostic](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json).

The one approved alpha child attempt [52725790793](https://github.com/vypdev/habitat/actions/runs/52725790793) passed the synthetic suite and verified the exact `0.181.0-alpha.33` package inventory, then built-in `command/exec` failed at `namespace_setup`. MCP reported failed with zero tools; no child or grandchild report was produced. This does not resolve stable `0.180.0` child isolation or qualify either deployment. Stable remains pinned and the one-run approval is consumed. Keep R-SEC-02 **FAIL**, HAOS and standalone Compose **BLOCKED**, the Worker disabled, and F0 **NO-GO**. See [the sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52725790793.json) and [F0 validation](f0-validation.md).

The manual VM-host preflight [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) found CPU virtualization support and a `/dev/kvm` device on `ubuntu-runner-4`, but the runner user could not access it and QEMU/libvirt plus Docker/Podman/nerdctl were absent. This is **BLOCKED** host-capability evidence; no VM or container ran. The `homeassistant-gateway` Docker workflow had a successful ARM64 server check on the same runner label in October, but its prepare action assumes the Docker CLI already exists and the logged machine identity differs from the current Habitat preflight. It is not proof of present availability. Standalone ARM64 and VM-based x64 qualification need a currently provisioned host/runtime. Keep F0 **NO-GO** and the Worker disabled. See [F0 validation](f0-validation.md) and the [sanitized preflight](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52728305868.json).

Follow-up manual run [52732050379](https://github.com/vypdev/habitat/actions/runs/52732050379) found no Docker CLI, no `DOCKER_HOST`, and no socket at six local endpoint paths on `apple-silicon-runner-2`. The preflight did not contact a daemon or start a container. Standalone ARM64 remains **BLOCKED** until a native runner with an available local Docker CLI and daemon is provisioned; F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/arm64-docker-local-socket-preflight-52732050379.json).

Manual VM-host run [52734455924](https://github.com/vypdev/habitat/actions/runs/52734455924) found inaccessible `/dev/kvm` and no QEMU, libvirt, or container CLI on `ubuntu-runner-3`, matching the block on `ubuntu-runner-4`. Its AMD Ryzen 7 7730U profile includes AVX2 and does not establish a low-ISA x64 baseline. Two sampled Linux runners cannot host the VM path without host provisioning or access changes; the Worker remains disabled and F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52734455924.json).

The approved one-shot alpha child probe [52746844007](https://github.com/vypdev/habitat/actions/runs/52746844007) passed the 293-test native x64 suite (292 passed, one macOS-only skip; Python `3.11.17`; 2.869 seconds) and verified the exact `0.181.0-alpha.33` package inventory. Its App Server initialized and started a thread, then `command/exec` failed at `namespace_setup`; MCP returned failed/zero tools, with no child or grandchild report. No provider auth, model catalog, turn, tool callback, HA request, or household data was used. Runner egress was not isolated during npm retrieval, and cleanup passed. This repeats the failure without identifying cause or qualifying child isolation. The run-specific approval is consumed; stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, both deployment targets remain **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52746844007.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52746844007.json).


The next native ARM64 Compose dispatch [52751067818](https://github.com/vypdev/habitat/actions/runs/52751067818) repeated the Docker availability block: a native Darwin ARM64 runner had no Docker CLI, `DOCKER_HOST`, or local socket. The job stopped before daemon contact, image build, Compose, or App Server startup; no auth, inference, or HA access occurred. The x64 suite passed 292/293 tests with one macOS-only skip. This is runner availability evidence, not a Codex failure or a deployment pass. See the [sanitized preflight](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52751067818.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52751067818.json).


The latest one-shot native x64 alpha child run [52752488163](https://github.com/vypdev/habitat/actions/runs/52752488163) passed 292/293 synthetic suite tests and verified the exact seven-record package lock plus 38/38 bundled source hashes. `thread/start` succeeded, but built-in `command/exec` again failed at `namespace_setup`; MCP reported zero tools, with no child or grandchild report. No provider auth, model catalog, turn, tool callback, or HA was used; package retrieval egress was not isolated. Cleanup passed and approval is consumed. This does not identify a cause or qualify a deployment. Stable `0.180.0` remains pinned; R-SEC-02 remains **FAIL**, standalone ARM64 and HAOS remain **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52752488163.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52752488163.json).
