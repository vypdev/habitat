# Design evidence and references

Research from the unified Habitat 0.3.0-draft source. The [area specifications](../specs/README.md) own the product contracts. These references document the evidence available when the source was written.

## Cabane architecture and published code (C1–C6)

The source reviewed the public repositories `cabane-app/cabane` and `cabane-app/cabane-home-assistant`, their product documentation, and their relay and command contracts. Cabane is a functional reference. The reviewed frontend uses PolyForm Noncommercial 1.0.0 and the HA integration uses MIT. Check any individual asset or file license before considering reuse. Habitat will implement its own interface, contracts, and assets.

| Observed subsystem | Evidence | Decision for Habitat |
|---|---|---|
| Domain boundaries | C1: React and Three.js client, engine, catalog, web host, CLI | Separate editor, catalog, model, and runtime. Use Lit and FastAPI. |
| Construction | C2: generation guide and layout. Architectural JSON is separate from items and metadata. | Use one semantic model per home and separate Construct, Review, and Arrange. |
| Integrity | C2: stable IDs, wall-to-opening relationships, junctions, and common building transforms | Model junctions and portals explicitly and derive repeatable topology. |
| Agent | C3: CLI submits typed editing commands with `expectedRevision`. The editor uses the same operations as the UI. | Share use cases, compare-and-swap, diff, draft validation, and dry runs. Extend edits to atomic batches. |
| Transport | C4: temporary authorization code, dedicated token, editor-scoped relay session, and revocation | Keep HA credentials outside the agent. Use an isolated local broker with a grant per turn. |
| Persistence | C3/C5: browser-side editing, explicit publication, GLB digests, and validation before commit | Keep the authority on the Habitat server and retain jobs when the UI closes. |
| Rendering | C6: reusable catalog, materials, scene optimization, and verified imported assets | Keep a local catalog by type, render on demand, use LOD, and define a separate manifest. |

The command descriptors in `apps/web/src/agent-pilot/agent-command-contract.ts` advertise read, build, arrange, and mapping operations. The `agent-command-executor` applies editor actions. In `custom_components/cabane/agent_transport.py`, the relay registers WebSocket editor commands and HTTP CLI endpoints. `agent_relay.py` retains session state and bounded pending responses. The serving editor responds without giving the agent the HA credential. A timeout or expiration leaves the edit outcome uncertain, so inspect state before retrying. Asset digest checks and explicit publication support storing the blob separately from the document.

Habitat uses a single home and can continue jobs after the browser closes. It has its own topology and validation rules. The embedded agent has no source repository access and can edit only through authorized product use cases.

Review each floor shell before adding furnishings. Arrange confirmed rooms first. Structural changes reopen review of the affected dependencies. The same edit is visible in 2D, 3D, and the agent proposal.

## Juancho’s published architecture (J1–J4)

The author describes his digital twin on Reddit, his blog, the HA forum and the Three.js forum. The two linked technical publications were consulted, not just the Reddit post. **It has not been possible to audit the source code of the twin or the positioning engine:** the author himself declares that he has not published it because the generation still depends on his home. What follows differs what the author of our design described and does not claim that Habitat inherits its implementation.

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

Plans and photographs feed the Blender pipeline. The GLB and the gateway’s live Home Assistant connection feed the web viewer independently. A separate export feeds the BLE estimator, which reports its result to Home Assistant.

The post J1 describes a procedural model, GLB export with clips, web UI, separate configuration of associations and device behavior and a WebSocket adapter. In J2 they document their shaders, lighting, catching BVH and visual tests. J3 describes topological export of Blender, Bayesian position filter, BLE acquisition and MQTT output. In J4 he states that the generator's generalization is pending. The development and performance time figures are claims by its author, not independent benchmarks.

| Engineering finding | Risk/design inference | Concrete application to Habitat |
| --- | --- | --- |
| Data → Blender → GLB, do not draw the house manually in Blender | Specific Scripts can be attached to a single dwelling | Fixed code generator JSON socket validated; We don't generate arbitrary Python code for every house. |
| Node with metadata and device animation | losing identifiers when merging geometry prevents picking/state | Persistent IDs, manifest node, versioned clips, decoupled profiles |
| Association and behavior in independent archives | geometry should not know HA IDs or particular rules | `BindingSet` and `BehaviorProfile` declaration, edition in UI, export JSON/YAML optional |
| HA provides states and automations | duplicate logic would produce two sources of truth | HA is authority; Habitat normalizes visualization, does not calculate home business rules |
| Interaction expects state confirmation, not just command success | accepted order does not involve physical action | Pending machine → Observed/Unknown/Denied; F7 after approvals |
| Event-focused camera | event storm distracts or exposes presence | priority queue, throttling, opt-in, pause and accessibility |
| Simulated mode part of the actual state | mixing snapshots with live can run something unexpected | simulated session without credentials or HA write path, clear tag, discard on return |
| Performance profiles and graphical assets | expensive lighting and dynamic shadows in mobile | rendering on demand, LOD, static batching; only effects by preset and benchmark |
| Model serves location, not just visual | a decorative mesh does not provide reliable volumes or routes | Export of passable space/obstacles/portals, anchors and calibration review |
| Simulated testing and actual observation | tests could interact with inhabited home | synthetic fixtures/replay, never execute actions on actual installation |

