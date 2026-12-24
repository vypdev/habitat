# ADR-015 — Separate live projection from geometry

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

Home Assistant state can change frequently while geometry and asset revisions remain stable.

## Decision

Keep behavior profiles, bindings, and observations separate from geometry.

## Consequences and verification

Project state through a versioned binding and profile without recompiling the scene. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
