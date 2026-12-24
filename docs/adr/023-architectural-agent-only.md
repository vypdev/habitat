# ADR-023 — Architectural agent only

- Status: Selected in the source draft
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

The embedded agent needs architectural and catalog data to model the home. HA connections carry a separate authority.

## Decision

Scope Codex to evidence interpretation, geometry and semantic model proposals,
reusable assets, placement proposals, and conversational refinement.
The agent MUST operate through the architectural tool broker. It MUST NOT
query or control Home Assistant, read registry or live binding data,
access credentials or behavioral profiles, or publish revisions.
The application validates proposals and requires an authorized human for
publication. Users confirm bindings manually in the application.

## Consequences and verification

The [F0 gate](../../specs/security-and-privacy.md#f0-isolation-gate)
requires runtime evidence of environment allowlisting, process and
filesystem isolation, restricted network and IPC, no Docker socket, and
effective broker enforcement. Treat source content as untrusted. Private
evidence requires explicit scoped consent for egress. Keep the agent off
on any target that does not pass. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.
