# ADR-022 — Pinned asset revisions

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Reusable 3D asset catalog](../../specs/asset-catalog.md)

## Context

Updating a design must preserve physical identity and avoid implicit changes to existing placements.

## Decision

Pin instances to immutable asset revisions and let an authorized user apply a reviewed upgrade to selected instances.

## Consequences and verification

Show geometry and slot impact. Preserve compatible bindings, and flag incompatible ones for review. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
