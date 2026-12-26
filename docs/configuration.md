# User-facing configuration

Configuration applies to the [area specifications](../specs/README.md). The example values are proposals from the design baseline.

## Configuration and example

- Home setup is idempotent and requires administrator permission. Name, floor count, and display units are optional. A different home requires a separate installation. Restore or reset explicitly replaces the existing home after export and authorization.
- The initial agent modes are `disabled` and `codex_app_server`. App Server manages official ChatGPT authentication, with a device code for headless hosts where supported. An official API key may be supported separately with the administrator’s billing choice. Use official authentication only. A ChatGPT account is separate from a Habitat user identity.
- Choose the model and reasoning effort from the capabilities reported by App Server and verify access with a harmless turn. Evaluate account and organization limits independently of what the catalog lists. Permission to authenticate and consent to send source data are independent.
- Accept PDFs, images, and user confirmations. Classify sensitivity and authorize the minimum necessary region or source. Manual editing works with the agent disabled.
- Home Assistant (F5) is optional. Use the Supervisor proxy or a configured URL and dedicated credential. Validate identity, registries, subscriptions, and effective permissions. The Supervisor proxy grants Core administrator access. Keep its credential in the trusted adapter and unavailable to the browser or agent. Prefer a dedicated user with narrower privileges when it can run the required commands.
- The local asset catalog accepts consented sources, display units, styles, categories, materials, and mesh and texture limits. Create assets from photographs or measurements. Only validated revisions can be activated. Instances without confirmed poses remain pending placement. The catalog has no remote publication.
- Configure worker counts, quotas, and per-stage limits. V1 allows multiple conversations and serializes mutating turns for the home. Use compare-and-swap for editor and agent changes. The independent Agent Worker is a selected F0 design; keep it unavailable until the complete topology passes the F0 gate.
- Initial UI locales are English and Spanish, with room for French. Include light, dark, and automatic themes, configurable language and units, density, and effects.
- The owner can edit the floor count without changing `home_id`. Import, export, restore, reset, and deletion follow the explicit authorization and retention rules.

The following is an illustrative configuration using placeholders and proposed
limits. It is not a deployed configuration.

```yaml
deployment:
  mode: supervisor
  data_dir: /data
home:
  initialization: single
  unit_display: m
agent:
  runtime: codex_app_server
  enabled: false
  auth_mode: managed_chatgpt_device
  model: default
  reasoning_effort: medium
  max_active_mutating_turns: 1
  remote_source_policy: deny
  max_wall_minutes_per_job: 45
  max_tool_calls_per_turn: 80
jobs:
  lease_seconds: 90
  heartbeat_seconds: 20
  max_attempts: 3
home_assistant:
  enabled: false
  connection_mode: supervisor_proxy
  endpoint: ws://supervisor/core/websocket
  credential_ref: supervisor-core-token
  state_transport: websocket
  heartbeat_seconds: 20
  disconnect_grace_seconds: 30
  human_actions_enabled: false
catalog:
  visibility: local_private
  max_mesh_mib: 25
  max_texture_dimension: 2048
  default_revision_policy: pinned
  auto_confirm_matches: false
  export_private_sources: false
```

The example uses Supervisor's documented Core WebSocket proxy address.
Verify that the selected Supervisor release and deployment support it.
`credential_ref` is a reference, never a credential value. Resolve Home
Assistant credentials only in the trusted backend adapter. Keep the agent
disabled until the [F0 isolation gate](../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate)
passes on that target. F1–F6 MUST NOT write to Home Assistant, regardless of
configuration. F7+ controls require separate approval.

Accept only supported runtime and sandbox options through validated
administrative configuration. Chat text cannot change those options or
authorize arbitrary URLs. `max_attempts: 3` is three attempts total, including
the initial attempt. Cancellation revokes the grant immediately; uncertain
effects require reconciliation before a retry. See the [approved F0 contract](../specs/agent-contract.md#conversation-and-turn-state).
