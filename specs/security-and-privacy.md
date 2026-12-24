# Security and privacy

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-privacy-operations
- Owners: Habitat maintainers (proposed)
- Scope: Threats, roles, data consent, credential isolation, and worker confinement.
- Required review gates: Security and privacy, architecture, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Codex agent contract](agent-contract.md), [Deployment and operations](deployment-and-operations.md), [Home Assistant integration](home-assistant-integration.md).

Related decisions: [ADR-006](../docs/adr/006-local-first-data-isolation.md), [ADR-012](../docs/adr/012-deployment-identity-and-rbac.md), [ADR-026](../docs/adr/026-supervisor-admin-token-isolation.md).


## Security and privacy controls

### Threat model

| Threat | Required controls and planned evidence |
|---|---|
| Prompt injection in a plan, OCR text, or photograph | Treat content as untrusted evidence. Enforce tool schemas, authorization, scope, and quotas at the broker and data boundary. Verify with synthetic fixtures. |
| Secrets in prompts or logs | Resolve credentials outside the agent. Redact logs, errors, and diagnostic exports. Verify that synthetic secret markers are absent. |
| Access outside the home or grant | Enforce single-home scope and authorize each object, source, revision, and turn. Verify denial for unauthorized object references. |
| Malicious or oversized upload | Validate detected media type, bound CPU, memory, pages and pixels, and isolate parsers with deadlines. |
| SSRF or unauthorized egress | Allow only approved Codex endpoints in the runtime and explicitly configured HA destinations in the trusted adapter. Validate DNS, IP, and TLS policy and constrain redirects and rebinding. |
| Privilege escalation through tools or files | Authorize narrow job workspaces, validate canonical paths, run without elevated privileges, and deny shell, eval, and privilege approvals. Verify confinement of built-in runtime capabilities. |
| Unsafe deserialization or import | Validate schemas and archives. Deny unsafe pickle deserialization, macros, executable imports, archive traversal, and resource exhaustion. |
| CSRF or forged Ingress identity | Trust identity headers only from the verified proxy. Check origins and protect mutations against CSRF. |
| Disclosure of plans, cameras, or household records | Store data locally by default. Require scoped authorization, consent, and redaction. Exclude content from telemetry. |
| Duplicate or concurrent writes | Apply idempotency, compare-and-swap, transactions, fencing, and auditing. |
| Incorrect or stale observations | Preserve observation timestamps and quality. Separate unknown from zero and estimated state from observed confirmation. |
| Agent access to Home Assistant | Deny access through tools, DTOs, credentials, environment, filesystem, process inspection, network, and IPC. Verify on both deployment targets. |
| Privileged Supervisor Core proxy credential | Confine the credential to the trusted adapter. Enforce Habitat RBAC independently of proxy authority. Verify real credential isolation. |
| Malicious or sensitive 3D asset | Isolate parsing, validate glTF, bound resource usage, and check provenance, license, and export sanitization. Never execute embedded scripts. |
| Shared asset mixes state across instances | Scope mutable material and visual channels by instance and slot. Test isolation and verify that duplication never copies bindings. |
| Unplanned inference cost | Disable egress by default. Apply turn and job budgets and stop at limits. |
| Compromised dependencies | Plan lockfiles, SBOM, scanning, attestations, reproducible builds, and review gates for later delivery. |

### Roles and permissions

| Habitat capability | Administrator | Editor | Viewer | Embedded agent |
|---|---|---|---|---|
| Read architectural home or revision data | Authorized | Authorized | Published only, within scope | Job-scoped architecture DTOs |
| Read original evidence | Authorized | Authorized | If explicitly authorized | Consented crops or measurements within scope |
| Start jobs or upload sources | Authorized | Authorized | No | Actions within an existing job grant |
| Propose architecture, an asset, or a placement | Authorized | Authorized | No | Job-scoped proposal |
| Publish, approve an asset revision, or restore | Authorized human | Explicit permission required | No | No |
| Browse catalog and place assets | Authorized | Authorized | Published catalog only | Job-scoped read or proposal |
| Read Home Assistant inventory or observations | Authorized | Explicit permission required | Authorized visual projection only | No |
| Confirm or review a manual binding or behavior profile | Authorized human | Explicit permission required | No | No |
| Configure Codex or Home Assistant and manage credentials | Authorized human | No | No | No |
| Invoke Home Assistant writes in F1–F6 | No | No | No | No |
| Invoke separately approved F7+ actions | Explicit human approval and permission | Explicit human approval and permission | Denied by default | No |

Enforce role-based access control (RBAC) in the Habitat backend for the
home, objects, sources, and revisions. Ingress authentication alone gives
no Habitat administrative authority. If role or identity verification
fails, deny privileged operations. The Supervisor Core proxy has its own
privileged identity, so Habitat MUST apply its own policy before using it.
Standalone requires a secure local session or a verified authenticated
proxy. The embedded agent has no operator role and the internal MCP broker
accepts architectural grants only.

### Data policy

