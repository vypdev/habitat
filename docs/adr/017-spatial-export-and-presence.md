# ADR-017 — Spatial export and optional presence

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Spatial export and future presence](../../specs/spatial-export.md)

## Context

A future positioning consumer needs metric topology independently of rendering and model authoring.

## Decision

Export the semantic graph, obstacles, and confirmed anchors from a published revision. Keep a BLE positioning service independent and opt-in.

## Consequences and verification

Benchmark future positioning with held-out consented data. Keep sensitive identifiers outside general exports. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
