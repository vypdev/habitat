# Reusable 3D asset catalog

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-asset-catalog
- Owners: Habitat maintainers (proposed)
- Scope: Asset definitions, immutable revisions, independent instances, and portable exchange.
- Required review gates: Architecture, geometry, security and privacy, and UX
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Single home and architectural model](architecture-model.md), [Geometry reconstruction and compiler](geometry-compiler.md), [Home Assistant integration](home-assistant-integration.md), [Security and privacy](security-and-privacy.md).

Related decisions: [ADR-021](../docs/adr/021-local-3d-asset-catalog.md), [ADR-022](../docs/adr/022-pinned-asset-revisions.md), [ADR-025](../docs/adr/025-private-portable-asset-packages.md).


## Reusable 3D asset catalog (F3/F4/F6)

The catalog persists independently of the published home and HA entities. Model a lamp, sofa, TV, chair, detector, fan, radiator, appliance, decorative plant, or modular group once and reuse its geometry. F3 establishes the minimum contract with synthetic assets. F4 adds assisted modeling, a library, revisions, placement, and validated local GLB imports. F6 adds portable exchange with a manifest and license records. An asset is a reusable design. Instances represent objects in an architectural revision. Ordinary furniture can remain unbound. Modeling uses approved parameterized operations and requires no Blender programming or model-generated executable code.

### Conceptual model

```mermaid
flowchart LR
  PHOTO["Photos, measurements, or import"] --> AG["Codex modeler or manual editor"]
  AG --> DRAFT["Asset proposal"]
  DRAFT --> VAL["Render and human review"]
  VAL --> DEF["AssetDefinition"]
  DEF --> REV["AssetRevision v1"]
  REV --> BLOB["GLB, materials, and digest"]
  REV --> I1["Instance A on ground floor"]
  REV --> I2["Instance B on first floor"]
  REV --> I3["Instance C on first floor"]
  I1 -->|Manual binding| HA1["Entity A"]
  I2 -->|Manual binding| HA2["Entity B"]
  I3 -->|Unbound| DEC["Decoration"]
```

A reviewed asset definition owns an immutable revision and a reusable artifact. Three instances reference that revision with separate identities and poses. Two instances have independent human-configured bindings. The third is unbound decoration.

| Concept | Owns | Excludes |
|---|---|---|
| `AssetDefinition` | Stable design identity, name, family, category, tags, revision history, and provenance | Instance pose, room, Home Assistant entity, and live state |
| `AssetRevision` | Immutable revision identity and lineage, recipe and metric parameters, compiled artifact references, materials, pivot, bounding box, stable slots, clips, levels of detail, evidence, and license | Household placements, presence data, credentials, and executable scripts |
| `AssetVariant` | An explicit alternative such as size, color, legs, or mounting orientation, with a resolved recipe and revision | Implicit updates to existing instances |
| `AssetBlob` | Validated content-addressed geometry or associated resources, byte size, media type, digest, compiler version, and license metadata | Public exposure or arbitrary external URLs |
| `ObjectInstance` | Physical identity, pinned asset revision, floor, room, pose, anchor, permitted appearance overrides, placement status, and claims | Required copies of shared meshes and default Home Assistant state |
| Instance visual state | Isolated material parameters, animation channels, and projected values per instance and slot | Mutation of shared geometry or another instance's state |
| `BindingSet` | Independently versioned, human-confirmed mappings between instance slots and Home Assistant entities, with visual profile references | Asset geometry, authority to change physical state, and agent access |

Use `asset_id` for the reusable design, `asset_revision_id` for its exact version, and `instance_id` for an individual physical object. Independent picking IDs and animation channels allow multiple instances to use one GLB. Count assets and revisions by floor, room, and total, distinguishing placed, pending, and removed instances. An asset can have zero placements. Authoring groups such as a table and chairs create one independently identified and positioned instance per component, with no inherited bindings.

### Asset lifecycle, acquisition, and reuse

