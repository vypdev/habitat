# Evidence ingestion and photo reconciliation

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-evidence-ingestion
- Owners: Habitat maintainers (proposed)
- Scope: Document intake, calibration, photographs, metric scans, and provenance.
- Required review gates: Geometry, security and privacy, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Single home and architectural model](architecture-model.md), [Geometry reconstruction and compiler](geometry-compiler.md), [Security and privacy](security-and-privacy.md).

Related decisions: [ADR-008](../docs/adr/008-visual-versus-metric-evidence.md), [ADR-013](../docs/adr/013-remote-worker-and-mobile-capture.md).


## Private acceptance fixture M15

M15 is a private acceptance fixture for a real four-level home. Its material includes a 493-page building dossier, development documents with mirrored variants, a site plan, dimensioned floor plans, room uses, elevations, a section, door and window schedules, construction details, and photographs to import locally. The fixture checks the selected variant, orientation, dimension-based calibration, vertical alignment, and layout. The owner confirms reference annotations and differences between design and construction.

The owner’s installation retains the address, plans, private dimensions, and photographs with page and region evidence. The shareable SDD omits identifying data and actual measurements. Public code, CI, examples, and demos use synthetic homes. M15 stays outside Git and telemetry. Any transfer to the model provider requires consent. The fixture is not a home bundled with the product.

## Document intake and calibration

1. Classify documents and detect duplicate pages and orientation. Extract existing text and vectors first. Use OCR only for layers or crops where needed.
2. Extract each dimension as a value, unit, and associated segment. Classify strokes as axes, dimensions, geometry, or furniture. Prefer attributable written dimensions over raster measurements.
3. Calibrate with two or more noncollinear control measurements where available. With a single dimension, retain uncertainty and request another control when critical. Compute residuals and surface conflicting dimensions. In documents with multiple dwelling variants, request a selection before propagating geometry.

Sources move through `uploaded, quarantined, indexed, failed, removed`.

## Photographs, real-world capture, and evidence reconciliation

Capture supports three evidence types:

- **Visual evidence.** The owner tags a photograph to a room or object. Use it to infer finishes, palette, and furniture class. Export textures only with authorization.
- **Multiview geometry.** With enough overlapping views and calibration from control points, markers, or physical measurements, estimate poses through photogrammetry or structure from motion (SfM). Report errors and gaps. Reflective surfaces, empty rooms, repeating patterns, and low light can reduce reliability.
- **Metric scans.** An optional mobile capture adapter can import LiDAR, RoomPlan, or compatible open formats, with iOS as the first candidate and Android through a separate adapter. Align point clouds or meshes to a plan using reviewed correspondences and robust fitting. Use ICP only after adequate initialization. Report inliers and residuals. Relative SfM scale needs independent metric calibration.

F2 imports sources and F4 refines models. Optionally redact faces and sensitive content before egress. Strip GPS EXIF from derivatives by default. Suggest a room using consented content or metadata, then ask the owner to confirm. Record available pose, derive visual hypotheses, and compare them with canonical geometry. Classify the proposal as a new object, different material, relocation, structural change, or uncertain. Review and publish explicitly.

An unscaled photo can support “white painted wall.” An exact claim such as “wall length of 3.248 m” needs metric evidence. A calibrated observation that conflicts with the original plan produces separate as-designed and as-observed claims with dates and a measured difference. Changing a confirmed dimension requires review. Use authorized assets with provenance for textures or furniture. Generated images are never observed evidence. NeRF or Gaussian splatting may serve as a later visual layer. Semantic geometry and HA actions remain independent.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-ing-02"></a>R-ING-02 | F2 | Stream input, identify actual MIME, compute SHA-256, enforce limits, extract incrementally, and deduplicate within a home. | Read a 493-page PDF without loading it all into memory. Preserve source and page references. |
| <a name="r-ing-03"></a>R-ING-03 | F2 | Classify plans, sections, elevations, narrative documents, tables, photographs, and variants. | Manual selection prevails in a conflict about document type or dwelling. |
| <a name="r-pht-02"></a>R-PHT-02 | F4 | Link photos, record available pose and calibration, and remove sensitive EXIF. | An uncalibrated photo provides visual evidence only. |
| <a name="r-ing-01"></a>R-ING-01 | F2 | Load floor plans, photos, and provenance incrementally. | Retrieve evidence citations and their regions. |
| <a name="r-pht-01"></a>R-PHT-01 | F2/F4 | Attach photos from the start. Reconcile materials and objects with evidenced scale. | Keep layout unless a structural change is explicitly proposed and accepted. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-01"></a>AC-01 | A multipage PDF with several dwelling variants | Import and analyze the document | Selection cites pages, variants, and evidence. The system leaves the variant unresolved until supported. |
| <a name="ac-02"></a>AC-02 | A floor plan with two compatible dimensions | Calibrate the plan | Persist matrix, scale, residual, and provenance. |
| <a name="ac-03"></a>AC-03 | A mirrored copy of the same floor plan | Generate a proposal | The orientation conflict blocks publication until resolved. |
| <a name="ac-05"></a>AC-05 | A written dimension that contradicts a raster measurement | Validate geometry | Show the conflict and preserve both values. |
| <a name="ac-11"></a>AC-11 | An unscaled photograph | Compare it with the model | Record inferred material or object details and leave exact dimensions unknown. |
| <a name="ac-12"></a>AC-12 | A calibrated scan in conflict with the plans | Review the difference | Keep both the original and the observed claims for an editor decision. |
| <a name="ac-25"></a>AC-25 | The private M15 fixture with local consent | Analyze its four floors | Retain page evidence, confirm the variant, and produce overlays for comparative review. Keep the fixture out of Git. |
| <a name="ac-38"></a>AC-38 | A published model and a new room photo | Refine and compile | Preserve the structure except for explicitly validated edits, and preserve the IDs and bindings. |

## Related acceptance scenarios

[AC-09](security-and-privacy.md#ac-09), [AC-31](security-and-privacy.md#ac-31), [AC-40](asset-catalog.md#ac-40).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
