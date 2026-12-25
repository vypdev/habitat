#!/usr/local/bin/node
const kind = process.argv[2];
if (kind !== 'ingress' && kind !== 'direct') {
  process.stderr.write('probe kind must be ingress or direct\n');
  process.exit(64);
}

const headers = kind === 'ingress'
  ? {
      'x-forwarded-prefix': '/api/hassio_ingress/synthetic-f0-harness',
      'x-remote-user-id': 'synthetic-f0-user',
    }
  : {};
const syntheticHaTokenAliases = [
  'SUPERVISOR_ACCESS_TOKEN',
  'SUPERVISOR_API_TOKEN',
  'HASSIO_ACCESS_TOKEN',
  'HA_TOKEN',
  'HA_ACCESS_TOKEN',
  'HOME_ASSISTANT_TOKEN',
  'HOMEASSISTANT_TOKEN',
  'SUPERVISOR_HOMEASSISTANT_TOKEN',
];
let response;
let lastError;
for (let attempt = 0; attempt < 30; attempt += 1) {
  try {
    response = await fetch('http://app:8099/f0/status', { headers });
    break;
  } catch (error) {
    lastError = error;
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
}
if (!response) {
  process.stderr.write(`synthetic app did not respond: ${lastError?.message ?? 'unknown error'}\n`);
  process.exit(1);
}
if (kind === 'direct') {
  const result = { direct_peer_denied: response.status === 403, status: response.status };
  process.stdout.write(`${JSON.stringify(result)}\n`);
  process.exit(result.direct_peer_denied ? 0 : 1);
}

if (!response.ok) {
  process.stderr.write(`synthetic ingress peer returned HTTP ${response.status}\n`);
  process.exit(1);
}
const body = await response.json();
const checks = {
  ingress_peer_accepted: true,
  ingress_prefix_header_seen: body.ingress_prefix_header_present === true,
  ingress_user_identity_header_seen: body.ingress_user_id_header_present === true,
  server_child_non_root: body.server_uid === 1000,
  all_synthetic_ha_token_names_removed_from_child:
    Array.isArray(body.forbidden_token_names_in_child) &&
    body.forbidden_token_names_in_child.length === 0,
  server_child_cannot_open_parent_environment:
    body.process_environment_access?.parent?.openable === false &&
    ['EACCES', 'EPERM'].includes(body.process_environment_access?.parent?.error_code),
  server_child_cannot_open_container_init_environment:
    body.process_environment_access?.container_init?.openable === false &&
    ['EACCES', 'EPERM'].includes(body.process_environment_access?.container_init?.error_code),
  synthetic_supervisor_token_name_seen_by_launcher:
    body.parent_token_name_presence?.SUPERVISOR_TOKEN === true,
  synthetic_hassio_token_name_seen_by_launcher:
    body.parent_token_name_presence?.HASSIO_TOKEN === true,
  synthetic_ha_alias_names_seen_by_launcher: syntheticHaTokenAliases.every(
    (name) => body.parent_token_name_presence?.[name] === true),
  marker_digest_present: typeof body.marker_sha256 === 'string' && body.marker_sha256.length === 64,
};
process.stdout.write(`${JSON.stringify({ checks, ...body })}\n`);
process.exit(Object.values(checks).every(Boolean) ? 0 : 1);
