# ADR-014 — One home per installation

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Single home and architectural model](../../specs/architecture-model.md)

## Context

A household model needs a stable identity across setup, editing, and backup restoration.

## Decision

Store exactly one home per installation. Require an explicit reset or restore when replacing it.

## Consequences and verification

Use a separate installation for a different home. Verify concurrent setup and the identity behavior of restore. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
