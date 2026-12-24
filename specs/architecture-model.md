# Single home and architectural model

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-architecture-model
- Owners: Habitat maintainers (proposed)
- Scope: Home identity, metric coordinates, semantic entities, evidence, and revision records.
- Required review gates: Architecture and geometry
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Geometry reconstruction and compiler](geometry-compiler.md), [Evidence ingestion and photo reconciliation](evidence-ingestion.md), [Reusable 3D asset catalog](asset-catalog.md), [HTTP API, jobs, and revisions](api-and-jobs.md).

Related decisions: [ADR-002](../docs/adr/002-metric-semantic-model.md), [ADR-014](../docs/adr/014-one-home-per-installation.md).


## Home and revision states

Setup: `unconfigured → configured → reset_pending` (reset requires permission, backup and cancellation of jobs). The configured home may be complete `empty, drafting, partially_validated, published`; is a projection, not a substitute for source/revision states. There is no archived project or second home.

Revisions move through `draft, validated, published, superseded`. The home completeness projection is separate from the durable revision and source record.

## Spatial data model and storage

Local canonical system, right hand, X/Y horizontal, Z up, origin per dwelling, meters. Optional georeference with CRS and independent transformation; you don't invent north orientation. glTF uses Y-up: exporter applies documented transformation `(x,y,z) → (x,z,-y)`; reverse transformations for picking. The viewer does not alter source coordinates.

Every page has `page_index` internal base 0 and `page_number` Base 1 visible, physical size if known, rotation, crop box and homogenous matrix `page_to_floor` (3x3). Scanned plan may require a homography disperspective; the rectified device is derived, conserves matrix and residual. The printed scale is not enough in resized scans: control limits are verified. Transformation `floor_to_home` rigid/affine according to evidence; Common scale validated. If mirror/orientation is not known, status awaiting_input.

| Entity | Important fields |
| --- | --- |
| Home | singleton id, name, unit, origin, optional CRS, settings, initialization state |
| SourceDocument | id, home_id, sha256, media_type, size, origin, uploaded_at, retention |
| PageArtifact | document_id, page_index, bbox, rotation, transform, raster/vector refs |
| Evidence | id, source_id, page/region o foto/pose, method, raw_value, observed_atHash. |
| Claim | path, value, units, evidence_ids, assessment, uncertainty, conflict_group |
| Floor | stable id, name, elevation_m, clear_height_m, transform, reference extents |
| Space | id, floor_id, closed polygon (holes optional), type, name, area derivative |
| Wall | id, floor_id, line/arc baseline, thickness, height, material_ref, bearing classification unknown possible |
| Junction | id, floor_id, anchor, incident wall IDs, intersection policy |
| Opening | id, wall_id, distance_along, width, sill, height, kind, swing/hand optional |
| Portal | id, space_from/to, opening/stair ref, passability, elevation span, evidence |
| SpatialAnchor | id, floor_id, transform metric, kind, pose evidence and quality |
| Slab | polygon, thickness, level, openings (stairs), material |
| Stair | floor_from/to, flights, riser/tread counts, landing polygons, rise, opening ref |
| Roof | planes, slope, outline, roof openings, eaves, optional terrace cutouts |
| AssetDefinition | asset_id, name/category, labels, design identity; no home ownership or HA |
| AssetRevision | asset_revision_id, asset_id, parent, schema, local dimensions and bounds, pivot, generator and parameters, materials/slots, clips, LODs, hash, evidence and license, assessment |
| AssetVariant | asset_id o derived_from, visual/geometric parameters allowed, unchangeable version; no new implicit dimensions |
| ObjectInstance (replaces the generic SceneObject) | instance_id, asset_revision_id, floor_id, space_id, metric transform, anchovy, pose and status, evidence, optional appearance overrides |
| Material | id, visual properties, physical specs only evidence-backed |
| Revision | id, parent_id, schema_version, immutable model hash, status, created_by |
| ProposedChange | base_revision, operations, diff, impact, claims, validation_report |
| EntityBinding | instance_id/space_id + slot_id, ha_connection_id, stable registration ID if available, device_id optional, entity_id current, confirmed_bystatus |
| BindingSet | version, revision/spatial IDs, bindings, tombstones, expected_version |
| BehaviorProfile | version, domain, safe attribute selector, range, inverse, clip/channel, fallback policy |
| Observation | entity_id, state, safe attrs, observed_at, received_at, quality, expiry |
| SceneManifest | model hash, compiler version, per-floor assets, immutable asset references, instance-to-node/slot mapping, clips and bounds |
| AgentConversation | local ID, Codex thread ID, home_id, summary, status, timestamps |
| TurnRecord | job_id, thread/turn_id, grant scope, lease, event cursor, disposition, ledger refs |
| SpatialSnapshot | revision, coordinate transform, rooms, portals, obstacle solids, anchors, uncertainty |
| Artifact | hash, role, content_type, file reference, source revision, compiler version |

Statement status: `documented`, `observed`, `inferred`, `user_confirmed`, `unknown`, `conflicted`. It's not a level of statistical confidence. A statement may be intended (original/actual), uncertainty interval and separate heuristic score; Probability is only used if evaluated calibration exists. Conflicts retain both hypotheses. ‘User confirmed’ does not amount to professional measurement. For the same original and current property two claims with date and context are allowed.

Abbreviated model example (synthetic data):

```json
{
  "schema_version": "1.0",
  "home_id": "home_synthetic",
  "revision_id": "rev_001",
  "coordinate_system": {"unit": "m", "up_axis": "Z", "handedness": "right"},
  "floors": [
    {"id": "floor_01", "name": "First floor", "elevation_m": 3.0, "clear_height_m": 2.6}
  ],
  "spaces": [
    {
      "id": "space_dormitory",
      "floor_id": "floor_01",
      "type": "bedroom",
      "polygon_m": [[0,0],[3.5,0],[3.5,4.2],[0,4.2]],
      "claims": {
        "polygon_m": {
          "assessment": "inferred",
          "evidence_ids": ["ev_1"],
          "uncertainty_m": 0.08
        }
      }
    }
  ],
  "walls": [
    {"id": "wall_01", "floor_id": "floor_01", "start_m":[0,0], "end_m":[3.5,0],
     "thickness_m":0.12, "height_m":2.6}
  ],
  "openings": [
    {"id":"opening_01","wall_id":"wall_01","type":"door","offset_m":0.5,
     "width_m":0.9,"sill_m":0,"height_m":2.05}
  ]
}
```

The architectural snapshot references each immutable asset revision by ID and digest. Bindings and profiles are versioned separately and refer to stable spatial IDs. Rendering changes preserve bindings and profile changes preserve geometry. The database enforces one Home row through a fixed key and foreign keys. Concurrent setup returns the existing home or a conflict. Each home has one published pointer, independent of drafts and conversations. A migration that detects multiple homes blocks and asks the operator to export or separate them into distinct installations. Calculate area from validated polygons and distinguish interior, built, and other classifications. A derived area is separate from an official registered area.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-hom-01"></a>R-HOM-01 | F1 | Initialize one home. Metadata edits preserve its identity. Reset or restore requires backup and confirmation. | Concurrent setup yields one `home_id`. Restore preserves or explains the identity. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-26"></a>AC-26 | Two concurrent setup requests | Initialize the home | There is exactly one `home_id`. Reset and restore require explicit operations. |

## Related acceptance scenarios

[AC-04](geometry-compiler.md#ac-04), [AC-07](api-and-jobs.md#ac-07), [AC-24](deployment-and-operations.md#ac-24).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
