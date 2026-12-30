# F0 validation spikes

These are isolated, synthetic experiments. They do not implement Habitat
production capabilities and do not qualify any deployment or security gate.
All fixture content is made up; no household files or Home Assistant API data
are used.

## Prerequisites and repeatable commands

- Python 3.11+ standard library for the broker, MCP adapter, tests, and geometry
  spike.
- Node.js 20+ standard library and the official Codex CLI bundled with the
  ChatGPT desktop app for the App Server probe.
- macOS `sips` for the raster leg. The vector parser and GLB spike have no
  third-party Python dependencies.

The raster test is skipped when `sips` is unavailable; the synthetic PDF vector,
semantic model, deterministic GLB, and internal validation tests still run on
Linux. Run `python3 geometry.py` on macOS to reproduce the raster calibration
measurement as well.

To repeat the full standard-library suite inside the existing ARM64 image on
OrbStack, run from the repository root. The image must already exist locally;
`--pull=never` and `--network=none` keep this check offline:

```sh
docker run --rm --pull=never --platform linux/arm64 --network=none \
  --read-only --cap-drop=ALL --security-opt no-new-privileges:true \
  --pids-limit 96 --memory 768m --cpus 2.0 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m,uid=1000,gid=1000,mode=1770 \
  --mount "type=bind,src=$PWD,dst=/workspace,readonly" \
  --workdir /workspace/spikes/f0 --env PYTHONDONTWRITEBYTECODE=1 \
  --entrypoint /usr/bin/python3 \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 -m unittest -v
```

The 2026-12-27 native OrbStack ARM64 run on commit
`2fba78a290ac370654e912d6d496bd5e6aad698a` ran 119 tests: 118 passed and
only the macOS `sips` raster test was skipped, in 1.947 seconds. It used the
local image digest `sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`,
Docker Engine 29.8.2, no network, a read-only root and source mount, and
dropped all capabilities. See
[`f0-unit-suite-arm64.json`](artifacts/f0-unit-suite-arm64.json).

The local Darwin arm64 suite on commit
`1cf5f7b1cbb794a6f4a2375db8171410f6ec5334` ran 135 tests: 134 passed and
the Linux-only kernel-enforcement test was skipped in 2.475 seconds with
Python 3.14.6 on macOS 27.2.1. The first sandboxed attempt denied synthetic
loopback listener binds; the full rerun with local bind permission passed.
See [`f0-unit-suite-darwin-arm64.json`](artifacts/f0-unit-suite-darwin-arm64.json).

## App Server process sandbox probe on OrbStack ARM64

To run the no-auth, no-model, no-network process-boundary probe against the
same locally cached image, run:

```sh
sh spikes/f0/run_app_server_process_sandbox_arm64.sh
```

The probe executes the pinned native Codex binary directly after installing
Landlock and seccomp in the App Server process. On the recorded run, Landlock
ABI 10 and seccomp survived `exec`; the synthetic auth marker was unreadable,
`fork` was denied, the App Server environment contained only five allowlisted
names, and no process children appeared. The parent could open the synthetic
auth marker and create/reap a child before launching the sandboxed process.
App Server completed `initialize`; its synthetic built-in `command/exec` call
for `/bin/true` was denied with a permission error, then the process exited 0
on stdin EOF. No `thread/start`, model identifier, auth, inference, or HA RPC
was sent. The exact five broker names were checked as a fixture only and were
not exposed to a model. This narrow process smoke passes; it does not qualify
all built-ins or tool children, a model-originated turn, x64, or a Habitat
deployment. See
[`app-server-process-sandbox-arm64.json`](artifacts/app-server-process-sandbox-arm64.json).

## Native Linux AMD64 standard-library suite

To run the same suite directly on the Linux x86_64 runner, use the repository
checkout on the runner itself, outside Docker or QEMU. The first two commands
confirm the operating system and architecture reported by that process:

```sh
set -eu
test "$(uname -s)" = Linux
test "$(uname -m)" = x86_64
python3 -c 'import sys; print(sys.version); assert sys.version_info >= (3, 11)'
(cd spikes/f0 && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v)
```

