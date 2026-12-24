# ADR-026 — Supervisor administrator token isolation

- Status: Proposed; F5 isolation gate pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Security and privacy](../../specs/security-and-privacy.md), [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

The Supervisor proxy credential has HA Core administrator privileges independently of the Habitat user's role.

## Decision

Treat `SUPERVISOR_TOKEN` as a Core administrator credential for the Core
proxy. Keep it only in the trusted backend adapter and enforce Habitat's
own role-based authorization. Build agent and worker environments by
explicit allowlist, excluding the token and all Home Assistant
credentials. The filesystem, process, network, and IPC boundaries MUST
also prevent indirect access. Use a narrower dedicated credential where
the verified Home Assistant contract supports the required read operations.

## Consequences and verification

Use synthetic markers for both deployment targets at the blocking
[F0 isolation gate](../../specs/security-and-privacy.md#f0-isolation-gate).
At F5, repeat the isolation checks with the selected adapter and real
deployment credential configuration. No runtime evidence is recorded.
The browser and embedded agent MUST NOT obtain the credential or reach
its authority. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
