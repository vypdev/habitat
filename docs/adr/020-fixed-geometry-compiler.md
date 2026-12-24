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