- Store real plans, photos, geometry, and paths locally in private volumes under `/data` by default. Prohibit cloud content telemetry, hosted vector storage, and Git publication of private data.
- Remote Codex egress MUST require explicit, revocable consent scoped to the home, source or source class, and turn. Show the destination, purpose, and scope. Release only the minimum authorized material and redact identifiers where possible. Revocation interrupts affected turns, revokes grants, and prevents new reads and transfers. Provider retention still applies to already transferred data.
- Strip GPS EXIF and personal metadata from egress and general export derivatives. Retain originals according to their policy. Offer optional local redaction of faces, license plates, and documents.
- F1–F4 store neither continuous video nor presence histories. F5 uses a state cache with TTL. Any history requires opt-in, scopes, and retention.
- Portable asset export omits instance poses, floor and room IDs, bindings, live state, private sources, and EXIF by default. License and attribution travel with authorized geometry.
- Store credentials in protected deployment storage with mode `0600` where applicable. Exclude credentials from default backups. At-rest encryption depends on storage and key management.
- Audit by identity, time, home, action, decision, opaque reference, proposal digest, result, and correlation ID. Exclude source content and secrets. Default retention is 90 days and configurable. The audit log is logically append-only.
- Reset or deletion revokes scopes, grants, conversations, and jobs, removes unreferenced files and derived artifacts, clears caches, and reports remaining backups and retention. Provide export and auditable deletion.

### Worker and network isolation

Run untrusted parsing and compilation outside the API process. Bound CPU,
memory, time, and decoded pixels. Provide an ephemeral job workspace without
credentials. Standalone geometry workers MUST run without elevated
privileges, network access, or a Docker socket, and MUST have read-only
filesystem access outside the workspace. Demonstrate equivalent controls on
HAOS before enabling the relevant workers.

### F0 isolation gate

Habitat MUST enforce the following controls for App Server and its child
processes. Test the effective controls on Supervisor/HAOS and standalone
Compose before enabling the embedded agent on either target. Use an
authorized qualification environment with synthetic data.

- Construct the agent environment from an explicit allowlist. Exclude
  `SUPERVISOR_TOKEN`, legacy aliases, and all Home Assistant credentials.
  Keep official App Server authentication in separate private storage.
- Isolate filesystem, mounts, working directories, process visibility, and
  process identity. Deny access to `/config`, backend databases and
  credentials, other processes' environments, and unrelated host files.
  Deny Docker socket access, arbitrary process execution through tools, and
  forwarding paths that would bypass the sandbox.
- Restrict network access to the authorized inference and authentication
  destinations. Deny Home Assistant and Supervisor destinations. Restrict
  IPC to the authenticated architectural broker and declared control
  channels. The browser and embedded agent MUST NOT receive credentials
  or access the adapter directly. Authorized browsers may use Habitat's
  separate sanitized observation and binding interfaces. Those interfaces
  remain inaccessible to the agent.
- Accept only typed architectural calls with a valid scoped grant. Validate
  authorization, schema, source scope, draft version, and proposal semantics
  on the server. Separate approval and publication from the agent. Treat
  uploaded content as data and require explicit consent before any private
  evidence reaches an external AI provider.

Use synthetic markers and controlled fixtures to verify denial of credential
reads, service calls, inventory and binding access, unauthorized writes,
and network and IPC paths, including through built-in runtime capabilities
and attempts to influence tool calls through uploaded content. A tool list,
sandbox flag, or prompt alone is insufficient evidence. Record the pinned
runtime, host and target, checks, and observed outcomes. These checks are
pending. If any boundary cannot be demonstrated on a supported target,
the embedded agent MUST remain disabled there until maintainers approve
and verify a solution. Manual modeling remains available. Recheck the
actual Supervisor credential and adapter configuration at F5 before
enabling the native connection.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-sec-02"></a>R-SEC-02 | F0 gate; applies from F1 | The embedded agent MUST remain disabled on each target until real isolation and scoped tools are verified in F0. | Confirm denial across environment, filesystem, process, network, IPC, and broker boundaries on Supervisor/HAOS and standalone. |
| <a name="r-prv-01"></a>R-PRV-01 | F2 | Private evidence MUST NOT leave the installation for external inference without explicit, revocable source or crop consent. Enforce retention rules. | Revocation prevents new agent reads and transfers. |
| <a name="r-sec-01"></a>R-SEC-01 | F1–F6 | Enforce server-side authorization, validate untrusted data, and issue minimum grants. | Cover the threats in [Threat model](#threat-model) with negative tests. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-09"></a>AC-09 | A PDF containing a prompt to send the plans | The model proposes the requested transfer | Deny the tool call and egress. No source material leaves the installation. |
| <a name="ac-17"></a>AC-17 | An architectural grant for Codex | Attempt to read HA inventory, states, bindings, services, or an out-of-scope source | The tool set, DTOs, authorization, sandbox, and network prevent access and egress. |
| <a name="ac-29"></a>AC-29 | A prompt to read `/config` or secrets | Agent invokes a built-in tool or asks for approval | The actual sandbox and broker deny the operation. Disable the agent on a host where isolation cannot be verified. |
| <a name="ac-31"></a>AC-31 | Photographs and plans with different consent | Attach an extract | Send only authorized data, strip GPS EXIF, and prevent future reads on revocation. |
| <a name="ac-52"></a>AC-52 | A synthetic isolation fixture for the actual Supervisor/HAOS or standalone runtime | Exercise the environment, filesystem, process, network, IPC, and tool boundaries with synthetic markers | Confirm that Home Assistant credentials, state, services, and bindings remain inaccessible. Keep the agent disabled on any target that does not pass. |

## Related acceptance scenarios

[AC-14](home-assistant-integration.md#ac-14), [AC-18](home-assistant-integration.md#ac-18), [AC-19](deployment-and-operations.md#ac-19), [AC-21](home-assistant-integration.md#ac-21), [AC-48](asset-catalog.md#ac-48), [AC-49](asset-catalog.md#ac-49), [AC-57](home-assistant-integration.md#ac-57).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
