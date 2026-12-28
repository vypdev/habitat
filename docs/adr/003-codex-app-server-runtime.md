# ADR-003 — Codex App Server runtime

- Status: Proposed; partial host proof, target qualification pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md)

## Context

Habitat needs conversation, planning, and tool execution without building a separate agent loop.

## Decision

Codex App Server is the initially selected runtime, subject to F0 qualification. Habitat manages lifecycle and domain authorization. App Server owns its internal execution loop. Typed internal MCP calls produce proposals for human review.

## Consequences and verification

Pin and verify the protocol, deployment behavior, and account eligibility during F0. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.

The host-only F0 probe has now verified private stdio initialization, official
ChatGPT authentication, an eligible model turn with streamed deltas, and thread
recovery after restarting App Server. The first run did not produce a terminal
cancellation status within its probe window. A later authenticated run under
the experimental `f0-isolation` profile passed account/model checks, streamed
six deltas, recovered one completed turn after process restart, and observed
terminal cancellation status `interrupted`. No delta arrived before the
interrupt in that cancellation run. The official npm version history lists Linux
ARM64 and x64 variants for the pinned CLI release, and the upstream package
build script declares musl targets for both. A registry review on 2026-12-25
also found stable `0.180.0`. A disposable Linux ARM64 container installed the
exact npm package through a registry-only proxy, but `codex --version` exited 1
without stdout before App Server startup or protocol initialization. A further
approved repeat produced the same result; the failure classification remains
unresolved and the project pin has not changed. Target isolation,
license-notice review, and deployment qualification remain open. See [F0
validation](../f0-validation.md). This evidence does not change the proposed
status of this ADR.

An initial stable `0.180.0` no-auth/no-model MCP-child probe passed selected
typed-tool and Landlock/seccomp checks on OrbStack ARM64. A later batched
initialize/initialized attempt exited with zero JSON messages. The probe now
waits for the initialize response before sending `initialized`, and a
synthetic regression verifies this order. Three corrected runs passed startup
and the five-tool MCP-child slice; the older batched method had both a pass
and a failure. This supports probe sequencing as a factor but does not prove a
specific runtime cause. These remain selected no-model probes, not complete
built-in or deployment qualification.
Two passing runs reported `mcp_spawn_failure` only through a legacy broad
whole-line classifier. The latest run used JSON-field-separated classifier v2
and found no diagnostic categories; because prior raw logs were discarded,
the legacy labels remain uncorroborated and unresolved.
Earlier native x64 comparisons failed at MCP status before child evidence, and
the unwrapped child probe opened a synthetic auth copy. Follow-up alpha and
stable x64 probes passed the test-only Landlock/seccomp MCP-child wrapper after
the workflow selected `/usr/bin/python3`; stable `0.180.0` exposed the exact
five-tool catalog and passed the wrapper checks. This confirms the earlier
wrapped handshake failure was caused by child interpreter selection in that
probe configuration. The no-wrapper handshake and nested Bubblewrap failures
remain distinct. The ARM64 and x64 wrapper results do not qualify all built-ins,
descendants, or a Habitat deployment, so they do not change the provisional
runtime pin. See the
[stable ARM64 result](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json)
and [x64 comparison](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json),
plus the [successful stable x64 wrapper result](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).

A later native x64 test-only Bubblewrap MCP probe repeated the standalone
`bubblewrap 0.11.1` synthetic marker pass, but the pinned alpha App Server
failed before returning tools or a child report. It used no authentication,
model selection, inference, or HA. The runner did not enforce process-level
egress isolation. This adds no runtime qualification and does not change the
provisional pin. See the
[Bubblewrap-mode result](../../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).

