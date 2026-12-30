# Habitat repository guidelines

## Project and current stage

Habitat is a local-first architectural digital twin for homeowners and authorized
editors. Each installation represents exactly one home, which may contain
multiple buildings, floors, rooms, outdoor areas, objects, and devices. Habitat
is not a multi-tenant property management platform.

Habitat is in documentation and F0 discovery. The design and roadmap describe
proposed behavior. They do not establish implementation or runtime verification.
Keep Copilot integration deferred. Do not install or configure `vypdev/copilot`,
add it as a dependency, or generate its workflows. F0 CI is permitted only for
synthetic checks triggered by `pull_request` opened/reopened/ready-for-review
events or `workflow_dispatch` on the `vypdev` runner group. Do not subscribe to
`pull_request:synchronize` or `push`; commits to an already-open PR must not
automatically consume self-hosted runners. Provider/account authentication and
inference require separate run-specific maintainer approval; synthetic local
SSH keys may be used for transport and pairing probes. Only same-repository PRs
may run on persistent self-hosted runners. Do not add schedule, release, or
issue automation.
No supported Habitat deployment has passed F0. The corrected OrbStack ARM64
network-guard preflight passed 109/109 synthetic checks, including IPv4/IPv6
default-DROP before Worker creation and after guard restart, with Core/HA/LAN
positive controls and blocked Worker peer/SSRF probes through guard failure
and restart. IPv6 was disabled on the internal network; the Worker had no
`NET_ADMIN`, Docker socket, or privileged mode. Provider egress and either
deployment remain unqualified. Native x64 stable Codex `0.180.0` still fails
the built-in child isolation gate at
`namespace_setup`; the same condition appeared on four named runners, without
proof of direct cause or pool-wide coverage. A disposable OrbStack Ubuntu
24.04.5 ARM64 VM passed initialize-only stdio startup and selected Codex
sandbox controls, but an App Server `command/exec` child under `readOnly` read a synthetic
auth file outside its workspace and inherited a synthetic `OPENAI_API_KEY`
environment marker. The same child's `kill -0` probe for the parent PID was
denied, and it could not reach a host loopback listener. This does not pass
the credential, full child, or deployment gates. Keep the Agent Worker
disabled;
see [F0 validation](docs/f0-validation.md) for run-specific evidence.

