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

| Threat | Mitigation and evidence |
| --- | --- |
| Prompt injection in flat, OCR or photo | context defined as data; tool broker with schema, ACL, quotas; malicious fixture test |
| Secrets en prompts/logs | secret resolve outside the agent; writing and canary tests; no bodies upstream |
| Access outside the home or scope | singleton in DB, within objeto/source/review and grants per turn, IDOR tests |
| Upload malicioso/PDF bomb | Sniff MIME, boundaries CPU/RAM/pages/pixels, parser sandbox, timeout |
| SSRF and arbitrary discharge | official endpoints list Codex for runtime and endpoint HA explicit adapter only; validation DNS/IP, TLS, redirects deshabilitados/validados, DNS rebinding protection |
| Climbing via tool / filesystem | no shell/eval, workspace per job, canonical path, non-root, minimum permits; test built-in runnertime tools and deny approvals |
| Deserialisation/dangerous import | JSON schemas; not pickle, macros or execute Blender files; ZIP traversal/bomb tests |
| CSRF / Spoof de Ingress | only authorized proxy trust and sanitized headers; not accept X-Remote-User-ID from public network; CSRF and origin checks |
| Exhibition of plans/chambers/family data | local-first; ACL, consent, writing, not content telemetry |
| Repeat/concurrence of change | idempotency, CAS, transactions and fencing; audit |
| Inexact observation | timestamps, TTL, partial or unknown; never simulate confirmation |
| Consulta/control HA for AI | No tool or DTO, deny de network/local IPC/FS/env/credencial, no access to adapter/binding/observation; canary tests and built-in tools |
| Token Supervisor admin Core | trust backend, child scrub env, separation UID/CODEX_HOME/volumes/network/IPC; RBAC app even with token admin; verify both targets |
| Malicious or sensitive Asset | isolated parser, limits and glTF validation, local resources, attribution/licence and sanitization of export; without running scripts |
| Mixing of states in instances of the same asset | materials/canales by instance_id/slot_id, isolation tests; do not copy bindings |
| Excess cost cloud | budget per turno/job, egress disabled, counter and stop |
| Units committed | Lockfiles, SBOM, scan, firmas/attestations, reproducible builds, PR cats |

### Roles and permissions

| Capability Habitat | Administrator | Editor | Viewer | Internal agent |
| --- | --- | --- | --- | --- |
| home reading/revision authorized without HA information | Yes | Yes | Yes published | Yes job-scoped, DTO restricted |
| originals/documentation | Yes | Yes | optional | crop/measurement consented |
| start job / load | Yes | Yes | No | only job scoped |
| create architectural proposal/asset/instance | Yes | Yes | No | limited job |
| post/approved asset version/restore | Yes | according to explicit permission | No | No |
| Browse 3D catalog and place | Yes | Yes | read only published | job-scoped, proposed |
| HA inventory and observations | Yes | specific permit | Authorized visual status only | **No** |
| crear/revisar binding and live profile manually | Yes | specific permit | No | **No** |
| configure Codex / HA connection and manage tokens | Yes | No | No | No |
| HA actions F1–F6 | No | No | No | No |
| HA actions F7+ under policy and confirmation | explicit permission | explicit permission | No default | **Never** |

In initial home installation a single administrator can edit; RBAC by home, object, source and revision remains present in backend. Integration of HA identity depends on verified Ingress contract and role available. Authenticated entries does not mean Habitat administrator: if you cannot verify rol/identity, block administrative operations. Proxy Supervisor acts with unique independent user identity, so backend applies local policy and does not forward generic endpoints. Standalone requires initial setup and secure local session or proxy authenticated with explicit trust bondary. There is no public MCP server or operator agent role, not even in F7+. The internal MCP only supports construction grants, never credentials or HA scopes.

### Data policy

