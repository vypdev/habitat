# ADR-007 — Observe before introducing device actions

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

Device actions introduce physical effects and require a distinct authorization and reconciliation boundary.

## Decision

F1–F6 MUST NOT perform Home Assistant writes. Only separately approved, explicit human actions may enter scope in F7+. The embedded agent and simulation remain unable to control devices in every phase.

## Consequences and verification

Verify zero Home Assistant writes in F1–F6 and use separate acceptance evidence for human actions. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
