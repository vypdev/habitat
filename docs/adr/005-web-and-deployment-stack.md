# ADR-005 — Web and deployment stack

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Editor and viewer](../../specs/editor-and-viewer.md), [Deployment and operations](../../specs/deployment-and-operations.md)

## Context

The same product needs an interactive web editor on both deployment targets.

## Decision

Use Lit, TypeScript, and Three.js. Deliver the common product as a Home Assistant app through Ingress and as a standalone Compose deployment.

## Consequences and verification

Verify browser fallbacks, Ingress, and the standalone build before release. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
