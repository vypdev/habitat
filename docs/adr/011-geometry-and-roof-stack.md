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
and compiled a deterministic two-floor GLB from the reconstructed semantic
model. Its current synthetic output preserves four room polygon floor meshes,
five opening identities and empty wall spans at those openings, sixteen stair
steps, and 3.0 m of glTF Y floor separation. Baseline and modified synthetic
plans match independent truth across 121 numeric values. The 2026-12-26
OrbStack Linux ARM64 single-fixture benchmark completed in 8.808 ms with
18,164 KiB peak RSS, 4.441 ms user CPU, and 2.238 ms system CPU; baseline and
modified GLBs remained deterministic. One current-revision
run also completed on macOS ARM64. Neither run is workload or HAOS
qualification. The bounded spike rejects concave room polygons; it did
not evaluate general PDF extraction, robust triangulation, roof topology,
native AMD64, or target packaging. These fixture results do not settle the
geometry stack choice. See [F0 validation](../f0-validation.md).
