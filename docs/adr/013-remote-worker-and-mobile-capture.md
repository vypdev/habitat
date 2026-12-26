# ADR-013 — Remote worker and mobile capture

- Status: Partially superseded by [ADR-027](027-independent-agent-worker.md): the Agent Worker is selected for F0 design; mobile capture and other remote-worker use cases remain deferred to F7+.
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Evidence ingestion and photo reconciliation](../../specs/evidence-ingestion.md), [Deployment and operations](../../specs/deployment-and-operations.md)

## Context

Remote processing and metric mobile capture introduce deployment, privacy, and format choices beyond the initial releases.

## Decision

Defer mobile capture, exact iOS capture formats, and remote workers outside
the Codex Agent Worker contract to F7+. The independent Codex Agent Worker
placement is governed by ADR-027.

## Consequences and verification

Revisit the deferred items with platform evidence and a separate review of
data flows, formats, and workload isolation. ADR-027's selected F0 design
still requires implementation, transport selection, and target qualification.
See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence).
