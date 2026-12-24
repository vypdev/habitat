# Home Assistant integration

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-ha-native-observation
- Owners: Habitat maintainers (proposed)
- Scope: Native HA Core observation, manual bindings, behaviors, simulation, and later human actions.
- Required review gates: Architecture, security and privacy, UX, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Security and privacy](security-and-privacy.md), [Reusable 3D asset catalog](asset-catalog.md), [Editor and viewer](editor-and-viewer.md).

Related decisions: [ADR-001](../docs/adr/001-native-home-assistant-api.md), [ADR-007](../docs/adr/007-observation-before-actuation.md), [ADR-010](../docs/adr/010-home-assistant-contract-and-auth.md), [ADR-015](../docs/adr/015-separate-live-projection.md), [ADR-016](../docs/adr/016-isolated-simulation.md), [ADR-024](../docs/adr/024-home-assistant-websocket-subscriptions.md).


## Native Home Assistant integration and lessons from Gateway

Gateway (G1–G7) informs the architecture through its use of ports and adapters, access controls, validation, and auditing. Habitat keeps its own runtime, packaging, and API. Its agent models architecture and its backend synchronizes the home directly through HA Core.

| Evidence | Decision for Habitat |
|---|---|
| G2/G3: ports and adapters, ACLs, validation, and audit | Separate domains and credentials. Enforce backend policy independently of the agent. |
| G4/G6/G7: two packaging targets, UI, capability catalog, and tests | Use these engineering patterns within Habitat, with no shared refactor or runtime dependency. |
| G5: `ha_states` provides point-in-time reads and `ha_events` enumerates events | Use a native HA subscription as the primary state path. MCP Streamable HTTP and snapshots serve different purposes. |
| HA1: WebSocket snapshots and deltas, with actions subject to permissions | Implement a native backend client with reconnection and reconciliation. Process events deterministically. |
| HA2: Core proxy available to Supervisor apps | Reuse the adapter with separate authentication. Treat the proxy token as a Core administrator credential and keep it outside Codex. |
| HA3: entity, device, area, and floor registries | Normalize supported capabilities and verify commands and permissions against the installed version. Partial registry access cannot prove deletion. |

The HA integration is optional. Architectural editing works independently. There is no generic layer for agents to operate HA and no external Habitat MCP server. A shared HA client library is a separate future decision that requires demonstrated value.

## Direct Home Assistant integration (F5)

The Habitat backend connects directly to HA Core over WebSocket with targeted REST requests. It owns inventory, subscriptions, manual bindings, profiles, and separately reviewed human actions in F7+. Home Assistant remains authoritative for devices, state, and automations. The 3D catalog works independently of the connection. The embedded agent cannot access the HA connection, inventory, or credentials.

```mermaid
sequenceDiagram
  participant U as User
  participant H as Habitat backend
  participant A as Native HA Core API
  participant V as Viewer
  U->>H: Enable the connection and verify the credential
  H->>A: WS auth and get_config
  A-->>H: auth_ok or auth_invalid
  H->>A: List permitted registry entries
  A-->>H: Registry inventory
  U->>H: Select an instance and slot, then choose the entity manually
  H->>H: Validate compatibility and save BindingSet using CAS
  H->>A: subscribe_entities for bound entities
  A-->>H: Initial snapshot
  H-->>V: Local snapshot with binding version
  loop State changes
    A-->>H: Entity delta
    H->>H: Reduce state, apply profile and quality
    H-->>V: Visual delta by instance and slot
  end
  A--xH: Connection lost
  H-->>V: Mark observations stale or unknown
  H->>A: Reconnect and resubscribe
  A-->>H: Full snapshot
```

The backend authenticates and the user manually binds an entity to an instance slot. A snapshot establishes initial state. Later deltas update the visual projection through the bound profile. Disconnection changes observation quality independently of geometry. A new complete snapshot establishes freshness after reconnect.

