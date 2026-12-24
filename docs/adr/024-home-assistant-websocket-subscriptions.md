# ADR-024 — Home Assistant WebSocket subscriptions

- Status: Proposed; proof of concept pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

The live view needs a bounded initial state and updates with recoverable connection semantics.

## Decision

Use an initial WebSocket snapshot and subsequent deltas. Track connection generation and freshness independently.

## Consequences and verification

On reconnect, obtain a new snapshot and discard deltas from older generations before declaring the connection healthy. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
