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

Repository automation is deferred. Do not configure `vypdev/copilot`,
install its tooling, copy generated workflows or issue forms, or add
CI/CD, release, or issue automation during documentation and F0.
Existing references to Copilot's specification layout describe
documentation format only.

Future automation requires separate maintainer approval. Candidate checks
include backend tests, frontend verification, app packaging, and security
checks where a ruleset requires them. Before configuring protection,
verify exact check names and the proposed toolchain, including Python,
Node, pnpm, parser and container versions, and AMD64/ARM64 builds.
Later packaging and publishing may require locked dependencies, SBOM,
provenance, an image published by digest, verified smoke checks, and
rollback evidence. Keep credentials and household data out of public
verification and dependency installation. Use isolated execution for
untrusted pull request code.

The source proposed production on `master` and development on
`develop`. Beyond the current `master` branch, branching and release
policy remain proposals. No workflow, branch, issue, release, or
dependency is introduced by this specification.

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

## Related acceptance scenarios

[AC-24](deployment-and-operations.md#ac-24).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