| Need | Candidate native command | Policy |
| --- | --- | --- |
| Authentication | WS auth; get_config for limited diagnosis | auth_required, denied, unalloyable; no credentials in Ui |
| States | subscribe_entities with list of IDs; get_states punctual | prefer initial snapshots and compact deltas; no frequent chickening of the whole house |
| Entities | config/entity_registry/list_for_display; list/get_entries if allowed | keep a stable ID when exposed, validate schema; use compact list where enough |
| Devices, areas, plants | config/device_registry/list; config/area_registry/list; config/floor_registry/list | have capacity according to version/permits; partial result tagged |
| Services | get_services | optional for UI capabilities and F7+; do not execute in F5/F6 |
| History | REST /api/history/period, bounded | out of the minimum F5; only opt-in user, never context agent |
| Actions | call_service, only cases allowed F7+ | validate user Habitat, binding, target and service; do not expose arbitrary forwarding |
| Changes in registers | specific events if authorized and supported, if not manual/journal refresh | not subscribe to all events, minimize data |

HA1–HA3 document or implement these commands. Do not assume universal availability or permissions: test version, authorized capabilities and payload; the frontend does not connect directly to backend token. An entity without registration may have status, and a registry may contain disabling entities without status. Do not match device_id, entity_id, area_id and floor_id with instance_id/space_id/floor_id from Habitat. Tests on disposable HA and real response fixtures, without using inhabited house.

**Connection modes.** The Supervisor app declares `homeassistant_api: true` when it includes the integration and connects only after user activation. It uses `ws://supervisor/core/websocket` and `http://supervisor/core/api` as applicable with `SUPERVISOR_TOKEN` (HA2). This proxy has HA Core administrator privileges. The integration does not need `hassio_api`, `hassio_role`, `/config`, or Docker access. A URL and dedicated token are also supported when the required commands work with narrower permissions. In standalone mode the administrator configures the matching WebSocket and REST endpoints with a dedicated token or verified official OAuth flow. Prefer a nonadministrator user when read permissions suffice. Verify TLS for remote access. Allow local HTTP only after an explicit decision on a private network. Keep the HA token separate from Habitat sessions and Codex credentials. Removing or replacing a connection requires reconciliation of bindings. Only the trusted application and adapter process can access the credential.

**Synchronization.** Load the authorized inventory after authentication. Retain the current entity ID and registry ID mapping and only visual attributes needed by bindings. Subscribe to bound entities or a bounded visible subset. Tag each connection with a generation ID. An initial snapshot replaces the cache. Deltas add, change, or remove states and attributes, distinguishing deletion from null. Discard frames from older generations. When the `BindingSet` changes, reconcile a new filtered subscription with a fresh snapshot and a local cursor. Use ping/pong for health and jittered backoff for retries. On disconnect, mark observations stale and require a snapshot before reporting healthy. An unchanged light can be fresh while connected even if `last_changed` is old. Use telemetry TTL only where appropriate. When subscriptions are unsupported, show degraded status and provide an explicit, bounded point-in-time fallback. Offline HA does not block the catalog, editor, or compiler.

**Manual mapping.** Filter authorized inventory deterministically by area, device, and domain. The UI shows the physical instance and its semantic slots, such as a lamp’s `illumination`, a TV’s `display` or `power`, and a cover’s `position`. The user chooses each link, including any decision to share one state across multiple instances. An instance may use multiple slots or entities. The backend checks attribute and type compatibility and saves a versioned `BindingSet` using CAS. Unbound instances appear as decoration or unlinked. Compatible changes preserve IDs. Duplication, catalog copying, asset import, and transfer to another installation do not copy `entity_id`. Reconcile renames by stable registry ID when available. Otherwise mark the binding pending and ask the user to select again. Tombstone a removed or physically replaced instance. Suspend a binding when its slot becomes incompatible. The application calculates the impact for human review and keeps HA data outside Codex.

