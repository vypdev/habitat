# ADR-004 — Local durable persistence

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [HTTP API, jobs, and revisions](../../specs/api-and-jobs.md)

## Context

Long-running modeling work and its artifacts must survive browser closure and process loss.

## Decision

Use SQLite WAL, local artifacts, and durable jobs without mandatory cloud infrastructure.

## Consequences and verification

Implement leases, fencing, transaction boundaries, artifact integrity checks, and consistent local backups. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
