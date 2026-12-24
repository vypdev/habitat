# ADR-007 — Observe before introducing device actions

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

Device actions introduce physical effects and require a distinct authorization and reconciliation boundary.

## Decision

Keep F5–F6 read-only. Consider separately approved, explicit human actions in F7+. The embedded agent has no HA access in any phase.

## Consequences and verification

Verify zero HA writes in F5–F6 and use separate acceptance evidence for human actions. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