1. In “Model object,” add photographs, measurements, names, or licensed references. The user can also select an object in a room and authorize a crop. Record orientation, evidence, and known dimensions. The editor supports approved generic models, parameter editing, validated local GLB imports, and geometric recipes.
2. Search by category, tags, known dimensions, and materials before modeling. Optionally compare descriptors computed from authorized sources. Show candidate differences. The user chooses reuse, a variant, or a new definition. Visual similarity alone does not establish identity, manufacturer, or exact model.
3. Codex proposes a declarative recipe using approved primitives, profiles and extrusions, curves, bounded groups, transforms, dimension claims, PBR materials, joints, and visual slots. A fixed compiler builds previews and meshes. It executes no Python or JavaScript authored by the model. Authorized GLB and mesh imports can add fidelity. Calibrated photogrammetry or high-fidelity models remain optional F7+ work.
4. Ask for measurement or scale when dimensions are missing. Allow a visually approximate placeholder with inferred or unknown bounds. Require evidence before showing exact dimensions or manufacturer information.
5. Show a standalone 3D preview, editable dimensions, pivot, orientation, and front, side, and top views. Asset approval is separate from placing it or publishing the house. Definition, recipe, and blobs persist without Codex. Validate and confirm before approving an asset. A draft can reference a provisional asset within the same atomic change.
6. Select a model revision, floor, room, quantity, poses, and orientations from the library or conversation. For four identical lamps, create four IDs. Suggest positions only with evidence, otherwise record `pending_placement`. Offer drag and drop, snapping, anchors, rotation, duplication, copying across floors, repeated paste, room moves, and counts. Apply batches idempotently with CAS. Unplaced objects do not appear in published GLB. The user can retain them as unplaced inventory without inventing coordinates.
7. Edit pose or permitted appearance overrides for an instance without changing the catalog definition. A materially different size requires a variant or revision and a decision about physical identity. Allowlist local overrides such as color, evidenced material, and tags. Review an explicit diff before changing confirmed bounds.
8. Connect HA separately. The user manually binds instance slots in the application. Model visible sensors or devices even when unbound. New duplicates and imports start unbound. Codex sees no HA registries or state.

Asset revision proposals move from `draft` to `validated`, then `approved` or `rejected`. A definition is `active` or `retired`. An instance moves from `pending_placement` to `placed` to `removed`, leaving a tombstone. Bindings move from `unbound` to `confirmed`, then to `pending_review` or `orphaned` when needed. Published architectural revisions are immutable. Observation freshness is independent. A standalone approved asset is valid. Agent text does not adopt a revision or move a physical object.

### Dimensions, coordinate system, and rendering