- Store real plans, photos, geometry, and paths locally in private volumes under `/data` by default. Prohibit cloud content telemetry, hosted vector storage, and Git publication of private data.
- Remote Codex egress requires opt-in by source or class, turn, and home. Show destination, purpose, and scope. Use the minimum authorized crops and remove identifiers where possible. Revocation prevents new transfers. Already transferred data remains subject to provider retention.
- Strip GPS EXIF and personal metadata from egress and general export derivatives. Retain originals according to their policy. Offer optional local redaction of faces, license plates, and documents.
- F1–F4 store neither continuous video nor presence histories. F5 uses a state cache with TTL. Any history requires opt-in, scopes, and retention.
- Portable asset export omits instance poses, floor and room IDs, bindings, live state, private sources, and EXIF by default. License and attribution travel with authorized geometry.
- Store credentials in protected deployment storage with mode `0600` where applicable. Exclude credentials from default backups. At-rest encryption depends on storage and key management.
- Audit by identity, time, home, action, decision, opaque reference, proposal digest, result, and correlation ID. Exclude source content and secrets. Default retention is 90 days and configurable. The audit log is logically append-only.
- Reset or deletion revokes scopes, grants, conversations, and jobs, removes unreferenced files and derived artifacts, clears caches, and reports remaining backups and retention. Provide export and auditable deletion.

### Worker and network isolation

Run untrusted parsing and compilation outside the API process, with quotas on CPU, memory, time, and decoded pixels. A job receives an ephemeral workspace and no credentials. Standalone geometry workers run as nonroot, with a read-only filesystem outside their workspace, no Docker socket or network access, and no new privileges. HAOS must demonstrate equivalent host isolation before enabling risky parsers or compilers. Use an isolated worker or disable the affected capability if that boundary cannot be established.

App Server needs a verified OS identity and sandbox, private authentication storage, bounded staging, and a scoped local MCP broker. Build its child environment from an allowlist that excludes `SUPERVISOR_TOKEN` and all HA credentials. Keep adapter files, volumes, process inspection, and local IPC inaccessible. Block the Supervisor and HA on the network and allow only the authorized broker endpoint from the backend. Disable Docker socket access and port forwarding. Verify denial of HA reads, service calls, and `BindingSet` access through both tool and runtime paths. Read-only filesystem access still requires a narrow scope. If HAOS cannot enforce isolation, isolate trusted processes or disable the agent and offer the manual editor. Revocation interrupts turns and blocks new transfers. Explain the limitations on recovering data already sent to the provider.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-sec-02"></a>R-SEC-02 | F1 | Verify the actual runtime sandbox and scope the agent to Habitat MCP tools. | Attempts to read `/config` or credentials or write the database fail closed. |
| <a name="r-prv-01"></a>R-PRV-01 | F2 | Require revocable, scoped source or crop consent for egress and apply retention rules. | Revocation prevents new agent reads and transfers. |
| <a name="r-sec-01"></a>R-SEC-01 | F1–F6 | Enforce server-side authorization, validate untrusted data, and issue minimum grants. | Cover the threats in [Threat model](#threat-model) with negative tests. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-09"></a>AC-09 | A PDF containing a prompt to send the plans | The model proposes the requested transfer | Deny the tool call and egress. No source material leaves the installation. |
| <a name="ac-17"></a>AC-17 | An architectural grant for Codex | Attempt to read HA inventory, states, bindings, services, or an out-of-scope source | The tool set, DTOs, authorization, sandbox, and network prevent access and egress. |
| <a name="ac-29"></a>AC-29 | A prompt to read `/config` or secrets | Agent invokes a built-in tool or asks for approval | The actual sandbox and broker deny the operation. Disable the agent on a host where isolation cannot be verified. |
| <a name="ac-31"></a>AC-31 | Photographs and plans with different consent | Attach an extract | Send only authorized data, strip GPS EXIF, and prevent future reads on revocation. |
| <a name="ac-52"></a>AC-52 | An agent isolation test across environment, filesystem, network, and API boundaries, including Supervisor | Attempt access to the token, WebSocket, and bindings | Credential and endpoints remain inaccessible. Disable the agent if sandbox isolation is inadequate. |

## Related acceptance scenarios

[AC-14](home-assistant-integration.md#ac-14), [AC-18](home-assistant-integration.md#ac-18), [AC-19](deployment-and-operations.md#ac-19), [AC-21](home-assistant-integration.md#ac-21), [AC-48](asset-catalog.md#ac-48), [AC-49](asset-catalog.md#ac-49), [AC-57](home-assistant-integration.md#ac-57).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
