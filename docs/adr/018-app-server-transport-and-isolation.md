# ADR-018 — App Server transport and isolation

- Status: Proposed; F0 isolation gate pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Security and privacy](../../specs/security-and-privacy.md)

## Context

The embedded agent processes sensitive sources and must have permission only for the current modeling task.

## Decision

Use private stdio for App Server control, official authentication,
a scoped local architectural broker, and grants per turn. Isolation
requires a verified process environment, filesystem, network, and IPC
boundary.

## Consequences and verification

Keep the agent disabled until the [F0 isolation gate](../../specs/security-and-privacy.md#f0-isolation-gate) passes for that deployment target. Qualify Supervisor/HAOS and standalone separately. No passing evidence is recorded yet. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
