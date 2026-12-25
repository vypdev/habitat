# ADR-020 — Fixed geometry compiler

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Geometry reconstruction and compiler](../../specs/geometry-compiler.md)

## Context

Repeatable assets and architectural exports need a bounded, reproducible compilation pipeline.

## Decision

Compile from validated model data with a fixed procedural compiler. An optional headless Blender worker may run fixed audited scripts.

## Consequences and verification

Verify outputs against the manifest and keep agent-generated executable code outside the compiler. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.

The F0 spike parses tagged synthetic vector PDFs, calibrates their points,
reconstructs the semantic model, and compiles both baseline and modified
models to deterministic GLBs. Separate synthetic ground truth matches 121
numeric values per model with 0.0 m maximum error and matching topology.
Internal checks cover stable IDs, shared-instance meshes, metric dimensions,
the Z-up to glTF Y-up root transform, inverse picking, and valid GLB 2.0
structure for both outputs. Khronos's browser-local validator 2.0.0-dev.3.10
reported zero issues for the baseline GLB; the modified output has internal
validation only. One offline ARM64 run on OrbStack measured the synthetic
vector and compiler path. This remains a fixture spike, not evidence for a
production compiler or deployment package; see [F0
validation](../f0-validation.md#geometry-extraction-and-compilation).
