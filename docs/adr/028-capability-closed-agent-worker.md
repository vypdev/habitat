# ADR-028 — Capability-closed Agent Worker proposal

- Status: Proposed; no F0 criteria change until maintainers approve this ADR
- Date: 2026-12-30
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Security and privacy](../../specs/security-and-privacy.md), [Deployment and operations](../../specs/deployment-and-operations.md)
- Related decision: [ADR-027](027-independent-agent-worker.md)
- Supersedes: none

## Context

The product needs five typed architectural operations mediated by Core's
broker. The product does not need a general shell, arbitrary command
execution, a Worker-local MCP server, arbitrary tools, or Worker-created
processes. Stable Codex `0.180.0` remains pinned, while its tested native x64
built-in child paths fail at `namespace_setup` and other tested paths have
not established complete child isolation. Those failures do not prove
isolation and do not establish that the product needs child-capable tools.

The current security specification requires complete isolation of App Server
and every child. This proposal does not relax that requirement or reinterpret
`namespace_setup` as a security control. It asks maintainers to consider
making unsupported capabilities uncallable by construction, then proving
that denial at every reachable protocol and tool route.

## Proposed decision

Run the pinned App Server in a closed-capability profile that can invoke only
these five dynamic architectural tools, with the exact versioned schemas in
the approved worker contract. Each callback travels through App Server stdio
inside the Core-initiated pinned OpenSSH session to Core's typed broker.
Core remains responsible for authorization, DTO validation, consent, CAS,
grant expiry/revocation, proposal validation, and publication review.

The Worker profile must reject or disable shell access, `command/exec`,
Worker-local MCP servers, arbitrary tool registration, arbitrary subprocess
creation, arbitrary Core routes, and any route that bypasses the typed broker.
The SSH forced command continues to launch only the App Server stdio entry
point. No tool inventory or prompt instruction counts as enforcement.

## Qualification criteria proposed for approval

Before a maintainer adopts this profile, verify on each target:

1. The pinned runtime and exact schema inventory expose only the five
   approved dynamic tools. Adversarial protocol requests, malformed tool
   registration, direct built-in calls, local-MCP configuration, and
   prompt-influenced requests cannot reach any other capability.
2. Attempts to create a child process are denied and reported as denied;
   successful product operation does not require child processes. If any
   required feature needs a child, this proposal does not apply to it; every
   descendant must instead receive an independently enforced boundary.
3. Positive and negative controls verify the Worker environment and
   synthetic auth-file isolation, filesystem scope, PID visibility, IPC,
   network, DNS, SSRF, and egress policy. The guard is fail-closed before
   App Server startup and remains fail-closed after guard failure and
   restart. Controls must not weaken AppArmor, namespace policy, firewall
   rules, or privilege boundaries.
4. The typed broker accepts only the five schemas under one-home, grant,
   consent, expiry, revocation, CAS, and DTO limits. Hostile evidence and
   attempted direct HA access are denied; no HA credentials, routes,
   registries, device state, or services reach the Worker.
5. Standalone Compose and HAOS with a separate Linux Worker pass independently
   on real supported targets. A test-only wrapper, host-only observation, or
   synthetic unit test alone cannot qualify either deployment.

## Consequences

If approved and proven, the F0 runtime gate may evaluate effective denial of
unneeded capabilities instead of requiring those capabilities to execute
successfully. It must still prove every listed isolation boundary and the
complete product operation path. A failure to deny a route, an unexpected
tool, child creation, unguarded egress, or missing positive/negative control
is a **FAIL**. Until approval, the existing F0 gates and statuses remain in
force and the Worker remains disabled.

## Maintainer decision requested

Approve or reject this capability-closed profile and its proposed evidence
criteria before implementation changes the acceptance gates. If rejected,
retain the existing all-child isolation requirement and qualify each required
descendant instead.
