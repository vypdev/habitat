# ADR-018 — App Server transport and isolation

- Status: Proposed; F0 isolation gate pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Security and privacy](../../specs/security-and-privacy.md)

## Context

The embedded agent processes sensitive sources and must have permission only for the current modeling task.

## Decision

Use stdio for App Server, official authentication, a verified runtime sandbox, and scoped grants per turn.

## Consequences and verification

Require real denial checks on each deployment target before enabling the embedded agent. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
