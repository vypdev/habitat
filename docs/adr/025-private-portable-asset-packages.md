# ADR-025 — Private portable asset packages

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Reusable 3D asset catalog](../../specs/asset-catalog.md)

## Context

Reusable models need to move between installations without carrying household data or executable payloads.

## Decision

Use sanitized portable packages with versioned manifests, digests, licensing, and authorized dependencies. Exclude a public marketplace from the scope.

## Consequences and verification

Verify privacy exclusions, permitted licenses, safe import, and collision handling. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
