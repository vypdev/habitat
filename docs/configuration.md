# User-facing configuration

Configuration applies to the [area specifications](../specs/README.md). The example values are proposals from the design baseline.

## Configuration and example

- Home setup is idempotent and requires administrator permission. Name, floor count, and display units are optional. A different home requires a separate installation. Restore or reset explicitly replaces the existing home after export and authorization.
- The initial agent modes are `disabled` and `codex_app_server`. App Server manages official ChatGPT authentication, with a device code for headless hosts where supported. An official API key may be supported separately with the administrator’s billing choice. Use official authentication only. A ChatGPT account is separate from a Habitat user identity.
- Choose the model and reasoning effort from the capabilities reported by App Server and verify access with a harmless turn. Evaluate account and organization limits independently of what the catalog lists. Permission to authenticate and consent to send source data are independent.
- Accept PDFs, images, and user confirmations. Classify sensitivity and authorize the minimum necessary region or source. Manual editing works with the agent disabled.
- Home Assistant (F5) is optional. Use the Supervisor proxy or a configured URL and dedicated credential. Validate identity, registries, subscriptions, and effective permissions. The Supervisor proxy grants Core administrator access. Keep its credential in the trusted adapter and unavailable to the browser or agent. Prefer a dedicated user with narrower privileges when it can run the required commands.
- The local asset catalog accepts consented sources, display units, styles, categories, materials, and mesh and texture limits. Create assets from photographs or measurements. Only validated revisions can be activated. Instances without confirmed poses remain pending placement. The catalog has no remote publication.
- Configure worker counts, quotas, and per-stage limits. V1 allows multiple conversations and serializes mutating turns for the home. Use compare-and-swap for editor and agent changes. A remote worker is a later option.
- Initial UI locales are English and Spanish, with room for French. Include light, dark, and automatic themes, configurable language and units, density, and effects.
- Home: database capture, import/restore/reset, exportable deletion, number of plants editable unchanged home_id.

Example of illustrative configuration (does not include secrets):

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

Hostname is illustrative; Supervisor doesn't guarantee that DNS. Codex version/config/sandbox is not exposed to chat arguments; configurations allowed by list and validation. Proposed defaults subject to benchmarking. Credentials are only resolved in supervisor/infraestructura. Do not accept arbitrary source URLs.
