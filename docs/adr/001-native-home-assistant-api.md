# ADR-001 — Native Home Assistant API

- Status: Selected in the source draft; evidence pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

Habitat needs a direct source for device state while its modeling agent has no HA access.

## Decision

Use Home Assistant Core’s native WebSocket and REST APIs from the trusted Habitat backend. Gateway remains an architectural reference rather than a runtime dependency.

## Consequences and verification

The backend owns HA authentication, registry reconciliation, subscriptions, and compatibility tests. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