**Disaggregation of J2 graphic decisions:** their surfaces use processed materials with shaders (wood, tiles and fabrics); The smoke effects are volumetric, and it keeps a pool of lights shared instead of a costly light per object. Describes accelerated picking by spatial hierarchy, solar shadow cache, post-processed and render when the scene changes. During movement you can reduce quality and restore it by stopping. Your own report mentions 60 FPS on iPhone and export 4K in browser; That benchmark hasn't been replicated. For Habitat this advises separating graphic quality from dimensional fidelity, selecting assets by catalog, using installation when it does not affect identity, and defining a budget by preset before adopting shaders, postprocessed or video export.

**J1 backend design:** the gateway Node.js maintains HA connection by WebSocket, transforms states to the frontend, and the scene applies poses and animations without generating the solids again. The configuration of links and profiles separates the details of the installation of the render; a single model serves both general view and stays. The author explains that he previously exported static images and the combination of states was growing rapidly; interactive runtime eliminates that multiplication of precalculated renders. Habitat transfers these responsibilities to the native backend adapter and the normalizer of [Live visual runtime, profiles, and simulation (F5)](../specs/home-assistant-integration.md#live-visual-runtime-profiles-and-simulation-f5)without a Gateway MCP service. Juancho's Node.js gateway is a layer of its application that translates WebSocket; It's not equivalent to our genetic intermediation project. Author's tests use Playwright and simulation; our tests will have reproducible synthetic states with timestamps and missing data.

**Proposed product extension: catalog of reusable objects.** J1 describes furniture and lamps obtained from photos, a house generated from Python data, individually labeled objects and GLB export with nodes and animations. This supports the separation between HA model, instance and link, but the article does not demonstrate a reusable versioned model catalog, an asset editor or a deduplication system. C1/C2 and C6 do provide catalog and placement ideas. Habitat turns that combination into an explicit contract of its own: a 3D design is stored once, it is instanced in so many floors/estancias/poses as indicated by the user, and each instance has a separate physical identity and binding. See [Reusable 3D asset catalog (F3/F4/F6)](../specs/asset-catalog.md#reusable-3d-asset-catalog-f3f4f6); do not copy assets, appearance or unpublished code.

The author identifies real problems: inverted-positioned awnings, shutters whose status is only confirmed at the end, login inside the panel and Safari restrictions. For Habitat they are translated into configurable and tested normalizers; Estimated and cancelable marked interpolation; test Ingress/Companion and external login where applicable; progressive degradation without relying on Chromium exclusive APIs. Your effects code is not available; will not copy your aesthetics. The first viewfinder will have its own architectural style, simple, consistent and readable.

## Spatial positioning design (J3)

The engine documented by Juancho belongs to a different responsibility of 3D visualization. Its export includes enclosures, connections, stairs, proxies in 3D coordinates and obstacles. Estimates the position by comparing expected and received RSSI intensities on a passable grid; incorporates attenuation, calibration, temporary transition, absence of signal and hysteresis. The article identifies both errors of clothing/position of the phone and poorly covered outdoor areas and false jumps in periods without signal. Publishes area, plant, coordinates and confidence for consumption of HA/visor by MQTT.

| Results reported by the author, not Habitat objectives | Context |
| --- | --- |
| 21 proxies, 0.5 m grid | specific installation, four floors; not universal minimum |
| 38.4 → 6.8 room/h changes; 15.5 → 1.9 jumps from floor/h | author comparison, ~90 minutes, no training sessions in that test |
| Error ~1.5 m general and ~0.60 m in trained areas | in seven points, some errors without training reached 2–3 m; no precision guarantee |
| Less error after calibration | sensitivity to sensor and session distribution, not automatic transfer to other home |

**BLE Pipeline Analysis (J3):** the article describes an offline phase that computes distances and obstacles crossings for each combination candidato/anclaand an online phase that compares expected RSSI with robust and fresh readings. The time model uses a prior of the previous moment, restricting graph displacements, and a likelihood of observations; adjusts offsets from hardware/dispositivo and consider absence of signal only when the proxy is active. Freeze during silence and apply hysteresis to avoid jumps. Local training contrasts fingerprints labeled with the model, but needs evaluation outside of trained points. We do not deduct universal RF loss values from their parameters: forged, furniture, orientation and proxies alter measurements. The collection of individual observations per proxy is a requirement of the engine, not a data that Bermuda or other integration necessarily delivers. Author uses own integration, WebSocket restricted access and MQTT discovery; the resolution of private devices remains within HA. These details motivate a minimal export contract, not copying its algorithms or integrating presence into the MVP.

Conclusion: perform **spatial-readiness** from the first version, without implementing an BLE algorithm. The canonical unit must be metric, the circulation graph must know portals and royal stairs, the muros/forjados must include volume and classes of material with uncertainty, the proxies require confirmed poses. Geometry gives a physical hypothesis; does not replace RSSI or ground truth data. A future extension F7+ must be an independent and opt-in service, with evidence on consensual/synthetic traces, without exporting IRK, without secret tracking and without stating reliable location of a minor or non-participating occupant. See [Spatial contract for extensions (F3/F6) and future presence engine (F7+)](../specs/spatial-export.md#spatial-contract-for-extensions-f3f6-and-future-presence-engine-f7).

## Codex App Server and Home Assistant precedents (A1–A5)

A1 documents the threads, turns and events protocol. A2 explains the function of harness. A3 describes authentication/use of the plan when the user is eligible. A4 is the repository `moryoav/home-assistant-codex`: App manifest, Dockerfile, worker and sandbox notes were inspected. The original worker is oriented to edit the HA configuration, with access to /config, and the product declares a real check of the sandbox in HAOS. Habitat must NOT inherit these privileges; take advantage of the experience of packaging, login headless, supervisor and isolation test. Application integration does not guarantee that App Server is compatible with all Supervisor's plates or versions: fix version and actual POC AMD64/ARM64.

Cabane's precedent shows a temporary external agent and a rich edition, Juancho's showing a durable model feeding a connected runtime, and Codex App Server allows them to be brought together in an integrated-agent experience. This does not show that automatic reconstruction of any PDF or scan is accurate. The proposal reduces risk through semantic tools and human validation.

## References reported in the source

The original SDD records these references as consulted on December 24, 2026. Its GitHub references describe files from Gateway and related projects. G1–G7 provide architectural context. The original reports rechecking J1, HA1, and HA2 for version 0.3. A contractual ADR must pin the applicable revision or tag and verify the deployed runtime.

- G1 — [Home Assistant Gateway, README](https://github.com/vypdev/homeassistant-gateway/blob/master/README.md), content consulted: blob SHA `a6c5f9142d525b912b49af9b739ef220b24d6861`; Announced version v0.5.35.
- G2 — [Architecture](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/architecture.md).
- G3 — [Security model](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/security-model.md).
- G4 — [Deployment targets](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/deployment-targets.md) and [Home Assistant platform contracts](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/home-assistant-platform-contracts.md).
- G5 — [MCP implementation](https://github.com/vypdev/homeassistant-gateway/blob/master/src/homeassistant_gateway/presentation/mcp.py) and [OpenClaw and Hermes integration](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/integration-with-openclaw-and-hermes.md).
- G6 — [Frontend design](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/frontend-design.md) and [frontend package.json](https://github.com/vypdev/homeassistant-gateway/blob/master/frontend/package.json).
- G7 — [Gateway runtime contract](https://github.com/vypdev/homeassistant-gateway/blob/master/specs/gateway-contract.md), [capability catalog](https://github.com/vypdev/homeassistant-gateway/blob/master/specs/catalog.json), [repository automation](https://github.com/vypdev/homeassistant-gateway/blob/master/docs/repository-automation.md) and [Copilot agent guide](https://github.com/vypdev/homeassistant-gateway/blob/master/.copilot/AGENT_GUIDE.md).
- HA1 — [Home Assistant Core WebSocket API](https://contributors.home-assistant.io/core/internals/websocket-api/), auth, subscribe_entities with snapshots and changes, get_states/get_services, call_service, permissions and heartbeat.
- HA2 — [Talk to Home Assistant and the Supervisor](https://contributors.home-assistant.io/apps/guides/communication/), Proxy Core WS/REST, homeassistant_api and official warning privileges administrator Core del token.
- HA3 — HA Core register implementation: [entity_registry.py](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/entity_registry.py), [device_registry.py](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/device_registry.py), [floor_registry.py](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/floor_registry.py), [area_registry.py](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/area_registry.py). Candidate commands; verify installed version and permissions before fixing them.

- P1 — [Home Assistant: Add a web interface with login](https://contributors.home-assistant.io/apps/guides/ingress/), official documentation consulted.
- P2 — [MCP Streamable HTTP specification, revision 2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/transports/streamable-http.mdx), consulted to avoid assuming that all revisions of the protocol hold sessions or streams GET. Set SDK compatibility per test.
- M1 — *Book of the building M15.pdf*, 493 pages, provided by the owner; private fixture described in [Private acceptance fixture M15](../specs/evidence-ingestion.md#private-acceptance-fixture-m15); is not attached or redistributed.

**Cabane (public repositories, code and documents; links to routes of the committee consulted:**

- C1 — [Cabane: architecture](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/architecture.md), workspace/engine/catalogue, frontend and CLI. [Repository](https://github.com/cabane-app/cabane).
- C2 — [Agent home generation](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/agent-home-generation.md), [Generation](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/generation.md) and layout contract on .agents/skills/build-floor-layout/references/layout-contract.md (blob ca81ceff3ba18393f2d862821811e24f37f495b5).
- C3 — [Agent pilot](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/agent-pilot.md) and [command contract](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/apps/web/src/agent-pilot/agent-command-contract.ts).
- C4 — [Cabane HA relay](https://github.com/cabane-app/cabane-home-assistant) (committee b8816cf5c5c9b835b83ef78b0ae9fe6da34e2971), docs/agent-relay.md, custom_components/cabane/agent_transport.py and agent_relay.py.
- C5 — [Model assets](https://github.com/cabane-app/cabane-home-assistant/blob/b8816cf5c5c9b835b83ef78b0ae9fe6da34e2971/docs/model-assets.md).
- C6 — [Geometry and rendering](https://github.com/cabane-app/cabane/blob/c81e461c90e4587ec3e897e3f274a8bbb9ccfd39/docs/product/geometry-and-rendering.md).

**Juancho (author's public sources, not source repository):**

- J1 — [My house has a live 3D digital twin](https://jumacabo.com/blog/home-assistant-3d-house/), architecture, generation, mapping, modes live/simulation, runtime and challenges.
- J2 — [Three.js forum: live 3D digital twin](https://discourse.threejs.org/t/a-live-3d-digital-twin-of-my-house-in-three-js-driven-by-home-assistant-procedural-materials-raymarched-smoke-in-browser-4k-video-export/95836), graphic techniques and reported performance.
- J3 — [Bluetooth trilateration](https://jumacabo.com/blog/bluetooth-trilateration/), acquisition, spatial graph, RSSI, calibration, temporal filter and reported results.
- J3b — [Home Assistant Community: Bluetooth positioning with proxies and 3D model](https://community.home-assistant.io/t/my-house-knows-which-corner-im-in-bluetooth-positioning-with-21-proxies-and-the-3d-model/1030077), design summary, reported results and code availability.
- J4 — [Reddit: live 3D digital twin](https://www.reddit.com/r/homeassistant/comments/1xdmdsk/i_built_a_live_3d_digital_twin_of_my_house_in/), presentation and discussion by the author about code availability.

**Codex App Server and precedents:**

- A1 — [Codex App Server](https://learn.chatgpt.com/docs/app-server)official protocol.
- A2 — [Codex as a platform](https://developers.openai.com/blog/codex-as-a-platform), relationship harness, client and App Server.
- A3 — [Sign in with ChatGPT quickstart](https://developers.openai.com/siwc/quickstart) and [Codex App Server, token sharing open source](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server)official authentication and eligibility; fix current contract, do not reuse tokens from other customers.
- A4 — [Home Assistant Codex](https://github.com/moryoav/home-assistant-codex), codex-cli-worker/config.yamlDockerfile, server.py, SANDBOX_TESTING.md; critical mass of packaging, monitoring and real verification of sandbox.
- A5 — [Codex Repository](https://github.com/openai/codex), reference for release pinning and protocol artifacts, without assuming compatibility of all versions.

References C1–C6 describe code/documentation actually inspected; the SHA of commit fix snapshots consulted: Cabane 09/12/2026 and Cabane HA 14/12/2026. J1–J4 supports findings narrated by the author, not code audit or independent replica. A1–A5 are sources of contrato/precedentes; its compatibility with the two Habitat targets has yet to be tested.