A later native x64 manual dispatch passed 166/167 standard-library tests with
one macOS raster skip. Its standalone Bubblewrap 0.11.1 marker control passed,
but the exact direct launcher exited 127 without a child report. The pinned
alpha App Server again failed MCP startup with zero tools and no child report.
The direct probe did not capture stderr, so the exit cause is unknown. It used
no authentication, model, inference, or HA; temporary state was cleaned and
runner process egress was not isolated. This remains failed diagnostic evidence,
not an App Server or child-isolation pass. See the
[run 52119324812 result](../../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
The next manual run `52121501710` passed 168/169 standard-library tests with
one macOS raster skip. Bubblewrap 0.11.1 passed its standalone marker control,
but the direct launcher still exited 127. The probe emitted only
`bwrap_error_unclassified` and a 195-byte count, then removed stderr; the
App Server step was skipped. No auth, model, inference, or HA was used. This
leaves the native x64 MCP-child boundary unqualified. See the same artifact and
[run 52121501710](https://github.com/vypdev/habitat/actions/runs/52121501710).
The next dispatch `52122540332` passed 169/170 tests with one macOS skip, but
the direct launcher again exited 127 with `bwrap_error_unclassified` and a
195-byte stderr count. The added namespace and payload-exec matchers did not
identify it, and App Server was skipped. No auth, model, inference, or HA was
used. The native x64 child boundary remains unqualified. See the same artifact
and [run 52122540332](https://github.com/vypdev/habitat/actions/runs/52122540332).

The exact pinned binary generated a focused experimental schema overlay with
`app-server generate-json-schema --experimental`. It defines a named
`thread/start.permissions` selector and reports the active permission profile.
A synthetic local `f0-isolation` profile denied direct command probes for
filesystem, auth storage, process visibility, loopback network, and Unix IPC.
That result is limited to direct `command/exec` on the macOS developer host;
the authenticated lifecycle later confirmed the profile remained active and
the tool child could not open the temporary auth file. That turn had no broker
registered and does not establish a broker-only model turn or target
qualification. Keep the experimental profile provisional until adversarial
live-turn and deployment checks pass. See the [schema
hashes](../../spikes/f0/schemas/experimental/README.md) and [probe
result](../f0-validation.md#codex-app-server-runtime).

A separate direct App Server MCP probe under the same profile confirmed the
five synthetic broker tools but found the stdio MCP child could open a
synthetic copy of the Codex auth file. No contents were read. This fails
auth-storage isolation for that process path, so the lifecycle pass does not
qualify use of stdio MCP in an Agent Worker. The runtime remains provisional
and the agent stays disabled pending a verified boundary for all children.

A later native x64 no-auth/no-model run connected the pinned App Server to
the exact five synthetic MCP tools through a test-only Landlock/seccomp child
wrapper. The child report observed ABI 8 and selected auth, filesystem,
process, network, IPC, Docker-socket, and HA-token-name denials with reachable
local HTTP and Unix-socket controls. This does not resolve the earlier
unwrapped auth-file leak or qualify all built-ins, descendants, or a Habitat
deployment, and it does not change this ADR's proposed status or runtime pin.
See the [sanitized x64 result](../../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json).

Manual stable `0.180.0` run [52188851418](https://github.com/vypdev/habitat/actions/runs/52188851418)
then tested a fixed synthetic `ACCESS_TOKEN` marker in the App Server
environment. The direct built-in `command/exec` child and its attempted
grandchild retained that environment name; the grandchild report was not
received. The separately launched MCP child and grandchild omitted the marker
and passed their selected checks. This is a concrete built-in environment
containment failure and does not change the proposed runtime status or pin.
See the [sanitized result](../../spikes/f0/artifacts/app-server-outer-bwrap-builtin-stable-x64-52188851418.json).

PR run [52190720987](https://github.com/vypdev/habitat/actions/runs/52190720987)
tested a temporary `shell_environment_policy.ignore_default_excludes = false`
configuration. The policy removed the synthetic token name from the tested
child and descendant environments, but both the built-in child and the MCP
child could read App Server's parent environment through procfs and observe
the marker. The filtering policy therefore does not close the environment
boundary. The standard runtime pin remains provisional; complete per-child
process isolation and the unwrapped auth-file exposure remain open. See the
[sanitized result](../../spikes/f0/artifacts/app-server-outer-bwrap-parent-env-stable-x64-52190720987.json).

PR run [52191539722](https://github.com/vypdev/habitat/actions/runs/52191539722)
requested the stable `readOnly` sandbox for the direct built-in `command/exec`
child inside the outer test boundary, but no child report returned. The
unwrapped synthetic MCP child still read the parent App Server environment.
Because the RPC error was not safely classified in that run, no cause is
inferred. The probe now records a fixed error category for the next run. This
is not evidence that the normal Codex sandbox fails or passes; isolation
qualification remains **FAIL**. See the
[sanitized result](../../spikes/f0/artifacts/app-server-outer-bwrap-readonly-stable-x64-52191539722.json).

PR follow-up [52192171079](https://github.com/vypdev/habitat/actions/runs/52192171079)
passed 213/214 tests with one macOS-only skip. The `readOnly` direct command
returned a typed RPC result, but there was no parseable child report and no RPC
error object. The synthetic MCP child still read the App Server parent
environment through procfs. The child-report cause remains unknown; this run
does not qualify the runtime. See the
[sanitized diagnostic](../../spikes/f0/artifacts/app-server-outer-bwrap-readonly-diagnostic-stable-x64-52192171079.json).

PR run [52193435023](https://github.com/vypdev/habitat/actions/runs/52193435023)
passed 215/216 tests with one macOS-only skip. A pre-exec `PR_SET_DUMPABLE=0`
launcher did not prevent procfs access after Node startup; the MCP child still
saw the synthetic marker. Linux `execve` resets dumpability for an ordinary
executable. The direct command result again had no parseable child report, so
the runtime remains provisional. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-predumpable-stable-x64-52193435023.json).

PR run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790)
passed 214/215 tests with one macOS-only skip. Stable Codex `0.180.0`
initialized, but its `readOnly` built-in command result had exit code 1 and
stderr categorized as `sandbox_setup`. `thread/start` did not yield an
ephemeral thread, so the registered nested-Bubblewrap MCP child never reached
status or tool-call. The thread-start cause remains unknown. This keeps the
stable runtime's child isolation unqualified; no provider auth, model listing,
inference, or HA was used. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52195303790.json).

Follow-up PR run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081)
passed 215/216 tests with one macOS-only skip. Delaying the synthetic auth
file allowed `thread/start` to succeed, but stable `0.180.0` still returned a
failed `readOnly` built-in command and did not report the nested MCP server
connected. No MCP tool-call or child report was received; the launcher cause
remains unknown. Runtime child isolation is still unqualified. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52197334081.json).

PR run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313)
received MCP status `failed` after the ephemeral thread started. This probe
version did not inspect the schema's `toolsError` field or count object-shaped
tool catalogs, so it could not safely identify the startup cause. The direct
child and overall runtime remain **FAIL / unqualified**. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198108313.json).

PR run [52198666296](https://github.com/vypdev/habitat/actions/runs/52198666296)
reported MCP status `failed`, a nonempty `toolsError`, and zero tools. Its
fixed category remained `other_or_unspecified`, so no cause or child report
was established. The direct `readOnly` command continued to fail with
`sandbox_setup`; worker isolation remains **FAIL**. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198666296.json).

PR run [52199328150](https://github.com/vypdev/habitat/actions/runs/52199328150)
recorded only `bubblewrap` and `namespace` markers for the failed direct
command. The MCP row was `failed` with zero tools, and its nonempty
`toolsError` carried only a `connection` marker, still categorized
`other_or_unspecified`. No child report or tool-call occurred; runtime and
worker isolation remain unqualified. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52199328150.json).

PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760)
passed a separate stable `0.180.0` MCP-child slice with all five synthetic
tools and selected boundary checks. The Codex built-in `readOnly` command
still failed with `namespace_setup`, so the runtime's complete child-isolation
gate remains **FAIL**. No auth, model, inference, or HA was used. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).