The generic native x64 child-probe path is **BLOCKED** after repeated equivalent
`namespace_setup` failures. The current read-only suite preflight [52803653354](https://github.com/vypdev/habitat/actions/runs/52803653354)
also found unprivileged user namespaces denied and
`apparmor_restrict_unprivileged_userns=1`; this is compatible with a host
constraint but does not prove the Codex failure's cause. Do not run another
equivalent stable or alpha child probe on generic runners. Resume only after a
maintainer supplies a dedicated, fingerprinted Linux x64 host/VM and its owner
allows read-only inspection of kernel, Bubblewrap, user-namespace, AppArmor,
and cgroup conditions. Do not relax those controls. Stable `0.180.0` child
isolation remains **FAIL** until its child and descendant controls pass.

Later ARM64 evidence is narrower and configuration-specific: stable `0.180.0`
under test-only outer Bubblewrap passed 61 outer checks, one selected built-in
child and descendant (25/24), and one synthetic MCP child and descendant
(25/24), including synthetic auth-file denial. The earlier `readOnly` child
exposure remains a failure for that tested path, and the initial
`executable_missing` result remains unexplained. Separate native x64 alpha
`0.181.0-alpha.33` startup-only probes, including current-head run
[52695797883](https://github.com/vypdev/habitat/actions/runs/52695797883),
passed only initialize/initialized/thread-start and selected outer-boundary
checks; the stable pin remains `0.180.0`. Neither
result qualifies every child, parent egress, model-originated tool calls, or
an integrated deployment. Alpha startup runs [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430)
and [52690447190](https://github.com/vypdev/habitat/actions/runs/52690447190)
and [52695797883](https://github.com/vypdev/habitat/actions/runs/52695797883)
passed only `initialize`, `initialized`, and `thread/start`, without a tool
child. The later one-shot alpha built-in/MCP child probe
[52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345)
started an ephemeral thread but `command/exec` exited 1 at `namespace_setup`;
MCP status was failed with zero tools and no child or grandchild report. It
used no provider auth, model catalog, turn, or HA; cleanup passed. The stable
`0.180.0` pin remains unchanged and native x64 child isolation remains
**FAIL**. Keep the Agent Worker disabled; see [F0 validation](docs/f0-validation.md).

A later approved alpha child run [52700796796](https://github.com/vypdev/habitat/actions/runs/52700796796) repeated the x64 `namespace_setup` failure. The latest one-shot probe [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) on head `87ee49aca8c1bcc4eb678a8dacc44ba6b6161858` again initialized and started a thread, then failed built-in `command/exec` at `namespace_setup`; MCP returned failed with zero tools and no child or grandchild report. Its native x64 suite passed 292/293 tests (one macOS-only skip; Python `3.11.17`; 2.406 seconds), and the exact alpha package graph plus 38/38 bundle hashes verified. Both jobs reported runner `ubuntu-runner-2`; the suite job's read-only preflight found `unshare --user --map-root-user` exit 1 and AppArmor's unprivileged user-namespace restriction setting 1 while the outer Bubblewrap marker check passed. No host fingerprint was collected, so the runner labels do not establish host identity or prove the preflight caused the alpha failure. No provider auth, model catalog, turn, tool callback, or HA was used; runner egress was not isolated during package retrieval. Cleanup passed. The one-run alpha authorization is consumed. This does not establish child isolation or explain the stable `0.180.0` failure. Stable `0.180.0` remains pinned and the Worker remains disabled. See the [latest sanitized alpha artifact](spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json) and [suite artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52756017988.json).

The current Darwin ARM64 checkout suite on commit `3eecb23cfe3c5174533b7f700e322480a6bb8807` passed 292/293 tests in 2.961 seconds with Python `3.14.6`; the Linux-only kernel test was skipped. A sandboxed attempt first failed synthetic loopback listener tests, and the rerun with loopback access passed. This is local macOS unit-suite evidence only and does not qualify Linux ARM64, Compose, Codex child isolation, or a deployment. See the [sanitized suite artifact](spikes/f0/artifacts/f0-unit-suite-darwin-arm64-3eecb23-20261230.json).

Native ARM64 Compose dispatch [52751067818](https://github.com/vypdev/habitat/actions/runs/52751067818) on head `b2fdea729b047ba75516b7414ec1af8a201e3eb2` passed the Darwin ARM64 host check, then found no Docker CLI, `DOCKER_HOST`, or local Docker socket and stopped before daemon contact or container creation. Its native x64 synthetic suite passed 292/293 tests with one macOS-only skip. No auth, model, inference, or HA access occurred. Standalone ARM64 remains **BLOCKED**, stable `0.180.0` remains pinned, and F0 remains **NO-GO**. See the [sanitized preflight](spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52751067818.json) and [suite artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52751067818.json).

A later local preflight found the OrbStack app bundle empty and its Docker CLI
unavailable. The cached `2.3.2` DMG checksum passed, but the contained app
failed code-signature assessment; Homebrew reinstall stopped because removing
a root-owned Docker symlink required an interactive administrator password.
The app was not started or copied. Standalone ARM64 remains **BLOCKED**; see
the [sanitized repair preflight](spikes/f0/artifacts/orbstack-local-repair-preflight-20261230.json).

Native x64 run [52694838774](https://github.com/vypdev/habitat/actions/runs/52694838774)
passed 287/288 synthetic tests (one macOS-only skip) and the revised
read-only runner SSH policy job on `ubuntu-runner-4`. `sshd` was present, but
effective configuration parsing still projected the fixed category `other`
after the non-interactive sudo path was attempted; raw stderr was not
retained. Both standard-path `authorized_keys` candidates were absent. No SSH
login, connection, file write, service change, HA access, or external traffic
occurred in the probe (the workflow used its pinned GitHub checkout action).
This did not identify a safe HAOS Worker key path; see the
[sanitized preflight artifact](spikes/f0/artifacts/runner-sshd-key-policy-readonly-52694838774.json).

Manual native ARM64 run [52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974) confirmed the macOS ARM64 host but stopped before Docker server discovery because no CLI was executable in inherited `PATH`, `~/.orbstack/bin`, `~/.docker/bin`, `/usr/local/bin`, or `/opt/homebrew/bin`. The workflow installs no CLI; standalone ARM64 remains **BLOCKED** and is not qualified. See the [sanitized preflight artifact](spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json). Earlier run [52679639301](https://github.com/vypdev/habitat/actions/runs/52679639301) checked only the first three search locations.

Read-only gateway CI review found runner `apple-silicon-runner-1` completed a three-architecture no-push Buildx OCI build in [run 40161726853](https://github.com/vypdev/homeassistant-gateway/actions/runs/40161726853). Habitat's Docker preflight landed on `apple-silicon-runner-2`, which lacked a Docker CLI in the checked paths. Runner settings show only generic `self-hosted`, `macOS`, and `ARM64` labels on runner-1, with no unique Docker label. Do not treat either named runner as a stable scheduling target until a supported selector is configured and verified; Habitat Compose remains **BLOCKED**.

In run 52683337974, the native Linux x64 synthetic suite passed 286/287 tests (one macOS-only raster skip; Python `3.11.17`; 3.249 seconds). This is suite evidence only, not a Worker budget measurement or low-ISA baseline. Only the ARM64 no-auth Docker preflight was selected; no provider, model, or HA work ran. See the [sanitized suite artifact](spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json).

A separate manual-only [Windows x64 local Docker preflight](.github/workflows/f0-windows-x64-docker-preflight.yml) is present in open [PR #1](https://github.com/vypdev/habitat/pull/1) but not on `master`, so GitHub cannot dispatch it yet under its [manual workflow dispatch requirement](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow). Once merged, it targets the `vypdev` runner group with custom label `habitat-f0-windows-docker`, so it cannot select a generic Windows runner. It has not run and establishes no platform evidence. It checks native Windows architecture, the allowlisted local Docker named-pipe endpoint, selected Linux engine fields, and Compose version; it creates no container or network. Docker Desktop's Linux VM and published LAN ports make the Windows PC a possible AMD64 standalone/Worker candidate, but HA Green route, host identity, firewall scope, and isolation are unverified. No port or firewall change was made. A native ARM64 Docker daemon remains separately blocked.

Manual current-head suite run [52828731294](https://github.com/vypdev/habitat/actions/runs/52828731294) verified PR head `d1c1f14762cf8f1fbf43f3c6436275dada7987aa` on the `vypdev` Linux x64 runner: 300 tests, 299 passed and one macOS-only raster test skipped, in 2.830 seconds with Python `3.11.17`. Codex, OpenSSH, HA, and deployment probes were not selected. This verifies the synthetic suite at that head only; it does not change child isolation **FAIL**, deployment **BLOCKED**, or F0 **NO-GO**. See the [sanitized suite artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52828731294.json).

## Documentation and conflicts

| Document | Use |
|---|---|
| [README](README.md) | Project purpose, status, and start here |
| [Specification index](specs/README.md) and area SDDs | Find the owning specification, requirements, and acceptance scenarios |
| [Capability catalog](specs/catalog.json) | Confirm ownership, status, and existing evidence paths |
| [Architecture](docs/architecture.md) and [ADRs](docs/adr/README.md) | Check layers, trust boundaries, decisions, and their status |
| [Verification matrix](docs/verification.md) | Trace requirements to scenarios and planned checks |
| [Roadmap](docs/roadmap.md) | Check phase boundaries, dependencies, and open approval or evidence gates |

Use the owning SDD for the behavior and the relevant ADR for the rationale and
decision status. Treat the README and catalog as summaries. If contracts,
ADRs, or phase gates conflict, identify the exact passages and record the open
question. Get maintainer approval before changing an established decision or
requirement. Keep status accurate when the source describes a proposal or a
choice pending verification.

## Specification-driven development

1. Identify the applicable SDD and phase before making a change.
2. Read its linked requirements, acceptance scenarios, and ADRs. Identify the
   trust boundaries and failure paths the change affects.
3. For work outside the documented scope, get explicit approval and update the
   SDD, ADRs, and traceability as needed before implementing it.
4. Implement within the owning layer using typed contracts, validated input,
   deterministic behavior where practical, and stable identifiers. Keep
   changes small and focused and avoid unrelated refactoring or speculative
   abstractions.
5. Handle failure, cancellation, retries, and concurrent operations explicitly.
   Plan backward compatibility, data migrations, and rollback when changing a
   published contract or persisted format.
6. Add or update relevant tests when implementation exists. Update the owning
   SDD, scenario links, catalog evidence, and ADRs as appropriate.
7. Report unresolved questions, checks run, and verification limits. Use only
   verified project commands when tooling exists.

New dependencies, technology choices, and license decisions require a clear
justification and maintainer approval. Do not create tooling or invent build,
lint, test, or formatting commands to satisfy documentation placeholders.

## Architecture rules

- The domain owns framework-independent types and invariants. The application
  orchestrates use cases and defines semantic ports. Both MUST NOT import
  infrastructure implementations or framework packages such as FastAPI,
  SQLite, Blender, or the Codex SDK.
- Infrastructure implements ports. Presentation translates inputs and results
  through application contracts. The composition root selects implementations
  and wires them into the application. Do not move policy into transport code
  or let a use case instantiate a concrete adapter.
- Keep ingestion and evidence, semantic modeling, agent orchestration, the
  compiler, asset catalog, editor and viewer, Home Assistant observation, and
  persistence and revision management separate. Keep application agent code
  independent of binding, observation, and Home Assistant adapters.
- The metric semantic model is authoritative. Rendered artifacts are
  deterministic derivatives of a validated snapshot and fixed compiler inputs.
  Preserve provenance, uncertainty, revisions, and stable identities. Keep
  unknown dimensions unknown or explicitly labeled as estimates.
- Separate reusable asset definitions and immutable revisions from artifact
  blobs, placed instances, visual state, and manual bindings. Asset upgrades
  require explicit selection and review.

## Non-negotiable security boundaries

- Habitat manages Codex App Server inside the independent Agent Worker,
  subject to F0 validation, and uses its internal execution loop. Core owns
  durable home, conversation, job, grant, and proposal state. The Agent
  Worker MUST use the scoped architectural broker through the approved
  typed worker contract. Agent output is an untrusted, typed proposal.
  Validate it in Core and require an authorized human to approve publication.
- The Agent Worker MUST NOT access Home Assistant, its registries, device
  state, credentials, services, bindings, or behavioral profiles. The HA
  Adapter alone holds HA credentials. Enforce an allowlisted worker process
  environment without `SUPERVISOR_TOKEN` or any HA credentials, plus
  filesystem, process, network, IPC, auth-storage, built-in-tool, and MCP
  child isolation. Never give the worker Docker socket access. A prompt,
  runtime flag, or reported tool list is not a security control.
- On HAOS, Core and the HA Adapter run in the Supervisor app and the Agent
  Worker runs on a separate Linux host or VM. On standalone Compose, keep
  Core/HA Adapter and Agent Worker in separately identified containers,
  volumes, and networks. Core initiates the private authenticated encrypted
  channel. Keep the integrated HAOS agent disabled unless separately
  qualified. See [ADR-027](docs/adr/027-independent-agent-worker.md).
- Require explicit, scoped consent before sending private evidence to an
  external AI provider. Treat document content and OCR as untrusted data.
  Never put secrets in source code, fixtures, logs, or documentation. Public
  tests MUST use synthetic data. Real household data and the private M15
  acceptance fixture MUST remain outside Git.
- Architectural modeling MUST work without Home Assistant. Live visualization
  MUST work without Codex running. F1–F6 MUST NOT write to Home Assistant.
  Simulation MUST NOT affect physical devices in any phase. Future human
  device actions require separate F7+ approval.
- Keep the agent disabled on any topology without passing F0 isolation
  evidence. Qualify HAOS with its external worker and standalone Compose
  separately. See the
  [security specification](specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate).

## Definition of done

The owning requirements and acceptance scenarios cover the change. Verify the
layer and trust boundaries, add applicable tests, and record actual results
with the tested target or version. Keep documented migrations, recovery, and
rollback aligned with the implementation. Update catalog evidence only when
it exists. Report blocked or unverified behavior explicitly. Follow the
[verification plan](docs/verification.md#definition-of-done) for phase gates
and release evidence.

## Current F0 transport evidence

Manual suite-only dispatch [52588835941](https://github.com/vypdev/habitat/actions/runs/52588835941) passed 275/276 synthetic tests on native Linux x86_64 / Python `3.11.17`. All Codex, alpha, licensing, and HA job inputs were disabled. Its read-only host preflight recorded Bubblewrap `0.11.1`, Landlock ABI 8, and restricted unprivileged user namespaces; it did not alter host policy or establish the cause of `namespace_setup`. This adds x64 suite evidence only. Keep the Worker disabled and F0 **NO-GO**; see the [sanitized artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52588835941.json).

The 2026-12-26 OrbStack ARM64 OpenSSH spike passed synthetic host-key pin
rotation, client-key rotation, forced-command, forwarding-denial, remote-root
denial, new-session revocation, and fail-closed network-guard checks. Its
test-only SQLite pairing registry initially passed twelve unit tests for
single-use, one-home scope, rotation CAS, active-channel closure, and
fail-closed storage handling. The focused 2026-12-30 rerun passed thirteen;
reopening the database recovered rotated public keys and regenerated the
known-hosts and forced-command entries, and revocation remained effective
after another reopen. Its test-only coordinator removes new-session
authorization, persists pairing revocation, and closes all registered
channels. Separately, a synthetic durable broker/job-ledger grant revocation
denied broker calls,
closed the active SSH channel, and marked the job `interrupted`. When grant
storage failed, the channel still closed and the ledger kept a
`cancel_requested` barrier that rejected retry. This is public pairing-state
reopen evidence only; private key recovery, product Core integration and
cancellation during a streaming turn remain unqualified. The spike did not
test external provider egress, complete tool-child isolation, or an integrated
deployment. The latest recorded native OrbStack
ARM64 synthetic suite ran 119 tests: 118 passed and one macOS raster test was
skipped. Earlier native Linux x64 run
[52063815419](https://github.com/vypdev/habitat/actions/runs/52063815419)
passed 132 of 133 tests, with one macOS raster skip; its selected test-only
child wrapper passed with Landlock ABI 8. The runner recorded an AMD Ryzen 7
7730U with SSE2, SSE4.2, AVX, AVX2, BMI1, BMI2, FMA, and AES flags and exposed
no cgroup resource limits. Earlier native Linux x64 run
[52099913226](https://github.com/vypdev/habitat/actions/runs/52099913226)
passed 158 of 159 tests, with one macOS-only skip, then stable Codex `0.180.0`
failed MCP handshake before child evidence. A stable comparison run
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
tested head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`, passed 161 of 162
tests with one macOS-only skip, then failed stable `0.180.0` with no tools or
child report. The safe failure categories were `mcp_child_report_unavailable`
and `mcp_handshake_transport`; two log files / 50,738 bytes yielded no
categories. No auth, model, inference, or HA was used and cleanup succeeded.
The host bubblewrap marker control does not prove runtime child isolation.
The later manual Bubblewrap-mode run
[52116610229](https://github.com/vypdev/habitat/actions/runs/52116610229)
tested head `4f3f2f5ae09c73f00ad3f9ec1599c22dee8cb3c9`: 163 of 164 suite
tests passed, with one macOS raster skip. The standalone `bubblewrap 0.11.1`
marker check passed, but the pinned alpha App Server reported `failed`, returned
no tools, and produced no child report. It used no auth, model selection,
inference, or HA; cleanup completed. The runner did not enforce process-level
egress isolation. This is no x64 child-isolation evidence.
This high-ISA sample does not
establish a low-ISA x86_64 baseline. An earlier separate startup run installed
the exact committed npm lock and completed only App Server
`initialize`/`initialized` in 188.618 ms on Python 3.11.17 / Node 24.20.0;
process egress was not isolated. A
separate direct App Server process
probe on ARM64 observed Landlock ABI 10 and seccomp surviving `exec`, denial
of a synthetic auth marker and `fork`, an allowlisted environment, and no
process children. It initialized, denied synthetic built-in `command/exec`,
and exited cleanly on stdin EOF. An exact npm lock records the wrapper and six
platform aliases with tarball integrity; the locked no-network ARM64
initialize-only probe passed. A separate installed-APK inventory verifier
matched all 45 records in the pinned image digest. These results do not make
the Dockerfile rebuild reproducible or qualify all tool children or built-ins.
On 2026-12-27, a further ARM64 prototype applied the same Landlock/seccomp
launcher from the forced OpenSSH command before replacing the launcher with
App Server. All 107 recorded OpenSSH checks passed, including denial of an
out-of-tree synthetic auth marker and a synthetic `command/exec` RPC. It
started an ephemeral dynamic-only thread with the exact five typed broker
schemas; no inference or broker callback occurred. A Core callback dispatcher
has unit coverage for SSH stdio framing, home/thread/turn scope, grant expiry,
and revocation, but a model-originated callback over the live SSH session
remains unqualified. The launcher copied Python 3.14.11 and libffi from the
pinned Codex image and recorded exact file hashes. Codex still emitted its
bubblewrap availability warning. The policy blocks App Server child
processes, so this path intentionally launches no MCP or built-in command
children. It did not use auth, inference, HA, or household data. The agent
remains disabled until the remaining F0 gates pass on each target.

PR-only native Linux x64 run [52182292899](https://github.com/vypdev/habitat/actions/runs/52182292899)
passed 209/210 standard-library tests (one macOS-only skip) and all 31
loopback-only OpenSSH checks with Ubuntu OpenSSH `1:10.2p1-2ubuntu3.8`.
It rejected incorrect host/client keys, arbitrary command and shell requests,
PTY, and forwarding; cleanup passed. The package was fetched before the
loopback probe and removed after it. The follow-up PR check
[52182788888](https://github.com/vypdev/habitat/actions/runs/52182788888)
repeated all 31 checks and passed the suite on the documentation/artifact
commit. This remains a transport-only synthetic slice; there is no product
Core/Worker integration or HAOS external Worker qualification. See the
[sanitized transport artifact](spikes/f0/artifacts/openssh-transport-linux-x64-52182292899.json).

One subsequent approved authenticated turn over OpenSSH called all five
broker tools in order and passed 18 semantic checks, including the typed
unpublished proposal, floor-grant scope, validation, clarification, hostile
synthetic evidence, and revocation/denial. It took 17,286.733 ms with no
denied CONNECTs under the exact twelve-host policy. The composite probe still
reports failure because a post-turn Docker exec in auth-copy inspection failed
without a classified reason; temporary containers and networks were removed.
See the sanitized artifact in `docs/f0-validation.md`. The runner now checks
for a private auth copy before `turn/start`, records only allowlisted status
labels after the turn, and removes a still-present copy. Fourteen focused
protocol tests passed at that point. The status reader now retries one empty
read-only Docker exec result and records only fixed attempt labels; the
expanded focused file passes 20/20. The earlier artifact remains failed and
unchanged, and no new turn was run. This one turn does not qualify child
isolation or any deployment.
OpenSSH is selected as the product transport architecture; do not confuse that
decision with qualification or enable the Agent Worker until the remaining F0
gates pass on each target.
The PR workflow may run the standard synthetic suite and, only when manually
requested, resolve the exact Codex `0.181.0-alpha.33` package from
`registry.npmjs.org` with lifecycle scripts disabled. The manual-only
`run_codex_alpha_x64_thread_start_probe` input sends only `initialize`,
`initialized`, and ephemeral `thread/start` inside outer Bubblewrap. Runs
52591229626, 52613192760, and 52639393189 passed that bounded startup slice on
native Linux x86_64, confirming the five synthetic broker schemas and selected
namespace, file, environment, and network controls. No tool child, model
catalog, turn, provider authentication, or HA access occurred; runner process
egress was not isolated during package retrieval. A separate manual-only
`run_codex_alpha_x64_bwrap_child_probe` input now targets synthetic built-in
`command/exec` plus MCP child and grandchild containment. It has not been run;
the startup approval does not authorize that child probe. Any alpha runtime
execution remains subject to explicit run-specific approval. Stable `0.180.0`
remains pinned, stable x64 `namespace_setup` and complete child isolation are
unresolved, and neither deployment is qualified. See the [startup artifact]
(spikes/f0/artifacts/codex-alpha-thread-start-x64-52639393189.json).
Another manual-only input starts a synthetic stdio MCP child and uses direct
App Server MCP RPCs without a model turn. On native Linux x64 run
`52068805617`, the standalone `bwrap` namespace marker probe passed, but the
pinned App Server reported its MCP runtime as `failed`, returned no tools, and
produced no child report. This is a failed startup probe and supplies no MCP
child-isolation evidence. The run used no provider authentication, inference,
or Home Assistant. A third manual-only input can run the existing synthetic
MCP probe through the test-only Landlock/seccomp wrapper with reachable local
HTTP and Unix-socket controls; this is bounded wrapper evidence, not
production-sandbox qualification. Native x64 run `52070019209` reached MCP
status handling and then failed without a runtime status, tools, or child
report, so it did not demonstrate that the wrapper executed.
Another manual-only input installs stable `@openai/codex@0.180.0` in runner
temp from the exact npm version, records the generated lock digest, and runs
the same no-auth/no-model MCP wrapper probe. It does not change the project
pin or add a runtime dependency; npm registry retrieval is the only external
package source, with no provider auth, inference, or HA.
Native x64 run `52071546752` completed CLI version, App Server initialize, and
ephemeral thread startup, then failed at MCP status without a runtime status,
tools, or child report. It did not observe child Landlock ABI or auth denial;
this comparison does not isolate a version-specific cause. See the
[sanitized result](spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).
The PR branch's updated manual-only Bubblewrap input first runs the exact
launcher with reachable synthetic HTTP/Unix controls and fake HA-token markers,
then runs the pinned alpha App Server probe. Both checks must pass. The workflow
projects only fixed categories, numeric codes, allowlisted tool names, and the
path-redacted MCP error summary. Earlier run `52116610229` used the prior form:
its standalone namespace test passed, but App Server failed before producing a
child report. No inference, auth, or HA was used, and runner egress was not
isolated. Treat that result as failure, not production isolation.
See [`app-server-mcp-bwrap-x64.json`](spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
Manual run `52119324812` on head `95a95305131d1f0caf804d02c8499fe74622dd1d`
passed 166 of 167 native x64 tests, with one macOS raster skip. Its standalone
Bubblewrap 0.11.1 marker control passed, but the exact direct launcher exited
127 without a child report; the pinned alpha App Server again returned zero
tools and no child report. The direct probe had stderr capture disabled, so the
exit cause is unknown. It used no provider auth, model, inference, or HA and
cleaned temporary state. It did not enforce process-level egress isolation.
See the same sanitized artifact and
[run 52119324812](https://github.com/vypdev/habitat/actions/runs/52119324812).
The next manual run `52121501710` passed 168/169 standard-library tests with
one macOS raster skip. Bubblewrap 0.11.1 passed the standalone marker control,
but the direct launcher still exited 127. Its 195 stderr bytes were projected
as `bwrap_error_unclassified` and the raw file was removed. The App Server
step was skipped after the direct failure; no child report or isolation result
was produced. No auth, model, inference, or HA was used; cleanup completed.
See the same artifact and
[run 52121501710](https://github.com/vypdev/habitat/actions/runs/52121501710).
The next dispatch `52122540332` passed 169/170 tests with one macOS skip.
Bubblewrap 0.11.1 passed the standalone marker control; the direct launcher
still exited 127 with the same 195-byte `bwrap_error_unclassified` projection.
The new namespace and payload-exec matchers did not identify the stderr, and
the App Server step was skipped. No auth, model, inference, or HA was used.
The x64 child-isolation result remains FAIL. See the same artifact and
[run 52122540332](https://github.com/vypdev/habitat/actions/runs/52122540332).
On OrbStack ARM64, an initial stable 0.180.0 run completed the no-model
five-tool MCP slice under the selected test-only Landlock/seccomp wrapper. A
later batched initialize/initialized attempt exited with zero JSON messages.
The probe now waits for the initialize response before sending `initialized`,
and three sequenced runs passed the same slice. A synthetic regression verifies
the order. Probe sequencing may have contributed to the earlier failure, but
the exact runtime cause remains unproven. Two passing runs reported
`mcp_spawn_failure` only through a legacy broad whole-line classifier; the
latest run with JSON-field-separated classifier v2 found no categories. Raw
logs from the earlier runs were discarded, so those labels remain unresolved.
An OrbStack diagnostic later ran stable `0.180.0` as an emulated Linux x86_64
process. App Server initialized and reported the exact five synthetic MCP
tools while the protocol container had no network. It used Node `24.21.0`
instead of the native runner's `24.20.0`, did not use the F0 Worker wrapper,
and did not call tools. This does not explain the native failure or qualify
AMD64; see
[`codex-stable-0.180.0-mcp-emulated-x64.json`](spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json).
An offline ARM64 smoke reran the same auth-copy status command as the synthetic
authenticated-turn probe against a mode 0600 synthetic file and then after
removal. It passed at 10:50 UTC in a disposable network-none Worker container
with a read-only root and all capabilities dropped. This confirms that narrow
command path only; it does not explain the prior post-turn Docker exec failure
or change the failed authenticated-turn result. See
[`openssh-auth-copy-status-smoke-arm64.json`](spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json).
The OpenSSH probe now emits only a fixed Docker failure category and return
code, and includes the auth-copy inspection phase. It does not record raw
Docker output. Synthetic regressions cover one retry after empty output,
bounded exhaustion, missing containers, and permission errors; the original
failure remains unresolved without another authorized turn.
The latest native Darwin ARM64 standard-library suite on macOS `27.3.1` /
Python `3.14.6` ran 287 tests: 286 passed and one Linux-only kernel-enforcement
test was skipped. The documented command passed after allowing its synthetic
loopback controls; this is unit-suite evidence only and does not qualify
OrbStack Linux, Compose, or a Worker. Separate earlier evidence includes
synthetic SQLite online backup/restore coverage. That test covers the broker
and job databases, restores an orphaned job as `recovery_required`, revokes
its broker grant, checks mode `0600`, and confirms the synthetic MCP session
token is absent from both backups. Product
backup packaging, artifacts, worker keys, Codex auth, HA credentials, and
integrated restore remain unqualified. The focused lifecycle suite also passed
10/10 inside the restricted OrbStack ARM64 container on the recorded image
digest, with network disabled and cleanup verified. See `docs/f0-validation.md`
and `spikes/f0/artifacts/job-lifecycle-arm64.json`. The combined durable
broker/HTTP/lifecycle run passed 42/42 on that same image and recorded its
digest in `spikes/f0/artifacts/durable-broker-arm64.json`.
PR #2 was merged, placing the F0 workflow on `master`. It runs only on
`pull_request` opened/reopened/ready-for-review events and `workflow_dispatch`;
it has no `push` or `synchronize` trigger. Updated commits to open PRs require
manual dispatch. PR #1 temporarily added `synchronize`; run `52255471365` showed
that it started the full synthetic x64 workflow after a branch update. The
trigger has since been removed. The first authorized stable x64 probe on head
`3b8cced50af2a579287472fb764d44ea74684934` passed 158 of 159 unit tests, then
failed at MCP handshake before child-boundary evidence. The one authorized
follow-up on head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e` passed 161 of 162
tests and failed with the same empty-child-report/handshake categories. Both
used no provider auth, model selection, inference, or HA. Do not retry the
latest failed stable probe without a new explicit approval.
A later native x64 no-wrapper alpha probe on 2026-12-27 used `--no-model` and
again returned `mcp_handshake_transport`, zero tools, and no child report. It
used no auth, model listing, inference, or HA; the App Server child-isolation
gate remains **FAIL** and the Agent Worker stays disabled. See
`spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json`.
See [F0 validation](docs/f0-validation.md) and
[ADR-027](docs/adr/027-independent-agent-worker.md).
The next manual native x64 run used the test-only Landlock/seccomp wrapper
with `/usr/bin/python3` for the MCP child. It passed 186/187 suite tests with
one macOS skip; the App Server connected, reported the exact five synthetic
tools, and its child report showed Landlock ABI 8 and selected auth-storage,
filesystem, process, network, IPC, Docker-socket, and HA-token-name denials
with reachable local HTTP and Unix-socket controls. No auth, model, inference,
or HA was used. This is selected MCP-child evidence and does not resolve the
unwrapped auth-file leak or prove all built-ins, descendants, runner egress,
production policy, or deployment isolation. The overall gate remains **FAIL**;
keep the Worker disabled. See
`spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json`.
The follow-up stable `codex-cli 0.180.0` no-auth/no-model run passed the same
test-only Landlock/seccomp MCP-child slice after explicitly setting the child
interpreter to `/usr/bin/python3` (3.14.4). It reported the exact five tools,
Landlock ABI 8, and passed all wrapper-required synthetic auth, environment,
process, HTTP, Unix-socket, Docker-socket, and HA-token-name checks with both
local positive controls reachable before confinement. This confirms the
interpreter-path cause for the earlier wrapped stable handshake failure in
this probe configuration; it does not explain the separate nested Bubblewrap
failure or close deployment gates. See
`spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json`.
The later native x64 run 52144642652 passed the test-only App Server-launched
Bubblewrap MCP-child probe: exact five-tool catalog and all 12 child checks,
including same-sandbox descendant isolation, plus the parent-side check that
the HTTP and Unix positive controls were used only before confinement. It used no provider auth, model listing,
inference, or HA. The runner's process egress was not isolated, and this does
not qualify every built-in/child or either deployment. The complete F0 gate
remains **FAIL**; keep the Agent Worker disabled. See
`spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json`.

Native x64 stable Codex `0.180.0` run
[52183814778](https://github.com/vypdev/habitat/actions/runs/52183814778)
passed selected outer-Bubblewrap checks for a direct `command/exec` child and
one synthetic MCP child, each with a descendant. This no-auth/no-model run
used the exact committed lock; runner process egress was outside the tested
boundary. It does not resolve the unwrapped synthetic auth-file exposure or
qualify every built-in/MCP child. A read-only check from the user-provided HA
Green session found a local worker hostname resolving, TCP 22 open, and an
Ed25519 host key stable across two sequential scans. Manual run
[52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222)
compared the observed fingerprint with the current native x64 runner's local
Ed25519 host key and found a match. No SSH login or Home Assistant API request
occurred. This correlates the current endpoint key with the runner, but does
not verify persistence across restart or qualify an external Worker. See the
[sanitized reachability record](spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json).

PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760)
passed 216/217 tests with one macOS-only skip. The standalone Bubblewrap
launcher and a separate stable Codex `0.180.0` App Server MCP-child probe
passed selected synthetic controls; the MCP child registered all five broker
tool schemas and passed selected boundary and descendant checks. The built-in
`readOnly` command still failed with `namespace_setup`, and its nested MCP
status reported failure with zero tools. No auth, model listing, inference,
or HA was used. Runner process egress was not isolated. Complete built-in and
MCP-child isolation remains **FAIL**; keep the Agent Worker disabled. See the
[sanitized artifact](spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).

Follow-up PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
observed AppArmor enabled with unprivileged user-namespace restriction `1`;
host `unshare` failed while system Bubblewrap passed. Active profiles were
unreadable, so this is not a confirmed cause for the built-in `namespace_setup`
failure. The custom stable MCP child again passed selected synthetic checks.
No host policy changed; the Agent Worker remains disabled and F0 remains
**NO-GO**. See the [sanitized artifact](spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

PR run [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) on `aeaa88077e142bc130e186ad289c5933d652bd32` passed 216/217 standard-library tests with one macOS-only skip. Stable Codex `0.180.0` failed both standalone `codex sandbox -- /usr/bin/true` and the App Server built-in `readOnly` command at the sanitized `namespace_setup` stage, before either produced a child report. The nested MCP status was failed with zero tools. The direct system Bubblewrap probe and separate custom MCP child passed their selected controls. No provider auth, model listing, inference, or HA was used; runner process egress was not isolated. Built-in isolation remains **FAIL**, F0 remains **NO-GO**, and the Agent Worker stays disabled. See the [sanitized artifact](spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json).

PR run [52218639249](https://github.com/vypdev/habitat/actions/runs/52218639249)
tested stable Codex `0.180.0` with the experimental `f0-isolation` profile on
native x64. The profile was selected, but `command/exec` exited before a child
report with the safe `bubblewrap_setup` category. No child denial was
established. No auth, model catalog, inference, HA, or external request was
used; runner egress was not isolated. F0 remains **NO-GO** and the Agent Worker
stays disabled. See
[`codex-stable-0.180.0-experimental-profile-x64-52218639249.json`](spikes/f0/artifacts/codex-stable-0.180.0-experimental-profile-x64-52218639249.json).
The same run recorded AppArmor enabled with unreadable profiles, restricted
unprivileged user namespaces, system Bubblewrap `0.11.1`, a passing namespace
marker control, and a failing separate user-namespace probe. These observations
are consistent with a Bubblewrap prerequisite failure but do not prove
causation. The tagged [Codex Linux sandbox notes](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md)
describe Bubblewrap and user-namespace requirements. No host policy was
changed.

PR run [52230597586](https://github.com/vypdev/habitat/actions/runs/52230597586)
on commit `6e6d3453a515c2228c7446bd0403a69a741bb314` passed 237 standard-library
tests with one macOS-only skip and all 31 native x64 loopback OpenSSH checks.
The exact stable Codex `0.180.0` outer-Bubblewrap direct built-in child again
failed `namespace_setup` before child evidence; the separate MCP child passed
selected controls with the five synthetic broker tools. The manual HA-to-runner
SSH job was skipped on this PR run, so there is still no SSH session, worker
pairing, or HAOS qualification. No provider auth, model listing, inference, or
HA request occurred; runner process egress was not isolated. Keep the Worker
disabled and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and
[repository automation](specs/repository-automation.md).

PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086)
passed the 237-test native x64 suite (one macOS-only skip) and all 31 loopback
OpenSSH transport checks. The added redacted runner diagnostic reported
UID/EUID/GID/EGID within the 32-bit range and full identity maps, so the
upstream high-UID report does not match this host. Stable Codex `0.180.0`
still failed its direct built-in before child evidence and failed again at
`namespace_setup` inside outer Bubblewrap; the custom MCP child passed only
selected controls. The HA-to-runner SSH job was skipped. No provider auth,
model listing, inference, or HA request occurred; runner process egress was
not isolated. Keep the Worker disabled and F0 **NO-GO**. See the [sanitized
result](spikes/f0/artifacts/f0-pr-52233882086.json).

The 2026-12-28 native OrbStack ARM64 stable `0.180.0` diagnostic passed locked
package install and App Server initialize, but `codex sandbox` and the built-in
`command/exec` child failed `namespace_setup` with no child report. The MCP
status was `failed`. It used synthetic controls and no provider auth, model,
inference, or HA. The container was non-privileged, read-only, had all
capabilities dropped, and had no Docker socket; only npm registry egress was
allowed and cleanup passed. Built-in isolation remains **FAIL** and F0 remains
**NO-GO**. See `spikes/f0/artifacts/codex-stable-0.180.0-builtin-child-arm64.json`.

PR run [52238443220](https://github.com/vypdev/habitat/actions/runs/52238443220)
passed 239 of 240 native Linux x64 standard-library tests (one macOS-only skip)
and all 31 loopback OpenSSH checks. Stable Codex `0.180.0` still failed to
produce a built-in child report directly and under outer Bubblewrap; the
outer-Bubblewrap error remained `namespace_setup`. The dynamic-only startup and
the separate custom Bubblewrap MCP child passed selected synthetic checks.
The required built-in gate failed. Both HA-to-runner SSH jobs were skipped, so
there is no HAOS worker transport evidence. No auth, model listing, inference,
or HA request occurred; runner process egress was not isolated and cleanup
passed. Keep the Worker disabled and F0 **NO-GO**. See the [sanitized run
artifact](spikes/f0/artifacts/f0-pr-52238443220.json).

## Current F0 runtime reminder (2026-12-28)

The one-shot HA Green transport attempt stopped before starting sshd because npm was absent from the runner PATH. The PR-only job now sets up and checks Node 24.20.0 before installation. No SSH login occurred and the ephemeral HA key files were removed. HAOS transport remains unqualified; see [F0 validation](docs/f0-validation.md) and the [sanitized attempt artifact](spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228.json).

Native x64 PR run `52241284230` confirmed that setup-node and the locked stable-runtime install work on the runner, but its HA-only job was skipped. This verifies toolchain availability on the runner group without qualifying HA-to-runner SSH. See the [run artifact](spikes/f0/artifacts/f0-pr-52241284230.json).

After run `52241284230`, the temporary HA sshd launcher gained an atomic
one-session claim before Bubblewrap starts. Its focused tests confirm that the
first forced command can claim the slot while seven simultaneous later
invocations exit before App Server startup. This is local unit evidence only; the HA listener/session
path remains unverified.

PR run `52243320823` passed 241/242 native x64 tests with one macOS-only skip; the concurrent one-session claim test passed on Linux x64. The same run still failed stable `0.180.0` built-in child isolation, and the HA-only job was skipped. F0 remains **NO-GO**. See [F0 validation](docs/f0-validation.md).

## Default-profile auth boundary follow-up (2026-12-28)

A no-auth diagnostic using stable Codex `0.180.0` found that a configured default named permission profile can deny one direct `command/exec` child's reads under `CODEX_HOME` when App Server starts with only an explicit environment allowlist. The checked-in reproducer passed on disposable Ubuntu 24.04.5 ARM64 and native Linux x64; neither child received a synthetic provider-key environment variable. The earlier explicit `sandboxPolicy: readOnly` path still exposed a synthetic auth file and remains a **FAIL**. F0 probes for this runtime must evaluate the configured default profile and launcher environment together; neither direct-child result nor a reported profile replaces the required all-built-in/MCP-child, network, guard, and per-deployment checks. Keep the Worker disabled and the full F0 gate **NO-GO**. See the [ARM64 result](spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-arm64-20261228.json) and [native x64 result](spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-x64-52286683945.json).

The subsequent ARM64 default-profile child matrix passed selected direct built-in, synthetic MCP, and descendant controls under test-only outer Bubblewrap. A child could read its parent procfs environment, so this is evidence only that the inspected environment names were allowlisted and excluded the synthetic access-token and checked HA-token names. The native x64 matrix passed the synthetic suite but failed at `thread/start` before any tool child ran. No provider auth, inference, or HA access occurred in that matrix. Keep R-SEC-02 **FAIL**, F0 **NO-GO**, and the Agent Worker disabled; see [F0 validation](docs/f0-validation.md) and the [sanitized ARM64 result](spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-arm64-20261228.json).

The final native x64 matrix returned `-32603 / namespace_setup` before a thread or child launched. The one authorized HA Green SSH attempt stopped before listener startup because runner port `2222` was occupied; the ephemeral HA key files were removed. The x64 matrix is a startup **FAIL**, and HAOS transport is **BLOCKED**. Keep the Worker disabled and F0 **NO-GO**; see [F0 validation](docs/f0-validation.md).

A 2026-12-28 OrbStack ARM64 container diagnostic found that Bubblewrap `0.12.0` cannot mount proc under the tested Docker `29.8.2` profile, even though temporary allowances enabled a minimal no-proc run. Seccomp and AppArmor were each independently unconfined in diagnostic runs without resolving the proc-mount denial. Do not carry those temporary profiles into product configuration; standalone Compose remains unqualified. See [the sanitized artifact](spikes/f0/artifacts/bwrap-container-seccomp-diagnostic-arm64-20261228.json).

Manual x64 diagnostic [52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276) passed the 267-test synthetic suite with one macOS-only skip. The direct system Bubblewrap probe and test-only unprivileged outer Bubblewrap passed; nested Bubblewrap failed with sanitized `namespace_setup` (210 stderr bytes) while the outer child had empty effective capabilities. It used no Codex, auth, model, inference, HA, or external network and changed no host policy. The result narrows the nested namespace failure but does not prove AppArmor causality or qualify the Agent Worker. Keep R-SEC-02 **FAIL**, HAOS transport **BLOCKED**, and F0 **NO-GO**. See [the sanitized artifact](spikes/f0/artifacts/bwrap-nested-namespace-x64-52314297276.json).

Latest native x64 checks repeated the nested Bubblewrap `namespace_setup` failure ([52324645047](https://github.com/vypdev/habitat/actions/runs/52324645047)) and showed stable Codex `0.180.0` failing `thread/start` before any child ran ([52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325)). A source comparison found a plausible upstream alpha change but no proof of cause or runtime result; do not change the stable pin. The approved HAOS SSH attempt is consumed after port `2222` prevented listener startup. Keep R-SEC-02 **FAIL**, HAOS transport **BLOCKED**, the Worker disabled, and F0 **NO-GO**. Continue to require evidence per topology; see [F0 validation](docs/f0-validation.md).

The locked stable Codex `0.180.0` CLI generated default App Server schemas that match all 335 checked-in default schema files byte-for-byte. This checks schema alignment only; it does not change the x64 `namespace_setup` result or qualify runtime isolation. Keep the Worker disabled; see the [sanitized schema artifact](spikes/f0/artifacts/codex-stable-0.180.0-schema-compatibility-arm64-20261228.json).

Manual run [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) passed 270/271 native Linux x64 synthetic tests (one macOS-only skip; Python 3.11.17) and installed locked Codex `0.180.0`. The one-shot HA SSH job failed closed because the runner could not bind port `2222`; sshd never started and HA sent no SSH or App Server traffic. Runner cleanup and HA key-file removal passed; only the ephemeral public key appeared in workflow environment debug output. The attempt is consumed. HAOS transport remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**; see [the sanitized attempt](spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

The Bubblewrap diagnostic reports only allowlisted stderr signatures; it never stores raw error text. Manual x64 run [52355596846](https://github.com/vypdev/habitat/actions/runs/52355596846) passed 275 of 276 synthetic tests (one macOS-only skip), installed Codex `0.181.0-alpha.33`, and completed the package/license inventory, but its harness stopped before App Server execution because `HABITAT_F0_EXPECTED_CODEX_VERSION` was missing from the probe's environment allowlist. Manual run [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) later passed the corrected alpha startup probe: exact native x64 package, `initialize`, `initialized`, and `thread/start`, five synthetic broker schemas, and selected outer Bubblewrap controls. No model, turn, tool child, provider auth, or HA was used; runner process egress was not isolated. The one-shot alpha approval is consumed. Stable `0.180.0` remains pinned, native x64 built-in child isolation remains **FAIL**, HAOS transport remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [earlier failed harness artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52355596846.json), [follow-up pass artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52591229626.json), and [F0 validation](docs/f0-validation.md).

Manual x64 run [52626300202](https://github.com/vypdev/habitat/actions/runs/52626300202) passed the 282-test synthetic suite and the stable `0.180.0` locked package inventory. It installed two of seven lock records with `npm ci --ignore-scripts`, verified all 38 bundle source-manifest hashes, and recorded the bundled voice notice plus seven license-file hashes. This is provenance evidence only, not a legal review or redistribution approval; base-image closure and notice reconciliation remain open. No provider auth, model listing, inference, HA, or household data was used. See the [sanitized inventory](spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52626300202.json).

Manual stable x64 run [52627455548](https://github.com/vypdev/habitat/actions/runs/52627455548) passed the 282-test synthetic suite and started stable Codex `0.180.0` plus an ephemeral thread under outer Bubblewrap. Its `readOnly` built-in `command/exec` failed before a child report with `namespace_setup`; nested MCP status was failed with zero tools. The synthetic auth file was removed, no provider auth/model/turn/HA access occurred, and runner egress was not isolated. R-SEC-02 remains **FAIL**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](spikes/f0/artifacts/codex-stable-0.180.0-outer-bwrap-builtin-x64-52627455548.json).

The first 2026-12-29 no-auth OrbStack VM diagnostic on Ubuntu `24.04.5` ARM64 installed locked stable Codex `0.180.0` with Node `24.20.0` / npm `11.19.0`, then failed before App Server JSON or child checks with sanitized Bubblewrap category `executable_missing` (98 stderr bytes; raw stderr discarded). A later default-profile follow-up passed selected built-in and synthetic MCP child/grandchild checks, but did not explain the first failure or qualify standalone Compose. No model, provider authentication, or HA was used. Keep F0 **NO-GO**; see [F0 validation](docs/f0-validation.md).

The 2026-12-29 native OrbStack Ubuntu `24.04.5` ARM64 run passed the complete 278-test standard-library suite after the diagnostic instrumentation update (277 passed, one macOS-only raster skip) on Python `3.12.3`; its synthetic MCP HTTP loopback test passed. A later one-shot stable `0.180.0` default-profile probe passed the selected built-in and synthetic MCP child/grandchild matrices, but a second run was rejected by approval review because the one-shot authorization was consumed. The earlier `executable_missing` failure remains unexplained and non-reproducible; this does not qualify every child or deployment. See [F0 validation](docs/f0-validation.md) and [the sanitized follow-up artifact](spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-followup-20261229.json).

Manual no-auth run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on commit `835e25759a917788a56189ea303b30e1946ff391` passed the native Linux x86_64 synthetic suite: 282 tests, 281 passed and one macOS-only skip, in 2.434 seconds on Python `3.11.17`. Bubblewrap `0.11.1` passed the direct and outer-boundary checks. Host `unshare --user --map-root-user /usr/bin/true` and the same command inside the outer boundary both exited 1 with `EPERM`; the host and inner snapshots reported `apparmor_restrict_unprivileged_userns=1` and `unprivileged_userns_clone=1`. All seven nested Bubblewrap variants, including user namespace alone without proc, failed with the fixed `namespace_setup` / `user_namespace_permission_denied` projection. The outer child had empty effective capabilities and the bounded mount summary showed no checked proc overmounts. The runner did not run Codex, provider authentication, model listing, inference, HA, or external requests; it changed no host policy, retained no raw stdout/stderr, and had no process egress guard. The observations support a nested user-namespace restriction on this sampled runner but do not prove that AppArmor or either sysctl caused Codex `0.180.0`'s failure. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual no-auth run [52610702774](https://github.com/vypdev/habitat/actions/runs/52610702774) passed the native Linux x86_64 synthetic suite. Its bind-only preflight found port `2222` occupied and port `2223` bindable on the sampled runner; it started no listener and made no remote connection. The HA SSH job was skipped. The one-shot probe is prepared to use fixed port `2223`, but no endpoint has been dispatched. This is not HAOS transport qualification. Keep HAOS **BLOCKED**, R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**; see [F0 validation](docs/f0-validation.md) and the [sanitized preflight artifact](spikes/f0/artifacts/runner-ssh-port-preflight-x64-52610702774.json).

Manual no-auth run [52611970853](https://github.com/vypdev/habitat/actions/runs/52611970853) passed the synthetic standard-library suite on native Linux x86_64 after the port update. All optional probes, including HA SSH, were disabled and skipped. No endpoint or HA session started. This is suite evidence only; keep HAOS **BLOCKED**, R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized run summary](spikes/f0/artifacts/f0-synthetic-validation-x64-52611970853.json).

Manual run [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed the 282-test native x64 synthetic suite and the separately approved alpha `0.181.0-alpha.33` startup probe. It sent only initialize, initialized, and ephemeral thread/start, supplied the exact five synthetic broker schemas, and passed 41 selected outer-Bubblewrap checks. The job used a synthetic token marker for boundary checks, no provider authentication, model catalog, turn, tool child, HA, or household data; process egress was not isolated. Cleanup passed and the HA SSH job was skipped. This is not a stable pin change, complete child-isolation result, or deployment qualification. R-SEC-02 stays **FAIL**, HAOS stays **BLOCKED**, the Worker stays disabled, and F0 stays **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json).

The later one-shot alpha run [52639393189](https://github.com/vypdev/habitat/actions/runs/52639393189) passed the 286-test native x64 synthetic suite (285 passed, one macOS-only skip) and all 41 selected alpha `0.181.0-alpha.33` outer-Bubblewrap startup checks on commit `ec462156b80b209ff5da429f76cea1fc7d85d7fc`. It sent only initialize, initialized, and ephemeral thread/start, supplied the five synthetic broker schemas, and made no tool call. No provider auth, model catalog, turn, HA, or household data was used; a synthetic token marker and auth file served as boundary controls. Package retrieval was locked to the seven-record npm graph with lifecycle scripts disabled; runner process egress was not isolated during retrieval. Cleanup passed; HA, identity, namespace diagnostic, and stable-license jobs were skipped. The result remains a bounded alpha startup pass: it does not resolve stable `0.180.0`'s built-in `namespace_setup` failure, qualify every child, or qualify a deployment. The alpha approval is consumed, the stable pin is unchanged, and F0 remains **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52639393189.json).

Manual run [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430) on commit `f745d373b73470b2bac3b3c8230b7668a10e9c82` passed the 287-test native Linux x64 synthetic suite (286 passed, one macOS-only raster skip; Python `3.11.17`; 2.566 seconds). The approved exact Codex `0.181.0-alpha.33` startup probe used Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`; its seven-record npm graph and 38/38 bundle-manifest hashes matched the recorded snapshot. It sent only initialize, initialized, and ephemeral thread/start, confirmed all five synthetic broker schemas, and passed all 41 selected outer-Bubblewrap checks; initialize took 135.354 ms. A synthetic token marker and auth file were used only as boundary fixtures. No provider authentication, model catalog, turn, tool child, HA, or household data was used. Runner process egress was not isolated during package retrieval. Cleanup passed; alpha child containment, HA, namespace, and stable-license jobs were skipped. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52660866430.json).

Source review confirmed the alpha-only Codex change at `0eeaeab` adds guarded handling for missing `deny_read` mask paths; upstream says a missing mask can prevent Bubblewrap startup when the caller cannot create its mount point. The x64 stable failure and later alpha startup passes are consistent with that change being relevant, but the exact path and errno were not captured; stable run 52325691325 and alpha runs 52591229626 and 52660866430 recorded `ubuntu-runner-3`, while alpha run 52613192760 recorded `ubuntu-runner-2`. The same-runner-name observation is not a controlled same-host A/B because no host fingerprint or matched environment snapshot was captured, so causation is unproven. This does not pass child isolation, qualify HAOS or standalone, or change the stable `0.180.0` pin. Keep R-SEC-02 **FAIL**, F0 **NO-GO**, and the Worker disabled; see the [source comparison artifact](spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json). Current npm tags were checked on 2026-12-29: `latest` remains `0.180.0` and `alpha` is `0.181.0-alpha.34`; upstream `bwrap.rs` has the same Git blob in alpha.33 and alpha.34. No `.34` runtime probe was run, and the stable pin remains `0.180.0`; see [F0 validation](docs/f0-validation.md).

On 2026-12-29, the standard-library suite passed 281/282 tests in OrbStack's cached F0 ARM64 image, with one macOS-only raster test skipped. The container used `--network none`, a read-only root and workspace, UID `65534`, and all capabilities dropped; it used no provider auth, inference, HA, household data, or external traffic. This is synthetic suite evidence only. The Worker stays disabled, R-SEC-02 remains **FAIL**, HAOS and standalone deployments remain unqualified, and F0 remains **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/f0-unit-suite-orbstack-arm64-20261229-noegress.json).

## Locked stable ARM64 runtime evidence (2026-12-29)

A local OrbStack ARM64 build now pins stable Codex `0.180.0`, Node `24.20.0`, the base image digest, and all 45 installed Alpine package versions. Two no-cache builds from the same recipe produced the same image config digest, `sha256:21b27f3a34530b3c0ed9b1f87054e90af76918d1bbc729675c6589e1f7270e05`. The locked image passed the 286-test synthetic suite (285 passed, one macOS-only skip) and an initialize/initialized-only App Server startup in a no-network, read-only, non-root container. It did not start a thread or tool, use auth, request a model, or access HA. This is packaging and protocol-startup evidence only; it does not change the native x64 `namespace_setup` **FAIL**, deployment gates, or F0 **NO-GO**. Keep the Worker disabled. See `spikes/f0/artifacts/codex-stable-0.180.0-locked-image-arm64-20261229.json`, `spikes/f0/codex-runtime/stable-candidate/image-lock-arm64.json`, and `docs/f0-validation.md`.

The later 2026-12-29 stable ARM64 OpenSSH prototype run passed 109/109 sanitized checks using image config digest `sha256:21b27f3a34530b3c0ed9b1f87054e90af76918d1bbc729675c6589e1f7270e05`. It checked synthetic Core/HA/LAN positive controls and default-DROP IPv4/IPv6 guard behavior before Worker start and after guard restart; blocked peer, DNS-resolved HA SSRF, and link-local metadata probes; fixed-command public-key SSH; host/client-key rotation; one-home pairing and revocation; Landlock ABI 11, seccomp, synthetic auth-marker denial, and process-creation denial; and an initialize/command-denial/dynamic-only thread-start sequence with the five broker schemas. It used no provider auth, model catalog, turn, actual HA, or household data. Cleanup passed. This remains a test-only ARM64 slice, not Core integration, all-child qualification, provider egress, or deployment evidence. F0 remains **NO-GO**. See `spikes/f0/artifacts/openssh-stable-runtime-protocol-arm64-20261229.json`.

The next one-shot HA Green transport attempt [52646163859](https://github.com/vypdev/habitat/actions/runs/52646163859) passed the 286-test synthetic suite, then started a temporary listener at `ubuntu.runner:2223` for at most 360 seconds. HA Terminal returned `HOST_KEY_SCAN_FAILED` after the listener window expired; the cause is unknown. No SSH session or App Server RPC occurred. The runner runtime and HA probe files were removed. This leaves HAOS transport **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**; do not retry this consumed attempt without new run-specific approval. See [the sanitized artifact](spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-01.json).

The 2026-12-30 local Darwin ARM64 / Python `3.14.6` synthetic suite ran 286 tests: 284 passed, one macOS raster skip, and one failure in the HTTP subprocess readiness test. The child imported the server module but did not complete server construction or create its port file before the 5-second deadline; no stderr was retained, and the child and temp state were cleaned up. The cause remains unknown. Native Linux x64 suite evidence is separate and does not resolve this Darwin failure. F0 remains **NO-GO**; see [the sanitized artifact](spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261230.json).

The 2026-12-30 Darwin HTTP follow-up isolated the local child startup stall to the `HTTPServer.server_bind` path around implicit `socket.getfqdn` lookup: a bounded child reached the bind stage and remained there, while the same startup completed when that lookup was locally stubbed. The synthetic server now binds with `TCPServer.server_bind` and records the literal address; a regression test fails if `socket.getfqdn` is called. The focused HTTP tests passed 2/2 and the full Darwin ARM64 / Python `3.14.6` suite passed 286/287, with the Linux-only kernel test skipped. This resolves the local synthetic suite failure only; Docker/OrbStack Compose and all deployment security gates remain open. See [the sanitized result](spikes/f0/artifacts/f0-unit-suite-darwin-arm64-http-reverse-dns-fix-20261230.json).

Native Linux x64 manual run [52659643443](https://github.com/vypdev/habitat/actions/runs/52659643443) on commit `668dbff62182b13d3f8c563336ac92c7c83b1bce` passed the same 287-test suite: 286 passed, one Linux-only kernel test skipped, zero failures, in 2.894 seconds on Python `3.11.17`. The workflow's optional Codex, HA, license, and ARM64 Compose jobs were all skipped; only the synthetic suite and DNS/local-port preflight ran. No provider authentication, inference, HA API, SSH session, or temporary listener was used. This confirms suite compatibility on native x64, not child isolation or deployment qualification. See [the sanitized run artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52659643443.json).

OrbStack ARM64 could not be restarted on 2026-12-30. Its app failed strict code-signature verification; the official Homebrew cask reinstall stopped because removing a stale Docker symlink requires interactive administrator authentication. No VM or container test ran, no Docker data was deleted, and no credentials were entered. The cask is left in an incomplete state pending a user-entered admin password; do not start or use the moved app. See [the sanitized record](spikes/f0/artifacts/orbstack-arm64-availability-20261230.json).

Manual no-auth run [52652794526](https://github.com/vypdev/habitat/actions/runs/52652794526) on `741e3eadba701f57609351b19335bd14a5cf1cdc` passed the 286-test native Linux x86_64 suite (285 passed, one macOS-only skip; Python `3.11.17`) and all 41 selected outer-Bubblewrap alpha startup checks. Exact Codex `0.181.0-alpha.33` on Node `24.20.0` and Bubblewrap `0.11.1` sent only `initialize`, `initialized`, and ephemeral `thread/start`; initialization took 162.212 ms. The synthetic App Server received a synthetic token environment marker for boundary checks, but no provider authentication, model catalog, turn, tool child, HA, or household data was used. The exact seven-record npm graph and bundle manifest hash snapshot were captured; process egress was not isolated during npm retrieval. Cleanup passed, and all unrelated optional jobs were skipped. This is a bounded alpha startup pass only; it does not resolve stable `0.180.0`'s built-in `namespace_setup` failure or qualify all children or deployments. The one-run alpha approval is consumed, the stable pin is unchanged, and F0 remains **NO-GO**. See [the sanitized artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52652794526.json).

Manual run [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838)
passed the native x64 synthetic suite, but its native Darwin ARM64 Compose job
stopped at the Docker preflight with `docker: command not found`. No Docker
server, image build, Compose startup, Codex RPC, provider auth, inference, or HA
access was observed. This is an environment **BLOCKED** result; standalone
ARM64 remains unqualified, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**.
See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).

A repeated read-only check from the authenticated HA Green Terminal reached `ubuntu.runner` on TCP/22; TCP/2222 and TCP/2223 did not respond within two seconds. No key scan, SSH authentication/session, HA API request, entity read, service call, file write, or configuration change occurred. This confirms the existing port-22 route only; it does not identify a safe authorized-keys path or qualify HAOS. See [the first connectivity record](spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230.json) and [the port follow-up](spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230-02.json).

Manual no-auth namespace diagnostic [52662807771](https://github.com/vypdev/habitat/actions/runs/52662807771) on head 193d9bac429b79216241c37559847b5386620cb3 passed the native x64 synthetic suite (286 passed, one macOS-only skip). Direct and outer Bubblewrap checks passed; host and in-outer user-namespace probes returned EPERM, and all seven nested variants failed with the sanitized user_namespace_permission_denied signature. AppArmor's restriction was reported as enabled, but causation remains unproven. Codex, auth, model, inference, HA, and external requests were absent; host policy was unchanged. Keep native x64 child isolation **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized diagnostic](spikes/f0/artifacts/bwrap-nested-namespace-x64-52662807771.json).

An offline stable-runtime metadata reconciliation matched all 45 ARM64
candidate APK name/version records to the existing inventory, with license
metadata on all 45 records and the same base-image digest. The stable npm lock
hash matched the native x64 Codex inventory, which contains 38/38 verified
source-manifest hashes and the bundled voice notice plus seven license files.
This is metadata consistency only; it is not a reproducible image build or a
license/redistribution approval. See
`spikes/f0/artifacts/stable-runtime-license-reconciliation-20261230.json` and
[F0 validation](docs/f0-validation.md). F0 remains **NO-GO**.

Manual suite-only run [52667559053](https://github.com/vypdev/habitat/actions/runs/52667559053) on commit `1a728ce723b2d8a8495d3984f98f765cd01269e6` passed 286/287 native Linux x86_64 tests on Python `3.11.17`; one macOS-only raster test was skipped. All Codex, alpha, HA, SSH-runtime, and ARM64 Compose probes were skipped. No auth, model listing, inference, HA request, or SSH session occurred. This is synthetic-suite evidence only and leaves F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and [the sanitized artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52667559053.json).

Read-only `ha supervisor info` on the user-authenticated HA Green session confirmed Supervisor `2026.12.4` / `aarch64`, `healthy=true`, `supported=true`, and no Supervisor update available. The existing UI artifact records HAOS `18.4`, installed Core `2026.12.3`, and latest Core `2026.12.4`. No update, restart, configuration change, device/entity state read, service call, SSH login, or Worker RPC occurred. This identifies target metadata but does not qualify its external Worker. See [F0 validation](docs/f0-validation.md), [the existing UI inventory](spikes/f0/artifacts/home-assistant-about-readonly-20261230.json), and [the sanitized Supervisor follow-up](spikes/f0/artifacts/home-assistant-supervisor-readonly-20261230.json). HAOS remains **BLOCKED** and F0 **NO-GO**.

Manual run [52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955) on native Linux x64 passed 286/287 synthetic tests (one macOS-only skip) and one authorized no-auth alpha `0.181.0-alpha.33` initialize/initialized/thread-start probe. All 41 selected outer-Bubblewrap checks passed; no model, turn, tool child, provider auth, or HA access occurred. Package retrieval used `registry.npmjs.org` while runner process egress was not isolated. This does not resolve stable `0.180.0` built-in child isolation or qualify either deployment. Keep stable pinned, the Worker disabled, and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and [the sanitized run artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json).

Manual run [52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429)
passed 286/287 native Linux x64 synthetic tests (one macOS-only skip; Python
`3.11.17`; 2.621 seconds) and started the one approved temporary listener on
`ubuntu.runner:2223`. HA resolved the runner name, but the TCP probe failed and
`ssh-keyscan` returned no host key. No SSH client, authentication, session, or
App Server RPC ran. The workflow was canceled, runner runtime cleanup passed,
and HA confirmed its ephemeral private/public key and probe files were absent.
Provider auth, model listing, inference, HA API/entity/service access, and
household data were absent. This does not qualify the HAOS external Worker;
HAOS remains **BLOCKED**, native x64 child isolation remains **FAIL**, and F0
remains **NO-GO**. See
`spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-02.json`.

Manual run [52690447190](https://github.com/vypdev/habitat/actions/runs/52690447190)
on current head `944bcae015411d8d8b980a926259d4e78ccb7cbb` passed the native x64
synthetic suite (286/287; one macOS-only raster skip; Python 3.11.17) and one
approved alpha `0.181.0-alpha.33` initialize/initialized/thread-start probe.
All 41 selected outer-Bubblewrap checks passed; five synthetic broker schemas
were confirmed, with no provider auth, model catalog, turn, tool call, or HA
access. The exact seven-record npm lock and 38/38 source-manifest hashes were
recorded; runner process egress was not isolated during package retrieval.
Cleanup passed and all other optional jobs were skipped. This is startup
evidence only: stable built-in isolation remains **FAIL**, HAOS remains
**BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See [the
sanitized artifact](spikes/f0/artifacts/codex-alpha-thread-start-x64-52690447190.json)
and [F0 validation](docs/f0-validation.md).

Manual run [52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974) passed the 287-test native x64 suite (286/287, one macOS-only raster skip) but the native ARM64 Compose job stopped before runtime: `apple-silicon-runner-2` had no Docker CLI in `~/.orbstack/bin`, `~/.docker/bin`, `/usr/local/bin`, or `/opt/homebrew/bin`. Docker server, Compose version, image build, containers, and App Server were not reached. Cleanup passed; no auth, inference, HA, or household data was used. Standalone ARM64 Compose remains **BLOCKED**, stable x64 child isolation remains **FAIL**, the Worker stays disabled, and F0 remains **NO-GO**. See [the sanitized artifact](spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json) and [F0 validation](docs/f0-validation.md).

Manual run [52687616484](https://github.com/vypdev/habitat/actions/runs/52687616484) completed a read-only `sshd` policy preflight. On the non-root Linux x86_64 runner, `sshd -T` exited 1 with `host_key_read_unavailable`; effective daemon settings remain unknown. The two OpenSSH-default candidate authorized-key files were absent, but their use by this daemon was not established. The probe read no key contents, wrote no files, attempted no SSH connection/authentication, and changed no service. HAOS remains **BLOCKED**, R-SEC-02 remains **FAIL**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230.json) and [F0 validation](docs/f0-validation.md).

The read-only SSH policy follow-up [52689058528](https://github.com/vypdev/habitat/actions/runs/52689058528) tried `sshd -T` as the runner user and then `sudo -n`; both returned nonzero, with the fallback projected only as `other`. Effective server settings remain unknown and the default authorized-key paths remain unverified. No key contents were accessed, no key was written, and no SSH connection/authentication or service change occurred. Keep HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**; see the [sanitized artifact](spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230-02.json).

Manual suite-only run [52698875998](https://github.com/vypdev/habitat/actions/runs/52698875998) on the current PR head `8a93374e65e08ee097c8e77b0d1d578d4a4dbd63` passed 288 native Linux x86_64 synthetic tests, with 287 passes and one macOS-only raster skip, on Python `3.11.17`. Its read-only Bubblewrap inventory recorded `0.11.1`, Landlock ABI 8, and unprivileged user namespaces restricted; no host policy changed. Codex, alpha, OpenSSH, HA, and ARM64 Compose probes were skipped. No auth, model listing, inference, HA request, or SSH session occurred. This does not qualify child isolation or a deployment; keep the Worker disabled and F0 **NO-GO**. See the [sanitized artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52698875998.json).

Current-head alpha child run [52700796796](https://github.com/vypdev/habitat/actions/runs/52700796796) on native x64 passed the synthetic suite and package inventory but again failed built-in `command/exec` at `namespace_setup`; MCP status was failed with zero tools and no child/grandchild report. No provider auth, model catalog, turn, HA request, or household data was used. The run did not establish child isolation, did not change stable `0.180.0`, and consumed the one-shot alpha approval. Keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52700796796.json).

Manual ARM64 Compose preflight [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996) on native `apple-silicon-runner-1` confirmed Darwin ARM64 but found no Docker CLI in the four standard search paths. The native x64 synthetic suite passed 287/288 tests with one macOS-only skip. The ARM64 probe stopped before querying Docker, building an image, starting Compose, or launching App Server; cleanup ran and no probe resources were created. No auth, inference, HA request, or household data was used. Standalone ARM64 remains **BLOCKED**; stable x64 child isolation remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized ARM64 artifact](spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52702152996.json) and [suite artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52702152996.json).

A separate local macOS `27.3.1` ARM64 OrbStack recovery preflight matched the exact DMG SHA-256 in the Homebrew cask definition, but `codesign --verify` failed and LaunchServices returned `kLSNoExecutableErr`. Homebrew reinstall required an interactive `sudo` for a root-owned global Docker link; no password was entered and the link was unchanged. No runtime, Docker request, HA, provider authentication, or inference occurred. The temp image was detached and deleted. This is local-host availability evidence only, not proof about a `vypdev` runner. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/orbstack-local-launch-preflight-20261230.json).

Native x64 host-only diagnostic [52705718040](https://github.com/vypdev/habitat/actions/runs/52705718040) passed direct and outer Bubblewrap, but host and inner user-namespace probes failed with `EPERM`, and all seven nested variants failed with `user_namespace_permission_denied`. The sampled runner had `apparmor_restrict_unprivileged_userns=1` and the inner process reported `unpriv_bwrap`; the host profiles were unreadable, so AppArmor causality is not proven. The job changed no host policy and used no Codex, auth, model, inference, HA, household data, or external network request. This does not pass child isolation; keep R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/bwrap-nested-namespace-x64-52705718040.json).

Current-head alpha child run [52707333584](https://github.com/vypdev/habitat/actions/runs/52707333584) on native x64 passed its synthetic suite and exact package inventory, but again failed built-in `command/exec` at `namespace_setup`; MCP status was failed with zero tools and no child/grandchild report. No provider auth, model catalog, turn, HA request, or household data was used. Runner process egress was not isolated. This does not establish child isolation, does not change stable `0.180.0`, and consumes the latest one-run alpha approval. Keep R-SEC-02 **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifact](spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52707333584.json).

Manual run [52711868859](https://github.com/vypdev/habitat/actions/runs/52711868859) passed 287/288 native Linux x86_64 synthetic tests (one macOS-only raster skip) on `ubuntu-runner-4`. Its selected read-only `sshd -T` policy parse passed on `ubuntu-runner-3` using a temporary parser host key; password and public-key authentication were enabled, no global forced command was set, and both effective authorized-key candidate paths were absent. The historical HA host-key match was observed on `ubuntu-runner-4`, so the policy evidence from `ubuntu-runner-3` is not correlated with HA's `ubuntu.runner` endpoint. No SSH login, key installation, HA request, provider auth, model, or inference occurred. This adds no HAOS or deployment qualification; native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See [F0 validation](docs/f0-validation.md) and the sanitized artifacts [suite](spikes/f0/artifacts/f0-unit-suite-linux-x64-52711868859.json) and [SSH policy](spikes/f0/artifacts/runner-sshd-key-policy-readonly-52711868859.json).

The one approved alpha child attempt [52713059673](https://github.com/vypdev/habitat/actions/runs/52713059673) passed the 288-test native x64 synthetic suite but failed Codex `0.181.0-alpha.33` built-in `command/exec` at `namespace_setup`. The App Server's MCP status was failed with zero tools, and it produced no child or grandchild report. No provider authentication, model catalog, turn, tool callback, or HA access occurred; only a synthetic token marker was supplied to the allowlisted App Server environment. The exact npm package was retrieved with lifecycle scripts disabled, runner egress was not isolated, and cleanup passed. The one-run authorization is consumed with no retry. Keep native x64 child isolation **FAIL**, HAOS **BLOCKED**, the Worker disabled, and F0 **NO-GO**; see [F0 validation](docs/f0-validation.md) and [the sanitized artifact](spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52713059673.json).

Manual run [52715884936](https://github.com/vypdev/habitat/actions/runs/52715884936) passed the native Linux x86_64 synthetic suite (291/292, one macOS-only skip; Python 3.11; 2.425 seconds) and a read-only `sshd` policy preflight on `ubuntu-runner-3`. The HA Green-observed Ed25519 fingerprint matched that same runner's local host-key file. Effective policy parsing showed public-key and password authentication enabled, no global forced command or `AuthorizedKeysCommand`, and both effective authorized-key candidates absent. No SSH login, key write, service change, or HA request occurred. GitHub Actions echoed the supplied public fingerprint in its step environment diagnostic; the value is excluded from committed evidence, and no private key or credential was exposed. The workflow now reads future fingerprint inputs from the dispatch event payload instead of a step environment. This is host identity correlation and policy inspection only. Native x64 child isolation remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized policy artifact](spikes/f0/artifacts/runner-sshd-key-policy-readonly-52715884936.json), [suite artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52715884936.json), and [F0 validation](docs/f0-validation.md).

The one approved alpha child rerun [52716195327](https://github.com/vypdev/habitat/actions/runs/52716195327) passed the 292-test native x64 synthetic suite (291 passed, one macOS-only skip; Python 3.11.17) but again failed Codex `0.181.0-alpha.33` built-in `command/exec` at `namespace_setup`. MCP status was failed with zero tools; no child or grandchild report was produced. No provider authentication, model catalog, turn, tool callback, or HA access occurred; a synthetic token marker was supplied only to the allowlisted App Server environment. Package retrieval used `registry.npmjs.org` with lifecycle scripts disabled; runner process egress was not isolated. Cleanup passed and no retry was performed. The one-run authorization is consumed. Keep native x64 child isolation **FAIL**, HAOS and standalone Compose **BLOCKED**, the Worker disabled, and F0 **NO-GO**; see [F0 validation](docs/f0-validation.md) and [the sanitized artifact](spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52716195327.json).

Manual run [52719037877](https://github.com/vypdev/habitat/actions/runs/52719037877) passed 291/292 native Linux x86_64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.363 seconds) on `ubuntu-runner-4`. Its selected read-only SSH policy preflight ran on `ubuntu-runner-3`; a fabricated valid fingerprint read from the dispatch event was reported as valid, did not match the local host key, and was not printed. `sshd -T` parsed the runner-local policy; public-key and password authentication were enabled, no global forced command was configured, and both effective authorized-key candidate paths were absent. The temporary parser key was removed. No SSH login, HA request, provider auth, model, inference, or household data occurred. This validates only synthetic event parsing and runner-local policy inspection; endpoint correlation, child isolation, HAOS, and standalone Compose remain unqualified. Keep native x64 child isolation **FAIL**, HAOS and standalone Compose **BLOCKED**, the Worker disabled, and F0 **NO-GO**; see [F0 validation](docs/f0-validation.md) and the [sanitized artifacts](spikes/f0/artifacts/runner-sshd-key-policy-readonly-52719037877.json) and [suite](spikes/f0/artifacts/f0-unit-suite-linux-x64-52719037877.json).

Manual host-only namespace diagnostic [52724484374](https://github.com/vypdev/habitat/actions/runs/52724484374) on head `e582b32832f0a96231d3c9dfdc58519e8c3110d1` passed direct and outer Bubblewrap controls on native Linux x86_64 `ubuntu-runner-3`. Host and inner user-namespace probes returned `EPERM`; all seven nested Bubblewrap variants projected `user_namespace_permission_denied`. The sampled AppArmor restriction was `1`, and the inner profile category was `unpriv_bwrap`; active host profiles were unavailable, so causation remains unproven. The same dispatch passed 291/292 synthetic tests (one macOS-only skip; Python `3.11.17`; 2.376 seconds). No Codex child, provider auth, model, inference, HA access, or external request ran; host policy was unchanged and runner process egress was not isolated. This diagnostic does not pass child isolation. Keep R-SEC-02 **FAIL**, HAOS and standalone Compose **BLOCKED**, the Worker disabled, and F0 **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifacts](spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json) and [suite](spikes/f0/artifacts/f0-unit-suite-linux-x64-52724484374.json).

The newly approved alpha child probe [52725790793](https://github.com/vypdev/habitat/actions/runs/52725790793) passed 291/292 native Linux x64 synthetic tests (one macOS-only skip; Python `3.11.17`; 2.381 seconds). Exact Codex `0.181.0-alpha.33` on native `ubuntu-runner-1` initialized and started an ephemeral thread, then built-in `command/exec` exited 1 with `namespace_setup`; MCP returned failed/zero tools. No child or grandchild report was produced. It used no provider authentication, model catalog, turn, tool callback, HA request, or household data; npm lifecycle scripts were disabled, runner egress was not isolated, and cleanup passed. The one-run authorization is consumed; no retry was performed. Stable `0.180.0` remains pinned, native x64 child isolation remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifacts](spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52725790793.json) and [suite](spikes/f0/artifacts/f0-unit-suite-linux-x64-52725790793.json).

Manual native x64 VM-host preflight [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) passed the 292-test synthetic suite (291 passed, one macOS-only skip; Python `3.11.17`; 2.405 seconds). On `ubuntu-runner-4`, the CPU exposed a virtualization extension and `/dev/kvm` was a character device, but the runner user could not read or write it. QEMU, libvirt, Docker, Podman, and nerdctl were unavailable. The probe created no VM/container, contacted no daemon or external network, and changed no host policy. This sampled runner cannot currently host the proposed VM or standalone Compose test without host provisioning/access changes. F0 remains **NO-GO**. See [F0 validation](docs/f0-validation.md) and the [sanitized artifacts](spikes/f0/artifacts/linux-vm-host-preflight-x64-52728305868.json) and [suite](spikes/f0/artifacts/f0-unit-suite-linux-x64-52728305868.json).

Manual native ARM64 Docker preflight [52732050379](https://github.com/vypdev/habitat/actions/runs/52732050379) on `apple-silicon-runner-2` found no Docker CLI, no `DOCKER_HOST`, and no socket at six checked local endpoints. It stopped before daemon contact, image build, network/container creation, or App Server startup. The separate x64 suite later passed 291/292 tests (one macOS-only skip; Python `3.11.17`; 2.707 seconds). This is **BLOCKED** runner availability evidence, not a Compose or child-isolation result. Standalone ARM64 remains blocked, R-SEC-02 remains **FAIL**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized result](spikes/f0/artifacts/arm64-docker-local-socket-preflight-52732050379.json).

Manual native x64 VM host preflight [52734455924](https://github.com/vypdev/habitat/actions/runs/52734455924) passed 291/292 tests (one macOS-only skip; Python `3.11.17`; 2.614 seconds) on `ubuntu-runner-3`. CPU virtualization support and `/dev/kvm` were present, but the runner user lacked device access; QEMU/libvirt and Docker/Podman/nerdctl were absent. Its AMD Ryzen 7 7730U CPU sample supports AVX2 and reports no cgroup limits, so it does not establish the low-ISA x64 baseline. This second runner sample also cannot host the VM/container qualification without provisioning changes. F0 remains **NO-GO**. See the [sanitized result](spikes/f0/artifacts/linux-vm-host-preflight-x64-52734455924.json).

Manual native x64 Bubblewrap diagnostic [52735670001](https://github.com/vypdev/habitat/actions/runs/52735670001) passed direct and outer controls on `ubuntu-runner-2`, but the host and all seven nested user-namespace probes failed with `EPERM` / `user_namespace_permission_denied`. AppArmor was enabled and the inner profile was `unpriv_bwrap`; active profiles were unavailable, so causation remains unconfirmed. No Codex child, provider auth, model, inference, HA, or external network was used. This is a host diagnostic, not child-isolation evidence. Keep R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. See the [sanitized artifact](spikes/f0/artifacts/bwrap-nested-namespace-x64-52735670001.json).

Manual current-head preflight [52737945490](https://github.com/vypdev/habitat/actions/runs/52737945490) passed 291/292 synthetic tests on `ubuntu-runner-1`; its VM-host check ran on already-sampled `ubuntu-runner-4` and again found inaccessible KVM and missing QEMU/container tools. No workload, daemon request, network request, or host change occurred. The official `0.181.0-alpha.34` tag comparison contains no sandbox-source file changes from `.33`; stable `0.180.0` remains pinned. See the sanitized [suite artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52737945490.json) and [host preflight artifact](spikes/f0/artifacts/linux-vm-host-preflight-x64-52737945490.json).

Read-only organization runner inventory on 2026-12-30 found two idle ARM64 runners, both with only the same `self-hosted`, `macOS`, and `ARM64` labels. Habitat preflights found no Docker CLI on runner 1 and no CLI or local socket on runner 2; the older successful Docker workflow in `vypdev/homeassistant-gateway` on runner 1 does not establish current availability. No ARM64 Docker runner is currently qualified. See the [sanitized runner inventory](spikes/f0/artifacts/vypdev-arm64-runner-inventory-20261230.json).

A later read-only check from the authenticated HA Green Terminal resolved `ubuntu.runner`, reached TCP/22, and found the same Ed25519 host-key fingerprint as the prior HA observation that matched runner-local key evidence in run `52186776222`. This did not compare the endpoint with a current runner instance or verify its authorized-keys path. No SSH authentication, SSH session, HA API, entity, or service access occurred. HAOS remains **BLOCKED**; see the [sanitized continuity artifact](spikes/f0/artifacts/home-assistant-worker-hostkey-continuity-20261230.json).

The focused pairing revocation regression on this PR branch passed 16/16 on Darwin ARM64 / macOS `27.3.1` / Python `3.14.6`. A missing or non-private SQLite store now causes the test coordinator to disable new-session admission, close registered sessions, retain a pending barrier, and reconcile an exact-generation revocation after store recovery. The barrier is in memory in this test adapter; no product Core restart guarantee or deployment evidence follows. See the [sanitized result](spikes/f0/artifacts/worker-pairing-revoke-store-failure-darwin-arm64-20261230.json). Proposed [ADR-028](docs/adr/028-capability-closed-agent-worker.md) requires maintainer approval before any F0 criteria change.

Current-head Linux x64 suite dispatch [52800485645](https://github.com/vypdev/habitat/actions/runs/52800485645) ran on head `f0a86a43222eedef4c9ac670d16c76449f20e76c` with all optional probes disabled. The suite ran 296 tests: 294 passed, one skipped, and one existing Linux Landlock child-enforcement test timed out after 15 seconds. The cause is unknown; no retry was made. This run does not implicate the pairing change. A follow-up changes only sanitized timeout diagnostics; it keeps the 15-second limit and sandbox policy unchanged. One manual standard-suite dispatch is justified. If this test times out again, record the projected phase, mark the path **BLOCKED**, and do not run it a third time. See [the sanitized artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52800485645.json) and [the diagnostic plan](docs/f0-validation.md#bounded-timeout-diagnostic-plan).

The one approved diagnostic follow-up, manual run [52802464580](https://github.com/vypdev/habitat/actions/runs/52802464580), passed the updated native Linux x86_64 synthetic suite on head `9ed38b230db8ab160745eafc53fcc3d060e5c1db`: 295/296 passed, with one macOS-only raster skip, on Python `3.11.17`. All optional runtime probes were disabled. This closes that suite-only timeout observation for this head; it supplies no child-isolation or deployment evidence. See [F0 validation](docs/f0-validation.md) and [the sanitized artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52802464580.json).

Manual current-head run [52803653354](https://github.com/vypdev/habitat/actions/runs/52803653354) on `3e075f36c192d86be2824bbee50d04395d58cac1` passed 295/296 native Linux x86_64 synthetic tests (one macOS raster skip; Python `3.11.17`; 2.401 seconds). The read-only host preflight observed unprivileged user namespaces denied and `apparmor_restrict_unprivileged_userns=1`; it changed no policy. All optional runtime probes were disabled. This verifies the current suite head, not child isolation or deployment. See [F0 validation](docs/f0-validation.md) and [the sanitized artifact](spikes/f0/artifacts/f0-unit-suite-linux-x64-52803653354.json).

Manual run [52808083328](https://github.com/vypdev/habitat/actions/runs/52808083328) verified code-and-test head `f3ecaf513e9176d68b7954dd8cef4234c8d6ce6c`: 297 native Linux x86_64 tests, 296 passed and one macOS-only skip. The read-only host/Bubblewrap preflight completed; all optional runtime and deployment probes were skipped. This is suite-only evidence and does not qualify child isolation or either deployment. The subsequent commit records this result in documentation only.

Manual run [52812101332](https://github.com/vypdev/habitat/actions/runs/52812101332) verified exact PR head `43286996570c66cb948179e112d9579c95d487e8`: 297 native Linux x86_64 tests, 296 passed and one macOS-only raster skip, Python `3.11.17`, 2.370 seconds. Read-only Bubblewrap/user-namespace and host-capability inventory completed; optional runtime and deployment probes were skipped. This is current-head suite evidence only and does not change the child-isolation **FAIL**, deployment **BLOCKED**, or F0 **NO-GO** states.

The current branch also locks the five synthetic F0 broker schemas in `spikes/f0/architectural_tool_schema_lock.v1.json`; its focused equality/digest test passed on Darwin ARM64. This is prototype fixture evidence only and does not change the required runtime isolation gate or qualify either deployment. Static review of pinned Codex `0.180.0` source supports a fixed dynamic-only router, but managed hooks remain and must be proven empty/disabled in the F0 profile. This is not runtime evidence. ADR-028 remains proposed.

The offline authenticated-turn finalization regression now defers a failed post-turn auth-copy read until the probe has attempted SSH close and auth-copy cleanup, while preserving the original failure. Before `thread/start`, the same probe fails closed unless the ordered five-tool schema list and canonical SHA-256 match the versioned F0 lock. Its stream reader has a local fake-server regression for first-delta interrupt, correlated acknowledgement, and terminal `interrupted`. The focused protocol file passed 23/23 tests on Darwin ARM64 / Python `3.14.6`; this is synthetic callback, schema-lock, and fake-stdio evidence only. It does not repair the prior integrated-turn **FAIL**, prove live cleanup, validate a model stream or grant revocation on cancellation, or qualify a deployment. No inference was repeated; F0 remains **NO-GO**.
