# Editor and viewer

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-editor-and-viewer
- Owners: Habitat maintainers (proposed)
- Scope: Editing, publication review, navigation, visualization, and accessible fallbacks.
- Required review gates: Product and UX, geometry, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Product journey](product-journey.md), [Geometry reconstruction and compiler](geometry-compiler.md), [Reusable 3D asset catalog](asset-catalog.md), [Home Assistant integration](home-assistant-integration.md).

Related decisions: [ADR-005](../docs/adr/005-web-and-deployment-stack.md).


## UI/UX and content contract

Habitat retains familiarity with Home Assistant themes without copying its interface. The focus is the space scene and its evidence.

### Navigation

| View | Interaction contract |
| --- | --- |
| Home / My home | onboarding if empty, continue chat and last review; no project selector |
| Configure Agent | official login Codex, connection, boundaries, privacy and manual mode |
| Documentation | PDF by page, thumbnails, filters of type, dimensions and selection of plans |
| Reconstruction | pipeline, progress per floor, blocking questions, authorized cost |
| Studio | 2D editor with overlay on the left; 3D interactive right; inspector of the selected object and its evidence |
| Dashboard | floor view, status and device selection; only published by default |
| Pictures | gallery located, pose if there is, correspondences and discrepancies |
| 3D Catalog | persistent library, thumbnails, search/categories, asset tab, review, create from a photo or an existing model, variants, counting and location of instances |
| Model Object | architectural conversation or isolated editor, photos/measurements, preview and approval of the asset; allows to work without having it still placed |
| Place and organize | drag from catalog, choose quantity, floor, and room, then move, rotate, duplicate, or review pending placement, selective upgrade |
| Entities and links | direct HA inventory, deterministic filter; select instance/slot and choose manually confirmed/orphaned entity and HA status |
| Revisions | timeline, diff, restore, publicar/descartar draft |
| Agent (initial view) | persistent conversation, consenting attachments, questions, progress, diff and preview per floor |
| Live / Simulation | published scenes; clearly differentiated mode, profiles, focus pause |
| Administration | Codex, Home Assistant native, permissions, catalog/storage, boundaries, privacy, backups, audit/diagnosis |

### Editor

The orthographic 2D editor shows a floor-plan underlay with adjustable opacity, scale, grid, snapping, and dimensions. Select and edit walls, doors, windows, polygons, and heights. Cropping and measurement tools link back to evidence. The 3D viewer supports orbit, zoom, selection, an isolated floor, vertical and horizontal sections, and an exploded view. Section cuts and exploded views affect display only. The inspector shows object IDs, dimensions, claim provenance, discrepancies, and authorized bindings. The user can hide the roof and furniture. Saving a draft leaves publication separate. Before confirmation, the diff shows affected objects, warnings, and errors. Construct, Review, Arrange, and Connect share the same draft and CAS between conversation and manual editing. Mobile emphasizes capture and review. Desktop supports precise editing.

The viewer loads GLB and its manifest. Picking uses the node or index mapping to `instance_id` and `slot_id`. An asset page provides Place, usage, and revision selection. The instance page shows floor, room, pose, asset revision, evidence, and binding status to authorized users. Upgrades show affected instances and support selection by instance, floor, room, or all after diff review. Do not display live device state or template entities in the library or isolated asset viewer. The catalog works independently of Codex and HA. Validate external GLB, enforce limits, and restrict resources to authorized or embedded assets before rendering. Scope scene caches by home and revision, release GPU resources when switching, and load floor-specific assets when possible. Offer a 2D and text alternative, keyboard access, visible focus, WCAG AA contrast, localized messages and units, and reduced motion.

### Feedback and confidence

- **Pending or running.** Show the current stage, completed pages or floors, and cancellation availability.
- **Action required.** Show the exact question, its evidence, the choices, and what each choice changes.
- **Partial result.** Show usable results, what is missing, and how to resume.
- **Blocked.** Explain the reason and next action. Distinguish authentication, authorization, and transport failures.
- **Published.** Show the published revision and date, with accessible claims and warnings.
- **Offline or stale.** Show the last observation timestamp and a text label. Pause live animation that would imply current state.

Show confidence with text and icons in addition to color. Compare written dimensions, plan measurements, observations, and decisions side by side. Document pages start at 1 in the UI. Label exports as documentary and visual models that do not constitute professional surveys or certification.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-edt-01"></a>R-EDT-01 | F3 | Support parametric 2D edits, snapping, undo, redo, diff, and optimistic concurrency using an expected draft version. | Moving a wall recalculates dependencies and preserves stable IDs. |
| <a name="r-vis-02"></a>R-VIS-02 | F3 | Support sections, floor selection, rotation, zoom, optional textures, and 2D mode. | Provide a usable fallback without WebGL and correlate 2D and 3D IDs. |
| <a name="r-vis-01"></a>R-VIS-01 | F3 | Generate reproducible GLB and manifest artifacts from semantic state and stable IDs. | Validate glTF and trace differences to the revision. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-22"></a>AC-22 | A browser without WebGL | Open a model | The 2D view and object list remain usable. |
| <a name="ac-36"></a>AC-36 | Agent and editor share the same starting `draft_version` | Both edit | The stale operation conflicts and cannot overwrite the newer draft. Both use the same validation. |
| <a name="ac-37"></a>AC-37 | A mismatched clip profile and mobile browser without WebGL | Open the model | Provide text and 2D fallback with evidence. Omit misleading animation. |

## Related acceptance scenarios

[AC-04](geometry-compiler.md#ac-04), [AC-06](agent-contract.md#ac-06), [AC-24](deployment-and-operations.md#ac-24), [AC-34](home-assistant-integration.md#ac-34), [AC-43](home-assistant-integration.md#ac-43), [AC-56](asset-catalog.md#ac-56).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
