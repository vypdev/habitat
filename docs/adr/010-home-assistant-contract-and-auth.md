# ADR-010 — Home Assistant contract and authentication

- Status: Proposed; deployed evidence pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

WebSocket, REST commands, and registry permissions differ by HA version and deployment mode.

## Decision

Verify the selected HA Core WebSocket and REST contract and actual permissions for Supervisor and standalone connectivity.

## Consequences and verification

Test the compatibility matrix, credential boundaries, and cases where permissions or commands are unavailable. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