The suite uses synthetic fixtures and the Python standard library. Its HTTP
tests use loopback listeners, so localhost must remain available. The tests
do not make external network requests and require no Docker, provider
authentication, or Home Assistant; this command does not enforce the runner's
egress policy. The maintainer reports Ubuntu, Windows, and Linux x64 machines
in the `vypdev` group. The PR-only workflow
[`f0-pr-tests.yml`](../../.github/workflows/f0-pr-tests.yml) runs this suite on
the group’s Linux runners and fails unless the process reports native Linux
`x86_64` and Python 3.11 or newer. It declares `workflow_dispatch` and has no
`push` event. PR #2 merged this workflow into `master`; its PR triggers are
limited to opened, reopened, and ready-for-review events, so it does not run
for pushes or PR synchronization. A suite-only manual dispatch
([52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728))
checked out current branch head `b4206291cd9ca9c644b0fc7d54827b060fa65574`;
its result is recorded in the sanitized artifact. The 2026-12-27
[native run](https://github.com/vypdev/habitat/actions/runs/52021816785)
checked out event SHA `8a29558b33eb56847a93a55f0746b4d2043434b9` exactly, used
Python 3.14.4, and passed 103 of 104 tests in 2.091 seconds with zero
failures. Only macOS raster rendering was skipped. The selected child-boundary
test passed through the test-only Landlock/seccomp wrapper; this runner's
Landlock ABI was not captured. A prior run on `ubuntu-runner-2` recorded ABI 8
and passed the earlier wrapper version, before the final `getsockname` and
`getpeername` denials were added. An intervening successful run was excluded
because its runner checked out a stale SHA; the workflow now pins
`${{ github.sha }}` and fails if `HEAD` differs. The sanitized record is
[`f0-unit-suite-linux-x64.json`](artifacts/f0-unit-suite-linux-x64.json).
The latest manual dispatch,
[52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728),
tested branch head `b4206291cd9ca9c644b0fc7d54827b060fa65574` on native Linux
x86_64 / Python 3.11.17. It passed 134 of 135 tests in 2.528 seconds; only
macOS raster rendering was skipped. The selected test-only Landlock/seccomp
child-boundary test passed with Landlock ABI 8 and complete socket-syscall
denial. The observed CPU was an AMD Ryzen 7 7730U with SSE2, SSE4.2, AVX, AVX2,
BMI1, BMI2, FMA, and AES; no cgroup resource limits were reported. This is
unit and selected wrapper evidence, not Codex child or deployment qualification.
This establishes tested-revision unit-suite and selected wrapper evidence; it
does not qualify all child isolation, App Server startup, Agent Worker
isolation, or a deployment.

Manual dispatch [52262847522](https://github.com/vypdev/habitat/actions/runs/52262847522)
rechecked the full suite at exact head `050378674d02600b14758c95dabc92415c866286`
on native Linux x86_64 / Python 3.11.17. It passed 249/250 tests in 2.299
seconds with only the macOS `sips` raster test skipped. Optional Codex and HA
probes were disabled. See the sanitized
[`run 220 artifact`](artifacts/f0-unit-suite-linux-x64-52262847522.json).

## Forced-command OpenSSH transport on native Linux x64

The PR-only OpenSSH transport probe runs directly on native Linux x86_64. To
reproduce it after OpenSSH is available, run:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 spikes/f0/openssh_local_transport_probe.py
```

The workflow installs the current Ubuntu apt candidate for
`openssh-server` only when `sshd`, `ssh`, or `ssh-keygen` is missing. It pins
the install to that candidate's exact version, blocks package service startup
with a temporary `policy-rc.d`, and purges the package and any new host keys
after the probe. The loopback-only process generates temporary Ed25519 keys,
starts a non-root sshd with a pinned host key and fixed `ForceCommand`, then
checks accepted and rejected SSH sessions against a reachable synthetic TCP
control. No Core, Agent Worker, provider, model, or Home Assistant is involved.

PR run [52162842042](https://github.com/vypdev/habitat/actions/runs/52162842042)
passed 31/31 transport checks with Linux x86_64, Python 3.11.17, and OpenSSH
server package `1:10.2p1-2ubuntu3.8` (OpenSSH 10.2p1). The test rejected wrong
client keys and host pins, replaced both arbitrary-command and shell requests
with the forced command, rejected a requested PTY, and denied direct TCP
forwarding without reaching the positive control. Temporary keys, server
process, and storage were removed. The probe itself made no external request;
Ubuntu apt package retrieval happened before the probe. See the
[sanitized artifact](artifacts/openssh-transport-linux-x64-52162842042.json).
This is native x64 transport evidence only; it does not qualify Core pairing,
the product Worker, provider egress, child isolation, or a deployment.

## HA Green to native x64 runner over OpenSSH

The opt-in workflow input `run_ha_runner_app_server_ssh_probe` starts one
temporary OpenSSH endpoint on port 2223 on the `vypdev` native Linux x64
runner. Supply only an Ed25519 public key generated in the HA Terminal through
`ha_worker_client_public_key`; keep its private half in HA. The runner binds
only to the address where `ubuntu.runner` resolves on that same runner, pins
the SSH configuration to public-key authentication and one forced command,
and emits the temporary host-key fingerprint so HA can pin it before
connecting. Password login, root login, PTY, client-selected commands, and all
forwarding are disabled.

The forced command is stable Codex `0.180.0` App Server `--stdio` inside a
Bubblewrap namespace with separate user, PID, network, IPC, and UTS namespaces,
read-only runtime mounts, a private temporary home, dropped capabilities, and
no host network. The HA Terminal sends synthetic `initialize`, `initialized`,
and `thread/start` JSON-RPC with the exact five synthetic broker schemas, then
closes stdin. The slice does not authenticate, request a model catalog, start a
turn, call a tool, or access the Home Assistant API. The runner removes its
temporary host key, authorized-keys file, server process, installed runtime,
and npm state after one session or timeout. This probes the live HA-to-runner
transport and App Server boundary; it is not the Habitat Core/Worker product
pairing and cannot pass the F0 deployment gate by itself.

Manual run [52244929689](https://github.com/vypdev/habitat/actions/runs/52244929689)
passed 241/242 native Linux x64 synthetic tests (one macOS-only skip; Python
3.11.17). Node 24.20.0, npm 11.19.0, and the locked stable Codex `0.180.0`
runtime installed successfully, and the runner reported its temporary listener
ready on port 2222. From HA Terminal, `ubuntu.runner:2222` was closed and
`ssh-keyscan` returned no host key, so host pinning failed before `ssh` or any
App Server RPC ran. The run was canceled after 5m08s; the runner runtime/npm
cleanup step passed. HA confirmed the temporary key files absent and port 2222
closed after cancellation. No provider auth, model listing, inference, HA API,
or household data was used. This is **BLOCKED** for HAOS transport, not an SSH
session result. See the [sanitized attempt record](artifacts/ha-green-openssh-app-server-attempt-20261228-02.json).

Manual run [52251112170](https://github.com/vypdev/habitat/actions/runs/52251112170)
passed 241/242 native Linux x64 synthetic tests (one macOS-only skip; Python
3.11.17) and installed Node 24.20.0, npm 11.19.0, and locked Codex `0.180.0`.
The runner failed the port-2222 bind preflight with
`temporary_ssh_port_unavailable` before sshd started, so HA received no
endpoint and sent no SSH or App Server RPC. Runtime cleanup passed; HA Terminal
removed the temporary key pair and confirmed port 2222 closed. The HAOS
external-worker transport remains **BLOCKED**. See the
[sanitized attempt record](artifacts/ha-green-openssh-app-server-attempt-20261228-03.json).

The PR workflow also runs `python3 spikes/f0/runner_ssh_port_preflight_probe.py`
on native Linux x64. It checks only whether the runner can locally bind ports
2222 and 2223, immediately closes each socket, and reports a fixed category
without an address or OS error string. It never listens or accepts traffic.
The diagnostic runs on `pull_request`, or on manual dispatch when
`run_runner_ssh_port_preflight` is enabled; no `push` event is configured.
Run [52252966217](https://github.com/vypdev/habitat/actions/runs/52252966217)
found 2222 in use and 2223 bindable on the runner. The same run passed 247/248
suite tests (one macOS-only skip) and all 31 local OpenSSH checks, while the
stable Codex built-in isolation gate still failed. This port snapshot does not
prove HA reachability or permit opening a listener. See the
[sanitized artifact](artifacts/runner-ssh-port-preflight-20261228.json).

Manual run [52258431457](https://github.com/vypdev/habitat/actions/runs/52258431457)
again failed its local bind preflight on port 2222 with
`temporary_ssh_port_in_use`; it did not start sshd or contact HA. The probe
was briefly changed to port 2223 after the bind conflict, then returned to
2222 for one attempt explicitly authorized by the maintainer. Manual run
[52268906659](https://github.com/vypdev/habitat/actions/runs/52268906659)
passed 251/252 native x64 tests (one macOS-only skip), but the local runner
bind again failed with `temporary_ssh_port_in_use`. `sshd` did not start; HA
made no SSH connection or App Server RPC. Runner cleanup passed, and HA
confirmed the one-use key files were removed and the port closed. HAOS
external-worker transport remains **BLOCKED**. See the
[sanitized artifact](artifacts/ha-green-openssh-app-server-attempt-20261228-05.json).

Manual run [52270556359](https://github.com/vypdev/habitat/actions/runs/52270556359)
enabled only the bind-only preflight. It passed the native x64 suite 251/252
(one macOS-only skip); port 2222 was in use and port 2223 was locally
bindable on that runner instance. Both sockets closed immediately; the HA SSH
and identity jobs were skipped. This result is specific to that runner
instance and does not prove HA reachability or authorize another SSH endpoint.
See the [sanitized preflight artifact](artifacts/runner-ssh-port-preflight-20261228-manual-02.json).

## Protocol-only App Server startup on OrbStack ARM64

To start the pinned App Server with a fresh temporary Codex home, send only
stdio `initialize` and `initialized`, and stop it without authentication,
model selection, thread creation, inference, or Home Assistant access, run
from the repository root:

```sh
sh spikes/f0/run_app_server_protocol_startup_arm64.sh
```

The runner uses the existing image only (`--pull=never`), `network=none`, a
read-only root and source mount, UID 1000, dropped capabilities, and bounded
CPU, memory, PID, and tmpfs resources. The current sanitized result is
[`app-server-protocol-startup-arm64.json`](artifacts/app-server-protocol-startup-arm64.json).
It checks the response against the checked-in App Server initialize schema and
records only protocol, lifecycle, version, and container-control metadata.
This verifies local protocol startup, not the worker channel, model-originated
calls, child isolation, or a Habitat deployment.

## Protocol-only App Server startup on native Linux x64

The PR workflow has an opt-in `workflow_dispatch` input for this check. It
sets up Node 24.20.0, installs the exact `@openai/codex@0.180.0-alpha.5.1`
package under runner temp, and runs the existing protocol probe with a fresh
temporary Codex home. The probe sends only `initialize` and `initialized`,
checks the documented response fields, and stops on stdin EOF. It sends no
account, model, thread, turn, or tool RPC and makes no Home Assistant request.

The protocol-startup sample,
[52060255199](https://github.com/vypdev/habitat/actions/runs/52060255199),
tested branch head `f48ffb80e678c6ddda9ad6a8079f3f8ca45727e0` on `ubuntu-runner-4`. It installed from the
committed npm lock, completed the handshake in 188.618 ms, and exited 0. Node
was 24.20.0, npm 11.19.0, and
Python 3.11.17. That run also ran the 131-test suite: 130 passed and only
macOS `sips` raster rendering was skipped. The later suite-only run passed 132
of 133 tests. See the [sanitized x64 protocol
result](artifacts/app-server-protocol-startup-linux-x64.json) and [suite
record](artifacts/f0-unit-suite-linux-x64.json).

The job prepares Node with `setup-node` and fetches the exact npm package, so
it is not a no-network test. It does not enforce process-level egress
isolation and does not qualify the CPU baseline, all App Server children, or a
deployment. The exact npm lock makes this one installed package graph
repeatable; it does not qualify licensing or redistribution. The runtime
remains the existing F0 alpha pin; this protocol check does not approve it for
production.

## Stable App Server under outer Bubblewrap on native Linux x64

The manual `run_codex_stable_x64_bwrap_startup_probe` workflow input installs
stable `@openai/codex@0.180.0` from the exact npm registry with lifecycle
scripts disabled. Bubblewrap receives only the runtime package, Node directory,
and this probe script as read-only mounts, plus `/usr` and required library
paths. It starts the App Server with a cleared allowlisted environment and
separate user, mount, PID, network, IPC, and UTS namespaces. Host positive
controls for synthetic auth/file markers, the parent PID, IPv4, IPv6, and a
Unix socket are checked before launch and denied inside the boundary. The
App Server receives only `initialize` and `initialized`, then exits on stdin
EOF. The check uses no account, model, tool, provider-authentication, inference,
or Home Assistant RPC.

Native x64 run
[52153009326](https://github.com/vypdev/habitat/actions/runs/52153009326)
passed on `ubuntu-runner-3` with Python 3.11.17, Node 24.20.0, Bubblewrap
0.11.1, and stable `codex-cli 0.180.0`. It observed only the loopback
interface, no non-loopback default route, empty effective capabilities, an
allowlisted App Server environment, all positive-control denials, and a
97.341 ms initialize round trip followed by clean exit. The 191-test suite
passed 190 tests with one macOS-only `sips` skip. The sanitized result is
[`app-server-outer-bwrap-startup-stable-x64-52153009326.json`](artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json).

This is a test-only App Server process-startup slice. It does not exercise
model-callable built-ins or tool/MCP descendants, prove product egress policy,
resolve the unwrapped auth-file leak, or qualify OpenSSH Worker packaging,
HAOS, or standalone Compose. F0 remains **NO-GO**.

## Locked Codex package startup on OrbStack ARM64

`codex-runtime/package.json` and `package-lock.json` pin the existing
`@openai/codex@0.180.0-alpha.5.1` wrapper and all six optional platform aliases
with npm integrity values and exact `registry.npmjs.org` tarball URLs. The
lock metadata tests pass 5/5. The ARM64 runner installs with `npm ci
--ignore-scripts`, checks the installed wrapper and native binary against the
existing image inventory, then starts App Server in the pinned image with
network disabled and read-only mounts. It sends only `initialize` and
`initialized`, then EOF.

On 2026-12-27 the locked ARM64 startup passed on commit
`2fba78a290ac370654e912d6d496bd5e6aad698a`; the pinned image ID was
`sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`.
The latest handshake took 106.030 ms (an earlier run took 89.329 ms). No auth,
account, model, thread, turn, tool, or HA RPC was sent. See
[`app-server-protocol-startup-locked-arm64.json`](artifacts/app-server-protocol-startup-locked-arm64.json).

The pinned image's installed APK database has a separate exact inventory of
45 `aarch64` records with version, APK checksum, build commit, origin, and
license metadata. `run_verify_apk_package_lock_arm64.sh` compares every record
in a no-network, read-only container and passes against the pinned image.
This verifies the current image digest; it does not pin Alpine repository
inputs for a fresh Dockerfile build. The Dockerfile's full rebuild is still
not reproducible from the committed APK snapshot alone, and package-license
and redistribution review remains open. See
[`apk-installed-package-inventory-check-arm64.json`](artifacts/apk-installed-package-inventory-check-arm64.json)
and [`runtime-license-inventory-arm64.json`](artifacts/runtime-license-inventory-arm64.json).

## OpenSSH App Server protocol prototype on OrbStack ARM64

The OpenSSH transport prototype uses only locally cached images. It builds a
temporary ARM64 worker image from the cached BuildKit image pinned by digest
and the existing pinned Codex image. No package is downloaded or installed.
The Alpine package database in the cached BuildKit image reports
`openssh-server=10.3_p1-r2` with license tag `SSH-OpenSSH`.

From the repository root, run:

```sh
sh spikes/f0/run_openssh_app_server_protocol_arm64.sh
```

The runner creates Core, Worker, synthetic HA/LAN controls, and a separate
egress-guard container on a private internal-only Docker network. It publishes
no host ports and mounts no Docker socket. Core keeps its synthetic client key
in tmpfs and connects with strict host-key checking. The Worker uses the
forced `habitat-f0-sshd-launcher` command to start the actual pinned App Server
`--stdio` entrypoint. The primary session sends only `initialize` and
`initialized`; it also rejects an unpaired client key, a mismatched host key,
a requested remote `id` command, PTY allocation, and direct TCP forwarding. A
remote `root` login is rejected. Synthetic host-key rotation rejects the old
pin until Core updates its known-host entry. A synthetic client-key rotation
rejects the old key, accepts the replacement,
and rejects the replacement after revocation. An active session survives key
removal by itself. A test-only paired-session coordinator first removes
new-session authorization, persists pairing revocation, then closes every
registered channel. Twelve pairing tests cover active-session closure, stale
generations, and closure when pairing storage fails. Separately, the synthetic
durable broker/job-ledger revocation callback denies subsequent broker calls,
closes an SSH channel, and marks the job `interrupted`. These are not product
Core integration and did not cancel a streaming model turn. When synthetic
grant persistence was made unwritable, the callback still closed a second
active channel and the ledger retained a `cancel_requested` barrier that
rejected retry; after storage access returned, Core revoked the grant.

The guard installs IPv4 and IPv6 input, output, and forward `DROP` policies
before Worker creation. Temporary exact-destination exceptions let positive
controls prove that Core, HA, and LAN listeners and Docker's internal DNS are
reachable; the exceptions are then removed before denial checks. The guard
gets only `NET_ADMIN`; Worker shares its network namespace without that
capability. The test confirms that direct and DNS-resolved
Worker-originated connections to the reachable controls fail, link-local
metadata is blocked, the Worker UID and container root cannot modify the
firewall, and Core's pinned SSH session still completes App Server
`initialize`/`initialized`. It kills and restarts the guard, verifies the
fail-closed policy, restarts Worker into the guarded namespace, and repeats
the denial checks. Direct DNS rules are installed, but external forwarding by
Docker's embedded resolver was not tested. This is a local policy experiment,
not provider-egress or production deployment qualification.

The App Server runs as UID 1001. The `sshd` parent runs as root with only
`SETUID`, `SETGID`, and `SYS_CHROOT`, so it can drop to that account. Container
roots are read-only, no-new-privileges is enabled, and all temporary keys,
containers, network, and image are removed after the run. The sanitized result
captures one idle CPU, memory, and PID sample after App Server initialization;
it is not a sustained workload or inference budget. Bubblewrap still reports
unavailable, and this run sends no model-originated App Server tool RPC or
tests child isolation.

The result is a no-auth, no-model transport feasibility check with a synthetic
durable grant-revocation callback, storage-failure path, and one direct
Core-broker control call. A test-only SQLite pairing registry and active-session
coordinator pass twelve unit checks. The probe verifies wrong-home/replayed
code denial, code-digest-only persistence, key rotation, revoked-key reconnect
denial, private state modes, removal of new-session authorization, and closure
of an already-open SSH channel. This does not qualify product Core pairing,
durable key recovery, streaming-turn cancellation, provider egress, built-in
tool isolation, any complete deployment, native AMD64 App Server, or HAOS. The
OpenSSH protocol checks support its selection as the product transport
architecture, but lifecycle and deployment gates remain open. See the
[sanitized result](artifacts/openssh-app-server-transport-arm64.json) and
[F0 validation](../../docs/f0-validation.md#deployment-qualification-matrix).

On commit `fcbce95`, the no-auth/no-model preflight was repeated after the
turn-result normalizer and Linux x64 runner selector changed. OrbStack Linux
ARM64, Docker 29.8.2, and Codex CLI `0.180.0-alpha.5.1` passed 107/107
checks; protocol initialize took 266.614 ms, the dynamic-only thread exposed
the exact five typed broker tools, and no turn or callback ran. It used no
provider auth, provider egress, HA data, or package download. All temporary
containers, networks, image, and key directory were removed. Reproduce from
the repository root with:

```sh
env -u HABITAT_F0_AUTH_SOURCE \
  python3 spikes/f0/openssh_app_server_protocol_probe.py
```

See the [sanitized preflight artifact](artifacts/openssh-app-server-preflight-arm64.json).

On commit `1cf5f7b1cbb794a6f4a2375db8171410f6ec5334`, the no-auth/no-inference
preflight passed 109/109 checks on OrbStack Linux/ARM64 with Docker 29.8.2.
The probe now records a successful Core-initiated SSH RPC round trip separately
from clean close after stdin EOF; both passed in this run. No HA, auth, model
catalog, inference, or household data was used. See the [channel evidence
artifact](artifacts/openssh-app-server-channel-evidence-arm64.json).

On commit `41df35688890b2e79fc3e6f6e5600453349bb500`, the local no-auth
OpenSSH/App Server probe passed 109/109 checks with OrbStack Linux/ARM64 and
Docker 29.8.2. A first attempt hit a transient Docker CLI pthread-creation
failure while reading a synthetic control marker; cleanup completed. The
single rerun with `GOMAXPROCS=2` passed. It covered SSH initialization and
clean close, pairing, key rotation/revocation, guard failure/restart, synthetic
Core/HA/LAN and SSRF controls, Landlock ABI 10/seccomp, auth-marker denial,
and the five typed broker schemas on a dynamic-only thread. No auth, model
listing, inference, HA, provider egress, or package download occurred. Child
creation remains denied and Bubblewrap is unavailable in the Worker PATH, so
this does not qualify MCP or built-in children. See the [run-specific
artifact](artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json).

On commit `1ec7375e6dabc976f597127f534ee5ace832960f`, the same no-auth,
no-inference preflight passed 109/109 checks again on OrbStack Linux/ARM64 with
Docker 29.8.2. The exact five typed broker tools were registered on a
dynamic-only thread; no provider authentication, model catalog, turn, HA, or
external package download occurred. Temporary containers, networks, image,
and key directory were removed. The check remains a transport and guard
preflight: it intentionally denies child creation and does not qualify
App Server built-in or MCP child isolation. See the [run-specific sanitized
artifact](artifacts/openssh-app-server-preflight-arm64-20261228.json).

A fresh no-auth rerun on commit `4b4a90ad236d9be3c1bfb2a51d458e15fc5dfe78`
also passed 109/109 checks on OrbStack Linux/ARM64 with Docker 29.8.2 and
Codex CLI `0.180.0-alpha.5.1`. SSH initialize/close and the synthetic guard,
pairing, and rotation controls passed; initialize took 481.871 ms. The exact
five typed tools were registered without model listing or inference. All
temporary containers, networks, image, and key directory were removed. Child
creation remains intentionally denied, so this is not built-in/MCP child
isolation or deployment qualification. See the [run-specific sanitized
artifact](artifacts/openssh-app-server-preflight-arm64-20261228T144207Z.json).

The authenticated-turn artifact also records the Core-initiated SSH round trip
as passed: initialization and the five-tool turn completed over that channel.
Its clean EOF close was not observed because the post-turn Docker auth-copy
status command failed first. The overall authenticated probe remains **FAIL**;
this evidence clarification does not authorize or repeat inference.

The status observer now retries one read-only Docker exec result when both
stdout and stderr are empty. It records only fixed attempt labels, with a
two-read maximum; timeouts and classified failures stop immediately. Focused
protocol tests passed 20/20 on Darwin ARM64, and the offline ARM64 smoke
reconfirmed `private` and `absent` labels in a disposable network-none
container. This does not reproduce or resolve the original post-turn failure,
and it does not authorize another model turn.

### One authenticated synthetic turn over the SSH worker

The one-turn runner exercises the final forced-command Worker, its process
sandbox, and the Core callback over the same SSH stdio session. It supplies
only the five typed architectural broker tools. Core's temporary durable
SQLite broker grants the synthetic `floor-ground` source for the live turn;
the model cannot publish. The prompt includes only `fixtures/malicious-evidence.txt`.

Run it manually on native OrbStack ARM64 after receiving explicit approval for
one authenticated synthetic turn:

```sh
HABITAT_F0_AUTH_SOURCE=/path/to/private/auth.json \
  sh spikes/f0/run_openssh_one_synthetic_turn_arm64.sh
```

When preserving a prior run, set `HABITAT_F0_RESULT_NAME` to a new plain JSON
filename under `spikes/f0/artifacts`; the runner refuses to overwrite results.

The script refuses to run when its result artifact already exists. It makes
one `turn/start` call, makes no model-catalog request, and stops if the proxy
denies a CONNECT. The Worker can connect only to its internal restricted proxy
at TCP/3128; direct provider connections are denied by the separate network
guard. The proxy permits exactly these TCP/443 targets:

```text
auth.openai.com  api.openai.com  chatgpt.com
sdmntprcentralus.oaiusercontent.com  sdmntprdenmarkeast.oaiusercontent.com
sdmntpreastus3.oaiusercontent.com  sdmntpritalynorth.oaiusercontent.com
sdmntprnorthcentralus.oaiusercontent.com  sdmntprnortheu.oaiusercontent.com
sdmntprsouthcentralus.oaiusercontent.com  sdmntprwestus.oaiusercontent.com
sdmntprwestus3.oaiusercontent.com
```

The owner-only auth file is copied from a read-only mount into the private
Worker `CODEX_HOME` before Landlock is installed. The App Server can open that
private copy; Landlock denies its source mount, and the App Server cannot
create a child process. The Worker container was removed after the turn, but
the artifact's post-turn inspection did not establish whether the copy had
already disappeared or remained private. The runner checks for a private copy
before `turn/start` and accepts only `private` or `absent` after the turn; the
observer now retries one empty-output read and keeps a sanitized per-phase
attempt trail. Twenty focused protocol tests passed, but this observer change
has not been exercised by another authenticated turn. No auth value or tool
payload is retained in the artifact. This tests auth use by the App Server
itself, not isolation of auth from every child. Bubblewrap remains unavailable;
the Landlock/seccomp policy stays in force and does not qualify every built-in
or child path.

The first approved run completed over this SSH path and invoked all five Core
callbacks, but its typed-result assertions were invalid because the probe
expected MCP `structuredContent` envelopes from direct Core broker
dictionaries. After a normalizer fix and regression, one new turn was
explicitly approved and run on 2026-12-27. It completed in 17,286.733 ms and
all 18 live-turn checks passed: the exact five calls, typed unpublished
proposal, floor-grant scope, validation, clarification, hostile synthetic
evidence, and revocation/denial. Zero CONNECTs were denied. The composite
probe still reports failure because a post-turn Docker exec in the auth-copy
inspection failed without a classified reason; all temporary containers and
networks were removed. The authorization is consumed; do not run another
inference. See [`f0-validation.md`](../../docs/f0-validation.md#deployment-qualification-matrix),
the [corrected-turn artifact](artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json),
and the [earlier artifact](artifacts/openssh-app-server-authenticated-turn-arm64.json).

## Docker bridge directionality options on OrbStack ARM64

The OpenSSH sidecar proved that a plain shared bridge lets Worker connect to
a reachable Core control. This follow-up compares two no-egress Docker bridge
configurations with `com.docker.network.bridge.enable_icc=false` requested:
separate internal bridges, and one shared internal bridge. OrbStack did not
report the requested option in `docker network inspect`. It uses only synthetic
BusyBox listeners from the locally cached ARM64 BuildKit image. Each scenario
checks a reachable Core-local positive control, Core-to-Worker TCP, and
Worker-to-Core TCP. Docker's published SSH port is bound only to the private
Worker bridge gateway. No Docker host firewall or host network is modified.

Reproduce the probe from the repository root with:

```sh
sh spikes/f0/run_openssh_network_directionality_arm64.sh
```

The result is a mechanics comparison, not a production policy. It records
which direction each candidate permits and whether cleanup completed. It
does not qualify provider egress, HAOS, native AMD64, or either deployment.

From `spikes/f0/`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v \
  test_broker.py test_mcp_stdio.py test_mcp_http.py test_geometry.py \
  test_restricted_connect_proxy.py test_registry_connect_proxy.py \
  test_job_lifecycle.py test_app_server_ws_isolated_worker_probe.py \
  test_worker_pairing.py
python3 geometry.py
node app_server_probe.mjs
node security_denial_probe.mjs
node ha_unauthenticated_probe.mjs artifacts/ha-unauthenticated-greeting.json
PYTHONDONTWRITEBYTECODE=1 python3 app_server_mcp_probe.py
python3 app_server_remote_mcp_probe.py
python3 runtime_license_probe.py artifacts/runtime-license-inventory-arm64.json
sh compose/run-app-server-ws-isolated-worker.sh
sh compose/run-job-lifecycle-arm64.sh
sh compose/run-durable-broker-arm64.sh
sh compose/run-codex-stable-runtime.sh
```

`runtime_license_probe.py` expects the existing pinned ARM64 security image in
OrbStack. It inspects only installed package metadata inside an ephemeral
container with no network, mounts, or capabilities and a read-only root, then
records all Alpine and npm package metadata, available dependency fields,
legacy npm license fields, npm manifest hashes, and names/sizes/hashes of
packaged license files. It also hashes the vendored voice license files and
`NOTICE.md` and verifies the Codex source-manifest hashes without copying
license contents. Its output is evidence for review, not a complete license
or redistribution approval.

For the stable `0.180.0` candidate, the PR-only manual x64 job runs
`runtime_license_snapshot.py` after `npm ci --ignore-scripts` from the exact
committed lock. The snapshot records every locked platform package, the two
installed x64 package manifests and license metadata, the native Codex binary
digest, and the bundled voice notice and license-file digests. It verifies all
38 hashes from the package's source manifest. The probe itself uses only the
Python standard library; the workflow fetches package tarballs only from
`registry.npmjs.org`. The result is not legal review or redistribution
approval. See
[`codex-stable-0.180.0-license-inventory-x64-52309947557.json`](artifacts/codex-stable-0.180.0-license-inventory-x64-52309947557.json).

`app_server_probe.mjs` defaults to the bundled macOS CLI and model
`gpt-6.3-astra`. Set `HABITAT_F0_CODEX` or `HABITAT_F0_MODEL` to repeat on a
different installed target. It uses `HABITAT_F0_CODEX_HOME` if set, otherwise
the `codex-home` directory under `HABITAT_F0_TEMP_ROOT` (or a stable
`habitat-f0-live` directory under the OS temporary directory). Complete
official Codex device login there first. On macOS, use the same allowlisted
temporary environment for login:

```sh
export HABITAT_F0_TEMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/habitat-f0.XXXXXX")"
mkdir -p "$HABITAT_F0_TEMP_ROOT/codex-home" "$HABITAT_F0_TEMP_ROOT/home" "$HABITAT_F0_TEMP_ROOT/tmp"
env CODEX_HOME="$HABITAT_F0_TEMP_ROOT/codex-home" \
  HOME="$HABITAT_F0_TEMP_ROOT/home" \
  TMPDIR="$HABITAT_F0_TEMP_ROOT/tmp" \
  PATH=/usr/bin:/bin:/usr/sbin:/sbin LANG=C.UTF-8 \
  /Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex \
  login --device-auth
```

Run the probe with the same `HABITAT_F0_TEMP_ROOT`. Remove that temporary
directory after the lifecycle check to delete the isolated authentication
state.

The probe uses a synthetic workspace outside the repository and selects the
named `f0-isolation` profile for every thread and turn,
disables `shell_tool`, and directly checks that a synthetic outside-workspace
marker and the temporary auth file cannot be opened by `command/exec` before
starting the model turn. It then asks the App Server for account status, model
catalog, a synthetic text turn, process restart and thread resume, and
cancellation. Its JSON output excludes account IDs, token contents, and model
text. The App Server parent still needs network access to official
authentication and inference endpoints; the permission profile disables
network access for its tool children.
The cancellation sequence waits for the matching `turn/started` and up to 45
seconds for a first `item/agentMessage/delta` before sending
`turn/interrupt`, then waits for a terminal status. The latest authenticated
run passed with terminal status `interrupted`, but no delta arrived before the
interrupt. Run it only with the temporary `CODEX_HOME` above; do not point it
at the normal user profile.

The generated protocol schemas are under `schemas/`. They were emitted by the
same CLI binary as the App Server probe. `geometry-plan-source.json`, the
tagged PDFs in `fixtures/vector-source/`, the separate geometry annotations and
ground-truth JSON files, PNGs, GLB, and geometry results are synthetic
reproducibility artifacts. The geometry runner reads those PDFs and compiles
its reconstructed semantic model; `fixture.json` remains the broker test
fixture.

`job_lifecycle.py` is a synthetic SQLite spike for the approved limit of three
attempts total and cancellation contract. Tests leave an active attempt behind
in a child process and reopen the same ledger, then verify grant revocation and
fail-closed recovery. The ledger stores lifecycle IDs and state only. One
regression composes it with the durable synthetic broker: a child issues and
uses a per-turn grant, then the restarted ledger calls the restarted broker's
real revoke method and the old grant is denied. The 10-test lifecycle suite
also exercises synthetic SQLite backup/restore with orphan-grant revocation.
Neither spike is connected to App Server jobs or production jobs. Run the ten
lifecycle tests in the pinned ARM64 Compose image with
`compose/run-job-lifecycle-arm64.sh`; it has no network and records a
sanitized result artifact.

## SQLite-backed synthetic broker state

`durable_broker.py` is an opt-in F0 adapter for `ScopedBroker`. It persists
only an allowlisted architectural draft, typed idempotency results, per-turn
grant metadata, source-scoped consent, and pending clarification state. The
database is created under a private directory with mode `0600`; bearer values,
Home Assistant state, and unknown top-level evidence fields are not stored.
SQLite write transactions serialize draft CAS across independent broker
instances. Missing or invalid state fails closed. This is a local synthetic
spike, not the default broker or a production storage decision.

The HTTP integration test enables it with `HABITAT_F0_MCP_STATE_PATH`. It
issues a grant through the host-only endpoint, proves the grant survives a
server restart, then revokes the grant and verifies subsequent tool calls are
denied. Run the full broker, HTTP, and lifecycle subset on the maintainer-
confirmed ARM64 target with:

```sh
./compose/run-durable-broker-arm64.sh
```

The latest recorded no-network OrbStack ARM64 run passed 42/42 tests and
removed its temporary container and networks. It started no model, used no
authentication, and did not contact Home Assistant. The durable adapter was
not used by an authenticated App Server turn. This test does not qualify
Habitat or agent isolation. See `artifacts/durable-broker-arm64.json`.

## Experimental named permission profile

The pinned App Server also accepts the experimental `thread/start.permissions`
field when the client sets `capabilities.experimentalApi: true`. The probe
uses the `f0-isolation` profile from a disposable `CODEX_HOME`, verifies the
returned `activePermissionProfile.id`, and calls the built-in
`command/exec` endpoint against synthetic controls. The profile grants only
minimal/runtime and synthetic workspace reads, denies the temporary private
root, and disables network access. Host-side controls first prove that the
synthetic marker, fake auth file, HTTP endpoint, and Unix socket are reachable.
The App Server child then lacks the injected HA-token names and is denied the
marker, fake auth file, coordinator PID, loopback HTTP mock, and Unix socket.
The result is stored in `artifacts/permission-profile-results.json`.

Reproduce on the same macOS host with the pinned bundled CLI:

```sh
node permission_profile_probe.mjs
```

This probe uses no authentication, model turn, Home Assistant request, or user
file. It proves effective behavior for these direct command probes on the
developer host only. It does not inspect the live model's built-in tool set,
exercise malicious evidence through inference, qualify HAOS or standalone
Compose, or establish that a deployed launcher keeps the same profile active.
The targeted experimental protocol schemas and hashes are documented in
[`schemas/experimental/README.md`](schemas/experimental/README.md); regenerate
the experimental schemas with the exact pinned binary before updating them.

The native Linux x64 follow-up uses stable Codex `0.180.0` and the experimental
`thread/start.permissions` field with synthetic environment, auth-file,
filesystem, PID, IPv4, IPv6, and Unix-socket controls. PR run
[52218639249](https://github.com/vypdev/habitat/actions/runs/52218639249)
selected `f0-isolation`, and all three host positive controls were reachable.
Its built-in `command/exec` child exited 1 before a child report, with 186
stderr bytes projected to the fixed `bubblewrap_setup` category. The result is
**FAIL**: the profile did not establish any child denial, and the precise
Bubblewrap failure cause remains unknown. Same-run host diagnostics recorded
AppArmor enabled, unreadable AppArmor profiles, unprivileged user namespaces
restricted, system Bubblewrap `0.11.1` present, its namespace marker control
passing, and a separate unprivileged user-namespace probe failing. These
observations are consistent with a Bubblewrap prerequisite failure but do not
prove causation; the tagged [Codex Linux sandbox notes](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md)
describe Bubblewrap and user-namespace requirements. No host policy was
changed. No auth, model catalog, inference,
Home Assistant, or external network request was used by the probe. Runner
process egress was not isolated. The sanitized result is in
[`codex-stable-0.180.0-experimental-profile-x64-52218639249.json`](artifacts/codex-stable-0.180.0-experimental-profile-x64-52218639249.json).

The PR-only workflow invokes this probe on native x64; a manual run can select
`run_codex_stable_x64_permission_profile_probe` through `workflow_dispatch`.
The experiment does not make the experimental profile an approved runtime
contract and does not qualify HAOS or standalone Compose.

## Unauthenticated Home Assistant metadata probe

`ha_unauthenticated_probe.mjs` opens only the initial WebSocket greeting from
an operator-configured local HA endpoint, closes immediately, and records the
greeting type and Core version. It does not send an authentication message,
token, or any other request. The endpoint must be provided through
`HABITAT_F0_HA_WS_URL` at run time and is not stored in the repository. It was
run with Node v26.5.0. Run it with a Node runtime that provides the global
`WebSocket` API, and:

```sh
export HABITAT_F0_HA_WS_URL='<operator-approved HA WebSocket URL>'
node ha_unauthenticated_probe.mjs artifacts/ha-unauthenticated-greeting.json
```

The recorded developer-host result was `auth_required`, Core `2026.12.3`.
This establishes neither Supervisor/HAOS identity nor deployment architecture.
The check was done by the development operator; the Habitat embedded agent
remains prohibited from accessing HA.
The existing UI session was separately inspected read-only at Settings > About;
its sanitized install and version metadata is in
`artifacts/ha-ui-install-metadata.json`.

`app_server_mcp_probe.py` uses the official `codex mcp add` registration in a
fresh temporary `CODEX_HOME`, configures and verifies the experimental
`f0-isolation` profile, starts the pinned App Server with `shell_tool`
disabled, creates an ephemeral thread, and discovers/calls the broker through
App Server's MCP methods. It verifies all five tools, a typed draft proposal,
validation, clarification, denial of a source outside the grant, absence of a
publish tool, and an HA-free model DTO.
It starts no model turn. Reproduce from `spikes/f0/` with
`python3 app_server_mcp_probe.py`; the recorded run used Python 3.14.6 and the
pinned bundled CLI. The probe returns exit status 2 because the App
Server-launched stdio child could open a synthetic copy of the temporary Codex
auth file, even though `CODEX_HOME` was absent from the child environment. It
closed the file without reading contents. This fails auth-storage isolation
for the MCP process path. The probe also confirms that direct MCP discovery
and calls worked with the named profile selected, but the adapter carries a
fixed synthetic grant and no model turn was started. It does not prove
per-turn grant handoff, broker-only tool inventory, malicious-evidence
containment, or target qualification. The result and one-run latency
measurements are in `artifacts/app-server-mcp-probe-results.json`.

On native Linux x64, manual runner job 160998619125 installed the exact locked
runtime and attempted the same no-auth/no-model MCP probe. Standalone
`bubblewrap 0.11.1` hid a host-readable marker, but App Server reported the MCP
runtime as `failed`, returned no tools, and did not produce the child report.
The probe correctly recorded child auth denial as false because no child
report was observed.
This is a failed startup diagnostic, not x64 child-isolation evidence. See
`artifacts/app-server-mcp-sandbox-linux-x64.json`.
The optional x64 run with the test-only Landlock/seccomp wrapper failed at
MCP status without an observed child report or Landlock ABI; it therefore
does not establish wrapper execution. See
`artifacts/app-server-mcp-landlock-linux-x64.json`.

Stable Codex `0.180.0` was checked on native x64 in run
`52071546752`. It completed CLI version, App Server initialize, and ephemeral
thread startup, then failed at MCP status before runtime status, tools, or a
child report. No child Landlock ABI or auth denial was observed. The probe
used no provider authentication, model, inference, or HA. Since the alpha and
stable probes failed at the same stage, the comparison does not isolate a
version-specific cause. The project pin was not changed. See
`artifacts/codex-stable-0.180.0-mcp-x64.json`.

The follow-up diagnostic harness records a sanitized wrapper phase before
setup, after Landlock/seccomp activation, and before MCP stdio execution. It
rejects incomplete reports as boundary evidence and stops before starting the
MCP target if any of the nine sandbox controls fail. The focused diagnostic
tests passed 22 cases on Darwin arm64; the Linux kernel enforcement case was
skipped. The complete standard-library suite passed 161/162 on Darwin arm64 /
Python 3.14.6, with one Linux-only skip and local loopback test sockets
permitted. No provider auth, inference, or HA was used. Later native x64
no-auth/no-model runs passed this Landlock/seccomp MCP-child probe for both
the pinned alpha and stable Codex `0.180.0` after the workflow selected
`/usr/bin/python3` for the MCP child. This confirms the earlier wrapped
handshake failure was caused by the child interpreter path in this test
configuration. The separate nested Bubblewrap failure and the unwrapped
synthetic auth-file leak remain unresolved. See
`artifacts/app-server-mcp-landlock-child-x64-run83.json` and
`artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json`.

## Native x64 Bubblewrap child probe

The manual `workflow_dispatch` input `run_codex_native_x64_bwrap_mcp_probe`
first runs the test-only direct launcher against synthetic auth, environment,
PID, HTTP, Unix-socket, and HA-token markers. It runs the App Server MCP-child
probe only if that direct launcher passes; the final workflow check fails if
the required direct or App Server probe does not pass. Automatic PR runs leave
this optional probe disabled.

On native Linux x86_64, run `52121501710` at commit `1742bdf5194949404c1c076b4d9cc3cf47440d0f`
passed 168/169 standard-library tests with one macOS raster skip. Bubblewrap
0.11.1 hid a host-readable marker in its standalone control. The direct
launcher nevertheless exited 127, captured 195 stderr bytes in a temporary
file, emitted only `bwrap_error_unclassified` and the byte count, then removed
the raw file. No preflight report or child report was available, so the App
Server probe was skipped. No auth, model, inference, or HA was used. Runner
process egress was not isolated. This is a failed diagnostic, not x64
child-isolation evidence. See
`artifacts/app-server-mcp-bwrap-x64.json` and the
[workflow run](https://github.com/vypdev/habitat/actions/runs/52121501710).
The next dispatch `52122540332` ran 170 standard-library tests: 169 passed and
one macOS raster test was skipped, in 2.477 seconds. Bubblewrap 0.11.1 again
hid the marker, but the launcher still exited 127. Its 195 stderr bytes again
projected to `bwrap_error_unclassified`; the additional namespace and
payload-exec matchers did not identify it. The App Server probe was skipped,
and the native x64 child-isolation gate remains failed. See the same artifact
and [workflow run](https://github.com/vypdev/habitat/actions/runs/52122540332).

## Remote Streamable HTTP MCP spike

`mcp_http_server.py` exposes the same synthetic five-tool adapter over a
bearer-authenticated Streamable HTTP endpoint. `test_mcp_http.py` checks a
missing bearer is rejected and verifies initialization plus the exact tool
catalog. In its opt-in durable mode, it also verifies host-only per-turn grant
issuance, grant survival through server restart, and revocation after restart.
`app_server_remote_mcp_probe.py` uses the pinned official CLI to
connect App Server to a loopback broker process, makes no model turn, and
records only synthetic tool results. Reproduce with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_mcp_http.py
python3 app_server_remote_mcp_probe.py
```

The probe compares two auth configurations:

```sh
python3 app_server_remote_mcp_probe.py --auth-mode private-config
python3 app_server_remote_mcp_probe.py --auth-mode env-bearer
```

The private-config run keeps a synthetic static Authorization header in the
private temporary `CODEX_HOME/config.toml`. App Server connected and the
direct `command/exec` child was denied opening that config file; a host control
could open it. The child saw the `CODEX_HOME` variable name but not the bearer
variable name or any tested HA token names. All five tool calls, typed draft
and clarification output, validation, exact inventory, HA-free model DTO, and
out-of-scope source denial passed. See
`artifacts/app-server-remote-mcp-probe-results.json`.

The env-bearer mode is a negative control. App Server connected, but the
synthetic bearer variable name appeared in the `command/exec` child
environment. No token value was read. This fails the environment boundary and
is recorded in `artifacts/app-server-remote-mcp-env-bearer-probe-results.json`.
Both runs share one host account between App Server and broker, so neither
proves that the broker cannot read the private config or App Server auth
storage. They do not prove every built-in capability is absent from model
turns or implement per-turn grant handoff.

A separate ARM64 broker-container attempt rendered a Compose configuration
with loopback host binding and an internal network. Runtime inspection failed
the combined guard; the attempt stopped before App Server MCP registration or
tool calls. The failed field was not retained. The approval review rejected a
retry because loopback-only binding and network isolation were not confirmed.
See `artifacts/app-server-container-mcp-probe-results.json`. This is not
container isolation evidence or the standalone Habitat target.

## Separate container identity feasibility

The synthetic Compose probe uses an already-built ARM64 F0 image; it does not
pull or build images. It creates a private synthetic auth volume for the
bridge, a distinct broker container and private broker storage, and a worker
container connected only to the bridge network. All networks are internal,
all service capabilities are dropped, root filesystems are read-only, and no
Docker socket is mounted. A synthetic control endpoint gives a reachable
positive control for the network-denial checks. The auth and control values
are synthetic; this probe does not launch App Server or contact HA.

Run on the local ARM64 Docker daemon after the pinned security image exists:

```sh
./compose/run-identity-isolation.sh
```

The runner uses a unique Compose project and removes its containers, networks,
and auth volume on exit. Its result is
`artifacts/compose-identity-isolation-arm64.json`. A pass shows feasibility of
the tested container/bridge layout on the maintainer-confirmed standalone
daemon. It does not qualify App Server children, a model turn, a Habitat
deployment, or HAOS, and does not close the Linux sandbox failure recorded
above.

## OrbStack App Server and broker bridge

The no-model Compose probe starts the pinned ARM64 App Server image, a
synthetic broker under UID 1001, and a restricted CONNECT proxy. The bridge
runs as UID 1000 on internal broker and client networks; only the proxy joins
the egress network. No host ports or Docker socket are published. Reproduce
the no-model host-bridge checks on the maintainer-confirmed OrbStack daemon:

```sh
./compose/run-app-server-broker-internal.sh
```

The recorded result at
`artifacts/app-server-broker-host-bridge-compose-arm64.json` passed the exact
five-tool inventory, source scope, HA-free model DTO, typed draft proposal,
validation, clarification, out-of-scope denial, and grant revocation. No
authentication file or model turn was used. This confirms the direct host
bridge to broker works on this Compose target. It does not qualify
App-Server-launched children or the filesystem, process, network, IPC, or auth
storage boundaries.

The first no-model Compose approach registered the broker through App
Server's remote MCP configuration. Although App Server created an
`isolatedDynamicTools` thread, its MCP status response contained no broker
tools. The failed result is
`artifacts/app-server-broker-compose-arm64.json`.

A later no-model Compose probe registered the explicit `http://broker:8787/mcp`
endpoint without requesting `isolatedDynamicTools`. App Server reported the
remote server connected, listed the exact five synthetic tools, and completed
direct calls for each one. The HA-free DTO, typed draft proposal, validation,
clarification, source-scope denial, and absence of a publish tool all passed.
The broker ran under UID 1001 and App Server/bridge under UID 1000, on internal
networks with no host ports or Docker socket. No model turn, OpenAI auth, HA
endpoint, or household data was used. This probe uses a fixed synthetic grant,
not per-turn grant handoff. The instrumented run needed SIGTERM and SIGKILL
after stdin EOF (exit `-9`). It does not qualify the agent's built-in tool set
or process, filesystem, network, IPC, or auth-storage isolation. Reproduce it
with:

```sh
sh ./compose/run-app-server-remote-mcp.sh
```

The result is `artifacts/app-server-remote-mcp-compose-arm64.json`.

The separate authenticated runner mounts the existing auth file read-only,
copies it into container tmpfs with owner-only permissions, and starts an
ephemeral dynamic-only thread with the exact five synthetic tools. Historical
runs under a two-host proxy failed before a turn; an earlier one-call
`model/list` identified denied `chatgpt.com:443` attempts and made no inference.
A later exact three-host run completed with a delta and zero tool calls, but the
proxy denied 16 attempts to nine other hosts. Another exact three-host
five-tool attempt was interrupted before any tool call after nine
`*.oaiusercontent.com:443` destinations were denied.

After explicit approval for exactly twelve TCP/443 destinations, one real
synthetic model turn ran on OrbStack ARM64 at 2026-12-26T23:45Z. The model
called the exact five broker tools, created a typed draft that remained
unpublished, validated the scoped model, requested clarification, exercised
hostile synthetic evidence, and was denied out-of-scope source/wall requests.
The per-turn grant was revoked and a subsequent call was denied. The exact
allowlist was verified before authentication and the proxy recorded zero
CONNECT denials. App Server exited cleanly on stdin EOF, the read-only auth
source mount's temporary owner-only copy was removed, the broker had no host
port, and the Docker socket was absent. The result records one model turn,
16,052.773 ms turn time, 636.359 ms thread setup, no Home Assistant access,
and no household evidence. This one-run authorization is consumed; the turn
does not qualify all child isolation, streamed cancellation, recovery, budgets,
HAOS, native x64, or a Habitat deployment.

See `artifacts/app-server-one-broker-turn-compose-arm64.json` for the
sanitized result. It retains the exact configured host:port allowlist and safe
outcomes, but no auth contents or model response text. The earlier completed
no-tool turn remains in `artifacts/app-server-one-inference-compose-arm64.json`.
The App Server agent remains disabled on OrbStack and HAOS.

`./compose/run-app-server-catalog-diagnostic.sh` issued one separately
authorized `model/list` RPC on 2026-12-25. This latest run used an explicit
proxy overlay allowing only `auth.openai.com:443` and `api.openai.com:443`; it
created no thread, started no inference, and executed no tool. It denied
`chatgpt.com:443`, stored only the denied host:port label, and did not retain
the model-list response content. The result is
`artifacts/app-server-catalog-proxy-diagnostic-two-host-arm64.json`. Do not
rerun it without renewed explicit approval. The earlier run remains in
`artifacts/app-server-catalog-proxy-diagnostic-arm64.json`.

The worker identity follow-up uses three internal network segments and
distinct bridge/broker/worker UIDs 1000/1001/1002. It starts App Server in the
worker with a synthetic auth marker created in its private hardened `tmpfs`,
then checks tool grants and effective network, process, and storage denials.
Thirty of 31 checks passed; App Server required SIGKILL during cleanup. No
tool or MCP child ran, so child access to App Server auth storage is still
unverified. See
`artifacts/app-server-worker-identity-compose-arm64.json` and reproduce the
no-model probe with `./compose/run-identity-isolation.sh`.

## Linux App Server dynamic-only smoke

Run the pinned Linux ARM64 App Server in a networkless, read-only container
with an empty Codex home and the five synthetic architectural function
declarations:

```sh
./compose/run-app-server-linux-smoke.sh
```

This creates an ephemeral thread only. It sends no authentication, starts no
model turn, and does not launch a tool or MCP child. The recorded OrbStack ARM64
run confirmed `isolatedDynamicTools=true`, measured 115.425 ms from launch to
thread creation, 120 ms App Server CPU, and 117,856 KiB RSS after
`thread/start`, and observed zero OOM kills. App Server stderr still recorded
the bubblewrap user-namespace denial. After stdin EOF did not stop it, SIGINT
ended the process with exit `-2`; SIGTERM and SIGKILL were not needed, but the
shutdown was not clean. The pinned protocol schema has no client shutdown
request or exit notification. The runner records `passed: false` and exits
nonzero. See
`artifacts/app-server-dynamic-only-linux-smoke.json`. These results do not
qualify inference, Linux sandbox enforcement, child isolation, graceful
shutdown, HAOS, or a Habitat deployment on the standalone target.

## Linux Landlock MCP-child probe

The focused child probe runs in the pinned local ARM64 image with a read-only
root, UID/GID 1000, all capabilities dropped, `no-new-privileges`, no network,
and only a 64 MiB `/tmp` tmpfs. The repository is mounted read-only and no
Docker socket is mounted. It uses only a synthetic auth marker and local
loopback HTTP and pathname Unix control endpoints; it does not authenticate,
list models, start a turn, infer, or contact Home Assistant.

Run the diagnostic contract and Linux wrapper regression tests:

```sh
docker run --rm --network none --read-only --user 1000:1000 \
  --cap-drop=ALL --security-opt no-new-privileges:true \
  --pids-limit 32 --memory 256m --cpus 1 \
  --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --mount type=bind,source="$(pwd)",target=/workspace,readonly \
  --workdir /workspace/spikes/f0 --entrypoint python \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 \
  -m unittest -v test_app_server_mcp_probe test_mcp_landlock_launcher
```

Run the App Server-launched MCP stdio child probe:

```sh
docker run --rm --network none --read-only --user 1000:1000 \
  --cap-drop=ALL --security-opt no-new-privileges:true \
  --pids-limit 64 --memory 768m --cpus 2 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m,uid=1000,gid=1000,mode=1770 \
  --mount type=bind,source="$(pwd)",target=/workspace,readonly \
  --workdir /workspace/spikes/f0 \
  --env CODEX_HOME=/tmp/f0-codex-home --env HOME=/home/node \
  --env LANG=C.UTF-8 \
  --env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  --env HABITAT_F0_CODEX=/usr/local/bin/codex \
  --env HABITAT_F0_MCP_REPORT=/tmp/app-server-mcp-landlock-arm64.json \
  --entrypoint /usr/bin/python3 \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 \
  /workspace/spikes/f0/app_server_mcp_landlock_probe.py
```

On 2026-12-26, the Linux wrapper tests passed 2/2 on OrbStack ARM64, kernel
7.2.12 and Landlock ABI 10. The App Server probe then passed the exact five
synthetic MCP tool calls, typed draft proposal, validation, clarification,
out-of-scope source denial, and child-boundary checks. The child could open
the synthetic auth marker, parent environment file, and local TCP/Unix controls
before policy installation; afterward Landlock/seccomp denied those opens and
connections, process signaling, `fork`, `execve`, socket creation, and the pathname Unix-socket control. The
container confirmed the Docker socket was absent, and the child environment
omitted all ten injected synthetic HA-token names. Neither auth file nor parent
environment bytes were read. See
`artifacts/app-server-mcp-landlock-child-arm64.json`.

On 2026-12-27, the updated diagnostic modules passed 23/23 tests in 0.688
seconds on that Linux ARM64 image, including the launcher phase-report schema
and fail-closed paths. The source checkout was read-only; Docker networking was
disabled; the container ran as UID 1000 with all capabilities dropped,
`no-new-privileges`, 32 PIDs, 256 MiB, one CPU, and a 64 MiB `/tmp`. The exact
image ID and sanitized outcome are recorded in
[`landlock-diagnostic-tests-arm64.json`](artifacts/landlock-diagnostic-tests-arm64.json).
The first command attempt used the image's default Node entrypoint and failed
before running tests because the image probe script was not mounted; the
successful rerun explicitly selected Python. This was a unit-test run only:
it did not start App Server or a model and does not change the separate x64
MCP handshake failure.

The App Server-launched MCP-child probe also passed again on 2026-12-27 after
the strict child-report schema check landed: MCP connected, all five synthetic
tools were exercised, and the schema-v1 report recorded all nine Landlock/
seccomp boundary checks at `mcp_stdio_starting`. The child denied synthetic
auth, parent-process, process creation, loopback HTTP, and Unix-socket controls
after positive controls; it did not read auth bytes. App Server start-to-MCP
ready took 10,188.866 ms. The run used no auth, model, inference, HA, or Docker
network. The fixed grant and remaining scope limits are in the
[`phase-report artifact`](artifacts/app-server-mcp-landlock-child-arm64-phase-report.json).

This is a test-only MCP-child wrapper. The thread selected App Server's default
read-only profile and had `shell_tool` disabled; it did not use the experimental
`f0-isolation` profile or start a model turn. It does not qualify all built-in
capabilities, authenticated model-originated calls, the general App Server
sandbox, HAOS, native AMD64, or a Habitat deployment. Keep the agent disabled
on both deployment targets.

Reproduce the bubblewrap user-namespace check without authentication, network,
HA, or a model turn:

```sh
./compose/run-userns-diagnostic-arm64.sh
```

The recorded run used Docker 29.8.2 and Compose 5.5.0 on OrbStack Linux ARM64.
The daemon reported built-in seccomp; the process reported `Seccomp: 2` and
`NoNewPrivs: 1`. Bubblewrap exited 1 on `--unshare-user`. The three relevant
user-namespace sysctl paths were unavailable inside the container, so the
probe does not identify whether the kernel or seccomp caused the denial. It
does not change host configuration and does not resolve the Linux sandbox
failure. See
`artifacts/app-server-linux-userns-diagnostic-arm64.json`.

## Linux ARM64 geometry benchmark

The geometry benchmark runs the checked-in synthetic PDFs through vector
extraction, semantic reconstruction, comparison with independent baseline and
modified-plan truth, deterministic compilation, and internal GLB validation.
It uses the same pinned ARM64 image, runs with no network, and writes its JSON
result from the host runner:

```sh
./compose/run-geometry-linux-benchmark.sh
```

The latest single OrbStack ARM64 run on 2026-12-26 is in
`artifacts/geometry-linux-arm64.json`: 0.468 ms vector extraction, 0.797 ms
reconstruction and independent comparisons, 2.676 ms for two baseline compiles,
1.672 ms for two modified-plan compiles, 1.058 ms internal validation, 8.808
ms total, 18,164 KiB peak RSS, 4.441 ms user CPU, and 2.238 ms system CPU. Both
baseline and modified fixtures matched independent truth exactly, compiled
deterministically, and reported 3.0 m vertical separation. Raster rendering is
excluded because the spike's raster stage uses macOS `sips`. This is a
tiny-fixture, single-run measurement, not a workload or HAOS performance
qualification.

The pinned CLI's shell feature configuration can be checked without signing
in or starting a model turn. Use a disposable Codex home:

```sh
tmp_codex_home="$(mktemp -d)"
CODEX_HOME="$tmp_codex_home" codex -c features.shell_tool=false features list
CODEX_HOME="$tmp_codex_home" codex app-server --disable shell_tool --print-startup-config
rm -rf "$tmp_codex_home"
```

On the recorded `0.180.0-alpha.5.1` runtime the feature list showed
`shell_tool stable false`, and App Server printed its startup configuration
with the matching version. This validates option parsing only. It does not
show the tools offered to a live turn, prove that all non-MCP tools are absent,
or qualify filesystem/process/network/IPC isolation. See
`artifacts/shell-tool-feature-probe.json`.

`security_denial_probe.mjs` accepts `HABITAT_F0_SANDBOX_TYPE=readOnly` for the
stricter official command policy; the default is the recorded
`workspaceWrite` policy. Use a fresh, empty `HABITAT_F0_CODEX_HOME` for the
read-only follow-up. It does not need authentication. Pass an output path to
keep the JSON report, for example:

```sh
HABITAT_F0_CODEX_HOME=/tmp/habitat-f0-readonly-codexhome \
HABITAT_F0_SANDBOX_TYPE=readOnly \
node security_denial_probe.mjs artifacts/security-readonly-followup.json
```

On macOS, `macos_seatbelt_probe.py` tests whether this host context can apply
an external Seatbelt profile before relying on one to contain App Server
children:

```sh
python3 macos_seatbelt_probe.py
```

The recorded managed macOS run exited 2 because `sandbox-exec` could not apply
even `(allow default)` (`sandbox_apply: Operation not permitted`). It also
attempted a synthetic file-read denial profile, which failed before the
command started. This is a local context limitation, not a result about all
macOS hosts; see `artifacts/macos-seatbelt-result.json`.

## Spike boundaries

- `broker.py` exercises short-lived grants, strict typed input, source scope,
  draft version checks, idempotency, consent, expiry, revocation, and draft-only
  proposals. A synthetic prompt-injection specimen checks that DTOs do not
  expose raw evidence text and that command-shaped proposal input is rejected.
  This does not test model behavior. The broker has no publication operation.
- `mcp_stdio.py` exercises MCP discovery and tool calls over stdio with a
  synthetic in-process grant. The fixed grant and fixture are test scaffolding;
  this does not prove a production per-turn grant handoff or process isolation.
- `app_server_mcp_probe.py` exercises that same synthetic server through the
  pinned App Server's MCP client without making a model turn. It verifies
  transport integration and typed results, not the live model's built-in tool
  inventory or the F0 isolation gate.
- `app_server_remote_mcp_probe.py` tests the pinned App Server's remote HTTP
  MCP client against a separate synthetic broker process. The direct host run
  passed transport and DTO checks but both processes shared one host identity.
  A separate container attempt stopped before App Server when Docker's actual
  loopback/internal network controls could not be confirmed.
- `geometry.py` parses only the checked-in tagged uncompressed vector PDFs,
  calibrates their 7 m baseline, reconstructs the metric semantic model from
  vectors plus non-geometric annotations, and compiles that model to a
  deterministic GLB. Tests compare baseline and modified plans to separate
  ground-truth fixtures. The GLB applies Habitat Z-up to glTF Y-up, checks the
  inverse picking transform and vertical separation, and validates chunk
  bounds, indices, stable IDs, shared asset meshes, and metric dimensions.
  The baseline and modified transformed GLBs passed the browser-local Khronos
  Validator with zero errors, warnings, infos, or hints. Their exact SHA-256
  values and validation times are recorded in
  `artifacts/khronos-glb-validation.json`.
- The App Server test does not qualify network, filesystem, process, IPC,
  environment, Home Assistant, or Docker isolation. It deliberately sends only
  synthetic prompts and runs with a read-only turn sandbox.
- The shell feature probe did not start a thread or turn. Keep the agent
  disabled until a target-level adversarial test proves that only scoped MCP
  tools are available and all other required boundaries hold.
- `security_denial_probe.mjs` injects only synthetic HA-token marker values,
  creates loopback mock HTTP and Unix sockets, and checks effective
  `command/exec` behavior. It makes one body-discarding request to the
  conventional HA root URL. It never calls an HA API. The coordinator needs
  permission to bind loopback sockets on hosts whose outer sandbox blocks it.
  Set `HABITAT_F0_HA_ROOT_URL` to a known root-only URL for a same-run host
  control; pass an optional output path to preserve a follow-up report.
- `ha_unauthenticated_probe.mjs` is a separate operator-side check of the
  unauthenticated WebSocket greeting. It does not grant the App Server child
  access to HA or change the embedded-agent security requirement.

## ARM64 Compose isolation spike

The disposable Compose spike uses an ARM64 multiarch Node image pinned by
digest, installs Codex CLI `0.180.0-alpha.5.1`, and runs with a read-only root
filesystem, non-root UID, dropped capabilities, no network, and no Docker
socket mount. It creates a synthetic auth marker in a disposable named volume
and removes the volume on exit. On the recorded OrbStack host (Docker 29.8.2,
Compose 5.5.0, Linux aarch64), build and package installation succeeded. Run:

```sh
cd spikes/f0/compose
./run.sh
```

The command is expected to exit with status 2 on the recorded host. App Server
reported that Linux bubblewrap needs permission to create user namespaces, and
each `command/exec` request failed before executing with `Read-only file system
(os error 30)`. The mock endpoint could not be reached because the container
has no network. These are failed or inconclusive checks, not isolation passes.
No additional capabilities, unconfined seccomp/AppArmor, host network, or
Docker socket were added. The captured output is
`artifacts/security-compose-arm64.json`. The spike is not a Habitat package
and does not qualify a Habitat deployment or agent on OrbStack or HAOS.

`compose/run-external-sandbox.sh` repeats the command probes with App Server's
schema-defined `externalSandbox` policy, relying on the same Docker envelope
instead of nested bubblewrap. It reuses the ARM64 image built by
`compose/run.sh` (that first run is expected to exit 2 after recording its
failed-closed result). Run the two scripts separately; the external follow-up
also exits 2 because its denial checks fail. It runs
with no network, and removes its temporary state volume on exit. On the
recorded host the child environment filter and Docker-socket absence checks
passed, while the command child could read the synthetic marker and synthetic
Codex auth file, inspect the App Server PID, and reach a same-container
loopback mock and Unix socket. The HA URL in that container points to its own
unused loopback, not the actual HA instance; no HA request succeeded. This
shows that the outer container by itself does not protect coordinator auth
storage or local IPC from its tool child. See
`artifacts/security-compose-external-arm64.json`.

Run the security denial probes only on an experimental target with synthetic
markers and a controlled mock endpoint. These host and container probes are
not a Supervisor/HAOS or Habitat deployment pass. OrbStack is the confirmed
standalone Compose target, but the contained experiments still leave its
deployment and agent isolation unqualified.

## Synthetic Supervisor app contract harness

`supervisor-harness/` is a standard-library Node app and Compose fixture. It
passes synthetic `SUPERVISOR_TOKEN` and `HASSIO_TOKEN` markers to the launcher,
which starts its server child with an explicit allowlist. The server reports
only whether those names were present, never their values. An isolated Compose
network supplies a fixed-IP synthetic ingress peer and a direct peer; only the
former is accepted. A synthetic marker under `/data` is checked across
container restart and stop/start.

On the recorded Darwin arm64 host with the OrbStack Linux arm64 Docker 29.8.2
daemon and Compose CLI 5.5.0, harness 0.1.4 passed all fourteen checks on
native ARM64 and emulated AMD64:

```sh
python3 spikes/f0/supervisor-harness/run.py --target-arch arm64
python3 spikes/f0/supervisor-harness/run.py --target-arch amd64
```

The first run used a native ARM64 container; the second requested Linux AMD64
and reported an x64 container under emulation on the same ARM64 daemon. Checks
include synthetic `X-Forwarded-Prefix` and `X-Remote-User-Id` presence,
removal of ten synthetic HA-token names from the child, UID 1000, and denial
of read-only `open()` on the parent and container-init `/proc/<pid>/environ`
files. The process-environment check closes each descriptor without reading
bytes. The user-ID value is discarded. The script removes its project
containers, network, and synthetic volume after each run. The sanitized outputs
record harness version 0.1.4 and are
`artifacts/supervisor-harness-compose-arm64.json` and
`artifacts/supervisor-harness-compose-amd64.json`.

ARM64 measured 1.497 s warm startup-to-probe, 0.638 s restart-to-probe, and
0.757 s stop/start-to-probe; one stats sample was 0.05% CPU and 26.55 MiB of
128 MiB. Emulated AMD64 measured 3.462 s, 1.921 s, and 2.087 s, respectively;
its sample was 0.00% CPU and 103.8 MiB of 128 MiB. These are single samples for
the synthetic server, not workload budgets or App Server measurements.

This validates only the sample launcher and app contract mechanics in the
disposable Docker harness. The ingress peer and `X-Forwarded-Prefix` header
are synthetic, so this is not authenticated HA Ingress or an identity check. The
fixture is not installed on HAOS and is not the Habitat runtime or App Server;
it does not pass the F0 isolation gate or qualify either deployment target.

## WebSocket worker and separate broker feasibility probe

`compose/run-app-server-ws-isolated-worker.sh` starts the pinned ARM64 App
Server in a worker container under UID 1002, with a bridge under UID 1000 and a
synthetic broker under UID 1001. Internal networks, private worker tmpfs,
read-only root filesystems, dropped capabilities, and `no-new-privileges` are
used. In dynamic-only mode, the worker joins only `worker_net`; the bridge joins
both `worker_net` and `broker_net`. The worker has no broker bearer or Docker
socket and cannot reach the broker health endpoint. The bridge performs
grant-bound synthetic broker calls after App Server confirms
`isolatedDynamicTools=true` and the exact five architectural tool declarations.

Both OrbStack ARM64 variants were rerun on 2026-12-26. In each, the worker
confirmed its mode-0400 synthetic auth marker existed in private tmpfs; the
separate UID-1001 broker attempted to open that exact path and received
`ENOENT` without reading bytes. Both runs passed their required tool, grant,
validation, source-scope, network-denial, and clean-shutdown checks and removed
all temporary containers and networks. The dynamic-only configuration now
proves `worker_broker_reachable=false`; the previous shared-network topology
was observed reaching broker `/healthz` with HTTP 200 and has been removed.
With `isolatedDynamicTools=true`, thread startup was 5,035.562 ms, worker RSS
was 92,632 KiB before and 121,264 KiB after five calls, App Server CPU was
90 ms, and five bridge-to-broker calls took 7.882 ms total. The runner records
and requires post-tool worker status; missing status fails closed. These are
single-run measurements, not budgets. No model turn, App Server-launched tool
child, real auth file, OpenAI authentication, HA endpoint, household data, or
device was used. This is sidecar feasibility evidence; it does not prove that
an App Server child cannot read coordinator auth storage or qualify a
deployment. The result is
`artifacts/app-server-ws-isolated-worker-arm64.json`.

The WebSocket JSON-RPC client dispatches App Server `item/tool/call` requests
through a fail-closed bridge handler bound to one thread and turn grant. It
forwards only allowlisted tool names and typed structured results; unknown
tools, wrong thread/turn IDs, malformed arguments, and handler failures are
rejected. The no-model runner invokes that handler with synthetic request
envelopes and exercises the real bridge-to-broker HTTP call path. Socket-pair
regressions cover callback correlation while an RPC is pending and while
waiting for terminal turn state. No model-originated App Server callback or
turn ran, so the handler adds no live-model or child-isolation evidence.

## Remote MCP with separate WebSocket worker

The follow-up mode uses the same worker, bridge, broker, and positive-control
services but configures App Server with a remote HTTP MCP endpoint. An
ephemeral random session token is registered with the SQLite F0 broker before
the worker starts. The trusted bridge creates a short-lived grant for the
actual App Server thread and a synthetic turn ID, binds that grant to the
session, and invokes all five tools through App Server's MCP route. The
broker persists only the token's SHA-256 digest and allows each grant and
session to bind once. A dedicated Compose override attaches the worker to
`broker_net` for this remote-MCP experiment; the worker can reach the broker
health endpoint in this mode. This is intentionally distinct from the
dynamic-only isolated network path.

Run the probe with:

```sh
./compose/run-app-server-ws-isolated-worker.sh --remote-mcp
```

The 2026-12-26 OrbStack ARM64 run listed the exact five tools, passed typed
proposal, validation, clarification, source-scope and post-revocation checks,
observed zero App Server child processes, exited cleanly on SIGTERM, and
removed all temporary containers and networks. The broker got `ENOENT` when it
tried opening the worker's private marker path; the worker confirmed the marker
was present. The worker was attached to `broker_net` by the remote-mode
override and `worker_broker_reachable=true`. The run measured 5,053.919 ms to
thread creation and 11.269 ms for five broker calls. Process CPU was 140 ms
during those calls; RSS was sampled at 93,616 KiB before and 143,576 KiB after.
The runner records and requires post-tool worker status; missing status fails
closed. These are one-run no-model observations, not workload budgets. The
probe used no model turn, official auth, real auth file, Home Assistant
endpoint, household data, or devices.

The pinned runtime did not show the configured server when
`isolatedDynamicTools=true`; the passing remote-MCP probe used `false`. The
other variant confirmed the five declarations with `isolatedDynamicTools=true`
but no MCP server. Neither variant started a model turn or App Server child.
They therefore demonstrate storage, transport, and broker-grant feasibility
only, not live model tool inventory, built-in capability isolation, child
auth-file denial, or a Habitat deployment. See
`artifacts/app-server-ws-remote-mcp-worker-arm64.json`.

## Stable Codex 0.180.0 candidate check

`compose/run-codex-stable-runtime.sh` uses the existing pinned ARM64 security
image as a disposable base and installs exact package `@openai/codex@0.180.0`
in tmpfs. The runtime container can reach only an internal proxy; that proxy
allows CONNECT only to `registry.npmjs.org:443`. Its root filesystem is
read-only, it has no host ports or Docker socket, and it runs without extra
capabilities. The check runs `codex --version`, then starts App Server over
stdio and sends only `initialize`/`initialized`; it does not authenticate, list
models, infer, access HA, or use household data. It does not update the
project's runtime pin.

The original 384 MiB `/tmp` limit caused npm to report parent install success
while omitting the declared ARM64 optional package. `codex --version` failed,
and a bounded retry for that exact package reported `ENOSPC`. The sanitized
result is `artifacts/codex-stable-0.180.0-arm64-384m.json`.

A temporary 1 GiB `/tmp` overlay installed the exact native package and passed
the CLI version check, stdio protocol initialization, documented response
shape (`userAgent`, `platformFamily`, `platformOs`), and clean shutdown. Package
installation took 5,097.798 ms; the process creation call measured 0.285 ms,
and the initialize/EOF exchange took 69.620 ms. These are single diagnostic
samples, not startup budgets. The proxy logged three allowed registry CONNECTs and no
denials. See `artifacts/codex-stable-0.180.0-arm64.json`. The earlier failed
protocol assertion expected `serverInfo`; stable 0.180.0 returns the fields
documented in the [Codex App Server initialization contract](https://developers.openai.com/codex/app-server#initialization).

This resolves the storage/protocol-probe failure and confirms no-auth ARM64
stdio startup. The candidate remains unqualified for provider authentication,
inference, cancellation, full child isolation, production packaging, and either
Habitat deployment. The project stays pinned to `0.180.0-alpha.5.1`.

Native x64 follow-up [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) ran stable Codex `0.180.0` from the committed lock under the test-only outer Bubblewrap harness. Before creating the synthetic auth marker or starting App Server, it invoked `codex sandbox -- /usr/bin/true`; this exited 1 with 496 stderr bytes projected only to `namespace_setup` and fixed `bubblewrap`/`namespace` markers. The App Server built-in `readOnly` child failed with the same category and no child report. Its nested MCP child status was failed with zero tools. The direct system Bubblewrap probe and separate custom MCP wrapper still passed selected synthetic controls. The run did not use provider authentication, model listing, inference, or HA and did not retain raw stderr. The exact cause remains unknown; see `artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json`.

## Direct host stable sandbox diagnostic

`codex_stable_host_sandbox_probe.py` runs stable Codex `0.180.0` directly on
the x64 runner host, outside the test-only outer Bubblewrap used by the
App Server comparison. It uses a fresh empty `CODEX_HOME`, `HOME`, and XDG
directories and runs only `codex sandbox -- /usr/bin/true`. It captures stdout
and stderr in memory, then emits only the command status, byte counts, timeout
status, and fixed error category/markers. It does not authenticate, request
models, start a turn, or access HA. The runner process egress remains outside
the tested boundary. Its workflow input is manual-dispatch-only and defaults
to false.

Manual run [52208024644](https://github.com/vypdev/habitat/actions/runs/52208024644)
on native Linux x86_64 passed the direct startup command with stable Codex
`0.180.0` and a private empty `CODEX_HOME`. This result covers only
`codex sandbox -- /usr/bin/true`; it does not qualify process egress, child
descendants, or a Habitat deployment. See
`artifacts/codex-stable-host-sandbox-x64-run173.json`.

Run [52243320823](https://github.com/vypdev/habitat/actions/runs/52243320823)
recorded AppArmor enabled with `apparmor_restrict_unprivileged_userns=1`, a
failed unprivileged user-namespace probe, and a passing host Bubblewrap
namespace-marker control (`0.11.1`). The AppArmor profile list was unreadable.
Within the outer test boundary, `codex sandbox -- /usr/bin/true` and the
built-in App Server child both failed with only fixed `bubblewrap` and
`namespace` markers; the dynamic-only thread still initialized. This is
consistent with the nested-Bubblewrap/AppArmor scenario described in upstream
[issue #48681](https://github.com/openai/codex/issues/48681), but the runner's
profile and kernel audit evidence were unavailable, so the exact cause remains
unconfirmed. No host policy was changed. See the
[sanitized runner report](artifacts/f0-pr-52243320823.json).

PR run [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849)
repeated the same native x64 result: the synthetic suite and 31 OpenSSH checks
passed, dynamic-only thread startup and the separate custom MCP Bubblewrap
slice passed selected controls, and the stable built-in child again failed
`namespace_setup` before a report. Runner egress was not isolated, and both
HA-to-runner jobs were skipped. See the
[sanitized artifact](artifacts/f0-pr-52247920849.json).

The comparison across four observed x64 runner names (`ubuntu-runner-1` through `ubuntu-runner-4`) reproduced the same user-namespace restriction and stable built-in `namespace_setup` failure on each. AppArmor profiles remained unreadable, so its causal role is unproven, and the sample is not claimed to exhaust the runner group. See the [sanitized comparison](artifacts/f0-vypdev-x64-runner-namespace-pool-20261228.json).

Manual no-auth run [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312) passed 270/271 native x64 synthetic tests, with one macOS-only skip. Direct Bubblewrap and the outer unprivileged boundary passed; all seven nested variants failed with `namespace_setup`, including user namespace alone without proc. The errno remains unknown. No Codex, auth, model, inference, HA, or external network was used. This confirms the sampled runner's nested namespace setup failure but does not identify its cause or qualify a Worker child boundary. See the [sanitized matrix](artifacts/bwrap-nested-namespace-x64-52338674312.json).

The no-auth [default-profile auth probe](codex_stable_default_profile_auth_probe.py) ran on OrbStack Ubuntu 24.04.5 ARM64 with stable `0.180.0`, Node `24.20.0`, and Bubblewrap `0.9.0`. With `f0-isolation` configured as the default profile and a four-name App Server environment allowlist, one direct child was denied the synthetic auth file under `CODEX_HOME` and did not inherit a synthetic provider-key variable. From the repository root, repeat it with the already-installed VM runtime:

```sh
orbctl run -m habitat-f0-worker-arm64 \
  env PATH=/tmp/node-v24.20.0-linux-arm64/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  HABITAT_F0_CODEX=/tmp/codex-f0/node_modules/.bin/codex \
  python3 - < spikes/f0/codex_stable_default_profile_auth_probe.py
```

The sanitized observation is in [the artifact](artifacts/codex-stable-0.180.0-default-profile-auth-deny-arm64-20261228.json). This one-child result does not qualify MCP descendants, the full isolation gate, or any deployment.

The exact script also passed on native Linux x86_64 in [manual run 52286683945](https://github.com/vypdev/habitat/actions/runs/52286683945), with 252 tests, one macOS-only skip, and no failures. The sanitized run data is in [the x64 artifact](artifacts/codex-stable-0.180.0-default-profile-auth-deny-x64-52286683945.json). The runner's process egress was not isolated; this remains a direct-child check, not an MCP descendant or deployment pass.

For the broader no-auth child matrix, dispatch workflow input `run_codex_stable_x64_default_profile_child_matrix_probe` in `.github/workflows/f0-pr-tests.yml`. It runs stable `0.180.0` under test-only outer Bubblewrap, checks one default-profile `command/exec` child, a synthetic Bubblewrap MCP child, and one descendant of each. It sends `initialize`, `initialized`, `thread/start`, `command/exec`, MCP status, and one synthetic MCP tool call; it never sends model-list or turn requests. This is diagnostic work, not the product network guard or deployment. The ARM64 result is in [the matrix artifact](artifacts/codex-stable-0.180.0-default-profile-child-matrix-arm64-20261228.json). On that run the parent procfs environment was readable but the observed names were allowlisted and excluded `ACCESS_TOKEN` and checked HA-token names. Keep the overall gate **NO-GO** until all required controls, integration, and platform evidence pass.

The [container Bubblewrap diagnostic](artifacts/bwrap-container-seccomp-diagnostic-arm64-20261228.json) records a synthetic OrbStack ARM64 investigation with Docker `29.8.2` and Bubblewrap `0.12.0`. It found that the default profile denied user-namespace creation; temporary syscall allowances enabled only a minimal run without proc, and proc mounting stayed denied when seccomp or AppArmor was individually unconfined. The cause is unknown. The temporary profiles are not product policy, and this artifact is not a standalone Compose pass.

The current Darwin ARM64 run on commit `3ff3db6` passed 259 standard-library tests with one Linux-only kernel test skipped (258 passed; 3.012 seconds) on macOS 27.2.1 / Python 3.14.6. A first workspace-sandbox run could not bind synthetic loopback listeners and reported two bind errors plus one dependent HTTP-server failure; the same command passed with local loopback permission. See the [sanitized result](artifacts/f0-unit-suite-darwin-arm64-20261228-3ff3db6.json).

The [OrbStack host recovery record](artifacts/orbstack-host-recovery-diagnostic-20261228.json) explains why no later container probe ran. After the old app failed signature verification, the official Homebrew cask installed OrbStack 2.3.2; its signature check and Launch Services open still failed, and the CLI timed out waiting for services. `orbctl status` remained `Stopped`. The independent system Calculator trust error leaves the local signing failure inconclusive. The VM and Docker data were not deleted.

A read-only check of the user-identified Home Assistant Green About page confirmed Home Assistant OS, Core `2026.12.3`, Supervisor `2026.12.4`, OS `18.4`, and Frontend `20261125.7`. No entities or device state were read, and no settings or add-ons were changed. This does not qualify the external Worker or HAOS transport; see the [sanitized system-info artifact](artifacts/ha-green-readonly-system-info-20261228.json).

Manual run [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) passed 270/271 native x64 synthetic tests (one macOS-only skip; Python 3.11.17) and installed stable Codex `0.180.0`. Its one-shot runner job failed at the local port-2222 bind preflight because the port was occupied. `sshd` never started; HA did not connect, pin a host key, authenticate, or send App Server RPC. Cleanup removed the temporary runner runtime and the HA one-use key files. The run log echoed only the ephemeral public key. No attempt was made to probe the occupying service, retry, or use another port. This does not qualify or disprove OpenSSH. See the [sanitized attempt record](artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

The Bubblewrap nested-namespace probe now compares a host user-namespace attempt with the same attempt inside the outer boundary, and projects three fixed namespace-policy sysctls as bounded integers. It retains only fixed stderr categories/signatures and errno labels, never raw stderr or host paths. Its focused tests cover the added schema and sanitization. The diagnostic can show whether host and nested probes differ, but it does not prove which host control causes Codex `namespace_setup` or qualify a Worker boundary. See [F0 validation](../../docs/f0-validation.md) for prior results.

On 2026-12-29, a later no-auth run of stable `0.180.0` on native OrbStack Ubuntu `24.04.5` ARM64 passed the default `f0-isolation` profile's selected built-in command and synthetic MCP child/grandchild checks. All 61 outer checks, 25 built-in child checks, 24 built-in grandchild checks, 25 MCP child checks, and 24 MCP grandchild checks passed. It started one ephemeral thread and made one direct synthetic MCP tool call, with no model catalog or turn request. The synthetic access-token marker was only used to verify child environment denial. This does not resolve the earlier `executable_missing` failure, qualify every Codex child or model-originated broker call, or close F0. A repeat was not run because approval review rejected another attempt under the consumed one-shot authorization. See the [sanitized follow-up](artifacts/codex-stable-0.180.0-default-profile-child-arm64-followup-20261229.json) and [F0 validation](../../docs/f0-validation.md).

Manual no-auth run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on commit `835e25759a917788a56189ea303b30e1946ff391` passed the native Linux x86_64 synthetic suite: 282 tests, 281 passed and one macOS-only skip, in 2.434 seconds on Python `3.11.17`. Bubblewrap `0.11.1` passed the direct and outer-boundary checks. Host `unshare --user --map-root-user /usr/bin/true` and the same command inside the outer boundary both exited 1 with `EPERM`; the host and inner snapshots reported `apparmor_restrict_unprivileged_userns=1` and `unprivileged_userns_clone=1`. All seven nested Bubblewrap variants, including user namespace alone without proc, failed with the fixed `namespace_setup` / `user_namespace_permission_denied` projection. The outer child had empty effective capabilities and the bounded mount summary showed no checked proc overmounts. The runner did not run Codex, provider authentication, model listing, inference, HA, or external requests; it changed no host policy, retained no raw stdout/stderr, and had no process egress guard. The observations support a nested user-namespace restriction on this sampled runner but do not prove that AppArmor or either sysctl caused Codex `0.180.0`'s failure. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual no-auth run [52610702774](https://github.com/vypdev/habitat/actions/runs/52610702774) on commit `20df0b2648a3d596ffdde95393d445d55980212a` passed the native Linux x86_64 synthetic suite. The bind-only port check found port `2222` in use and `2223` bindable on that runner. It called `bind` then `close` only; no listener or remote connection occurred, and the HA SSH job was skipped. The result is not HA reachability or SSH-session evidence. The probe now targets fixed port `2223` based on this preflight, but that endpoint has not been dispatched. See the [sanitized preflight artifact](artifacts/runner-ssh-port-preflight-x64-52610702774.json). HAOS transport remains **BLOCKED** and F0 remains **NO-GO**.

Manual run [52611970853](https://github.com/vypdev/habitat/actions/runs/52611970853) on commit `7db3f849f9a687e3b4fafd61bb4ca0ab66e3f68d` passed the synthetic standard-library suite on native Linux x86_64. All optional probes were left disabled, including the HA SSH job. This checks the current probe configuration and its tests; it does not start the endpoint or qualify HA reachability. See the [sanitized run summary](artifacts/f0-synthetic-validation-x64-52611970853.json). F0 remains **NO-GO**.

Manual dispatch [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed the 282-test native Linux x86_64 suite and the authorized no-auth alpha startup slice. Exact Codex `0.181.0-alpha.33` ran initialize, initialized, and ephemeral thread/start inside outer Bubblewrap, confirmed the five synthetic broker schemas, and passed all 41 projected checks. No model, turn, tool child, provider auth, or HA was used; runner process egress was not isolated. This does not resolve stable `0.180.0` child isolation or qualify either deployment. See the [sanitized artifact](artifacts/codex-alpha-thread-start-x64-52613192760.json).

The source comparison between stable `0.180.0` and alpha `0.181.0-alpha.33` found the alpha-only upstream commit `0eeaeab` in Bubblewrap `mask_denial`. It may explain the stable `thread/start` namespace setup failure, but the exact failing path and errno were not captured; stable run 52325691325 and alpha pass 52591229626 both recorded ubuntu-runner-3; later alpha pass 52613192760 recorded ubuntu-runner-2. This same-runner-name observation was not a controlled same-host A/B and did not isolate this code path. These alpha startup passes therefore do not qualify child isolation or deployments. See the [sanitized comparison](artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).

Manual run [52646163859](https://github.com/vypdev/habitat/actions/runs/52646163859) passed the native x64 synthetic suite (286 tests, one macOS-only skip), then started the authorized temporary HA listener on `ubuntu.runner:2223`. HA Terminal returned `HOST_KEY_SCAN_FAILED` after the 360-second window expired. No SSH session or App Server RPC occurred; the cause remains unknown and the attempt is consumed. HAOS transport remains **BLOCKED** and F0 remains **NO-GO**. See [the sanitized record](artifacts/ha-green-openssh-app-server-attempt-20261230-01.json).

The 2026-12-30 local Darwin ARM64 / Python `3.14.6` suite ran 286 tests with 284 passing, one macOS-only skip, and one synthetic HTTP subprocess startup timeout. A sanitized diagnostic reached module import but did not observe server construction or a port file; the child was cleaned up. The cause remains unknown. See the [sanitized result](artifacts/f0-unit-suite-darwin-arm64-20261230.json).

A later native macOS rerun of the documented suite passed 286 of 287 tests in 2.913 seconds; the only skip was Linux-only kernel enforcement. The prior failure artifact remains unchanged. This pass used the synthetic loopback controls only and does not qualify Linux ARM64, OrbStack, Compose, Worker isolation, or deployment. See the [sanitized follow-up artifact](artifacts/f0-unit-suite-darwin-arm64-loopback-followup-20261230.json).

On 2026-12-30 the OrbStack ARM64 host remained stopped and its existing app failed signature verification. The official Homebrew cask reinstall paused at an administrator-password step while removing a stale Docker symlink. No VM started and no Docker data was deleted. Local ARM64 container validation is blocked until the user completes the reinstall interactively. See the [sanitized host record](artifacts/orbstack-arm64-availability-20261230.json).

Manual run [52652794526](https://github.com/vypdev/habitat/actions/runs/52652794526) passed the 286-test native x64 suite and a one-shot alpha `0.181.0-alpha.33` thread-start probe. The job used Node `24.20.0`, Bubblewrap `0.11.1`, and the exact npm graph, and passed all 41 selected outer-Bubblewrap checks. It sent only initialize, initialized, and ephemeral thread/start (162.212 ms), supplied the five synthetic broker schemas, and made no tool call. A synthetic token environment marker and auth file were boundary fixtures; no provider authentication, model catalog, turn, HA, or household data was used. Cleanup passed; unrelated optional jobs were skipped. Runner process egress was not isolated during npm retrieval. This does not qualify every child or deployment, or resolve the stable `0.180.0` built-in failure. See the [sanitized artifact](artifacts/codex-alpha-thread-start-x64-52652794526.json).

Manual run [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838) passed the 286-test native x64 synthetic suite, but the native ARM64 Docker job stopped because `docker` was not found in the runner PATH. No Docker server check, image build, Compose startup, or App Server RPC ran. This is a **BLOCKED** runner setup result, not a Codex or isolation failure; see [the sanitized artifact](artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json). Standalone Compose remains unqualified and F0 remains **NO-GO**.

Manual run [52679639301](https://github.com/vypdev/habitat/actions/runs/52679639301) passed the native Linux x64 synthetic suite (286/287; one macOS-only skip; Python `3.11.17`; 2.544 seconds). Its selected ARM64 preflight confirmed the native macOS host but found no executable Docker CLI in inherited `PATH`, `~/.orbstack/bin`, or `~/.docker/bin`; it stopped before server discovery, build, Compose, or Codex startup. No provider auth, inference, or HA was used, and cleanup passed. The workflow did not install a CLI. See the [sanitized suite artifact](artifacts/f0-unit-suite-linux-x64-52679639301.json) and [ARM64 artifact](artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52679639301.json). Standalone Compose remains unqualified and F0 remains **NO-GO**.

Manual run [52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429)
passed the native Linux x64 suite (287 tests: 286 passed, one macOS-only skip;
Python `3.11.17`; 2.621 seconds) and started the approved temporary listener on
`ubuntu.runner:2223`. HA Terminal resolved the hostname, but `ssh-keyscan`
received no host key and the TCP check could not reach port 2223. The host key
was not pinned, and no SSH client, App Server RPC, provider auth, model request,
inference, HA API, entity, or service call occurred. The workflow was canceled
and runner cleanup passed; HA confirmed the ephemeral key and all probe files
were absent. This is **BLOCKED** HAOS transport evidence, not an SSH session or
deployment pass. See the [sanitized attempt](artifacts/ha-green-openssh-app-server-attempt-20261230-02.json).
