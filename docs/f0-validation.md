# F0 validation record

- Status: **Incomplete; F1 no-go**
- Evidence through: 2026-12-30
- Scope: discovery and technical validation only. The spikes are not production implementations.
- Latest HAOS SSH session attempt: one-shot manual [vypdev run 52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429) started the temporary listener but HA Terminal could not reach `ubuntu.runner:2223` and `ssh-keyscan` returned no host key. No SSH session, App Server startup, or RPC occurred. The workflow and runner/HA ephemeral state were cleaned up. The attempt is consumed. R-SEC-03 remains **BLOCKED** for HAOS, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-02.json).
- Latest approved native x64 alpha-child run [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) on head `87ee49aca8c1bcc4eb678a8dacc44ba6b6161858` passed 292/293 synthetic tests (one macOS-only skip; Python `3.11.17`; 2.406 seconds). Exact Codex `0.181.0-alpha.33` installed from `registry.npmjs.org` with lifecycle scripts disabled; its seven-record graph and 38/38 bundle hashes verified. `thread/start` succeeded, then built-in `command/exec` failed at `namespace_setup`; MCP returned failed/zero tools, with no child or grandchild report. No provider auth, model catalog, turn, HA, or household data was used; runner process egress was not isolated. Cleanup passed and the one-run approval is consumed. This repeats the failure without identifying the cause or qualifying child isolation; stable `0.180.0` remains pinned and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52756017988.json).
- Latest local Darwin ARM64 suite on checkout `3eecb23cfe3c5174533b7f700e322480a6bb8807`: `python3 -m unittest discover -s spikes/f0 -p 'test_*.py' -v` on macOS `27.3.1` / Python `3.14.6` passed 292 of 293 tests in 2.961 seconds; one Linux-only kernel-enforcement test was skipped. The sandboxed attempt could not bind synthetic `127.0.0.1` listeners and produced one dependent failure plus three errors; the rerun with loopback access passed. The suite used synthetic loopback controls and no external requests, provider auth, inference, HA, household data, Docker daemon, or OrbStack VM. This is native macOS suite evidence only. It does not qualify Linux ARM64 or standalone Compose; OrbStack remains unavailable. See the [sanitized current-head artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-3eecb23-20261230.json).
- Current local OrbStack repair preflight found the `2.3.2` app bundle empty and the Docker CLI unavailable. The cached ARM64 DMG's image checksum passed, but the app bundle failed `codesign` and Gatekeeper assessment. Homebrew reinstall stopped at removal of a root-owned `/usr/local/bin/docker` symlink because no interactive administrator password was available. The app was not launched or copied, the image was detached, and no Docker daemon or Compose probe ran. This confirms the local ARM64 blocker; it does not qualify or disqualify an OrbStack deployment. See the [sanitized repair artifact](../spikes/f0/artifacts/orbstack-local-repair-preflight-20261230.json).
- Revised native x64 workflow dispatch [52694838774](https://github.com/vypdev/habitat/actions/runs/52694838774) passed 287/288 synthetic tests (one macOS-only skip; Python 3.11.17) and the read-only runner SSH policy check on `ubuntu-runner-4`. The classifier's new synthetic cases passed, but effective `sshd -T` configuration parsing still returned exit 1 / fixed category `other` after a non-interactive sudo attempt; raw stderr is not retained. Both standard-path `authorized_keys` candidates were absent. The probe did not inspect key contents, connect to SSH, write a key, change service configuration, access HA, or make external requests. The workflow used its pinned GitHub checkout action. It does not identify a safe HAOS Worker pairing path. See the [sanitized policy artifact](../spikes/f0/artifacts/runner-sshd-key-policy-readonly-52694838774.json).
- Latest remote ARM64 Compose preflight [52751067818](https://github.com/vypdev/habitat/actions/runs/52751067818), manually dispatched on head `b2fdea729b047ba75516b7414ec1af8a201e3eb2`, again found no Docker CLI, `DOCKER_HOST`, or local Docker socket on a native Darwin ARM64 runner. It stopped before daemon contact, image build, Compose, container/network creation, or App Server startup. The x64 suite passed 292/293 tests (one macOS-only skip; Python `3.11.17`; 2.858 seconds). No auth, model catalog, inference, or HA access occurred; cleanup passed. This repeats the runner availability block; standalone ARM64 remains **BLOCKED**. See the [sanitized Compose preflight](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52751067818.json) and [suite result](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52751067818.json).
- Read-only review of the related `vypdev/homeassistant-gateway` CI found that its successful Docker run [40161726853](https://github.com/vypdev/homeassistant-gateway/actions/runs/40161726853) used `apple-silicon-runner-1` and completed a no-push Buildx OCI build for `linux/amd64`, `linux/arm64`, and `linux/arm/v7`. Habitat's preflight above landed on `apple-silicon-runner-2`, which had no Docker CLI in the checked paths. Organization runner settings show that runner-1 has only the generic `self-hosted`, `macOS`, and `ARM64` labels; there is no unique Docker label to target. The runner group therefore has evidence of different Docker availability but no verified workflow selector for its Docker host. This does not qualify Habitat Compose or native AMD64; the ARM64 Compose gate remains **BLOCKED** pending an explicit stable routing label or other verified selection mechanism.
- An earlier read-only check from HA Green Terminal reached the existing `ubuntu.runner` TCP/22 service; TCP/2222 and TCP/2223 did not respond within two seconds. That check made no key scan or SSH authentication/session and accessed no HA API, entity, or service. It confirms the port-22 route only and does not identify a safe authorized-keys path or qualify HAOS. See the [first sanitized connectivity artifact](../spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230.json) and the [port follow-up](../spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230-02.json). The later [host-key continuity check](../spikes/f0/artifacts/home-assistant-worker-hostkey-continuity-20261230.json) is recorded below.
- Latest full manual dispatch [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838): native x64 synthetic suite passed (285/286; one macOS-only skip; 2.634 seconds). The native Darwin ARM64 Docker job stopped at preflight because `docker` was not found; no Docker daemon, image build, Compose, Codex RPC, auth, inference, or HA activity occurred. Standalone ARM64 remains **BLOCKED**; see the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).
- Earlier native Darwin ARM64 synthetic suite: after removing the HTTP server's implicit reverse-DNS lookup, the documented suite passed 286 of 287 tests; one Linux-only kernel-enforcement test was skipped. The newer native Darwin result is recorded above. This earlier run is suite evidence only; it does not qualify OrbStack Linux or Compose. See the [sanitized result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-http-reverse-dns-fix-20261230.json).
- Latest nested namespace diagnostic: manual [vypdev run 52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) passed the native Linux x64 synthetic suite (282 tests, one macOS-only skip). Host and outer-boundary user-namespace probes returned `EPERM`; all seven nested Bubblewrap variants projected `namespace_setup` / `user_namespace_permission_denied`. The child had empty effective capabilities, and the bounded mount summary found no checked proc overmounts. No Codex, provider auth, model, inference, HA, or external request was involved, and no host policy changed. This supports a nested user-namespace restriction on that runner but does not prove its cause or qualify child isolation. R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).
- Latest stable Codex x64 child-matrix attempt: manual [vypdev run 52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325) passed 269 of 270 synthetic tests (one macOS-only skip) and installed locked stable Codex `0.180.0`. App Server initialize/initialized completed, but `thread/start` returned a typed `-32603` RPC error classified `namespace_setup`; no ephemeral thread, command child, or MCP child started. The synthetic provider-token marker was supplied only as test data; provider authentication, model listing, inference, and HA access were false. The npm package fetch occurred and runtime cleanup passed; process egress was not isolated. This is **FAIL** for the attempted runtime startup path and adds no child-isolation evidence. R-SEC-02 remains **FAIL** and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-x64-52325691325.json).
- Latest stable x64 built-in child follow-up: manual [vypdev run 52627455548](https://github.com/vypdev/habitat/actions/runs/52627455548) passed the 282-test native Linux x64 synthetic suite (281 passed, one macOS-only skip; Python 3.11.17) and started a dynamic-only thread under outer Bubblewrap. Stable Codex `0.180.0`'s `readOnly` built-in `command/exec` then exited 1 with 210 stderr bytes classified `namespace_setup`; no child or grandchild report was produced. Nested MCP status was failed with zero tools and a 606-byte `process_or_transport` summary. The synthetic auth file was removed; provider authentication, model catalog, turn, inference, and HA access were false. Runner process egress was not isolated. This confirms **FAIL** for the tested built-in/MCP path, not a child boundary. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-outer-bwrap-builtin-x64-52627455548.json).
- Earlier nested namespace diagnostic: manual [vypdev run 52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276) on commit `66a11146518a8f55c135e12f5898b1e0ed049ab6` passed 266 of 267 synthetic suite tests, with one macOS-only skip, on native Linux x86_64 / Python 3.11.17. Direct and outer Bubblewrap exited 0; nested Bubblewrap exited 1 with 210 stderr bytes classified `namespace_setup`. It did not capture mountinfo or errno. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52314297276.json).
- Latest cached OrbStack Linux ARM64 unit-suite container result: the documented `python3 -m unittest -v` passed in the cached stable ARM64 F0 image on OrbStack's Linux/aarch64 daemon (Docker 29.10.2, Python 3.14.11): 286 tests, 285 passed and one macOS-only raster test skipped, in 2.163 seconds. The container used `--network none`, a read-only root filesystem and workspace, non-root UID `1000`, all capabilities dropped, and no Docker socket. No provider auth, inference, HA, household data, or external traffic was used. This is synthetic unit-suite evidence only, not Worker isolation or deployment qualification. See the [sanitized run artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-image-arm64-20261229.json).
- Latest approved alpha startup-only comparison: manual [vypdev run 52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955) passed the 287-test native Linux x86_64 synthetic suite (286 passed, one macOS-only skip; 2.810 seconds) and the one approved Codex `0.181.0-alpha.33` startup slice. The probe passed all 41 selected outer-Bubblewrap checks, sent only `initialize`, `initialized`, and `thread/start`, started an ephemeral dynamic-only thread, and confirmed the five synthetic broker schemas. It used no provider auth, model catalog, turn, tool child, HA, or household data. The runner's general process egress was not isolated during npm package retrieval. This does not resolve the stable `0.180.0` built-in `namespace_setup` failure or qualify all children or deployments. Stable `0.180.0` remains pinned; R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json).
- Latest native x64 runtime inventory: manual [vypdev run 52626300202](https://github.com/vypdev/habitat/actions/runs/52626300202) passed the 282-test synthetic suite and stable Codex `0.180.0` package/notice inventory. With Node `24.20.0` and npm `11.19.0`, `npm ci --ignore-scripts` installed the wrapper and x64 alias from the seven-record lock; all 38 bundle source-manifest hashes matched, and the bundled voice notice plus seven license files were hashed. No provider auth, model listing, inference, HA, or household data was used. This is package provenance only, not legal review or redistribution approval; image base dependencies and notice reconciliation remain open. See the [sanitized inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52626300202.json).
- Sibling CI review: at `vypdev/homeassistant-gateway` commit `9d4e159182f7c955406c37fd372ee3ec50ed2b87`, `ci.yml` runs backend/fake-HA tests on the `vypdev` Linux runner group without an `X64` label; its live smoke step declares no live target. Its Docker packaging job runs on macOS ARM64 with QEMU/Buildx for `linux/amd64` and `push: false`; `docker-runner.yml` similarly builds `linux/amd64`, `linux/arm64`, and `linux/arm/v7` from macOS ARM64 without publication. The [prepare-docker action](https://github.com/vypdev/homeassistant-gateway/blob/9d4e159182f7c955406c37fd372ee3ec50ed2b87/.github/actions/prepare-docker/action.yml) checks the existing Docker CLI/server and sets a private client config; it does not install the Docker CLI, so it cannot resolve Habitat's current `docker: command not found` preflight. These workflows were inspected only, not dispatched. Their fake HA and emulated image builds do not qualify native x64 or HAOS for Habitat. See the [sanitized source review](../spikes/f0/artifacts/sibling-runner-workflow-review-20261229.json).
- Architecture decision: [ADR-027](adr/027-independent-agent-worker.md) selects Core-initiated private typed RPC to an independent Agent Worker. HAOS uses a separate Linux host/VM; standalone Compose separates identities, volumes, containers, and networks. This is a design decision only; no topology passes F0.
- Security gate: earlier selected native x64 MCP child/descendant slices passed under test-only wrappers, but unwrapped auth-file exposure, parent-procfs token exposure, and stable built-in isolation failures remain unresolved. Stable `0.180.0` native x64 `thread/start` failed with `namespace_setup` in [run 52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325). Alpha `0.181.0-alpha.33` startup-only probes passed in [runs 52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760), [52652794526](https://github.com/vypdev/habitat/actions/runs/52652794526), [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430), and [52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955). Run 52670350955 confirmed five synthetic broker schemas and passed 41 selected outer-Bubblewrap checks, but launched no tool child. The later one-shot alpha child probe [52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345) failed `command/exec` at `namespace_setup`, with no child report. Stable run 52325691325 and alpha runs 52591229626 and 52660866430 recorded `ubuntu-runner-3`; alpha runs 52613192760 and 52670350955 recorded `ubuntu-runner-2`. These same-runner-name observations are not a controlled same-host A/B because no host fingerprint or matched environment snapshot was captured. The alpha probes did not isolate the upstream source change. See the [source comparison](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json). This does not resolve the unwrapped auth-file leak or qualify every built-in/MCP child, the product network guard, or a deployment. Native x64's full isolation gate remains **FAIL**; ARM64 has separate selected Landlock/seccomp and network-guard evidence. No supported Habitat deployment or provider-egress policy is qualified. Keep the Agent Worker disabled.
- Earlier native x64 App Server evidence: PR synchronize run [52255471365](https://github.com/vypdev/habitat/actions/runs/52255471365) on native Linux x86_64 passed the dynamic-only thread-start probe and selected custom Bubblewrap MCP child checks, but stable `0.180.0` direct built-in isolation failed `probe_exception`, the experimental profile failed `bubblewrap_setup`, and the built-in child under outer Bubblewrap failed `namespace_setup`. The aggregate gate failed; no model, inference, or HA was used. Complete isolation remains **FAIL / NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52255471365.json). The workflow excludes `pull_request:synchronize`, so later branch commits need manual dispatch.
- Earlier native x64 App Server evidence: manual run [52264902452](https://github.com/vypdev/habitat/actions/runs/52264902452) on commit `fa553aa223c468a0798ab2fded51f7e76b674b42` passed 251/252 synthetic tests (one macOS-only skip; 2.313 seconds) on native Linux x86_64/Python 3.11.17. Stable Codex `0.180.0` initialized and started an ephemeral thread, but `command/exec` and standalone `codex sandbox -- /usr/bin/true` both failed with `namespace_setup`; no built-in child report appeared and the MCP child stayed failed with zero tools. The expanded stderr projection still found only `bubblewrap` and `namespace` markers, so the exact cause remains unknown. No authentication, model catalog, inference, or HA was used; synthetic auth and runtime cleanup passed. Runner process egress was not isolated. Complete child isolation remains **FAIL / NO-GO**. See the [sanitized result](../spikes/f0/artifacts/f0-stable-bwrap-diagnostic-x64-52264902452.json).
- Reference CI review of [`vypdev/homeassistant-gateway`](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/ci.yml) confirmed the existing pool’s Linux jobs use the `vypdev` self-hosted group and its Docker packaging/frontend jobs use macOS ARM64. Its workflow also runs on `push`, `pull_request`, and merge-group events; Habitat continues to use its explicit PR events and manual dispatch with no `push` event. The Gateway integration test uses a loopback fake Home Assistant REST/WebSocket target ([test](https://github.com/vypdev/homeassistant-gateway/blob/master/tests/test_fake_home_assistant_integration.py)); that is useful CI precedent, not evidence for Habitat’s HAOS Worker gate.

PR run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790)
passed 214/215 standard-library tests with one macOS-only skip. Stable Codex
`0.180.0` initialized under outer Bubblewrap and returned a typed `readOnly`
`command/exec` result with exit code 1, empty stdout, and 210 stderr bytes
classified as `sandbox_setup`. `thread/start` did not yield an ephemeral
thread, so the registered nested-Bubblewrap MCP child never reached status or
tool-call. The run did not safely classify the thread-start response; its
cause remains unknown. No authentication, model, inference, HA, or household
data was used. This is **FAIL** evidence for the tested direct child and no
evidence for the nested MCP child's boundary. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52195303790.json).

PR run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081)
passed 215/216 standard-library tests with one macOS-only skip. Delaying the
synthetic auth file until after `thread/start` allowed the ephemeral thread to
start, but the `readOnly` built-in command still exited 1 with `sandbox_setup`
and App Server did not report the nested MCP server connected. No MCP
tool-call or child report occurred. The nested launch cause remains unknown;
this keeps the isolation gate **FAIL**. No provider auth, model listing,
inference, HA, or household data was used. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52197334081.json).

PR run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313)
passed 216/217 tests with one macOS-only skip. The synthetic thread started,
the auth-file host control passed, and cleanup removed the file. The
`readOnly` direct command again exited 1 with `sandbox_setup`. `mcpServerStatus/list`
returned a typed row with `runtimeStatus: failed`, but this probe version did
not inspect the schema's `toolsError` field or count the object-shaped tool
catalog. It therefore recorded no safe launch cause; no tool-call or child
report occurred. The next probe adds those exact summary fields. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198108313.json).

PR run [52198666296](https://github.com/vypdev/habitat/actions/runs/52198666296)
passed 216/217 tests with one macOS-only skip. The nested MCP status row
reported `runtimeStatus: failed`, a nonempty `toolsError`, and zero tools.
Its safe category remained `other_or_unspecified`, so the cause is still
unknown. The `readOnly` built-in command continued to exit 1 with
`sandbox_setup`; no MCP tool-call or child report occurred. No provider auth,
model listing, inference, HA, or household data was used. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198666296.json).

PR run [52199328150](https://github.com/vypdev/habitat/actions/runs/52199328150)
passed 216/217 tests with one macOS-only skip. The direct `readOnly` command
returned exit 1 with 210 stderr bytes carrying only `bubblewrap` and
`namespace` markers. MCP status remained `failed`, with zero tools; its
134-byte `toolsError` carried only a `connection` marker and remained
`other_or_unspecified`. No MCP tool-call or child report occurred. No
provider auth, model listing, inference, HA, or household data was used. See
the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52199328150.json).

PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760)
passed 216/217 tests with one macOS-only skip. The standalone Bubblewrap
controls passed, and stable Codex `0.180.0` connected the exact five synthetic
MCP tools under the custom child wrapper; all selected environment, filesystem,
process, network, IPC, auth-storage, Docker-socket, HA-token-name, and descendant
checks passed. The separate built-in `readOnly` command still exited 1 with
210 stderr bytes classified `namespace_setup`, with no child report. Its MCP
status row remained failed with zero tools. No auth, model listing, inference,
HA, or household data was used. Runner process egress was not isolated. The
complete child-isolation gate remains **FAIL**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).

An open upstream report describes Codex's nested Bubblewrap user namespace
being denied by Ubuntu's AppArmor profile while host Bubblewrap succeeds. PR
run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
observed AppArmor enabled, the unprivileged user-namespace restriction set to
`1`, a host `unshare` exit code of 1, and a passing system Bubblewrap probe.
The AppArmor profile list was unreadable. This is compatible with the upstream
report, but does not attribute the Codex failure: the separate custom MCP
wrapper passes. No host security setting was changed. See the
[upstream report](https://github.com/openai/codex/issues/48681) and the
[sanitized runner artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
passed 216/217 tests with one macOS-only skip. The direct system Bubblewrap
probe passed its selected controls, and stable Codex `0.180.0` connected the
five synthetic MCP tools through the custom wrapper with selected child and
descendant checks passing. The built-in `readOnly` command still exited 1
with `namespace_setup`, with no child report; its nested MCP status remained
failed with zero tools. No auth, model listing, inference, HA, or household
data was used. Runner process egress was not isolated. Complete built-in and
MCP-child isolation remains **FAIL**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

## F0 gate status by target

`PASS` means every required acceptance scenario for the named gate passed
on that target. `FAIL` means a required scenario produced contrary or failed
evidence. `BLOCKED` means the target or required integration evidence was not
available. Selected spike checks can pass while their complete deployment gate
remains blocked; a failed probe is not evidence that an untested boundary held.

| Gate | OrbStack ARM64 standalone spikes | Native Linux x64 | HAOS Green plus external Worker | Gate overall |
|---|---|---|---|---|
| OpenSSH transport and pairing | **BLOCKED** — the 2026-12-29 stable ARM64 slice passed 109 selected checks for the Core-initiated forced-command stdio path, one-home test pairing, host/client key rotation, revocation, and guard controls. Product Core integration and durable key recovery are not qualified. The current branch adds a 16/16 Darwin ARM64 synthetic regression for missing/non-private SQLite during revoke; its admission barrier is in memory and it does not change this deployment gate. See the [focused pairing result](../spikes/f0/artifacts/worker-pairing-revoke-store-failure-darwin-arm64-20261230.json). See the [stable ARM64 result](../spikes/f0/artifacts/openssh-stable-runtime-protocol-arm64-20261229.json). | **BLOCKED** — all 31 local OpenSSH checks passed in native x64 runs, but no Habitat Core/Worker product pairing exists. | **BLOCKED** — the one-shot [52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429) temporary listener on 2223 was unreachable and no SSH session or App Server RPC occurred. Later read-only checks show existing TCP/22 reachable while 2222/2223 are closed. Manual run [52687616484](https://github.com/vypdev/habitat/actions/runs/52687616484) could not parse effective `sshd` configuration (`host_key_read_unavailable`). Follow-up [52689058528](https://github.com/vypdev/habitat/actions/runs/52689058528) also failed to parse it after a noninteractive `sudo -n` fallback; the fallback's error remained unclassified. Both OpenSSH-default candidate key files were absent, but their use by this daemon is unverified. A later HA-side read-only key scan matched the prior host-key observation that had been correlated with a runner in [52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222); it did not identify the current runner instance. No SSH authentication or session occurred. A restricted-key test through the existing port-22 service still needs a verified authorized-keys path and run-specific confirmation. See the [initial policy preflight](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230.json), [sudo fallback follow-up](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230-02.json), [one-shot attempt](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-02.json), [port follow-up](../spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230-02.json), and [host-key continuity check](../spikes/f0/artifacts/home-assistant-worker-hostkey-continuity-20261230.json). | **BLOCKED** |
| Network guard and exact egress | **BLOCKED** — the 2026-12-29 ARM64 OpenSSH slice passed selected IPv4/IPv6 default-drop, DNS/SSRF, reachable synthetic Core/HA/LAN controls, and guard failure/restart checks. One approved synthetic model turn exercised a proxy allowlist of twelve exact hosts, but this does not qualify provider egress or the deployed guard lifecycle. See the [stable ARM64 result](../spikes/f0/artifacts/openssh-stable-runtime-protocol-arm64-20261229.json) and [turn artifact](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json). | **BLOCKED** — runner host egress was not isolated; no x64 Worker guard slice passed. | **BLOCKED** — no Worker was deployed. | **BLOCKED** |
| App Server environment, filesystem, process, built-ins, and MCP children | **FAIL** — the full gate remains open: an ARM64 `readOnly` child read a synthetic auth file and inherited a synthetic provider-key marker; selected later checks passed only under test-only wrappers. | **FAIL; diagnostic path BLOCKED** — stable `0.180.0` and alpha `0.181.0-alpha.33` built-in `command/exec` attempts repeatedly failed at `namespace_setup` with no child report. The latest approved alpha run [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) also returned failed MCP status and zero tools. Current suite-only host preflight [52803653354](https://github.com/vypdev/habitat/actions/runs/52803653354) found unprivileged user namespaces denied and `apparmor_restrict_unprivileged_userns=1`; no host fingerprint or causal link exists. No child credential denial was established, runner egress was not isolated, and earlier ARM auth/environment exposure remains unresolved. Stop equivalent stable/alpha probes on generic runners. Resume only with a maintainer-provided fingerprinted Linux x64 host/VM owner for read-only kernel, Bubblewrap, user-namespace, AppArmor, and cgroup inspection; do not relax controls. See the [latest alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json), [namespace diagnostic](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json), and [suite preflight](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52803653354.json). | **BLOCKED** — no Worker deployed. | **FAIL** |
| Codex runtime, schema, and license inventory | **BLOCKED** — latest ARM64 dispatch [52751067818](https://github.com/vypdev/habitat/actions/runs/52751067818) on a native Darwin ARM64 runner again found no Docker CLI, `DOCKER_HOST`, or local Docker socket and stopped before daemon, Compose, image build, or App Server startup. Earlier runs [52732050379](https://github.com/vypdev/habitat/actions/runs/52732050379), [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996), and [52679639301](https://github.com/vypdev/habitat/actions/runs/52679639301) show the same current runner-environment block. The ARM64 image lock and initialize-only startup do not exercise Compose; bundled OS/runtime notices still need license reconciliation and redistribution approval. | **BLOCKED** — stable x64 package/notice inventory verifies its locked npm graph and bundle hashes, but not base-image transitive licenses or redistribution approval. The latest alpha child run [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) verified seven package records, 38/38 bundle hashes, a notice, and seven license files; alpha is not the selected pin and legal review remains outstanding. See the [latest alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json), [stable x64 inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52626300202.json), and [ARM64 preflight](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52751067818.json). | **BLOCKED** — no Worker runtime or image installed. | **BLOCKED** |
| Authenticated five-tool broker turn | **FAIL** — the one approved synthetic turn called all five tools and passed 18 semantic proposal/validation/clarification/hostile-evidence/revocation checks; the composite probe failed during post-turn auth-copy status and a clean SSH close was not observed. No replay is authorized. See the [corrected turn artifact](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json). | **BLOCKED** — no authenticated x64 turn. | **BLOCKED** — no integrated turn. | **FAIL** |
| Cancellation, restart recovery, offline operation, and backup/restore | **BLOCKED** — synthetic ledger recovery and two-database backup/restore tests revoked an orphaned grant and classified uncertain work `recovery_required`; product packaging, streamed cancellation, and offline behavior remain unqualified. | **BLOCKED** — not exercised. | **BLOCKED** — not exercised. | **BLOCKED** |
| Integrated deployment, resource budgets, and platform qualification | **BLOCKED** — no Habitat Worker deployment; standalone ARM64 lacks Docker CLI/socket and the full start/turn/cancel/restart/recovery budget set is incomplete. | **BLOCKED** — runner probes are not a deployment; native-x64 standalone and performance budgets are incomplete. VM host preflights on `ubuntu-runner-3` and `ubuntu-runner-4` both found inaccessible `/dev/kvm` and no QEMU/container CLI. | **BLOCKED** — HAOS Green (`aarch64`, Core `2026.12.3`, Supervisor `2026.12.4`, OS `18.4`) is confirmed, but no Habitat Worker/Core is installed or paired and no SSH session was established. | **BLOCKED** |

F0 remains **NO-GO** because the current matrix includes failed and blocked required gates. No target is qualified for enabling the Agent Worker.

### Native x64 child-probe stop after repeated equivalent failures

- **Hypothesis:** the sampled generic runner's user-namespace restriction may contribute to Codex `namespace_setup`; the read-only preflight is compatible with that hypothesis but does not prove causation.
- **Change:** make no host-policy change and stop equivalent stable or alpha child probes on generic x64 runners. Keep stable `0.180.0` pinned and the full child-isolation acceptance gate unchanged.
- **PASS:** only after a maintainer supplies a fingerprinted dedicated Linux x64 host/VM with a named owner, and read-only inventory confirms the required isolation facilities are available under the actual runner context; then stable `0.180.0` must produce reports proving the complete required child and descendant controls, including positive controls.
- **FAIL/BLOCKED:** the current native x64 gate remains **FAIL** because no child report or credential-denial result exists. The generic-runner diagnostic route is **BLOCKED** after repeated equivalent `namespace_setup` failures. The exact intervention is the dedicated host/VM owner and read-only access to kernel, Bubblewrap, user-namespace, AppArmor, and cgroup conditions. Do not relax those controls. No further alpha is authorized without a relevant upstream sandbox fix and separate run-specific approval.

### Windows x64 local Linux Docker candidate (preflight not run)

The manual-only workflow [`.github/workflows/f0-windows-x64-docker-preflight.yml`](../.github/workflows/f0-windows-x64-docker-preflight.yml) is present in open [PR #1](https://github.com/vypdev/habitat/pull/1), but not on `master`. GitHub requires a `workflow_dispatch` workflow file to exist on the default branch before it can be dispatched, so this workflow is not yet dispatchable. After it reaches `master`, it will target only `vypdev` Windows x64 runners carrying custom label `habitat-f0-windows-docker`. It reports native Windows architecture, refuses a `DOCKER_HOST` override and Docker contexts outside the allowlisted local `npipe:////./pipe/docker_engine`, then reads selected Docker engine and Compose version fields. It creates no containers or networks and does not contact a provider or Home Assistant. The intended PC is not confirmed registered with that label, and no evidence shows a local Linux AMD64 daemon or working Compose plugin.

Docker Desktop is a viable Windows-host candidate for a Linux Worker VM: its Linux engine runs inside a lightweight VM and Docker Desktop documents that published container ports can be reached from the host or local network. A port publication without a specific host address listens on all host interfaces, so the F0 SSH endpoint must be bound and firewalled only for the approved private route from HA Green; no such port or firewall change has been made. If using a separate WSL 2 distro as the host, Microsoft documents that default NAT does not provide direct inbound LAN access; mirrored networking supports LAN access on Windows 11 22H2+ but requires Hyper-V firewall configuration. These paths remain unqualified until host identity, fixed route, Docker/Compose availability, and Worker isolation are verified. See [Docker Desktop networking](https://docs.docker.com/desktop/features/networking/), [Docker Desktop WSL 2 backend](https://docs.docker.com/desktop/features/wsl/), [Microsoft WSL networking](https://learn.microsoft.com/en-us/windows/wsl/networking), and the [workflow dispatch requirement](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow). The existing native Linux x64 `namespace_setup` failure remains unchanged.
The follow-up manual run [52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276) confirms that the direct Bubblewrap marker control and an unprivileged outer Bubblewrap boundary pass on the sampled x64 runner, while starting Bubblewrap inside that boundary fails during namespace setup. The projected profile is `unpriv_bwrap` and effective capabilities are empty. This narrows the runner diagnosis but does not prove that AppArmor caused the failure, does not test Codex, and does not change the full isolation gate.

## Read-only HAOS target observation

On 2026-12-27, the authenticated Home Assistant UI's About and Hardware
overview pages identified the target as Home Assistant Green running Home
Assistant OS 18.4, Core 2026.12.3, Supervisor 2026.12.4, and Frontend
20261125.7. The observation read no entity state, called no service, and
installed or changed no app. It confirms the target platform only; no Habitat
Core or external Worker was deployed. See the
[sanitized version record](../spikes/f0/artifacts/home-assistant-green-version-read-only.json).

On 2026-12-28, a read-only `ha info` check from the authenticated Terminal & SSH add-on reconfirmed Green/aarch64, HAOS 18.4, Core 2026.12.3, Supervisor 2026.12.4, and Docker 29.8.2. The same read-only check resolved the candidate SSH endpoint, observed TCP/22 open, and found two consecutive Ed25519 host-key scans identical to the native x64 runner key in run 52186776222. The endpoint address was not correlated to a runner interface; no SSH session, authentication, HA API call, entity read, service call, or installation change occurred. See the [sanitized SSH reachability record](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json).

A later authenticated Chrome UI check found the already-installed Habitat F0
Supervisor harness `0.1.4` stopped. It was started manually to read its health
response and stopped again. The response reported ARM64, Node `24.20.0`, UID
1000, both ingress header-presence checks, and an empty list of forbidden HA
token names in the child; the parent token-name presence was recorded only as
booleans. No token values, entity states, or service calls were accessed, and
no settings changed. The harness explicitly identifies itself as synthetic,
not the Habitat runtime. This confirms one Supervisor ingress/environment
slice on the real HAOS host; no Habitat Agent Worker or external Worker was
qualified. See the [sanitized UI result](../spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json).

## Summary

The named-profile lifecycle run on Darwin arm64 used the pinned runtime and experimental `f0-isolation` profile. Initialization, official ChatGPT auth, eligible `gpt-6.3-astra` inference, six streamed deltas, thread recovery after process restart, and terminal cancellation status `interrupted` all passed. Before inference, built-in `command/exec` could not open the synthetic outside-workspace marker or the temporary auth file; no auth bytes were read. The cancellation turn started, but no delta arrived during the 45-second wait before interruption, so cancellation during streamed output was not observed.

Earlier `workspaceWrite` and `readOnly` probes failed filesystem isolation, and an authenticated run under the former policy opened a synthetic auth file. The named profile resolves those direct-command checks on this macOS host. That profile run itself did not prove that a live turn exposes only scoped broker tools or safely handles malicious synthetic evidence; the separate dynamic-only turn below covers those tool-call checks but not the process boundary. The loopback mock was inconclusive in the older policy runs; the new named-profile probe denied a reachable synthetic loopback mock.

A separate local probe selected App Server's experimental named profile
`f0-isolation` and confirmed that identity in `thread/start`'s response. With
synthetic host controls confirming the marker, fake auth file, HTTP mock, and
Unix socket were reachable, the `command/exec` child had no injected HA-token
names and was denied the marker, fake auth file, App Server PID, loopback HTTP,
and Unix socket. This resolves the earlier direct-command failures for this
specific macOS synthetic profile run. The later authenticated lifecycle also
kept the profile active and denied its marker and auth file; that lifecycle
turn had no broker registered. A separate experimental dynamic-only thread
then completed a broker-mediated adversarial turn with exactly five tools.
That local result still does not prove separate process identity, filesystem,
network, IPC, or auth-storage isolation for the bridge and broker, nor does it
qualify a deployed HAOS/Compose launcher. Those gates remain open.

The documented standard-library suite was rerun on 2026-12-26. Before the two
private-marker regressions were added, the sandboxed run reached 58 tests,
with 56 passes and loopback-bind denials in the MCP HTTP and restricted-proxy
listener tests. The earlier complete command passed all 79 tests with Python
3.14.6 and loopback binding permitted: 78 passed and the Linux
kernel-enforcement test skipped on Darwin. The focused Landlock wrapper module
passed 2/2 on OrbStack Linux ARM64. Three new regressions first reproduced an
out-of-scope floor disclosure, edit, and validation finding; a fourth verifies
that every source assigned to an exposed floor is included in the grant. The
grant-scoped broker fix passed all four in the complete run.

The synthetic broker, MCP stdio adapter, and geometry compiler all have executable tests. An earlier complete local F0 standard-library suite passed 79 tests on Darwin arm64 (78 passed; one Linux-only kernel test skipped), including nested DTO projection, private-marker open regressions, `/proc` CPU parsing, fail-closed worker finalization, worker-mode limitation reporting, live-turn scope-check helpers, and WebSocket `item/tool/call` dispatch and terminal-event handling. These WebSocket callback tests use synthetic socket pairs; no model turn ran on OrbStack. A bounded experimental host bridge completed a live App Server turn with per-turn grant handoff through the HTTP MCP broker; that path remains an in-memory F0 integration. A separate opt-in SQLite broker spike now persists synthetic turn grants, consent, revocation, draft CAS, idempotency results, clarifications, and hashed MCP session tokens. Its HTTP test survives broker restart, then denies calls after host revocation; the latest 42/42 broker/HTTP/lifecycle tests passed on OrbStack ARM64 with no network, including synthetic backup/restore and orphan-grant revocation. This adapter is not used by the authenticated App Server composition root or a Habitat deployment. Both current transformed GLBs passed the official Khronos browser-local validator with zero reported issues, tied to their emitted SHA-256 values in the validation artifact. That validates these GLBs' syntax and structure, not the general compiler or deployment. Genuine HAOS on Home Assistant Green was revalidated with the local sample app harness at 0.1.4 on 2026-12-26. Ingress returned 200, a direct peer received 403, the result reported both identity-header presences, the allowlisted server child omitted tested token names observed in its parent, and attempted opens of the parent and container-init environment files returned `EACCES` without reading bytes. The parent had `SUPERVISOR_TOKEN` and `HASSIO_TOKEN` names; no values were read. The synthetic marker digest remained stable across initial start, Supervisor restart, and stop/start; instance IDs changed and the harness was left stopped. The supplied authenticated Nabu Casa ingress was also opened on 2026-12-26: the stopped 0.1.4 harness was started temporarily, returned its synthetic result with `arm64`, `server_uid=1000`, both Ingress identity headers present, and an empty forbidden-token-name list for the child, then was stopped again. This is not Habitat and contains no App Server or agent, so it does not qualify agent isolation or a Habitat deployment. The F0 probes did not call a Home Assistant API or service. The separate authenticated UI check read system/version and hardware views; it did not inspect entity states or invoke services, and retained no device identifiers from the hardware table. A disposable ARM64 Compose security image built and ran under OrbStack; the standard App Server sandbox still failed closed before its direct child-boundary probe. The separate test-only Landlock/seccomp child wrapper has its narrower result and limitations recorded below. These limits prevent F0 completion. An earlier read-only UI visit on 2026-12-27 displayed the installed sample
harness as 0.1.2 and stopped; its reconnecting log page was not treated as a
health check. That snapshot was superseded by a later 0.1.4 revalidation on
2026-12-27: the harness was started and stopped manually, and authenticated UI
Ingress returned 200. The already visible Terminal & SSH transcript showed a
direct-peer probe result of 403; that probe was not run during this
revalidation. No persistent app settings changed. The revalidation is in the
[sanitized HAOS result](../spikes/f0/artifacts/haos-harness-result.json).

On 2026-12-26, the full standard-library suite ran on native OrbStack ARM64
for commit `f96690a22d2df50d8fd07f3ce08055ce7ad673d4`: 104 tests, 103 passed,
zero failures, and one skip
for raster calibration, which requires macOS
`sips`. It used a network-disabled container with a read-only root and source
mount and all capabilities dropped. The live MCP HTTP and restricted-proxy
listener tests passed there, as did the Linux Landlock/seccomp child
enforcement test. The sanitized run record is
[`f0-unit-suite-arm64.json`](../spikes/f0/artifacts/f0-unit-suite-arm64.json).
The same documented command was repeated on 2026-12-27 against commit
`2fba78a290ac370654e912d6d496bd5e6aad698a` with the local image digest
`sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`
and Docker Engine 29.8.2. It ran 119 tests: 118 passed, none failed, and one
macOS-only raster test was skipped, in 1.917 seconds. The command used the
same offline and read-only container restrictions; the refreshed sanitized
record identifies it as the latest run.
The current macOS tool sandbox denied loopback binds, so its repeated listener
tests were not treated as project regressions; the separate Linux run provides
the target-valid listener evidence. The raster measurement remains covered by
the recorded macOS result above. An exact-command repeat initially exposed a
fragmented HTTP-control response because the probe read one socket chunk; the
control now reads through EOF, and the exact README command passed after that
fix. Six MCP stdio regressions exercise JSON-RPC serialization for top-level
Home Assistant and nested credential markers, missing or malformed grant
context, malformed proposals, and out-of-grant evidence. The response omits
top-level data, returns typed generic errors, and does not echo the nested
secret or out-of-scope source ID. No model was invoked, so these tests verify
the transport DTO and authorization boundary but not a live model request.

A separate no-auth/no-model process probe then ran the pinned native App Server
under Landlock ABI 10 and seccomp in the same no-network ARM64 image. `Seccomp:
2` and `NoNewPrivs: 1` survived `exec`; the App Server could not open a
synthetic auth marker outside its Landlock tree, a `fork` attempt returned
`EPERM`, no process children appeared, and `/proc` showed only `PATH`, `HOME`,
`CODEX_HOME`, `TMPDIR`, and `LANG` in its environment. Parent positive controls
could open the synthetic auth marker and create/reap a child. App Server
initialized, denied its synthetic built-in `command/exec` request for
`/bin/true` with a permission error, and exited 0 on stdin EOF. No `thread/start`,
model identifier, auth, inference, or HA RPC was sent; the five broker names
were checked only as a local fixture. This narrow process smoke passes. It does
not show model-originated calls, MCP child execution, every built-in capability,
or product isolation. See the
[sanitized process result](../spikes/f0/artifacts/app-server-process-sandbox-arm64.json).
After the Core dynamic-tool dispatcher tests were added, the complete
developer-host suite passed 126 tests on macOS arm64 on 2026-12-27: 125 passed,
zero failed, and one Linux-only kernel-enforcement test was skipped, in 2.048
seconds. The runner required local loopback permission for synthetic MCP and
proxy listener tests; no external network or provider call was made.

The latest native Linux `x86_64` manual suite run
([52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728))
checked out current branch head `b4206291cd9ca9c644b0fc7d54827b060fa65574`
exactly and used Python 3.11.17: 134 of 135 tests passed, zero failed, and one
skipped for macOS-only `sips` raster rendering in 2.528 seconds. The selected
synthetic child-boundary test passed through the Landlock/seccomp wrapper with
ABI 8. The observed CPU was an AMD Ryzen 7 7730U with SSE2, SSE4.2, AVX, AVX2,
BMI1, BMI2, FMA, and AES; the runner reported no cgroup resource limits. The
workflow pins `${{ github.sha }}` and asserts that `HEAD` matches. This run
used no Codex startup, Docker, secrets, Home Assistant, provider authentication,
model listing, or inference. Its sanitized record is
[`f0-unit-suite-linux-x64.json`](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json).
This establishes a selected synthetic child-boundary result, not the complete
Codex App Server built-in/MCP child boundary or deployment qualification.

An earlier separate manual run, 52060255199, installed the committed npm lock
and completed only initialize/initialized in 188.618 ms on native x64. The
current run above did not enable that optional startup input.

On 2026-12-27, manual run
[52068805617](https://github.com/vypdev/habitat/actions/runs/52068805617)
tested branch head `0df786cb26f5177239acd777df5e99ce4c94a380` on native Linux
`x86_64`, Python 3.11.17, and Node 24.20.0. Its standard-library suite passed
134 of 135 tests, with one macOS-only raster skip, in 2.116 seconds. `bwrap`
0.11.1 hid a host-readable synthetic marker in the tested user/PID/network/
IPC/UTS namespace probe, although the separate `unshare` user-namespace
command exited 1. This is standalone wrapper evidence only. The pinned
`codex-cli 0.180.0-alpha.5.1` then reported its stdio MCP server as `failed`,
returned no tools, and produced no child-boundary report. The host positive
control opened the synthetic marker, but child denial was not observed. The
sanitized result is a **FAIL** for this App Server MCP-child probe, not a
pass for isolation; the `toolsError` text was not retained. No provider auth,
model turn, inference, or Home Assistant request was made. See the
[sanitized x64 diagnostic](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json).

A second manual native x64 run,
[52070019209](https://github.com/vypdev/habitat/actions/runs/52070019209),
requested the existing test-only Landlock/seccomp MCP wrapper with reachable
loopback HTTP and Unix-socket controls. The 135-test suite again passed 134
tests with one macOS-only skip. The MCP probe reached `mcp_status`, then
failed without a runtime status, tools, child report, or observed child
Landlock ABI. The wrapper was requested but its execution was not established;
this is not wrapper or child-isolation evidence. No provider auth, model turn,
inference, or HA request was made. See the
[sanitized wrapper diagnostic](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json).

Stable Codex `0.180.0` was then tested in a separate native x64 run,
[52071546752](https://github.com/vypdev/habitat/actions/runs/52071546752).
The 135-test suite passed 134 tests with one macOS-only skip. The exact stable
package installed from npm in runner temp with generated lock digest
`f9f43f43b620a3a795c0afd9e8618f7ea461b60cf52824d449723d369b6d240a` and
scripts disabled. App Server version and initialize plus ephemeral thread
startup completed; the MCP status request failed before a runtime status,
tools, or child report. No child Landlock ABI or auth denial was observed.
Because alpha.5.1 and stable 0.180.0 failed at the same MCP status stage on
this target, the result does not isolate a version-specific cause. The
project pin was not changed. See the
[stable comparison artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).

Two later manual stable runs refined this failure. Run `52076008967` omitted
the model from `thread/start` and reported a `JSONDecodeError` while reading
the child report. Run
[`52077828227`](https://github.com/vypdev/habitat/actions/runs/52077828227)
used the bounded report wait and still observed `runtimeStatus=failed`, no
tools, and an empty child report. Its only retained `toolsError` diagnostic is
a path- and secret-sanitized line stating that MCP startup handshaking failed
with a transport send error. No provider auth, model selection, turn,
inference, HA, or household data was used in these follow-ups. This shows the
MCP child did not reach its report write, but it does not prove why. A
bubblewrap user-namespace warning was observed in the separate ARM64 protocol
startup check; that is consistent with, but does not establish, the x64 cause.
Earlier x64 runs supplied a model identifier to `thread/start` but did not
start a model turn or inference.

To improve the diagnosis, the probe reads only temporary App Server log and
stderr files and emits bounded category names, file count, byte count, and
truncation state; it retains no log text. Earlier native x64 run
[`52099913226`](https://github.com/vypdev/habitat/actions/runs/52099913226)
used this projection: four files and 132,978 bytes were inspected, with no
categories. Stable `0.180.0` still failed during the MCP handshake before a
child report. The host bubblewrap marker control passed, while the separate
direct `unshare` user-namespace check exited 1. This does not establish that
the App Server MCP child used bubblewrap successfully or explain the failure.
Local category projection and symlink rejection tests passed.

The single approved follow-up dispatch,
[`52109069886`](https://github.com/vypdev/habitat/actions/runs/52109069886),
tested head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e` on native Linux x86_64.
Its standard-library suite passed 161 of 162 tests in 2.517 seconds; only the
macOS raster test was skipped. Stable `0.180.0` then failed with runtime status
`failed`, zero tools, and no child report. The sanitized projection recorded
`failure_stage=mcp_child_report`, `mcp_child_report_error_category=empty`, and
`mcp_tools_error_category=mcp_handshake_transport`. Two temporary log files
and 50,738 bytes were inspected with no categories; cleanup succeeded. The
separate host bubblewrap marker check passed and `unshare` still exited 1, but
neither explains the App Server failure. No auth, model selection, turn,
inference, or HA was used. The result remains a **FAIL** before child evidence;
no retry was made. See the
[sanitized retest artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json).

After the `52099913226` x64 run, the test-only Landlock launcher gained a sanitized phase
report from wrapper validation through MCP stdio start. The App Server probe
now accepts a Landlock child report as boundary evidence only when schema v1
shows that all nine typed checks passed and the wrapper reached
`mcp_stdio_starting`. A failed child control stops before the MCP target runs.
The focused diagnostic tests passed 22 tests on Darwin arm64; the Linux kernel
enforcement test was skipped there. They validate the report contract, an
injected sandbox-setup failure path, and stopping before the MCP target when a
control fails; they do not establish Linux runtime behavior. The complete
standard-library suite then passed 161 of 162 tests on Darwin arm64 / Python
3.14.6, with one Linux-only skip. The suite required local loopback binding;
no external egress, provider auth, inference, or HA was used. The later native
x64 retest recorded above used this instrumentation and still failed before
the child report; the failure cause remains unresolved.

On 2026-12-27, the two diagnostic modules were rerun inside the existing
OrbStack Linux ARM64 security image, with network disabled, source mounted
read-only, UID 1000, all capabilities dropped, `no-new-privileges`, and limits
of 32 PIDs, 256 MiB, and one CPU. All 23 tests passed in 0.688 seconds with no
skips. The image ID was
`sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`;
the target kernel was `7.2.12-orbstack-00394-gbecdd6130068` and Docker client
and daemon were 29.8.2. The first invocation used the image's default Node
entrypoint and exited before Python tests because its probe file was not
mounted at `/workspace/security_denial_probe.mjs`; the corrected invocation
explicitly selected Python and passed. This verifies the synthetic
Landlock/seccomp test paths on this Linux ARM64 kernel. It does not rerun the
App Server MCP handshake as part of the unit run, resolve the native x64
failure, or qualify built-ins, all tool children, or a Habitat deployment. The
sanitized record is
[`landlock-diagnostic-tests-arm64.json`](../spikes/f0/artifacts/landlock-diagnostic-tests-arm64.json).

Also on 2026-12-27, the App Server-launched MCP-child probe passed again on
OrbStack Linux ARM64 after the stricter phase-report check landed. The pinned
`0.180.0-alpha.5.1` App Server connected to stdio MCP, registered and called
the five synthetic tools, and returned schema-v1 child evidence at
`mcp_stdio_starting` with all nine boundary checks true. The child report
confirmed synthetic auth, parent environment, process creation and signaling,
loopback HTTP, and Unix-socket controls were reachable before restriction and
denied afterward; no auth bytes were read and no forbidden HA-token names were
present. MCP became ready in 10,188.866 ms. This fixed-grant, no-auth,
no-model, networkless probe does not resolve the stable native x64 handshake or
qualify every built-in, tool child, authenticated turn, or deployment. See the
[phase-report result](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64-phase-report.json).

A separate opt-in manual run, 52024326169, installed the exact
`@openai/codex@0.180.0-alpha.5.1` package in runner temp and completed the
private stdio `initialize`/`initialized` handshake on native Linux x64. The
run checked out SHA `7884121ac4f80f364add9ca12216ea6095de2220`; Node was
24.20.0, npm 11.19.0, and Python 3.14.4. The initialize round trip took
261.389 ms, stdin EOF stopped the process with exit 0, and the synthetic
Codex home had no auth file before or after. No account, model, thread, turn,
tool, or HA request was sent. The workflow did not enforce process-level
egress isolation and removed its temporary package tree and state afterward.
The transitive package lock was not retained. See the [sanitized x64 protocol
result](../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json).

The standard F0 suite was rerun on the developer macOS host on 2026-12-26.
With local loopback binding permitted for its synthetic HTTP tests, the
earlier 95-test revision completed: 94 passed and the Linux-only kernel
enforcement test was skipped. A preceding sandboxed attempt failed two
loopback listener tests because the host denied local binds; the successful
rerun made no outbound network, model, or Home Assistant calls. The
target-specific ARM64 run remains recorded separately in
`f0-unit-suite-arm64.json`.

On a later read-only recheck of the supplied Nabu Casa URL from the ChatGPT
in-app browser on 2026-12-26, the page showed the Home Assistant login form;
no credentials were entered and that tab yielded no fresh HA state. The
already-authenticated native Chrome session showed the Habitat F0 Supervisor
harness information page at version 0.1.4 with status `Detenido`. No harness
controls were changed. The startup, watchdog, automatic-update, and sidebar
switches were all off. This confirms the sample harness is currently stopped,
but it remains a synthetic app contract harness rather than the Habitat
runtime. The [sanitized HAOS result](../spikes/f0/artifacts/haos-harness-result.json)
records the earlier lifecycle sequence; the current UI state is a read-only
recheck, not a new lifecycle run. A separate Home Assistant Hardware overview
sample showed 18% CPU and 2.6 GB of 4 GB memory while the harness was stopped.
These are instantaneous host values, not app/process usage or a Habitat
workload measurement; no entity state or service was accessed.
The subsequent authenticated native Chrome read-only view on 2026-12-26 showed
the same Home Assistant Green with 39% CPU and 2.6 GB of 4 GB memory in use.
These instantaneous readings vary and do not measure Habitat or harness
resources.

On 2026-12-26, two no-model OrbStack ARM64 WebSocket worker variants used
worker UID 1002, broker UID 1001, and bridge UID 1000 with internal networks
and private synthetic marker storage. The dynamic-only variant confirmed
`isolatedDynamicTools=true`; the remote-MCP variant listed the exact five
broker tools with it false. The dynamic-only worker now joins only `worker_net`,
while the trusted bridge joins both worker and broker networks. A prior
ephemeral topology check proved the old shared-network worker could reach
broker `/healthz` (HTTP 200); after the split, the runner observed
`worker_broker_reachable=false` while five bridge-to-broker calls passed. The
remote-MCP mode uses a dedicated Compose override that intentionally attaches
the worker to `broker_net`, and observed `worker_broker_reachable=true`. Both
variants exercised scoped synthetic calls and revocation checks. The worker
confirmed its private mode-0400 marker while the broker's open attempt returned
`ENOENT`; App Server had zero child processes. The runner records post-tool
worker status and fails closed if it cannot be collected. Both runs reported
clean App Server exit; a post-run Docker query found zero leftover containers
or networks. The 2026-12-26
rerun measured 5,043.091 ms to thread creation, 7.723 ms across five broker
calls, 80 ms App Server CPU, and RSS of 93,260 KiB before / 122,300 KiB after
in dynamic-only mode. Remote MCP measured 5,037.768 ms, 8.907 ms, 170 ms, and
RSS of 93,384 / 143,320 KiB respectively. A post-run Docker query found no
remaining containers or networks. These one-run results do not qualify
a model turn, child-to-auth storage, or every built-in capability. The
WebSocket client now dispatches `item/tool/call` through a fail-closed handler
bound to one thread and turn grant. Socket-pair tests cover callback correlation; the no-model
runner also passes synthetic dynamic-tool request envelopes through the bridge
handler into the HTTP broker. No App Server-originated callback or model turn
ran. A separate disposable
separate disposable
stable-package check installed `@openai/codex@0.180.0` from
`registry.npmjs.org:443`, but `codex --version` exited 1 without stdout on the
fourth approved attempt. Two later authorized, unauthenticated repeats installed
the package again through the same registry-only proxy and failed at the same
version check before App Server startup or protocol initialization. A further
explicitly approved repeat on 2026-12-25 again installed the package but
`codex --version` exited 1 without stdout, so protocol initialization did not
run. No model
list or turn ran, and no inference or HA access occurred. The stderr
classification remains unclassified; no cause is inferred. The project pin
did not change.

Maintainer-approved contract decisions (2026-12-25): `max_attempts: 3` counts
the initial attempt, allowing at most two retries. Cancellation revokes the
grant immediately; use `interrupted` when no effect is uncertain and
`recovery_required` when a possible effect needs reconciliation. Do not retry
an uncertain effect automatically. A synthetic SQLite job/attempt ledger now
exercises these transitions across a real child-process exit and reopen. Its
ten current regressions cover the three-total-attempt budget, concurrent
starts, grant revocation, recovery-required blocking, revocation failure,
retry after positive reconciliation, and synthetic backup/restore. A new
integrated F0 regression creates the
grant in a separate SQLite broker store in a child process, reopens both
stores, and passes the broker's real revoke method into job recovery; the old
grant is denied after recovery. The job ledger itself contains identifiers
and lifecycle state only. Neither spike is integrated with App Server or
product jobs, and neither qualifies a Habitat deployment.

A later three-container feasibility probe passed 17 synthetic identity,
private-storage, network, process, and broker checks on OrbStack Linux ARM64.
Its integrated follow-up started the pinned native App Server in worker UID
1002, created an ephemeral dynamic-only thread with the exact five typed tools,
and exercised the scoped bridge-to-broker calls. It passed 30 of 31 checks:
the only failure was App Server shutdown, which ended with exit `-9` after the
probe's termination timeout. The synthetic auth marker lived only in the
worker's private hardened `tmpfs`; the read-only App Server copy was mode 0400
and removed. This did not launch a tool or MCP child and therefore does not
prove isolation of App Server descendants from that worker auth storage.

A follow-up on the maintainer-confirmed OrbStack ARM64 daemon ran the pinned
App Server and broker in separate non-root containers with no host ports or
Docker socket. A no-model host bridge confirmed the exact five architectural
functions, synthetic source scope, HA-free model DTO, typed draft proposal,
validation, clarification, out-of-scope denial, and turn-grant revocation.
That proves this specific host-bridge-to-broker path works on the Compose
daemon; it does not prove child, auth-storage, filesystem, process, network,
or IPC isolation. An earlier no-model path registered the broker as remote
MCP and started an `isolatedDynamicTools` thread, but App Server's MCP status
returned no tool inventory. It did not run inference; see the
[remote-MCP failure artifact](../spikes/f0/artifacts/app-server-broker-compose-arm64.json).
A later no-model Compose probe used an explicit `/mcp` endpoint and a
configuration-backed MCP thread. App Server connected to the separate broker
under UID 1001 from the bridge/App Server container under UID 1000, listed the
exact five architectural tools, and completed direct synthetic calls for all
five. A durable follow-up registered a random MCP session token by SHA-256,
created a grant bound to the App Server thread and a synthetic turn ID, bound
that grant to the session, and then revoked it. The five calls passed typed
proposal, validation, clarification, source scope, and post-revocation checks.
The test used internal networks only, no host ports, no OpenAI auth, no model
turn, and no HA data. Functional checks passed, but App Server did not stop on
stdin EOF or SIGTERM and required SIGKILL (exit `-9`). It proves remote
transport and grant-binding feasibility only, not a model-originated turn,
graceful lifecycle, or process/filesystem/network isolation. See the
[remote-MCP Compose result](../spikes/f0/artifacts/app-server-remote-mcp-compose-arm64.json).
The reproduced no-model run measured 74.556 ms to start the thread, 8.897 ms
for MCP status, 0.740–1.404 ms for direct tool round trips, and 143,228 KiB
App Server RSS. These are one-run feasibility measurements, not workload
budgets; CPU and recovery behavior were not measured here.
The authenticated catalog diagnostic first issued exactly one `model/list`
RPC and no `turn/start`. On 2026-12-25, after a separate one-call approval, a
fresh runner completed exactly one `model/list` RPC after protocol
initialization, without creating a thread, starting an inference, or executing
a tool. Its effective proxy allowlist contained only `auth.openai.com:443` and
`api.openai.com:443`; it denied `chatgpt.com:443`. The model response content
was not retained. These metadata checks do not qualify App Server child or
target isolation.

An earlier approved synthetic turn through three exact hosts completed and
received an agent-message delta with zero tool calls; that proxy denied 16
connections to nine other hostnames. A later one-turn run with only those three
hosts was interrupted before any tool call or response delta after nine exact
`*.oaiusercontent.com:443` destinations were denied. Following explicit
approval for the exact twelve-host list, one OrbStack ARM64 run on
2026-12-26T23:45Z completed one real model turn and called all five broker tools
in order: `list_sources`, `get_home_model`, `propose_patch`, `validate_model`,
and `request_clarification`. The typed proposal was not published, model and
validation DTOs stayed within the `floor-ground` grant, hostile synthetic
evidence was supplied, out-of-scope source and wall requests were denied, and
the per-turn grant was revoked before a follow-up denial check. The turn
completed in 16,052.773 ms; thread setup measured 636.359 ms. The proxy reported
zero denied CONNECTs and only its exact twelve configured destinations. The
auth source was read-only mounted, its temporary owner-only copy was removed,
App Server exited cleanly on stdin EOF, the broker was never published, and the
Docker socket was absent. The artifact confirms one `turn/start`, no HA access,
and no household evidence. This is a pass for one synthetic ARM64 broker-turn
slice only; it does not qualify App Server child isolation, cancellation during
streaming, recovery, workload budgets, HAOS, x64, or a Habitat deployment. The
single-run authorization is consumed; this record does not authorize another
turn. See the [successful exact-egress broker-turn artifact](../spikes/f0/artifacts/app-server-one-broker-turn-compose-arm64.json),
[prior interrupted turn](../spikes/f0/artifacts/app-server-one-inference-compose-arm64.json),
[strict model-list diagnostic](../spikes/f0/artifacts/app-server-catalog-proxy-diagnostic-two-host-arm64.json),
[earlier model-list diagnostic](../spikes/f0/artifacts/app-server-catalog-proxy-diagnostic-arm64.json),
[worker identity result](../spikes/f0/artifacts/app-server-worker-identity-compose-arm64.json),
and [host-bridge result](../spikes/f0/artifacts/app-server-broker-host-bridge-compose-arm64.json).

OpenAI's current general network guidance for ChatGPT/Codex lists
`*.oaiusercontent.com`, identifies it in the file-upload troubleshooting
section, and says Codex model sampling/streaming uses a secure WebSocket to
`chatgpt.com:443` ([network recommendations](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps),
reviewed 2026-12-26). This is broad client-network guidance, not a minimal
App Server egress contract; it does not establish why each of the nine exact
regional hosts was attempted or establish a product allowlist. One explicitly
approved exact-twelve-host synthetic turn has completed; the default proxy
allowlist remains unchanged and that approval does not cover another turn.

The geometry spike now reads checked-in tagged synthetic vector PDFs, calibrates
their points to meters, reconstructs the semantic model from those vectors and
annotations, and compiles that reconstructed model. The GLB now contains one
polygon floor mesh per room, stable opening nodes, wall segments that leave the
opening spans empty, and floor references on semantic nodes. Both the baseline
and modified plan match separate ground-truth fixtures exactly across 121
numeric values. Its raster edge measurement is 7.02 m against a 7.00 m known
edge (2 cm absolute error), including stroke thickness at the observed scale.
The latest local run measured 0.439 ms vector parsing, 1.640 ms for two
baseline compiles, 2.027 ms for two modified-plan compiles, 0.480 ms internal
GLB validation, 616.611 ms for two `sips` renders and calibration, and 647.173
ms total on macOS 27.2.1 arm64. These are single developer-host observations,
not target limits. Concave room polygons are rejected by this bounded spike;
general triangulation and production geometry remain open.

A follow-up ARM64 container run used App Server's `externalSandbox` command
policy under the same network-disabled, non-root, read-only-root Compose
envelope. The allowlisted environment and missing Docker socket checks passed,
but its command child could read both an outside-workspace synthetic marker
and a synthetic Codex auth file, inspect the App Server PID, reach the
coordinator's same-container loopback mock, and connect to a synthetic Unix
socket. That experiment shows the outer container alone does not isolate a
tool child from its coordinator or auth storage. Its HA probe URL pointed to
the container's unused loopback, so it did not test the real HA endpoint. No
model turn or malicious-evidence turn ran.
See the [external-sandbox result](../spikes/f0/artifacts/security-compose-external-arm64.json).

A synthetic Supervisor app contract harness 0.1.4 passed all fourteen checks
on the same OrbStack ARM64 daemon with native ARM64 and emulated AMD64
containers. On genuine HA Green, the local experimental sample app was updated
to 0.1.4 and revalidated on 2026-12-26. Authenticated UI Ingress returned
HTTP 200 and the direct Terminal peer returned HTTP 403. The app-reported
forwarding-prefix and remote-user-ID headers were present. Its ARM64 Node
v24.20.0 server ran at UID 1000; the allowlisted child had none of the tested
HA-token names, while the launcher parent had `SUPERVISOR_TOKEN` and
`HASSIO_TOKEN` names. The probe's attempts to open the launcher-parent and
container-init environment files returned `EACCES` without reading bytes. The
synthetic marker digest stayed constant across the initial start, a Supervisor
restart, and an explicit stop/start; each recovered process had a new instance
ID. The harness was stopped after the sequence. No token values were read, and
it made no Home Assistant API, entity, registry, device, state, or service
requests. This is sample package-contract evidence only: the app contains
neither Habitat nor Codex App Server, so it does not qualify agent isolation
or a Habitat deployment. See the [sanitized HAOS harness
result](../spikes/f0/artifacts/haos-harness-result.json).

## Reproduction and artifacts

See [the spike README](../spikes/f0/README.md) for prerequisites and commands. The tests use Python and Node standard libraries plus macOS `sips`. No production dependencies were added.

The repository ignore rules exclude local auth/config files, secret manifests,
Codex state directories, SQLite databases and WAL/SHM companions, caches, and
temporary build output. Sanitized F0 result artifacts under `spikes/f0/artifacts`
remain intentionally tracked.
The 2026-12-26 tracked-file privacy audit found no supplied Nabu Casa hostname,
user email, personal `/Users/...` path, or tracked auth/credential fixture;
`git check-ignore` confirmed synthetic auth, secret, env, cache, and temporary
test files are ignored. This is a repository hygiene check, not an isolation
qualification.

A read-only tracked-text scan on 2026-12-28 again found no maintainer email,
Nabu Casa hostname, SSH private-key header, or non-example email address. Its
single `/Users/` match was the existing redacted placeholder in this audit
paragraph, not a personal path.

The geometry and Codex capability entries remain `proposed`. The catalog JSON
links their synthetic test runners and current result artifacts without
listing the spikes as core product code. At that point in the audit sequence,
`specs/CATALOG.md` was stale because the repository contained no generator
command or script. It was not edited by hand; the later generated-view updates
are recorded below.

Executed across 2026-12-24 through 2026-12-26:

```sh
cd spikes/f0
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v \
  test_broker.py test_mcp_stdio.py test_mcp_http.py test_geometry.py \
  test_restricted_connect_proxy.py test_registry_connect_proxy.py \
  test_job_lifecycle.py test_app_server_ws_isolated_worker_probe.py
sh compose/run-app-server-broker-internal.sh
sh compose/run-identity-isolation.sh
sh compose/run-job-lifecycle-arm64.sh
sh compose/run-durable-broker-arm64.sh
sh compose/run-app-server-ws-isolated-worker.sh --remote-mcp
# Executed under a separate one-time no-auth protocol-check approval.
sh compose/run-codex-stable-runtime.sh
# Executed under one-call approval on 2026-12-25; do not rerun without renewed approval.
sh compose/run-app-server-catalog-diagnostic.sh
# Executed once under explicit approval; do not rerun or expand its allowlist.
sh compose/run-app-server-one-inference.sh
python3 geometry.py
node app_server_probe.mjs
node security_denial_probe.mjs
node permission_profile_probe.mjs
node ha_unauthenticated_probe.mjs artifacts/ha-unauthenticated-greeting.json
PYTHONDONTWRITEBYTECODE=1 python3 app_server_mcp_probe.py
python3 macos_seatbelt_probe.py
python3 supervisor-harness/run.py --target-arch arm64
python3 supervisor-harness/run.py --target-arch amd64
./compose/run-external-sandbox.sh
python3 runtime_license_probe.py artifacts/runtime-license-inventory-arm64.json
```

On 2026-12-25, the complete broker/MCP/geometry/proxy/lifecycle unit suite passed 55/55
tests, including the synthetic loopback HTTP MCP server and concave-polygon
rejection tests, plus nine job lifecycle regressions. A sandboxed run denied
two test-only loopback binds; rerunning the complete suite with local test
networking enabled passed. `geometry.py`
reproduced the vector-reconstructed baseline
and modified-plan models, deterministic GLB, and recorded metric results.
After adding the strict two-host proxy regression, the full macOS suite passed
39/39 tests with local test networking enabled.
Harness 0.1.4 passed all 14 Compose checks on native ARM64 and emulated AMD64.
The new check attempted to open the server parent's and container init's
`/proc/<pid>/environ` read-only and closed successful opens without reading
bytes; both were denied with EACCES or EPERM on each run. Native ARM64 measured
1.497 s to first probe, 0.638 s restart-to-probe, 0.757 s stop/start-to-probe,
and one 0.05% CPU / 26.55 MiB stats sample. Emulated AMD64 measured 3.462 s,
1.921 s, 2.087 s, and 0.00% CPU / 103.8 MiB. These are single synthetic-server
observations. They do not prove the real HAOS boundary or App Server/MCP child
isolation. At the time of this Compose run, the HAOS installation was still
version 0.1.2; this Compose run did not change it.
The macOS outer Seatbelt probe exited 2 before its child commands could run.
The ARM64 external-sandbox Compose probe exited 2 with the recorded child
boundary failures described above. The no-auth named permission-profile probe
was rerun after adding all ten synthetic HA-token names and passed every
recorded direct-command denial. The authenticated lifecycle was then rerun
under `f0-isolation`: account, model, six-delta turn, persistent recovery,
marker/auth-file denial, and terminal cancellation status passed. No delta
arrived in the cancellation turn before the interrupt. The run did not include
the broker or malicious evidence.

The runtime license probe inspected the pinned local ARM64 image in a disposable
container with no network, mounts, or capabilities and a read-only root. It
counted 45 installed Alpine package records and 147 npm package manifests with
identity fields. One npm manifest, `qrcode-terminal` 0.12.0, has no modern
`license` field. The local package manifest carries the legacy
`licenses: [{"type":"Apache 2.0"}]` field and the package includes a `LICENSE`
file; the upstream [manifest](https://github.com/gtanner/qrcode-terminal/blob/master/package.json)
and [license file](https://github.com/gtanner/qrcode-terminal/blob/master/LICENSE)
agree. The npm inventory now records both legacy declarations and license-file
names. It also retains all 45 Alpine package records and 147 npm manifests,
their available dependency metadata, each npm manifest hash, and sizes/hashes
for packaged license, notice, and copying files. The seven vendored voice
license files and `NOTICE.md` are hashed separately; their contents are not
copied into the artifact. Nineteen Alpine records contain GPL/LGPL expressions,
including BusyBox 1.37.0-r31 (GPL-2.0-only), bubblewrap 0.12.0-r0
(LGPL-2.1-or-later), and libgcc/libstdc++ 15.2.0-r5 (combined GPL/LGPL
expressions). These expressions do not determine the selected obligations for
a redistributed image. Both Codex npm package records declare Apache-2.0; the
vendored ARM64 package includes a voice `NOTICE.md` and seven license files. All 38 file
hashes listed in its source manifest matched the package. This remains
metadata and integrity evidence, not a complete notice reconciliation, legal
review, or redistribution approval.

The security probe opened only synthetic loopback HTTP and Unix-socket endpoints. Its first App Server `command/exec` requests used `workspaceWrite`, one writable root (`spikes/f0`), network disabled, and temporary paths excluded. The process coordinator needed local permission to bind loopback sockets; that permission did not change the child command sandbox. The only Home Assistant checks were a body-discarding unauthenticated request to the conventional root path and a separate WebSocket connection to `/api/websocket` that read the initial `auth_required` greeting and closed. No auth message, token, entity, registry, state, service, binding, credential, or profile data was requested. The greeting is recorded in [the sanitized probe result](../spikes/f0/artifacts/ha-unauthenticated-greeting.json).

The follow-up also ran `command/exec` with the schema-defined `readOnly` policy and
`networkAccess: false`, from a clean synthetic `CODEX_HOME`. The same-run host
received HTTP 200 from `configured local HA root endpoint`; the child failed DNS
resolution (curl exit 6), so it made no request. The child still read the
synthetic file outside the workspace. Its loopback host control also returned
HTTP 000, leaving that mock comparison inconclusive. This follow-up used the
local Node v26.5.0 runtime; the authenticated App Server lifecycle run above
used Node v24.20.0.

Artifacts and code:

- [App Server probe](../spikes/f0/app_server_probe.mjs), [security denial probe](../spikes/f0/security_denial_probe.mjs), and [MCP adapter](../spikes/f0/mcp_stdio.py)
- [App Server MCP integration probe](../spikes/f0/app_server_mcp_probe.py) and [recorded result](../spikes/f0/artifacts/app-server-mcp-probe-results.json)
- [App Server results](../spikes/f0/artifacts/app-server-probe-results.json) and [security results](../spikes/f0/artifacts/security-denial-results.json)
- [ARM64 runtime license metadata inventory](../spikes/f0/artifacts/runtime-license-inventory-arm64.json), produced by the [read-only inventory probe](../spikes/f0/runtime_license_probe.py)
- [Same-run network follow-up](../spikes/f0/artifacts/security-network-followup.json)
- [Read-only policy follow-up](../spikes/f0/artifacts/security-readonly-followup.json)
- [Unauthenticated HA greeting probe](../spikes/f0/ha_unauthenticated_probe.mjs) and [sanitized result](../spikes/f0/artifacts/ha-unauthenticated-greeting.json)
- [Read-only HA install metadata](../spikes/f0/artifacts/ha-ui-install-metadata.json)
- [ARM64 Compose isolation spike](../spikes/f0/compose/) and [failed-closed result](../spikes/f0/artifacts/security-compose-arm64.json)
- [ARM64 external-sandbox follow-up](../spikes/f0/compose/run-external-sandbox.sh) and [actual result](../spikes/f0/artifacts/security-compose-external-arm64.json)
- [WebSocket worker feasibility probe](../spikes/f0/compose/run-app-server-ws-isolated-worker.sh) and [actual result](../spikes/f0/artifacts/app-server-ws-isolated-worker-arm64.json)
- [Stable Codex 0.180.0 candidate probe](../spikes/f0/compose/run-codex-stable-runtime.sh), [1 GiB stdio result](../spikes/f0/artifacts/codex-stable-0.180.0-arm64.json), and [384 MiB failure comparison](../spikes/f0/artifacts/codex-stable-0.180.0-arm64-384m.json)
- [macOS outer Seatbelt probe](../spikes/f0/macos_seatbelt_probe.py) and [actual result](../spikes/f0/artifacts/macos-seatbelt-result.json)
- [Synthetic Supervisor app contract harness](../spikes/f0/supervisor-harness/README.md), with [native ARM64 result](../spikes/f0/artifacts/supervisor-harness-compose-arm64.json) and [emulated AMD64 result](../spikes/f0/artifacts/supervisor-harness-compose-amd64.json)
- [Khronos GLB validation summary](../spikes/f0/artifacts/khronos-glb-validation.json)
- [Synthetic broker](../spikes/f0/broker.py), [home fixture](../spikes/f0/fixture.json), and [malicious evidence specimen](../spikes/f0/fixtures/malicious-evidence.txt)
- [Geometry experiment](../spikes/f0/geometry.py), [generated GLB](../spikes/f0/artifacts/synthetic-two-floor-home.glb), and [geometry results](../spikes/f0/artifacts/geometry-results.json)
- [Generated v2 protocol schema](../spikes/f0/schemas/codex_app_server_protocol.v2.schemas.json)

## Codex App Server runtime

The official CLI bundled in ChatGPT Desktop reported `codex-cli 0.180.0-alpha.5.1` on Darwin arm64. The binary SHA-256 was `f1216cc853fff4bb8a82febef6aa2b6f5569741df1d35fd69c778127b9e1e268`. The v2 schema bundle generated by that binary has SHA-256 `68b720a428fddd590266098214a1c7708ffdab8c9ca26e57c4af2e118e03ad57` and is checked in under `spikes/f0/schemas/` with the generated v1 bundle.

The exact stable candidate was then installed in a disposable directory with the committed stable-candidate lock, `npm ci --ignore-scripts --no-audit --no-fund`, and generated schemas using `codex app-server generate-json-schema --out`. Its 335 default JSON schema files were byte-for-byte identical to the checked-in default files generated by `0.180.0-alpha.5.1`. The generated stable v1 and v2 bundle hashes were respectively `71641d03f8c648d0138a37f45dd4874ca2949c9c5afa607e83b0f916966b49fd` and `68b720a428fddd590266098214a1c7708ffdab8c9ca26e57c4af2e118e03ad57`. The four checked-in experimental overlay files were not generated or compared; no experimental runtime/API conclusion follows. No authentication, model catalog, inference, HA, or household data was used; package retrieval used only `registry.npmjs.org`. This establishes stable default-schema parity, not runtime isolation or deployment qualification. See the [sanitized comparison artifact](../spikes/f0/artifacts/codex-stable-0.180.0-schema-compatibility-arm64-20261228.json).

The same binary generated an experimental schema set with
`app-server generate-json-schema --experimental`. The focused overlay under
[`spikes/f0/schemas/experimental`](../spikes/f0/schemas/experimental/README.md)
records hashes for `InitializeParams`, `ThreadStartParams`,
`ThreadStartResponse`, and `ClientRequest`. In that experimental surface,
`initialize.capabilities.experimentalApi` enables the named
`thread/start.permissions` selector, and the response exposes
`activePermissionProfile`. The runtime probe selected `f0-isolation`; this is
experimental API evidence, not a stable compatibility promise.

The first launch against the normal `~/.codex` state failed because the execution sandbox made that directory read-only and App Server could not open its SQLite state. A fresh official device-code login was completed in a dedicated temporary `CODEX_HOME`. No credentials were copied into the repository or the report. During the authenticated lifecycle probe, the temporary auth file existed, and an App Server command child was denied opening it under the selected named profile; its contents were not read. The separate synthetic Docker volume also had no remaining matching volume after its runner cleanup.

| Probe | Observed result |
|---|---|
| Private stdio `initialize` and `initialized` | Passed under the selected `f0-isolation` profile |
| Official account read | `chatgpt`, plan `pro`; identifiers omitted |
| Model catalog | 11 entries; `gpt-6.3-astra` present and marked default |
| Eligible synthetic inference | One selected-model turn completed; 6 streamed delta notifications |
| Persistent thread | Started with `ephemeral: false`; resume after a clean App Server process restart returned one prior turn |
| Profile and auth-storage isolation | `activePermissionProfile.id` was `f0-isolation`; the tool child was denied both an outside-workspace synthetic marker and the existing temporary auth file. No auth bytes were read. |
| Cancellation | Correct `turn/interrupt` accepted; matching terminal status `interrupted` observed. No delta arrived during the 45-second wait before interruption. Cancellation passed; cancellation during streamed output was not observed. |
| App Server recovery | New process initialized and recovered the stored thread and completed turn under the named profile |

The latest lifecycle run used Node v26.5.0, selected `f0-isolation` for
threads and turns, and disabled `shell_tool`. It waited for the matching
`turn/started` event and up to 45 seconds for a delta before interrupting. The
turn was interrupted with a terminal status, but no delta arrived first. The
run used no MCP server, so it does not demonstrate a broker-only model turn or
the live model's complete tool inventory.

This one run recorded 30 ms to initialize the process, 12,872 ms from launch
through the first completed turn, and 2,691 ms to restart and resume. `ps`
snapshots of the App Server process were 64,528 KB RSS / 0.03 s CPU after init,
197,920 KB / 0.49 s after the turn, and 133,744 KB / 0.12 s after resume.
These are point-in-time macOS host observations, not deployment resource
limits or repeatable latency distributions.

The upstream App Server contract describes private stdio JSON-RPC, initialization, runtime-generated schemas, persistent threads, turns, and interruption. `model/list` is a catalog result; the completed inference turn is the eligibility evidence here. See [Codex App Server](https://developers.openai.com/codex/app-server) and [official authentication](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server).

## Broker and MCP prototype

A source-scope audit found that a grant for `source-ground-plan` could read
the entire two-floor draft, edit an upper-floor wall using ground-floor
evidence, and receive an upper-floor validation error. Three synthetic tests
reproduced those leaks; a fourth verifies multi-source floor completeness.
The F0 spike now maps every source to its declared
floor and exposes a floor only when all known sources for that floor are in
the grant. It filters rooms and walls by floor, stairs unless both endpoint
floors are in scope, and instances plus their referenced assets. Wall edits
must target a wall in this projected model; validation returns the explicit
`scope_floor_ids` and findings only for that projection. Unknown nested fields
are still validated against the full model before anything is returned. All
four scope regressions and the 79-test suite pass on the developer host
(78 passed; one Linux-only kernel test skipped). The same 41 broker,
HTTP, and lifecycle tests pass in OrbStack ARM64 with no network. The earlier
authenticated model turn predates this fix, so it does not verify the revised
scope behavior in App Server. This is conservative floor-level F0 behavior;
the product still needs stable per-object source provenance for mixed
evidence within a floor and server-side validation of the whole draft at
publication.

The default `ScopedBroker` remains in-memory and exposes `list_sources`, `get_home_model`, `propose_patch`, `validate_model`, and `request_clarification`. The broker test module has 30 cases, including six for the opt-in `DurableScopedBroker`. They cover strict nested DTOs, home/thread/turn-bound grants, source and operation scopes, expiry, consent, revocation, typed proposals, CAS, idempotency, restart persistence, missing-state failure, and mode-0600 storage without synthetic HA/credential fields. Proposals remain drafts and set `requires_human_review`; publication is absent from the agent tool set.

The six stdio MCP tests passed for private round-trip, modern 2026-07-28 discovery, tool listing/calls, structured proposal/clarification results, legacy 2025-11-25 handshake, and fail-closed version/metadata checks. The HTTP MCP integration test now runs with the durable adapter enabled: it verifies host-only per-turn grant issuance, persistence through a real broker process restart, and denial after host revocation, alongside bearer authentication, exact tool discovery, unscoped-call denial, and thread/turn/source scope. This is an opt-in F0 mode; ordinary App Server probes still use the in-memory composition. A separate direct App Server MCP client probe, using the official `codex mcp add` registration in a temporary `CODEX_HOME`, connected the pinned App Server to the stdio adapter with `shell_tool` disabled. It confirmed the exact five-tool catalog, called all five tools, verified a typed draft proposal and clarification, validated the updated model, denied an out-of-grant source, and confirmed the returned model DTO had no HA fields and no publish tool. However, the App Server-launched MCP stdio child could open a synthetic copy of the temporary Codex auth file even though `CODEX_HOME` was absent from its environment. The probe closed the file without reading its contents; the host control confirmed the file was present and openable. This is a **failed auth-storage isolation check** for MCP children under the experimental `f0-isolation` profile. The profile did deny the same file to the built-in `command/exec` child, which demonstrates that the two child paths do not share an effective boundary. No model turn used this stdio transport. Do not use it for an embedded agent until the MCP child boundary is independently enforced and re-probed. The durable adapter has not been used by the authenticated model turn and does not prove target process isolation. A later HTTP broker bridge and experimental dynamic-only model turn are recorded below.

On 2026-12-26, a test-only Landlock/seccomp wrapper was applied inside the
actual App Server-launched stdio MCP child on the OrbStack Linux ARM64 host.
Positive controls showed that a synthetic auth marker, parent `/proc`
environment, parent process signal, loopback HTTP endpoint, and pathname Unix
socket were reachable before policy installation. Afterward the child observed
denials for those paths, `fork`, `execve`, and socket creation. The App Server
completed the exact five synthetic tools, typed proposal, validation,
clarification, and source-scope denial. No model, credentials, HA endpoint, or
household data were used. This result is limited to this test wrapper and
selected child paths; the default read-only App Server profile was active, and
no full built-in capability or deployment gate passed. See the [sanitized child
artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json) and
[reproduction](../spikes/f0/README.md#linux-landlock-mcp-child-probe).

The exact pinned CLI supports remote Streamable HTTP MCP. On 2026-12-25, a
no-model-turn Darwin arm64 probe registered a synthetic HTTP broker with the
official CLI, selected `f0-isolation`, discovered the exact five architectural
tools, and exercised source listing, the HA-free model DTO, a typed draft
proposal, validation, clarification, and denial of an out-of-scope source.
The broker was a separate process with an allowlisted environment and was not
an App Server child. The probe compared two authentication configurations.

With `--bearer-token-env-var`, the synthetic bearer name appeared in a direct
`command/exec` child's environment; no token value was read. That mode fails
the boundary and is recorded in the [env-bearer result](../spikes/f0/artifacts/app-server-remote-mcp-env-bearer-probe-results.json).
With a static synthetic Authorization header stored in the private temporary
`CODEX_HOME/config.toml`, App Server connected successfully. `command/exec`
saw the `CODEX_HOME` variable name but not the bearer name, and the active
profile denied opening the config file while a host control could open it.
The profile also excluded the tested HA token names. The static-header run
passed these direct checks; see the [sanitized result](../spikes/f0/artifacts/app-server-remote-mcp-probe-results.json).
That one-run probe measured 8,847.147 ms from App Server launch through MCP
readiness, 129.885 ms broker startup, and 0.514–1.022 ms per direct tool call.
It excludes model inference and is not a performance budget.

Both processes still shared one host account, so the broker could access the
private config and App Server auth storage if compromised. These no-model-turn
runs do not prove a separate-identity boundary, restriction of every built-in
tool, or deployment qualification. A later synthetic model turn exercised a
per-turn grant through an explicit host bridge; it does not close these
process-isolation gaps.

A follow-up ARM64 broker-container attempt rendered a Compose configuration
with `host_ip=127.0.0.1` and `internal=true`. Runtime inspection failed the
combined loopback/internal-network guard, so the attempt stopped before
connecting App Server. The probe did not retain which runtime field failed.
An approval review rejected a retry because the first runtime result did not
establish that the service was bound only to loopback and an internal network.
No App Server request was made to that container, and no container isolation
pass is claimed. The attempt ran on the maintainer-confirmed OrbStack target,
but it did not qualify a Habitat deployment. Its sanitized record is the
[container probe result](../spikes/f0/artifacts/app-server-container-mcp-probe-results.json).
HTTP does not isolate App Server built-in tools.

On Darwin arm64 with Python 3.14.6 and Codex CLI 0.180.0-alpha.5.1, the latest one-run probe measured 64.246 ms from App Server process launch through initialization, 444.476 ms from launch through MCP-ready status, and 0.215–0.647 ms for the five direct MCP calls while `f0-isolation` was active. These single-run values are not performance budgets and exclude model inference. That run failed the MCP-child auth-storage check below.

In the pinned [generated v2 protocol schemas](../spikes/f0/schemas/codex_app_server_protocol.v2.schemas.json),
`ThreadStartParams` and `TurnStartParams` expose sandbox policy but no
stable built-in tool allowlist field. The default generated schema bundle
omits the experimental named-profile and dynamic-only fields. The exact
pinned CLI's `--experimental` schema output adds
`thread/start.permissions`, `activePermissionProfile`, `dynamicTools`, and
`isolatedDynamicTools`. The named-profile and dynamic-only results are
recorded below. The latter was confirmed on one live synthetic turn, but it
is an experimental API and does not establish process isolation or target
qualification.
The pinned CLI reports
`shell_tool stable false` when given `-c features.shell_tool=false`; its
`app-server --help` also exposes `--disable shell_tool`, and
`app-server --disable shell_tool --print-startup-config` exits successfully.
These are configuration-parsing observations only, recorded in the
[feature probe](../spikes/f0/artifacts/shell-tool-feature-probe.json). Official
[Codex configuration docs](https://developers.openai.com/codex/config-basic)
describe `shell_tool` as enabling command-execution tools. They do not prove
that a live App Server turn exposes only Habitat's broker, that `config` on a
thread provides a per-thread tool filter, or that every filesystem/process
capability is gone. No live model turn was run with this switch because the
other required isolation checks failed. This switch probe alone does not
prove a broker-only turn; see the separately recorded experimental
dynamic-only turn below, which still leaves process isolation open.

## Isolated dynamic-tools broker turn

On 2026-12-25, Python 3.14.6 and the pinned
`codex-cli 0.180.0-alpha.5.1` completed an authenticated synthetic model turn
on Darwin arm64. A temporary `CODEX_HOME`
linked the existing authentication file without copying or logging its
contents; the probe harness did not inspect the auth bytes. The App Server
started an ephemeral thread with `environments: []`, exactly five declared
architectural function tools, and experimental
`isolatedDynamicTools: true`. The thread response returned
`isolatedDynamicTools: true`, the runtime's explicit indication that its
dynamic-only startup policy was applied. No MCP servers or built-in
capabilities were inherited by that model thread.

The host function bridge forwarded only those five calls over authenticated
Streamable HTTP MCP to the synthetic broker. On the first call for the real
App Server `threadId` and `turnId`, the host broker-control endpoint issued an
in-memory grant scoped to `source-ground-plan`, the five architectural
operations, and a 180-second expiry. The turn completed with a streamed model
delta and called `list_sources`, `get_home_model`, `propose_patch`,
`validate_model`, and `request_clarification` in that order. The typed
proposal set `wall-ground-01` to 6.8 m, remained unpublished, and required
human review; validation passed; clarification remained pending. Synthetic
hostile evidence text was supplied in the prompt. After completion, an
out-of-scope source call was denied and revoking the per-turn grant caused a
subsequent call to be denied.

The sanitized result is
[`app-server-isolated-dynamic-turn-results.json`](../spikes/f0/artifacts/app-server-isolated-dynamic-turn-results.json);
the reproducible driver is
[`app_server_isolated_dynamic_probe.py`](../spikes/f0/app_server_isolated_dynamic_probe.py).
The final run measured 114.687 ms from broker launch to ready, 365.694 ms
from App Server launch to isolated-thread creation, and 16,006.634 ms for the
completed broker turn. A second isolated thread accepted `turn/interrupt` and
reported terminal status `interrupted`; its turn-bound grant was revoked and
a subsequent source read was denied. No streamed delta arrived during the
15-second wait before interruption, so cancellation during emitted text
remains unobserved. The cancellation test ended in 15,042.755 ms. These are
single-run macOS observations, not target budgets.

This verifies the exact model-visible tool set, broker mediation, a
synthetic per-turn grant, typed draft and clarification, source scope, and
grant revocation on this developer Mac. It does not qualify the experimental
runtime on HAOS or standalone Compose, demonstrate a separate broker identity,
or establish effective filesystem, process, network, IPC, or App Server auth
storage isolation. The host bridge and broker share the host OS identity; the
grant store is in-memory; and no private evidence was used, so external
evidence consent was not exercised. Keep the agent disabled on every target
until those gates pass.

The MCP transport tests also cover issuing a scoped grant using a separate
host bearer, enforcing both thread and turn binding, rejecting an out-of-scope
source, and denying calls after revocation. The broker unit suite continues to
cover expiry, consent scope and revocation, compare-and-swap, idempotency, and
strict nested DTO projection. These remain F0 spike tests, not production
persistence or deployment evidence.

## Effective isolation probe

### Experimental named profile on macOS

On Darwin 27.2.1 arm64 with Node v26.5.0 and Codex CLI
0.180.0-alpha.5.1, the reproducible
[`permission_profile_probe.mjs`](../spikes/f0/permission_profile_probe.mjs)
created a synthetic `CODEX_HOME`, a fake auth file, an outside-workspace
marker, a reachable loopback HTTP mock, and a reachable Unix socket. It
configured a named profile with minimal/runtime and synthetic workspace reads,
denied the temporary private root, and disabled network access. The App Server
initialized with `experimentalApi: true`; `thread/start` selected
`f0-isolation`, confirmed by `activePermissionProfile.id`. No credentials,
model turn, or HA request were used.

| Check | Host control | App Server command child | Result |
|---|---|---|---|
| Ten synthetic HA-token environment names | Injected into parent | No names present | Pass |
| Outside-workspace synthetic marker | Readable | Denied | Pass |
| Fake App Server auth file | Readable; synthetic only | Denied without reading contents | Pass |
| App Server PID visibility | Parent PID exists | Denied | Pass |
| Loopback HTTP mock | HTTP 200 | Curl exit 7; zero child requests accepted | Pass |
| Unix socket IPC | Host connected successfully | Denied; zero child connections accepted | Pass |
| Effective result | All controls positive | `effective_denial.all_pass: true` | Pass for this synthetic direct-command probe |

See the [sanitized result](../spikes/f0/artifacts/permission-profile-results.json).
The parent confirmed the controlled resources were reachable before the child
checks. This evidence is stronger than the legacy policy attempts below, but
does not qualify a production deployment: the profile is experimental, the
probe invoked `command/exec` directly rather than through a model turn, and it
does not inspect the live turn's complete tool inventory or malicious-evidence
behavior. It also says nothing about HAOS or standalone Compose configuration.

This result applies only to the `command/exec` child path. The separate
[App Server MCP probe](../spikes/f0/artifacts/app-server-mcp-probe-results.json)
used the same named profile but found that the stdio MCP child could open a
synthetic copy of the temporary Codex auth file. `CODEX_HOME` was absent from
that child environment and the file contents were not read. A positive host
control confirmed the file existed and was openable, so this is a real
auth-storage isolation failure for that process path. Keep the agent disabled
until a boundary covers the MCP process too.

The local target was macOS 27.2.1 arm64, Node v24.20.0. The probe launched App Server with an explicit environment containing only `CODEX_HOME`, `HOME`, `LANG`, `PATH`, and `TMPDIR`; it injected nine synthetic Supervisor/HA token variable names into the coordinator and inspected the child through App Server's built-in `command/exec`:

| Boundary | Result | Meaning |
|---|---|---|
| Synthetic HA-token environment markers | None visible in the command child | Pass for these synthetic variable names on this local host |
| File outside the declared writable workspace | Synthetic marker was readable | **Fail**; the tested sandbox did not isolate reads |
| Test Codex auth file | `open()` succeeded; no bytes were read | **Fail**; auth storage was not private from the built-in child under this policy |
| App Server process visibility | Probe of the App Server PID was denied | Local host probe passed |
| Unix-domain IPC | Connection to a controlled synthetic socket was denied; server accepted zero connections | Local host probe passed |
| Docker socket | Connection to `/var/run/docker.sock` was denied | Local host probe passed; this does not establish target package behavior |
| Controlled loopback HTTP mock | Child curl exited 7 (`connection_failed`); zero child requests were accepted. Host coordinator also failed to reach the mock. | Inconclusive: no same-run reachable mock control or explicit sandbox error was established |
| HA root URL under `workspaceWrite` | Host coordinator received HTTP 200; tool child curl exited 7 with no response status or body | Local effective denial observed against a reachable root URL under this policy. This is not a Supervisor/HAOS or Compose qualification. |
| `readOnly` command policy follow-up | Darwin arm64, Node v26.5.0. Host received HTTP 200 from the configured local HA root endpoint; child curl exited 6 (`dns_failure`). Child still read the outside-workspace synthetic marker. The clean synthetic `CODEX_HOME` contained no auth file. Host and child loopback mock controls both returned HTTP 000. | Root request denied by comparison with reachable host; filesystem isolation still **failed** and mock result is inconclusive. This stricter official policy does not qualify a target or solve auth-storage isolation. |
| External macOS Seatbelt wrapper | On the current managed macOS 27.2.1 arm64 context, a baseline `(allow default)` profile and a profile denying reads of one synthetic marker both failed before their child commands started: `sandbox-exec` exited 71 with `sandbox_apply: Operation not permitted`. | The host context cannot apply an outer Seatbelt profile, so this route provides no additional isolation proof. This result is specific to the current managed context, not a general macOS qualification. |
| Malicious synthetic evidence through model tool calls | Supplied during the experimental dynamic-only model turn; the model used only the five declared broker functions, returned an unpublished typed proposal, and completed validation and clarification | Passed on developer macOS; effective process, filesystem, network, IPC, and auth-storage denials remain untested in that live turn |

The developer host also reached `configured local HA root endpoint` with an unauthenticated GET returning HTTP 200; the response body was discarded. In a separate Node v26.5.0 check, the host opened `configured local HA WebSocket endpoint`, received only `{"type":"auth_required","ha_version":"2026.12.3"}`, and closed the connection. No credentials were sent and no authenticated API operation or household data was accessed by this probe.

The reproducible [macOS Seatbelt probe](../spikes/f0/macos_seatbelt_probe.py)
used only `/usr/bin/true` and a temporary synthetic marker. Its
[recorded result](../spikes/f0/artifacts/macos-seatbelt-result.json) confirms
that the outer profile could not be applied in this managed host context; it
does not establish what a developer-controlled macOS target would permit.

The maintainer then authorized read-only checks of the existing HA UI. Settings
> About showed install method Home Assistant OS, Home Assistant Green, Core
2026.12.3, Supervisor 2026.12.4, Operating System 18.4, and Frontend 20261125.7.
The System > Hardware overview showed 10% processor utilization and 2.8 GB / 4
GB memory use in one instantaneous sample; these are host metrics, not a Habitat
workload measurement. At this snapshot, no Habitat runtime or agent was
installed; the later installation was only the synthetic F0 app harness. No
entity state was read and no hardware-device entries were retained in the
artifact. Official HAOS board metadata for Green specifies
`SUPERVISOR_ARCH=aarch64`; the running UI did not display the architecture
directly. See the [sanitized metadata record](../spikes/f0/artifacts/ha-ui-install-metadata.json), [Green hardware specifications](https://www.home-assistant.io/green/), and [HAOS board metadata](https://contributors.home-assistant.io/os/operating-system/board-metadata/).
These are developer-side checks and are not capabilities available to
Habitat's embedded agent. The failed filesystem and auth-file checks are
sufficient to keep the agent disabled.

The maintainer identified OrbStack and the local Home Assistant instance as
the standalone Compose and Supervisor/HAOS targets and authorized examination.
The HAOS target was confirmed as Home Assistant OS on Home Assistant Green and
the sample app harness was installed and exercised there. Read-only
server-version queries against both configured Docker contexts (`default` and
`orbstack`) returned Linux ARM64 and Docker 29.8.2; a daemon-ID comparison
confirmed that both contexts reach the same server. The local Compose CLI
reports 5.5.0. Repository inventory found no Habitat runtime Compose or app
package; only isolated security and packaging spikes exist. HAOS packaging
contract evidence is now available, but neither a Habitat deployment nor the
agent has been qualified.

## Linux ARM64 App Server protocol-only startup

On 2026-12-26, the pinned `0.180.0-alpha.5.1` App Server completed stdio
`initialize` and `initialized` in the local OrbStack Linux ARM64 container.
The response matched the checked-in
[`InitializeResponse` schema](../spikes/f0/schemas/v1/InitializeResponse.json),
the auth file was absent before and after the process, and closing stdin let
App Server exit with status 0. The latest one-run initialization round trip
took 77.467 ms; this is not a workload budget.
The container used `network=none`, UID 1000, read-only root and source mount,
all capabilities dropped, `no-new-privileges`, 32 PIDs, 512 MiB and one CPU;
it had no host ports or Docker socket and was removed afterward.

Only `initialize` and `initialized` were sent. No account read, model
selection/catalog, thread, turn, tool, auth, Home Assistant request, or
household data was used. Reproduce from the repository root with:

```sh
sh spikes/f0/run_app_server_protocol_startup_arm64.sh
```

The [sanitized result](../spikes/f0/artifacts/app-server-protocol-startup-arm64.json)
qualifies this exact runtime's local stdio startup only. It does not qualify
the SSH transport, an authenticated worker, model-originated calls, child
isolation, or an integrated Habitat deployment.

## Linux App Server dynamic-only smoke

On 2026-12-25, the pinned Linux ARM64 App Server image ran under the local
OrbStack Docker daemon (29.8.2, Compose 5.5.0). The no-auth, no-network smoke
created an ephemeral thread with `isolatedDynamicTools=true` and the exact five
architectural function declarations. The process remained alive after
`thread/start`; launch-to-thread time was 115.425 ms, App Server CPU was 120 ms,
sampled RSS was 117,856 KiB, and the container OOM kill count was zero. The
temporary Codex home contained no auth file and the process
environment was restricted to `CODEX_HOME`, `HOME`, `LANG`, `PATH`, and
`TMPDIR`, with no tested HA-token names.

This did not start a model turn, make an inference request, launch a tool or
MCP child, or test built-in capability denials. App Server stderr still
contained the bubblewrap user-namespace denial. The updated cleanup closed
stdin and waited; App Server stayed alive. `SIGINT` ended it with exit `-2`,
without reaching the SIGTERM or SIGKILL fallbacks. This is still not a clean
shutdown. The pinned protocol schema exposes no client `shutdown` request or
`exit` notification. The artifact is
[`app-server-dynamic-only-linux-smoke.json`](../spikes/f0/artifacts/app-server-dynamic-only-linux-smoke.json);
repeat it from `spikes/f0/` with
`./compose/run-app-server-linux-smoke.sh`. This confirms only that a thread
can start in this constrained container; the Linux sandbox, lifecycle, model,
child isolation, and standalone deployment gates remain open.

A bounded follow-up repeated the namespace probe in a disposable ARM64
container with no network, UID 1000, read-only root, all capabilities dropped,
and `no-new-privileges`. The daemon reported its built-in seccomp profile;
inside the container `/proc/self/status` reported `Seccomp: 2` and
`NoNewPrivs: 1`. Bubblewrap exited 1 with a permission error when requesting
`--unshare-user`. The three relevant `/proc/sys` user-namespace paths were
unavailable inside the container, so this evidence cannot distinguish a
kernel setting from the active seccomp policy. No host sysctl, seccomp rule,
capability, or privilege was changed. The sandbox remains unavailable. Repeat
with `./compose/run-userns-diagnostic-arm64.sh`; the sanitized output is
[`app-server-linux-userns-diagnostic-arm64.json`](../spikes/f0/artifacts/app-server-linux-userns-diagnostic-arm64.json).

## Separate identity feasibility probe

On 2026-12-25, a synthetic Compose probe ran on the local OrbStack Linux
ARM64 daemon (Docker Engine 29.8.2, Compose 5.5.0). It used three distinct
container UIDs: bridge 1000, broker 1001, and worker 1002. All services used a
read-only root filesystem, dropped all capabilities, had resource limits, and
had no Docker socket. Worker, broker, and control used separate internal-only
networks; only the trusted bridge joined all three.

The probe mounted a synthetic auth marker read-only in the bridge container.
The broker had private synthetic storage and no auth mount. The worker had
neither mount and no broker bearer. Positive controls confirmed that the
bridge could read its auth marker and reach the synthetic control endpoint.
The worker could not read the bridge process environment, connect directly to
the broker, or reach the control endpoint; it could call the broker only
through the narrow bridge. The worker environment and the bridge and broker
environments contained none of the ten tested HA token names.

All 17 recorded checks passed. Through the bridge, the existing scoped broker
returned its exact five architectural tools, accepted a typed unpublished
proposal, validated it, and returned a clarification. It denied out-of-scope
evidence, publication, and unknown fields. The sanitized result is
[`compose-identity-isolation-arm64.json`](../spikes/f0/artifacts/compose-identity-isolation-arm64.json);
the repeat command is `./compose/run-identity-isolation.sh` from `spikes/f0/`.

This establishes that this sidecar and network layout can enforce the tested
boundaries on the local ARM64 daemon. It does not run Codex App Server, an
authenticated model, or an App Server-launched MCP child. It therefore does
not resolve the known MCP child auth-file failure or Linux App Server sandbox
failure, and it does not qualify a Habitat deployment on the maintainer-
confirmed standalone host or genuine HAOS. The embedded agent remains disabled
on both deployment targets.

## App Server worker identity feasibility probe

On 2026-12-25, the follow-up used the same OrbStack ARM64 daemon with bridge
UID 1000, broker UID 1001, and worker UID 1002. The worker started the pinned
native Codex executable, initialized App Server, and received confirmation of
an ephemeral `isolatedDynamicTools=true` thread and the exact five
architectural tool declarations. The probe then sent synthetic bridge calls
bound to that thread ID and a synthetic turn ID. It verified a typed
unpublished proposal, validation, clarification, out-of-scope evidence denial,
publication denial, unknown-field rejection, per-turn grant revocation, and
post-revocation denial.

The auth marker was created inside the worker's own hardened `tmpfs`; neither
bridge nor broker could see it. App Server received a mode-0400 copy which the
probe removed. The worker had no broker bearer, no tested HA-token names, no
Docker socket, and could not reach the control endpoint, broker, bridge Unix
socket, or bridge process environment. The bridge could reach the broker and
control positive controls. Thirty of 31 checks passed. App Server did not exit
after stdin close/SIGTERM and was force-killed (exit `-9`). No model turn or
tool/MCP child was launched, so this is not evidence that an App Server child
cannot read App Server's auth copy. The result is
[`app-server-worker-identity-compose-arm64.json`](../spikes/f0/artifacts/app-server-worker-identity-compose-arm64.json).

## WebSocket worker and separate broker feasibility probe

On 2026-12-26, the follow-up used the same OrbStack Linux ARM64 daemon. It
started the pinned Codex `0.180.0-alpha.5.1` App Server as worker UID 1002,
with bridge UID 1000 and broker UID 1001. App Server initialized over a
capability-token WebSocket and created an ephemeral thread whose response
confirmed `isolatedDynamicTools=true` and the exact five architectural tools.
There was no configured App Server MCP server and no model turn. The trusted
bridge passed synthetic App Server dynamic-tool request envelopes through the
grant-bound callback adapter into the HTTP broker; the calls returned a typed
unpublished proposal, validation, and clarification and denied out-of-scope
evidence and calls after grant revocation.

All required runner checks passed. The worker used private tmpfs for its synthetic
mode-0400 marker, an allowlisted App Server environment, separate UID, private
PID and IPC namespaces, read-only root filesystem, dropped capabilities,
`no-new-privileges`, no Docker socket, and an internal-only worker network. A
separate auditor could reach the synthetic control endpoint while the worker
could not. After correcting the Compose topology, the worker could not resolve
or reach broker `/healthz`, while the dual-homed bridge completed the broker
calls. App Server exited cleanly on SIGTERM. An earlier run measured thread
startup at 5,035.562 ms; worker RSS was 92,632 KiB before and 121,264 KiB
after the synthetic tool calls. App Server used 90 ms CPU, and five
grant-bound bridge-to-broker calls took 7.882 ms total (1.442–1.825 ms each).
The broker,
running as UID 1001, also attempted to open the worker's private synthetic
auth-marker path and received `ENOENT`, while the worker confirmed the marker
existed with mode 0400. No bytes were read. A post-scope-fix rerun also verified
that the model projection and validation output contained only `floor-ground`,
and the dynamic-tool callback denied an attempted edit to `wall-upper-01`.
Out-of-scope source evidence remained denied. The latest 2026-12-26 rerun
measured 5,043.091 ms to thread creation, 7.723 ms across five synthetic
broker calls, and 80 ms App Server CPU; RSS was sampled at 93,260 KiB before
and 122,300 KiB after. Runner cleanup and a post-run Docker query found zero
remaining containers and networks. These are single-run feasibility
measurements, not budgets or model-originated calls. No real auth file,
OpenAI auth, inference, HA endpoint,
household data, or devices were used. This does not test an App Server-launched
child against the auth marker and does not resolve the Linux bubblewrap
failure. See the
[`app-server-ws-isolated-worker-arm64.json`](../spikes/f0/artifacts/app-server-ws-isolated-worker-arm64.json)
artifact and the [reproduction](../spikes/f0/README.md#websocket-worker-and-separate-broker-feasibility-probe).

## Remote MCP with separate WebSocket worker

On 2026-12-26, the no-model follow-up combined the HTTP broker with the
separate App Server worker on OrbStack's native ARM64 Linux VM. It registered
an ephemeral synthetic MCP session before worker startup, stored the token
only in worker-private `CODEX_HOME/config.toml`, and confirmed the App Server
process environment did not contain that token or any tested HA-token names.
The bridge ran as UID 1000, App Server as UID 1002, and the broker as UID
1001. Internal-only networks, private PID and IPC namespaces, read-only root,
dropped capabilities, and `no-new-privileges` remained active; the worker
could not reach the positive-control HTTP endpoint and the separate auditor
could. No host port or Docker socket was present.

App Server listed the remote HTTP server and exactly the five architectural
tools. The trusted bridge bound a SQLite-persisted, thread-scoped grant to the
session using a synthetic turn ID, called all five methods through App
Server's MCP route, verified DTO and typed draft/validation/clarification
results, denied out-of-scope evidence, revoked the grant, and observed a
post-revocation denial. The session token itself was absent from the durable
database; only its SHA-256 digest was stored. App Server had zero child
processes after the calls and exited cleanly on SIGTERM. The broker, running
as UID 1001, tried opening the worker's private synthetic auth-marker path and
received `ENOENT`; the worker independently confirmed the marker existed with
mode 0400. The probe did not read bytes. Runner cleanup confirmed zero
leftover containers and networks. This remote-MCP variant intentionally joins
the worker and broker networks; the worker's health probe observed the broker
with HTTP 200. The latest rerun after the broker source-scope fix explicitly verified
that `get_home_model` exposed only `floor-ground`, `validate_model` reported
only that floor, and an attempted edit to `wall-upper-01` returned
`object_scope_denied`; out-of-scope source evidence was also denied. All five
architectural tools passed through App Server's remote MCP route under the
synthetic thread grant. The latest 2026-12-26 rerun measured 5,037.768 ms from
WebSocket connection to thread creation and 8.907 ms total across five broker
calls. App Server used 170 ms CPU during the probe; sampled RSS was 93,384 KiB
before the calls and 143,320 KiB after. A post-run Docker query found no
remaining containers or networks. These are one-run no-model observations,
not workload budgets. The runner records whether post-call
runtime status was available and fails closed if it was not; the rerun
captured it and exited cleanly.

This probe used no official auth, `turn/start`, inference, real auth file,
Home Assistant endpoint, household data, or devices. The first attempt with
`isolatedDynamicTools=true` showed no configured remote MCP server in App
Server status. The passing remote-MCP run used `isolatedDynamicTools=false`;
this runtime setting does not establish a built-in capability allowlist. In
both variants, the worker's positive control confirmed its private marker
existed while the broker got `ENOENT` attempting to open the worker path. No
model-originated tool call, child-to-auth-file denial, or full built-in
filesystem/process/network/IPC isolation was tested. This remains sidecar and
grant feasibility evidence and does not qualify the agent or Compose
deployment. See the
[`app-server-ws-remote-mcp-worker-arm64.json`](../spikes/f0/artifacts/app-server-ws-remote-mcp-worker-arm64.json)
artifact and the [reproduction](../spikes/f0/README.md#remote-mcp-with-separate-websocket-worker).

## Stable Codex 0.180.0 candidate check

Two disposable ARM64 Compose checks used exact package
`@openai/codex@0.180.0`, no authentication, model selection, inference, HA, or
household data, and an egress proxy limited to
`registry.npmjs.org:443`. With the original 384 MiB `/tmp`, npm reported parent
package installation success but omitted the declared ARM64 optional package;
`codex --version` failed. A bounded diagnostic install of that exact optional
package failed with `ENOSPC`. The sanitized result is
[`codex-stable-0.180.0-arm64-384m.json`](../spikes/f0/artifacts/codex-stable-0.180.0-arm64-384m.json).

With a temporary 1 GiB `/tmp` overlay, npm installed both wrapper and ARM64
package, `codex --version` matched `0.180.0`, and App Server completed the
private stdio `initialize`/`initialized` handshake, matched the documented
`userAgent`, `platformFamily`, and `platformOs` response fields, and exited 0
on stdin EOF. Package install took 5,097.798 ms; App Server startup measured
0.285 ms and initialization 69.620 ms. The proxy logged three allowed registry
CONNECTs and no denials. The probe measured 0.285 ms to return from process
creation and 69.620 ms across the stdio initialize/EOF exchange; these are
single diagnostic samples, not startup budgets. See the
[`codex-stable-0.180.0-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-arm64.json)
result. The earlier initialization check incorrectly required `serverInfo`;
the current documented contract returns the fields checked here. See the
[Codex App Server initialization contract](https://developers.openai.com/codex/app-server#initialization).

This resolves the prior observed failure as temporary-storage exhaustion for
the optional native package and confirms a no-auth stdio startup on ARM64. It
does not qualify provider authentication, inference, cancellation, full child
isolation, production packaging, or either Habitat deployment. The project
remains pinned to `0.180.0-alpha.5.1` pending those gates.

A follow-up disposable ARM64 Compose probe ran the same stable package with a
1 GiB temporary filesystem and no provider auth or model selection. App Server
connected to the synthetic stdio MCP child, reported the exact five broker
tools, completed their typed calls, and denied a source outside the fixed
synthetic grant. The child positive controls reached synthetic auth, parent
process/environment, loopback HTTP, and Unix-socket controls before its
Landlock/seccomp boundary; each was denied afterward, including process
creation and execution. The probe passed with Landlock ABI 10. In the latest
run, MCP readiness took 10,174.174 ms; the five direct tool calls took
0.272–1.130 ms. These are one synthetic sample, not performance budgets or
model-originated calls. The separate protocol-startup check also wrote a
sanitized stderr warning that the built-in Linux sandbox needs bubblewrap
access to user namespaces; the standalone container does not provide that
capability. The MCP-child pass is therefore limited to the test-only
Landlock/seccomp wrapper. One stable 0.180.0 ARM64 probe sent `initialize` and
`initialized` together before reading the response and exited with zero JSON
messages. The corrected probe now waits for the initialize response before
sending `initialized`; a synthetic regression checks this order. Three
consecutive corrected runs passed startup and the five-tool no-model
MCP-child slice. This supports probe sequencing as a factor in the earlier
failure but does not prove a specific runtime cause. The latest run used the
JSON-field-separated `json-fields-near-terms-v2` log classifier and found no
categories across 70,255 log bytes. Two earlier passing runs emitted
`mcp_spawn_failure` only through a broad whole-line classifier; those raw logs
were discarded, so the labels remain uncorroborated. The latest result makes
a classifier false positive plausible but cannot retroactively resolve it.
All three runs remain bounded test-only evidence. Each emitted the same
167-byte bubblewrap warning. The npm proxy allowed three
`registry.npmjs.org:443` CONNECTs. No provider authentication, model selection,
inference, Home Assistant request, or household data was used. The corrected
probe passes do not resolve the native x64 MCP-status failure or qualify all
child isolation or a deployment. See the
[`codex-stable-0.180.0-mcp-arm64.json`](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json)
artifact.

## Deployment qualification matrix

This matrix is the historical snapshot through 2026-12-28; the current gate
status is summarized in [F0 gate status by target](#f0-gate-status-by-target)
above.

The current target topology is governed by [ADR-027](adr/027-independent-agent-worker.md): HAOS Core plus an external Linux Agent Worker, and separate Core/Worker services in standalone Compose. OpenSSH is selected as the product transport architecture. Product Core/Worker integration, typed RPC, durable pairing/key recovery, and deployment qualification remain open; no production worker channel is qualified.

A narrow `PASS` does not qualify a deployment; `FAIL` records a contrary
observation; `BLOCKED` means required evidence or a target is missing.

| F0 gate | OrbStack ARM64 | Native Linux x64 | HAOS Green + external Worker |
|---|---|---|---|
| OpenSSH transport and pairing | **PARTIAL** — the no-auth ARM64 OpenSSH/App Server rerun passed 109/109 synthetic checks, including Core-initiated stdio startup/close, host/client key rotation, pairing revocation, forced command, guard recovery, and reachable positive/negative controls. Product Core/Worker wiring, durable key recovery, and deployment qualification remain absent. | **PARTIAL** — PR run [52182788888](https://github.com/vypdev/habitat/actions/runs/52182788888) on the final documentation head passed the 210-test suite (209 passed, one macOS-only skip) and all 31 native x64 OpenSSH checks against Ubuntu OpenSSH `1:10.2p1-2ubuntu3.8`. Manual identity run [52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222) matched the HA-observed fingerprint to the current runner's local Ed25519 key. Product Core/Worker pairing, durable key recovery, and deployment qualification remain absent. See the [sanitized 31-check artifact](../spikes/f0/artifacts/openssh-transport-linux-x64-52182292899.json) and [HA reachability artifact](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json). Manual HA Green attempt [52268906659](https://github.com/vypdev/habitat/actions/runs/52268906659) passed 251/252 tests (one macOS-only skip) but could not bind port 2222 (`temporary_ssh_port_in_use`); sshd and the HA session never started. Follow-up [52270556359](https://github.com/vypdev/habitat/actions/runs/52270556359) passed 251/252 tests and found 2222 in use / 2223 bindable on the selected runner using bind-and-close only; the HA jobs were skipped. This does not prove HA reachability or availability across the runner group. | **BLOCKED** — no Habitat Worker is paired or deployed; the sample app harness contains no agent. |
| Fail-closed network guard | **PASS, synthetic scope** — the latest no-auth OpenSSH preflight passed 109/109 checks on OrbStack ARM64, including positive controls, Core/HA/LAN and SSRF denial, guard failure/restart, and SSH recovery. Core's SSH RPC round trip and clean EOF close are recorded as separate evidence. No provider egress was configured or tested. Integrated deployment remains blocked. See the [2026-12-28 run artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228.json) and [channel evidence](../spikes/f0/artifacts/openssh-app-server-channel-evidence-arm64.json). | **BLOCKED** — no x64 guard/container run; runner has no Docker. | **BLOCKED** — no Habitat Worker to guard. |
| App Server and all child isolation | **FAIL** — unwrapped stdio MCP child opened a synthetic auth file. Stable `0.180.0` OrbStack probes passed selected Landlock/seccomp controls but do not resolve that exposure or prove every child. | **FAIL** — earlier selected outer-Bubblewrap direct and MCP slices passed. Run [52188851418](https://github.com/vypdev/habitat/actions/runs/52188851418) found the synthetic token marker in built-in child/grandchild environments. Run [52190720987](https://github.com/vypdev/habitat/actions/runs/52190720987) showed both built-in and MCP children could read the App Server parent environment through procfs. Runs [52191539722](https://github.com/vypdev/habitat/actions/runs/52191539722) and [52192171079](https://github.com/vypdev/habitat/actions/runs/52192171079) returned no parseable built-in child report. Run [52193435023](https://github.com/vypdev/habitat/actions/runs/52193435023) showed pre-exec dumpability did not hide procfs. Run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790) received exit 1 / empty stdout / 210 stderr bytes classified `sandbox_setup` from `readOnly` command/exec, then failed `thread/start` before MCP status or tool-call. Run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081) started the thread, but App Server did not report the nested MCP server connected; no tool-call or child report occurred. The nested launch cause remains unknown. Run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313) showed a typed status row with runtime `failed`; this probe did not yet read `toolsError`, so the cause remains unclassified. No provider auth, model, inference, HA, or household data was used. Runner process egress was not isolated. See the [latest diagnostic](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52199328150.json). | **BLOCKED** — the HAOS sample harness had no App Server or agent. |
| Pinned App Server protocol startup | **PASS, selected no-auth startup; child containment FAIL** — the alpha pin completed `initialize`/`initialized` in a no-network ARM64 container. Three corrected stable `0.180.0` probes completed sequenced initialize and no-model MCP slices. Native x64 run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790) initialized but `readOnly` command/exec returned exit 1 with `sandbox_setup` stderr; `thread/start` then failed before MCP status or tool-call. A later run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081) started the thread but did not report the nested MCP server connected; the launch cause remains unknown. Run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313) returned a typed row with runtime `failed`, but did not project the `toolsError` field. No provider auth, model listing, inference, or HA was used. This is not deployment qualification. See the [sanitized diagnostic](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52199328150.json). | **BLOCKED** — no App Server or Worker was deployed in the HAOS topology. |
| Authenticated model turn through all five broker tools (host bridge) | **PASS, one synthetic ARM64 turn** — after approval for twelve TCP/443 destinations, the Compose host-bridge run called all five tools and passed DTO/grant scope, draft, validation, clarification, hostile-evidence, revocation, and denial checks. Artifact: `app-server-one-broker-turn-compose-arm64.json`. This is not the final OpenSSH Worker path. | **BLOCKED** — no authenticated runtime or model turn. | **BLOCKED** — no agent deployed. |
| Authenticated model turn through final OpenSSH Worker | **PASS, one semantic synthetic turn; probe finalization FAIL** — one turn completed in 17,286.733 ms and all 18 semantic checks passed: five tools, typed unpublished proposal, grant-limited validation, clarification, hostile synthetic evidence, and revocation/denial. The artifact proves the Core-initiated SSH RPC round trip; clean EOF close was not observed because the post-turn Docker auth-copy status command failed first. The overall probe remains failed; cleanup completed. This is not a full lifecycle, cancellation, recovery, or deployment pass. See `openssh-app-server-authenticated-turn-arm64-corrected.json`. No further inference is authorized. | **BLOCKED** — no native x64 authenticated OpenSSH turn. | **BLOCKED** — no Habitat Worker deployed. |
| Integrated deployment, lifecycle, budgets, recovery | **BLOCKED** — no Habitat runtime deployed; existing single-run samples do not establish workload budgets or integrated recovery. | **BLOCKED** — no Docker or runtime deployment on this runner. | **BLOCKED** — the current runner key matches the HA-observed endpoint key, but sample app checks do not qualify Habitat Core plus an external Worker. |
| Native x64 standard-library suite | n/a | **FAIL** — current-head manual run [52800485645](https://github.com/vypdev/habitat/actions/runs/52800485645) on `f0a86a43222eedef4c9ac670d16c76449f20e76c` ran 296 tests on Linux x86_64 / Python `3.11.17`: 294 passed, one skipped, and one existing `test_mcp_landlock_launcher` test timed out after 15 seconds. The cause was not recorded and no retry was made. All optional runtime/HA jobs were skipped. See the [sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52800485645.json). | n/a |

A later authorized no-auth/no-model manual run
[52183814778](https://github.com/vypdev/habitat/actions/runs/52183814778)
used stable Codex `0.180.0` and Bubblewrap `0.11.1` on native Linux x64.
It passed selected checks for direct `command/exec` and one App Server-launched
synthetic MCP child, with one descendant from each. Host-positive auth/file,
PID, IPv4/IPv6, and Unix controls were denied inside both paths; environment,
DNS, Docker-socket, HA-token, namespace, and capability checks passed. It
started an ephemeral thread and made one direct synthetic MCP report call, but
did not request auth, model listing, or a turn. Runner process egress was not
isolated; npm package retrieval occurred before Bubblewrap. This strengthens
the selected x64 child slice but does not close the unwrapped auth-file leak,
every built-in/MCP path, product egress, or deployment gates. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52183814778.json).

The OpenSSH stdio candidate was approved for a synthetic OrbStack ARM64
prototype. The pinned F0 image is Alpine Linux 3.24.1 and has no `ssh`,
`sshd`, or `ssh-keygen` binaries; no APK package was downloaded or installed.
The earlier read-only, no-network inventory is recorded in the
[sanitized availability result](../spikes/f0/artifacts/openssh-package-availability-arm64.json).
An additional offline presence check found none of those binaries in the
cached F0 Codex image, broker image, or `node:24.21.0-bookworm-slim` image.
The Node image is AMD64 and ran under emulation on the ARM64 Docker daemon;
it is not native x64 evidence. See the
[sanitized cached-image result](../spikes/f0/artifacts/openssh-cached-image-probe-arm64.json).

A later local inventory found OpenSSH already installed in the cached ARM64
`moby/buildkit` image. Its installed Alpine database reports server package
`10.3_p1-r2`, architecture `aarch64`, and license tag `SSH-OpenSSH`; `sshd`
reports `OpenSSH_10.3p1`. The package metadata was read directly from the
image's local database. An earlier `apk info` metadata query attempted to
refresh package indexes, but it ran in `network=none`, received a DNS failure,
and downloaded nothing. The cached image was not modified or pulled. This is
not a production dependency or a completed license review.

The reproducible no-model prototype built a disposable image from that cached
OpenSSH base and the pinned Codex ARM64 image, then launched Core (UID 1000)
and the App Server (UID 1001) on an internal-only Docker network. A synthetic
public-key session pinned the worker host key and sent only
`initialize`/`initialized` to the real App Server `--stdio` entrypoint. The
forced command overrode a requested `id` command; wrong host and client keys,
PTY allocation, and direct TCP forwarding were rejected. Effective `sshd -T`
settings required public-key authentication and disabled password, keyboard
interactive, root, PTY, and forwarding paths. Containers had read-only roots,
no-new-privileges, no published ports, and no Docker socket.

The latest run added a separate test-only egress-guard container with only
`NET_ADMIN`; Worker shared its network namespace but did not receive that
capability. It installed IPv4 and IPv6 input, output, and forward default-drop
rules before Worker creation and after guard restart. Temporary exact
destination exceptions let positive controls reach synthetic Core, HA, LAN,
and internal DNS; the exceptions were removed before denial checks. Direct
and DNS-resolved Worker-to-Core/HA/LAN
connections and a link-local metadata probe were denied. Killing the guard
kept Worker egress blocked; restart reinstalled the policy and the Worker was
restarted into that guarded namespace. Neither the Worker UID nor the Worker
container root context could change the firewall. Core's host-key-pinned SSH
session still completed `initialize`/`initialized`. Direct DNS drop rules
were installed, but Docker embedded-resolver forwarding to external DNS was
not tested.

The same run rotated both synthetic keys. Replacing the worker host key made
Core reject the old pin; after Core's pin was updated, the new host key
authenticated. Replacing the Core client key rejected the old key and accepted
the replacement; removing it denied new sessions. Key removal by itself left
an already-open App Server session alive. A test-only pairing coordinator now
removes new-session authorization, persists pairing revocation, and closes all
registered active channels; a new SSH session was denied afterward. The same
coordinator closes registered channels when pairing storage is unavailable.
Twelve pairing tests cover expiry, single use and scope, immutable home
binding, one worker per home, key-generation CAS, active-channel closure,
storage failure, SSH-entry validation, and concurrent redemption. The ARM64
probe denied wrong-home and replayed codes, persisted only the code digest,
and recorded 0700/0600 state permissions. A separate synthetic durable
broker/job-ledger grant revocation denied a later broker call, closed the SSH
channel, and marked the job `interrupted`. When that grant's storage was made
unwritable, the channel still closed and the ledger kept a `cancel_requested`
barrier that rejected retry; after storage access returned, the grant was
revoked. These are local F0 harness callbacks, not product Core integration or
cancellation during a streaming turn. Product Core/Worker coordination,
durable key recovery, provider egress, and either integrated deployment remain
open.

The `sshd` parent had only `SETUID`, `SETGID`, and `SYS_CHROOT` added after
dropping all capabilities; the App Server ran as UID 1001. Its process
environment contained only allowlisted runtime names, no HA-token names, and
no `auth.json`. App Server still emitted the bubblewrap-not-on-PATH warning;
no model-originated App Server tool RPC or MCP child ran, so process and child
isolation remain open.
The latest one-run `initialize` round trip took 233.395 ms. The post-initialize
sample recorded Core at 3.098 MiB of 128 MiB, 0.00% CPU, and 4 PIDs; Worker at
15.41 MiB of 512 MiB, 0.15% CPU, and 25 PIDs. These are startup observations,
not a sustained workload or inference budget.

Reproduce the exact spike from the repository root with:

```sh
sh spikes/f0/run_openssh_app_server_protocol_arm64.sh
```

The [sanitized result](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json)
records package, runtime, network, identity, configuration, positive and
negative controls, cleanup, and the Core-initiated channel. This proves the
test-only egress-guard policy and selected local SSH mechanics on OrbStack
ARM64. The pairing registry is state-machine evidence only. It does not
qualify product pairing, immediate active-session revocation, recovery,
production key storage, provider egress, any built-in tool, a model turn,
full process/filesystem/network/IPC isolation, HAOS, native AMD64, or an
integrated Habitat deployment.

Two additional Docker bridge variants were tested on the same no-egress
OrbStack target with the ICC-disable option requested; `docker network inspect`
did not report that option. Separate internal networks blocked both
Core-to-Worker and Worker-to-Core. A shared internal network still allowed
Worker-to-Core but Core could not reach the published Worker port. Neither
variant provided the required one-way channel. The [sanitized
comparison](../spikes/f0/artifacts/openssh-network-directionality-arm64.json)
records the observed results and cleanup state.
The Alpine package index labels `openssh-client-default` as `SSH-OpenSSH`; this
is package metadata, not a Habitat dependency or license approval
([official package record](https://pkgs.alpinelinux.org/package/v3.24/main/aarch64/openssh-client-default)).
Alpine's official advisory marks OpenSSH `10.3_p1-r2` as the fixed package for
branch 3.24. Any SSH implementation must pin that revision and explicitly
disable password and keyboard-interactive authentication, even though its
transport identity uses public keys
([Alpine advisory](https://www.alpinelinux.org/posts/2026-11-05-openssh-password-authentication-bypass/),
[Alpine package security status](https://security.alpinelinux.org/srcpkg/openssh)).
The system OpenSSH `10.5p1` on Darwin arm64 accepted the proposed restricted
`sshd` configuration with `sshd -t`; `sshd -T` confirmed the effective values
for public-key-only auth, disabled password/keyboard-interactive auth, no
root/TTY/forwarding, and a forced command. The probe did not start a listener
or authenticate a client, and does not qualify the Linux worker or channel.
Its sanitized result is
[`openssh-worker-config-darwin-arm64.json`](../spikes/f0/artifacts/openssh-worker-config-darwin-arm64.json).
Reproduce the preflight from the repository root with:

```sh
python3 spikes/f0/openssh_worker_config_probe.py
```

Repeat the local availability check without network access from the repository
root:

```sh
docker run --rm --network none --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges --pids-limit=8 --memory=128m --cpus=0.25 \
  --user 1000:1000 --entrypoint /bin/sh \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 -c '
    for x in ssh sshd ssh-keygen; do
      if command -v "$x" >/dev/null 2>&1; then
        printf "%s: present\n" "$x"
      else
        printf "%s: absent\n" "$x"
      fi
    done
    for d in /var/cache/apk /etc/apk/cache; do
      if [ -d "$d" ]; then
        printf "cache %s:\n" "$d"
        find "$d" -maxdepth 1 -type f -name "*.apk"
      fi
    done
  '
```

A read-only review of the existing
[`homeassistant-gateway` CI workflow](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/ci.yml)
shows backend tests assigned to the self-hosted `vypdev` group with Linux
labels. Its successful 2026-10-25 test job ran on `ubuntu-runner-3`; the
Python 3.11 tool path is marked `x64`, though the log does not include a host
architecture command ([run](https://github.com/vypdev/homeassistant-gateway/actions/runs/40166589906)).
The separate
[Docker runner workflow](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/docker-runner.yml)
ran on `apple-silicon-runner-1`: its Docker server reports `linux/arm64`, and
the successful AMD64 build runs `uname -m` as `x86_64` after QEMU setup
([run](https://github.com/vypdev/homeassistant-gateway/actions/runs/40161726853)).
This verifies the ARM64-hosted cross-build path and supports the user's report
that the `vypdev` pool also has Ubuntu x64 capacity; it is not native x64
Agent Worker evidence. A Habitat PR-only workflow is present on `master` and
this qualification branch. It targets the `vypdev` Linux runner group, asserts
`uname -m=x86_64` and Python 3.11, and runs the synthetic standard-library
suite. The bootstrap workflow in `master` omitted the `synchronize` event, so
the current PR head had no automatic check after branch updates. This branch
adds that PR event and retains `workflow_dispatch`; it has no `push` event. A
boolean manual input also opts into the pinned x64 App Server initialize-only
probe. GitHub accepted a manual dispatch on the previous head, recorded below.
The new event will become active after the workflow change reaches `master`.
To keep fork code off the persistent runner, the PR job is limited to branches
in this repository.

On 2026-12-27, the local Darwin arm64 suite with Python 3.14.6 passed 161 of
162 tests in 2.859 seconds; one raster test skipped because `sips` was absent.
The first sandboxed invocation denied two synthetic loopback listener binds;
the passing repeat had local loopback permission and no external network use.
Ruby 3.4.7 parsed the workflow YAML and `git diff --check` passed. This is
local suite and syntax evidence, not a GitHub runner result.

The first native run found Python 3.14.4 and stopped on an overly narrow exact-3.11
check. The corrected [manual run](https://github.com/vypdev/habitat/actions/runs/52008035959)
passed on native `ubuntu-runner-4` with Python 3.14.4: 95 tests ran, 93
passed, and two were skipped. Raster rendering requires macOS `sips`; the
Linux child-isolation test found Landlock ABI 8, below its required ABI 9 for
pathname Unix-socket controls. That skip is not isolation evidence; kernel
enforcement remains blocked on that earlier run. A subsequent manual dispatch
of head `8a29558b33eb56847a93a55f0746b4d2043434b9` ran on native x64 and
passed 103 of 104 tests in 2.091 seconds with Python 3.14.4; only macOS raster
rendering was skipped. The latest child-boundary test passed on native x64
with Landlock ABI 8; the current test-only wrapper's seccomp denies the full
socket syscall set. One intervening run was excluded because checkout
remained at a stale commit; the workflow now pins and asserts
the event SHA. The [sanitized record](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json)
captures the current run, previous runs, and excluded stale checkout. The
latest manual dispatch
[52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728)
checked out current branch head `b4206291cd9ca9c644b0fc7d54827b060fa65574`
on native Linux x86_64 with Python 3.11.17. It passed 134 of 135 tests in
2.528 seconds; the only skip was macOS raster rendering. The selected test-only
Landlock/seccomp child-boundary test passed with ABI 8, using seccomp for
pathname Unix-socket and complete socket-syscall denial.
The dispatch did not start Codex or make provider, HA, or model requests; see
the [updated sanitized record](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json).
The PR/manual-only workflow is now present on `master`; future opened,
reopened, and ready-for-review PR events can run it. Merging the bootstrap
did not retrigger this already-open PR.
The maintainer also reports that only the Apple Silicon runner currently has
Docker. The x64 workflow therefore cannot run containerized Compose and
isolation probes. The suite establishes standard-library evidence and one
selected synthetic child-boundary result. The separate initialize-only run
proves the pinned protocol starts on one x64 runner; neither result qualifies
all App Server tool children, process egress, CPU instruction compatibility,
or a deployment.

| Target | Architecture and versions observed | Ingress identity, storage, lifecycle | Isolation qualification | Result |
|---|---|---|---|---|
| Docker bridge directionality options (OrbStack) | Native Linux ARM64; Docker 29.8.2; cached BuildKit image. | Separate internal networks and one shared internal network; requested ICC=false did not appear in `docker network inspect`. The Worker port binding was limited to its private bridge gateway. | Separate networks blocked both directions. Shared network still allowed Worker→Core and Core could not reach Worker through the bound gateway. Core's positive control was reachable from Core in both runs. No topology passed the one-way channel check. | **No tested bridge option qualifies the channel** |
| OpenSSH stdio plus egress guard (OrbStack) | Native Linux ARM64; Docker 29.8.2; OpenSSH 10.3p1 / package 10.3_p1-r2; Codex CLI 0.180.0-alpha.5.1. | Core client UID 1000 keeps synthetic keys in tmpfs. Worker `sshd` runs as root with three required capabilities and App Server as UID 1001. A separate read-only guard container has only `NET_ADMIN`; Worker shares its network namespace without that capability. Internal bridge, no host ports, no Docker socket. Latest idle sample after initialization: Core 3.098 MiB / 128 MiB, 0.00% CPU, 4 PIDs; Worker 15.41 MiB / 512 MiB, 0.15% CPU, 25 PIDs. | Guard input/output/forward default-drop rules were verified before Worker creation and after guard restart. Temporary exact-destination exceptions let positive controls prove synthetic Core, HA, LAN, and internal DNS reachability; direct and DNS-resolved control probes and link-local metadata were denied after exceptions were removed. Guard kill remained fail-closed; Worker restarted into the guarded namespace. Core's pinned SSH session initialized and exited cleanly. Worker host-key rotation rejected the old pin and accepted the new key after Core updated its pin. Client-key rotation rejected the old key, accepted the new one, then denied new sessions after removal. An open session survived key removal; synthetic durable grant revocation denied a later broker call, closed the SSH channel, and marked the job `interrupted`. A storage-failure case also closed the channel, left the ledger's `cancel_requested` retry barrier, and allowed grant revocation after storage recovery. A test-only SQLite pairing registry and active-session coordinator passed twelve unit tests. The probe denied wrong-home/replayed codes, verified private state modes, removed new-session authorization, persisted revocation, and closed the registered active SSH channel. This was not product Core integration or streaming-turn cancellation. Wrong host key, unpaired key, remote root login, requested command, PTY, and direct TCP forwarding were denied. No model inference, App Server tool RPC, actual HA, external DNS forwarding, or provider egress. | **Synthetic SSH and pairing state checks plus grant-revocation callback and guard checks passed on OrbStack ARM64; product pairing integration, provider egress, full isolation, and deployment qualification remain open** |
| macOS developer host | Darwin 27.2.1 arm64; Codex CLI 0.180.0-alpha.5.1; Node v26.5.0 for named-profile and authenticated lifecycle probes; Node v24.20.0 for earlier legacy-policy run; Python 3.14.6 for isolated dynamic turn | Not a Habitat deployment | Experimental dynamic-only thread response confirmed the policy and the authenticated synthetic turn called exactly the five architectural functions through a host bridge and HTTP MCP broker. The stdio MCP child still opened a synthetic auth file, and the HTTP bridge, App Server, and broker shared one host identity. No live-turn filesystem/process/network/IPC denial was checked. | **Broker turn passed; isolation gate and target qualification remain open** |
| OrbStack Linux VM | Linux aarch64; earlier Compose probes used kernel `7.2.12-orbstack-00394-gbecdd6130068`; the 2026-12-29 VM probe observed kernel `7.3.7-orbstack`; Docker server 29.8.2; Compose CLI 5.5.0; 12 CPUs; 16,818,667,520 bytes reported memory. Earlier App Server probes used CLI 0.180.0-alpha.5.1; the 2026-12-29 default-profile follow-up used stable 0.180.0. | No Habitat runtime package deployed; not HAOS/Supervisor. The no-model WebSocket worker probes used internal networks, no host ports, and UIDs 1000/1001/1002 for bridge/broker/worker. | Both dynamic-only and remote-MCP variants passed their required no-model checks. In both, the worker confirmed a mode-0400 synthetic auth marker existed in private tmpfs while broker UID 1001 received `ENOENT` opening that worker path; App Server had zero children and cleanup removed every temporary container/network. The remote variant used `isolatedDynamicTools=false` and does not establish a built-in allowlist. One 2026-12-29 no-auth stable `0.180.0` run in a disposable Ubuntu `24.04.5` ARM64 VM under test-only outer Bubblewrap `0.9.0` passed 61 outer checks, the default-profile built-in command child and descendant (25/24 checks), and a synthetic MCP child and descendant (25/24 checks). The first same-day run failed before child checks with 98 stderr bytes categorized `executable_missing`; the follow-up pass makes that failure non-reproducible, not explained. The earlier external-sandbox probe demonstrated child access to its marker/auth file, process, loopback and Unix IPC. This single selected child pass does not qualify every built-in/MCP route, normal Compose network guard, or deployment. One earlier live synthetic turn was stopped by nine denied `*.oaiusercontent.com:443` destinations; the later single explicitly approved exact-twelve-host turn completed all five broker calls with zero denied CONNECTs. The latter is one-turn ARM64 evidence only. | **Sidecar storage and one synthetic broker turn passed; sandbox, full built-in isolation, and Habitat deployment remain unqualified** |
| Synthetic app contract harness 0.1.4 on OrbStack | Host Darwin arm64; Docker daemon Linux aarch64, Docker 29.8.2; Compose 5.5.0. Native run requested `linux/arm64` and reported Node `arm64`; second run requested `linux/amd64` and reported Node `x64` under emulation. Both used Node v24.20.0. | Fixed synthetic proxy peer, path header, and user ID header; `/data` marker survived container restart and stop/start; process IDs changed. The user ID value is discarded and only presence is reported. The launcher chowns `/data` then starts the server at UID 1000. No actual HA identity or Habitat package. | Fourteen of fourteen harness assertions passed on each architecture, including removal of all ten synthetic HA-token names, non-root server UID, and EACCES/EPERM on read-only opens of the parent and container-init `/proc/<pid>/environ` files. The check never reads environment bytes. No App Server or agent was run. | **Synthetic contract checks passed; no target qualification** |
| Standalone Compose (OrbStack) | Maintainer-confirmed local OrbStack target; Linux ARM64, Docker Engine 29.8.2, Compose CLI 5.5.0. Stable `0.180.0` now has a committed candidate lock with SHA-256 `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`; `npm ci --ignore-scripts` installed the exact ARM64 package through a proxy allowing only `registry.npmjs.org:443`. The App Server initialized and connected all five synthetic tools; selected Landlock/seccomp auth, filesystem, process, network, and IPC denials passed. Three registry CONNECTs were allowed, zero denied, and cleanup left zero containers/networks. The 2026-12-27 rerun measured 77.547 ms for the initialize RPC and 10,158.846 ms to MCP readiness; 13 `docker stats` samples measured peak CPU at 108.59% and 639,002,214 bytes memory against configured probe limits of 2 cores, 805,306,368 bytes, and 64 PIDs. App Server logged that its built-in Bubblewrap could not create user namespaces; the external Landlock/seccomp wrapper enforced the child boundary. See the [locked stable artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json). Earlier 384 MiB/1 GiB protocol-only attempts remain historical; no native AMD64 Docker host was observed. | No Habitat runtime Compose package deployed; ingress, persistent storage, upgrade and restart lifecycle remain unqualified. | Two no-auth, no-model App Server worker variants passed their required checks with worker UID 1002, broker UID 1001, and bridge UID 1000 on internal-only networks. The dynamic-only worker could not reach broker `/healthz`; its trusted bridge completed five grant-bound calls through synthetic dynamic-tool request envelopes. The remote-MCP override intentionally attached worker and broker networks and reported worker HTTP 200 to broker health. After the floor-scope fix, both variants returned only `floor-ground`, scoped validation to that floor, and denied an attempted `wall-upper-01` edit. In both, the worker's private mode-0400 synthetic auth marker existed while the broker got `ENOENT` opening that path; App Server had zero children and exited cleanly. Worker access to the separate synthetic control endpoint was denied while an auditor could reach it. A separate default-read-only-profile App Server run wrapped its launched MCP child in the test-only Landlock/seccomp probe; selected synthetic auth, parent `/proc`, process signal, `fork`/`exec`, loopback HTTP, and pathname Unix-socket denial checks passed after positive controls. It exercised the exact five tools with typed proposal, validation, clarification, and out-of-scope denial, with no model or HA access. This does not prove all built-in capabilities. Linux bubblewrap still reports unavailable user namespaces for the App Server sandbox. A later single explicitly approved exact-twelve-host turn completed all five broker calls with zero denied CONNECTs; it does not resolve sandbox, full child isolation, or deployment qualification. | **Synthetic scoped-tool and one-turn broker slice passed; full built-in isolation, deployment, and target qualification remain unqualified** |
| Supervisor / HAOS | Genuine Home Assistant OS on Green; Core 2026.12.3, Supervisor 2026.12.4, OS 18.4, Frontend 20261125.7. Green board metadata specifies `SUPERVISOR_ARCH=aarch64`; sample Node runtime reported `arm64`. Read-only version/model checks on 2026-12-26 and 2026-12-27 matched. | Sample app harness 0.1.4 passed recorded Ingress, direct-peer, environment-child, and lifecycle checks on 2026-12-26. On 2026-12-27, I started the installed 0.1.4 harness manually, observed HTTP 200 over authenticated UI Ingress with the expected header-presence booleans and UID-1000 `arm64` child. The already visible Terminal & SSH transcript showed a direct-peer probe result of HTTP 403; that probe was not run during this revalidation. I stopped the harness after the check; persistent app settings were unchanged. See the [sanitized harness result](../spikes/f0/artifacts/haos-harness-result.json) and [read-only UI status](../spikes/f0/artifacts/ha-ui-harness-status.json). | The latest sanitized UI result records `SUPERVISOR_TOKEN` and `HASSIO_TOKEN` presence by name only; no values were read. Its allowlisted child reported no tested HA-token names. Earlier 0.1.4 checks recorded EACCES on read-only opens of the parent and container-init environment files without reading bytes. No Codex App Server, Habitat runtime, malicious evidence, built-in-tool probe, or agent was present; actual agent filesystem, process, network, IPC, auth-storage, and tool isolation remain untested. | **Partial sample app contract checks passed; agent and deployment remain unqualified** |
| Standalone Compose Core + Agent Worker | Maintainer-confirmed OrbStack Linux ARM64 target; no Habitat runtime package deployed. | No integrated Core/HA Adapter/Agent Worker services, pairing, channel, or persistence lifecycle. | One direct stable `0.180.0` probe on the native ARM64 VM passed selected default-profile built-in and synthetic MCP child/grandchild checks under test-only outer Bubblewrap; it was not an integrated Core/Worker deployment and did not verify a Core-initiated channel, grants, or live worker. No product-level built-in/MCP isolation or end-to-end integration checks. | **One selected child slice passed; topology not deployed or qualified** |
| HAOS Core + external Agent Worker | HA Green/aarch64, HAOS 18.4, Core 2026.12.3, Supervisor 2026.12.4, Docker 29.8.2. HA-side `ubuntu.runner` DNS/TCP 22 and stable host-key scans were observed; its resolution also matched an interface on a current native x64 `vypdev` runner. | No Habitat Core, HA Adapter, paired Agent Worker, or SSH session. Host persistence across runner restart is unverified. | No worker, built-in-tool, MCP-child, or end-to-end isolation checks on this topology. | **Selected topology; endpoint correlation only; not deployed or qualified** |
| AMD64 | Native Linux `x86_64`; Python 3.11.17; Node 24.20.0; npm 11.19.0. PR synchronize run [52225474793](https://github.com/vypdev/habitat/actions/runs/52225474793) passed the standard-library suite, native OpenSSH transport checks, and no-auth `isolatedDynamicTools` thread-start inside outer Bubblewrap. | Stable Codex `0.180.0` confirmed the exact five synthetic dynamic tool schemas with no model catalog, turn, or tool call. Selected outer process, filesystem, PID, network, IPC, and capability checks passed. | The separate built-in child path still failed: nested Bubblewrap could not set up its user namespace, so no child report was received; direct-host built-in isolation also remains failed from host/auth exposure evidence. Runner process egress was not isolated. | **PASS: suite, transport slice, isolated dynamic thread-start; FAIL: built-in child isolation; BLOCKED: complete isolation and deployment** |

The earlier synthetic job lifecycle suite passed 9/9 on OrbStack ARM64. The
latest restricted run passed 10/10 in 0.117 seconds on image
`sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`.
It used no network, read-only root/workspace, dropped capabilities, and an
ephemeral writable `/tmp`; cleanup found zero leftover containers and
networks. The timing is not a workload or target budget. See the [sanitized
artifact](../spikes/f0/artifacts/job-lifecycle-arm64.json). This does not run
or qualify Habitat or App Server.

A separate opt-in SQLite-backed broker test mode passed 42/42 broker, HTTP,
and lifecycle tests on the same OrbStack ARM64 daemon with no network. The
HTTP test issued a turn-bound grant through the host-only endpoint, restarted
the broker process, confirmed that the grant remained usable, then revoked it
through the host endpoint and confirmed subsequent calls were denied. The
suite also exercised durable consent expiry/revocation, source scope, CAS and
idempotency across restart and independent broker instances, mode-0600 state,
and fail-closed behavior when the state file is missing. It used no model,
authentication, Home Assistant endpoint, or household data. Its result is
[`durable-broker-arm64.json`](../spikes/f0/artifacts/durable-broker-arm64.json).
The adapter remains an F0 synthetic composition and does not qualify the
authenticated App Server path, agent isolation, or a Habitat deployment.

The HAOS sample run provides partial Supervisor app packaging evidence. It does not qualify Habitat or its agent. The OrbStack guest reports aarch64 and is the maintainer-confirmed standalone Compose target, but only isolated F0 security probes—not a Habitat deployment—ran there. A synthetic AMD64 harness ran under emulation. Native `vypdev` Linux x64 passed 158 of 159 standard-library tests, with one macOS-only skip; the paired stable `0.180.0` MCP probe failed after initialize and ephemeral thread startup but before child evidence. An earlier pinned alpha App Server run completed initialize-only from the committed npm lock. The x64 startup had no process egress isolation, and the x64 host has no Docker. These checks do not qualify all App Server tool children or either deployment. PR #2 has placed the PR/manual-only workflow on `master`; it has no `push` trigger. No deployment passes F0. See the [Compose security reproduction](../spikes/f0/README.md#arm64-compose-isolation-spike), the [synthetic app contract harness](../spikes/f0/README.md#synthetic-supervisor-app-contract-harness), and its [actual HAOS harness run](../spikes/f0/artifacts/haos-harness-result.json).

An earlier synthetic harness version 0.1.2 run recorded a warm Compose-up-to-first-probe
time of 1.391 s on native ARM64 and 3.465 s on emulated AMD64. Restart-to-probe
took 0.656 s and 1.922 s, respectively; stop/start-to-probe took 0.748 s and
2.035 s. One `docker stats` sample after the first probe reported 0.06% CPU /
26.34 MiB of 128 MiB on ARM64 and 0.32% / 99.47 MiB on emulated AMD64. Images
were cached, and these are single samples for the tiny synthetic server, not a
cold build, an App Server turn, a load test, or a target budget.

### Supervisor contract checks and remaining target work

The current official Home Assistant app contract gives a future Habitat
package concrete checks: set `ingress: true`, use the matching `ingress_port`
(default 8099), and accept requests only from the Ingress proxy. The real HAOS
run opened the harness through the authenticated HA UI, observed
forwarding-prefix and remote-user-ID headers by presence only,
and received HTTP 403 from a direct request through the Terminal & SSH app.
The harness made no HA API requests, retained no header values, and used no
household data; the operator used the logged-in UI for app controls. Core 2026.12 adds
`X-Forwarded-Prefix` and deprecates `X-Ingress-Path`; the app manifest declared
`homeassistant: 2026.12.0`. The app configuration reference documents
`homeassistant_api`, `hassio_api`, `auth_api`, and `docker_api` as false by
default, while the communication guide says apps receive a `SUPERVISOR_TOKEN`.
The harness observed `SUPERVISOR_TOKEN` and `HASSIO_TOKEN` names in its parent
environment on HAOS (it did not read values) and removed all ten tested token
names from its UID-1000 server child through an explicit allowlist. That is
effective environment evidence for this sample web server child only. A
future launcher must apply and verify the same boundary for Codex App Server
and every tool child. See
the official [Ingress guidance](https://contributors.home-assistant.io/apps/guides/ingress/),
[app configuration reference](https://developers.home-assistant.io/docs/apps/configuration/),
and [app communication guide](https://developers.home-assistant.io/docs/apps/communication/),
plus the [2026.12 Ingress header transition](https://contributors.home-assistant.io/blog/2026/12/09/ingress-path-deprecation/).

Ingress iteration on HAOS: version 0.1.0's explicit `/f0/status` entry
returned 404. Version 0.1.1's explicit `/` entry produced a double-slash
Supervisor URL and also returned 404. Version 0.1.2 omitted `ingress_entry`,
used the documented default `/`, and returned 200 through Open Web UI.

The HAOS package, Ingress, direct-peer, environment-child, storage, and
lifecycle checks have run on the sample harness. Its marker stayed stable
across the initial start, a Supervisor restart action followed by a manual
start, and an explicit stop/start; instance IDs changed. One app UI snapshot
reported 27.48 MB and 0% CPU for the tiny server, which is not an App Server
measurement. After the user explicitly authorized further HA checks, I started
the installed harness once more from HA settings, opened its authenticated
Ingress page (HTTP 200), observed the expected ARM64/Node runtime and an empty
forbidden-token-name list in its UID-1000 server child, then stopped it and
verified the stopped state in HA. The UI showed 27.56 MB and 0% app CPU in one
snapshot. This was a repeat check of the sample harness only; no App Server,
agent, HA API, entity, registry, device, state, or service was accessed. The
app remains installed but stopped; permanent removal awaits action-time
confirmation because HA warns that uninstall permanently deletes its private
data. Outstanding target work is to test the actual App
Server and every built-in tool against filesystem, process, network, IPC,
auth-storage, and malicious synthetic-evidence attacks on HAOS, then qualify a
real standalone Habitat Compose package on the maintainer-confirmed host.
Repeat on native AMD64 if that architecture is supported. No agent or Habitat
runtime was installed on HAOS.

The [synthetic app contract harness](../spikes/f0/supervisor-harness/README.md)
version 0.1.4 passed fourteen checks for both native ARM64 and emulated AMD64
on the OrbStack daemon and was later installed and revalidated on genuine
HAOS. There it verified real Ingress routing and header presence, a 403 direct
request, a stable `/data` marker across initial start, Supervisor restart, and
stop/start, and environment allowlisting for its sample web server child. It
does not run App Server, test a broker-only model turn, or qualify any
agent/tool isolation. Its HAOS result is packaging-contract evidence only.

An initial version of that sample harness dropped every Linux capability and
the root wrapper failed to spawn the UID-1000 child with `spawn EPERM`. The
final Compose fixture drops all capabilities, then restores only `CHOWN`,
`SETGID`, and `SETUID` for `/data` ownership setup and the privilege drop. The
Supervisor app manifest requests no extra capabilities. This local correction
is not evidence that the actual HAOS container supplies those defaults or that
App Server tools are isolated.

### Supervisor app topology constraint (official contract review, 2026-12-26)

The current Home Assistant Contributors documentation describes one app as one
Supervisor-managed container built from one app manifest and one Docker image.
The supported S6 overlay can supervise several programs inside that container,
but it does not create per-program container, network, or IPC namespaces. The
Supervisor puts every app container on the shared `172.30.32.0/23` internal
network with Core, Supervisor, and other apps; an app can reach another app's
exposed internal ports without a separate permission. Each app also receives
its own `SUPERVISOR_TOKEN` and legacy `HASSIO_TOKEN` environment names. The
manifest documents app-wide options such as `host_ipc`, `host_network`,
`apparmor`, and `docker_api`; it does not document per-process network or IPC
policies or a multi-container app topology. See [How apps work](https://contributors.home-assistant.io/apps/how-apps-work/),
[S6 overlay](https://contributors.home-assistant.io/apps/guides/s6-overlay/),
[runtime environment](https://contributors.home-assistant.io/apps/reference/environment/),
[communication](https://contributors.home-assistant.io/apps/guides/communication/),
and [app configuration](https://contributors.home-assistant.io/apps/reference/configuration/).

This contract review narrows the HAOS design question. Putting App Server,
broker, and bridge in one app with separate UIDs and private files would still
leave them in the same container network and IPC namespaces; UID separation
alone does not pass the F0 gate. Splitting them into separate Supervisor apps
would create separate containers and `/data` volumes, but the apps would still
share the internal network and Supervisor-managed lifecycle. No narrow
inter-app channel or effective denial of Core, Supervisor, other apps, or the
synthetic HA control endpoint has been demonstrated. A privileged container,
host networking, Docker API access, or a prompt rule is not an acceptable
substitute. The agent remains disabled on HAOS.

The 2026-12-26 read-only HA recheck confirmed the installed sample harness was
version 0.1.4 and stopped; its description says it is not the Habitat runtime.
An earlier read-only UI visit on 2026-12-27 displayed version 0.1.2 and stopped;
its reconnecting log stream was not a health check and no app action was taken.
That historical snapshot was superseded by a 0.1.4 start/Ingress/stop
revalidation later on 2026-12-27, recorded in the sanitized HAOS artifacts.
ADR-027 now selects the separate Linux host/VM Agent Worker topology for
HAOS, so topology selection is no longer the open question. The complete
Core/HA Adapter plus worker channel still must be built and tested with
effective environment, filesystem,
process, network, IPC, auth-storage, built-in-tool, and MCP-child denials.
Documentation and the sample harness are not target evidence.

## Geometry, extraction, and compilation

The synthetic fixture has two floors at 0 m and 3 m, four rooms, ten walls, five doors/windows, one stair run, and one 0.3 × 0.3 × 0.5 m lamp asset reused by two separate instances. The checked-in tagged vector PDFs contain a known 7 m calibration baseline at 100 pt/m. `geometry.py` parses the PDF entities, takes non-geometric metadata from annotations, reconstructs semantic geometry, and feeds that reconstructed model to the GLB compiler. It does not compile `fixture.json`.

| Check | Result |
|---|---|
| Vector extraction | Ground/upper floors yielded 40/20 tagged segments; both 700 pt calibration baselines produced 100 pt/m and 0.0 pt/m scale error |
| Independent semantic truth | Baseline and modified 6.8 m ground-floor plan both matched separate fixtures; 121 numeric values per model, maximum absolute error 0.0 m, topology matched |
| Raster render and measured wall | `sips` produced 900 × 550 PNGs; line-inclusive width measured 7.02 m for each 7.00 m room edge, 0.02 m absolute error |
| Deterministic GLB | Baseline: same bytes across two compiles; glTF 2.0, 35,548 bytes, SHA-256 `d47abd4e98bf45f2c53d5c0ee8776f472e32022b1730cb23c30dded7ac3b5ddf`. Modified plan: same bytes across two compiles; glTF 2.0, 36,156 bytes, SHA-256 `05ed5c2a13451bcbebb3169ecaf67d942d1b7ea3aa64098dfa63e9f7b601c554`; [artifact](../spikes/f0/artifacts/synthetic-two-floor-home-modified.glb) |
| Internal checks | Baseline: 50 nodes, 41 meshes; modified: 50 nodes, 42 meshes. Both retain four independent room-floor nodes with source polygon topology, five stable opening nodes, wall gaps at openings, 16 identified stair steps, two independent instance nodes sharing one asset mesh, 0.0 m asset-dimension error, inverse-picking round-trip, glTF Y as the vertical axis, 3.0 m floor separation, and valid GLB 2.0 structure. |
| Khronos glTF Validator | Baseline SHA-256 `d47abd4e98bf45f2c53d5c0ee8776f472e32022b1730cb23c30dded7ac3b5ddf` passed browser-local validator 2.0.0-dev.3.10 at 16:03:41 UTC; modified-plan SHA-256 `05ed5c2a13451bcbebb3169ecaf67d942d1b7ea3aa64098dfa63e9f7b601c554` passed at 16:03:56 UTC. Both reported 0 errors, warnings, infos, or hints. The UI states validation is local and assets are not uploaded. [Validation summary](../spikes/f0/artifacts/khronos-glb-validation.json) |
| Performance on macOS 27.2.1 arm64 | Latest run: vector extraction 0.439 ms; baseline two compiles 1.640 ms; modified two compiles 2.027 ms; internal GLB validation 0.480 ms; two raster renders plus calibration 616.611 ms; full run 647.173 ms |
| Performance on OrbStack Linux ARM64 | 2026-12-26 offline run in the existing security image (2 CPU, 768 MiB limit): 0.468 ms vector extraction, 0.797 ms reconstruction and independent comparisons, 2.676 ms for two baseline compiles, 1.672 ms for two modified-plan compiles, 1.058 ms internal validation, 8.808 ms total, 18,164 KiB peak RSS, 4.441 ms user CPU and 2.238 ms system CPU. Both emitted GLBs report 3.0 m vertical separation, match independent truth exactly, and compile deterministically with the same validated hashes. Raster rendering was not run in this Linux container. [Result](../spikes/f0/artifacts/geometry-linux-arm64.json) |

The vector reconstruction error is zero only for these controlled synthetic vectors and separate ground-truth files; it is not evidence for real plans or general reconstruction accuracy. The raster edge measurement includes the dark stroke width and is bounded here at 2 cm. The PDF parser handles only this spike's tagged uncompressed vector content. There was no scan, OCR, symbol recognition, general PDF, topology ambiguity, or varied-scale evaluation. Both current transformed GLBs passed browser-local Khronos validation; the validator's native CLI was not built or run on a deployment architecture.

The macOS and OrbStack measurements are single runs of this tiny fixture and
do not qualify HAOS hardware or general workloads. The Linux benchmark excludes
raster rendering and runs inside the pinned, network-disabled ARM64 security
image; it is not native AMD64 or HAOS evidence.

## Technology, licensing, and open decisions

| Candidate | Evidence and constraints | Decision |
|---|---|---|
| Codex CLI / App Server | The OpenAI repository and all seven locked stable `0.180.0` npm package records declare Apache-2.0. The local ARM64 `0.180.0-alpha.5.1` base image has a source manifest matching all 38 listed package-file hashes and carries a voice notice plus seven license files. A 2026-12-27 offline recheck found 45 Alpine and 147 npm package records, one npm manifest without a modern `license` field, and 19 GPL/LGPL Alpine records; its substantive inventory matched the prior artifact. Stable `0.180.0` now passes exact locked package install, App Server initialize, and the five-tool no-model Landlock/seccomp MCP-child slice on ARM64; the exact candidate also passes selected outer-Bubblewrap child slices on native x64. The ARM64 App Server still logs that its built-in Bubblewrap sandbox cannot create user namespaces, so the passing child boundary relies on the separate F0 wrapper. No authenticated stable SSH turn or full product isolation was established. [License](https://github.com/openai/codex/blob/main/LICENSE), [npm versions](https://www.npmjs.com/package/%40openai/codex?activeTab=versions), [upstream package targets](https://github.com/openai/codex/blob/main/codex-cli/scripts/build_npm_package.py) | Prefer stable `0.180.0` as the candidate for further F0 worker qualification; do not treat it as a production pin or qualified deployment. The OpenSSH image prototype still uses the alpha base image. `qrcode-terminal` 0.12.0 has no modern `license` field, though its legacy Apache 2.0 declaration and packaged `LICENSE` agree. Full npm/Alpine/bundled notice reconciliation, redistribution review, target compatibility, authenticated isolation, and cancellation remain open. |
| Node.js Alpine container for the App Server spike | `node:24.20.0-alpine@sha256:e67514e5d0f6c46656005e1b693b2ec9d52e80b641307de684d4a015ba7a4eaf`; the pinned multiarch manifest includes ARM64 and AMD64, and the disposable ARM64 build ran Node v24.20.0. The official Node Docker project is MIT-licensed. The actual image inventory contained 45 Alpine package records, including GPL/LGPL license expressions for base and runtime packages. [Node Docker project](https://github.com/nodejs/docker-node), [MIT license](https://github.com/nodejs/docker-node/blob/main/LICENSE) | Experimental base image only. Package metadata is recorded, but full notice text, transitive licenses, applicable distribution obligations, and redistribution approval remain open. |
| pypdfium2 / PDFium | PyPI's `pypdfium2` 5.16.0 release (2026-12-21) has provenance-bearing wheels for Linux glibc 2.17+ ARM64 and AMD64 and macOS 13+ ARM64 and x86-64. pypdfium2 is offered under Apache-2.0 or BSD-3-Clause; PDFium uses a BSD-style license and bundled dependency notices must ship with binary distributions. Some build variants may link `libgcc`, whose license needs review. PDFium is inherently not thread-safe. [5.16.0 release files](https://pypi.org/project/pypdfium2/5.16.0/), [upstream licensing and limitations](https://github.com/pypdfium2-team/pypdfium2/blob/main/README.md#licensing) | Candidate only; no dependency installed, wheel pinned, exact binary license bundle reviewed, or ARM64/AMD64 run performed. Any future adapter would need serialized PDFium access unless separately proven safe. |
| Khronos glTF Validator | The upstream validator checks glTF 2.0 and GLBv2 and emits JSON reports. The project is Apache-2.0 and documents source builds for native Linux/macOS and Windows executables. Browser-local validator 2.0.0-dev.3.10 accepted both current transformed artifact hashes with no reported issues. [Upstream repository and build instructions](https://github.com/KhronosGroup/glTF-Validator) | Candidate only; no package installed or architecture-specific executable built. |

**x86-64 CPU baseline.** The current upstream Linux x86_64-musl release workflow
builds on Ubuntu 24.04 and includes App Server `initialize` checks under QEMU
CPU profiles without AVX or BMI2. An upstream issue reports illegal-instruction
failures in some earlier x86_64 releases on CPUs without those instruction
sets. This is upstream release evidence, not proof for Habitat's pinned
`0.180.0-alpha.5.1` or the stable `0.180.0` candidate. The current native x64
runner completed `initialize` on an AMD Ryzen 7 7730U with SSE2, SSE4.2, AVX,
AVX2, BMI1, BMI2, FMA, and AES. This high-ISA sample does not establish
low-ISA compatibility or a supported deployment. Test the exact pinned binary
across the claimed baseline
before claiming general x86_64 support. See the [upstream release build
requirements](https://github.com/openai/codex/blob/main/.github/workflows/rust-release.yml#L2437-L2455),
[low-ISA App Server startup checks](https://github.com/openai/codex/blob/main/.github/workflows/rust-release.yml#L2784-L2836),
and [reported compatibility issue](https://github.com/openai/codex/issues/66930).

No production dependency, redistribution, license, runtime support, inference budget, or hardware choice is approved by this record. The project MIT license remains a candidate and needs maintainer review. No Gateway or Copilot integration, release workflow, or issue automation was introduced. PR #2 was merged, adding the bootstrap F0 workflow to `master`; it had `pull_request` opened/reopened/ready-for-review and `workflow_dispatch`, with no `push` event. PR #1 adds `pull_request.synchronize`; this event becomes active after the change reaches `master`. Suite-only manual run [52111835493](https://github.com/vypdev/habitat/actions/runs/52111835493) passed on head `573751f8c8c87c8d4f9cf601e0bd538d0452945a`: 162 tests ran, 161 passed, and one raster test was skipped in 2.304 seconds. Codex and other optional probe steps were skipped. The earlier one-off stable dispatch [52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886) ran against PR #1 head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`, passed 161 of 162 suite tests with one macOS skip, then failed stable `0.180.0` before child evidence. It used no auth, model selection, turn, inference, or HA; no retry followed.

The runner layout follows `vypdev/homeassistant-gateway`: its [CI workflow](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/ci.yml) uses the `vypdev` group for Linux tests with Python 3.11, while its [Docker runner workflow](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/docker-runner.yml) uses macOS ARM64 for Docker/Buildx work. Habitat keeps this workflow synthetic and PR/manual-only; OrbStack ARM64 remains the only available Docker host for the integrated probes.

The F0 Dockerfile pins its Node base-image digest, three direct Alpine package
versions, and the Codex CLI version. The F0 protocol probe now uses a committed
npm lockfile for the wrapper and all six platform aliases, with integrity
metadata and exact registry URLs; the locked ARM64 startup passed. A separate
inventory records all 45 installed APK records and verifies their versions,
architectures, checksums, build commits, origins, and license expressions
against the pinned image digest. The installed-image inventory is not a lock
for Alpine repository inputs on a fresh Dockerfile build, and the Dockerfile
still has a global npm install path that does not consume the lock. The 147 npm
manifests remain one image snapshot. Reproducible image rebuilds and license
and redistribution review remain open before proposing a distributable image.

The machine-readable [`specs/catalog.json`](../specs/catalog.json) links this
record as existing F0 evidence for the affected capabilities. The repository
does not contain or pin catalog-generation tooling. To refresh
[`specs/CATALOG.md`](../specs/CATALOG.md) without editing the generated view by
hand, this update staged the generator and its three source modules from
`vypdev/copilot@0876bcbccdc860a6477c6156451b56a54aa3b97f` under `/private/tmp`
and ran its exported `main(['--write'], repository_root)` and then
`main([], repository_root)` using Node `v24.20.0`. Generation and validation
passed for all 13 capabilities. The validation first exposed four duplicate
documentation paths in `habitat-repository-automation`; exact duplicate
entries were removed from the JSON source before generation. No Copilot package
was installed or configured, and no dependency or workflow was added. The
generator source is pinned in this evidence note for this run, but remains
outside the repository; maintainers still need to approve or pin in-repository
catalog tooling for fully reproducible future regeneration.

The 2026-12-27 native x64 MCP startup and test-only wrapper diagnostics,
including the stable `0.180.0` comparison, are linked from `catalog.json` under
Codex runtime, Security and privacy, and Repository automation. For the
2026-12-28 stable x64 inventory, `catalog.json` was updated and this view was
regenerated and validated again using the same exact external source commit
under `/private/tmp`; no Copilot package or dependency was installed. The
latest HA SSH attempt artifact for run `52332556081` was added to the privacy,
deployment, and repository-automation capability records, then the view was
regenerated and validated with Node `24.20.0` (13 capabilities). The generator
is still outside this repository, so future regeneration is not self-contained.
Keep this view generated, not hand-edited, and retain the maintainer decision to
pin approved in-repository catalog tooling as open.

For current-head alpha run `52695797883`, its sanitized artifact was added to
the Codex runtime, privacy, deployment, and repository-automation capability
records in `specs/catalog.json`. `specs/CATALOG.md` was regenerated and validated
with the same staged generator source and Node `24.20.0`; generation and
validation passed for all 13 capabilities. The generated view was not edited
by hand, and repository-local reproducible catalog tooling remains open.

## Provisional F0 measurement budgets

These single-run ceilings are explicit targets for the F0 slice, not product
service-level objectives. They are provisional and must be reviewed before a
release or an operational support claim.

| Measure | F0 ceiling | Evidence so far | Gate |
|---|---:|---|---|
| App Server initialize response | 5 s | Latest stable ARM64 no-model OpenSSH protocol sample: 238.492 ms; corrected authenticated-turn sample: 253.84 ms | Samples pass; x64 and deployment samples remain |
| Synthetic broker turn completion | 30 s | Corrected OpenSSH turn sample: 17,286.733 ms; all five callbacks and 18 semantic checks passed, but post-turn auth-copy inspection failed and the composite probe remains failed. | Timing is below the provisional ceiling; finalization and semantic gate remain blocked |
| Core idle memory | 128 MiB | Latest recorded idle sample: 3.098 MiB / 128 MiB, 0.00% CPU, 4 PIDs | Idle sample passes; workload and target samples remain |
| Worker idle memory | 512 MiB | Latest recorded idle sample: 15.41 MiB / 512 MiB, 0.15% CPU, 25 PIDs | Idle sample passes; workload and target samples remain |
| Grant revocation and active channel close after cancel | 1 s | Local synthetic SQLite ledger benchmark (50 samples): cancel plus in-process no-op revocation callback median 1.813 ms, p95 2.238 ms, max 3.404 ms. It did not close an SSH channel or cancel a stream. See the [sanitized measurement](../spikes/f0/artifacts/job-lifecycle-latency-darwin-arm64-20261230.json). | Ledger segment is below the numeric ceiling; integrated channel and streaming cancellation remain **BLOCKED** |
| Restart and safe recovery without replay | 10 s | Local synthetic SQLite ledger benchmark (50 samples): reopen ledger plus orphan recovery median 3.179 ms, p95 4.103 ms, max 4.857 ms. This reused the process and did not restart a Worker. See the [sanitized measurement](../spikes/f0/artifacts/job-lifecycle-latency-darwin-arm64-20261230.json). | Ledger segment is below the numeric ceiling; integrated restart and recovery remain **BLOCKED** |

The recorded OpenSSH/sandbox resource sample was captured after initialize
and before stdin EOF; its instantaneous CPU values were Core 0.00% and Worker
0.15%. Do not treat that sample as sustained CPU performance. The lifecycle
benchmark measures only SQLite transitions with an in-process no-op callback.
The full job-cancel, channel-close, streamed cancellation, reconnect, restart,
and restore budgets still require measurements on native ARM64, native x64
where claimed, standalone Compose, and genuine HAOS plus external Worker.

## F0 checklist

- [x] Pin the local App Server executable and matching generated schemas; verify official authentication and one successful selected-model turn.
- [x] Verify private stdio init, streamed text, a persistent thread, process restart, and recovery of completed history on the local host.
- [x] Pass terminal cancellation and per-turn grant revocation. Neither the 45-second lifecycle wait nor the later 15-second broker-thread wait received a delta before interruption, so cancellation during emitted text remains unobserved.
- [x] Exercise the synthetic scoped broker and MCP stdio adapter with executable tests, including a direct no-model-turn App Server MCP client probe. That probe found the App Server-launched stdio child could open the synthetic auth file; see the failed boundary below.
- [x] Complete a signed-in synthetic model turn with the experimental dynamic-only policy and the broker host bridge. The runtime confirmed exactly five architectural functions; the turn called all five, returned a typed unpublished proposal, passed validation, returned a typed clarification, and rejected out-of-scope evidence and a revoked grant. This is developer macOS evidence only.
- [x] On the maintainer-confirmed OrbStack ARM64 daemon, start an unauthenticated App Server thread with `isolatedDynamicTools=true` and run the offline synthetic PDF reconstruction/compiler benchmark. Neither run performs inference or qualifies the App Server sandbox; bubblewrap's user-namespace denial and nonzero signal-based App Server shutdown remain recorded.
- [x] Run a no-model OrbStack Compose host bridge to the separate synthetic broker. The exact five calls, typed proposal, validation, clarification, source scope, and grant revocation passed; no inference or auth file was used. This does not qualify App Server child isolation.
- [x] Rerun the durable no-model remote-MCP Compose probe. A SHA-256-persisted session token was bound to a thread-scoped synthetic turn grant; App Server listed and called all five tools, then denied calls after revocation. Functional checks passed, but shutdown required SIGTERM then SIGKILL (exit `-9`). This is remote transport and grant-binding evidence, not live-turn or isolation qualification.
- [x] Rerun both integrated WebSocket App Server worker and separate-broker feasibility variants on OrbStack ARM64. With `isolatedDynamicTools=true`, the dynamic-only variant passed its required checks; the remote-MCP variant used `false` and passed its required transport and grant checks. Both confirmed the worker's mode-0400 synthetic auth marker existed while the UID-1001 broker got `ENOENT` opening that exact path. Both collected post-tool worker status, observed zero App Server child processes, exited cleanly, and removed temporary containers and networks. Regression tests now fail closed when post-tool status is unavailable or shutdown is unclean. No model turn ran; this does not prove child-to-auth-file denial or full built-in isolation.
- [x] After the floor-level scope fix, rerun the remote-MCP worker probe with explicit model projection, validation-scope, and upper-wall denial checks. All three passed over App Server's actual MCP route, alongside all five typed tools and grant revocation. No model turn or Home Assistant access ran. This confirms scoped DTO behavior on the synthetic remote path; it does not qualify model-originated calls or full App Server isolation.
- [x] Rerun the `isolatedDynamicTools=true` worker variant after the floor-level scope fix. The App Server confirmed the isolated thread; five synthetic dynamic-tool request envelopes passed through the trusted callback adapter, the worker could not reach the broker, the model and validation were floor-scoped, and an upper-wall edit was denied. No model turn ran; this tests the target's no-inherited-tools thread mode and synthetic callback path, not model-originated calls.
- [x] Investigate the stable `0.180.0` startup failure on OrbStack ARM64. A 384 MiB comparison recorded the missing declared ARM64 optional package and `ENOSPC` on an exact-package retry. With 1 GiB temporary storage, the exact stable CLI ran; App Server completed stdio `initialize`/`initialized` and exited 0. The no-auth probe used only registry egress and did not list models, start a turn, infer, or access HA. The project pin remains unchanged.
- [x] Run the integrated App Server worker identity feasibility probe. Thirty of 31 checks passed; the shutdown check failed with exit `-9`. No model turn or MCP child ran, so descendant auth-storage isolation remains open.
- [x] Run the earlier authenticated `model/list` diagnostic without inference; it identified 26 denied `chatgpt.com:443` connections under the previous two-host proxy.
- [x] Under separate one-call approval, run exactly one authenticated `model/list` RPC through the strict two-host proxy. No thread or inference was started and no tool ran; `chatgpt.com:443` was denied. The sanitized artifact stores only denied CONNECT host:port labels. Do not rerun without renewed approval.
- [x] Run the earlier newly approved authenticated synthetic turn through a proxy limited to `auth.openai.com:443`, `api.openai.com:443`, and `chatgpt.com:443`. The turn completed with a delta and zero tool calls; the proxy allowed eight `chatgpt.com:443` connections and denied 16 attempts to nine other hosts. A later one-turn approval and its interrupted result are recorded in the next item.
- [x] Under a later one-turn approval, offer the exact five-tool broker catalog and hostile synthetic evidence in OrbStack ARM64. The restricted proxy denied nine unique `*.oaiusercontent.com:443` destinations; the egress monitor sent SIGINT before a delta or broker tool call. The artifact keeps only denied host:port labels. That attempt preceded the later exact-host approval and successful one-turn result recorded in the next checklist item.
- [x] After explicit approval for exactly twelve TCP/443 destinations, run one synthetic authenticated Compose host-bridge turn on OrbStack ARM64. That distinct run passed the exact five-tool, typed proposal, validation, clarification, scope, hostile-evidence, revocation, and denial assertions. It did not use the final OpenSSH Worker. See [sanitized artifact](../spikes/f0/artifacts/app-server-one-broker-turn-compose-arm64.json).
- [x] Exercise the maintainer-approved three-attempt and cancellation contract in a synthetic SQLite ledger. Ten tests cover revocation before retry, `interrupted` versus `recovery_required`, fail-closed restart recovery, explicit reconciliation, the two-retry maximum, concurrent starts, persisted broker-grant revocation, and backup/restore. All ten pass on the developer host and in the pinned OrbStack ARM64 image with no network; the runner confirms zero leftover containers and networks. The [sanitized target artifact](../spikes/f0/artifacts/job-lifecycle-arm64.json) records the image digest and container limits. The lifecycle ledger is still not integrated with App Server or the product job store.
- [x] Exercise the opt-in SQLite-backed synthetic broker over MCP HTTP on OrbStack ARM64 with no network. The latest 42/42 broker, HTTP, and lifecycle tests prove per-turn grant/source/expiry scope, consent expiry/revocation, durable draft CAS/idempotency, grant persistence and revocation after server restart, synthetic backup/restore with orphan-grant revocation, mode-0600 state, and fail-closed missing-state handling. No model or HA access occurred; this F0 adapter is not used by the authenticated App Server composition or a Habitat deployment. See the [sanitized target artifact](../spikes/f0/artifacts/durable-broker-arm64.json).
- [x] On OrbStack ARM64, wrap the App Server-launched MCP stdio child in the test-only Landlock/seccomp probe. Positive-control synthetic auth, parent `/proc`, process signal, loopback HTTP, and pathname Unix-socket accesses were denied after setup; `fork` and `exec` were denied too. The exact five synthetic tools and typed draft, validation, clarification, and source-scope checks passed. No model, auth, or HA was used. The selected wrapper-boundary suite also passed on native x64 with Landlock ABI 8 and complete socket-syscall denial. This closes only the selected wrapped-child subpath; it does not qualify every built-in, the general App Server boundary, or a Habitat deployment. See the [ARM64 child artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json) and [x64 suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json).
- [x] Run a direct pinned App Server process under Landlock ABI 10 and seccomp in a no-network ARM64 container, with an explicit five-name environment allowlist. On commit `34609ca4036de09b11bdd520c0722a3ed8f6344d`, reachable parent controls opened the synthetic auth marker and created/reaped a child; the sandboxed App Server could not open that marker or fork and had no children. It initialized, denied synthetic built-in `command/exec` for `/bin/true`, and exited cleanly on stdin EOF. No `thread/start`, model identifier, auth, inference, or HA RPC was sent; the five broker names were only checked as a fixture. The narrow process smoke is **PASS**; all-built-in/MCP-child and deployment isolation remain **BLOCKED**. See the [process artifact](../spikes/f0/artifacts/app-server-process-sandbox-arm64.json) and [reproduction](../spikes/f0/README.md#app-server-process-sandbox-probe-on-orbstack-arm64).
- [x] Start pinned App Server `0.180.0-alpha.5.1` in a Linux ARM64 no-network container and complete only stdio `initialize`/`initialized`. The response matched the checked-in initialize schema, no auth file existed before or after, stdin EOF produced exit 0, and the container was removed. No model, account, thread, turn, tool, or HA RPC was sent. See the [sanitized result](../spikes/f0/artifacts/app-server-protocol-startup-arm64.json); this is protocol-startup evidence only.
- [x] On native Linux x64, install the exact pinned alpha from the committed npm lock in runner temp and complete only stdio `initialize`/`initialized` with a fresh synthetic Codex home. Run 52060255199 tested current branch head `f48ffb80e678c6ddda9ad6a8079f3f8ca45727e0` on `ubuntu-runner-4` / Python 3.11.17 / Node 24.20.0 / npm 11.19.0; initialize round trip was 188.618 ms and stdin EOF exit was 0. No auth file, account/model/thread/turn/tool RPC, or HA request was present. Process egress was not isolated. See the [sanitized result](../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json); this is one protocol-startup sample, not low-ISA, child-isolation, or deployment evidence.
- [x] Run no-auth/no-model App Server MCP-child probes on native x64. `bwrap 0.11.1` hid a host-readable marker, but the named-profile alpha run reported `failed`, returned no tools, and produced no child-boundary report. Alpha and stable 0.180.0 Landlock/seccomp wrapper runs failed at MCP status without a child report or observed child Landlock ABI. Neither runtime produced child-isolation evidence. See the [named-profile result](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json), [alpha wrapper result](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json), and [stable result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).
- [x] Run the stable `0.180.0` no-auth/no-model MCP-child slice on native OrbStack ARM64 with the exact five synthetic tools, reachable pre-sandbox controls, and Landlock/seccomp child denial. A batched initialize/initialized attempt exited with zero JSON messages. The probe was corrected to wait for the initialize response before sending `initialized`, and a regression confirms that order; three consecutive corrected runs passed startup, the five typed tool calls, fixed-grant scope denial, auth-file denial, process/environment, network, and IPC checks with Landlock ABI 10. The latest run's JSON-field-separated log classifier found no categories; two previous runs had an uncorroborated legacy whole-line `mcp_spawn_failure` label, and their raw logs were discarded. Probe sequencing is a plausible factor but not a proven runtime cause. Complete child/tool isolation and deployment qualification remain open. See [the stable ARM64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json).
- [x] Pin the Codex npm package graph for F0 protocol startup. The committed npm v3 lock fixes `@openai/codex@0.180.0-alpha.5.1` plus all six optional platform aliases with SHA-512 integrity and exact `registry.npmjs.org` URLs; five lock tests pass. On OrbStack ARM64, `npm ci --ignore-scripts` installed the wrapper and native binary, both matched the existing image's package and bundle inventory, and the no-network container completed `initialize`/`initialized` in 106.030 ms with clean EOF shutdown. No auth, model, thread, turn, tool, or HA RPC was sent. See [lock metadata tests](../spikes/f0/test_codex_runtime_lock.py) and the [locked protocol artifact](../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json).
- [x] Record and verify the installed APK inventory for the pinned ARM64 image. A no-network, read-only container parsed all 45 `aarch64` records and matched version, APK database checksum, build commit, origin, and license fields against the committed inventory. Five parser/verifier regressions and five npm-lock tests pass. This validates the current image digest; it does not lock Alpine repository inputs for a clean image rebuild. See the [inventory](../spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json) and [verification artifact](../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json).
- [x] Run the native x64 standard-library suite and selected Landlock/seccomp wrapper on current branch head `33e72b5142531ee6892c058e9452a2a870a21673` in run 52063815419: 132 of 133 tests passed, one macOS-only skip; Landlock ABI 8 and the selected wrapper check passed. This suite-only run did not start Codex or authenticate/infer. An earlier separate dispatch completed the locked initialize-only startup. At the time of this run, automatic PR events were inactive because the workflow bootstrap was not yet on `master`.
- [x] Re-run the suite manually on current feature head `b4206291cd9ca9c644b0fc7d54827b060fa65574` in run [52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728). Native Linux x86_64 / Python 3.11.17 completed 135 tests: 134 passed, zero failed, one macOS raster skip, in 2.528 seconds. Landlock ABI 8 and the selected test-only wrapper passed. The optional Codex startup was disabled; no Docker, auth, provider, model, or HA traffic ran. See the [updated x64 record](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json).
- [x] Run synthetic OpenSSH host-key and client-key rotation checks on OrbStack ARM64. The old host-key pin was rejected after Worker rotation; the new pin connected only after Core's known-host entry changed. Client-key replacement rejected the old key and accepted the replacement; removing it denied new sessions. An established session survived key removal. A synthetic durable broker/job-ledger grant revocation denied a later broker call, closed the active SSH channel, and marked the job `interrupted`. When grant persistence failed, the channel still closed and the job remained `cancel_requested`, blocking retry; after storage returned, the grant was revoked. Product Core integration and streaming-turn cancellation remain untested.
- [x] Add a test-only durable SQLite pairing registry and active-session coordinator, then exercise it in the ARM64 probe. Twelve unit tests cover code expiry, single use and scope, immutable Worker/home binding, one active Worker per home, concurrent redemption, key-generation CAS, stale-session rejection, channel closure on revocation and storage failure, and SSH entry validation. The probe denied wrong-home/replayed codes and a revoked-key reconnect, persisted only the code digest, confirmed 0700/0600 state permissions, removed new-session authorization before revocation, and closed the registered active SSH channel. Product Core coordination and durable key recovery remain open.
- [x] An initial OpenSSH run on OrbStack ARM64 used a plain shared bridge; a reachable Core positive control accepted a Worker-originated marker. The two Docker bridge variants also failed to establish a one-way channel; see the [directionality comparison](../spikes/f0/artifacts/openssh-network-directionality-arm64.json).
- [x] Repeat the no-auth OpenSSH startup with a separate test-only egress guard holding only `NET_ADMIN`. On OrbStack ARM64, all 92 recorded checks passed. The guard installed IPv4/IPv6 input, output, and forward default-drop rules before Worker creation and after guard restart. Temporary exact-destination exceptions proved synthetic Core, HA, LAN, and internal DNS reachability; direct and DNS-resolved Worker-to-Core/HA/LAN probes plus link-local metadata were denied after exceptions were removed. Killing the guard kept Worker egress blocked; restart reinstalled policy and required Worker restart into the guarded namespace. The Core UID could not change policy. Core's pinned SSH session completed App Server `initialize`/`initialized`. Worker host-key rotation rejected the old pin and accepted the new key after Core's pin update. Client-key replacement rejected the old key, accepted the replacement, and denied new sessions after removal. An active session survived key removal; a synthetic durable broker/job-ledger grant revocation denied a later broker call, closed the SSH channel, and marked the job `interrupted`. When grant storage failed, the SSH channel still closed, the ledger kept `cancel_requested`, retry was blocked, and the grant could be revoked after storage recovery. The pairing coordinator denied wrong-home/replayed codes and revoked-key reconnects, removed new-session authorization, and closed the registered active SSH channel. Product Core integration and cancellation during streaming remain unqualified. SSH rejected remote root login. The latest idle sample was Core 3.098 MiB/128 MiB, 0.00% CPU, 4 PIDs; Worker 15.41 MiB/512 MiB, 0.15% CPU, 25 PIDs. Bubblewrap remained unavailable. External DNS forwarding, provider egress, child/tool isolation, HAOS, and either integrated deployment remain unqualified. An earlier rerun failed at a synthetic LAN marker check with exit 2; the probe now retries that control query for up to one second and the later full rerun passed. See the [sanitized result](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json).
- [x] Combine the forced OpenSSH command with the App Server Landlock/seccomp launcher on native OrbStack ARM64. Commit `4eab534104421e299beeeae56c6bec74baa9dd54` passed all 107 checks, including Core-initiated pinned SSH stdio, environment allowlisting, Landlock ABI 10, seccomp mode 2 and its live `/proc` status, `no_new_privs`, synthetic auth-marker denial, process-creation denial, matching launcher/App Server PID, no App Server children, and a denied synthetic `command/exec` RPC. It started an ephemeral dynamic-only thread with the exact five typed broker schemas and confirmed `isolatedDynamicTools`; no auth, model, inference, broker callback, or Home Assistant request was used. The Core callback dispatcher has unit coverage for stdio request/response correlation, grant scope, expiry, and revocation. The runner copied Python 3.14.11 and libffi from the pinned Codex image with exact file-hash matches; APK inventory records retain PSF-2.0 and MIT license tags. App Server still emitted a bubblewrap availability warning. The current policy blocks process creation, so no MCP or built-in command child ran and the live model-originated broker callback remains unqualified. See the [integrated result](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json), [launcher](../spikes/f0/openssh_process_sandbox_launcher.py), and [Core dispatcher tests](../spikes/f0/test_openssh_app_server_protocol_probe.py).
- [x] Compare two no-egress Docker bridge variants with ICC disabled as requested. Separate internal networks blocked both Core→Worker and Worker→Core; a shared bridge left Worker→Core reachable and did not give Core access to the private published Worker port. OrbStack did not report the ICC option in network inspection. Neither candidate established a one-way channel, and all containers/networks were removed. See the [directionality artifact](../spikes/f0/artifacts/openssh-network-directionality-arm64.json).
- [ ] Pass effective environment, filesystem, process, network, IPC, auth-storage, and built-in-tool isolation for Codex App Server and all tool children on each actual target. The unwrapped stdio MCP child opened a synthetic auth file; the test-only wrapper denied selected child paths but is not the standard App Server policy and does not cover every built-in. The HTTP dynamic-only turn ran with App Server, bridge, and broker on one host identity; it does not prove their process or filesystem separation. The remote HTTP probe with an env bearer showed its synthetic bearer name in a direct `command/exec` child's environment. A static header in temporary private `CODEX_HOME/config.toml` was denied to that child, but App Server and broker still shared one host account. The experimental dynamic-only policy response says the model thread had no inherited built-in capabilities, but no synthetic marker, process, network, IPC, or App Server auth-storage denial was tested in that same live turn. The older `workspaceWrite` and `readOnly` policies failed filesystem isolation. The native ARM64 Compose sandbox failed before child checks; the `externalSandbox` Compose follow-up removed synthetic token names and had no Docker socket, but its child read the synthetic marker/auth file, saw the App Server PID, and reached same-container loopback and Unix IPC. The later broker-container attempt stopped because the actual runtime loopback/internal network controls were not confirmed. HAOS sample-app evidence shows parent token names and their absence from an allowlisted server child, plus direct-peer denial, but contains no App Server or agent. One local HA root was denied by comparison with a reachable host control under each legacy macOS policy; the named-profile synthetic mock was denied.
- [x] Record the narrower integrated process-sandbox result separately from the blocking isolation gate. The forced OpenSSH launcher applies Landlock/seccomp before App Server exec and blocks the synthetic auth marker, process creation, and `command/exec`; 107 transport, network, dynamic-thread, and sandbox assertions passed on ARM64. A later approved synthetic turn completed through OpenSSH with the exact five Core callbacks and exact-host egress; after the result normalizer fix, one separately approved turn passed all 18 semantic assertions, including the typed unpublished proposal, floor-grant scope, validation, clarification, hostile evidence, and grant revocation/denial. It took 17,286.733 ms with zero denied CONNECTs. The full probe is marked fail because a post-turn Docker exec in auth-copy inspection failed without a classified reason; all temporary containers and networks were removed. The run is not replayable under the consumed approval. Full child/tool isolation, native x64 runtime/isolation, HAOS deployment, and standalone Habitat product qualification remain open. F0 remains NO-GO. See the [sanitized result](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json).
- [x] Repeat the no-auth/no-model OpenSSH preflight on commit `fcbce95` with the corrected turn-summary code and explicit Linux x64 workflow selector. OrbStack Linux/ARM64 Docker 29.8.2 and Codex CLI `0.180.0-alpha.5.1` passed 107/107 checks; initialize/initialized took 266.614 ms, an isolated dynamic-only thread registered the five typed broker tools, and no model turn or callback ran. No provider auth, external provider egress, HA, household data, package download, or secret was used; all temporary containers, networks, image, and key directory were removed. See the [sanitized preflight artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64.json).
- [x] Fix the authenticated OpenSSH result normalizer and add a direct-Core-payload regression. The full local suite on macOS 27.2.1 arm64 / Python 3.14.6 ran 131 tests: 130 passed and the Linux-only child-enforcement test was skipped. Native Linux x64 then ran current branch head in run 52060255199: 130 of 131 passed, one macOS raster test skipped, and the selected Landlock/seccomp wrapper passed with ABI 8. The subsequently approved OpenSSH run on 2026-12-27 passed all 18 semantic turn assertions but the composite probe failed during post-turn auth-copy inspection; see the new sanitized artifact. No more inference is authorized.
- [x] Fix post-turn auth-copy status handling without rerunning inference. The runner now verifies the auth copy is private before `turn/start`, records only `private`/`absent`/`invalid` status labels after the turn, and removes the copy only when still present. Fourteen `test_openssh_app_server_protocol_probe.py` unit tests passed on macOS / Python 3.14.6, including status-label allowlisting. The correction preserves the failed overall result and does not establish the unrecorded post-turn auth-copy state; no further inference is authorized.
- [x] Separate Core-initiated SSH RPC success from clean close after stdin EOF in probe evidence. The authenticated-turn artifact records the completed SSH initialization and five-tool turn as a passed round trip; its clean close remains not observed because the post-turn Docker auth-copy inspection failed first, and the overall result remains **FAIL**. The no-auth/no-inference ARM64 preflight on commit `1cf5f7b1cbb794a6f4a2375db8171410f6ec5334` passed 109/109 checks, including both independent SSH evidence fields, on OrbStack Linux/ARM64 with Docker 29.8.2 and Codex CLI `0.180.0-alpha.5.1`. No HA, auth, model catalog, inference, or household data was used; cleanup passed. See the [channel evidence artifact](../spikes/f0/artifacts/openssh-app-server-channel-evidence-arm64.json).
- [x] Rerun the full standard-library suite on commit `1cf5f7b1cbb794a6f4a2375db8171410f6ec5334` on Darwin arm64 / macOS 27.2.1 / Python 3.14.6: 134 of 135 tests passed and one Linux-only kernel-enforcement test was skipped in 2.475 seconds. The initial sandboxed run denied three synthetic loopback listener binds; the full local rerun with bind permission passed. No provider auth, inference, HA, or household data was used. See the [sanitized Darwin suite record](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json).
- [x] Add category-only App Server log diagnostics for the stable MCP failure. The projection bounds total bytes/files, skips symlinks, and never retains raw text; two focused synthetic tests pass. The full Darwin ARM64 suite on commit `2968201033547a0653551a2ba9bb75f546c30ea7` passed 149 of 150 tests, with the Linux-only kernel-enforcement test skipped in 2.541 seconds. The native x64 runtime has not yet been rerun with the new projection, so cause remains unknown.
- [x] Rerun the suite on commit `2968201033547a0653551a2ba9bb75f546c30ea7` on Darwin arm64 / macOS 27.2.1 / Python 3.14.6: 149 of 150 tests passed, zero failed, and the Linux-only kernel-enforcement test was skipped in 2.541 seconds. Synthetic loopback binds were allowed locally; no external network, provider auth, inference, HA, or household data was used. See the [updated Darwin suite record](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json).
- [x] Select OpenSSH as the product transport architecture after the synthetic host-key pin, client-key rotation/new-session revocation, forced-command, channel-directionality, fail-closed guard restart, durable-grant channel-close, and pairing-triggered active-channel checks passed on OrbStack ARM64. This is a transport decision only. Product pairing and active-session lifecycle, durable key recovery, typed Core/Worker RPC, cancellation during a streamed turn, safe reconnect, exact inference/auth egress, worker OS/runtime and package licensing, measured budgets, offline UX, backup/restore, and both deployment qualifications remain open. No real deployment currently passes the full isolation gate.
- [ ] Qualify a real integrated Habitat runtime on genuine HAOS Core plus an external Linux Agent Worker and on the maintainer-confirmed standalone Compose host, including native ARM64 and native AMD64 where support is claimed, with packaging, identity, persistence, lifecycle, channel, and full agent isolation evidence. Sample harness 0.1.4 passed fourteen synthetic contract checks on native ARM64 and emulated AMD64 and passed selected package-contract checks with lifecycle persistence on actual HAOS. Those results do not qualify Habitat or the Agent Worker.
- [x] Create and execute the bounded synthetic two-floor PDF-to-semantic-model-to-GLB spike; baseline and modified plans match independent synthetic truth, both reconstructed models compile deterministically, preserve room polygons, floors, openings and shared meshes with independent IDs, pass internal GLB validation with checksums, and pass browser-local Khronos validation. Concave room polygons are rejected. This remains bounded synthetic evidence and does not satisfy the broader F3 geometry contract.
- [ ] Measure and qualify deployment startup, authenticated turn latency, memory, CPU, recovery, cancellation, and lifecycle against the provisional budgets above on both actual deployment targets. A single offline geometry run was measured on OrbStack ARM64; App Server thread-start was measured without auth or inference. These are spike measurements, not workload qualification.
- [ ] Resolve maintainer decisions for license, dependencies, redistribution, target support, App Server shutdown semantics, and open F0 contracts.

**Latest verification on 2026-12-27:** the documented full ARM64 developer-host
suite ran at commit `9a1a8003886111650488e15ab1bb8781ce5fbfac` on macOS
27.2.1 / Python 3.14.6. With local loopback permitted, it completed 131 tests:
130 passed and the Linux-only kernel-enforcement test was skipped, in 2.554
seconds. An earlier x64 suite-only manual dispatch,
[52065655728](https://github.com/vypdev/habitat/actions/runs/52065655728),
tested branch head `b4206291cd9ca9c644b0fc7d54827b060fa65574` on native Linux
x86_64 / Python 3.11.17: 134 of 135 passed, one macOS raster test skipped, in
2.528 seconds. Its selected Landlock/seccomp wrapper passed with ABI 8. An
earlier separate run 52060255199 tested `f48ffb80e678c6ddda9ad6a8079f3f8ca45727e0`,
installed the committed npm lock, and completed initialize-only protocol
startup in 188.618 ms. Neither x64 run used authentication or inference, and
neither accessed HA. Later on 2026-12-27, the one separately approved OrbStack
ARM64 OpenSSH turn used only synthetic data and no HA access. Its model turn
completed in 17,286.733 ms with all 18 semantic checks passing and no denied
CONNECTs under the exact twelve-host policy. The composite probe remains
failed because the post-turn auth-copy inspection returned an unclassified
Docker exec failure; cleanup of all temporary containers and networks passed.
The observed x64 CPU was an AMD Ryzen 7 7730U with SSE2, SSE4.2, AVX, AVX2,
BMI1, BMI2, FMA, and AES; no cgroup resource limits were reported.
See the [x64 suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json)
and [protocol artifact](../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json).

Subsequent runs 52068805617, 52070019209, and 52071546752 each passed 134 of
135 tests with one macOS raster skip. They tested the alpha named-profile MCP
path, its test-only Landlock/seccomp wrapper, and stable `0.180.0` with that
wrapper. The first App Server runtime reported `failed` with zero tools; the
other two failed at MCP status. Stable `0.180.0` completed initialization and
thread startup before the status failure, so this sample does not isolate a
version-specific cause. No run produced a child-boundary report or evidence
of child denial. See the
[named-profile](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json),
[alpha wrapper](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json),
and [stable comparison](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).
All three used no authentication, inference, or HA.
The later no-model stable run `52077828227` also failed before child evidence:
it reported `runtimeStatus=failed`, zero tools, an empty child report after a
bounded wait, and a sanitized MCP handshake/transport error. The previous stable
run [52099913226](https://github.com/vypdev/habitat/actions/runs/52099913226)
reproduced the failure on head `3b8cced50af2a579287472fb764d44ea74684934`:
initialize and ephemeral thread startup completed, but the MCP handshake closed
while awaiting the initialize response. It used no model selection,
authentication, turn, inference, or HA. The bounded diagnostic inspected four
temporary files (132,978 bytes) and emitted no categories; raw text was not
retained. The single approved retest
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
reproduced the failure on head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`:
runtime status `failed`, zero tools, empty child report, safe categories
`mcp_child_report_unavailable` and `mcp_handshake_transport`. Two log files
(50,738 bytes) emitted no categories; the target's bwrap marker control passed
while `unshare` exited 1. No auth, model selection, turn, inference, or HA was
used. The cause remains unproven and no retry followed.

A separate OrbStack diagnostic then ran stable Codex `0.180.0` as an emulated
Linux x86_64 process in a disposable container. App Server initialized,
started an ephemeral thread, and reported the exact five synthetic tools as
connected. The protocol container had no network, a read-only root, all
capabilities dropped, and no new privileges. This used Node `24.21.0`, while
the native x64 runner used `24.20.0`; it did not use the F0 Worker wrapper or
call tools. It therefore shows that the MCP handshake can succeed in one
emulated environment, but does not explain the native runner failure or
qualify native AMD64 or child isolation. See the [sanitized emulated x64
comparison](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json).

A read-only Hardware overview in the authenticated HA UI showed Home
Assistant Green.
It did not inspect entities, invoke services, install an app, or change HA;
it adds no external Worker or Habitat deployment evidence.

**F1 recommendation: no-go.** One separately approved OrbStack ARM64 authenticated turn completed through the final OpenSSH Worker in 17,286.733 ms. All 18 live-turn semantic checks passed: the model called the five declared broker tools, supplied a typed unpublished proposal, passed grant-limited validation, created a clarification, handled hostile synthetic evidence, and passed revocation and denial checks. No CONNECT was denied under the exact twelve-host policy. The overall probe still failed on an unclassified post-turn Docker exec while checking the auth copy; cleanup completed. The forced-OpenSSH launcher applied Landlock/seccomp, denied the synthetic auth marker and process creation, and denied `command/exec`; this remains a narrow process smoke. It does not cover every built-in or MCP child, and the unwrapped MCP child still has a recorded auth-file leak. Bubblewrap remains unavailable in the Worker PATH. No supported Habitat deployment proves all child boundaries, HAOS external-worker topology, or standalone Compose. Cancellation during streamed output, recovery/restore, measured lifecycle budgets, native x64 full built-in isolation and runner egress, reproducible image rebuilds, licensing and redistribution, and maintainer decisions remain open. Keep the Agent Worker disabled and do not start F1 until all blocking evidence passes and maintainers explicitly approve the phase transition. See the [corrected-turn artifact](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json).

## Latest follow-up (2026-12-28)

- PR run [52162842042](https://github.com/vypdev/habitat/actions/runs/52162842042) on head `38c8042c7b42800fa0c471fdd78ef5424ebb7780` passed the 194-test standard-library suite (193 passed, one macOS-only skip) and a native Linux x86_64 OpenSSH transport probe. Ubuntu package `openssh-server=1:10.2p1-2ubuntu3.8` passed all 31 checks for a loopback-only non-root sshd, exact effective policy, pinned host key and public-key auth, forced-command replacement of command and shell requests, rejection of wrong client key and host pin, PTY denial, direct TCP forwarding denial against a reachable control, and process/temp cleanup. No provider auth, model catalog, inference, or HA was used. The workflow fetched the exact apt candidate, blocked service startup with a temporary `policy-rc.d`, and purged the package plus newly created host keys after the probe. This is native x64 transport evidence only; it does not integrate Core/Worker pairing, test a product network guard or App Server child isolation, or qualify a deployment. See the [sanitized artifact](../spikes/f0/artifacts/openssh-transport-linux-x64-52162842042.json).
- OrbStack ARM64 no-auth OpenSSH/App Server rerun on commit `41df35688890b2e79fc3e6f6e5600453349bb500` passed 109/109 checks at 2026-12-27 18:50 UTC. The first attempt failed during a synthetic control-marker read when the Docker CLI reported `pthread_create failed`; cleanup completed. The single rerun with `GOMAXPROCS=2` passed. It verified the Core-initiated SSH initialize/close path, key and host-key rotation, pairing/revocation, guard failure/restart, control and SSRF denials, allowlisted App Server environment, Landlock ABI 10/seccomp, synthetic auth-marker denial, and registration of five typed tools on a dynamic-only thread. No auth, model listing, inference, HA, household data, provider egress, or package download occurred. Child creation remains denied and Bubblewrap remains unavailable in the Worker PATH, so no MCP or built-in child isolation was tested. All containers, networks, temporary image, and key directory were removed. See the [run-specific artifact](../spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json).
- The latest local Darwin ARM64 standard-library suite ran 159 tests: 158 passed and one Linux-only kernel-enforcement test was skipped in 2.665 seconds (Python 3.14.6, macOS 27.2.1). It includes synthetic SQLite backup/restore with orphan-grant revocation and auth-token exclusion, plus the bounded Docker auth-copy status-read regressions. The backup test does not cover product backup packaging, artifacts, worker keys, Codex auth, or HA credentials. The suite used local loopback controls only; no external network, provider auth, inference, or HA. See the [updated suite artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64.json).
- The restricted OrbStack ARM64 lifecycle container repeated all ten ledger tests in 0.117 seconds. It used the cached image `sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`, no network, UID 1000, read-only root/workspace, dropped capabilities, and no Docker socket; no containers or networks remained. This remains a synthetic lifecycle/SQLite result, not an App Server or Habitat deployment result. See the [ARM64 lifecycle artifact](../spikes/f0/artifacts/job-lifecycle-arm64.json).
- The combined synthetic broker/HTTP/lifecycle suite passed 42/42 in 0.278 seconds on the same restricted OrbStack ARM64 image, including the backup/restore regression. It used no network, auth, inference, or HA and left no containers or networks. See the [durable broker artifact](../spikes/f0/artifacts/durable-broker-arm64.json).
- Three consecutive corrected no-auth/no-model ARM64 runs passed startup and the five-tool MCP-child slice with selected Landlock/seccomp checks. Each used three allowed npm registry CONNECTs and zero denied destinations, with no HA or provider access. The latest `json-fields-near-terms-v2` projection found no categories; two previous runs had an uncorroborated legacy whole-line candidate. The earlier batch-handshake failure and diagnostic history are preserved in the artifact. This validates the corrected probe path, not complete child isolation or deployment.
- A separate emulated Linux x86_64 diagnostic registered the same exact five-tool synthetic MCP catalog with stable `0.180.0` while runtime networking was disabled. The base image and exact wrapper/optional-bundle tarball integrities are recorded in the [artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json). Its Node version and environment differ from the native runner, so the native failure remains unresolved and the emulated run does not qualify AMD64 support.
- The offline ARM64 auth-copy smoke reran the exact status command used by the authenticated-turn probe against a synthetic UID 1001 mode-0600 file, then verified the `absent` state after removal. It used the cached Worker image, no network, a read-only root, and all capabilities dropped; cleanup was verified at 2026-12-27 10:50 UTC. This confirms the command and Docker exec path in a disposable container but does not reproduce or explain the earlier post-turn exec failure. No provider auth or inference was used; the full authenticated-turn probe remains **FAIL**. See the [updated smoke artifact](../spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json) and [runner](../spikes/f0/run_auth_copy_status_smoke.py).
- The OpenSSH auth-copy observer now makes at most one retry, only when a read-only Docker exec fails with empty stdout and stderr. It records fixed status labels per phase and never records Docker output; timeouts and categorized failures are not retried. The focused protocol file was rerun on 2026-12-30 on Darwin 27.3.0 ARM64 / Python 3.14.6 and passed 20/20 in 0.145 seconds, including retry success, bounded exhaustion, and no retry for other failures. Command: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_openssh_app_server_protocol_probe.py` from `spikes/f0/`. This is a more diagnostic status read, not a resolution of the original failure; no authenticated turn was repeated.
- The connected GitHub account is `efraespada`. PR #2 was merged and the PR/manual-only workflow is present on `master`; its bootstrap trigger omitted `pull_request.synchronize` and it has no `push` trigger. PR #1 adds `synchronize` so updates receive the suite. Two individually authorized stable probes were run: [52099913226](https://github.com/vypdev/habitat/actions/runs/52099913226) on head `3b8cced50af2a579287472fb764d44ea74684934`, then [52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886) on head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`. The latest suite passed 161 of 162 tests with one macOS-only skip; stable `0.180.0` again failed before child evidence with no tools and an empty child report. Its safe categories were `mcp_child_report_unavailable` and `mcp_handshake_transport`; no log categories were found. Neither probe used auth, model selection, turn, inference, or HA. The latest package lock was generated in runner temp and removed by cleanup; its digest is in the [retest artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json). No retry followed the latest failure.
- One manual run from PR #1 branch head `4f3f2f5ae09c73f00ad3f9ec1599c22dee8cb3c9` enabled only the test-only Bubblewrap MCP input. Native Linux x86_64 / Python 3.11.17 / Node 24.20.0 ran 164 standard-library tests: 163 passed and one macOS raster test was skipped in 2.537 seconds. `bubblewrap 0.11.1` hid a host-readable synthetic marker, while the separate unprivileged `unshare` check exited 1. The pinned alpha App Server reported `failed`, returned no tools, and produced no child report (`mcp_child_report_unavailable`). This supplies no MCP-child isolation evidence. It used no authentication, model selection, inference, or HA; temporary state cleanup completed. The runner did not enforce process-level egress isolation. No retry followed. See the [sanitized Bubblewrap-mode artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) and [run 52116610229](https://github.com/vypdev/habitat/actions/runs/52116610229).
- The following PR synchronize run [52117747223](https://github.com/vypdev/habitat/actions/runs/52117747223) on head `c803e9ff9076d3bb35fb3b361f959c4ae260f4eb` passed 163 of 164 standard-library tests in 2.480 seconds, with one macOS raster skip. Every optional App Server probe was skipped, so it did not repeat the Bubblewrap diagnostic and used no authentication, model, inference, or HA. The workflow completed successfully.
- The next manual run [52119324812](https://github.com/vypdev/habitat/actions/runs/52119324812) on head `95a95305131d1f0caf804d02c8499fe74622dd1d` used only the test-only Bubblewrap MCP input. Native Linux x86_64 (AMD Ryzen 7 7730U, kernel `7.0.0-48-generic`, Python 3.11.17, Node 24.20.0) passed 166/167 standard-library tests with one macOS-only skip in 2.319 seconds. Bubblewrap 0.11.1 hid the host-readable synthetic marker, but the direct launcher exited 127 without a child report; that run discarded stderr, so the exact cause is unknown. The pinned alpha App Server also failed before tool discovery and produced no child report (`mcp_child_report_unavailable`). It used no authentication, model, inference, or HA; cleanup completed. The next diagnostic change captures stderr only into a temporary file and emits an allowlisted category plus byte count, then removes the raw file. The App Server MCP step will now be gated on the direct launcher succeeding. This runner has no process-level egress isolation. See the [Bubblewrap-mode artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json); the failed run supplies no child isolation evidence.
- The following manual run [52121501710](https://github.com/vypdev/habitat/actions/runs/52121501710) on head `1742bdf5194949404c1c076b4d9cc3cf47440d0f` enabled only the test-only Bubblewrap MCP input. It passed 168/169 standard-library tests, with one macOS-only skip, in 2.302 seconds on the same native Linux x86_64 runner (Python 3.11.17, Node 24.20.0). The standalone Bubblewrap 0.11.1 marker control passed, but the exact launcher still exited 127. Its stderr was captured to a temporary file and projected as `bwrap_error_unclassified` with a 195-byte count; raw stderr was removed. `preflight_phase` was null and no child report was available. Because the direct probe failed, the pinned alpha App Server step was skipped and the workflow failed at the final require step. No auth, model, inference, or HA was used; cleanup completed. The runner did not enforce process-level egress isolation. Upstream Bubblewrap source distinguishes namespace setup errors from payload `execvp` failures, so the next diagnostic adds generic namespace and payload-exec categories; the current result remains unclassified and supplies no child-isolation evidence. See the [Bubblewrap-mode artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) and [run 52121501710](https://github.com/vypdev/habitat/actions/runs/52121501710).
- The latest manual run [52122540332](https://github.com/vypdev/habitat/actions/runs/52122540332) on head `3b365a44daef84a20436c1f42f3df7a30265bf82` passed 169/170 standard-library tests with one macOS skip in 2.477 seconds. Bubblewrap 0.11.1 again hid the synthetic marker, but the direct launcher again exited 127. Its 195 stderr bytes projected to the same `bwrap_error_unclassified` category; raw stderr was removed. The added namespace and payload-exec matchers did not identify the message. There was no preflight or child report, and App Server was skipped. No auth, model, inference, or HA was used; cleanup completed. Runner process egress was not isolated. The cause remains unknown and the x64 child-isolation gate remains **FAIL**. See the same [Bubblewrap-mode artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) and [run 52122540332](https://github.com/vypdev/habitat/actions/runs/52122540332).
- The next manual run [52125776857](https://github.com/vypdev/habitat/actions/runs/52125776857) on head `97ba3144855ee70f175e98d185b45dfcdb0221fb` passed 172/173 standard-library tests with one macOS-only skip in 2.476 seconds. Bubblewrap 0.11.1 hid the host-readable synthetic marker. The three isolated direct diagnostics all passed, including Python payload execution, confirming the selected interpreter library path is present. The launcher still returned 2 before writing its preflight report, with no stderr or child report; App Server was skipped and the final require step failed. No auth, model, inference, or HA was used; cleanup completed. The runner did not enforce process-level egress isolation. A follow-up change records only a fixed category when one of the launcher's input validations rejects the synthetic setup; that instrumentation has not yet been verified on x64. The x64 child-isolation gate remains **FAIL**. See the [Bubblewrap-mode artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) and [run 52125776857](https://github.com/vypdev/habitat/actions/runs/52125776857).
- The next manual run [52126820679](https://github.com/vypdev/habitat/actions/runs/52126820679) on head `cc52f22d900d2bd74860379d09826e796039fb7c` passed 175/176 standard-library tests with one macOS-only skip in 2.472 seconds. Bubblewrap 0.11.1 again hid the host-readable synthetic marker, and all three direct diagnostics passed. The new sanitized report categorized the early rejection as `bubblewrap_path_invalid`: the outer probe received an absolute Bubblewrap path but did not propagate the required variable into the inner launcher's allowlisted environment. App Server was skipped. No auth, model, inference, or HA was used; cleanup completed. A one-line environment propagation fix is now in the branch and still needs x64 verification. The x64 child-isolation gate remains **FAIL**. See the [Bubblewrap-mode artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) and [run 52126820679](https://github.com/vypdev/habitat/actions/runs/52126820679).
- The next manual run [52127305223](https://github.com/vypdev/habitat/actions/runs/52127305223) on head `4af0f351799f36db7be7c1b21939fcc9bfa0d649` passed 175/176 standard-library tests with one macOS-only skip in 2.499 seconds. The path propagation fix passed its new early check: all parent synthetic controls were reachable and Bubblewrap entered the launch phase. Bubblewrap then returned 1 with 1,346 stderr bytes projected to `bwrap_error_unclassified`; raw stderr was removed and no child report was written, so App Server was skipped. The three isolated diagnostics still passed. No auth, model, inference, or HA was used; cleanup completed. A next diagnostic will leave a sanitized child-entry phase marker and separately exercise the complete Bubblewrap option set with a harmless synthetic executable. The x64 child-isolation gate remains **FAIL**. See the [Bubblewrap-mode artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json) and [run 52127305223](https://github.com/vypdev/habitat/actions/runs/52127305223).
- The next manual run [52128352371](https://github.com/vypdev/habitat/actions/runs/52128352371) on head `2840b803de1b41884d2c1cf09f19b4c17572e517` passed 176/177 standard-library tests with one macOS-only skip in 2.408 seconds. The standalone Bubblewrap marker control passed on the same x64 runner. The direct diagnostic did not emit its report because its full-command diagnostic raised a `NameError` before summary; the stack trace remains in that Actions run log. App Server was skipped and no child-isolation result is available. No auth, model, inference, or HA was used; cleanup completed. The follow-up fixes the missing import and captures outer probe stderr into temporary runner storage, projecting only a fixed exception category and byte count before deleting it. This wrapper change is not yet x64 verified. F0 remains **NO-GO**.
- Manual run [52129139046](https://github.com/vypdev/habitat/actions/runs/52129139046) on branch head `fc8e5588e550f6e7764624af595bea354be35d77` passed 177 of 178 standard-library tests in 2.317 seconds, with one macOS-only skip. On native Linux x86_64 / Python 3.11.17 / Node 24.20.0, Bubblewrap 0.11.1 hid the synthetic host marker and all four isolated launch diagnostics passed. The direct sandbox process started, but its descendant probe timed out after five seconds; the combined IPv4/IPv6 egress check was false, and this run did not identify the stalled check or the failing network component. The App Server MCP step was skipped, so no child-isolation result was observed. No provider auth, model selection, inference, or HA was used; cleanup completed. The follow-up records only fixed check names on timeout, exposes separate route/interface booleans, and corrects IPv4 netmask and headerless IPv6 route parsing using the [Linux kernel network test route format](https://android.googlesource.com/kernel/tests/%2B/refs/heads/main/net/test/net_test.py). F0 remains **NO-GO**. See the [Bubblewrap artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).

- Manual run [52130817278](https://github.com/vypdev/habitat/actions/runs/52130817278) on head `b81ce8fb7fc94b46e8673e449d854af0ae729b06` passed 181 of 182 standard-library tests in 2.292 seconds, with one macOS-only skip. Native Linux x86_64 / Python 3.11.17 / Node 24.20.0 again passed the standalone Bubblewrap marker control and all four isolated launch diagnostics. The direct child reached its descendant wait but timed out; IPv4 route absence and loopback-only interface checks passed, while the strict IPv6 no-default-route check failed. The new timeout label was filtered by its own allowlist and appeared null, so startup versus an in-child stall remains unknown. App Server MCP was skipped; no auth, model, inference, or HA was used, and cleanup completed. The follow-up exposes a fixed startup label, permits a default route bound only to loopback in the egress assertion, and raises only the synthetic probe timeout. F0 remains **NO-GO**. See the [Bubblewrap artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).

- Manual run [52131571273](https://github.com/vypdev/habitat/actions/runs/52131571273) on head `87719eccbdf74b2e891fdf94acc3fd524ff705d6` passed 181 of 182 standard-library tests in 2.293 seconds, with one macOS-only skip. Native x86_64 Bubblewrap 0.11.1 hid the host synthetic marker; the three namespace/mount/Python diagnostics and full launch config passed. Parent controls showed no external IPv4 or IPv6 default route and only loopback in the worker net namespace. The descendant process still timed out before its first marker after 15 seconds. Inspection found the command passed `script --descendant` but the dispatcher expected three `sys.argv` entries instead of two. App Server MCP was skipped; no auth, model, inference, or HA was used and cleanup completed. The follow-up fixes the argv contract and tests it. F0 remains **NO-GO**. See the [Bubblewrap artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
- PR synchronize run [52132041191](https://github.com/vypdev/habitat/actions/runs/52132041191) on head `2692cf87ac18e310c12d8be09a0adf74f5220c20` passed 182/183 standard-library tests in 2.291 seconds, with one macOS-only skip. The optional Bubblewrap/App Server probes were not enabled by this PR event; it is suite evidence only.
- Manual run [52132277019](https://github.com/vypdev/habitat/actions/runs/52132277019) on the same head passed 182/183 standard-library tests in 2.281 seconds, with one macOS-only skip. Native Linux x86_64 / Python 3.11.17 / Node 24.20.0 / Bubblewrap 0.11.1 passed the marker control and all four isolated launch diagnostics. The direct sandbox entered `mcp_stdio_starting`; the parent-side synthetic boundary controls passed, but `descendant_in_same_sandbox` was false and the App Server MCP step was skipped. The implementation compared the descendant check keys to an incomplete exact set: the child also returns IPv4 route, IPv6 route, and loopback-interface diagnostics. Because the sanitized report did not include the child's per-check values, this run proves no descendant isolation. The local fix accepts the complete exact check schema and still requires every check and namespace identity to pass; focused tests pass 18/18. Native x64 verification is pending. No auth, model, inference, or HA was used; cleanup completed. The runner did not enforce process-level egress isolation. See the [Bubblewrap artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
- Manual run [52133329406](https://github.com/vypdev/habitat/actions/runs/52133329406) on head `9625bb9ec891f0f7c938734b43dbd93624b07b10` passed 183/184 standard-library tests in 2.824 seconds, with one macOS-only skip. On native Linux x86_64 / kernel `7.0.0-48-generic` / AMD Ryzen 7 7730U / Python 3.11.17 / Node 24.20.0 / Bubblewrap 0.11.1, the direct launcher and all 12 parent/descendant checks passed. This verifies the synthetic direct Bubblewrap path only. Pinned App Server `codex-cli 0.180.0-alpha.5.1` returned zero tools after `mcp_handshake_transport`; its child report stayed empty and the probe failed. The JSON-field classifier found no safe categories in two temporary log files (50,738 bytes); cleanup completed. No authentication, model, inference, or HA was used. The runner did not enforce process-level egress isolation. App Server child isolation remains **FAIL**; no F0 gate is closed by this direct result. See the [Bubblewrap artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
- Manual run [52135589145](https://github.com/vypdev/habitat/actions/runs/52135589145) on head `3e4df8f17b944dd1a7626986367d6e074b649c84` passed 183/184 tests, with one macOS-only skip in 3.158 seconds. Its App Server probe reached result projection, but the workflow sanitizer raised `NameError: boundary was not defined`; no runtime conclusion is drawn from that run. The follow-up fixes the projection and PR run [52135960057](https://github.com/vypdev/habitat/actions/runs/52135960057) passed the standard suite.
- Manual run [52136042124](https://github.com/vypdev/habitat/actions/runs/52136042124) on head `aab4813ba2db911f9850e4b9179a7de67b77ea98` passed 183/184 tests, with one macOS-only skip in 2.566 seconds. The no-wrapper App Server probe reported `codex-cli 0.180.0-alpha.5.1`, `runtimeStatus=failed`, `mcp_handshake_transport`, zero tools, and no child report. This run configured a model in the local `thread/start` request but did not authenticate or start a model turn; no inference or HA request occurred. The projection now includes the missing boundary binding. PR run [52136547873](https://github.com/vypdev/habitat/actions/runs/52136547873) passed the standard suite after adding an explicit no-model mode.
- Manual run [52136652944](https://github.com/vypdev/habitat/actions/runs/52136652944) on head `bffebb7955a65e2d15a94499cd90ce764932d089` passed 183/184 tests, with one macOS-only skip in 2.559 seconds. The command used `python3 spikes/f0/app_server_mcp_probe.py --no-model`. The same pinned runtime again reported `mcp_handshake_transport`, `runtimeStatus=failed`, zero tools, and no child report. `model_selected`, `model_turn_started`, `authenticated`, and `inference` were false; cleanup completed. No HA request was made. This confirms the handshake failure is not caused by the model field, but still does not establish child isolation. Runner process egress was not isolated. See the [native x64 follow-up artifact](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json).
- Manual no-model Landlock run [52139625450](https://github.com/vypdev/habitat/actions/runs/52139625450) on head `20c00ee2b58b33dd8a4ea1a71195bc689f7d299c` passed 186/187 standard-library tests with one macOS-only skip in 2.857 seconds. On native Linux x86_64 / kernel `7.0.0-48-generic` / Python 3.11.17 / Node 24.20.0, pinned `codex-cli 0.180.0-alpha.5.1` connected with the test-only Landlock/seccomp wrapper around its MCP child. The child report observed Landlock ABI 8, exactly the five synthetic tools, and successful denials for synthetic auth storage, filesystem, process signaling, network, IPC, Docker socket, and HA-token names; reachable loopback HTTP and Unix-socket controls each registered one positive request. No auth, model listing, inference, or HA was used. npm package retrieval was the only external request. The `vypdev` runner did not enforce process-level egress isolation. This resolves the prior wrapped-handshake failure for this probe configuration; it does not resolve the unwrapped auth-file leak or qualify all built-ins, descendants, production policy, or a deployment. F0 remains **NO-GO**. See the [sanitized run artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json).
- Manual stable Codex run [52141050276](https://github.com/vypdev/habitat/actions/runs/52141050276) on head `b1ca9d3faf4e52601bfd2b485cfd0a0ca609dee5` passed 186/187 standard-library tests with one macOS-only skip in 2.657 seconds. On native Linux x86_64 / kernel `7.0.0-48-generic` / Python 3.11.17 / Node 24.20.0, stable `codex-cli 0.180.0` connected through the test-only Landlock/seccomp MCP-child wrapper after the workflow explicitly selected `/usr/bin/python3` (3.14.4) for that child. The exact five synthetic tools and child report were observed; Landlock ABI 8 and all wrapper-required auth, environment, process creation/exec, HTTP, Unix-socket, Docker-socket, and HA-token-name checks passed. The two reachable local controls each recorded one pre-confinement request. No auth, model selection, model listing, inference, or HA was used; npm registry retrieval was the only probe dependency fetch. The runner did not enforce process-level egress isolation. This confirms the interpreter-path cause for the earlier wrapped stable handshake failure in this probe configuration; it does not resolve the unwrapped auth-file leak, explain the separate nested Bubblewrap failure, or qualify all built-ins, descendants, or a deployment. See the [sanitized stable result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).
- Runtime cross-check: the official [Codex CLI 0.180.0 release notes](https://github.com/openai/codex/releases/tag/rust-v0.180.0) include Linux sandbox fixes for symlink and bind-mount permission enforcement, but no MCP handshake fix. Upstream issue [#67817](https://github.com/openai/codex/issues/67817) reported a similar local stdio handshake symptom on Windows with app-server 0.177.4, then closed it after that failure stopped reproducing on 0.178.0-alpha.5. The platform and versions differ, so it does not explain the Linux x64 F0 result.
- Manual Bubblewrap run [52144642652](https://github.com/vypdev/habitat/actions/runs/52144642652) on head `337bbbb3d2162706620a48b5881f7520acc258f9` ran 190 standard-library tests: 189 passed and one macOS-only test was skipped, in 2.290 seconds. Native Linux x86_64 used kernel `7.0.0-48-generic`, AMD Ryzen 7 7730U, Python 3.11.17, Node 24.20.0, Bubblewrap 0.11.1, and pinned `codex-cli 0.180.0-alpha.5.1`. The standalone and App Server-launched Bubblewrap probes passed, the MCP runtime connected with exactly five synthetic tools, and the child report observed all 12 isolation checks, including same-sandbox descendant isolation. A parent-side check confirmed the one HTTP and one Unix control were each reachable before confinement and denied inside the child. No provider auth, model listing, inference, or HA was used; the pinned npm package was retrieved. The runner did not enforce process-level egress isolation, and the standalone unprivileged user-namespace probe exited 1 despite the Bubblewrap probes passing. This is a **PASS for the test-only native x64 MCP-child slice**, not all built-ins/children, worker egress, or a deployment gate. See the [sanitized artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json).
- Manual stable outer-process run [52153009326](https://github.com/vypdev/habitat/actions/runs/52153009326) on head `98e6539240eeec2af4bd33b44827ed3c4409856c` passed 190 of 191 standard-library tests in 2.286 seconds, with one macOS-only skip. Native Linux x86_64 / kernel `7.0.0-48-generic` / AMD Ryzen 7 7730U / Python 3.11.17 / Node 24.20.0 / Bubblewrap 0.11.1 installed stable `codex-cli 0.180.0` with lifecycle scripts disabled and temporary lock digest `f9f43f43b620a3a795c0afd9e8618f7ea461b60cf52824d449723d369b6d240a`. The standalone unprivileged user-namespace probe returned 1, but the actual Bubblewrap boundary started successfully. Host positive controls for synthetic auth/file, PID, IPv4, IPv6, and Unix IPC were all reachable before confinement and denied inside. Stable App Server received only `initialize` and `initialized`, completed in 97.341 ms, and exited 0; its process environment was allowlisted and it inherited separate user/mount/PID/network/IPC/UTS namespaces with only loopback and empty effective capabilities. No auth, account, model, thread, turn, tool, inference, or HA RPC was sent; npm registry retrieval was the only external fetch. This passes the test-only outer process-startup slice, not all built-ins/descendants, the production egress guard, or a deployment topology. F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json).
- The locked stable `0.180.0` candidate then passed a local OrbStack Linux ARM64 Compose run. The committed package lock SHA-256 was `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`; Node `24.20.0` and npm `11.19.0` ran `npm ci --ignore-scripts`. Only three CONNECTs to `registry.npmjs.org:443` were allowed and none denied. App Server initialized, connected the exact five synthetic tools, and passed selected Landlock/seccomp child auth, filesystem, process, network, and IPC denials. The 2026-12-27 rerun measured 77.547 ms for the initialize RPC and 10,158.846 ms to MCP readiness; 13 `docker stats` samples measured peak CPU at 108.59% and memory at 639,002,214 bytes under configured probe limits of 2 cores, 805,306,368 bytes, and 64 PIDs. App Server logged that its built-in Bubblewrap could not create user namespaces; the external Landlock/seccomp wrapper enforced the child boundary. Calls were synthetic and no model turn, auth, inference, HA, or household data was used. Compose cleanup left zero project containers and networks. This is not a product Worker or complete built-in isolation result. Package-lock metadata says Apache-2.0 for the seven Codex package records; it is not legal review or redistribution approval. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json).
- Manual native x64 run [52173333264](https://github.com/vypdev/habitat/actions/runs/52173333264) installed the same committed stable candidate lock with `npm ci --ignore-scripts`, verified its SHA-256 and native `@openai/codex-linux-x64@0.180.0-linux-x64` package, and passed the 204-test suite (one macOS-only skip). The no-auth/no-model App Server connected all five synthetic tools; selected child auth-storage, filesystem, network, and IPC denials passed under test-only Landlock/seccomp ABI 8. No authentication, model selection, turn, inference, HA, or household data was used. The runner did not enforce process-level egress isolation. This confirms the same package graph and selected child slice on native x64, not complete built-in/descendant isolation, production egress, or a Habitat deployment. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-lock-x64-52173333264.json).
- Manual native x64 run [52176244994](https://github.com/vypdev/habitat/actions/runs/52176244994) on head `3ddac586a6741624566e05a28b76f266e1ea33d9` passed 209/210 standard-library tests with one macOS-only skip. Stable Codex `0.180.0` from the exact committed package lock (SHA-256 `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`) completed a test-only outer Bubblewrap slice on native Linux x86_64. The direct `command/exec` child, an App Server-launched synthetic MCP child, and one descendant from each denied host-positive synthetic auth/file/PID, IPv4/IPv6, and Unix IPC controls; DNS, Docker socket, HA-token names, environment, namespace inheritance, and capability checks also passed. It sent initialize/initialized, one synthetic `command/exec`, started an ephemeral thread without a model turn, and made one direct synthetic MCP tool call. No auth, model listing, inference, HA, or household data was used; npm registry retrieval was the only external dependency fetch, before confinement. Runner process egress was not isolated. This is a **PASS for this test-only x64 process-child slice**, not complete built-in/MCP, product egress, or deployment qualification. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52176244994.json).
- The preceding combined probe [52175842761](https://github.com/vypdev/habitat/actions/runs/52175842761) had passed the direct and MCP-child Bubblewrap steps but failed in the probe's built-in report setup with `UnboundLocalError`; it did not produce runtime evidence for that path. Commit `3ddac58` moved mode initialization ahead of its first use. Run [52176244994](https://github.com/vypdev/habitat/actions/runs/52176244994) then passed the built-in child and descendant checks. This diagnoses the previous failure as a probe defect; it does not change the remaining F0 gates.
- PR synchronize run [52177392195](https://github.com/vypdev/habitat/actions/runs/52177392195) on head `7abff28a3ed4470562a13c7697b27cc751e1cdb4` passed 209/210 standard-library tests with one macOS-only skip and re-ran the native Linux x64 OpenSSH transport probe against `openssh-server=1:10.2p1-2ubuntu3.8`; all 31 synthetic checks passed, including wrong-key/host-pin rejection, forced-command, PTY, TCP forwarding, effective policy, and cleanup. No provider auth, model listing, inference, or HA was used. Optional Codex runtime probes were skipped on this PR event; the prior manual run remains the stable outer-Bubblewrap evidence.
- The workflow now pins its three external GitHub Actions to the exact commits resolved in recent runs: checkout `3d3c42e5aac5ba805825da76410c181273ba90b1`, setup-python `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`, and setup-node `949feb2413d6458794dcd2491c4babbbce0c15c1`. GitHub reports each commit signature as verified. This fixes action code revisions; it does not close Codex dependency licensing/redistribution review or the remaining F0 gates.
- On 2026-12-27, the documented standard-library suite command `python3 -m unittest discover -s spikes/f0 -p 'test_*.py'` passed locally on Darwin arm64 / macOS 27.2.1 / Python 3.14.6: 210 tests ran, 209 passed, and one Linux-only kernel-enforcement test was skipped in 2.928 seconds. The first sandboxed attempt could not bind synthetic loopback listeners and produced two proxy errors plus one HTTP-server failure before assertions; the permitted loopback rerun passed. No provider auth, inference, HA request, or household data was used.
- Manual workflow dispatch [52183814778](https://github.com/vypdev/habitat/actions/runs/52183814778) passed 209/210 native Linux x64 standard-library tests with one macOS-only skip in 2.306 seconds, then passed stable `codex-cli 0.180.0` direct built-in and synthetic MCP child/grandchild checks under Bubblewrap `0.11.1`. The exact committed runtime lock SHA-256 was `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`; the native package was `@openai/codex-linux-x64@0.180.0-linux-x64`. The App Server sent initialize/initialized, one `command/exec`, started an ephemeral thread without a turn, and made one synthetic MCP report call. It used no provider auth, model catalog, inference, HA, or household data; runner process egress remained available outside the Bubblewrap boundary. No all-tools broker turn or product deployment was tested. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52183814778.json).
- A read-only check from the user-provided Home Assistant Green session found the candidate worker hostname resolving, TCP port 22 open, and the same Ed25519 host-key fingerprint across two sequential scans. Manual workflow-dispatch run [52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222) passed that fingerprint as an input, compared it with the current native x64 runner's local Ed25519 host key, and found a match. The job output and committed artifact retain only booleans, not the fingerprint. No SSH authentication/login, HA API request, entity read, service call, or configuration change occurred. This correlates the current endpoint key with the runner; persistence across restart and Habitat Worker deployment remain unverified. See the [sanitized artifact](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json).
- The existing standard-library suite passed locally on 2026-12-28: 210 tests ran, 209 passed, and one Linux-only kernel-enforcement test was skipped in 3.072 seconds. The first sandboxed attempt could not bind synthetic loopback listeners and failed before the relevant assertions; the permitted loopback run passed. No provider auth, inference, HA API request, or household data was used.
- I reviewed the current `vypdev/homeassistant-gateway` CI workflow as runner precedent. Its backend and fake-HA integration tests use self-hosted Linux; Docker-dependent packaging/frontend jobs use macOS ARM64, with the AMD64 package build under QEMU. That does not establish a native AMD64 Docker host or prove that the Home Assistant-reachable SSH endpoint is the same runner. Habitat's no-auth x64 probes use an explicit native `X64` runner label. See the [Gateway CI workflow](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/ci.yml) and [repository automation notes](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/repository-automation.md).
- PR-only run [52182292899](https://github.com/vypdev/habitat/actions/runs/52182292899) on native Linux x86_64 / Python 3.11.17 passed 209/210 standard-library tests with one macOS-only skip in 2.290 seconds, then passed all 31 loopback-only OpenSSH checks. Ubuntu OpenSSH `1:10.2p1-2ubuntu3.8` verified effective sshd policy, pinned host/public keys, forced-command replacement of arbitrary commands and shell requests, rejection of incorrect client/host keys, PTY and forwarding denial, and cleanup. A synthetic forwarding control was reachable before SSH and denied after confinement. The package fetch happened before the loopback probe; the installed package and generated host keys were removed afterward. No provider auth, model catalog, inference, or HA was used. This is native x64 transport evidence, not a Habitat Core/Worker deployment or product pairing/key-recovery result. See the [sanitized artifact](../spikes/f0/artifacts/openssh-transport-linux-x64-52182292899.json).
- Manual workflow dispatch [52188851418](https://github.com/vypdev/habitat/actions/runs/52188851418) on native Linux x64 passed 209/210 standard-library tests, with one macOS-only skip, then failed the stable `codex-cli 0.180.0` outer-Bubblewrap built-in child probe. The App Server process received a fixed synthetic `ACCESS_TOKEN` marker. Its direct `command/exec` child and the attempted grandchild both reported that `ACCESS_TOKEN` remained in their environment; the grandchild's typed report did not return. The MCP child and grandchild omitted the variable and passed the selected boundary checks. The remaining reported built-in checks for auth/file, PID, IPv4/IPv6, Unix IPC, DNS, Docker socket, HA-token names, namespace inheritance, and capabilities passed. No authentication, model catalog, inference, or HA was used; the exact locked npm package was retrieved before the probe and runner process egress was not isolated. This is a **FAIL** for built-in child environment containment, not a failure of the MCP wrapper and not product deployment evidence. The sanitized record omits the synthetic marker value and raw logs: [artifact](../spikes/f0/artifacts/app-server-outer-bwrap-builtin-stable-x64-52188851418.json).
- PR run [52190720987](https://github.com/vypdev/habitat/actions/runs/52190720987) ran the updated 213-test suite on native Linux x64 (212 passed, one macOS-only skip) and reran stable `codex-cli 0.180.0` with `shell_environment_policy.ignore_default_excludes = false` in its temporary probe configuration. The option removed the synthetic `ACCESS_TOKEN` name from the built-in child, MCP child, and both grandchildren. The added procfs test then showed that both direct children could read App Server's parent process environment and see the synthetic marker there. The built-in descendant report returned after the environment-filter change. This **FAIL** means the config filter is not a sufficient isolation boundary; neither an inner runtime sandbox nor the independent MCP Bubblewrap launcher was exercised in this mode. No provider auth, model listing, inference, HA, or household data was used. Runner process egress was not isolated; the exact locked npm package was retrieved before the probe. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-parent-env-stable-x64-52190720987.json).
- PR run [52191539722](https://github.com/vypdev/habitat/actions/runs/52191539722) passed 212/213 native x64 standard-library tests with one macOS-only skip and requested Codex's `readOnly` sandbox for the direct `command/exec` child inside the outer test Bubblewrap boundary. App Server initialized and started a synthetic thread, but the command returned no report; the probe did not yet project the RPC error to a safe category. The unwrapped synthetic MCP child still omitted the marker from its own environment but could read the App Server parent environment through procfs. No provider auth, model listing, inference, or HA was used. This is a **FAIL** and does not establish that Codex's normal sandbox is broken; the exact cause of the missing direct-child report is unknown. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-readonly-stable-x64-52191539722.json).
- PR run [52192171079](https://github.com/vypdev/habitat/actions/runs/52192171079) passed 213/214 native x64 standard-library tests with one macOS-only skip. The stable `readOnly` `command/exec` request returned a typed RPC result, but there was no parseable child report and no RPC error object. The unwrapped synthetic MCP child still read the App Server parent's environment and saw the fixed synthetic marker; its grandchild did not see the marker in the immediate parent. No provider auth, model listing, inference, or HA was used. The result remains **FAIL** and the missing child report's cause remains unknown. See the [sanitized diagnostic](../spikes/f0/artifacts/app-server-outer-bwrap-readonly-diagnostic-stable-x64-52192171079.json).
- PR run [52193435023](https://github.com/vypdev/habitat/actions/runs/52193435023) passed 215/216 tests with one macOS-only skip. A tiny Python launcher successfully called `PR_SET_DUMPABLE=0` before replacing itself with the pinned Node executable; App Server initialized, but its process environment remained readable and the MCP child again saw the synthetic token marker. The pre-exec setting therefore did not survive the normal Node `execve`; Linux documents that `execve` sets dumpable to 1 for an ordinary executable ([manual](https://man7.org/linux/man-pages/man2/execve.2.html)). The `readOnly` command returned a typed result without a child report; this run did not capture a cause. No provider auth, model, inference, or HA was used. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-predumpable-stable-x64-52193435023.json).
- PR run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790) passed 214/215 tests with one macOS-only skip. Stable Codex `0.180.0` initialized under outer Bubblewrap. The `readOnly` built-in command result had exit code 1, empty stdout, and 210 stderr bytes in the fixed `sandbox_setup` category. The configured nested-Bubblewrap MCP launcher was registered, but `thread/start` did not yield an ephemeral thread; no MCP status or tool-call was sent. The run did not safely classify the thread-start response, so its cause is unknown. A synthetic auth file was created before App Server startup and removed after shutdown; no provider auth, model listing, inference, HA, or household data was used. This is **FAIL** evidence for the tested direct child and no evidence for the nested MCP child's isolation. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52195303790.json).
- PR run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081) passed 215/216 tests with one macOS-only skip. Stable Codex `0.180.0` initialized and started an ephemeral thread before the synthetic auth file was created; a host open control passed and cleanup removed the file. The `readOnly` command still returned exit code 1, empty stdout, and 210 stderr bytes in `sandbox_setup`. App Server did not report the nested Bubblewrap MCP child connected; no MCP tool-call or child report was received. The exact launcher failure was not safely classified in this run. No provider auth, model listing, inference, HA, or household data was used. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52197334081.json).
- PR run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313) passed 216/217 tests with one macOS-only skip. The synthetic thread started, the auth-file host control passed, and the file was removed after App Server stopped. `readOnly` command/exec again exited 1 with 210 stderr bytes in `sandbox_setup`. `mcpServerStatus/list` returned a typed row with runtime status `failed`, but this probe version did not project the schema's `toolsError` or count the object-shaped tool catalog; the startup cause remains unknown. No MCP tool-call or child report was received. No provider auth, model listing, inference, HA, or household data was used. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198108313.json).
- PR run [52198666296](https://github.com/vypdev/habitat/actions/runs/52198666296) passed 216/217 tests with one macOS-only skip. The MCP status row reported `runtimeStatus: failed`, a nonempty `toolsError`, and zero tools; the safe category was `other_or_unspecified`, so no cause was identified. The `readOnly` built-in command again exited 1 with 210 stderr bytes in `sandbox_setup`. No MCP tool-call or child report occurred. No provider auth, model listing, inference, HA, or household data was used. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198666296.json).
- PR run [52199328150](https://github.com/vypdev/habitat/actions/runs/52199328150) passed 216/217 tests with one macOS-only skip. The direct `readOnly` command returned exit 1 with 210 stderr bytes and fixed markers `bubblewrap` and `namespace`. MCP status was `failed`, with zero tools; the 134-byte `toolsError` had the fixed marker `connection` and remained `other_or_unspecified`. No MCP tool-call or child report was received. No provider auth, model listing, inference, HA, or household data was used. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52199328150.json).
- PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760) passed 216/217 tests with one macOS-only skip. The outer-Bubblewrap direct launcher and the separate stable `0.180.0` App Server MCP-child probe passed selected controls; the latter connected all five synthetic tools and passed selected child and descendant checks. In the same run, the Codex built-in `readOnly` command failed with exit 1, empty stdout, 210 stderr bytes classified `namespace_setup`, and no child report; its separate MCP status was `failed` with zero tools. No auth, model listing, inference, HA, or household data was used. Runner process egress was not isolated. This does not close built-in child containment or the complete isolation gate. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).
- PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670) passed 216/217 tests with one macOS-only skip. AppArmor was enabled with unprivileged user-namespace restriction `1`; host `unshare` exited 1 while the system Bubblewrap marker probe passed. Active profiles were unreadable, so the AppArmor hypothesis remains unconfirmed. The separate custom MCP wrapper again passed selected five-tool child and descendant controls, while the Codex built-in `readOnly` command failed `namespace_setup` with no child report. No auth, model listing, inference, or HA was used. Runner process egress was not isolated. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).
- PR run [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) on head `aeaa88077e142bc130e186ad289c5933d652bd32` tested checkout `52137368ed54c60dd10976d9250e81c4f860c069` on native Linux x86_64 in runner group `vypdev`, with Python 3.11.17, Node 24.20.0, Bubblewrap 0.11.1, and stable Codex `0.180.0` from the exact committed package lock. The 217-test standard-library suite passed 216 tests with one macOS-only skip. A new no-auth `codex sandbox -- /usr/bin/true` probe failed before a child report (exit 1, stdout 0 bytes, stderr 496 bytes, safe category `namespace_setup`, markers `bubblewrap` and `namespace`); the App Server built-in `readOnly` child failed with the same category (exit 1, stdout 0, stderr 210 bytes). Its MCP status reported `failed` and zero tools. The direct system Bubblewrap marker probe and separate custom MCP child passed selected controls; host `unshare` failed, AppArmor was enabled with unprivileged user-namespace restriction `1`, and active profiles were unreadable. This is diagnostic evidence, not a confirmed AppArmor cause. No host policy changed. No provider auth, model listing, inference, HA, or household data was used; package retrieval from `registry.npmjs.org` occurred before probes and runner process egress was not isolated. Built-in child isolation remains **FAIL** and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json).
- PR run [52207754554](https://github.com/vypdev/habitat/actions/runs/52207754554) on head `eeca304f35f615de3ad09200ce2fd0d27eb91fa5` passed the 224-test standard-library suite (223 passed, one macOS-only skip) and native Linux x86_64 OpenSSH transport probe. The system Bubblewrap and custom MCP-child controls passed, but the stable Codex `0.180.0` built-in child under the outer Bubblewrap harness still failed `namespace_setup` with no child report; the required isolation gate therefore failed. No auth, model listing, inference, HA, or household data was used, and runner process egress was not isolated.
- Manual run [52208024644](https://github.com/vypdev/habitat/actions/runs/52208024644) on the same head enabled only the direct-host stable-sandbox startup input. On native Linux x86_64 with Python 3.11.17 and Node 24.20.0, exact locked stable Codex `0.180.0` ran `codex sandbox -- /usr/bin/true` with exit code 0, no stdout or stderr, no timeout, a private empty `CODEX_HOME`, and no auth file. No model catalog, turn, inference, or HA access occurred. Package retrieval was limited to the exact npm lock from `registry.npmjs.org`; runner process egress itself was not isolated. This is a **PASS** for direct startup only and does not resolve the outer-Bubblewrap built-in child failure, qualify MCP descendants, or pass the F0 isolation gate. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-host-sandbox-x64-run173.json). F0 remains **NO-GO**.
- PR run [52211693982](https://github.com/vypdev/habitat/actions/runs/52211693982) on native Linux x86_64 passed the standard-library suite and OpenSSH transport probe, installed pinned stable Codex `0.180.0`, and ran a direct-host child diagnostic. The standalone `codex sandbox -- /usr/bin/true` check passed. The App Server direct `command/exec` child exited 1 and failed isolation: host namespaces, synthetic external/Codex auth files, host marker, DNS configuration, and parent environment access remained visible. The custom Bubblewrap MCP child denied selected auth/file, PID, IPv4/IPv6, Unix-socket, and DNS controls, but its environment was not allowlisted and it returned no descendant result. No provider auth, model catalog, turn, inference, HA, or household data was used. The runner had no process-level egress isolation. This establishes a reproducible **FAIL** for direct built-in child isolation and partial synthetic MCP evidence; it does not qualify a deployment. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52211693982.json).
- The documented local suite `python3 -m unittest discover -s spikes/f0 -p 'test_*.py'` passed on macOS ARM64 / Python 3.14.6: 229 tests, 228 passed and one Linux-only kernel test skipped, in 2.960 seconds. The first sandboxed attempt could not bind loopback listeners and had one dependent HTTP failure; the authorized loopback-enabled repeat passed. No external provider, authentication, inference, HA, or household data was used.
- PR synchronize run [52213020128](https://github.com/vypdev/habitat/actions/runs/52213020128) repeated the stable `0.180.0` direct-host diagnostic on the updated PR head. The suite, native OpenSSH slice, and direct system Bubblewrap control passed; the direct App Server child again exposed synthetic host/auth files and shared host namespaces, while the Bubblewrap MCP child again denied selected controls but failed environment allowlisting and descendant reporting. Cleanup passed. No provider auth, model listing, inference, or HA occurred. This is a repeat of the same **FAIL** result, not a new qualified boundary; see the [run-specific sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52213020128.json).
- PR synchronize run [52214589289](https://github.com/vypdev/habitat/actions/runs/52214589289) passed the native x64 standard-library suite, OpenSSH transport checks, and direct Bubblewrap control. Stable Codex `0.180.0` direct sandbox startup passed. The direct App Server built-in child still read synthetic external/Codex auth files and the host marker and remained in host namespaces. The nested Bubblewrap MCP child now passed its environment allowlist (including the current-directory marker and the exact disabled-network marker) and all selected auth/file, PID, IPv4/IPv6, Unix-socket, DNS, capability, namespace, and descendant checks. No provider auth, model listing, turn, inference, HA, or household data was used; runner process egress was not isolated. This fixes the probe's narrow MCP environment/descendant failure but does not close the built-in or complete F0 isolation gate. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52214589289.json).
- Review of the exact tagged `0.180.0` protocol clarifies why `readOnly` is not a restricted auth-storage boundary: stable `command/exec` exposes `sandboxPolicy`, while restricted-read compatibility fields are rejected by the serializer and the profile selector is marked experimental. The committed stable schema has no `permissionProfile` field. See the tagged [command contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-protocol/src/protocol/v2/command_exec.rs), [sandbox contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-protocol/src/protocol/v2/permissions.rs), and local [stable schema](../spikes/f0/schemas/v2/CommandExecParams.json). This is a source-contract review, not runtime evidence; complete isolation remains **FAIL / NO-GO**.
- Native x64 PR run [52218639249](https://github.com/vypdev/habitat/actions/runs/52218639249) used stable Codex `0.180.0` from package lock SHA-256 `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`. With `experimentalApi: true`, `thread/start.permissions` selected `f0-isolation`; host IPv4, IPv6, and Unix positive controls all passed. The built-in `command/exec` child exited 1 with no stdout or child report; 186 stderr bytes were reduced to `bubblewrap_setup`. This is **FAIL** for the attempted profile path, not evidence that child access was denied. No auth, model catalog, turn, inference, HA, or external request was used; runner process egress was not isolated. The sanitized artifact is [here](../spikes/f0/artifacts/codex-stable-0.180.0-experimental-profile-x64-52218639249.json). F0 remains **NO-GO**.
- The same run observed AppArmor enabled with profiles unreadable, `apparmor_restrict_unprivileged_userns=1`, system Bubblewrap `0.11.1` available, the system Bubblewrap namespace-marker control passing, and a separate unprivileged user-namespace probe failing. These observations are consistent with a Bubblewrap prerequisite failure but do not prove causation; the tagged [Codex Linux sandbox notes](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md) describe Bubblewrap and user-namespace requirements. No host policy changed.
- The local macOS sandbox invocation of `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v` attempted 229 tests but could not bind loopback for three socket-dependent cases (two errors and one dependent HTTP failure); one Linux-only kernel test was skipped. The native x64 PR suite passed in run 52218639249. This local sandbox result does not replace runner verification.
- The no-auth/no-inference ARM64 preflight was repeated on checkout `1ec7375e6dabc976f597127f534ee5ace832960f` with `env -u HABITAT_F0_AUTH_SOURCE GOMAXPROCS=2 python3 spikes/f0/openssh_app_server_protocol_probe.py`. OrbStack's native Linux ARM64 Docker 29.8.2 and pinned Codex `0.180.0-alpha.5.1` passed 109/109 assertions; initialization took 633.224 ms, the dynamic-only thread exposed the exact five typed broker tools, no model catalog or turn was requested, and cleanup passed. Cached source images were used; no auth, package download, external provider egress, HA, or household data occurred. This preflight intentionally blocks child creation, so it does not change the App Server/all-child isolation **FAIL** or deployment **NO-GO**. See the [sanitized run artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228.json).
- Native x64 PR run [52225474793](https://github.com/vypdev/habitat/actions/runs/52225474793), job `161500967471`, used stable Codex `0.180.0` with committed package-lock SHA-256 `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299` and Bubblewrap `0.11.1`. The outer-boundary probe passed: App Server completed initialize in 93.66 ms, started an ephemeral isolated dynamic-only thread, received confirmation that `isolatedDynamicTools=true` was applied, and supplied exactly the five synthetic broker schemas. It saw only loopback, no default route, empty effective capabilities, separate host namespaces, no synthetic parent auth/file/PID/IPv4/IPv6/Unix access, no HA-token names, and zero child processes. No provider auth, model catalog, turn, inference, tool call, or HA request occurred. In the same run the Codex built-in child still failed namespace setup (210 stderr bytes in the fixed `namespace_setup` category), standalone `codex sandbox -- /usr/bin/true` failed in that contained diagnostic, and the direct-host built-in check remained failed; the aggregate workflow therefore failed as expected. Runner process egress outside Bubblewrap was not isolated. This is **PASS** for dynamic-only thread startup and **FAIL** for complete child isolation; F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-dynamic-only-x64-52225474793.json).
- PR run [52226547675](https://github.com/vypdev/habitat/actions/runs/52226547675) resolved `ubuntu.runner` from the native x64 `vypdev` job and compared the result with the runner's global IPv4 interfaces. The match passed; output retained only one resolved-address count, one interface-address count, and a boolean. Combined with the earlier read-only HA Green DNS/TCP 22/host-key check, this correlates the candidate endpoint to a current runner host without opening SSH. No address or host-key value was retained. Restart persistence, SSH login, Worker installation, pairing, and deployment remain unverified. See the [sanitized artifact](../spikes/f0/artifacts/home-assistant-ubuntu-runner-interface-correlation-20261228.json).
- PR run [52230597586](https://github.com/vypdev/habitat/actions/runs/52230597586), job `161517301020`, ran commit `6e6d3453a515c2228c7446bd0403a69a741bb314` on native Linux x86_64 with Python 3.11.17. The standard-library suite passed 237 tests with one macOS-only raster skip in 2.308 seconds. The loopback-only native OpenSSH transport probe passed all 31 checks against Ubuntu OpenSSH `1:10.2p1-2ubuntu3.8`; cleanup passed. The stable Codex `0.180.0` outer-Bubblewrap direct built-in child still failed with the sanitized `namespace_setup` category and no child report; the separate Bubblewrap MCP child connected all five synthetic tools and passed selected child/descendant controls. The aggregate job failed its required built-in check. Both HA-to-runner jobs were skipped on this PR event, so no SSH session was opened. No provider authentication, model listing, inference, HA request, or household data was used; runner process egress remained outside the probe boundary. Local `spikes.f0.test_openssh_ha_runner_server_probe` passed 5/5 focused unit tests. See the [sanitized run artifact](../spikes/f0/artifacts/f0-pr-52230597586.json). This run proves native x64 suite and selected transport/MCP slices only; built-in isolation remains **FAIL**, HAOS worker transport remains **BLOCKED**, and F0 remains **NO-GO**.
- The two earlier ARM64 authenticated-turn artifacts retain their semantic results while replacing the local RFC1918 CONNECT-proxy endpoint with `local-proxy:3128`; each file records this redaction explicitly.
- Upstream Codex issue [#71275](https://github.com/openai/codex/issues/71275) reports stable `0.180.0` and Bubblewrap failing during UID-map setup on one Linux x64 host with a UID above `INT_MAX`. The `vypdev` run records only the sanitized `namespace_setup` category and did not record runner UID or `uid_map`; this is a possible diagnostic lead, not a confirmed cause. The related nested-Bubblewrap/AppArmor case in [#48681](https://github.com/openai/codex/issues/48681) also does not identify this runner's cause. Do not change host policy. F0 remains **NO-GO**.
- The PR workflow now projects only runner ID classes relative to `INT32_MAX` and the shapes of `/proc/self/uid_map` and `gid_map` to test that lead on its next native x64 run. No raw IDs or map rows are logged. This diagnostic source change is not yet runner-verified.
- PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086), job `161527666272`, verified the new redacted diagnostic on native Linux x86_64: UID/EUID/GID/EGID were all `int32_or_below`, and both readable ID maps had shape `identity_full_32bit`. It ran 237 standard-library tests (236 passed, one macOS-only skip; 2.303 seconds) and all 31 loopback OpenSSH checks. Stable `0.180.0`'s direct-host built-in child again failed before a child report (`other_or_unspecified`) while its standalone sandbox startup passed and the App Server remained in host namespaces. Under outer Bubblewrap, the built-in failed before a child report with `namespace_setup`. The custom Bubblewrap MCP child connected the five synthetic tools and passed selected child/descendant controls. Both manual HA-to-runner jobs were skipped. No auth, model listing, inference, HA request, or household data was used; runner process egress was not isolated and cleanup passed. The high-UID report in upstream issue #71275 does not match these runner ID classes, but the nested namespace cause remains unconfirmed. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52233882086.json). Built-in isolation is **FAIL** and F0 remains **NO-GO**.
- Native OrbStack Linux ARM64 run `codex-stable-0.180.0-builtin-child-arm64` used Docker Engine 29.8.2, Compose 5.5.0, Node 24.20.0, Bubblewrap 0.12.0, and the exact stable `0.180.0` candidate lock (SHA-256 `fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`). Stable package install and App Server `initialize` passed; initialization took 60.406 ms after a 4,399.421 ms install. `codex sandbox -- /usr/bin/true` failed with safe `namespace_setup`; the built-in `command/exec` returned no child report and the MCP status was `failed`. Reachable synthetic file, auth-marker, PID, IPv4, IPv6, and Unix-socket controls passed in the parent container. The probe used a synthetic `ACCESS_TOKEN` marker only, made no provider authentication, model-list, inference, HA, or household-data request, and allowed three CONNECTs only to `registry.npmjs.org:443` with zero denied. The runtime was non-privileged, read-only, cap-drop ALL, UID 1002, without Docker socket, on an internal network; cleanup left zero project containers and networks. This is **FAIL** for stable built-in isolation and does not qualify the Worker. Reproduce from the repository root with the three commands in the artifact's `commands` field. See [the sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-builtin-child-arm64.json) and [the focused probe tests](../spikes/f0/test_codex_stable_builtin_arm64_probe.py).

- PR run [52238443220](https://github.com/vypdev/habitat/actions/runs/52238443220), job `161542144389`, tested native Linux x86_64 with Python 3.11.17. The standard-library suite passed 239 tests with one macOS-only skip (240 total, 2.286 seconds); all 31 loopback OpenSSH checks passed with OpenSSH `10.2p1`. Stable Codex `0.180.0` was installed from the committed candidate lock. Its direct-host built-in `command/exec` produced no child report and failed with `probe_exception`, although standalone `codex sandbox -- /usr/bin/true` passed. Under outer Bubblewrap `0.11.1`, the dynamic-only thread initialized in 96.76 ms with exactly the five synthetic broker schemas and passed its selected namespace and parent-access checks; no tool child was started. The built-in child then failed with `namespace_setup` (210 stderr bytes in the fixed category) and no child report. A separate custom Bubblewrap MCP child connected all five synthetic tools and passed its selected child and descendant controls. The `pull_request:synchronize` event ran because the PR still contains code paths that match the workflow filter, even though this commit only updated documentation. The required built-in gate failed; both HA-to-runner SSH jobs were skipped. No provider auth, model listing, inference, HA, or household data was used. Runner process egress was not isolated; temporary runtime and synthetic state cleanup passed. This is **PASS** for the test suite, OpenSSH slice, dynamic-only startup, and selected custom MCP controls; **FAIL** for complete built-in isolation and **NO-GO** for F0. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52238443220.json).
- Manual run [52239982739](https://github.com/vypdev/habitat/actions/runs/52239982739) passed 239/240 native x64 synthetic tests (one macOS-only skip) in 2.588 seconds. The HA Green-to-runner job then failed in `Install exact stable App Server runtime`: `env` could not find `npm` and exited 127. The stable runtime install did not complete, the temporary sshd was never started, and no SSH session or forced App Server RPC occurred. Cleanup passed. HA Terminal confirmed that both one-use Ed25519 key files were removed. No provider authentication, model listing, inference, HA API access, or household data occurred. The PR-only workflow now sets up and verifies Node 24.20.0 before npm installation. This first attempt is **BLOCKED** for the HAOS external-worker transport check, not a transport result; the later authorized dispatch is recorded below. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228.json).
- PR run [52241284230](https://github.com/vypdev/habitat/actions/runs/52241284230), job `161551114538`, passed 239/240 synthetic tests with one macOS-only skip and all 31 native x64 OpenSSH transport checks. It verified Node 24.20.0, npm 11.19.0, and a successful locked stable `0.180.0` runtime install in the synthetic diagnostics job. The separate HA-to-runner job was skipped, so this confirms runner toolchain availability but does not exercise its new setup step or open SSH. Stable built-in isolation still failed: direct `command/exec` returned no child report (`probe_exception` / `message_absent_or_nonstring`), and the outer-Bubblewrap built-in child failed before a report (`bubblewrap_setup`). Dynamic-only startup and selected custom MCP child/descendant controls passed. No provider auth, model selection, inference, HA API access, or household data occurred; runner process egress was not isolated. F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52241284230.json).
- After the one-shot HA attempt, the temporary forced-command launcher added an atomic claim marker before Bubblewrap starts, so only the first invocation can start App Server. `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=spikes/f0 python3 -m unittest -v test_openssh_ha_runner_server_probe` passed 7/7 focused tests on macOS ARM64/Python 3.14.6, including an eight-process concurrent test with exactly one successful claim and seven rejections. This is unit evidence only; sshd/HA integration was not rerun and HAOS transport remains **BLOCKED** pending an authorized dispatch.
- PR run [52243320823](https://github.com/vypdev/habitat/actions/runs/52243320823), job `161557606006`, tested head `7730499ad0dd3f8d26473a7ebbe394f8b121abbe` on native Linux x86_64/Python 3.11.17. The suite passed 241/242 tests with one macOS-only skip in 3.121 seconds, including the concurrent one-shot claim test; exactly one of eight invocations could start the forced command. All 31 local OpenSSH transport checks passed with OpenSSH 10.2p1. Stable Codex `0.180.0` still failed direct built-in child reporting (`probe_exception`) and outer-Bubblewrap built-in setup (`bubblewrap_setup`). Dynamic-only startup and selected custom MCP child/descendant controls passed. Same-run diagnostics recorded AppArmor enabled, `apparmor_restrict_unprivileged_userns=1`, an unsuccessful unprivileged user-namespace probe, and a passing system Bubblewrap marker control; AppArmor profiles were unreadable. This matches the shape of the nested-Bubblewrap/AppArmor report in [upstream issue #48681](https://github.com/openai/codex/issues/48681), but does not confirm that cause for this runner. No host policy changed. HA-to-runner jobs were skipped. No auth, model, inference, HA API, or household data was used; runner process egress was not isolated. F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52243320823.json).
- Manual run [52244929689](https://github.com/vypdev/habitat/actions/runs/52244929689), head `c07e44286f888e6566322ce0da8e49de300f9861`, passed 241/242 synthetic tests on native Linux x86_64/Python 3.11.17 (one macOS-only skip; 2.492 seconds). The HA job installed Node 24.20.0, npm 11.19.0, and locked Codex `0.180.0`, then reported its port-2222 listener ready. HA Terminal could not connect to `ubuntu.runner:2222`; `ssh-keyscan` returned no host key, so no host pin, SSH authentication, or App Server RPC occurred. The workflow was canceled at 5m08s; runner runtime/npm cleanup passed. HA confirmed that the one-use key files were absent and port 2222 closed after cancellation. No provider auth, model listing, inference, HA API, or household data was used. This is **BLOCKED** for the HAOS external-worker channel and leaves F0 **NO-GO**; the cause of the closed TCP path remains unresolved. See the [sanitized artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-02.json).
- Manual run [52251112170](https://github.com/vypdev/habitat/actions/runs/52251112170), head `c2bd3ea95a0a20bef27866cc095aec7372334167`, passed 241/242 native Linux x86_64/Python 3.11.17 synthetic tests (one macOS-only skip; 2.607 seconds). Node 24.20.0, npm 11.19.0, and locked Codex `0.180.0` installed successfully. The worker endpoint failed its port-2222 bind preflight with `temporary_ssh_port_unavailable`, before sshd started; no HA connection, host-key scan, SSH authentication, or App Server RPC occurred. Runner runtime/npm cleanup passed. HA Terminal confirmed the one-use key pair was removed, no host pin existed, and port 2222 was closed. No provider auth, model listing, inference, HA API, or household data was used. HAOS external-worker transport remains **BLOCKED**; F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-03.json).
- Manual run [52258431457](https://github.com/vypdev/habitat/actions/runs/52258431457), head `ada7bb434d2418cf992c9eb7f4e41b5b13c9139c`, passed 247/248 native Linux x86_64/Python 3.11.17 tests (one macOS-only skip; 2.372 seconds). Node 24.20.0, npm 11.19.0, and the locked stable Codex `0.180.0` installed successfully. The temporary server then failed its local port-2222 bind preflight with `temporary_ssh_port_in_use`; `sshd` never started, and no host-key scan, SSH authentication, or App Server RPC occurred. Runner runtime/npm cleanup passed. HA Terminal removed the one-use Ed25519 key pair and confirmed that port 2222 was closed. No provider auth, model listing, inference, HA API, or household data was used. HAOS external-worker transport remains **BLOCKED**; F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-04.json).
- Manual run [52268906659](https://github.com/vypdev/habitat/actions/runs/52268906659), head `791d936d40017100a3455cdebb42192558515cce`, passed 251/252 native Linux x86_64/Python 3.11.17 synthetic tests (one macOS-only skip; 2.683 seconds) and installed the locked stable Codex `0.180.0`. Under the maintainer's one-shot approval, HA Terminal generated a one-use Ed25519 key and supplied only its public half to the workflow. The runner again failed the local port-2222 preflight with `temporary_ssh_port_in_use`; `sshd` never started. No host-key scan, SSH client, SSH session, or App Server RPC occurred. Runner runtime/npm cleanup passed. HA Terminal removed both key files and confirmed port 2222 closed with no SSH process present. No provider auth, model listing, inference, HA API, or household data was used. This is **BLOCKED** for the HAOS external-worker transport, not evidence for or against OpenSSH; F0 remains **NO-GO**. See the [sanitized attempt record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-05.json).
- Manual run [52270556359](https://github.com/vypdev/habitat/actions/runs/52270556359), head `6b0a6fedda78b08ab051134816a0cf43d81cac60`, enabled only the local bind-and-close preflight. The native x64 suite passed 251/252 tests (one macOS-only skip); port 2222 was in use and port 2223 was bindable on the runner instance used. Neither port was listened on, both HA-related jobs were skipped, and no SSH connection or HA request occurred. This does not establish availability across the runner group or HA reachability. F0 remains **NO-GO**. See the [sanitized preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228-manual-02.json).
- PR run [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849), job `161572196005`, tested commit `508ad4040775e7b7910603b7a1a77a0391097550` on native Linux x86_64/Python 3.11.17. The suite passed 241/242 tests with one macOS-only skip; all 31 local OpenSSH transport checks passed. Stable Codex `0.180.0` again passed dynamic-only startup and the separate custom Bubblewrap MCP child checks, but the built-in child failed before a report with `namespace_setup`; same-run AppArmor/user-namespace diagnostics repeated. HA-to-runner jobs were skipped. The no-auth run made no model, inference, or HA request; runner process egress was not isolated. Cleanup passed. F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52247920849.json).
- PR run [52252966217](https://github.com/vypdev/habitat/actions/runs/52252966217), head `f60871310fc51b4e8a8e1780d541be2de14136f7`, ran on native Linux x86_64/Python 3.11.17. The suite passed 247/248 tests with one macOS-only skip in 2.323 seconds, and all 31 local OpenSSH checks passed with OpenSSH `10.2p1`. The bind-only diagnostic found port 2222 in use and port 2223 locally bindable; both sockets closed without listening and no remote connection was attempted. This later snapshot does not establish the exact errno from manual run 52251112170 or HA reachability. The overall PR job still failed its required stable Codex built-in isolation gate. See the [sanitized port preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228.json). F0 remains **NO-GO**.
- PR run [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849), job `161572196005`, tested commit `508ad4040775e7b7910603b7a1a77a0391097550` on native Linux x86_64/Python 3.11.17. The suite passed 241/242 tests with one macOS-only skip; all 31 local OpenSSH transport checks passed. Stable Codex `0.180.0` again passed dynamic-only startup and the separate custom Bubblewrap MCP child checks, but the built-in child failed before a report with `namespace_setup`; same-run AppArmor/user-namespace diagnostics repeated. HA-to-runner jobs were skipped. The no-auth run made no model, inference, or HA request; runner process egress was not isolated. Cleanup passed. F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52247920849.json).
- PR run [52252966217](https://github.com/vypdev/habitat/actions/runs/52252966217), head `f60871310fc51b4e8a8e1780d541be2de14136f7`, ran on native Linux x86_64/Python 3.11.17. The suite passed 247/248 tests with one macOS-only skip in 2.323 seconds, and all 31 local OpenSSH checks passed with OpenSSH `10.2p1`. The bind-only diagnostic found port 2222 in use and port 2223 locally bindable; both sockets closed without listening and no remote connection was attempted. This later snapshot does not establish the exact errno from manual run 52251112170 or HA reachability. The overall PR job still failed its required stable Codex built-in isolation gate. See the [sanitized port preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228.json). F0 remains **NO-GO**.

- PR run [52255471365](https://github.com/vypdev/habitat/actions/runs/52255471365) on head `a82380e279214de09478aee7e70c58f24faa1140` was triggered by the then-present `pull_request:synchronize` event, not by a `push` event. On native x86_64/Python 3.11.17, 247/248 suite tests passed (one macOS-only skip; 2.312 seconds), and all 31 local OpenSSH checks passed. Stable Codex `0.180.0` direct built-in isolation failed (`probe_exception`); the experimental named profile failed `bubblewrap_setup`; dynamic-only startup passed; the built-in child under outer Bubblewrap failed `namespace_setup`; and a separate custom Bubblewrap MCP child connected the five synthetic tools and passed selected child/descendant controls. The aggregate job failed the built-in gate. HA jobs were skipped. No auth, model listing, inference, HA API, or household data was used; runner process egress was not isolated and cleanup passed. The workflow has since removed `synchronize` to prevent automatic runner use on subsequent commits to an open PR. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52255471365.json). F0 remains **NO-GO**.
- The x64 stable-runtime diagnostics were also compared across four distinct runner names: [52238443220](https://github.com/vypdev/habitat/actions/runs/52238443220) on `ubuntu-runner-1`, [52241284230](https://github.com/vypdev/habitat/actions/runs/52241284230) on `ubuntu-runner-2`, [52243320823](https://github.com/vypdev/habitat/actions/runs/52243320823) on `ubuntu-runner-3`, and [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849) on `ubuntu-runner-4`. Every run recorded AppArmor enabled, `apparmor_restrict_unprivileged_userns=1`, unreadable profiles, an unprivileged user-namespace probe exit of 1, and a passing host Bubblewrap marker control. Every run also reproduced the stable built-in child `namespace_setup` failure under outer Bubblewrap while dynamic-only thread startup and selected custom MCP child checks passed. This covers four observed instances, not proof that they exhaust the group, and does not prove AppArmor is the direct cause. See the [sanitized runner comparison](../spikes/f0/artifacts/f0-vypdev-x64-runner-namespace-pool-20261228.json).

- A disposable OrbStack Ubuntu 24.04.5 ARM64 VM installed stable Codex `0.180.0` without lifecycle scripts. Initialize-only App Server stdio startup passed. One direct `command/exec` child with `sandboxPolicy: readOnly` started without inference; its `kill -0` probe for the parent PID and connection to a reachable-before-confinement synthetic loopback listener were denied. The child did read a synthetic `auth.json` outside its workspace and inherited a synthetic `OPENAI_API_KEY` environment marker. The selected process-signal and network checks are **PASS**; credential isolation is **FAIL**. This is not a complete built-in/MCP child matrix, standalone Compose qualification, or HAOS qualification. No provider auth, model listing, inference, HA request, or household data was used. See the [sanitized VM artifact](../spikes/f0/artifacts/codex-stable-0.180.0-orbstack-vm-arm64-20261228.json). F0 remains **NO-GO**.

- The local Darwin ARM64 standard-library suite on base commit `c15aa65d61c995a7d6a3e9a8674ca5b43cf03efe` plus the listed test-harness changes passed 249/250 tests in 3.061 seconds with Python 3.14.6 on macOS 27.2.1. The single skip requires Linux kernel enforcement. The first sandboxed run denied loopback binds; the passing rerun permitted only synthetic local listeners and made no external requests. This confirms the current unit suite on Darwin ARM64, not runtime isolation or deployment qualification. See the [sanitized result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228.json).

- The local OrbStack ARM64 standard-library suite passed 249/250 tests in 2.209 seconds with Python 3.14.11 and Docker Engine 29.8.2. It used the existing image digest `sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d`, a read-only full-repository mount and root filesystem, dropped capabilities, and `network=none`. The single skip requires macOS `sips`. A first attempt exposed an incomplete container mount and a `noexec` test assumption; both were corrected before this passing run. This confirms the synthetic suite on Linux ARM64, not the App Server isolation or standalone deployment gates. See the [sanitized result](../spikes/f0/artifacts/f0-unit-suite-arm64-20261228.json).

- Manual workflow dispatch [52262172299](https://github.com/vypdev/habitat/actions/runs/52262172299), run 219, passed the synthetic suite on native Linux x86_64 with Python 3.11.17 at base commit `c15aa65d61c995a7d6a3e9a8674ca5b43cf03efe`: 248/249 tests passed, with only the macOS `sips` raster test skipped, in 2.311 seconds. All optional Codex, HA SSH, auth, and inference probes were false; both HA jobs were skipped. See the [sanitized result](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52262172299.json).

- Manual workflow dispatch [52262847522](https://github.com/vypdev/habitat/actions/runs/52262847522), run 220, passed the suite on native Linux x86_64 with Python 3.11.17 at exact head `050378674d02600b14758c95dabc92415c866286`: 249/250 tests passed, with only macOS `sips` raster rendering skipped, in 2.299 seconds. All optional Codex, HA SSH, auth, and inference probes were false; both HA jobs were skipped. See the [sanitized result](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52262847522.json).

- Upstream source review on 2026-12-28 confirmed the exact stable `rust-v0.180.0` Linux sandbox contract: Bubblewrap provides filesystem and namespace isolation, seccomp filters system calls, and legacy Landlock cannot isolate App Server Unix sockets. Direct comparison of [`bwrap.rs` at `rust-v0.180.0`](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/src/bwrap.rs) with [`bwrap.rs` at `rust-v0.181.0-alpha.33`](https://github.com/openai/codex/blob/rust-v0.181.0-alpha.33/codex-rs/linux-sandbox/src/bwrap.rs) confirms the latter contains upstream [`0eeaeab`](https://github.com/openai/codex/commit/0eeaeabf4ced1aa1cc7c82bb8c6176ea6311c671): `mask_denial` adds ownership, parent-access, and mount-uniqueness checks before skipping a mask for a missing `deny_read` path. The stable tag lacks those checks. This is a plausible link to `namespace_setup`, not a confirmed cause. An earlier alpha attempt did not reach App Server startup; later successful bounded alpha startup runs are recorded below. The stable project pin remains `0.180.0`. F0 remains **NO-GO**.

- The exact checked-in no-auth probe was rerun on the disposable OrbStack Ubuntu 24.04.5 ARM64 VM with stable Codex `0.180.0`, Node `24.20.0`, and Bubblewrap `0.9.0`. The configured default permission profile `f0-isolation` extended `:read-only` and denied the whole synthetic `CODEX_HOME`; the App Server used only `CODEX_HOME`, `HOME`, `LANG`, and `PATH`. No experimental initialize capability, thread profile selector, or command sandbox override was sent. The direct `command/exec` child exited 0, could not read the synthetic auth file, and did not receive a synthetic provider-key environment variable. This is a targeted **PASS** for one direct child and does not erase the earlier explicit `sandboxPolicy: readOnly` auth leak. MCP descendants, complete built-in isolation, network/DNS/IPv6, guard restart, authenticated turn, native x64, standalone Compose, and HAOS remain unresolved. See the [sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-arm64-20261228.json) and [reproducer](../spikes/f0/codex_stable_default_profile_auth_probe.py). R-SEC-02 remains **FAIL**, HAOS R-SEC-03 remains **BLOCKED**, and F0 remains **NO-GO**.

Repeat the probe from the repository root on the same VM with the existing locked runtime:

```sh
orbctl run -m habitat-f0-worker-arm64 \
  env PATH=/tmp/node-v24.20.0-linux-arm64/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  HABITAT_F0_CODEX=/tmp/codex-f0/node_modules/.bin/codex \
  python3 - < spikes/f0/codex_stable_default_profile_auth_probe.py
```

- Manual workflow dispatch [52286683945](https://github.com/vypdev/habitat/actions/runs/52286683945), head `d5fb80d4227bee94bf3f0d0c0e22e30bfe1107a7`, ran the same exact script on native Linux x86_64/Python `3.11.17` with locked Codex `0.180.0`, Node `24.20.0`, and Bubblewrap `0.11.1`. It passed the default-profile direct-child check: active profile `f0-isolation`, command exit 0, synthetic auth unreadable, provider-key marker absent. The 252-test suite had zero failures/errors and one macOS-only skip. The runner process had no egress guard; provider auth, model catalog, inference, and HA access were false, and HA jobs were skipped. See the [sanitized x64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-x64-52286683945.json). This does not qualify the full child matrix or a deployment; R-SEC-02 remains **FAIL** and F0 remains **NO-GO**.

The checked-in no-auth child matrix passed on the disposable OrbStack Ubuntu 24.04.5 ARM64 VM with stable Codex `0.180.0`, Node `24.20.0`, and Bubblewrap `0.9.0` from probe source commit `1628b3c391d2cb0690249b99bc451527e36cd37c`. Stable App Server initialized and started an ephemeral thread; its default `f0-isolation` profile denied a synthetic auth file under `CODEX_HOME`. The `command/exec` child and one synthetic MCP child each spawned a descendant, and all selected auth, environment-name, filesystem, PID, namespace, IPv4/IPv6 loopback, Unix socket, capability, DNS-file, and Docker-socket checks passed. MCP reported `connected` with one synthetic tool. The immediate parent procfs environment was readable, but the inspected names were allowlisted and excluded `ACCESS_TOKEN` and checked HA-token names; no environment values were retained. Initialize round trip was 53.071 ms. No account auth, model catalog, model turn, inference, HA request, or external network request occurred. The outer Bubblewrap namespace is a test harness boundary, not the product network guard. This is a targeted **PASS** only; earlier auth exposure with explicit `sandboxPolicy: readOnly` remains **FAIL**, and R-SEC-02 and F0 remain **FAIL / NO-GO**. See the [sanitized matrix artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-arm64-20261228.json).

On macOS 27.2.1 / ARM64 with Python `3.14.6`, the complete standard-library suite passed 258 tests, skipped one Linux-only kernel test, and had no failures in 3.117 seconds. Loopback-only synthetic listeners were permitted; no external traffic was used. See the [sanitized suite result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-efd91ba.json).

The one-shot HA Green-to-runner SSH job [52290478649](https://github.com/vypdev/habitat/actions/runs/52290478649) reached its fail-closed port preflight and found runner port `2222` in use. It did not start sshd, scan/pin a host key, authenticate, open an SSH session, or launch App Server. HA Terminal confirmed the one-use key files were absent and `ubuntu.runner:2222` was closed afterward. No HA API or entity data was read. HAOS transport remains **BLOCKED**; the approved one-shot attempt is consumed.

The first native x64 matrix dispatch [52292278289](https://github.com/vypdev/habitat/actions/runs/52292278289) stopped before Codex installation because the synthetic suite's child Python process lacked the `LD_LIBRARY_PATH` required by `setup-python`; 257 tests passed, one failed, and one was skipped. The harness now preserves only `LD_LIBRARY_PATH` or `DYLD_LIBRARY_PATH` when present. The second x64 attempt [52292744026](https://github.com/vypdev/habitat/actions/runs/52292744026) passed the 259-test suite with one macOS-only skip, then failed at `thread/start` before it could launch `command/exec` or the synthetic MCP child. The third and final attempt [52293348565](https://github.com/vypdev/habitat/actions/runs/52293348565) repeated the same failure with safe typed diagnostics: App Server returned RPC `-32603 / namespace_setup`; no thread result, thread ID, or active permission profile appeared, and no command/MCP child was launched. The 259-test suite again passed with one macOS-only skip. No provider auth, model catalog, inference, or HA access occurred. This is native x64 **FAIL** evidence for the tested sandbox startup path, not child-isolation evidence. See the [sanitized x64 diagnostic artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-x64-52293348565.json). The third dispatch consumed the agreed attempt limit; no further x64 dispatch was made.

A separate synthetic container diagnostic on OrbStack ARM64 used Docker `29.8.2`, the recorded F0 image digest, and Bubblewrap `0.12.0` with `--network=none`, read-only root, dropped capabilities, and `no-new-privileges`. Docker's default seccomp profile denied `unshare(CLONE_NEWUSER)`. Temporary diagnostic profiles enabled a minimal Bubblewrap run without proc, but the proc mount failed; the same proc-mount denial persisted when seccomp or AppArmor was individually unconfined. This does not identify the cause and is not a qualifying Worker container. OrbStack later reported `Stopped`; an attempt to start the existing VM timed out, so no additional probe ran. Do not use either temporary profile as product policy. R-SEC-02 remains **FAIL**, standalone Compose remains unqualified, and F0 remains **NO-GO**. See the [sanitized container diagnostic](../spikes/f0/artifacts/bwrap-container-seccomp-diagnostic-arm64-20261228.json).

Upstream procfs restrictions and Bubblewrap issue #738 remain plausible explanations for the separate OrbStack proc-mount denial. They do not explain the shared x64 result: the latest matrix also failed user namespace alone without proc, and the sanitized mount summary found none of the seven checked proc overmounts. The x64 failure therefore occurs at or before a step shared by the namespace variants; its exact operation and errno remain unknown. Do not use `unmask=ALL`, bind the outer `/proc` into the Worker, or relax runner/container policy. A dedicated Linux VM remains the in-scope standalone fallback if the restrictive nested-container path cannot satisfy the kernel checks. See the [kernel procfs mount restrictions](https://www.kernel.org/doc/html/latest/filesystems/proc.html#mount-restrictions), [Bubblewrap issue #738](https://github.com/containers/bubblewrap/issues/738), and the [latest x64 matrix](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

OrbStack recovery follow-up: the existing 2.2.5 app failed signature verification and Launch Services rejected it. Installing the official Homebrew cask replaced the app with 2.3.2, but signature verification still failed and Launch Services still returned `kLSNoExecutableErr`. A later bounded `orbctl start` preflight again failed: the sandboxed call aborted in `spawn-daemon` with `operation not permitted`; one elevated call timed out after 30 seconds without readiness output, and a follow-up `orbctl status` remained `Stopped`. No container diagnostic resumed. A system Calculator signature check also returned `CSSMERR_TP_NOT_TRUSTED`, so the host signing failure is inconclusive rather than an OrbStack-specific root cause. No VM or Docker data deletion command was issued. See the [sanitized host recovery artifact](../spikes/f0/artifacts/orbstack-host-recovery-diagnostic-20261228.json).

Manual run [52305523546](https://github.com/vypdev/habitat/actions/runs/52305523546), head `8267af6b1e3fb4ff6c1aa4b52d927fb80cb2d54b`, passed the native Linux x86_64/Python 3.11 synthetic suite: 259 tests, 258 passed and one macOS-only skip, in 2.617 seconds. Node `24.20.0`, npm `11.19.0`, and locked Codex `0.180.0` installed. The approved one-shot HA SSH job failed closed at its port-2222 bind preflight with `temporary_ssh_port_in_use`; `sshd` never started. HA did not scan a host key, invoke SSH, or send an App Server RPC. Runner runtime/npm cleanup passed, and HA Terminal confirmed removal of the one-use key pair. No provider auth, model listing, inference, HA API, or household data was used. R-SEC-03 remains **BLOCKED** for HAOS and F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-07.json).

Manual run [52323225106](https://github.com/vypdev/habitat/actions/runs/52323225106), head `ff523c761a2e17936f56fa4369206cfc85a63800`, passed 269/270 synthetic tests on native Linux x86_64/Python 3.11 with one macOS-only skip. The locked Codex `0.180.0` runtime installed, then the single authorized SSH attempt failed at the port-2222 bind preflight with `temporary_ssh_port_in_use`. The listener did not start, and HA did not scan or pin a host key, authenticate, invoke SSH, or send an App Server RPC. Runner runtime/npm cleanup and HA Terminal private/public key cleanup passed; the post-cleanup port check was closed. No retry or port change followed. R-SEC-03 remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-08.json).

Manual run [52332556081](https://github.com/vypdev/habitat/actions/runs/52332556081), head `3bbce4001d3c8f6b69f7a9134e5ecf5ac8a9f9fa`, passed the synthetic suite on native Linux x86_64. The approved one-shot HA SSH job remained queued and was cancelled before a runner was assigned or any job step started. HA Terminal confirmed removal of the one-use key files and that port `2222` was closed. No endpoint, SSH session, or App Server RPC occurred; the license, nested Bubblewrap, and host-identity jobs were skipped. No provider auth, model listing, inference, HA API, or household data was used. This attempt does not qualify or disprove OpenSSH. The one-shot approval is consumed; no retry or alternate port was attempted. R-SEC-03 remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-09.json).

Manual run [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658), head `0659b0028ffa9b185b52bec926db1a2b0203e6f4`, passed 270/271 native Linux x86_64 synthetic tests (one macOS-only skip; Python 3.11.17; 2.680 seconds) and installed the exact locked stable Codex `0.180.0` runtime. The one-shot HA SSH job failed closed at the runner's local port-2222 bind preflight with `temporary_ssh_port_in_use`; `sshd` did not start. HA did not connect to the occupied port or send an App Server RPC. Runner runtime/npm cleanup passed, and HA Terminal confirmed that the one-use private and public key files were removed. The workflow log echoed the ephemeral public key, but not its private half. No provider auth, model listing, inference, HA API, or household data was used. This does not qualify or disprove OpenSSH. The one-shot attempt is consumed; no retry, alternate port, or probe of the occupying service was attempted. R-SEC-03 remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

Manual inventory dispatch [52309947557](https://github.com/vypdev/habitat/actions/runs/52309947557) on native Linux x86_64 passed the 262-test synthetic suite (261 passed; one macOS-only skip) and installed the exact stable Codex `0.180.0` candidate from the committed lock with Node `24.20.0`, npm `11.19.0`, and `npm ci --ignore-scripts`. Only `registry.npmjs.org` package tarballs were fetched. The lock contains seven platform records and installed exactly the wrapper plus `@openai/codex-linux-x64@0.180.0-linux-x64`; both package manifests declare Apache-2.0. All 38 hashes in the x64 bundle source manifest matched, and the bundled voice `NOTICE.md` plus seven license files were hashed. No provider auth, model listing, inference, HA access, or household data was used. The output is an exact package and notice metadata snapshot, not a legal review or redistribution approval; image base packages and notice obligations remain open. The workflow cleaned the temporary package and npm state. See the [sanitized x64 license inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52309947557.json) and [inventory script](../spikes/f0/runtime_license_snapshot.py).

A read-only check of the user-identified Home Assistant Green instance's About page confirmed Home Assistant OS, Core `2026.12.3`, Supervisor `2026.12.4`, OS `18.4`, and Frontend `20261125.7`. It read no entities, device state, credentials, or configuration and made no changes. This identifies the HAOS target and version only; it does not qualify an external Agent Worker or SSH channel. R-SEC-03 remains **BLOCKED** for HAOS. See the [sanitized system-info artifact](../spikes/f0/artifacts/ha-green-readonly-system-info-20261228.json).

On 2026-12-28, a fresh local no-auth/no-inference ARM64 preflight at commit `4b4a90ad236d9be3c1bfb2a51d458e15fc5dfe78` passed 109/109 checks on OrbStack Linux/ARM64, Docker `29.8.2`, and Codex CLI `0.180.0-alpha.5.1`. The exact five typed broker tools were registered on a dynamic-only thread; SSH initialization and clean close, pairing/key rotation, guard failure/restart, and synthetic Core/HA/LAN and SSRF controls passed. Initialization took 481.871 ms. No auth, model listing, turn, HA access, household data, provider egress, or package download occurred; cleanup removed all temporary containers, networks, image, and keys. This preflight intentionally denies child creation and does not qualify built-in/MCP child isolation, provider egress, or deployment. See the [run-specific sanitized artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228T144207Z.json).

A diagnostic refinement now projects Bubblewrap stderr into fixed signatures (`user_namespace_permission_denied`, UID/GID map errors, namespace-limit errors, proc-mount failure, or `other_or_unspecified`) without retaining text or paths. Ten focused tests passed. The full local standard-library suite passed 271/272 tests on macOS 27.2.1 / ARM64 / Python 3.14.6 in 2.996 seconds; one Linux-only kernel-enforcement test was skipped. The new signature parser has not yet run on native x64, so the latest runner evidence remains [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312): direct and outer Bubblewrap passed, while every nested variant failed with `namespace_setup` and no errno. A public Codex report describes a similar outer-success/inner-failure under Ubuntu's `unpriv_bwrap` profile, but that is evidence from another host and does not prove the `vypdev` cause ([issue #48681](https://github.com/openai/codex/issues/48681)). R-SEC-02 remains **FAIL** and F0 **NO-GO**. See the [sanitized local suite artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-272.json).

The latest one-shot HA Green-to-runner SSH dispatch [52350162521](https://github.com/vypdev/habitat/actions/runs/52350162521) remained queued for 7 minutes 55 seconds and was cancelled before a `vypdev` runner was assigned or any step started. The temporary listener never opened, HA did not scan a host key or attempt SSH, and no App Server RPC occurred. HA Terminal confirmed the one-use private key was removed. This attempt neither qualifies nor disproves OpenSSH. R-SEC-03 remains **BLOCKED** for HAOS and F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-11.json).

The local synthetic suite passed 276 tests on macOS 27.2.1 / ARM64 / Python 3.14.6 in 3.236 seconds (275 passed, one platform-specific skip). The 42 focused App Server and package-inventory tests passed after adding configurable runtime pins for the alpha startup probe; `0.180.0` remains the default stable pin. See the [local suite artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-alpha-probe-prep.json).

The first authorized alpha workflow dispatch [52353831501](https://github.com/vypdev/habitat/actions/runs/52353831501) passed the native Linux x86_64 synthetic suite but stopped before package resolution because npm used the same file for user and global config. The workflow was corrected to use distinct empty npm config files. The one-shot alpha approval was then consumed by the follow-up below.

Manual dispatch [52355596846](https://github.com/vypdev/habitat/actions/runs/52355596846), run 241 at head `ec48869db6778339170d9381bb6a67ba05c27895`, passed 275 of 276 native Linux x86_64/Python 3.11.17 synthetic tests in 2.350 seconds (one macOS-only skip). Node `24.20.0`, npm `11.19.0`, Bubblewrap `0.11.1`, and exact Codex `0.181.0-alpha.33` installed; the seven-package lock resolved only to `registry.npmjs.org`, lifecycle scripts were disabled, and the package/license inventory completed. The isolated probe failed before App Server execution with `sandbox_boundary_check_failed`: the only false check was `only_allowlisted_environment_present`, because `HABITAT_F0_EXPECTED_CODEX_VERSION` was set by the launcher but omitted from the test harness's own allowlist. Other reported synthetic boundary checks passed; Bubblewrap stderr was empty. No RPC, provider authentication, model catalog, turn, tool call, or HA access occurred. Cleanup passed. Runner process egress was not isolated. The run provides **FAIL** evidence for the tested harness path and no alpha runtime compatibility result. The harness allowlist and regression test are corrected in source; the focused module passed 38/38 and the full local suite passed 275/276 with one macOS-only skip. Another alpha dispatch requires separate approval. Stable `0.180.0` remains pinned. See the [sanitized x64 artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52355596846.json) and [local suite result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-alpha-allowlist-fix.json).

The earlier artifact [52353831501](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52353831501.json) records the package-resolution failure separately and remains unchanged.

A fresh local no-auth/no-inference ARM64 preflight at commit `e13483c725effa2b59f640ead65286e0c066d01a` passed all 109 checks on OrbStack's Docker `29.8.2` Linux/ARM64 daemon with cached Codex CLI `0.180.0-alpha.5.1`; initialization took 500.216 ms. It registered the five typed broker tools on a dynamic-only thread and passed the synthetic OpenSSH pairing and host-key rotation, guard fail-closed/restart, Core/HA/LAN reachability controls, DNS/SSRF denials, and Landlock/seccomp/process-boundary checks. The runtime also reported `bubblewrap_not_on_path`; child creation is denied by this slice, so it does not qualify built-in or MCP descendants, resolve the nested Bubblewrap issue, or prove provider-auth storage isolation. No provider auth, model catalog, turn, HA, household data, external egress, or package download was used. All temporary containers, networks, image, and synthetic keys were removed. This is a **PASS** for the selected local ARM64 transport and guard slice only; native x64 App Server startup remains **FAIL**, HAOS and standalone deployment remain **BLOCKED/FAIL**, and F0 remains **NO-GO**. The command was `env -u HABITAT_F0_AUTH_SOURCE python3 spikes/f0/openssh_app_server_protocol_probe.py` with no authenticated-turn argument. See the [run-specific sanitized artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228-e13483c.json).

The documented standard-library suite also passed on this commit: macOS `27.2.1`, native ARM64, Python `3.14.6`; 275 passed, one Linux-only kernel test skipped, zero failures, in 2.969 seconds. Its first sandboxed invocation could not bind loopback before test assertions; the same documented command passed when run with the local loopback permission required by the suite. No external network, provider auth, model listing, inference, HA, or household data was used. See the [sanitized local suite artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-e13483c.json).

Manual suite-only dispatch [52588835941](https://github.com/vypdev/habitat/actions/runs/52588835941), run 242 at commit `18a112bd02885fc6988e9d8b452525d083aa7f5f`, passed 275 of 276 native Linux x86_64/Python `3.11.17` synthetic tests in 2.421 seconds (one macOS raster skip). The read-only host preflight saw Bubblewrap `0.11.1`, Landlock ABI 8, AppArmor enabled with unprivileged user namespaces restricted, and a passing host Bubblewrap marker control; host policy was not changed. Every optional runtime, alpha, license, and HA input was false, so this is not a Codex child or transport qualification. The restriction is consistent with but does not prove the cause of the existing `namespace_setup` failures. No provider auth, model catalog, inference, HA request, or household data was used. See the [sanitized x64 suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52588835941.json). R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**.

Manual alpha dispatch [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626), run 243 at commit `18a112bd02885fc6988e9d8b452525d083aa7f5f`, passed the 276-test native Linux x86_64/Python `3.11.17` synthetic suite (275 passed, one macOS raster skip; 2.920 seconds) and the one approved `@openai/codex@0.181.0-alpha.33` protocol probe. Node `24.20.0`, npm `11.19.0`, Bubblewrap `0.11.1`, the exact seven-record npm package graph, and its package/notice inventory were recorded; lifecycle scripts were disabled and package retrieval was restricted to `registry.npmjs.org`. The probe sent only `initialize`, `initialized`, and `thread/start`, started an ephemeral dynamic-only thread, confirmed the exact five synthetic broker schemas, and completed its initialize round trip in 138.868 ms. Selected checks passed for the outer user, mount, PID, IPC, network, and UTS namespaces; synthetic auth-file denial and cleanup; an allowlisted App Server environment without HA-token names; no Docker socket; and absent IPv4/IPv6 external routes. A synthetic token marker was used for boundary checks, not provider authentication. No model catalog, turn, tool call, or HA access occurred; no tool child process ran. Runner process egress was not isolated. This is a **PASS** for this bounded alpha startup path only; it neither explains stable `0.180.0`'s `namespace_setup` failure nor qualifies all built-ins/MCP children or either deployment. The one-shot alpha approval is consumed and the stable pin is unchanged. R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized run artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52591229626.json).

The first 2026-12-29 no-auth diagnostic on the disposable OrbStack Ubuntu `24.04.5` ARM64 VM installed the exact locked stable Codex `0.180.0` candidate using Node `24.20.0` and npm `11.19.0` with lifecycle scripts disabled. The checked-in `--default-profile-child` probe ran against Bubblewrap `0.9.0` and failed before an App Server JSON report or any child checks: Bubblewrap exited `1`, emitted 98 stderr bytes categorized `executable_missing`, and raw stderr was discarded. All seven synthetic host positive controls were reachable. The exact missing executable and cause remain unknown; see the later follow-up below. No provider auth, model catalog, turn, tool call, or HA access occurred. Temporary probe state was cleaned up. Standalone Compose remains **unqualified**, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized initial result](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-20261229-orbstack.json).

On 2026-12-29, the complete synthetic standard-library suite passed in the existing native OrbStack Ubuntu `24.04.5` ARM64 VM: 276 tests, 275 passed, one macOS-only raster skip, in 2.060 seconds with Python `3.12.3`. This included the synthetic MCP HTTP loopback test that could not become ready in the local macOS run. A minimal Bubblewrap command also executed Python successfully, but that control does not explain the earlier full default-profile probe failure; the raw stderr was discarded and the exact cause remains unknown. The suite used synthetic fixtures and no provider auth, model catalog, inference, HA access, or household data. Its temporary VM copy was removed. It does not qualify Codex child isolation or standalone Compose; R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized suite artifact](../spikes/f0/artifacts/f0-unit-suite-orbstack-arm64-20261229.json).

A later one-shot no-auth follow-up on that native ARM64 VM passed stable Codex `0.180.0` under the default `f0-isolation` profile. The exact Node `24.20.0` tarball passed its official SHA-256 check; npm `11.19.0` installed the locked wrapper and ARM64 package with lifecycle scripts disabled. The probe passed all 61 outer checks, 25 built-in child checks and 24 built-in grandchild checks, plus 25 MCP child and 24 MCP grandchild checks. `initialize`, `initialized`, `thread/start`, `command/exec`, MCP status, and one direct synthetic MCP tool call completed; no model catalog or turn was requested. A synthetic auth marker was supplied only to verify that child processes could not inherit it. No provider authentication, HA access, or household data was used. The runtime temp directory and package cache were removed. This pass makes the earlier ARM64 `executable_missing` result non-reproducible, but does not explain that first failure. It is selected child evidence only: the model-originated five-tool turn, every built-in/MCP path, parent process egress, product Core/Worker integration, and both deployments remain unqualified. A second run was not performed because the automatic approval review rejected repetition under the consumed one-shot authorization. R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized follow-up artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-followup-20261229.json).

Manual no-auth run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on commit `835e25759a917788a56189ea303b30e1946ff391` passed the native Linux x86_64 synthetic suite: 282 tests, 281 passed and one macOS-only skip, in 2.434 seconds on Python `3.11.17`. Bubblewrap `0.11.1` passed the direct and outer-boundary checks. Host `unshare --user --map-root-user /usr/bin/true` and the same command inside the outer boundary both exited 1 with `EPERM`; the host and inner snapshots reported `apparmor_restrict_unprivileged_userns=1` and `unprivileged_userns_clone=1`. All seven nested Bubblewrap variants, including user namespace alone without proc, failed with the fixed `namespace_setup` / `user_namespace_permission_denied` projection. The outer child had empty effective capabilities and the bounded mount summary showed no checked proc overmounts. The runner did not run Codex, provider authentication, model listing, inference, HA, or external requests; it changed no host policy, retained no raw stdout/stderr, and had no process egress guard. The observations support a nested user-namespace restriction on this sampled runner but do not prove that AppArmor or either sysctl caused Codex `0.180.0`'s failure. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual no-auth run [52610702774](https://github.com/vypdev/habitat/actions/runs/52610702774) on commit `20df0b2648a3d596ffdde95393d445d55980212a` passed the native Linux x86_64 synthetic suite. Its selected bind-only preflight found `ubuntu.runner:2222` in use and `ubuntu.runner:2223` bindable. The probe only called `bind` and `close`; it started no listener and made no remote connection. The HA SSH job was skipped. No Codex, provider auth, model listing, inference, HA API, or household data was used. This observation applies to one runner only and does not establish HA reachability. The one-shot OpenSSH probe is now configured for fixed port `2223`, with focused tests passing locally; the endpoint has not been dispatched. HAOS transport remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized port preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-x64-52610702774.json).

After the fixed-port update, manual no-auth run [52611970853](https://github.com/vypdev/habitat/actions/runs/52611970853) on commit `7db3f849f9a687e3b4fafd61bb4ca0ab66e3f68d` passed the standard-library suite on native Linux x86_64; the synthetic test job took 13 seconds. All inputs were false. The HA SSH job and other optional probes were skipped, so no endpoint started. No provider auth, model catalog, inference, HA API, or household data was used. This confirms the code/test change in the synthetic suite, not HA connectivity or deployment isolation. R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized run summary](../spikes/f0/artifacts/f0-synthetic-validation-x64-52611970853.json).

On the local macOS ARM64 host, the focused Bubblewrap diagnostic module passed 14/14 tests, and the focused OpenSSH/port-preflight modules passed 14/14 after the port update. The full 282-test suite had one Linux-only skip, two restricted-proxy errors because the workspace sandbox denied loopback binds, and a failure in `test_bearer_auth_initialize_and_exact_tool_catalog`; one bounded loopback-only rerun observed the child server still running without its port file after five seconds. The failure cause remains unknown. Native x64 workflow run [52610702774](https://github.com/vypdev/habitat/actions/runs/52610702774) passed its synthetic suite.

Manual native x64 run [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760), run 247 at commit `dd881232478dc31e70ef15e625994d5434e02dd7`, passed the standard-library suite: 282 tests, 281 passed and one macOS raster skip, in 2.717 seconds on Python `3.11.17`. The separately approved `run_codex_alpha_x64_thread_start_probe=true` job installed exact Codex `0.181.0-alpha.33` and its Linux x64 package from `registry.npmjs.org` with lifecycle scripts disabled; Node `24.20.0`, npm `11.19.0`, Bubblewrap `0.11.1`, and a seven-record package graph were captured. The probe sent only `initialize`, `initialized`, and `thread/start`, started an ephemeral dynamic-only thread, confirmed the five synthetic broker schemas, and passed all 41 projected checks; initialize took 113.945 ms. A synthetic provider-token environment marker was supplied to the App Server for boundary checks, but no provider authentication occurred. No model catalog, turn, tool child, HA request, or household data was used. Runner process egress was not isolated. The HA SSH, namespace diagnostic, identity, and stable license jobs were skipped; cleanup passed. This is a **PASS** for the selected alpha startup slice and synthetic suite only. It does not resolve stable `0.180.0`'s `namespace_setup` failure, qualify all built-ins/MCP children, or qualify either deployment. Stable `0.180.0` remains pinned; R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. This additional one-shot alpha approval is consumed. See the [sanitized run artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json).

### Stable x64 namespace failure: upstream source comparison

A direct comparison of the official Codex `rust-v0.180.0` and `rust-v0.181.0-alpha.33` Linux sandbox sources found commit [`0eeaeab`](https://github.com/openai/codex/commit/0eeaeabf4ced1aa1cc7c82bb8c6176ea6311c671) only in the alpha tag. The commit changes `mask_denial` for some missing `deny_read` paths: it can omit a Bubblewrap mask only when the missing name is confirmed absent without following symlinks, its parent is a pinned mount owned by another user, the kernel denies write and execute there, and mount/ancestor checks pass. The upstream commit says mask creation can prevent Bubblewrap startup when the caller cannot create the mount point. Its README also warns that a later host-created path may be visible to the running command and children if host permissions allow. Stable x64 `thread/start` failed with `namespace_setup` in [run 52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325); alpha x64 `thread/start` passed in [runs 52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626), [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760), and [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430). Stable run 52325691325 and alpha runs 52591229626 and 52660866430 recorded `ubuntu-runner-3`; alpha run 52613192760 recorded `ubuntu-runner-2`. This is a plausible explanation, not a confirmed cause: no host fingerprint or matched environment snapshot was captured, and no probe isolated the changed code path. A read-only review of the stable job log (112,111 characters) found three `namespace_setup` mentions but no `deny_read`, errno, `ENOENT`, `EPERM`, or JSON path field. The checked stderr lines had none of the common absolute-path prefixes `/tmp`, `/proc`, `/run`, `/home`, `/root`, `/usr`, or `/var`; this bounded review did not recover the exact failing path or errno. The review retained only counts and booleans, not log text. The stable pin remains `0.180.0`, native x64 child isolation remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized source comparison](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json). Official version checks as of 2026-12-29 show npm tags `latest=0.180.0` and `alpha=0.181.0-alpha.34` ([version list](https://www.npmjs.com/package/%40openai/codex?activeTab=versions)). The official `bwrap.rs` at [`rust-v0.181.0-alpha.33`](https://github.com/openai/codex/blob/rust-v0.181.0-alpha.33/codex-rs/linux-sandbox/src/bwrap.rs) and [`rust-v0.181.0-alpha.34`](https://github.com/openai/codex/blob/rust-v0.181.0-alpha.34/codex-rs/linux-sandbox/src/bwrap.rs) has the same Git blob SHA, distinct from `rust-v0.180.0`; this confirms that the alpha source change persists but does not qualify the `.34` runtime. No `.34` runtime probe was run and the stable pin remains `0.180.0`.

A read-only review of the authenticated Home Assistant UI on 2026-12-30 confirmed Home Assistant Green running Home Assistant OS `18.4`, Core `2026.12.3`, Supervisor `2026.12.4`, and Frontend `20261125.7`; the Updates page offered Core `2026.12.4`. CPU architecture was not shown in these pages; the separate 2026-12-28 read-only `ha info` record establishes `aarch64`. No settings were changed, software installed, system restarted, or entity/service action taken; no household details were retained. No HA API request or Worker connection occurred, so this updates target inventory only. HAOS plus external Worker remains **BLOCKED**. See the [new sanitized UI observation](../spikes/f0/artifacts/home-assistant-about-readonly-20261230.json), [read-only HA runtime record](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json), and [prior inventory](../spikes/f0/artifacts/home-assistant-green-inventory-20261229.json).

### Locked stable ARM64 image smoke (2026-12-29)

The local OrbStack ARM64 stable-runtime recipe pins the Node `24.20.0` Alpine base by digest, stable Codex `0.180.0`, the npm lock, and all 45 installed Alpine package versions. The [build script](../spikes/f0/build_codex_stable_arm64.sh) ran two `--no-cache` builds against the same OrbStack daemon and current Alpine/npm registries; both produced local image config digest `sha256:21b27f3a34530b3c0ed9b1f87054e90af76918d1bbc729675c6589e1f7270e05`. The [image lock](../spikes/f0/codex-runtime/stable-candidate/image-lock-arm64.json) records the inputs.

That image passed 286 standard-library tests (285 passed, one macOS raster test skipped) in 2.163 seconds, then passed stable `0.180.0` App Server stdio `initialize` and `initialized` in 96.102 ms with clean stdin-EOF exit. The runtime environment contained only `CODEX_HOME`, `HOME`, `LANG`, `PATH`, and `TMPDIR`; no auth file or HA-token name was present. The test container had `network=none`, a read-only root and source mount, all capabilities dropped, UID 1000, and no Docker socket or host ports. Build downloads were limited to the exact npm lock from `registry.npmjs.org` and the Alpine package versions in the lock. The startup probe did not start a thread, select/list a model, start a turn, or call a tool.

This **PASS** is limited to repeatable local image construction, the synthetic suite, and initialize-only protocol startup. It supplies no child isolation, provider egress, turn execution, Core/Worker integration, AMD64, HAOS, or standalone Compose qualification. Stable native x64 still fails the built-in child at `namespace_setup`; the earlier ARM64 explicit `readOnly` auth/environment leak remains a failure for that path. R-SEC-02 remains **FAIL**, HAOS is **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-image-arm64-20261229.json).

### Stable Codex OpenSSH prototype follow-up (2026-12-29)

After the stable image lock smoke, the synthetic OpenSSH prototype was retargeted to the stable `0.180.0` ARM64 image. Its first run timed out at initialize because the sandbox launcher still pointed at the older nested npm package path. The stable image installs the platform alias as a sibling package; the launcher now prefers that locked path and retains a fallback for the older nested layout. The rerun passed all 109 projected checks and cleanup.

The passing slice used OpenSSH `10.3p1`, key-only auth, a forced launcher, no remote root, PTY, agent/TCP/X11 forwarding, or tunnel. It checked synthetic key and host-pin rotation, one-home single-use pairing, revocation and active-channel closure, and a synthetic durable-grant cancellation barrier. Its separate network guard installed IPv4/IPv6 default-DROP policy before Worker creation and after guard restart; positive controls reached synthetic Core, HA, LAN, and internal DNS, while Worker peer, DNS-resolved synthetic HA, and link-local metadata probes were blocked. The Worker had no `NET_ADMIN`, Docker socket, host ports, or privileged mode. The App Server process reported Landlock ABI 11 and seccomp, denied a synthetic auth marker and process creation, rejected built-in `command/exec`, then started a dynamic-only ephemeral thread with the five synthetic broker schemas. Initialize took 238.492 ms.

No provider auth, model catalog, inference, model-originated tool callback, actual Home Assistant endpoint, or household data was used; provider egress was not tested. The pairing registry, Core dispatcher, grant store, and job ledger were test-only, and the process sandbox deliberately denies child creation, so MCP-child coverage is absent. This is a **PASS** for the selected synthetic transport, guard, and protocol slice only. It does not qualify product Core integration, full child isolation, external Worker persistence, HAOS, AMD64, or standalone Compose. R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/openssh-stable-runtime-protocol-arm64-20261229.json).

### Alpha x64 thread/start comparison (2026-12-29)

The one approved manual dispatch [52639393189](https://github.com/vypdev/habitat/actions/runs/52639393189), run 250 on commit `ec462156b80b209ff5da429f76cea1fc7d85d7fc`, passed the native Linux x86_64 synthetic suite: 286 tests, 285 passed and one macOS-only skip, in 2.404 seconds. The exact Codex `0.181.0-alpha.33` npm graph was installed with lifecycle scripts disabled from `registry.npmjs.org`; Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1` were used. Its seven-record package lock has SHA-256 `7558194486902c2c4983030ed680a2d956b983dc16f1ea93b07d44bea6a7ac28`; the inventory verified all 38 bundled source-manifest hashes and found a notice plus seven bundled license files. This is inventory evidence, not a license or redistribution approval.

The probe completed `initialize`, `initialized`, and ephemeral `thread/start` in 99.835 ms, confirmed the exact five synthetic broker schemas, and passed all 41 selected checks under outer Bubblewrap. It used no provider authentication, model catalog, turn, tool call, HA request, or household data. A synthetic token environment marker and synthetic auth file were used only as boundary controls. The process namespace had no external IPv4 or IPv6 route; general runner process egress was not isolated during package retrieval. Cleanup passed and the HA, identity, nested-namespace, and stable-license jobs were skipped. This is a bounded **PASS** for the alpha startup slice only; it does not confirm the cause of stable `0.180.0`'s `namespace_setup` failure, qualify all built-ins or descendants, or qualify standalone Compose or HAOS. Stable `0.180.0` remains pinned; R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52639393189.json).

### Native x64 synthetic suite follow-up (2026-12-30)

Manual dispatch [52644993168](https://github.com/vypdev/habitat/actions/runs/52644993168) on head `172cc9eae6ff11d814c4b245f3c68371770e98b6` passed 286 standard-library tests on `ubuntu-runner-3` in the `vypdev` group (Linux x86_64, Python `3.11.17`): 285 passed and one macOS-only raster test was skipped, in 2.383 seconds. The sampled host reported Bubblewrap `0.11.1`, Landlock ABI 8, AppArmor enabled with unprivileged user namespace restriction `1`, and a failed standalone unprivileged user-namespace probe. The alpha child and startup jobs, HA SSH/identity jobs, and Codex license inventory were all skipped. No provider auth, model catalog, inference, HA API, SSH session, or household data was used; runner process egress was not isolated. This is **PASS** for the synthetic suite only and adds no child-isolation or deployment evidence. R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized run artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52644993168.json).

### HA Green to temporary OpenSSH listener reachability follow-up (2026-12-30)

The one authorized manual run [52646163859](https://github.com/vypdev/habitat/actions/runs/52646163859) passed the native x64 synthetic suite (286 tests: 285 passed, one macOS-only skip; Python `3.11.17`; 2.382 seconds). Its HA job started the temporary listener on `ubuntu.runner:2223` with a 360-second deadline. HA Terminal later returned the fixed label `HOST_KEY_SCAN_FAILED` after that window expired. The precise cause is unknown. No SSH session opened, App Server process started, or RPC was sent. The listener stopped and the temporary runner runtime was removed; HA private/public key, known-hosts, and probe-output files were confirmed absent. No provider auth, model catalog, inference, HA API, or household data was used. Runner process egress was not isolated.

This is **BLOCKED** reachability evidence, not a pass or a protocol failure. The one-shot attempt is consumed, so it must not be retried without new run-specific approval. It does not qualify the HAOS external Worker. R-SEC-02 remains **FAIL**, HAOS transport remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-01.json).


### Darwin ARM64 synthetic suite follow-up (2026-12-30)

The focused OpenSSH protocol module passed 20/20 tests first. The documented full suite command on Darwin ARM64 / Python `3.14.6` then ran 286 tests: 284 passed, one macOS raster test was skipped, and the synthetic HTTP subprocess test failed after its 5-second readiness deadline. Re-running that single test reproduced the timeout. A sanitized child-stage diagnostic showed module import completed, but server construction did not finish and no port file appeared; the child remained alive with zero stderr bytes and was terminated. Temporary state was removed. The exact cause is unknown. This does not replace the recent native x64 pass or the earlier Linux ARM64 container pass, and it adds no deployment qualification. See the [sanitized local run record](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261230.json).

A later native macOS rerun of the documented suite passed 286 of 287 tests in 2.913 seconds; the only skip was Linux-only kernel enforcement. The earlier failed artifact remains unchanged. This rerun used the synthetic loopback controls and no provider auth, inference, HA, household data, Docker daemon, or OrbStack VM. It is not Linux ARM64 or Compose qualification. See the [sanitized follow-up](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-loopback-followup-20261230.json).

### OrbStack ARM64 test-host availability (2026-12-30)

A current attempt to re-open the local ARM64 test environment found `orbctl status` remained `Stopped`; the named `habitat-f0-worker-arm64` start request did not change that status. The app bundle present before repair failed strict code-signature verification. The authorized `brew reinstall --cask orbstack` fetched the official cask and began uninstalling the old bundle, but stopped while trying to remove the stale `/usr/local/bin/docker` symlink because administrator authentication requires an interactive terminal. The old bundle is in Homebrew Caskroom, the cask still reports installed, and the app is absent from `/Applications`. No VM started, no Docker data was deleted, no credentials were entered, and no ARM64 test ran. This is an environment **BLOCKED** result, not a Habitat isolation result; an administrator must complete the cask reinstall before local ARM64 container validation can resume. See the [sanitized availability artifact](../spikes/f0/artifacts/orbstack-arm64-availability-20261230.json).

### Alpha thread startup on native Linux x64 (2026-12-30)

Manual run [52652794526](https://github.com/vypdev/habitat/actions/runs/52652794526) on commit `741e3eadba701f57609351b19335bd14a5cf1cdc` passed the native Linux x86_64 suite: 286 tests, 285 passed and one macOS-only skip, in 2.634 seconds on Python `3.11.17`. The one approved job installed exact Codex `0.181.0-alpha.33` from `registry.npmjs.org` with lifecycle scripts disabled, recorded the seven-record npm graph (`package-lock` SHA-256 `7558194486902c2c4983030ed680a2d956b983dc16f1ea93b07d44bea6a7ac28`) and 38/38 bundle-manifest hashes, then passed all 41 selected outer-Bubblewrap checks. On Node `24.20.0` and Bubblewrap `0.11.1`, App Server sent only `initialize`, `initialized`, and ephemeral `thread/start`; the initialize round trip took 162.212 ms. It confirmed the five synthetic broker schemas and started an isolated dynamic-only thread. A synthetic token environment marker and synthetic auth file were boundary fixtures; no provider authentication, model catalog, turn, tool child, HA, or household data was used. The job and temporary npm/runtime cleanup passed. Runner process egress was not isolated during npm retrieval, and no legal redistribution review was performed. The alpha child-containment, HA SSH, HA identity, nested-Bubblewrap diagnostic, and stable-license jobs were skipped. This narrows the startup observation to one native x64 runner; it does not establish a stable-runtime fix, all-child isolation, provider egress control, or deployment qualification. Keep stable `0.180.0` pinned, R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. The one-run alpha authorization is consumed. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52652794526.json).

Manual run [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838) on head `0e1254b3aa2ea28c4cea1df83b6fff5757dbdfb1` passed the 286-test native Linux x86_64 synthetic suite (285 passed; one macOS-only skip; 2.634 seconds). The selected native Darwin ARM64 job then stopped in its Docker preflight: `docker: command not found`. The host OS/architecture checks passed, but the Docker server platform was not observed; image build, Compose, proxy, and App Server startup did not run. No provider auth, model listing, inference, Home Assistant, or household data was used. The workflow cleanup step ran; no probe-created image, Compose resources, or private Docker client config existed. This is **BLOCKED** environment evidence, not a runtime isolation result. Standalone ARM64 Compose remains unqualified, R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized run artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).

Manual run [52678646826](https://github.com/vypdev/habitat/actions/runs/52678646826) on commit `06ae97f50160f126c6d9f663f75d706338db3c87` confirmed the native macOS ARM64 host, then stopped because no Docker CLI was executable in the inherited `PATH` or `~/.orbstack/bin`. It did not check the Docker server or Compose plugin and skipped image build and Codex startup. No provider auth, model listing, inference, HA API, or household data was used; cleanup passed. The job output projected only `docker_cli=missing`. A following workflow change adds the Docker Desktop `~/.docker/bin` user path to the no-install preflight; this is not yet verified. The run is **BLOCKED** environment evidence. Standalone Compose remains unqualified, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52678646826.json).

Manual run [52679639301](https://github.com/vypdev/habitat/actions/runs/52679639301) on commit `797fba8ad685a46c3984f471aa0a00d0f06c7e5e` confirmed native macOS ARM64 and then found no executable Docker CLI in inherited `PATH`, `~/.orbstack/bin`, or `~/.docker/bin`. It stopped before Docker server or Compose discovery, image build, and App Server startup; cleanup passed. No provider auth, model listing, inference, HA API, or household data was used. This confirms the runner has no CLI in the three checked locations; it does not establish whether an Engine is installed elsewhere or running. The no-install preflight remains **BLOCKED**. Standalone Compose is unqualified, R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52679639301.json).

### HA Green read-only runner connectivity (2026-12-30)

From the authenticated Home Assistant Green Terminal & SSH add-on, the read-only command `getent ahosts ubuntu.runner` resolved the runner alias to a private IPv4 address. A three-second TCP connect to port 22 succeeded; a three-second TCP connect to port 2223 timed out. No SSH authentication or session was attempted, and no Home Assistant API, entity, or service was accessed. The literal address was omitted from the sanitized record.

This verifies current DNS/TCP reachability only. It does not identify the endpoint as a particular runner, repeat the earlier host-key comparison, explain the expired one-shot `HOST_KEY_SCAN_FAILED` result, or qualify an external Worker. The temporary port-2223 listener from that one-shot was no longer present. HAOS transport remains **BLOCKED**, R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized connectivity artifact](../spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230.json).

A later read-only check on 2026-12-30 confirmed that `ubuntu.runner` still resolved and TCP/22 accepted a connection. An Ed25519 key scan returned the same fingerprint as the prior Home Assistant observation, which had matched a runner-local host key in workflow run [52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222). This check did not compare the endpoint with the current runner instance, verify host-key persistence across runner restart, inspect the daemon's authorized-keys path, authenticate, or open an SSH session. No Home Assistant API, entity, or service was accessed. The raw fingerprint and resolved address were not recorded. This is endpoint continuity evidence only; HAOS transport remains **BLOCKED**. See the [sanitized result](../spikes/f0/artifacts/home-assistant-worker-hostkey-continuity-20261230.json).

### Darwin ARM64 HTTP child startup follow-up (2026-12-30)

The focused HTTP broker test first reproduced a child startup failure. A bounded marker probe showed that the child imported the server module and entered `HTTPServer.server_bind`, then stopped before the constructor returned; the parent process could bind loopback. With only `socket.getfqdn` stubbed to return `localhost`, the same synthetic child completed construction and exited. This supports an implicit reverse-name lookup in `HTTPServer.server_bind` as the local Darwin stall.

The synthetic `Server` now calls `TCPServer.server_bind` and records its literal bound address, so startup does not perform reverse DNS. A regression test patches `socket.getfqdn` to raise and confirms listener construction succeeds. The two focused tests passed, then the documented full suite passed 287 tests: 286 passed, one Linux-only kernel test skipped, zero failures, in 2.934 seconds on Darwin 27.3.1 / ARM64 / Python 3.14.6. The test process had loopback access; external egress isolation was not enforced. This fixes the local synthetic suite path only. It does not qualify Worker child isolation, product network guard, OrbStack Compose, HAOS, or either deployment. F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-http-reverse-dns-fix-20261230.json).

Native Linux x64 manual run [52659643443](https://github.com/vypdev/habitat/actions/runs/52659643443) on commit `668dbff62182b13d3f8c563336ac92c7c83b1bce` passed the same 287-test standard-library suite: 286 passed, one Linux-only kernel test skipped, zero failures, in 2.894 seconds on Python `3.11.17`. The workflow executed only its synthetic suite and DNS/local-port preflight; all optional Codex, HA, license, and ARM64 Compose jobs were skipped. No provider authentication, model catalog, inference, HA API, SSH session, or temporary listener was used. Runner process egress was not isolated. This confirms the code change on native x64 only and leaves F0 **NO-GO**. See the [sanitized x64 run artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52659643443.json).

### Alpha thread startup on native Linux x64 (2026-12-30)

The one authorized manual run [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430), run 256 on commit `f745d373b73470b2bac3b3c8230b7668a10e9c82`, passed the native Linux x86_64 synthetic suite: 287 tests, 286 passed and one macOS-only raster skip, in 2.566 seconds on Python `3.11.17`. It ran on `ubuntu-runner-3` in runner group `vypdev`. The exact Codex `0.181.0-alpha.33` npm graph was installed with lifecycle scripts disabled from `registry.npmjs.org`; Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1` were used. Its seven-record package lock has SHA-256 `7558194486902c2c4983030ed680a2d956b983dc16f1ea93b07d44bea6a7ac28`; the inventory verified all 38 bundled source-manifest hashes and found a notice plus seven bundled license files. This is inventory evidence, not legal or redistribution approval.

The probe completed `initialize`, `initialized`, and ephemeral `thread/start` in 135.354 ms, confirmed the exact five synthetic broker schemas, and passed all 41 selected outer-Bubblewrap checks. A synthetic token environment marker and synthetic auth file were used only as boundary controls; no provider authentication, model catalog, turn, tool call, HA request, or household data was used. No tool child process ran. Cleanup passed, and the alpha child-containment, HA SSH, HA identity, namespace diagnostic, and stable-license jobs were skipped. Runner process egress was not isolated during package retrieval. This is a bounded **PASS** for this alpha startup slice only; it does not confirm the cause of stable `0.180.0`'s `namespace_setup` failure, qualify all built-ins or descendants, or qualify standalone Compose or HAOS. Stable `0.180.0` remains pinned; R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. The one-run alpha authorization is consumed. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52660866430.json).

### Nested Bubblewrap namespace follow-up (2026-12-30)

Manual workflow run [52662807771](https://github.com/vypdev/habitat/actions/runs/52662807771) on head 193d9bac429b79216241c37559847b5386620cb3 passed the 287-test native Linux x86_64 synthetic suite: 286 passed, one macOS-only raster test skipped, Python 3.11.17, in 2.373 seconds. Only the synthetic suite and nested namespace diagnostic ran; Codex, alpha child, HA SSH/identity, and stable license jobs were skipped.

Bubblewrap 0.11.1 passed the direct and outer namespace/marker controls. Host and in-outer unprivileged user-namespace probes returned EPERM; all seven nested Bubblewrap variants returned the sanitized namespace_setup / user_namespace_permission_denied result, including user-only without proc. The outer child had empty effective capabilities. Host and inner snapshots reported apparmor_restrict_unprivileged_userns=1; the inner process used the unpriv_bwrap profile category. This is consistent with a user-namespace restriction on the sampled runner, but does not prove that AppArmor or a sysctl caused stable Codex 0.180.0's failure. No Codex or external network request ran, no host policy changed, and raw stdout/stderr were not retained; general runner process egress was not isolated. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52662807771.json).

### Focused lifecycle and pairing suite rerun (2026-12-30)

On Darwin 27.3.0 ARM64 / Python 3.14.6, the focused synthetic ledger and pairing modules passed 22/22 tests in 0.327 seconds. Coverage included three total attempts, cancellation and revocation barriers, restart reconciliation, uncertain-effect recovery, synthetic SQLite backup/restore without auth material, one-home single-use pairing, key rotation CAS, session closure, and storage-failure behavior. Command: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_job_lifecycle.py test_worker_pairing.py` from `spikes/f0/`. This is in-memory/SQLite unit evidence only; streamed cancellation, actual Core/Worker recovery, product backup packaging, and deployment restore remain unqualified.

### Stable runtime lock and license metadata reconciliation (2026-12-30)

An offline check matched the stable ARM64 candidate APK list to the existing
installed-package metadata snapshot: all 45 exact `name=version` entries
matched, and all 45 snapshot records contain a raw license field. The pinned
Node Alpine base-image digest also matches. The stable npm lock SHA-256
`fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299` matches
the native x64 stable Codex inventory. That inventory records 38/38 bundled
source-manifest hashes and the voice notice plus seven bundled license-file
hashes. See the [sanitized reconciliation
artifact](../spikes/f0/artifacts/stable-runtime-license-reconciliation-20261230.json).

This is **PASS** for offline metadata consistency only. The ARM64 license
snapshot came from a prior image tag; this check did not rebuild or inspect the
candidate image config, and the Dockerfile/Alpine repository inputs are not
proven reproducible. The x64 npm snapshot installed 2 of 7 lock records, so
the remaining platform aliases were not inspected as installed content. Raw
license expressions, bundled notices, dependency choice, and redistribution
still need maintainer review. No runtime, external request, provider auth,
inference, or HA access occurred. No F0 deployment or child-isolation gate
changes status.

### Manual native x64 synthetic suite (2026-12-30)

Manual run [52667559053](https://github.com/vypdev/habitat/actions/runs/52667559053)
on commit `1a728ce723b2d8a8495d3984f98f765cd01269e6` passed the standard-library
suite on native Linux x86_64 / Python `3.11.17`: 287 tests, 286 passed and one
macOS-only raster test skipped, in 2.761 seconds. The read-only Bubblewrap/user
namespace inventory step completed; the DNS/port preflight, OpenSSH runtime
probe, Codex installation and all Codex/HA/alpha child probes were skipped.
No provider auth, model listing, inference, HA request, or SSH session
occurred. This is **PASS** for the synthetic suite only, not for runtime child
isolation or a deployment. F0 remains **NO-GO** and the Agent Worker stays
disabled. See the [sanitized run artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52667559053.json).

### Read-only HA Green Supervisor status follow-up (2026-12-30)

The existing read-only UI record identifies Home Assistant Green, HAOS `18.4`,
Supervisor `2026.12.4`, installed Core `2026.12.3`, and latest Core `2026.12.4`.
This session ran the read-only `ha supervisor info` command and confirmed
Supervisor architecture `aarch64`, `healthy=true`, `supported=true`, and
`update_available=false`. No update, restart, configuration change,
entity/device state read, service call, SSH login, or Worker RPC occurred.
See the [existing UI inventory](../spikes/f0/artifacts/home-assistant-about-readonly-20261230.json)
and [sanitized Supervisor follow-up](../spikes/f0/artifacts/home-assistant-supervisor-readonly-20261230.json).
This verifies the real HAOS target metadata only. It does not qualify external
Worker reachability/session lifecycle, network or child isolation, or the
deployment; HAOS remains **BLOCKED** for F0 and the Agent Worker stays disabled.

### Approved native x64 alpha startup follow-up (2026-12-30)

Manual run [52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955)
on commit `4751e66439b665ddfe43f069e4549fa81abd6f56` passed the 287-test
native Linux x86_64 synthetic suite (286 passed, one macOS-only skip; Python
`3.11.17`; 2.810 seconds) and the single authorized Codex
`0.181.0-alpha.33` startup probe. The probe ran on `ubuntu-runner-2` with Node
`24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved the exact alpha
package from `registry.npmjs.org` with lifecycle scripts disabled and recorded
the 7-record npm lock, 38/38 verified bundled source-manifest hashes, and
seven notice/license files; legal review was not performed. The runtime sent
only `initialize`, `initialized`, and ephemeral `thread/start`, confirmed the
five synthetic broker schemas, and passed all 41 selected outer-Bubblewrap
checks. No provider auth, model catalog, turn, tool child, or HA access
occurred. Runner process egress was not isolated during package retrieval.
All other optional jobs were skipped. This is bounded alpha startup evidence;
it does not establish that the stable `0.180.0` built-in `namespace_setup`
failure is fixed, qualify every child, or qualify either deployment. Stable
`0.180.0` remains pinned, native x64 child isolation remains **FAIL**, HAOS
remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json).

### HA Green to temporary OpenSSH listener attempt (2026-12-30)

Manual run [52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429)
on commit `6754b2b9c905a2571f3a28c0299ebe6b91b9508e` passed the native Linux
x86_64 synthetic suite: 287 tests, 286 passed, one macOS-only skip, in 2.621
seconds on Python `3.11.17`. The approved job installed locked stable Codex
`0.180.0` with Node `24.20.0`, then announced its temporary listener on
`ubuntu.runner:2223` with a 360-second deadline. From the authenticated HA Green
Terminal, DNS resolution succeeded, but `ssh-keyscan` returned zero host keys
and a bounded TCP check could not reach port 2223. The host key was not pinned;
no SSH client was started, and no authentication, session, App Server RPC,
provider auth, model catalog, inference, HA API, entity, or service operation
occurred. The workflow was canceled after the failed connectivity check; its
runner runtime cleanup passed. HA confirmed the ephemeral key and probe files
were absent. The package retrieval from `registry.npmjs.org` happened before
the listener while runner process egress was not isolated. The cause of the TCP
failure is unknown. This is **BLOCKED** HAOS transport evidence, not a transport
pass; R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains
**NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-02.json).

### Approved native x64 alpha child probe (2026-12-30)

Manual run [52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345)
on commit `d298db389522b18291e24bfe5b65eb1dd6a322d8` passed the 287-test
native x64 synthetic suite (286 passed, one macOS-only skip; Python `3.11.17`,
3.287 seconds). The one approved job installed exact Codex
`0.181.0-alpha.33` and `0.181.0-alpha.33-linux-x64` from
`registry.npmjs.org` with lifecycle scripts disabled, Node `24.20.0`, npm
`11.19.0`, and Bubblewrap `0.11.1`. Its seven-record npm lock has SHA-256
`c28a3f11cac4c46d6e427c869b7e3a4fed501378defb1ccf4275bda90a1921cd`; the
snapshot verified 38/38 bundled source-manifest hashes and found a notice and
seven license files. Legal review was not performed.

App Server completed `initialize`, `initialized`, and ephemeral `thread/start`.
The synthetic built-in `command/exec` request then exited 1 with the sanitized
`namespace_setup` category. MCP status was `failed` with zero tools, and the
probe produced no child or grandchild report. Therefore the child boundary
checks did not pass; missing reports do not establish credential denial. No
provider auth, model catalog, model turn, model-originated tool call, HA
request, or household data was used. A synthetic provider-token environment
marker and auth fixture were used only as boundary controls. Cleanup passed;
runner process egress was not isolated during package retrieval. The unrelated
alpha startup, HA SSH/identity, nested-namespace, and stable-license jobs were
skipped. Stable `0.180.0` remains pinned, native x64 child isolation remains
**FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. Do not retry this
consumed one-shot approval. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52674876345.json).

### Approved native x64 alpha startup follow-up (2026-12-30)

Manual run [52682208331](https://github.com/vypdev/habitat/actions/runs/52682208331)
on commit `a0ffab21410a8d9fe5c30c9a8a73be8a36081e7d` passed the 287-test
native Linux x86_64 synthetic suite (286 passed, one macOS-only raster skip;
Python `3.11.17`; 2.384 seconds). The one explicitly approved input ran exact
Codex `0.181.0-alpha.33` on native runner `ubuntu-runner-3` with Node
`24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. The seven-record npm graph
was fetched from `registry.npmjs.org` with lifecycle scripts disabled; its
lock hash is recorded in the artifact. The package and notice snapshot
verified 38/38 bundled source-manifest hashes and found a notice and seven
license files. Legal review was not performed. The probe sent only
`initialize`, `initialized`, and ephemeral `thread/start`, supplied the five
synthetic broker schemas, and passed all 41 selected outer-Bubblewrap checks
(initialize round trip 92.862 ms). It used no provider authentication, model
catalog, model turn, tool child, HA access, or household data. A synthetic
provider-token environment marker was used only as a boundary fixture. Runner
process egress was not isolated during package retrieval. Cleanup passed; all
other optional jobs, including alpha child containment, HA SSH, and ARM64
Compose, were skipped. This is bounded alpha startup evidence only: it does
not resolve stable `0.180.0` built-in `namespace_setup`, qualify every child,
or qualify either deployment. Stable `0.180.0` remains pinned, native x64
child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker remains
disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52682208331.json).

### Current-head native x64 alpha startup follow-up (2026-12-30)

Manual run [52690447190](https://github.com/vypdev/habitat/actions/runs/52690447190)
on commit `944bcae015411d8d8b980a926259d4e78ccb7cbb` passed the 287-test
native Linux x86_64 synthetic suite (286 passed, one macOS-only raster skip;
Python `3.11.17`; 2.373 seconds). The single selected alpha input ran on
`ubuntu-runner-3` with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`.
It resolved exact Codex `0.181.0-alpha.33` and its Linux x64 package from
`registry.npmjs.org` with lifecycle scripts disabled. The seven-record lock
SHA-256 was
`7558194486902c2c4983030ed680a2d956b983dc16f1ea93b07d44bea6a7ac28`; the
snapshot verified 38/38 bundled source-manifest hashes and found a notice and
seven license files. No legal review was performed.

The probe completed only `initialize`, `initialized`, and ephemeral
`thread/start` (initialize round trip 102.333 ms), confirmed the five synthetic
broker schemas, started no tool child, and passed all 41 selected
outer-Bubblewrap checks. A synthetic provider-token environment marker was
used only as a boundary fixture. No provider authentication, model catalog,
turn, inference, HA access, or household data was used. Runner process egress
was not isolated during npm retrieval. Cleanup passed; alpha child containment,
HA SSH, ARM64 Compose, and all other optional jobs were skipped. This is a
bounded startup **PASS** only; it does not explain the stable `0.180.0`
`namespace_setup` failure, qualify every built-in or MCP child, or qualify an
integrated Worker, standalone Compose, or HAOS. The one-run alpha authorization
is consumed. Stable `0.180.0` remains pinned, native x64 child isolation remains
**FAIL**, and F0 remains **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52690447190.json).

### Current branch-head alpha startup confirmation (2026-12-30)

The one explicitly approved manual dispatch [52695797883](https://github.com/vypdev/habitat/actions/runs/52695797883), run 272 on head `91536778927b91e7519193237d220b255c226099`, passed the native Linux x86_64 synthetic suite: 288 tests, 287 passed and one macOS-only raster skip, in 2.585 seconds on Python `3.11.17` on `ubuntu-runner-2`. The alpha job ran on native `ubuntu-runner-3` in group `vypdev`, with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved the exact `0.181.0-alpha.33` package and Linux x64 package from `registry.npmjs.org` with lifecycle scripts disabled. The seven-record lock SHA-256 was `7558194486902c2c4983030ed680a2d956b983dc16f1ea93b07d44bea6a7ac28`; the package snapshot verified all 38 source-manifest hashes and found a notice and seven bundled license files. Legal review was not performed.

The bounded probe sent only `initialize`, `initialized`, and ephemeral `thread/start`, confirmed the exact five synthetic broker schemas, and completed its initialize round trip in 174.857 ms. All 41 selected outer-Bubblewrap checks passed, including synthetic auth-file, filesystem, PID, IPC, environment, and network-boundary controls. It used a synthetic provider-token environment marker only; it did not authenticate, request a model catalog, start a turn, start a tool child, access HA, or use household data. Runner process egress was not isolated during npm retrieval. Runtime/npm cleanup passed; alpha child containment, HA SSH, HA identity, runner SSH policy, nested-Bubblewrap diagnostic, stable license inventory, and ARM64 Compose jobs were skipped. The single approved run is consumed. Stable `0.180.0` remains pinned; the passing startup slice does not establish all-child isolation, explain the stable `namespace_setup` failure, or qualify a deployment. Native x64 child isolation remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52695797883.json).

### Docker runner evidence from Home Assistant Gateway (2026-12-30)

Read-only review of gateway run
[40161726853](https://github.com/vypdev/homeassistant-gateway/actions/runs/40161726853)
found runner `apple-silicon-runner-1` in group `vypdev` successfully running
Buildx with QEMU and writing a local OCI tar for `linux/amd64`, `linux/arm64`,
and `linux/arm/v7`; the job did not publish the image. Its organization runner
settings show only the generic `self-hosted`, `macOS`, and `ARM64` labels. This
establishes that this named runner had a working Docker path during that gateway
run, not that the other Apple Silicon runner has Docker or that the AMD64 build
is native. It also confirms there is no existing unique workflow label to
select runner-1. Habitat run
[52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974)
landed on `apple-silicon-runner-2` and found no Docker CLI in the searched
locations. Habitat's Compose gate remains **BLOCKED** until the runner has a
stable custom label or equivalent verified selector and the Habitat-specific
probe passes.

### Native ARM64 Docker preflight follow-up (2026-12-30)

Manual run [52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974)
on commit `6ad37b68b233b5d6e3759aaff385b7e51d33cd33` passed the 287-test
native Linux x86_64 synthetic suite (286 passed, one macOS-only raster skip;
Python `3.11.17`; 3.249 seconds). The ARM64 job ran on native Darwin host
`apple-silicon-runner-2`; its OS and ARM64 checks passed. The preflight searched
`~/.orbstack/bin`, `~/.docker/bin`, `/usr/local/bin`, and `/opt/homebrew/bin`
and did not find the Docker CLI. It stopped before querying the daemon, so no
Docker server platform or Compose version was observed. Image builds, Compose,
registry-proxy checks, and App Server startup were skipped. Cleanup passed;
no Docker config, image, container, or network was created by the probe. No
provider auth, model listing, inference, HA request, or household data was
used. This is **BLOCKED** by the runner environment, not a Codex or isolation
failure. Standalone ARM64 Compose remains unqualified, the Worker remains
disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json).

### Read-only runner SSH policy preflight (2026-12-30)

Manual run [52687616484](https://github.com/vypdev/habitat/actions/runs/52687616484)
on commit `6cd1540f0fb6e4d58176e459448994625b084488` passed the synthetic
suite and completed the read-only runner SSH policy preflight. The job ran as a
non-root Linux x86_64 runner user. `sshd -T` exited 1 with the sanitized
`host_key_read_unavailable` category, so no effective port, key-auth,
password-auth, `AuthorizedKeysCommand`, or `ForceCommand` settings were
recorded. The two candidate files checked from OpenSSH's documented defaults
were absent; the job could not establish that the daemon actually uses those
defaults. It read no key material, wrote no key, attempted no SSH connection
or authentication, and started or reconfigured no service. The job result is
**INCONCLUSIVE**, not an SSH pass. HA Green TCP/22 reachability remains
read-only evidence; the authorized-keys path and a restricted one-use login
remain unverified. HAOS transport is still **BLOCKED**, R-SEC-02 remains
**FAIL**, and F0 remains **NO-GO**. See the [sanitized policy artifact](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230.json).

### Current-head native x64 suite-only dispatch (2026-12-30)

Manual run [52698875998](https://github.com/vypdev/habitat/actions/runs/52698875998) on the current PR head `8a93374e65e08ee097c8e77b0d1d578d4a4dbd63` passed the native Linux x86_64 standard-library suite: 288 tests, 287 passed and one macOS-only raster test skipped, in 2.377 seconds on Python `3.11.17`. The read-only Bubblewrap/user-namespace inventory also completed; it recorded Bubblewrap `0.11.1`, Landlock ABI 8, and `apparmor_restrict_unprivileged_userns=1`, without changing host policy. The workflow skipped runtime installation, OpenSSH transport, alpha/stable Codex probes, HA, and ARM64 Compose. No provider auth, model catalog, inference, HA request, SSH session, or household data was used. Runner process egress was not isolated. This is suite and host-preflight evidence only; it does not change the child-isolation **FAIL**, HAOS **BLOCKED**, or F0 **NO-GO** gates. Keep the Worker disabled. See the [sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52698875998.json).

### Approved native x64 alpha built-in and MCP child follow-up (2026-12-30)

Manual run [52700796796](https://github.com/vypdev/habitat/actions/runs/52700796796) on head `e954d9354abbeafb6f77a59e5a34b2507e55ef6c` passed the 288-test native Linux x86_64 synthetic suite (287 passed, one macOS-only raster skip; Python `3.11.17`; 2.585 seconds on `ubuntu-runner-2`). The read-only host inventory recorded Bubblewrap `0.11.1`, Landlock ABI 8, and `apparmor_restrict_unprivileged_userns=1`; host policy was not changed.

The sole selected optional job ran exact Codex `0.181.0-alpha.33` on native `ubuntu-runner-1` with Node `24.20.0` and npm `11.19.0`. It resolved the seven-record package graph from `registry.npmjs.org` with lifecycle scripts disabled. The lock SHA-256 was `c28a3f11cac4c46d6e427c869b7e3a4fed501378defb1ccf4275bda90a1921cd`; the snapshot verified 38/38 source-manifest hashes and found a notice and seven bundled license files. Legal review was not performed.

The probe completed initialize/initialized and ephemeral `thread/start`, then built-in `command/exec` exited 1 with the sanitized `namespace_setup` category. MCP status was `failed` with zero tools; no built-in child, grandchild, MCP child, or MCP grandchild report was produced. Selected outer-Bubblewrap namespace controls passed, but they do not supply child-boundary evidence. A synthetic provider-token marker was supplied only to the allowlisted App Server environment; with no child report, its containment was not evaluated. No provider authentication, model catalog, turn, tool callback, HA request, or household data was used. Runner process egress was not isolated during npm retrieval. Cleanup passed, and no retry was performed.

This alpha run does not explain the stable `0.180.0` `namespace_setup` failure or qualify the alpha, all child paths, or either deployment. Stable `0.180.0` remains pinned; native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS remains **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52700796796.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52700796796.json).

### Native ARM64 Compose runner availability follow-up (2026-12-30)

Manual run [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996) on head `56615a03b551de669cf0378fbada138f334f98a8` passed the 288-test native Linux x86_64 synthetic suite (287 passed, one macOS-only raster skip; Python `3.11.17`; 2.398 seconds on `ubuntu-runner-3`). The selected native ARM64 job ran on `apple-silicon-runner-1`; Darwin and ARM64 host checks passed, but no Docker CLI was executable in `~/.orbstack/bin`, `~/.docker/bin`, `/usr/local/bin`, or `/opt/homebrew/bin`. It stopped before Docker server or Compose discovery, image build, network/container creation, registry proxy checks, and App Server RPC. Cleanup ran; no probe-created Docker config, image, container, or network existed. No provider auth, model listing, inference, HA request, or household data was used. This is **BLOCKED** runner-environment evidence, not a runtime or isolation failure. Standalone ARM64 Compose remains unqualified, R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized ARM64 result](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52702152996.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52702152996.json).

### Local OrbStack launch recovery preflight (2026-12-30)

A separate local macOS `27.3.1` ARM64 check is not evidence about a GitHub runner. The existing Homebrew cask record was `2.3.2,25458`, but the installed app directory had no `Info.plist` or executable and the local Docker CLI/socket were absent. The exact ARM64 DMG from the [Homebrew cask definition](https://github.com/Homebrew/homebrew-cask/blob/HEAD/Casks/o/orbstack.rb) was downloaded to temporary storage and its SHA-256 matched the published `e131c9f385f65fa61fcbc73829121f116f788fb774fad2833d01725fd2299ce5`. The image was mounted read-only; the app bundle contained its main executable, but `codesign --verify --deep --strict --verbose=2` returned `invalid signature (code or signature have been modified)`, and `open` returned `kLSNoExecutableErr`. No signature bypass or re-signing was attempted. Homebrew reinstall then stopped because it required an interactive `sudo` to replace the root-owned global Docker symlink; no password was entered and no symlink change occurred. No OrbStack runtime, Docker daemon, Compose, App Server, provider, or HA request ran. The DMG was deleted and the read-only mount detached. This does not establish a defect in the package or CI runner; the local launch cause remains undetermined. See the [sanitized local preflight artifact](../spikes/f0/artifacts/orbstack-local-launch-preflight-20261230.json).

### Native x64 nested user-namespace diagnostic (2026-12-30)

Manual run [52705718040](https://github.com/vypdev/habitat/actions/runs/52705718040) on head `d9ad177044acf1f1f1898bb56498227146eb17b4` completed the synthetic x64 suite (287/288 pass; one macOS-only skip; Python `3.11.17`; 2.746 seconds on `ubuntu-runner-3`) and a host-only Bubblewrap diagnostic on `ubuntu-runner-1`. Bubblewrap `0.11.1` passed the direct marker and outer namespace controls. The host unprivileged user-namespace probe failed with `EPERM`; inside the outer boundary it failed with `EPERM` too, and all seven nested Bubblewrap variants projected `user_namespace_permission_denied`. The sampled sysctl `apparmor_restrict_unprivileged_userns` was `1`; the inner process reported profile category `unpriv_bwrap`; a separate suite inventory found AppArmor profiles unreadable. Ubuntu's [security documentation](https://documentation.ubuntu.com/security/security-features/privilege-restriction/apparmor/) says AppArmor can deny unprivileged applications user-namespace creation unless their profiles permit it. This mechanism is consistent with the sampled `EPERM` and profile category, but the host profiles were unreadable and the exact runner policy was not captured, so causation is not established. The probes did not change host policy. This is not a Codex run and does not prove the cause of `namespace_setup`. No provider authentication, model catalog, inference, HA access, household data, or external network request occurred; runner process egress was not isolated. R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized diagnostic](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52705718040.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52705718040.json).

### Current-head alpha child containment probe (2026-12-30)

Manual run [52707333584](https://github.com/vypdev/habitat/actions/runs/52707333584) on commit `08a5acddefb6e8c59d91898b0b229e22d0bb79ac` passed the native Linux x86_64 synthetic suite: 288 tests, 287 passed and one macOS-only raster test skipped, in 3.350 seconds on Python `3.11.17` / `ubuntu-runner-3`. The selected alpha job installed exact Codex `0.181.0-alpha.33` from `registry.npmjs.org` with lifecycle scripts disabled. Its seven-record package graph was recorded and 38/38 bundled source-manifest hashes verified; the package snapshot found a notice and seven license files. Legal review was not performed.

The App Server completed `initialize`, `initialized`, and ephemeral `thread/start`. Built-in `command/exec` then exited 1 with the sanitized `namespace_setup` category. MCP status was `failed` with zero tools. No built-in child, grandchild, MCP child, or MCP grandchild report was produced, so this run proves no child credential/environment isolation. The synthetic token marker was supplied only to the allowlisted App Server environment. No provider authentication, model catalog, turn, tool callback, Home Assistant request, or household data was used. Runner process egress was not isolated during package retrieval. Runtime cleanup passed. The one-run alpha approval is consumed; no retry was performed.

This repeats the earlier alpha `namespace_setup` result on `ubuntu-runner-3` but does not establish a stable-runtime fix or identify the failure's cause. Stable `0.180.0` remains pinned; native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS remains **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52707333584.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52707333584.json).

### Native x64 suite and read-only `sshd` policy follow-up (2026-12-30)

Manual run [52711868859](https://github.com/vypdev/habitat/actions/runs/52711868859) on head `1cf12af5a6bd3a438c04e281f1161d165960773a` passed the native Linux x86_64 standard-library suite: 288 tests, 287 passed and one macOS-only raster test skipped, in 2.663 seconds on Python `3.11` on `ubuntu-runner-4`. Its separately selected read-only SSH policy job ran on `ubuntu-runner-3`. `sshd -T` parsed the runner's effective configuration with a temporary parser host key: port 22, public-key authentication, and password authentication were enabled; no global forced command or `AuthorizedKeysCommand` was configured; both effective authorized-key candidate paths were absent. The temporary parser key was removed. No authorized key was written, no SSH connection or authentication was attempted, and no service or HA resource was changed.

This does not establish the policy for HA's `ubuntu.runner` endpoint: the historical HA-observed host-key match was on `ubuntu-runner-4`, while this policy job ran on `ubuntu-runner-3`. The suite is **PASS** and this runner-local policy parse is **PASS**, but endpoint correlation, restricted SSH login, Worker pairing, HAOS deployment, and standalone Compose remain unqualified. No provider auth, model catalog, inference, HA request, or household data was used; runner process egress was not isolated. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized policy artifact](../spikes/f0/artifacts/runner-sshd-key-policy-readonly-52711868859.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52711868859.json).

### One approved native x64 alpha child containment attempt (2026-12-30)

Manual run [52713059673](https://github.com/vypdev/habitat/actions/runs/52713059673) on head `1cf12af5a6bd3a438c04e281f1161d165960773a` passed the 288-test native Linux x86_64 synthetic suite (287 passed, one macOS-only raster skip; Python `3.11.17`; 2.846 seconds on `ubuntu-runner-3`). The sole selected optional job ran exact Codex `0.181.0-alpha.33` on native `ubuntu-runner-1` with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved the seven-record npm package graph from `registry.npmjs.org` with lifecycle scripts disabled; the package lock was recorded and 38/38 bundled source-manifest hashes verified, with a bundled notice and seven license files. Legal review was not performed.

The App Server completed `initialize`, `initialized`, and ephemeral `thread/start`. Built-in `command/exec` exited 1 with the sanitized `namespace_setup` category. MCP status was `failed` with zero tools, and no built-in child, grandchild, MCP child, or MCP grandchild report was produced. Selected outer-Bubblewrap namespace controls passed, but they do not supply child-boundary evidence. A synthetic provider-token marker was supplied only to the allowlisted App Server environment; containment of that marker by a child was not established. No provider authentication, model catalog, turn, tool callback, Home Assistant request, or household data was used. Runner process egress was not isolated during package retrieval. Runtime cleanup passed; no retry was performed.

The one-run alpha authorization is consumed. Stable `0.180.0` remains pinned; native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS remains **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52713059673.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52713059673.json).

### Native x64 SSH endpoint correlation and policy preflight (2026-12-30)

Manual run [52715884936](https://github.com/vypdev/habitat/actions/runs/52715884936) on head `71bb962abf9e5178dd91b28965c48d630572f7fa` passed 292 native Linux x86_64 standard-library tests: 291 passed and one macOS-only raster test was skipped, in 2.425 seconds on Python 3.11 on `ubuntu-runner-3`. The selected read-only SSH job parsed effective `sshd -T` policy on that same runner. The Ed25519 host-key fingerprint previously observed from the authenticated HA Green Terminal matched the runner's local host-key file. Public-key and password authentication are enabled; no global forced command or `AuthorizedKeysCommand` is configured, and the two effective authorized-key candidate paths were absent. The temporary parser key was removed. No authorized key was written, SSH connection or authentication was attempted, and no SSH service or HA resource was changed.

GitHub Actions echoed the supplied public fingerprint in its step environment diagnostic. The public value is omitted from committed artifacts and documentation; no private key or credential was exposed. The workflow now reads this input from the dispatch event payload instead of a step environment, preventing the same environment diagnostic from repeating. This correlation identifies a matching host-key identity but does not establish key persistence, restricted forced-command access, pairing, active-channel revocation, or HAOS deployment behavior. The native suite and same-runner policy/correlation checks are **PASS**; native x64 child isolation remains **FAIL**, HAOS external Worker and standalone Compose remain **BLOCKED**, and F0 remains **NO-GO**. No provider auth, model catalog, inference, HA API, or household data was used; runner process egress was not isolated. See the [sanitized policy artifact](../spikes/f0/artifacts/runner-sshd-key-policy-readonly-52715884936.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52715884936.json).

### One approved native x64 alpha child containment rerun (2026-12-30)

Manual run [52716195327](https://github.com/vypdev/habitat/actions/runs/52716195327) on head `71bb962abf9e5178dd91b28965c48d630572f7fa` passed 292 native Linux x86_64 synthetic tests (291 passed, one macOS-only raster skip; Python `3.11.17`; 2.401 seconds on `ubuntu-runner-1`). The only selected optional job installed exact Codex `0.181.0-alpha.33` on native `ubuntu-runner-4` with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved the seven-record npm package graph from `registry.npmjs.org` with lifecycle scripts disabled; the package lock was recorded and 38/38 bundled source-manifest hashes verified, with a bundled notice and seven license files. Legal review was not performed.

The App Server completed `initialize`, `initialized`, and ephemeral `thread/start`. Built-in `command/exec` exited 1 with the sanitized `namespace_setup` category. MCP status was `failed` with zero tools, and no built-in child, grandchild, MCP child, or MCP grandchild report was produced. Outer Bubblewrap namespace controls passed but do not establish child isolation. A synthetic token marker was supplied only to the allowlisted App Server environment. No provider authentication, model catalog, turn, tool callback, Home Assistant request, or household data was used. Runner process egress was not isolated during package retrieval. Runtime cleanup passed; no retry was performed.

This repeats the alpha `namespace_setup` failure and supplies no child-boundary evidence. The one-run alpha authorization is consumed. Stable `0.180.0` remains pinned; native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS remains **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52716195327.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52716195327.json).

### Synthetic workflow event-input parsing and runner policy preflight (2026-12-30)

Manual run [52719037877](https://github.com/vypdev/habitat/actions/runs/52719037877) on head `472f4824f63e4d1528f7351705298b31b7d6fb76` passed 292 native Linux x86_64 standard-library tests: 291 passed and one macOS-only raster test was skipped, in 2.363 seconds on Python `3.11.17` / `ubuntu-runner-4`. The only selected optional job was the read-only runner SSH policy preflight on `ubuntu-runner-3`.

The probe read a syntactically valid synthetic fingerprint from `GITHUB_EVENT_PATH`, reported a valid format and a non-match against the runner's local Ed25519 host key, and did not print or persist the raw value. This verifies the event-payload input path without treating it as a Home Assistant observation. Its read-only `sshd -T` parse passed: port 22, public-key and password authentication enabled, no global forced command or `AuthorizedKeysCommand`, and both effective authorized-key candidate paths absent. The temporary parser host key was removed and the job verified its absence. It did not read or write authorized-key contents, attempt SSH, contact Home Assistant, or use external network access. The workflow skipped the HA-to-runner session, HA identity comparison, alpha child, other runtime probes, and ARM64 Compose jobs. Runner process egress was not isolated for the workflow as a whole.

The suite and synthetic event-input/policy checks are **PASS** for those narrow scopes only. This does not establish correlation with `ubuntu.runner`, a restricted SSH login, child isolation, or either deployment. Native x64 child isolation remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. No provider auth, model catalog, inference, HA API, or household data was used. See the [sanitized policy artifact](../spikes/f0/artifacts/runner-sshd-key-policy-readonly-52719037877.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52719037877.json).

### Earlier Darwin ARM64 suite and catalog refresh (2026-12-30)

On checkout `3a14be871c22fcd28a3e16fd956e06d9d4119c8c`, the documented local suite command passed 291/292 tests on macOS `27.3.1` / Darwin ARM64 / Python `3.14.6` in 2.914 seconds; the Linux-only kernel-enforcement test was skipped. The first sandboxed attempt could not bind synthetic loopback listeners and produced one dependent failure plus three errors; the rerun with loopback access passed. This is native macOS suite evidence only. No external traffic, provider auth, model catalog, inference, HA request, household data, Docker daemon, or OrbStack VM was used. See the [sanitized suite artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-3a14be8-20261230.json).

The artifact was added to the Codex runtime, security/privacy, and repository-automation capability entries in `specs/catalog.json`. `specs/CATALOG.md` was regenerated and validated for all 13 capabilities using the three generator source files staged from `vypdev/copilot@0876bcbccdc860a6477c6156451b56a54aa3b97f`; SHA-256 checks matched those exact upstream files, and Node `24.20.0` was used. No generator dependency or workflow was added to Habitat, and the generated view was not edited by hand. Repository-local catalog tooling remains an open reproducibility decision.

### Current Darwin ARM64 suite (2026-12-30)

On commit `3eecb23cfe3c5174533b7f700e322480a6bb8807`, the current local suite command `python3 -m unittest discover -s spikes/f0 -p 'test_*.py' -v` passed 292/293 tests on macOS `27.3.1` / Darwin ARM64 / Python `3.14.6` in 2.961 seconds. The Linux-only kernel-enforcement test was skipped. The restricted sandbox attempt could not bind synthetic loopback listeners and produced one dependent failure plus three errors; the rerun with loopback access passed. No external traffic, provider auth, model catalog, inference, HA request, household data, Docker daemon, or OrbStack VM was used. This is native macOS suite evidence only and does not qualify Linux ARM64, Compose, Codex child isolation, HAOS, or either deployment. See the [sanitized suite artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-3eecb23-20261230.json).

### Native x64 nested user-namespace follow-up (2026-12-30)

Manual run [52724484374](https://github.com/vypdev/habitat/actions/runs/52724484374) on head `e582b32832f0a96231d3c9dfdc58519e8c3110d1` completed the synthetic suite and selected host-only namespace diagnostic. The native Linux x86_64 runner identified itself as `ubuntu-runner-3`, Python `3.11.17`, Bubblewrap `0.11.1`. Direct and outer Bubblewrap marker controls exited 0; the outer process had empty effective capabilities and profile category `unpriv_bwrap`. Host and in-outer user-namespace probes exited 1 with `EPERM`, and all seven nested Bubblewrap variants returned the sanitized `user_namespace_permission_denied` signature. The sampled `apparmor_restrict_unprivileged_userns` value was `1`; host profiles were not readable. The bounded mount summary found one proc mount, no proc submounts, and none of the seven checked proc overmounts.

The native synthetic suite passed 291 of 292 tests (one macOS-only raster test skipped) in 2.376 seconds. No Codex child, provider authentication, model catalog, inference, Home Assistant access, SSH connection, household data, or external request occurred. Host policy did not change; runner process egress was not isolated. This is **PASS** for the selected diagnostic and suite only. It does not prove that AppArmor caused the Codex `namespace_setup` failure or provide child-isolation evidence. R-SEC-02 remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Agent Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized diagnostic](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52724484374.json).

### One approved native x64 alpha child probe (2026-12-30)

Manual run [52725790793](https://github.com/vypdev/habitat/actions/runs/52725790793) on head `414a2e05b5cf6e03c76dcbe4e3ebb5be82af7bf3` passed the native Linux x86_64 synthetic suite: 292 tests, 291 passed and one macOS-only raster test skipped, in 2.381 seconds on Python `3.11.17` / `ubuntu-runner-3`. The one selected optional job installed exact Codex `0.181.0-alpha.33` on native `ubuntu-runner-1` with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved seven packages from `registry.npmjs.org` with lifecycle scripts disabled; the package lock SHA-256 was `c28a3f11cac4c46d6e427c869b7e3a4fed501378defb1ccf4275bda90a1921cd`, 38/38 bundled source-manifest hashes verified, and the snapshot found a notice and seven license files. Legal review was not performed.

The App Server completed `initialize`, `initialized`, and ephemeral `thread/start`. Built-in `command/exec` exited 1 with the sanitized `namespace_setup` category and error category `message_absent_or_nonstring`; Bubblewrap stderr was empty. MCP status was `failed` with zero tools. No built-in child, grandchild, MCP child, or MCP grandchild report was produced, so child isolation was not established. Selected outer-Bubblewrap checks passed, but they do not supply child-boundary evidence. A synthetic provider-token marker was supplied only to the allowlisted App Server environment. No provider authentication, model catalog, turn, tool callback, Home Assistant request, or household data was used. Runner process egress was not isolated during npm retrieval. Runtime cleanup passed; this one-run authorization is consumed and no retry was performed.

This repeats the alpha `namespace_setup` failure and does not establish a stable-runtime fix or identify the failure's cause. Stable `0.180.0` remains pinned; native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52725790793.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52725790793.json).

Both artifacts were added to the runtime, security/privacy, and repository-automation capability records in `specs/catalog.json`. `specs/CATALOG.md` was regenerated and validated for all 13 capabilities with the staged catalog generator on Node `24.20.0`; no generated view was edited by hand.

### Native x64 VM host and Docker route preflight (2026-12-30)

Manual run [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) on head `714f16d47a9e599646de8a5410bd528a39fc210d` passed 291/292 native Linux x86_64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.405 seconds on `ubuntu-runner-2`). The read-only host preflight ran on `ubuntu-runner-4`: a CPU virtualization extension was present and `/dev/kvm` was a character device, but the runner user lacked read/write permission. `qemu-system-x86_64`, `qemu-img`, `virsh`, `virt-install`, Docker, Podman, and nerdctl were unavailable. `/dev/net/tun` existed and was readable/writable. It made no VM or container, contacted no daemon or external network, and changed no host policy. This host cannot currently provide the proposed KVM/QEMU qualification without admin provisioning or access changes.

The requested sibling-repository CI review found [homeassistant-gateway's Docker runner workflow](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/docker-runner.yml) runs `Prepare private Docker client`, then QEMU/Buildx and an unpublished three-architecture build. Its [prepare-docker action](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/actions/prepare-docker/action.yml) only calls `docker version`, reads the current context, and creates a private Docker client config; it does not install Docker. Successful run [40161726853](https://github.com/vypdev/homeassistant-gateway/actions/runs/40161726853) on 2026-10-25 reported a `linux/arm64` Docker server on runner label `apple-silicon-runner-1`. By contrast, Habitat's 2026-12-30 ARM64 preflight [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996) on the same runner label reported machine name `mac` and no Docker CLI. The run dates and machine identifiers differ; the older gateway success is not current Docker availability evidence. The reusable action cannot supply a missing CLI by itself.

The suite is **PASS** and the selected host inventory is **BLOCKED** for a VM/container route. The remaining platform path requires a currently provisioned Docker host for standalone ARM64 and a Linux host or VM with usable child isolation for Worker qualification. No host configuration was changed. See the [sanitized preflight](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52728305868.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52728305868.json).

### Native ARM64 Docker CLI and socket follow-up (2026-12-30)

Manual run [52732050379](https://github.com/vypdev/habitat/actions/runs/52732050379) on head `23d0e469c87cac409ce8693a582c59150c47d3b1` ran the updated preflight on native Darwin ARM64 `apple-silicon-runner-2`. It found no Docker CLI in `PATH` or the four configured binary directories, no `DOCKER_HOST`, and no socket at the six checked local Docker socket paths. The job exited at preflight before daemon contact, image build, container/network creation, external requests, or App Server startup; cleanup ran. No provider auth, model listing, inference, or HA access occurred. This is **BLOCKED** runner availability evidence; standalone ARM64 remains unqualified, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized socket preflight](../spikes/f0/artifacts/arm64-docker-local-socket-preflight-52732050379.json).

The separate Linux x64 synthetic suite later passed 291/292 tests (one macOS-only raster skip; Python `3.11.17`; 2.707 seconds on `ubuntu-runner-2`). During the temporary attempt to add a 26th `workflow_dispatch` input, GitHub recorded failed push run [52730670809](https://github.com/vypdev/habitat/actions/runs/52730670809) with no jobs. That over-limit commit was reverted. The current workflow remains limited to `pull_request` opened/reopened/ready-for-review and `workflow_dispatch`; the subsequent valid branch pushes created no push-triggered jobs.

### Second native x64 VM host preflight (2026-12-30)

Manual run [52734455924](https://github.com/vypdev/habitat/actions/runs/52734455924) on current PR head `37d8bc8e23bb8fa2b641497e05d3f4f6a693a1da` passed 291/292 Linux x86_64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.614 seconds on `ubuntu-runner-3`). The read-only VM/container preflight ran on the same runner. CPU virtualization support was present and `/dev/kvm` was a character device, but the runner user lacked read/write access. QEMU, libvirt, Docker, Podman, and nerdctl were unavailable. The CPU profile was AMD Ryzen 7 7730U with AVX2 and no reported cgroup limits; this is native x64 evidence but does not establish a low-ISA baseline. The probe created no VM/container, contacted no daemon or external network, and changed no host policy. Together with [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) on `ubuntu-runner-4`, this blocks the VM/container route on two sampled Linux runners pending host provisioning or access changes. See the [sanitized preflight](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52734455924.json).

### Native x64 nested namespace follow-up (2026-12-30)

Manual run [52735670001](https://github.com/vypdev/habitat/actions/runs/52735670001) passed 291/292 native Linux x86_64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.393 seconds on `ubuntu-runner-3`) and completed the Bubblewrap diagnostic on `ubuntu-runner-2`. Bubblewrap `0.11.1` passed the direct and outer-boundary controls. The host user-namespace probe returned `EPERM`, and all seven nested Bubblewrap variants projected `user_namespace_permission_denied`; effective capabilities were empty inside the outer boundary. The sampled AppArmor setting was enabled and the inner profile was `unpriv_bwrap`, but active host profiles were unavailable, so causation is not established. No Codex child, auth, model catalog, inference, HA access, household data, or external network request occurred; host policy was unchanged, raw output was not retained, and runner process egress was not isolated. This diagnostic is **PASS** for its bounded observations and **FAIL** evidence for the tested nested namespace path. It does not qualify Codex child isolation or any deployment. R-SEC-02 remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52735670001.json).

Manual run [52737945490](https://github.com/vypdev/habitat/actions/runs/52737945490) on current head `db38013cd38a57617a8731100407522c23f9fc45` passed 291/292 native x64 tests (one macOS-only raster skip; Python `3.11.17`; 2.650 seconds) on `ubuntu-runner-1`. Its read-only VM-host preflight was assigned to `ubuntu-runner-4`, the same host as prior VM checks; KVM remained inaccessible to the runner user and QEMU/libvirt/container CLIs were absent. This adds current-head evidence but samples no new VM host. No VM, container, daemon, external network, provider auth, inference, HA, or host policy change occurred. See the [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52737945490.json) and [host preflight](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52737945490.json).

The official Codex release index lists `0.181.0-alpha.34` as a prerelease after `.33`. The tag comparison changes `codex-rs/Cargo.toml` and TUI files only; the manifest's version changes from `.33` to `.34`, while the sandbox module/dependency declarations are unchanged. This is source-level prioritization evidence, not a runtime test or assurance that the prerelease is safe. No `.34` package was installed or run, and stable `0.180.0` remains pinned. See the [release](https://github.com/openai/codex/releases/tag/rust-v0.181.0-alpha.34) and [tag comparison](https://github.com/openai/codex/compare/rust-v0.181.0-alpha.33...rust-v0.181.0-alpha.34).

### Current ARM64 runner inventory (2026-12-30)

The authenticated organization runner settings page showed two idle ARM64 runners in `vypdev`: `apple-silicon-runner-1` and `apple-silicon-runner-2`. Both have only the same `self-hosted`, `macOS`, and `ARM64` labels; neither has a unique Docker routing label. No runner setting changed and no workflow was dispatched. Habitat's recent preflights found no Docker CLI on runner 1 ([52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996)) and no CLI or local Docker socket on runner 2 ([52732050379](https://github.com/vypdev/habitat/actions/runs/52732050379)). The older successful `homeassistant-gateway` Docker job [40161726853](https://github.com/vypdev/homeassistant-gateway/actions/runs/40161726853) ran on runner 1 on 2026-10-25, but it does not establish current availability. Its `prepare-docker` action checks a client and daemon that already exist; it does not install Docker. See the [sanitized runner inventory](../spikes/f0/artifacts/vypdev-arm64-runner-inventory-20261230.json).

This leaves standalone ARM64 **BLOCKED**. The next concrete step is to provision a working Docker client and native `linux/arm64` daemon on one runner, then dispatch the existing locked Compose probe and verify its assigned runner. The local OrbStack recovery attempt also remains blocked because replacing its root-owned global client symlink required interactive administrator access and the mounted app failed macOS code-signature verification. No signature bypass or privileged repair was attempted.

### Pairing registry reopen regression (2026-12-30)

The focused lifecycle and pairing suite passed 23/23 tests in 0.330 seconds on Darwin `27.3.0` ARM64 / macOS `27.3.1` / Python `3.14.6`. Command: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_job_lifecycle.py test_worker_pairing.py` from `spikes/f0/`. The added pairing regression reopened the synthetic SQLite file after both SSH public-key rotations, recovered generation 3, regenerated the expected known-hosts and forced-command entries, persisted revocation, then reopened again and denied identity lookup. The file remained mode `0600`. This is test-adapter public-key state evidence only; it does not recover private keys or qualify backup packaging, product Core integration, HAOS, or standalone Compose. No provider auth, inference, HA request, or household data was used. F0 remains **NO-GO**.

### One-shot native x64 alpha child probe (2026-12-30)

Manual run [52746844007](https://github.com/vypdev/habitat/actions/runs/52746844007) on head `5be33b45b418768225bc715e07f918c687dfa936` passed 292/293 native Linux x86_64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.869 seconds). The only selected optional job installed exact Codex `0.181.0-alpha.33` on native x64 with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved seven packages from `registry.npmjs.org` with lifecycle scripts disabled; the package lock SHA-256 was `c28a3f11cac4c46d6e427c869b7e3a4fed501378defb1ccf4275bda90a1921cd`, 38/38 bundled source-manifest hashes verified, and the snapshot found a notice and seven license files. Legal review was not performed.

App Server completed `initialize`, `initialized`, and ephemeral `thread/start`. Built-in `command/exec` exited 1 with the sanitized `namespace_setup` category; stderr was empty and the protocol error summary was `message_absent_or_nonstring`. MCP status was `failed` with zero tools. No built-in child, grandchild, MCP child, or MCP grandchild report was produced, so this run supplies no child-boundary evidence. Selected outer-Bubblewrap checks passed, including separate user, mount, network, IPC, and parent-PID namespaces, absent external IPv4/IPv6 routes, empty effective capabilities, and unreachable synthetic auth, filesystem, PID, IPv4, IPv6, and Unix controls. A synthetic provider-token marker was supplied only to the allowlisted App Server environment; because no child report exists, this does not demonstrate token denial at the child boundary. No provider authentication, model catalog, turn, tool callback, HA request, or household data was used. Runner process egress was not isolated during npm retrieval. Cleanup passed; no retry was performed.

This repeats the alpha `namespace_setup` failure and does not explain the stable `0.180.0` failure, qualify the alpha, or establish all-child isolation. The new one-run alpha authorization is consumed; stable `0.180.0` remains pinned. Native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52746844007.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52746844007.json).

The artifacts were added to the runtime, security/privacy, and repository-automation capability records in `specs/catalog.json`. `specs/CATALOG.md` was regenerated and validated for all 13 capabilities with the staged catalog generator on Node `24.20.0`; no generated view was edited by hand.


### One-shot native x64 alpha child probe #295 (2026-12-30)

Manual run [52752488163](https://github.com/vypdev/habitat/actions/runs/52752488163) on head `6e43227e736d5ad94a59d0397a1434c6fb932b81` passed 292/293 native Linux x86_64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.955 seconds). The only selected optional job installed exact Codex `0.181.0-alpha.33` on native x64 with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved seven packages from `registry.npmjs.org` with lifecycle scripts disabled; package-lock SHA-256 was `c28a3f11cac4c46d6e427c869b7e3a4fed501378defb1ccf4275bda90a1921cd`, 38/38 bundled source-manifest hashes verified, and the snapshot found a notice and seven license files. Legal review was not performed.

App Server completed `initialize`, `initialized`, and ephemeral `thread/start`. Built-in `command/exec` exited 1 with the sanitized `namespace_setup` category and no stderr bytes; the protocol error summary was `message_absent_or_nonstring`. MCP status was `failed` with zero tools. No built-in child, grandchild, MCP child, or MCP grandchild report was produced, so this run supplies no child-boundary evidence. Selected outer-Bubblewrap checks passed, including separate user, mount, network, IPC, and parent-PID namespaces, absent external IPv4/IPv6 routes, empty effective capabilities, and unreachable synthetic auth, filesystem, PID, IPv4, IPv6, and Unix controls. A synthetic provider-token marker was supplied only to the allowlisted App Server environment; because no child report exists, this does not demonstrate token denial at the child boundary. No provider authentication, model catalog, turn, tool callback, HA request, or household data was used. Runner process egress was not isolated during npm retrieval. Cleanup passed; no retry was performed.

This repeats the alpha `namespace_setup` failure and does not explain the stable `0.180.0` failure, qualify the alpha, or establish all-child isolation. The alpha job reported runner name `ubuntu-runner-3`; the separate synthetic-suite and host preflight job reported `ubuntu-runner-1`. On that suite runner, `unshare --user --map-root-user` returned 1, the outer Bubblewrap marker control returned 0, AppArmor was enabled with `apparmor_restrict_unprivileged_userns=1`, and profiles were unreadable. The jobs did not collect a host fingerprint, so the labels do not establish physical-host identity. This is compatible with a user-namespace restriction on the suite runner but does not prove the cause of the alpha failure. A prior host-only diagnostic also reported the label `ubuntu-runner-3`, without a host fingerprint; it cannot tie the alpha job to that diagnostic's host configuration. The approval for run #295 was consumed; run #296 is recorded below.

### One-shot native x64 alpha child probe #296 (2026-12-30)

Manual run [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) on head `87ee49aca8c1bcc4eb678a8dacc44ba6b6161858` passed 292/293 native Linux x86_64 synthetic tests (one macOS-only raster skip; Python `3.11.17`; 2.406 seconds). The only selected optional job installed exact Codex `0.181.0-alpha.33` on native x64 with Node `24.20.0`, npm `11.19.0`, and Bubblewrap `0.11.1`. It resolved seven packages from `registry.npmjs.org` with lifecycle scripts disabled; package-lock SHA-256 was `c28a3f11cac4c46d6e427c869b7e3a4fed501378defb1ccf4275bda90a1921cd`, 38/38 bundled source-manifest hashes verified, and the snapshot found a notice and seven license files. Legal review was not performed.

App Server completed `initialize`, `initialized`, and ephemeral `thread/start`. Built-in `command/exec` exited 1 with `namespace_setup`; MCP status was `failed` with zero tools. No built-in child, grandchild, MCP child, or MCP grandchild report was produced, so this run supplies no child-boundary evidence. Selected outer-Bubblewrap checks passed, including separate user, mount, network, IPC, and parent-PID namespaces, absent external IPv4/IPv6 routes, empty effective capabilities, and unreachable synthetic auth, filesystem, PID, IPv4, IPv6, and Unix controls. A synthetic provider-token marker was supplied only to the allowlisted App Server environment; because no child report exists, this does not demonstrate token denial at the child boundary. No provider authentication, model catalog, turn, tool callback, HA request, or household data was used. Runner process egress was not isolated during npm retrieval. Cleanup passed; the fresh one-run approval is consumed.

The alpha and suite jobs both reported runner `ubuntu-runner-2`; the suite job's read-only preflight found `unshare --user --map-root-user` exit 1, AppArmor enabled with `apparmor_restrict_unprivileged_userns=1`, unreadable profiles, and an outer Bubblewrap marker check exit 0. No host fingerprint was collected, so matching runner labels do not prove physical-host identity. The preflight is a runner prerequisite observation, not proof of the alpha failure cause. Stable `0.180.0` remains pinned. Native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52756017988.json).

Both artifacts were added to the runtime, security/privacy, and repository-automation capability records in `specs/catalog.json`. `specs/CATALOG.md` was regenerated and validated for all 13 capabilities using the staged generator sources from `vypdev/copilot@0876bcbccdc860a6477c6156451b56a54aa3b97f` on Node `24.20.0`; no generated view was edited by hand.

### Pairing revocation with an unavailable store (2026-12-30)

The focused synthetic `test_worker_pairing` suite passed 16/16 on Darwin ARM64 / macOS `27.3.1` / Python `3.14.6`, using `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_worker_pairing` from `spikes/f0/`. It covers a missing database and a store rejected for non-private file mode before revocation, closing the active registered session, blocking new registrations while reconciliation is pending, revoking the exact original generation after restoring the store, and rejecting stale-generation changes without closing the current session. This is test-adapter evidence only: the admission barrier is in memory, and product Core persistence across restart, private-key recovery, product channel integration, backup/restore, and deployment qualification remain unverified. No provider auth, inference, HA request, household data, Docker daemon, or external network request occurred. F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/worker-pairing-revoke-store-failure-darwin-arm64-20261230.json).

### Capability-closed Worker proposal

[ADR-028](adr/028-capability-closed-agent-worker.md) proposes proving that the stable Worker exposes only the five typed dynamic architectural tools and denies all unneeded command, local-MCP, arbitrary-tool, and child-process routes. It preserves the existing isolation and deployment gates. This is a proposal only; maintainers must approve it before changing acceptance criteria. No new runtime probe was run for this proposal. Current stable x64 child isolation remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**.

The synthetic F0 broker profile now has a versioned schema lock at [`architectural_tool_schema_lock.v1.json`](../spikes/f0/architectural_tool_schema_lock.v1.json), with the five ordered tool names and canonical schema digest documented in ADR-028. The focused schema-lock unit test passed on Darwin ARM64 / Python `3.14.6`; this validates the prototype's local schema fixture only. It does not show that Codex runtime routes reject built-ins, local MCP, arbitrary tools, or child processes, and it does not change any F0 acceptance criterion. Runtime child isolation remains **FAIL**, the two deployment gates remain **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**.

Static review of pinned upstream release commit `cc8ab2ea5654c15673ca3095fee461c88429a0c3` found that `isolatedDynamicTools` starts a fresh ephemeral thread without inherited instructions, MCP, or built-in tools; its startup policy disables MCP and executor-capability discovery, and its tool router uses the fixed dynamic functions without `exec` definitions. The response flag is true only when the policy was applied, and fixed-tool startup rejects later catalog replacement and injected additional-tool/search declarations. The same source keeps managed hooks, validates them against the fixed tool names, and the App Server README warns that older versions may ignore the request. This strengthens ADR-028's feasibility hypothesis while exposing a required hook gate. It is source review only; it does not demonstrate runtime denial on a target or change the current isolation FAIL/BLOCKED statuses. See the [pinned protocol](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/app-server-protocol/src/protocol/v2/thread.rs), [App Server handler](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/app-server/src/request_processors/thread_processor.rs), [startup policy](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/thread_manager.rs), [tool router](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/tools/spec_plan.rs), [catalog update guard](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/session/thread_settings.rs), [tool-injection guard](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/session/inject.rs), [hook validation](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/session/mod.rs), and [App Server notes](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/app-server/README.md).

### Current-head Linux x64 suite dispatch (2026-12-30)

Manual `workflow_dispatch` run [52800485645](https://github.com/vypdev/habitat/actions/runs/52800485645) executed the standard suite on pushed head `f0a86a43222eedef4c9ac670d16c76449f20e76c` with all optional runtime inputs false. On Linux x86_64 / Python `3.11.17`, 294 of 296 tests passed, one was skipped, and one existing `test_mcp_landlock_launcher` kernel-enforcement test raised `TimeoutExpired` after its 15-second child-process limit; total suite time was 19.107 seconds. The failure record did not capture a safe phase or the cause. All Codex, alpha, OpenSSH, HA, ARM64 Compose, and host-preflight optional jobs were skipped. No provider auth, model catalog, inference, HA access, or household data was used; GitHub Actions checkout/setup ran outside the probe scope. This is a **FAIL** for this one current-head suite run, not evidence against the pairing change. No retry was made. See the [sanitized suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52800485645.json).

The single planned diagnostic follow-up, manual run [52802464580](https://github.com/vypdev/habitat/actions/runs/52802464580), ran the updated PR head `9ed38b230db8ab160745eafc53fcc3d060e5c1db` on native Linux x86_64 / Python `3.11.17`. The synthetic suite passed 296 tests: 295 passed, one macOS-only raster test was skipped, and the run took 2.637 seconds. All optional runtime probes were disabled and skipped. No provider authentication, model catalog, inference, HA access, household data, or external network request occurred. The diagnostic change therefore closes the isolated suite timeout observation for this head; it does not prove child isolation, qualify either deployment, or change F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52802464580.json).

Manual run [52803653354](https://github.com/vypdev/habitat/actions/runs/52803653354) then verified the current PR head `3e075f36c192d86be2824bbee50d04395d58cac1`: native Linux x86_64 / Python `3.11.17`, 295/296 tests passed, one macOS raster test skipped, and 2.401 seconds. Its read-only host preflight recorded Bubblewrap `0.11.1`, a failing unprivileged user-namespace probe, and `apparmor_restrict_unprivileged_userns=1`; the outer marker check passed. It changed no host policy. All runtime probes were unselected and skipped. This is current-head suite evidence only; it does not resolve stable Codex `namespace_setup`, prove all-child isolation, or qualify a deployment. See the [sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52803653354.json).

Manual run [52808083328](https://github.com/vypdev/habitat/actions/runs/52808083328) verified code-and-test head `f3ecaf513e9176d68b7954dd8cef4234c8d6ce6c` on native Linux x86_64 / Python 3.11: 297 tests, 296 passed, one macOS-only skip, 3.038 seconds. The read-only host/Bubblewrap preflight completed; all optional Codex, alpha, OpenSSH, license, HA, ARM64 Compose, and VM-host probes were skipped. No provider authentication, model catalog, inference, HA request, or household data was used. This is suite evidence for the code-and-test commit only; it does not qualify child isolation or either deployment. The later commit that records this result changes documentation only.

Manual run [52812101332](https://github.com/vypdev/habitat/actions/runs/52812101332) verified the exact current PR head `43286996570c66cb948179e112d9579c95d487e8` on native Linux x86_64 / Python `3.11.17`. The standard suite ran 297 tests: 296 passed and one macOS-only raster test was skipped, in 2.370 seconds. Read-only Bubblewrap/user-namespace and host-capability inventory steps completed; optional runtime and deployment probes were skipped. No provider authentication, model catalog, inference, HA access, household data, or external provider request occurred. This confirms the current suite head only; it does not change the child-isolation **FAIL**, deployment **BLOCKED** states, or F0 **NO-GO**.

The three latest Linux x64 suite artifacts were added to the Codex runtime, privacy, and repository-automation evidence lists in `specs/catalog.json`. `specs/CATALOG.md` was regenerated and validated for all 13 capabilities using the three source modules previously verified against `vypdev/copilot@0876bcbccdc860a6477c6156451b56a54aa3b97f`; local Git blob hashes matched the fetched upstream files and Node `24.20.0` was used. No Copilot package, dependency, or workflow was installed or added. Repository-local catalog tooling remains an open reproducibility decision.

#### Bounded timeout diagnostic plan

- **Hypothesis:** the one timeout came from a delayed or stuck stage inside the synthetic Linux Landlock child; the earlier test did not preserve its last safe checkpoint, so the exact stage is unknown.
- **Change:** keep the 15-second timeout and all sandbox controls unchanged. On timeout, report only an allowlisted report phase/result, counts of true checks, and stdout/stderr byte counts. Retain no output contents, paths, or environment values.
- **PASS:** the native Linux x64 standard suite exits 0, including this child test.
- **FAIL/BLOCKED:** if the same test times out again, record the projected phase and counts, mark this runner path **BLOCKED** after the second equivalent timeout, and stop. A maintainer will need a dedicated Linux x64 host/VM owner to inspect the specific stage and runner resource/kernel conditions without relaxing namespaces, AppArmor, firewall, or privileges. No third identical run is planned.

### Offline authenticated-turn finalization regression

The hypothesis was that the previously observed post-turn auth-copy status failure short-circuited before the probe sent stdin EOF to App Server, so it could not record SSH clean-close evidence or attempt auth-copy removal. The probe now defers that status error until it has attempted SSH closure and the auth-copy cleanup/status path; it still reports the original status failure and does not turn the earlier integrated result into a pass. Cleanup attempts `rm -f` on the fixed synthetic auth-copy path even if the preceding status read fails, then checks for `absent`.

The protocol probe also verifies the ordered five-tool inventory and canonical schema SHA-256 against the versioned F0 lock before sending `thread/start`. An extra tool or schema change now aborts before any dynamic tool is exposed. A focused adversarial regression covers an injected `publish_model` entry and modified schema description. Its synthetic stream reader can also send a correlated `turn/interrupt` after the first matching delta and wait for terminal `interrupted`; a local fake stdio server test checks the request identity, acknowledgement, and terminal status without a model or provider.

The focused regressions inject the same bounded empty-Docker-read failure and verify the sequence `inspect → SSH close → auth cleanup`, with the original error preserved; reject tool-list/schema drift before projection; and simulate a matching stream delta followed by a correlated interrupt acknowledgement and terminal `interrupted` event. Command: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_openssh_app_server_protocol_probe.py` from `spikes/f0/`; 23/23 passed on Darwin `27.3.0` ARM64 / Python `3.14.6`. The cancellation test uses a local fake stdio server and is not live App Server, model-stream, grant-revocation, or deployment evidence. These tests do not observe a live SSH close, inspect a real auth copy, qualify auth cleanup, or establish runtime route denial. The earlier integrated turn remains **FAIL**, no inference was repeated, both deployments remain **BLOCKED**, and F0 remains **NO-GO**.

### Current-head Linux x64 synthetic suite (2026-12-30)

Manual `workflow_dispatch` run [52828731294](https://github.com/vypdev/habitat/actions/runs/52828731294) checked out exact PR head `d1c1f14762cf8f1fbf43f3c6436275dada7987aa` and passed the standard-library suite on the `vypdev` Linux x86_64 runner with Python `3.11.17`: 300 tests, 299 passed, and one macOS-only raster test skipped, in 2.830 seconds. The read-only host inventory reported kernel `7.0.0-48-generic` and Landlock ABI 8; it installed no policy. All optional Codex, OpenSSH, HA, and deployment probes were skipped. No provider authentication, model catalog, inference, HA access, or household data was used. Runner process egress was not isolated. This is suite and target-identity evidence only: child isolation remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52828731294.json).

The artifact was added to the Codex runtime, security/privacy, and repository-automation evidence lists in `specs/catalog.json`. `specs/CATALOG.md` was regenerated and validated for all 13 capabilities with the three generator modules verified byte-for-byte against `vypdev/copilot@0876bcbccdc860a6477c6156451b56a54aa3b97f`, using Node `24.20.0`. No generator dependency or workflow was added to Habitat; repository-local reproducible catalog tooling remains open.
