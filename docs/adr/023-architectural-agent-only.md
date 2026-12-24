# ADR-023 — Architectural agent only

- Status: Selected in the source draft
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

The embedded agent needs architectural and catalog data to model the home. HA connections carry a separate authority.

## Decision

Scope Codex to architecture and catalog operations. Keep HA data, tools, and entity suggestions outside the agent. Users bind entities manually.

## Consequences and verification

Verify DTOs, tool grants, process isolation, and network denial independently of the UI. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
