# ADR-012 — Deployment identity and authorization

- Status: Proposed; platform verification pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Security and privacy](../../specs/security-and-privacy.md)

## Context

Ingress identity and a standalone session enter the application through different boundaries.

## Decision

Verify identity at the deployment boundary and enforce Habitat authorization for home and role in the backend.

## Consequences and verification

Verify platform identity and reject administration when a role cannot be established. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
