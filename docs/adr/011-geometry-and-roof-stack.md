# ADR-011 — Geometry and roof model stack

- Status: Proposed; limited fixture spike, stack choice pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Geometry reconstruction and compiler](../../specs/geometry-compiler.md)

## Context

Metric topology and mesh compilation require reproducible operations and a representation for non-flat roofs.

## Decision

Select a minimal robust geometry and triangulation stack and represent roofs with parametric planes.

## Consequences and verification

Use synthetic golden fixtures and a proof of concept before approving libraries and tolerances. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.

A standard-library fixture spike extracted the known vector/raster wall scale
and compiled one deterministic two-floor GLB. It did not evaluate general PDF
extraction, roof topology, a triangulation library, or target packaging; see
[F0 validation](../f0-validation.md). The geometry stack decision remains open.
