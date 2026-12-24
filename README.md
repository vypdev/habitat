# Habitat

Habitat is a local-first digital twin for homeowners and authorized editors.
It turns floor plans, photographs, and measurements into an editable
architectural model. One installation represents one home, including its
buildings, floors, rooms, outdoor areas, and objects.

The proposed architecture keeps the metric semantic model and its evidence
separate from generated 2D and 3D views. Codex App Server is the initially
selected modeling runtime, pending F0 validation. It proposes changes that a
person can review and publish. The Habitat backend can optionally connect
directly to Home Assistant for live observations and manual bindings.

**Status:** Documentation and F0 discovery. Application implementation,
deployment packaging, and runtime qualification are pending. No build or
test commands are defined. Copilot integration is deferred.

## Contributing

1. Read the [product journey](specs/product-journey.md) and find the owning
   area in the [specification index](specs/README.md).
2. Review [AGENTS.md](AGENTS.md), the [system architecture](docs/architecture.md),
   and the relevant [decision records](docs/adr/README.md).
3. Use the [verification matrix](docs/verification.md) to trace requirements and
   scenarios. Check the [roadmap](docs/roadmap.md) for phase boundaries and
   decisions that still need approval or evidence.
