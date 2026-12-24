# ADR-016 — Isolated simulation

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

Interactive previews need simulated state without causing physical effects or changing live observations.

## Decision

Initialize simulation from an authorized snapshot and use an isolated simulated adapter and state namespace.

## Consequences and verification

Discard simulated changes on exit and refresh live state. Simulation and the AI have no HA write path. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
