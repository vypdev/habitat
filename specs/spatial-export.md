# Spatial export and future presence

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-spatial-export
- Owners: Habitat maintainers (proposed)
- Scope: Versioned navigable topology, obstacles, anchors, and the optional future presence interface.
- Required review gates: Geometry, security and privacy, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Single home and architectural model](architecture-model.md), [Geometry reconstruction and compiler](geometry-compiler.md), [Security and privacy](security-and-privacy.md).

Related decisions: [ADR-017](../docs/adr/017-spatial-export-and-presence.md).


## Spatial contract for extensions (F3/F6) and future presence engine (F7+)

The semantic spatial export is a deterministic derivative of a published
revision and is independent of the rendered mesh. A `SpatialSnapshot`
includes `schema_version`, `revision_id`, `model_hash`, local metric
coordinates, floor transforms, traversable polygons and levels, validated
connections with `portal_id`, solid obstacles, and confirmed sensor anchors.
Preserve material or category, uncertainty, source provenance, and pose
quality where known. The manifest lists digests and scale. The export MUST
exclude people, BLE keys, private addresses, complete evidence sources,
and unneeded Home Assistant identifiers. Report invalid topology or
unknown route segments explicitly. Straight-line distance does not
establish a traversable route.

| Primitive | Verification |
|---|---|
| Floor and space | Valid polygon and heights with uncertainty recorded |
| Portal | Valid endpoints and geometry, with verified door, stair, or elevator reference |
| Obstacle | Solid bounds and known category or material, otherwise unknown |
| Anchor | Confirmed 3D pose and floor, with optional pseudonymous sensor reference |
| Transform | Verified inverse, independent of viewer offsets or implicit scaling |
| Snapshot | Model digest and revision match, with a declared compatibility contract |

For a future F7+ BLE extension, evaluate anchor-level RSSI, quality, and freshness through an independent adapter. Generate candidates in traversable regions and precompute route and obstacle geometry. Calibrate propagation against distance and attenuation, with higher uncertainty for unknown materials. Use the topology to constrain plausible temporal transitions between floors. Report unknown or last known when signals are insufficient. Any published estimate includes a snapshot digest, timestamp, quality, zone, and optional coordinate within a consented profile. Aggregate presence entities do not provide anchor-level RSSI. Any specialized provider needs its own ADR and consent.

Compare the strongest-proxy baseline, geometric model, and temporal filter against labeled measurements. Keep calibration separate from holdout. Report MAE, percentiles, room and floor confusion, jumps per hour, latency, coverage, and unavailable estimates. Stability alone is insufficient. Keep location data and calibration local and require revocable consent from participants. IRKs remain in the authorized integration. Do not track occupants secretly or reuse household data for remote training. Any future transmission of estimates to Home Assistant requires separate approval of its interface and protection boundaries. No such output is authorized in F1–F6. Estimated position must not drive safety-critical automation. Habitat consumes observations as an integration. The reference work justifies the interface for evaluation without certifying accuracy.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-spa-02"></a>R-SPA-02 | F3/F6 | Export the traversable graph, obstacles, anchors, and revision data. | Use validated stairs or portals for changes of floor and label uncertainty. |
| <a name="r-spa-01"></a>R-SPA-01 | F3/F6 | Maintain per-floor topology, real connections, and metric coordinate frames independent of rendering. | Validate routing and the export transform. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-35"></a>AC-35 | A validated floor and stairs, two anchors, and an obstacle with unknown material | Export spatial data | The snapshot carries revision and digest, routes pass through valid portals, and material stays unknown. |

## Related acceptance scenarios

[AC-04](geometry-compiler.md#ac-04), [AC-25](evidence-ingestion.md#ac-25).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
