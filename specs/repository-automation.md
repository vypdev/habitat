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

Candidate CI jobs are `test`, `frontend`, `app-packaging` and optional `security` explicit rulesets; validate required check names before setting up protection. Reuse Gateway patterns, do not copy generated workflows from Copilot without installation/authority. Fix toolchain Python (decid 3.11 vs 3.12 in F0), Node, pnpm, parser and container versions; lockfiles, builds AMD64/ARM64, scan/SBOM/provenance. No credentials in dependency installation or private fixtures. Fork PR does not execute unreliable code in persistent self-hosted runners; Runners reviewed by the operator and temporary environments.

If installed vypdev/copilot: use your exact Issue Forms, SDD gate and range readiness; `master` production, `develop` development as a proposal aligned with Gateway, without force push. Workflows, tags and publication are under control of maintainer/Action. Include `.copilot/verification-prerequisites.json` only when runtimes are verified; same job must provide toolchain for credential-free verification. Do not weaken Gates to overcome bugs. Set semantic releases after actual smoke; image by digest, immutable tags and rollback tested. This specification does not authorize the creation of repo, issue, branch or release.

## Documentation deliverables

README: problem and demo with synthetic home, App and Compose installation, limitations, data policy, first home, optional native HA connection, catalog and compatibility matrix. Consumer documentation: PDF import, calibration, editor, model and export, photos, AI management, model library, instances and versions, HA bindings manuals, asset export, backups, failures and privacy. Operator: resources, limits, secure debugging, migration, credentials and network separation. Developer: architecture, ADR, contracts, testing and releases.

## Capability catalog maintenance

The [machine-readable catalog](catalog.json) assigns one primary owner to each area specification. The [generated catalog](CATALOG.md) records its status and existing evidence. For each feature, update the contract and plan an acceptance check before implementation. Record only evidence that exists.

## Related acceptance scenarios

[AC-24](deployment-and-operations.md#ac-24).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
