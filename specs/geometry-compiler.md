# Geometry reconstruction and compiler

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-geometry-compiler
- Owners: Habitat maintainers (proposed)
- Scope: Floor topology, structure reconstruction, validation, and reproducible 2D and GLB artifacts.
- Required review gates: Architecture, geometry, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Single home and architectural model](architecture-model.md), [Evidence ingestion and photo reconciliation](evidence-ingestion.md), [Reusable 3D asset catalog](asset-catalog.md), [Editor and viewer](editor-and-viewer.md), [Spatial export and future presence](spatial-export.md).

Related decisions: [ADR-011](../docs/adr/011-geometry-and-roof-stack.md), [ADR-020](../docs/adr/020-fixed-geometry-compiler.md).


## Geometry reconstruction and compilation

The reconstruction workflow proposes typed changes to the metric semantic
model using calibrated evidence. The compiler takes a validated semantic
snapshot, immutable asset references, and explicit options. It MUST
produce deterministic derived artifacts for fixed inputs and compiler
version. It cannot infer architectural facts from its own rendered output.
See [document intake](evidence-ingestion.md#document-intake-and-calibration)
for extraction and calibration.

1. Build a planar graph and snap within a tolerance derived from scale and source quality. The initial candidate is 1–3 cm for a well-calibrated vector plan. A raster source may require a larger tolerance. Pair parallel lines as wall baselines with thickness. Large gaps require review before closing.
2. Detect doors and windows from symbols, retaining alternatives for offset and width. Derive room polygons from outlines and adjacency.
3. Set floor Z elevations and slab thickness from documented sections and dimensions. Treat assumed height templates as inferred and require confirmation before publishing a measurement.
4. Align floors using common points, stairs, walls, and axes. Verify the opening, rise, and connection. Model roofs as parametric planes.
5. Compile solids and polygons with explicit cuts for openings. Validate normals, degenerate faces, collisions, and nonmanifold solids where closure is required. Preserve intentional openings.
6. Compute metrics and overlay geometry in page space with the inverse calibration transform. Validate the semantics along with appearance.
7. Produce a preview and manifest mapping stable object, floor, instance, and slot IDs to scene nodes, materials, bounding boxes, and clips. Require authorized human review of the diff and validated artifacts before publication.
8. Compile from a JSON snapshot, the catalog, and explicit options with a pinned algorithm and version. The procedural compiler can extrude a basic GLB. A future headless Blender renderer may run fixed audited scripts. Never execute agent-generated code. Moving objects keep their own nodes and local origins for clips. Only compatible static objects can be batched or instanced, with ID-based picking preserved. Validate glTF, manifest, digests, memory limits, and internal references. A render is a derivative and provides no independent physical evidence. Export only the precision supported by the source.

Golden fixtures cover a two-room home, a wall opening, a concave polygon, a staircase and slab opening, a pitched roof and terrace, 1:50 and 1:100 scales, rotated and mirrored scans, conflicting dimensions, a mirrored floor-plan variant, a split-level floor, and an attic with variable height.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-geo-03"></a>R-GEO-03 | F2/F3 | Record transformations, scale, units, floor elevations, and calibration controls. | Persist and compare calibration dimensions. |
| <a name="r-geo-04"></a>R-GEO-04 | F3 | Model hosted openings, junctions, portals, stairs, and valid topology. | Reject publication of an opening outside its wall or a floor without essential scale. |
| <a name="r-geo-01"></a>R-GEO-01 | F2/F3 | Interpret dimensions and sections with units, evidence, and provenance. | Preserve calibration controls and discrepancies. |
| <a name="r-geo-02"></a>R-GEO-02 | F3 | Model walls, openings, roofs, floors, solids, and stable IDs in metric units. Separate layout from objects. | Verify vector alignment, four floors, and the compiled manifest. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-04"></a>AC-04 | Four floors with stairs and a roof | Compile the model | Elevations, openings, roof, and IDs match the golden fixture. GLB validation passes. |

F0's bounded two-floor synthetic spike exercises a vector-PDF-to-metric-model-
to-GLB path and compares one baseline plus one modified plan against separate
synthetic ground-truth fixtures. Both reconstructed models compile twice to
identical GLB bytes and pass internal GLB 2.0 validation. Each room polygon is
compiled as its own floor mesh with an independent room ID; opening nodes and
wall gaps are retained. The bounded compiler rejects concave room polygons.
Both emitted GLBs passed browser-local Khronos validation with zero reported
issues, tied to their current hashes in the evidence artifact. One offline run
of this revision on OrbStack Linux ARM64 measured the synthetic fixture; it
does not satisfy this scenario's four-floor scope, establish accuracy on real
plans, or qualify a production compiler. See [F0
validation](../docs/f0-validation.md#geometry-extraction-and-compilation).

## Related acceptance scenarios

[AC-02](evidence-ingestion.md#ac-02), [AC-05](evidence-ingestion.md#ac-05), [AC-23](api-and-jobs.md#ac-23), [AC-35](spatial-export.md#ac-35), [AC-56](asset-catalog.md#ac-56).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
