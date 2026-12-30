# Repository automation

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-repository-automation
- Owners: Habitat maintainers (proposed)
- Scope: Proposed CI, packaging qualifications, release workflow, and repository documentation.
- Required review gates: Operations, documentation, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Deployment and operations](deployment-and-operations.md).

Related decisions: [ADR-009](../docs/adr/009-asset-and-parser-licensing.md).


## CI and repository operations

Maintainer authorization in F0 allows the synthetic standard-library suite
and loopback-only OpenSSH transport probe to run on the `vypdev` runner group
from `pull_request` events. The workflow
`.github/workflows/f0-pr-tests.yml` runs when a PR is opened, reopened, marked
ready for review, or manually dispatched. It does not subscribe to
`pull_request:synchronize`, so commits to an already-open PR do not start a
runner job automatically. It
asserts native Linux `x86_64` and sets up Python 3.11. Its runner group and
labels match the Linux test job in
[`vypdev/homeassistant-gateway` CI](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/ci.yml).
It has no `push`, `schedule`, release,
or issue trigger. PR jobs run only for branches in this repository; fork PRs
do not execute source on the persistent self-hosted runner. Do not configure
`vypdev/copilot`, install its tooling, or copy its generated
workflows or issue forms. Existing references to Copilot's specification
layout describe documentation format only.

Every external GitHub Action in this workflow is pinned to an immutable commit
SHA. The selected `actions/checkout`, `actions/setup-python`, and
`actions/setup-node` revisions were resolved by recent `vypdev` runs and their
GitHub commit signatures verified before pinning. Node, Python, the Codex
package graph, and its npm registry host are independently versioned or
integrity-checked below.

The PR-triggered standard-library suite uses synthetic fixtures and makes no
external network requests. The OpenSSH probe uses synthetic keys and binds
only to loopback. If OpenSSH tools are missing, the loopback transport job
installs the exact current Ubuntu apt candidate for `openssh-server`, blocks
package service startup, runs the probe, then purges the package and any new
host keys. That apt retrieval is the loopback transport job's only external
package fetch.
Neither check uses secrets, provider authentication, inference, or Home
Assistant. The workflow retrieves the PR source through GitHub Actions. These
checks do not qualify the Agent Worker security boundary, container isolation,
packaging, or a supported deployment. Additional workflow capability remains
limited to the maintainer-authorized PR and manual-dispatch scope.

