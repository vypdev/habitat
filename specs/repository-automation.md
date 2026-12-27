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
to run on the `vypdev` runner group from `pull_request` events. The initial
workflow `.github/workflows/f0-pr-tests.yml` runs when a PR is opened, reopened,
or marked ready for review, or when manually dispatched. It asserts native
Linux `x86_64` and sets up Python 3.11. Its runner group and labels match the
Linux test job in [`vypdev/homeassistant-gateway` CI](https://github.com/vypdev/homeassistant-gateway/blob/master/.github/workflows/ci.yml).
It has no `push`, `schedule`, release,
or issue trigger. PR jobs run only for branches in this repository; fork PRs
do not execute source on the persistent self-hosted runner. Do not configure
`vypdev/copilot`, install its tooling, or copy its generated
workflows or issue forms. Existing references to Copilot's specification
layout describe documentation format only.

The PR-triggered test suite uses synthetic fixtures, requires no secrets, Home
Assistant, or provider authentication, and makes no external network requests.
The workflow retrieves the PR source through GitHub Actions. The suite does
not qualify the Agent Worker security boundary, container isolation, packaging,
or a supported deployment. Any additional workflow capability must stay
within the maintainer's PR-only runner authorization.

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

On 2026-12-27, a manual dispatch on the current F0 branch ran the standard
library suite on native Linux `x86_64` with Python 3.14.4: 104 tests, 103
passed, zero failed, and one macOS-only raster skip in 2.091 seconds. The
selected synthetic child-boundary test passed through the Landlock/seccomp
wrapper with the complete socket-syscall deny range; this runner's ABI was not
captured. An earlier run recorded ABI 8 before the final two deny entries were
added. One successful run was excluded after its checkout SHA did not match the
reported event SHA. The workflow now sets checkout `ref` to `${{ github.sha }}`
and asserts the exact `HEAD` before tests. The
[sanitized run record](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json)
is unit-suite and selected wrapper evidence only. Automatic PR events remain
inactive until the workflow is merged into `master`.

Run [52024326169](https://github.com/vypdev/habitat/actions/runs/52024326169)
also enabled the manual startup input. On `ubuntu-runner-3`, Codex
`0.180.0-alpha.5.1` completed `initialize`/`initialized` in 261.389 ms and
exited 0 on stdin EOF. Node 24.20.0, npm 11.19.0, and Python 3.14.4 were
recorded. This single protocol result does not qualify egress, transitive
dependency reproducibility, or deployment. See the [sanitized result]
(../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json).

The latest OrbStack ARM64 F0 suite revision contains 119 tests: 118 pass and
the macOS-only raster test is skipped. The lock metadata tests cover exact
package versions, six optional platform aliases, SHA-512 integrity, and
registry host. A locked ARM64 no-network initialize-only run passed after
`npm ci`; it does not qualify native x64. The x64 workflow update has not yet
run on the current F0 head, and the automatic PR trigger is not active until
the workflow bootstrap reaches `master`.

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

## Related acceptance scenarios

[AC-24](deployment-and-operations.md#ac-24).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