Follow-up PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
observed AppArmor enabled with user-namespace restriction `1`; host `unshare`
failed while system Bubblewrap and the custom MCP child passed. The active
profiles were unreadable, so this does not establish why the built-in command
failed `namespace_setup`. Runtime child isolation remains **FAIL**. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

PR run [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) found that stable Codex `0.180.0`'s standalone `codex sandbox -- /usr/bin/true` and App Server built-in `readOnly` child both fail with safe `namespace_setup` markers and no child report. Its nested MCP status reported failure with zero tools, while direct system Bubblewrap and the custom MCP wrapper passed selected controls. The failure cause is not established, and the complete runtime child-isolation gate remains **FAIL**. No auth, model, inference, or HA was used. See the [sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json).

A manual native Linux x64 inventory run installed stable `0.180.0` from the
committed npm lock with Node `24.20.0` and npm `11.19.0`. It verified the
installed wrapper and Linux x64 package manifests, checked all 38 packaged
source-manifest hashes, and recorded hashes for the bundled voice notice and
seven license files. Both npm package manifests declare Apache-2.0. This
improves exact package evidence but is not a license reconciliation or
redistribution approval; the base image, other platform bundles, and final
shipping notices remain open. It does not change the proposed runtime status
or resolve the isolation and deployment gates. See the [sanitized inventory](../../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52309947557.json).
