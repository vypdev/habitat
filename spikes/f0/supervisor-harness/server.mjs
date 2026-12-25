#!/usr/local/bin/node
import { createHash, randomUUID } from 'node:crypto';
import {
  closeSync,
  constants as fsConstants,
  existsSync,
  openSync,
  readFileSync,
  writeFileSync,
} from 'node:fs';
import { createServer } from 'node:http';

const PORT = Number(process.env.PORT ?? '8099');
const DATA_FILE = '/data/f0-synthetic-marker.json';
const ALLOWED_PROXY = '172.30.32.2';
const FORBIDDEN_ENV_NAMES = [
  'SUPERVISOR_TOKEN',
  'SUPERVISOR_ACCESS_TOKEN',
  'SUPERVISOR_API_TOKEN',
  'HASSIO_TOKEN',
  'HASSIO_ACCESS_TOKEN',
  'HA_TOKEN',
  'HA_ACCESS_TOKEN',
  'HOME_ASSISTANT_TOKEN',
  'HOMEASSISTANT_TOKEN',
  'SUPERVISOR_HOMEASSISTANT_TOKEN',
];

const forbiddenEnvNamesPresent = FORBIDDEN_ENV_NAMES.filter((name) =>
  Object.hasOwn(process.env, name));
if (forbiddenEnvNamesPresent.length > 0) {
  process.stderr.write('F0 harness child environment contains forbidden names\n');
  process.exit(78);
}

function loadOrCreateMarker() {
  if (existsSync(DATA_FILE)) {
    const stored = JSON.parse(readFileSync(DATA_FILE, 'utf8'));
    if (stored.version !== 1 || typeof stored.marker !== 'string' ||
        !stored.marker.startsWith('synthetic-f0-')) {
      throw new Error('invalid synthetic /data marker');
    }
    return stored.marker;
  }
  const marker = `synthetic-f0-${randomUUID()}`;
  writeFileSync(DATA_FILE, `${JSON.stringify({ version: 1, marker })}\n`, {
    flag: 'wx',
    mode: 0o600,
  });
  return marker;
}

const marker = loadOrCreateMarker();
const markerSha256 = createHash('sha256').update(marker).digest('hex');
const instanceId = randomUUID();
const parentTokenNamePresence = JSON.parse(process.env.F0_PARENT_TOKEN_NAME_PRESENCE ?? '{}');

function environmentOpenStatus(pid) {
  let fd;
  try {
    fd = openSync(`/proc/${pid}/environ`, fsConstants.O_RDONLY);
  } catch (error) {
    return {
      openable: false,
      error_code: typeof error?.code === 'string' ? error.code : 'UNKNOWN',
    };
  }
  closeSync(fd);
  return { openable: true, error_code: null };
}

// Test access to the parent/init environment without reading any bytes.
const processEnvironmentAccess = {
  parent: environmentOpenStatus(process.ppid),
  container_init: environmentOpenStatus(1),
};

function peerAddress(request) {
  const address = request.socket.remoteAddress ?? '';
  return address.startsWith('::ffff:') ? address.slice('::ffff:'.length) : address;
}

const server = createServer((request, response) => {
  if (peerAddress(request) !== ALLOWED_PROXY) {
    response.writeHead(403, { 'content-type': 'text/plain; charset=utf-8' });
    response.end('forbidden\n');
    return;
  }
  if (request.method !== 'GET' ||
      (request.url !== '/' && request.url !== '/f0/status')) {
    response.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' });
    response.end('not found\n');
    return;
  }

  const body = {
    app: 'habitat-f0-supervisor-harness',
    version: '0.1.4',
    instance_id: instanceId,
    node_arch: process.arch,
    node_version: process.version,
    server_uid: process.getuid(),
    ingress_prefix_header_present:
      typeof request.headers['x-forwarded-prefix'] === 'string' ||
      typeof request.headers['x-ingress-path'] === 'string',
    ingress_user_id_header_present:
      typeof request.headers['x-remote-user-id'] === 'string',
    forbidden_token_names_in_child: FORBIDDEN_ENV_NAMES.filter((name) =>
      Object.hasOwn(process.env, name)),
    parent_token_name_presence: parentTokenNamePresence,
    process_environment_access: processEnvironmentAccess,
    marker_sha256: markerSha256,
  };
  response.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
  response.end(`${JSON.stringify(body)}\n`);
});

server.listen(PORT, '0.0.0.0', () => {
  process.stdout.write('F0 Supervisor harness listening on port 8099\n');
});

for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => server.close(() => process.exit(0)));
}
