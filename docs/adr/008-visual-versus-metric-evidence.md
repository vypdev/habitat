# ADR-008 — Visual and metric evidence

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Evidence ingestion and photo reconciliation](../../specs/evidence-ingestion.md)

## Context

A photograph can show appearance without establishing the object's dimensions or position.

## Decision

Distinguish visual evidence, calibrated multiview reconstruction, and metric scans. Reconcile design and observed facts as separate claims.

## Consequences and verification

Retain scaling uncertainty and ask for review when measured evidence contradicts the plans. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
