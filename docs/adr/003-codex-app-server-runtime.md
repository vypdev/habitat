# ADR-003 — Codex App Server runtime

- Status: Proposed; F0 proof of concept pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md)

## Context

Habitat needs conversation, planning, and tool execution without building a separate agent loop.

## Decision

Codex App Server is the initially selected runtime, subject to F0 qualification. Habitat manages lifecycle and domain authorization. App Server owns its internal execution loop. Typed internal MCP calls produce proposals for human review.

## Consequences and verification

Pin and verify the protocol, deployment behavior, and account eligibility during F0. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