**Human writes (F7+).** An authorized user must explicitly invoke an allowlisted action through a control linked to a permitted instance and profile. The server verifies Habitat identity, target, domain, service, binding version, state, and parameters. HA applies its own permissions. The Supervisor token carries administrator privileges independently of the user, so enforce Habitat’s own deny-by-default RBAC. Prefer idempotent on and off controls, display the target and observed result, and require confirmation where appropriate. Exclude generic service forwarding, bulk actions, alarms, locks, doors, and hazardous heating by default. A successful response leaves the physical outcome pending until observed. On timeout, mark the outcome uncertain and reconcile before any retry. Simulation has no write route. Audit actions and verify denials for AI prompts, CSRF, insufficient permissions, changed entities, and revocation. Codex remains unable to read or control HA.

## Live visual runtime, profiles, and simulation (F5)

Separate a published snapshot of architecture and a stream of observations. UI download manifest and assets with hash/revision; The state doesn't trigger GLB recompilation. A BindingSet versioned, modified only by an authorized person, links instances/slots or zones to HA entities by stable ID when available. A Declarative BehaviorProfile translates healthy attributes into visual channels with narrowed values, without JS scripts or HA calls. Compatibility of each clip with manifest, duration and axle is verified; lack of clip implies static indicator, not scene failure. Each interactive object retains independent identity.

```json
{
  "schema_version": "1.0",
  "binding_set_version": 2,
  "revision_id": "rev_001",
  "bindings": [
    {"instance_id":"cover_synthetic","slot_id":"position","entity_id":"cover.demo",
     "profile_id":"cover_inverse_v1","confirmed":true}
  ],
  "profiles":[
    {"id":"cover_inverse_v1","domain":"cover","attribute":"current_position",
     "range":[0,100],"inverse":true,"channel":{"kind":"clip","name":"open"},
     "missing":"unknown","interpolation":"estimated"}
  ]
}
```

For the illustrative inverted cover, in the valid range p = 0–100 the visual value is t = 1 − p/100. A normal cover uses t = p/100. Missing, ambiguous, nonnumeric, or out-of-range values are unknown and may show a warning. A light uses reported on/off, intensity, and RGB. A door uses a verified sensor class. Climate controls present the reported unit and state. Sensitive attributes require authorization. When clips interpolate a fan or cover between verified states, label the interpolation estimated and reconcile contradictory observations.

