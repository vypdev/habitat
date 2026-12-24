# ADR-002 — Metric semantic model

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Single home and architectural model](../../specs/architecture-model.md)

## Context

Habitat must retain scale, provenance, semantics, stable identities, and revisions independently of the renderer.

## Decision

Use a parametric metric domain model as the canonical source and derive GLB from it.

## Consequences and verification

Validate transforms, dimensions, and semantic consistency before publication. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