Use a local right-handed metric frame with Z up. An instance pose is expressed in floor coordinates with `translation_m` and an explicit normalized quaternion or Z yaw for upright objects. Use `floor_to_home` to map to the home and the glTF Y-up transform from [Spatial data model and storage](architecture-model.md#spatial-data-model-and-storage) for export. Pivots match the mount, such as a sofa’s floor contact, a TV’s mounting plane, or a lamp’s ceiling mounting center. Anchors declare floor, wall, ceiling, or free placement, with orientation and offsets. Check finite bounds, orientation, surface suitability, room containment, and evidenced collisions. Flag collisions for review without moving objects. Keep stable slots and clips for illumination, display, articulation, rotation, and measurement. The asset contains no `entity_id`. Apply behavior profiles through confirmed bindings. Derive bounds and proxy solids from the recipe and label any unevidenced measurements.

Load each asset revision once in the home compiler. Share safe buffers and textures, using independent nodes or a reversible instance-index map for picking. Visual state, animation, and mutable material parameters must remain isolated per instance and slot. LOD and multi-material rendering retain the mapping. The manifest maps `instance_id` and `slot_id` to nodes and lists asset versions and digests, including when the GLB reuses blobs. Missing resources block publication and leave the prior scene available. Private photo textures stay outside exports by default.

### Asset revisions, replacement, and dependencies

Keep all published asset revisions and their lineage. A TV mounting upgrade creates v2. The user can upgrade one instance, a room, a floor, or every instance on v1 after reviewing affected instances, bounds, pivots, collisions, slots, and clips. The default keeps each instance on its current revision. Preserve a link through a compatible stable slot. When a slot is removed or incompatible, mark the binding `pending_review`. Do not reassign bindings by name or invoke HA. A physical replacement creates a new `instance_id`, retains the old tombstone, and requires manual confirmation for binding transfer. Moving the same object preserves its ID and binding while updating its transform and room. Duplication always creates a new ID. Undo and restore create a new revision or update its pointer while retaining history and restoring geometry and asset pins. Reconcile live bindings separately.

Store a mesh digest per revision. Deduplicate identical blobs using content, manifest, and license. Similar-looking designs retain their own identities. An atomic batch includes `expected_draft_version`, `expected_asset_version`, `operation_id`, and fencing. Retrying the same input is idempotent. Reusing the ID with different input conflicts. Publishing v2 keeps existing v1 references. Retirement removes the asset from new placement while preserving existing instances and historical revisions. Collect the blob only when no published or historical revision, retained backup, active job, draft, or variant refers to it, and only after dependency review and a grace period. Approving an asset or publishing a home requires complete immutable artifacts. An invalid replacement leaves the prior asset and scene available.

### Illustrative contract with synthetic data

```json
{
  "asset": {
    "asset_id": "asset_ceiling_lamp_round",
    "category": "lighting",
    "name": "Round ceiling light",
    "tags": ["ceiling", "round"],
    "revision": {
      "id": "assetrev_lamp_1",
      "version": 1,
      "schema_version": "1.0",
      "dimensions_m": [0.35, 0.35, 0.12],
      "dimension_assessment": "user_confirmed",
      "pivot": "ceiling_mount_center",
      "anchor_kind": "ceiling",
      "slots": [{"id":"illumination", "kind":"light_visual"}],
      "recipe": {"type":"approved_parametric_lamp", "parameters":{"diameter_m":0.35,"height_m":0.12}},
      "artifact_ref": "blob_demo_lamp",
      "evidence_ids": ["ev_lamp_measure"]
    }
  },
  "instances": [
    {"id":"lamp_001","asset_revision_id":"assetrev_lamp_1","floor_id":"floor_00","space_id":"living",
     "pose":{"translation_m":[2,1.8,2.6],"rotation_xyzw":[0,0,0,1]},"placement":"placed"},
    {"id":"lamp_002","asset_revision_id":"assetrev_lamp_1","floor_id":"floor_00","space_id":"living",
     "pose":{"translation_m":[4,1.8,2.6],"rotation_xyzw":[0,0,0,1]},"placement":"placed"},
    {"id":"lamp_003","asset_revision_id":"assetrev_lamp_1","floor_id":"floor_01","space_id":"bedroom_01",
     "pose":{"translation_m":[1.7,2,2.5],"rotation_xyzw":[0,0,0,1]},"placement":"placed"},
    {"id":"lamp_004","asset_revision_id":"assetrev_lamp_1","floor_id":"floor_01","space_id":"bedroom_02",
     "pose":null,"placement":"pending_placement"}
  ]
}
```

The synthetic example has four instances of one asset revision. Three
have poses and appear in the viewer. The fourth remains in the inventory
as pending placement. The separate `BindingSet` is never exposed to the
embedded agent:

```json
{
  "version": 3,
  "bindings": [
    {"instance_id":"lamp_001","slot_id":"illumination","entity_id":"light.demo_living_left",
     "confirmed_by":"human_demo","status":"confirmed"},
    {"instance_id":"lamp_002","slot_id":"illumination","entity_id":"light.demo_living_right",
     "confirmed_by":"human_demo","status":"confirmed"}
  ]
}
```

The compiler reuses one geometry artifact. If `light.demo_living_left`
reports `on`, only `lamp_001` changes. `lamp_002` retains its own
visual state and the other instances remain unbound. Catalog revisions
MUST NOT store live bindings or state-dependent appearance.

### Portability, privacy, and licensing

The catalog is private to each installation and can be backed up. In F6, a portable asset package includes a versioned manifest, digests, a recipe or GLB, authorized thumbnails, materials, dimensions, slots, clips, license, and attribution. By default it omits house plans, private source images and textures, floor and room IDs, poses, bindings, HA entities, presence data, prompts, and credentials. Sensitive evidence can be included in a private backup only after preview and consent. Portable asset packages exclude it.

Quarantine imports. Enforce file, byte, polygon, and decoding budgets. Validate glTF and its dependencies. Reject unauthorized external resources, path traversal, geometry designed to exhaust resources, macros, and executable content. Verify rights to use and redistribute third-party assets. Reuse an existing blob or version on an exact digest match after verifying identity and license. If an ID collides with different content, remap or create a new validated revision with explicit confirmation. No marketplace or automatic publication is in scope. Sharing across installations requires a separate ADR covering moderation, licensing, consent, and trust.

Approved assets are reusable across rooms and continue to work without additional AI calls. Keep the house and its bindings private.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-cat-02"></a>R-CAT-02 | F3/F4 | Instantiate immutable asset revisions N times, with independent physical IDs, floors, rooms, and poses. Duplication does not copy bindings. | Four lights share one asset with four independent identities and observations. |
| <a name="r-cat-03"></a>R-CAT-03 | F4 | Version assets immutably. An upgrade MUST retain existing pins until an authorized user approves a diff and slot compatibility for selected instances. | Upgrade only selected instances. Preserve IDs and compatible links. |
| <a name="r-cat-04"></a>R-CAT-04 | F4 | Create assets from photos, measurements, the editor, or safe import. Search, reuse, create variants, and count by room. | Retain evidence, use placeholders for unknown scale, and require human review of similarity. |
| <a name="r-cat-05"></a>R-CAT-05 | F4/F6 | Track references, collect unused blobs safely, and support portable imports and exports with privacy and license metadata. | Protect referenced assets. Default exports exclude home data, HA IDs, and private photographs. |
| <a name="r-cat-01"></a>R-CAT-01 | F3/F4 | Keep reusable asset definitions and blobs separate from `ObjectInstance` and `BindingSet`. | Compile the same asset deterministically and preserve independent revisions and poses. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-40"></a>AC-40 | A lamp photo and consented measurements | Model an isolated object | Produce a recipe, GLB, preview, and claims. Approve an asset before placing it. The catalog remains usable offline. |
| <a name="ac-41"></a>AC-41 | An existing lamp asset and a photograph of a similar lamp | Propose placement | Present candidates and differences for a human choice of reuse, variant, or new design. |
| <a name="ac-42"></a>AC-42 | One approved asset and four lamps on two floors, with three known poses | Place a batch | Produce four unique instance IDs for one asset revision and digest. Three are placed and one remains pending. Per-room and per-floor counts match. |
| <a name="ac-44"></a>AC-44 | One instance bound to an entity | Duplicate it and move the original | The duplicate has a new ID and is unbound. The original retains its ID and binding. Both poses and counts update. |
| <a name="ac-45"></a>AC-45 | Two instances pinned to v1 and a compatible v2 of a sofa or lamp | Upgrade one instance | Pin the chosen instance to v2 and keep the other on v1. Preserve IDs and compatible slots and support rollback. |
| <a name="ac-46"></a>AC-46 | A new revision that changes a slot or pivot | Review the upgrade | Show the diff, collisions, and impact. Suspend incompatible bindings and keep HA data outside Codex. |
| <a name="ac-47"></a>AC-47 | An asset referenced by a job and historical revision | Retire it or attempt deletion | Remove it from selection and retain its blob until safe collection. Restore remains reproducible. |
| <a name="ac-48"></a>AC-48 | A malformed GLB with an external URL or a ZIP with traversal | Import and attempt compilation | Quarantine input, prevent egress and publication, and keep the previous version intact. |
| <a name="ac-49"></a>AC-49 | A catalog with private sources, bindings, and poses | Export an asset and reimport it | Verify manifest, digest, and license. Exclude HA data, poses, and private plans and photos. Remap collisions explicitly. |
| <a name="ac-50"></a>AC-50 | An approved catalog with Codex and HA disconnected | Search, place, duplicate, and preview | Manual operations and compilation work locally. |
| <a name="ac-53"></a>AC-53 | A different physical object replacing an existing instance | Replace the instance or revise the asset | Replacement gets a new ID and tombstones the original without copying its binding. Improving the same object preserves its ID. |
| <a name="ac-55"></a>AC-55 | Repeated placement batches with the same key and payload, followed by a different payload | Resubmit a batch | Avoid duplicated instances, conflict on the changed payload, and keep counts reproducible. |
| <a name="ac-56"></a>AC-56 | A catalog with variants and 100 instances of 10 assets | Compile and select instances | Demonstrate artifact reuse and independent picking and state. Record measured limits and performance. |

## Related acceptance scenarios

[AC-19](deployment-and-operations.md#ac-19), [AC-43](home-assistant-integration.md#ac-43), [AC-54](home-assistant-integration.md#ac-54), [AC-58](api-and-jobs.md#ac-58).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