Live and Simulation use separate observation ports with the same pure projection. Simulation starts from an authorized snapshot with timestamps, then uses only its simulated adapter and ephemeral namespace. Label the simulated controls. On exit, discard simulation updates and fetch a new live snapshot. Never replay a simulated action to HA. The first live runtime is observer only. Any later human action module has separate identity, confirmation, and reconciliation rules ([Direct Home Assistant integration (F5)](#direct-home-assistant-integration-f5)). Profiles contain no URLs, services, or executable scripts.

**Events and camera.** Normalize events from the native WebSocket or bounded degraded snapshots. Preserve actual timing provenance. Use opt-in declarative rules, priority, debounce, cooldown, a bounded queue, and explainable focus. Manual camera input pauses automatic focus. Respect room permissions and reduced motion. Show fire or water observations as sensor information, separate from a certified safety system.

**Performance.** Provide basic and high presets and render on demand. Invalidate on state, camera, or animation changes and stop the loop or release GPU resources when hidden as appropriate. Use static batching, room or floor LOD, culling, and bounded textures. Measure BVH picking, cached shadows, postprocessing, and procedural shaders on mobile, Companion, and desktop before adoption. F5 has no acceptance requirement for photorealism, GTAO, smoke shaders, or 4K export. Reference project metrics are not Habitat benchmarks.

**Home Assistant view.** The app’s Ingress panel is the first target. Standalone uses its own authenticated session. An optional F6 card or panel may use the authenticated read API with CSP and origin checks. Keep HA tokens outside the browser. Verify Safari and iOS, limited WebGL, and 2D fallback without requiring WebCodecs.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-ha-02"></a>R-HA-02 | F5 | Bind manually, filter the inventory by domain or area, and reconcile registries. | Entity renaming preserves geometry and avoids silent reassignment. Duplicates remain unbound. |
| <a name="r-ha-03"></a>R-HA-03 | F5 | Subscribe over WebSocket, process snapshot and deltas, reconnect, and distinguish unknown, unavailable, and stale. | Show timestamp and quality on disconnection. WebSocket is the primary state path. |
| <a name="r-live-02"></a>R-LIVE-02 | F5 | Use typed profiles, clips, and normalized values with attribute and device variation. | Inversion works for a cover. Missing or out-of-range values do not produce misleading animation. |
| <a name="r-live-03"></a>R-LIVE-03 | F5 | Isolate simulation and allow opt-in visual events with a priority queue. | Simulation cannot write HA. Manual navigation pauses event-driven focus. |
| <a name="r-ha-04"></a>R-HA-04 | F7+ | Accept only explicit, confirmed human actions through the UI and backend with allowlisting and permissions per instance and service. | Prompting, selecting an object, simulation, and uncertain retries cannot cause actual actions. |
| <a name="r-ha-01"></a>R-HA-01 | F5 | Use the native backend HA observer with no dependency on Gateway or Codex. | Verify Supervisor and standalone WebSocket modes and credential isolation, with zero writes in F5–F6. |
| <a name="r-live-01"></a>R-LIVE-01 | F5 | Separate scene manifests, mappings, and profiles from observations. | Process HA state changes without recompiling the GLB. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-13"></a>AC-13 | Disposable HA Core with Gateway absent and Codex stopped | Connect via WebSocket | Authenticate using the selected mode, obtain the authorized inventory, and receive a snapshot and deltas. |
| <a name="ac-14"></a>AC-14 | A registry command denied or unsupported | Check the connection | Distinguish denied from unsupported and mark partial data explicitly. Keep the existing credential scope. |
| <a name="ac-15"></a>AC-15 | The HA WebSocket disconnects | The viewer updates and the client reconnects | Geometry and catalog remain available, observations become stale or unknown, and a new snapshot replaces the old connection generation. |
| <a name="ac-16"></a>AC-16 | An entity renamed or missing from a partial response | Reconcile the binding | Resolve by stable ID where available. Otherwise mark the binding pending and retain its record. |
| <a name="ac-18"></a>AC-18 | A selected lock or garage door | Attempt an action in F1–F6 | Habitat performs no HA action. |
| <a name="ac-21"></a>AC-21 | HA user or credential access, or a Codex grant, is revoked during active work | Process the next operation or event | End access and affected subscriptions, invalidate tokens where supported, and maintain local cache and audit policy. |
| <a name="ac-32"></a>AC-32 | An inverted cover at 20% and then unknown | Project the state | The visual value is 0.8, labeled estimated or observed as appropriate. Unknown is displayed separately from zero. |
| <a name="ac-33"></a>AC-33 | A live scene with HA data | Enter simulation and use its controls | Simulation remains isolated and produces zero HA writes. Returning to live obtains a new snapshot. |
| <a name="ac-34"></a>AC-34 | Simultaneous events while the user moves the camera | View the scene | Prioritized focus pauses during manual navigation without inventing state or flooding the view. |
| <a name="ac-43"></a>AC-43 | Two lamps with one shared asset and independent manual bindings | One entity turns on | Only its instance changes. The other state is preserved without recompiling GLB or calling AI. |
| <a name="ac-51"></a>AC-51 | An unchanged HA state with a healthy connection, followed by disconnection | Evaluate freshness | The value is valid while connected, stale after disconnection, and unknown when absent. Never infer off. |
| <a name="ac-54"></a>AC-54 | An authorized user sees an instance and compatible entity | Confirm the binding | Save via CAS for the binding set and slot, using the local UI without an agent or model call. |
| <a name="ac-57"></a>AC-57 | Explicitly approved F7+ actions | Try selection, an AI prompt, simulation, and an allowlisted human action | Only the authorized, confirmed human action executes. Wait for observed state and avoid retries with uncertain effects. |

## Related acceptance scenarios

[AC-17](security-and-privacy.md#ac-17), [AC-22](editor-and-viewer.md#ac-22), [AC-46](asset-catalog.md#ac-46), [AC-52](security-and-privacy.md#ac-52), [AC-58](api-and-jobs.md#ac-58).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
