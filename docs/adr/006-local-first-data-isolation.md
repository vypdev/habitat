# ADR-006 — Local data and execution isolation

- Status: Proposed
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Security and privacy](../../specs/security-and-privacy.md)

## Context

Floor plans, photos, and inference inputs may contain private household information.

## Decision

Store home data locally by default. Scope and require consent for inference egress, and isolate workers that process untrusted inputs.

## Consequences and verification

Verify the consent boundary, credential isolation, retention, and revocation on both deployment targets. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
