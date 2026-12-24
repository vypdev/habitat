# ADR-021 — Local 3D asset catalog

- Status: Selected in the source draft
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Reusable 3D asset catalog](../../specs/asset-catalog.md)

## Context

A reusable fixture design is shared across multiple independently placed objects.

## Decision

Maintain a local catalog of definitions and revisions, with instances and visual slots separate from HA bindings.

## Consequences and verification

Reuse geometry and preserve separate identity, pose, selection, and state for each instance. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