A separate manual-only workflow,
`.github/workflows/f0-windows-x64-docker-preflight.yml`, is proposed in open
[PR #1](https://github.com/vypdev/habitat/pull/1) for a Windows x64 host that
may provide a local Linux AMD64 Docker engine. It is not on `master`; GitHub's
[manual dispatch rules](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
require the workflow file on the default branch before dispatch. Once merged,
it targets only the `vypdev` group with the custom
`habitat-f0-windows-docker` label. The read-only preflight accepts only the
local Docker named pipe and records selected daemon platform/version fields;
it creates no container or network. It has not run, so Windows x64 remains an
unqualified candidate. Neither F0 workflow subscribes to `push` or
`pull_request:synchronize`.

The one manual dispatch [52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276) enabled only `run_bwrap_nested_namespace_diagnostic`. Its native Linux x64 suite passed 266/267 tests, with one macOS-only skip; the diagnostic passed direct and outer Bubblewrap controls and projected nested failure as `namespace_setup` without retaining raw stderr. It used no Codex, credentials, model, inference, HA, or external network. This runner diagnostic is not deployment qualification. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52314297276.json).

The manual-only `run_ha_runner_app_server_ssh_probe` input starts a temporary
OpenSSH listener on the current native x64 `vypdev` runner at the candidate
`ubuntu.runner` address and port 2222. It accepts one supplied Ed25519 public
key, emits an ephemeral host-key fingerprint for the client to pin before
connecting, rejects shell/command, PTY, forwarding, password, and root access,
and forces a fixed Bubblewrap
launcher for stable Codex `0.180.0` App Server `--stdio`. The temporary SSHD,
keys, runtime, and state are removed after the bounded probe. No HA API, entity,
service, provider authentication, model listing, inference, or household data
is part of this job. On PR run
[52230597586](https://github.com/vypdev/habitat/actions/runs/52230597586), the
synthetic x64 suite passed 237 tests with one macOS-only skip and the local
OpenSSH transport probe passed all 31 checks; this HA-to-runner job was skipped
because the run was PR-triggered rather than manually dispatched. Local unit
coverage for the new server probe passed 5/5 on the developer host. No HA SSH
session has yet been opened, and these checks do not qualify product pairing,
external-worker persistence, child isolation, or HAOS deployment. Keep the
Agent Worker disabled and F0 **NO-GO**.
See the [sanitized workflow evidence](../spikes/f0/artifacts/f0-pr-52230597586.json)
and the [run log](https://github.com/vypdev/habitat/actions/runs/52230597586).

The native x64 target-verification step reports only whether the runner's UID,
effective UID, GID, and effective GID exceed `INT32_MAX`, plus the shape of
`/proc/self/uid_map` and `gid_map`. It never prints numeric IDs or raw mapping
rows. PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086)
reported all four ID classes within the 32-bit range and both maps as
`identity_full_32bit`, so the high-UID condition in Codex issue
[#71275](https://github.com/openai/codex/issues/71275) does not match this
runner. The built-in still failed `namespace_setup` inside outer Bubblewrap;
the nested cause remains unconfirmed and no host policy changed. See the
[sanitized diagnostic](../spikes/f0/artifacts/f0-pr-52233882086.json).

For `workflow_dispatch`, an opt-in boolean input can also set up Node 24.20.0,
install the exact package graph from `spikes/f0/codex-runtime/package-lock.json`
in runner temp with lifecycle scripts disabled, and run the protocol probe.
This optional step is not available on PR events. The probe sends only
`initialize` and `initialized`, uses a fresh temporary Codex home, and cleans
its package tree and state. It does not use authentication,
account/model/thread/turn/tool RPCs, or Home Assistant. The standard-library
suite still makes no external requests; the optional startup path uses
`setup-node` and exact npm registry package retrieval and does not enforce
process egress.

A separate manual-dispatch-only diagnostic checks whether the native x64
runner already has `bwrap` and whether unprivileged user namespaces work. If
`bwrap` exists, it attempts user, PID, network, IPC, and UTS namespaces with
read-only `/usr` and library binds, then verifies that a temporary synthetic
marker outside the sandbox is not visible. The step records only availability,
version, exit codes, and a visibility boolean. It installs no packages and
does not qualify the Agent Worker or prove all App Server child boundaries.

The manual-only `run_bwrap_nested_namespace_diagnostic` input compares the
same unprivileged, capability-dropped, network-isolated Bubblewrap launch
directly on the runner and nested inside an outer test boundary. It retains
only exit codes, byte counts, fixed stderr categories, effective-capability
emptiness, and a coarse AppArmor profile category. It runs no Codex process,
does not inspect kernel logs or change host policy, and makes no external
network requests. A nested failure with a direct pass would support an
AppArmor or namespace nesting hypothesis; it would not identify the cause of
the prior Codex failure or qualify Worker isolation.

Manual run [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312)
passed the 271-test suite (270 passed, one macOS-only skip) and the direct and
outer Bubblewrap controls on native Linux x86_64. All seven nested variants
failed with the same `namespace_setup` category and 210-byte stderr length,
including user namespace alone both with and without proc. The errno remained
unknown. No Codex, provider, HA, or external network was used. This confirms
the tested runner boundary cannot provide the nested namespace used by this
probe; it does not qualify product child isolation or a deployment. See the
[sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

A second manual-dispatch-only input can install the same locked App Server
package and run the existing synthetic stdio MCP probe. That probe registers
and calls the five broker tools directly without a model turn, while a positive
control confirms the App Server parent can open a synthetic auth marker and
the MCP child reports whether it can open that marker. It sends no provider
authentication, inference, or Home Assistant requests. This tests one runtime
and policy on the runner; it is not deployment or all-child qualification.

A third manual-dispatch-only input runs the same synthetic tool checks with the
F0 Landlock/seccomp wrapper and reachable loopback HTTP and Unix-socket
positive controls. It sends no provider authentication, model turn, inference,
or Home Assistant request. The wrapper is test-only evidence and does not
qualify a production sandbox by itself.

A fourth manual-dispatch-only input installs stable `0.180.0` from the
committed cross-platform candidate lock in runner temp, verifies the lock
digest and the native Linux x64 package alias, then runs the no-auth/no-model
MCP wrapper probe. The candidate does not change the project pin or add a
product dependency. Package retrieval is pinned to the exact npm registry;
provider auth, inference, and HA are not used. The runner itself does not
enforce process-level egress isolation.

A fifth manual-dispatch input starts stable `0.180.0` App Server inside an
outer test-only Bubblewrap boundary and sends only `initialize` and
`initialized`. The same startup probe also runs on same-repository PR events.
Synthetic host controls for auth/file access, parent PID,
IPv4, IPv6, and Unix IPC are reachable before the boundary and checked for
denial inside it. The probe checks the minimal environment, separate user,
mount, PID, network, IPC, and UTS namespaces, loopback-only networking, and
empty effective capabilities. It makes no account, model, thread, turn, tool,
provider-authentication, inference, or Home Assistant request. The workflow
uses the exact npm registry only to retrieve the pinned stable package. This
startup slice does not establish isolation of every App Server built-in or
tool/MCP descendant, production egress policy, or deployment qualification.

A separate opt-in manual-dispatch input runs stable `0.180.0`'s
`codex sandbox -- /usr/bin/true` directly on the native x64 runner host, with
an empty temporary `CODEX_HOME`, `HOME`, and XDG directories. It compares the
host sandbox path with failures observed under the outer test Bubblewrap
boundary. The probe records only exit status, output byte counts, timeout,
and fixed namespace/error markers; it does not retain stdout or stderr. It
does not authenticate, request a model catalog, start a turn, access HA, or
isolate the runner process's egress. The package is installed from the
committed stable lock with lifecycle scripts disabled and exact registry
retrieval as above. The probe runs only when its manual input is true.

A sixth manual-dispatch input extends that stable `0.180.0` outer Bubblewrap
probe to a direct `command/exec` child and one App Server-launched
synthetic stdio MCP child. Each child starts a descendant. The probe uses
host-positive synthetic auth/file/PID/IPv4/IPv6/Unix controls and checks their
denial in both child paths, along with DNS and Docker-socket absence, empty
effective capabilities, environment allowlists, and inherited namespaces.
It also supplies an `ACCESS_TOKEN` marker only to the synthetic App Server,
configures Codex to exclude secret-named variables from child environments,
and checks whether each child can read the immediate parent's environment
through procfs. The report retains booleans and variable names, never values.
The first built-in child environment probe used `dangerFullAccess` only inside
the outer test boundary. The current PR probe requests the Codex `readOnly`
child sandbox to test whether that runtime boundary hides the parent process;
its result is recorded separately from the outer-only run. The MCP server
exposes one synthetic boundary-report tool; the probe sends one direct
synthetic tool-call RPC and no model turn. It does not
test every built-in or MCP implementation, Habitat's five broker tools, the
product network guard, or deployment qualification. This probe now runs on PR
events and remains available through its manual-dispatch input. It installs
stable `0.180.0` from the exact npm lock before the Bubblewrap boundary; runner
process egress is not isolated. See the
[sanitized run record](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52168106368.json)
and the [later built-in environment failure](../spikes/f0/artifacts/app-server-outer-bwrap-builtin-stable-x64-52188851418.json).
PR follow-up [52190720987](https://github.com/vypdev/habitat/actions/runs/52190720987)
showed that the configured filter removes `ACCESS_TOKEN` from child environments
but that the built-in and MCP child can read the App Server parent environment
through procfs. This demonstrates that the filter alone cannot protect a token
left in the App Server process environment. The probe still uses outer test
Bubblewrap and does not qualify the runtime's normal child sandbox or an
independent MCP launcher; see its
[sanitized result](../spikes/f0/artifacts/app-server-outer-bwrap-parent-env-stable-x64-52190720987.json).
PR follow-up [52191539722](https://github.com/vypdev/habitat/actions/runs/52191539722)
requested the normal `readOnly` Codex sandbox for the direct built-in child,
but no child report returned. The error was not safely classified in that run,
so no cause is inferred. The unwrapped MCP child still read the App Server
parent environment. See the
[sanitized result](../spikes/f0/artifacts/app-server-outer-bwrap-readonly-stable-x64-52191539722.json).

PR follow-up [52192171079](https://github.com/vypdev/habitat/actions/runs/52192171079)
passed 213/214 tests with one macOS-only skip. The `readOnly` built-in command
returned a typed result without a parseable child report or an RPC error
object. The unwrapped MCP child still read the App Server parent environment.
The probe does not infer a cause and keeps the x64 isolation gate failed. See
the [sanitized diagnostic](../spikes/f0/artifacts/app-server-outer-bwrap-readonly-diagnostic-stable-x64-52192171079.json).

PR follow-up [52193435023](https://github.com/vypdev/habitat/actions/runs/52193435023)
passed 215/216 tests with one macOS-only skip. The temporary launcher called
`PR_SET_DUMPABLE=0` before Node exec, but the App Server environment remained
readable through procfs and its MCP child saw the synthetic marker. Linux
`execve` resets dumpability for an ordinary executable. This attempt failed to
close the parent-environment boundary; see the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-predumpable-stable-x64-52193435023.json).

A seventh manual-dispatch-only input compares an Ed25519 host-key fingerprint
observed from the user-provided Home Assistant Green terminal with the local
public host key of the native Linux x64 runner. The job runs after the
synthetic suite and records only whether a local key was available and whether
the fingerprints matched. It makes no SSH login or authentication attempt,
does not call the Home Assistant API, and does not install a Worker. The input
fingerprint is not embedded in the workflow source, job output, or committed
artifact. This correlates the current endpoint key with the runner; it does
not verify persistence across runner restart or qualify Worker deployment.
See the [sanitized reachability record](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json)
and [manual run 52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222).

A local OrbStack ARM64 Compose slice uses the committed stable candidate lock
under `spikes/f0/codex-runtime/stable-candidate/`. It installs with
`npm ci --ignore-scripts`, reports the lock digest and native package match,
and routes only npm package retrieval through the registry-only CONNECT proxy.
The probe then runs the exact five synthetic tools with selected Landlock and
seccomp checks; it makes no provider-auth, model, inference, or HA request.
This is local F0 evidence and does not add a workflow trigger. The sanitized
record is
[`codex-stable-0.180.0-mcp-lock-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json).

Native x64 run
[52173333264](https://github.com/vypdev/habitat/actions/runs/52173333264)
installed the same lock with `npm ci --ignore-scripts`, matched its SHA-256
and native `@openai/codex-linux-x64@0.180.0-linux-x64` alias, and passed the
204-test suite with one macOS-only skip. The stable App Server connected all
five synthetic tools and passed selected child auth-storage, filesystem,
network, and IPC denials under test-only Landlock/seccomp ABI 8. This does not
cover all built-ins or descendants, enforce runner egress, or qualify a
deployment. See the
[`codex-stable-0.180.0-mcp-landlock-lock-x64-52173333264.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-lock-x64-52173333264.json)
result.

Native x64 run
[52070019209](https://github.com/vypdev/habitat/actions/runs/52070019209)
requested that wrapper but failed at MCP status without a runtime status,
child report, or observed child Landlock ABI. The request to use the wrapper
does not establish that it executed. See the
[sanitized diagnostic](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json).

Stable Codex `0.180.0` comparison run
[52071546752](https://github.com/vypdev/habitat/actions/runs/52071546752)
passed 134 of 135 tests with one macOS-only skip. The exact package was
installed in runner temp with scripts disabled. App Server version, initialize,
and ephemeral thread startup completed; MCP status then failed before returning
runtime status, tools, or a child report. No child Landlock ABI or auth denial
was observed. Alpha and stable failed at the same stage, which does not isolate
a version-specific cause. The project pin remains unchanged. See the
[sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).

A later no-model run,
[52077828227](https://github.com/vypdev/habitat/actions/runs/52077828227),
observed `runtimeStatus=failed`, zero tools, an empty child report after a
bounded wait, and a sanitized MCP handshake/transport error. The previous
stable x64 run [52099913226](https://github.com/vypdev/habitat/actions/runs/52099913226)
used the structured-field diagnostic on PR #1 head
`3b8cced50af2a579287472fb764d44ea74684934`. The single approved follow-up
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
tested head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`. It passed 161 of 162
tests, with one macOS-only skip; stable `0.180.0` failed before child evidence
with no tools and an empty child report. Its safe categories were
`mcp_child_report_unavailable` and `mcp_handshake_transport`. Two log files and
50,738 bytes were inspected; no diagnostic categories were retained. No
provider authentication, model selection, turn, inference, or HA was used. No
retry followed from that run. The later run below identifies the child
interpreter selection as the cause for this wrapped probe configuration. See the
[sanitized retest](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json).

On 2026-12-27, native Linux x64 run
[52068805617](https://github.com/vypdev/habitat/actions/runs/52068805617)
passed the 135-test suite (134 passed; one macOS raster skip) and the
standalone bubblewrap namespace/marker probe. The pinned App Server MCP runtime
reported `failed`, returned no tools, and produced no child-boundary report;
its sanitized result is a failing diagnostic, not an isolation pass. The run
used no provider authentication, model turn, inference, or Home Assistant.
See the [sanitized artifact](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json).

On 2026-12-27, manual dispatch
[52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728)
tested branch head `b4206291cd9ca9c644b0fc7d54827b060fa65574` on native Linux
`x86_64` with Python 3.11.17: 135 tests, 134 passed, zero failed, and one
macOS-only raster skip in 2.528 seconds. The selected synthetic child-boundary
test passed through the Landlock/seccomp wrapper with ABI 8. The observed CPU
was an AMD Ryzen 7 7730U with SSE2, SSE4.2, AVX, AVX2, BMI1, BMI2, FMA, and
AES; no cgroup CPU or memory limits were reported. The workflow asserts
checkout `HEAD` against the event SHA. The
[sanitized run record](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json)
is unit-suite and selected wrapper evidence only. Automatic PR events remain
inactive until the workflow is merged into `master`.

An earlier run,
[52060255199](https://github.com/vypdev/habitat/actions/runs/52060255199),
enabled the manual startup input on branch head `f48ffb80e678c6ddda9ad6a8079f3f8ca45727e0`. On
`ubuntu-runner-4`, Codex `0.180.0-alpha.5.1` installed from the committed npm
lock, completed `initialize`/`initialized` in 188.618 ms, and exited 0 on
stdin EOF. Node 24.20.0, npm 11.19.0, and Python 3.11.17 were recorded. This
single protocol result does not qualify process egress, child isolation, CPU
baseline, licensing, or deployment. See the [sanitized result]
(../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json).

The latest OrbStack ARM64 F0 suite revision contains 119 tests: 118 pass and
the macOS-only raster test is skipped. The lock metadata tests cover exact
package versions, six optional platform aliases, SHA-512 integrity, and
registry host. A locked ARM64 no-network initialize-only run passed after
`npm ci`; the native x64 sample also used the same committed lock. Neither
protocol sample qualifies egress isolation or deployment. PR #2 has since been merged, placing the PR/manual-only workflow on `master`.
It has no `push` trigger; future opened/reopened/ready-for-review PR events
can run the workflow.

Current repository check: PR #2 was merged, placing the F0 workflow on `master`.
That bootstrap version supported only `pull_request` opened/reopened/ready-for-review
and `workflow_dispatch`; it had no `push` or `synchronize` trigger. PR #1
temporarily added `synchronize`. Its docs-only branch update to head `a82380e`
started run [52255471365](https://github.com/vypdev/habitat/actions/runs/52255471365)
because the open PR also contains non-ignored code paths; the job ran the
synthetic suite and selected no-auth stable runtime probes, then failed the
built-in child gate. HA-only jobs were skipped. The run came from
`pull_request:synchronize`, not a `push` event. Following the maintainer's
runner-capacity constraint, the current workflow removes `synchronize`; use
`workflow_dispatch` to test an updated head. A suite-only manual run
[52111835493](https://github.com/vypdev/habitat/actions/runs/52111835493)
passed on PR #1 head `573751f8c8c87c8d4f9cf601e0bd538d0452945a`: 161 of 162
tests passed, one raster test was skipped, and all optional Codex steps were
skipped. An earlier one-off stable probe ran
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
on PR #1 head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`. The native Linux x64
suite passed 161 of 162 tests with one macOS-only skip, then stable `0.180.0`
failed before child evidence. Its safe categories were
`mcp_child_report_unavailable` and `mcp_handshake_transport`; no log categories
were found. No auth, model selection, turn, inference, or HA was used, and no
retry followed. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json).

A later native x64 manual dispatch [52141050276](https://github.com/vypdev/habitat/actions/runs/52141050276)
passed the same stable `0.180.0` Landlock/seccomp MCP-child probe after the
workflow explicitly selected `/usr/bin/python3` for the child. It observed the
exact synthetic five-tool catalog and passed the wrapper checks. This
confirms the earlier wrapped handshake failure was caused by child interpreter
selection in this configuration, not a stable runtime failure. No provider
auth, model listing, inference, or HA was used. The workflow retains only
`pull_request` and `workflow_dispatch` triggers, with no `push` trigger. See
the [sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).

On 2026-12-27, native Linux x64 manual dispatch
[52153009326](https://github.com/vypdev/habitat/actions/runs/52153009326)
passed the 191-test suite (190 passed; one macOS-only skip) and stable
`0.180.0` initialize-only startup inside outer Bubblewrap `0.11.1`. The
process completed in 97.341 ms and exited cleanly. Reachable synthetic host
controls were denied inside the boundary; environment, namespace, route,
capability, and private auth-home checks passed. The host's separate
unprivileged-user-namespace preflight returned 1, but the actual Bubblewrap
boundary started and the probe passed. No provider auth, model, tool, turn,
inference, or HA request was made. This is a startup slice only; F0 remains
NO-GO. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json).

PR run [52162842042](https://github.com/vypdev/habitat/actions/runs/52162842042)
passed all 31 checks in the native Linux x64 OpenSSH transport probe using
OpenSSH 10.2p1. The workflow provisioned the exact Ubuntu apt candidate only
for this run, blocked service startup, and removed the package and generated
host keys after the probe. It also passed the 194-test standard-library suite
with one macOS-only skip. The sanitized record is
[`openssh-transport-linux-x64-52162842042.json`](../spikes/f0/artifacts/openssh-transport-linux-x64-52162842042.json).
This remains test-only transport evidence; it does not qualify product
pairing, worker isolation, egress, or a supported deployment.

Future packaging and publishing may require locked dependencies, SBOM,
provenance, an image published by digest, verified smoke checks, and rollback
evidence. Keep credentials and household data out of verification and
dependency installation. Do not execute fork pull request source on the
persistent self-hosted runner; the F0 job condition permits only same-repository
PR branches.

The source proposed production on `master` and development on `develop`.
Beyond the current `master` branch, branching and release policy remain
proposals. No release or issue automation is introduced by this specification.

## Documentation deliverables

The README explains the project, status, and contributor entry points.
Before release, document the synthetic demo, installation for both
targets, compatibility, limitations, and data policy. User guidance
should cover source intake, calibration, editing and export, asset
revisions and placement, optional native bindings, and backups.
Operator guidance should cover resources, limits, safe diagnostics,
migrations, credential boundaries, recovery, and privacy. Developer
documentation should keep architecture, ADRs, contracts, verification,
and release evidence aligned. Add commands only when the corresponding
tooling exists and has been verified.

## Capability catalog maintenance

The [machine-readable catalog](catalog.json) assigns one primary owner to each area specification. The [generated catalog](CATALOG.md) records its status and existing evidence. For each feature, update the contract and plan an acceptance check before implementation. Record only evidence that exists.

This checkout has no verified repository command or generator entrypoint for rebuilding `CATALOG.md`. Keep `catalog.json` authoritative, do not edit the generated view by hand, and regenerate it only after repository tooling has been located and verified.

## Related acceptance scenarios

[AC-24](deployment-and-operations.md#ac-24).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).

Manual workflow dispatch [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) on `f0/openssh-pairing-pr-tests` passed 270/271 native Linux x64 synthetic tests (one macOS-only skip) and installed locked Codex `0.180.0`. Its one-shot HA SSH job stopped at the port-`2222` bind preflight (`temporary_ssh_port_in_use`), before sshd startup or any HA connection. The runner runtime was removed and HA confirmed both one-use key files were removed. The workflow log echoed the ephemeral public key only. No retry or alternate port was attempted. See the [sanitized run artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

The F0 nested-namespace diagnostic is now enabled for `pull_request` events opened, reopened, or marked ready for review, as well as an explicit manual dispatch. The workflow still has no `push` or `pull_request:synchronize` trigger, so ordinary pushes do not start runner jobs. The diagnostic uses no auth, model, inference, HA, or external network and emits only sanitized fixed fields.

Manual x64 run [52355596846](https://github.com/vypdev/habitat/actions/runs/52355596846) passed 275 of 276 synthetic tests (one macOS-only skip), installed exact Codex `0.181.0-alpha.33` from the npm registry with lifecycle scripts disabled, and completed its package/license snapshot. The test-only Bubblewrap probe then stopped before App Server execution because the harness omitted its synthetic expected-version variable from its allowlist. No RPC, auth, model, inference, or HA access occurred; cleanup passed. The runner did not enforce process-level egress isolation. A local harness correction and regression assertion now include that variable; the focused module passed 38/38 and the full local suite passed 275/276 with one macOS-only skip. The one-shot alpha approval is consumed; no runtime retry is authorized by this record. See the [sanitized result](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52355596846.json).

Manual x64 run [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) later passed the corrected alpha startup probe on a native Linux x86_64 `vypdev` runner. The exact `0.181.0-alpha.33` package was resolved only from `registry.npmjs.org` with lifecycle scripts disabled; Node `24.20.0`, npm `11.19.0`, Bubblewrap `0.11.1`, and the seven-record package graph were captured. The probe sent only initialize, initialized, and ephemeral thread/start, confirmed five synthetic tool schemas, and passed all 41 projected checks. No provider auth, model catalog, turn, tool child, HA, or household data was used; runner process egress was not isolated. Cleanup passed. This is startup and workflow evidence only; it does not qualify all child isolation, change the stable pin, or close F0. See the [sanitized result](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52591229626.json).

The manual-only nested Bubblewrap diagnostic now compares a fixed `unshare --user --map-root-user /usr/bin/true` probe on the host and inside the outer boundary, and records three fixed namespace-policy sysctls as bounded integers. It keeps only fixed result categories, signatures, and errno labels; it makes no Codex, auth, model, HA, or external network request. This is a cause-finding diagnostic, not child or deployment qualification.

Manual-only diagnostic run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on head `835e25759a917788a56189ea303b30e1946ff391` passed the 282-test native Linux x86_64 synthetic suite (281 passed, one macOS-only skip) and the host-versus-nested Bubblewrap probe. Only the nested-namespace input was enabled; alpha, license, SSH identity, and HA SSH jobs were skipped. The new report records bounded host and inner sysctl values plus fixed `unshare` and Bubblewrap result projections; no raw output is retained. It used no Codex, provider auth, model, inference, HA, or external network, and made no host-policy change. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual workflow dispatch [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) on head `dd881232478dc31e70ef15e625994d5434e02dd7` passed the synthetic suite and the one approved Codex `0.181.0-alpha.33` native x64 initialize/initialized/thread-start probe. The alpha job installed from `registry.npmjs.org` with lifecycle scripts disabled, recorded the seven-record package graph, supplied the five synthetic broker schemas, and passed 41 selected outer-Bubblewrap checks. It used no provider authentication, model catalog, turn, tool child, HA request, or household data; runner process egress was not isolated. All other optional jobs, including HA SSH, were skipped and cleanup passed. This is a bounded startup result, not child or deployment qualification; the stable pin is unchanged and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json).

The official source comparison at [`0eeaeab`](https://github.com/openai/codex/commit/0eeaeabf4ced1aa1cc7c82bb8c6176ea6311c671) found an alpha-only Bubblewrap change for guarded skipping of masks for some missing `deny_read` paths. Subsequent one-shot alpha startup probes passed, but the earlier stable x64 `namespace_setup` failure remains unexplained at runtime: no exact denied path or errno was captured; stable run 52325691325 and alpha pass 52591229626 both recorded ubuntu-runner-3; later alpha pass 52613192760 recorded ubuntu-runner-2. The same-runner-name result is not a controlled same-host A/B because no host fingerprint or matched environment snapshot was captured, and the probes did not isolate the changed code path. This comparison does not establish a stable runtime fix or qualify child isolation. See the [sanitized source comparison](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).
