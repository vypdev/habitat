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

Habitat uses a distinct interface centered on the spatial model and its
evidence. The editor and viewer MUST operate without Home Assistant.
Published models and live observations MUST remain viewable with Codex
stopped.

### Navigation

| View | Interaction contract |
|---|---|
| My home | Start setup when empty, resume the conversation, and open the latest revision. No multi-home selector. |
| Configure agent | Use the official Codex sign-in flow and show connectivity, limits, consent, and manual mode. |
| Sources | Browse PDF pages and thumbnails, filter by document type, inspect dimensions, and choose a plan variant. |
| Reconstruction | Show pipeline progress by floor, questions that block work, and the authorized budget. |
| Studio | Show a 2D editor with plan overlay, an interactive 3D view, and an object and evidence inspector. |
| Dashboard | Show published floor views by default, with authorized device selection and observed state. |
| Photographs | View images by location, known pose, correspondences, and discrepancies. |
| 3D catalog | Search by category, examine thumbnails and revisions, create or import assets, and locate and count instances. |
| Model object | Use an architectural conversation or isolated editor to model, preview, and approve an asset before placement. |
| Place and organize | Select quantity, floor, room, and pose. Move, rotate, duplicate, or review pending placement and selective upgrades. |
| Entities and bindings | Filter authorized inventory deterministically, bind an instance slot manually, and inspect pending or orphaned mappings. |
| Revisions | Inspect the timeline and a diff, restore earlier content, or publish or discard a draft. |
| Agent | Resume the conversation with authorized attachments, questions, progress, and a per-floor preview and diff. |
| Live and simulation | Show which mode is active, with profiles and pausable automatic focus. |
| Administration | Configure Codex and native Home Assistant, permissions, storage, limits, privacy, backups, audit, and diagnostics. |

### Editor

The orthographic 2D editor shows a floor-plan underlay with adjustable opacity, scale, grid, snapping, and dimensions. Select and edit walls, doors, windows, polygons, and heights. Cropping and measurement tools link back to evidence. The 3D viewer supports orbit, zoom, selection, an isolated floor, vertical and horizontal sections, and an exploded view. Section cuts and exploded views affect display only. The inspector shows object IDs, dimensions, claim provenance, discrepancies, and authorized bindings. The user can hide the roof and furniture. Saving a draft leaves publication separate. The editor MUST submit typed changes to the same validated application use cases as the broker. Changes MUST NOT write directly to rendered geometry or publish without explicit authorized human approval. Before confirmation, the diff shows affected objects, warnings, and errors. Construct, Review, Arrange, and Connect share the same draft and CAS between conversation and manual editing. Mobile emphasizes capture and review. Desktop supports precise editing.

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
| <a name="r-vis-01"></a>R-VIS-01 | F3 | Generate GLB and manifest artifacts deterministically from the semantic model, stable IDs, and fixed compiler inputs. Render the approved artifacts. | Validate glTF and trace differences to the revision. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-22"></a>AC-22 | A browser without WebGL | Open a model | The 2D view and object list remain usable. |
| <a name="ac-36"></a>AC-36 | Agent and editor share the same starting `draft_version` | Both edit | The stale operation conflicts and cannot overwrite the newer draft. Both use the same validation. |
| <a name="ac-37"></a>AC-37 | A mismatched clip profile and mobile browser without WebGL | Open the model | Provide text and 2D fallback with evidence. Omit misleading animation. |

## Related acceptance scenarios

[AC-04](geometry-compiler.md#ac-04), [AC-06](agent-contract.md#ac-06), [AC-24](deployment-and-operations.md#ac-24), [AC-34](home-assistant-integration.md#ac-34), [AC-43](home-assistant-integration.md#ac-43), [AC-56](asset-catalog.md#ac-56).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
