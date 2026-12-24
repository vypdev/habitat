# ADR-026 — Supervisor administrator token isolation

- Status: Proposed; F5 isolation gate pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Security and privacy](../../specs/security-and-privacy.md), [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

The Supervisor proxy credential has HA Core administrator privileges independently of the Habitat user's role.

## Decision

Isolate the credential in the trusted backend adapter and enforce Habitat RBAC. Support a dedicated credential with narrower access when the required commands permit it.

## Consequences and verification

Use runtime checks to verify that the browser, embedded agent, and untrusted workers cannot reach the credential or its authority. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
