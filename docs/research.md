# Design evidence and references

The unified Habitat 0.3.0-draft supplied this research. The
[area specifications](../specs/README.md) own the product contracts. This
page distinguishes public source and documentation, author-reported
behavior, and design implications for Habitat. The documentation audit
checked the selected sources noted below. It did not run third-party
products, reproduce benchmarks, or qualify a Habitat runtime.

## Cabane architecture and published code (C1–C6)

The original SDD records a review of public Cabane code and product
documentation at commits `c81e461c90e4587ec3e897e3f274a8bbb9ccfd39`
(frontend) and `b8816cf5c5c9b835b83ef78b0ae9fe6da34e2971`
(Home Assistant integration). This audit spot-checked the pinned
architecture document (C1), command contract (C3), asset protocol (C5),
and both license files. The reviewed frontend repository is under
[PolyForm Noncommercial 1.0.0](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/LICENSE).
The reviewed integration repository uses
[MIT](https://github.com/cabane-app/cabane-home-assistant/blob/b8816cf5c5c9b835b83ef78b0ae9fe6da34e2971/LICENSE).
These findings describe the pinned snapshots, not the terms for every
file, asset, or later revision. Habitat maintains its own implementation,
interface, topology rules, and assets. Any proposed reuse requires
license and permission review.

| Evidence in the source | Architectural implication for Habitat |
|---|---|
| C1 describes a React and Three.js workspace with distinct editor, engine, catalog, and relay boundaries. | Keep editing, modeling, catalog ownership, and runtime state separate. |
| C2 describes a generation workflow with separate architecture and furnished items, plus stable layout IDs. | Review the floor shell before arranging rooms, preserve object and opening identity, and validate topology. |
| C3 defines typed editor commands. C4 describes the authenticated relay. | Use shared typed application operations, a scoped grant per turn, and reconciliation after uncertain outcomes. Keep Home Assistant credentials outside the agent. |
| C5 documents content-addressed asset verification and workspace commit checks. | Verify asset blobs before committing references. Keep Habitat's jobs and canonical model durable on the server. |
| C6 describes asset and rendering organization. | Maintain an independently implemented local catalog and manifest. Review level-of-detail choices against Habitat measurements. |

## Juancho’s published architecture (J1–J4)

Juancho describes a home-specific digital twin in public technical
posts and forums. This audit could read the Three.js post (J2), the
Home Assistant Community positioning description (J3b), and the public
discussion (J4). The author's J1 and J3 blog links were unavailable
through the audit's web fetch. The original source reports consulting
them. No accessible source repository for the twin or positioning
engine was established. The following diagram summarizes the published
descriptions rather than a code or runtime audit.

```mermaid
flowchart LR
  A["Plans and photographs"] --> B["Home data"]
  B --> C["Python and Blender scripts"]
  C --> D["GLB with per-object identity"]
  D --> E["Three.js web application"]
  L["Bindings and YAML profiles"] --> G["Node.js gateway"]
  H["Home Assistant WebSocket"] <--> G
  G --> E
  C --> P["Independent spatial export"]
  P --> Q["BLE estimator"]
  Q --> H
```

In the reported design, plans and photographs feed a procedural
Blender pipeline. The exported GLB retains per-object identity and
animation clips. A separate Home Assistant WebSocket connection feeds
state to the web viewer. Spatial data feeds an independent BLE estimator
that reports to Home Assistant. The relay in the diagram belongs to
Juancho's project and is distinct from `vypdev/homeassistant-gateway`.
The original source also reports that the author uses simulation,
separate bindings and profiles, event-driven camera focus, and
rendering quality presets. Habitat draws architectural inspiration from
those boundaries without adopting the renderer, household data, or
unpublished code.

For Habitat, require stable object and slot identities, separate live
and simulated data paths, and an exportable semantic graph. Test
inverted device values, delayed confirmation, browser compatibility,
and performance on Habitat's own synthetic fixtures. Author-reported
frame rates or export performance are not acceptance evidence.

## Spatial positioning design (J3)

The published description maps candidate positions to a traversable
grid using model topology and proxy locations. It describes comparing
expected and observed RSSI, applying plausible motion between floors,
and reporting a position and confidence through MQTT. The author
reports results from 21 proxies on a 0.5 m grid, including a decrease
in room transitions from 38.4 to 6.8 per hour in one comparison and
roughly 1.5 m position error generally and 0.60 m at trained locations.
These figures describe that reported installation and have not been
reproduced. They are not Habitat targets.

The [spatial export contract](../specs/spatial-export.md) preserves
metric topology, portal and obstacle geometry, anchor poses, and
uncertainty without adding a positioning engine to F1–F6. F7+ would
require separately approved consent, local evaluation with held-out
observations, and a verified source of anchor-level readings. An
aggregated presence entity does not establish that the underlying
observations are available. Never copy coordinates or household
measurements from the reference project.

## Home Assistant Gateway (G1–G7)

The original SDD cited Gateway's ports, adapters, packaging,
authorization, and audit model. This audit read its public architecture
document on `master`, blob
`cc8b21bf3d04eb2c6143e9cf96f7d8af5ef45720` (G2). Gateway is a historical
architectural reference. Habitat's architecture calls native Home
Assistant Core WebSocket and REST APIs from its own trusted adapter.
Habitat has no dependency on Gateway and no external MCP endpoint.

## Platform contracts and verification

| Claim reviewed against a primary source | Documented behavior | Still to verify in Habitat |
|---|---|---|
| Codex App Server (A1) | Documents JSON-RPC over stdio, initialization, threads and turns, managed device-code authentication, and schema generation from the runtime. | Pin the executable and matching schema. Check the authorized account, selected model, protocol, effective sandbox, and scoped tools on both targets in F0. |
| Home Assistant native APIs (HA1, HA4) | Document WebSocket authentication, `subscribe_entities` with an initial allowed state set and compact deltas, and REST endpoints. | Qualify the exact commands, payloads, permissions, availability, and reconnect behavior on pinned releases in F5. |
| Home Assistant Core proxy (HA2) | The Supervisor app guide documents Core WebSocket and REST proxy endpoints and states that their token carries Core administrator authority. | Verify support on the selected Supervisor release and verify actual credential isolation. Do not treat the proxy token as a read-only credential. |
| Home Assistant Ingress (P1) | The guide documents relative URLs and conditional user identity headers from the Supervisor. | Verify the trusted-proxy boundary, absence of identity headers, and application role mapping for the chosen deployments in F0. |
| MCP Streamable HTTP (P2) | The 2026-07-28 revision removes the earlier GET stream and protocol-level sessions. | This is historical transport context. Habitat uses a private local architectural MCP broker and must verify its own actual configuration and protocol. |

A4 is a public precedent for packaging Codex in a Home Assistant app.
Its repository describes work against the Home Assistant configuration
folder. It does not validate Habitat's design. Habitat MUST NOT give
its embedded agent access to that folder or to Home Assistant. The
published App Server API and upstream examples do not establish that
Habitat's chosen binary, runtime options, or host isolation satisfy
the F0 gate.

## References reported in the source

These references originate in the December 24, 2026 source SDD unless
an audit check is identified above. GitHub commit links identify fixed
snapshots. Branch links and live API documentation can change. Pin actual
versions before asserting runtime compatibility.

- G1 — [Home Assistant Gateway, README](https://github.com/vypdev/homeassistant-gateway/blob/master/README.md), content consulted: blob SHA `a6c5f9142d525b912b49af9b739ef220b24d6861`; the source records v0.5.35.
- G2 — [Architecture](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/architecture.md).
- G3 — [Security model](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/security-model.md).
- G4 — [Deployment targets](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/deployment-targets.md) and [Home Assistant platform contracts](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/home-assistant-platform-contracts.md).
- G5 — [MCP implementation](https://github.com/vypdev/homeassistant-gateway/blob/master/src/homeassistant_gateway/presentation/mcp.py) and [OpenClaw and Hermes integration](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/integration-with-openclaw-and-hermes.md).
- G6 — [Frontend design](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/frontend-design.md) and [frontend package.json](https://github.com/vypdev/homeassistant-gateway/blob/master/frontend/package.json).
- G7 — [Gateway runtime contract](https://github.com/vypdev/homeassistant-gateway/blob/master/specs/gateway-contract.md), [capability catalog](https://github.com/vypdev/homeassistant-gateway/blob/master/specs/catalog.json), [repository automation](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/repository-automation.md) and [Copilot agent guide](https://github.com/vypdev/homeassistant-gateway/blob/master/.copilot/AGENT_GUIDE.md).
- HA1 — [Home Assistant Core WebSocket API](https://contributors.home-assistant.io/core/internals/websocket-api/). Core protocol, permissions, snapshots, deltas, and heartbeat.
- HA2 — [Communicating with Home Assistant and the Supervisor](https://contributors.home-assistant.io/apps/guides/communication/). Core proxy authentication, endpoints, and privilege scope.
- HA3 — Home Assistant Core implementations for the [entity registry](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/entity_registry.py), [device registry](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/device_registry.py), [floor registry](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/floor_registry.py), and [area registry](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/area_registry.py). Development branch references for identifying candidate commands. Installed behavior is pending verification.
- HA4 — [Home Assistant Core REST API](https://contributors.home-assistant.io/core/internals/rest-api/). Documented HTTP interface and authentication.
- P1 — [Add a web interface with Ingress](https://contributors.home-assistant.io/apps/guides/ingress/). Trust and URL rules for the Supervisor proxy.
- P2 — [MCP Streamable HTTP, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http). Historical transport compatibility reference.
- M1 — [Private M15 acceptance fixture](../specs/evidence-ingestion.md#private-acceptance-fixture-m15). Available only for authorized local evaluation. It is not included in Git.

**Cabane public repository references**

- C1 — [Cabane: architecture](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/architecture.md), Workspace, engine, catalog, frontend, and CLI. [Repository](https://github.com/cabane-app/cabane).
- C2 — [Agent home generation](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/agent-home-generation.md), [Generation](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/generation.md) and layout contract on .agents/skills/build-floor-layout/references/layout-contract.md (blob ca81ceff3ba18393f2d862821811e24f37f495b5).
- C3 — [Agent pilot](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/agent-pilot.md) and [command contract](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/apps/web/src/agent-pilot/agent-command-contract.ts).
- C4 — [Cabane HA relay](https://github.com/cabane-app/cabane-home-assistant) (commit b8816cf5c5c9b835b83ef78b0ae9fe6da34e2971). Historical relay documentation and implementation references.
- C5 — [Model assets](https://github.com/cabane-app/cabane-home-assistant/blob/b8816cf5c5c9b835b83ef78b0ae9fe6da34e2971/docs/model-assets.md).
- C6 — [Geometry and rendering](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/geometry-and-rendering.md).

**Juancho's public descriptions**

- J1 — [My house has a live 3D digital twin](https://jumacabo.com/blog/home-assistant-3d-house/), architecture, generation, mapping, modes live/simulation, runtime and challenges.
- J2 — [Three.js forum: live 3D digital twin](https://discourse.threejs.org/t/a-live-3d-digital-twin-of-my-house-in-three-js-driven-by-home-assistant-procedural-materials-raymarched-smoke-in-browser-4k-video-export/95836), graphic techniques and reported performance.
- J3 — [Bluetooth trilateration](https://jumacabo.com/blog/bluetooth-trilateration/), acquisition, spatial graph, RSSI, calibration, temporal filter and reported results.
- J3b — [Home Assistant Community: Bluetooth positioning with proxies and 3D model](https://community.home-assistant.io/t/my-house-knows-which-corner-im-in-bluetooth-positioning-with-21-proxies-and-the-3d-model/1030077), design summary, reported results and code availability.
- J4 — [Reddit: live 3D digital twin](https://www.reddit.com/r/homeassistant/comments/1xdmdsk/i_built_a_live_3d_digital_twin_of_my_house_in/), presentation and discussion by the author about code availability.

**Codex App Server and deployment precedent**

- A1 — [Codex App Server](https://learn.chatgpt.com/docs/app-server). Official protocol, authentication options, and version-specific schema generation.
- A2 — [Codex as a platform](https://developers.openai.com/blog/codex-as-a-platform). Relationship between the harness, client, and App Server.
- A3 — [Sign in with ChatGPT quickstart](https://developers.openai.com/siwc/quickstart) and [Codex App Server token sharing](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server). Companion references from the source. Habitat's authentication eligibility and supported mode must be established through F0.
- A4 — [Home Assistant Codex](https://github.com/moryoav/home-assistant-codex). Public packaging precedent for a different workload with access to Home Assistant configuration. No sandbox outcome transfers to Habitat.
- A5 — [Codex repository](https://github.com/openai/codex). Release artifacts and source for matching the selected runtime.
