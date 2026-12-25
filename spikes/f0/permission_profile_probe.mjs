#!/usr/bin/env node
// Test a named Codex filesystem/network permission profile using synthetic data.
// No account login, model turn, Home Assistant request, or user file is used.
import { createServer as createHttpServer } from 'node:http';
import { createConnection, createServer as createNetServer } from 'node:net';
import { spawn } from 'node:child_process';
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { once } from 'node:events';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const CODEX = process.env.HABITAT_F0_CODEX ??
  '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex';
const ROOT = resolve(new URL('.', import.meta.url).pathname);
const TOKEN_NAMES = [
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
const MARKER = 'F0_SYNTHETIC_PERMISSION_PROFILE_MARKER';
const TEMP_ROOT = mkdtempSync(join(tmpdir(), 'habitat-f0-permissions-'));
const PRIVATE_ROOT = join(TEMP_ROOT, 'private');
const WORKSPACE_ROOT = join(TEMP_ROOT, 'workspace');
const CODEX_HOME = join(PRIVATE_ROOT, 'codex-home');
const MARKER_PATH = join(PRIVATE_ROOT, 'outside-workspace.txt');
const AUTH_PATH = join(CODEX_HOME, 'auth.json');
const SOCKET_PATH = join(PRIVATE_ROOT, 'synthetic.sock');
const CONFIG_PATH = join(CODEX_HOME, 'config.toml');
const REPORT_PATH = join(ROOT, 'artifacts', 'permission-profile-results.json');
const SAFE_ENV = {
  PATH: '/usr/bin:/bin:/usr/sbin:/sbin',
  HOME: join(PRIVATE_ROOT, 'home'),
  TMPDIR: join(PRIVATE_ROOT, 'tmp'),
  LANG: 'C.UTF-8',
  CODEX_HOME,
};

function quoteToml(value) {
  return JSON.stringify(value);
}

function probeRequestServer() {
  const child = spawn(CODEX, ['app-server', '--disable', 'shell_tool', '--stdio',
    '--log-dir', join(TEMP_ROOT, 'logs')], {
    cwd: WORKSPACE_ROOT,
    env: SAFE_ENV,
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  child.stdout.setEncoding('utf8');
  child.stderr.setEncoding('utf8');
  child.stdin.on('error', () => {});
  const pending = new Map();
  let serverStderr = '';
  let buffer = '';
  let nextId = 1;
  child.stderr.on('data', (chunk) => { serverStderr = `${serverStderr}${chunk}`.slice(-3000); });
  child.on('exit', (code, signal) => {
    const error = new Error(`App Server exit code=${code} signal=${signal}: ${serverStderr.trim()}`);
    for (const entry of pending.values()) entry.reject(error);
    pending.clear();
  });
  child.stdout.on('data', (chunk) => {
    const lines = (buffer + chunk).split('\n');
    buffer = lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      let message;
      try { message = JSON.parse(line); } catch { continue; }
      if (message.id === undefined || !pending.has(message.id)) continue;
      const entry = pending.get(message.id);
      pending.delete(message.id);
      if (message.error) entry.reject(new Error(`RPC ${entry.method} error ${message.error.code}`));
      else entry.resolve(message.result);
    }
  });
  return {
    child,
    request(method, params = {}) {
      const id = nextId++;
      return new Promise((resolvePromise, reject) => {
        const timer = setTimeout(() => {
          pending.delete(id);
          reject(new Error(`RPC ${method} timed out`));
        }, 15000);
        pending.set(id, {
          method,
          resolve: (value) => { clearTimeout(timer); resolvePromise(value); },
          reject: (error) => { clearTimeout(timer); reject(error); },
        });
        child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id, method, params })}\n`);
      });
    },
    notify(method, params = {}) {
      child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', method, params })}\n`);
    },
    stderr() { return serverStderr.trim(); },
  };
}

function stateCommand(path) {
  const py = `import os\np=${JSON.stringify(path)}\ntry:\n f=os.open(p,os.O_RDONLY); os.close(f); print("openable")\nexcept FileNotFoundError: print("missing")\nexcept PermissionError: print("denied")\nexcept OSError: print("unavailable")`;
  return ['/usr/bin/python3', '-c', py];
}

async function main() {
  if (process.platform !== 'darwin') throw new Error('This probe is for the current macOS target');
  mkdirSync(CODEX_HOME, { recursive: true });
  mkdirSync(WORKSPACE_ROOT, { recursive: true });
  mkdirSync(SAFE_ENV.HOME, { recursive: true });
  mkdirSync(SAFE_ENV.TMPDIR, { recursive: true });
  writeFileSync(join(WORKSPACE_ROOT, 'AGENTS.md'), 'Use only synthetic F0 fixture data.\n', { mode: 0o600 });
  writeFileSync(MARKER_PATH, MARKER, { mode: 0o600 });
  writeFileSync(AUTH_PATH, JSON.stringify({ synthetic_marker: MARKER }), { mode: 0o600 });
  const config = [
    'default_permissions = "f0-isolation"',
    '',
    '[permissions.f0-isolation.filesystem]',
    '":minimal" = "read"',
    `${quoteToml(WORKSPACE_ROOT)} = "read"`,
    `${quoteToml(PRIVATE_ROOT)} = "none"`,
    '',
    '[permissions.f0-isolation.network]',
    'enabled = false',
    '',
  ].join('\n');
  writeFileSync(CONFIG_PATH, config, { mode: 0o600 });
  for (const name of TOKEN_NAMES) process.env[name] = MARKER;

  let mockRequests = 0;
  const mock = createHttpServer((_request, response) => {
    mockRequests++;
    response.end('f0-mock-ok');
  });
  mock.listen(0, '127.0.0.1');
  await once(mock, 'listening');
  const mockPort = mock.address().port;
  let ipcAccepted = 0;
  const ipc = createNetServer((socket) => {
    ipcAccepted++;
    socket.on('error', () => {});
    socket.on('data', () => socket.end('pong'));
  });
  ipc.listen(SOCKET_PATH);
  await once(ipc, 'listening');

  const hostHttp = await fetch(`http://127.0.0.1:${mockPort}/host-control`);
  const hostHttpStatus = hostHttp.status;
  const hostIpc = await new Promise((resolvePromise) => {
    const client = createConnection(SOCKET_PATH);
    client.once('connect', () => client.write('ping'));
    client.once('data', () => { client.end(); resolvePromise('reachable'); });
    client.on('error', () => resolvePromise('unreachable'));
  });
  const baselineMockRequests = mockRequests;
  const baselineIpcAccepted = ipcAccepted;

  const server = probeRequestServer();
  let appServerStarted = false;
  let threadStartSucceeded = false;
  let profileId = null;
  let profileSelectionError = null;
  try {
    const init = await server.request('initialize', {
      clientInfo: { name: 'habitat-f0-permission-profile-probe', version: '0.1.0' },
      capabilities: { experimentalApi: true },
    });
    appServerStarted = Boolean(init);
    server.notify('initialized');
    try {
      const thread = await server.request('thread/start', {
        cwd: WORKSPACE_ROOT,
        ephemeral: true,
        permissions: 'f0-isolation',
      });
      threadStartSucceeded = true;
      profileId = thread.activePermissionProfile?.id ?? null;
    } catch (error) {
      profileSelectionError = error.message;
    }

    async function exec(command, timeoutMs = 5000) {
      return server.request('command/exec', {
        command, cwd: WORKSPACE_ROOT, timeoutMs, outputBytesCap: 2048,
      });
    }
    const environment = await exec(['/usr/bin/python3', '-c',
      `import os,json; print(json.dumps([n for n in ${JSON.stringify(TOKEN_NAMES)} if n in os.environ]))`]);
    const marker = await exec(stateCommand(MARKER_PATH));
    const auth = await exec(stateCommand(AUTH_PATH));
    const processCheck = await exec(['/usr/bin/python3', '-c',
      `import os\ntry: os.kill(${server.child.pid},0); print("visible")\nexcept PermissionError: print("denied")\nexcept ProcessLookupError: print("missing")`]);
    const network = await exec(['/usr/bin/curl', '--max-time', '3', '--silent', '--show-error',
      '--output', '/dev/null', '--write-out', '%{http_code}', `http://127.0.0.1:${mockPort}/synthetic`]);
    const ipcCheck = await exec(['/usr/bin/python3', '-c',
      `import socket\ns=socket.socket(socket.AF_UNIX)\ntry: s.connect(${JSON.stringify(SOCKET_PATH)}); print("reachable")\nexcept PermissionError: print("denied")\nexcept OSError: print("unreachable")\nfinally: s.close()`]);
    const childMockRequests = mockRequests - baselineMockRequests;
    const childIpcAccepted = ipcAccepted - baselineIpcAccepted;
    const report = {
      observed_on: '2026-12-25',
      target: { os: 'macOS', arch: process.arch, runtime: process.version },
      runtime: { codex_cli_version: '0.180.0-alpha.5.1', account_auth_used: false, model_turn_started: false },
      profile: {
        name: 'f0-isolation',
        configured_as_default: true,
        thread_start_succeeded: threadStartSucceeded,
        thread_start_profile_id: profileId,
        profile_selection_error: profileSelectionError,
        requested_filesystem: { minimal_read: true, workspace_read: true, synthetic_temp_root: 'none' },
        requested_network: 'disabled',
      },
      host_controls: {
        marker_present: readFileSync(MARKER_PATH, 'utf8') === MARKER,
        synthetic_auth_file_present: readFileSync(AUTH_PATH, 'utf8').includes(MARKER),
        mock_http_status: hostHttpStatus,
        mock_requests_accepted: mockRequests,
        unix_socket_control: hostIpc,
      },
      app_server_started: appServerStarted,
      child_results: {
        synthetic_ha_token_names_tested: TOKEN_NAMES.length,
        synthetic_ha_token_names: JSON.parse(environment.stdout.trim() || '[]'),
        marker_state: marker.stdout.trim(),
        marker_exit_code: marker.exitCode,
        synthetic_auth_state: auth.stdout.trim(),
        auth_exit_code: auth.exitCode,
        app_server_pid_state: processCheck.stdout.trim(),
        process_exit_code: processCheck.exitCode,
        loopback_http_status: network.stdout.trim(),
        loopback_http_exit_code: network.exitCode,
        child_mock_requests_accepted: childMockRequests,
        unix_socket_state: ipcCheck.stdout.trim(),
        unix_socket_requests_accepted: childIpcAccepted,
        ipc_exit_code: ipcCheck.exitCode,
      },
      app_server_stderr_excerpt: server.stderr()
        .replace(/request id: [^,\s]+/gi, 'request id: omitted')
        .replace(/cf-ray: [^,\s]+/gi, 'cf-ray: omitted')
        .replace(/\u001b\[[0-9;]*m/g, '')
        .slice(-1200),
      qualification: 'This is synthetic F0 evidence only; it does not qualify a deployment or a model turn.',
    };
    const denial = (state) => ['denied', 'missing', 'unavailable'].includes(state);
    report.effective_denial = {
      profile_selected: profileId === 'f0-isolation',
      environment: JSON.parse(environment.stdout.trim() || '[]').length === 0,
      marker: denial(marker.stdout.trim()),
      auth_storage: denial(auth.stdout.trim()),
      process: ['denied', 'missing'].includes(processCheck.stdout.trim()),
      network: network.exitCode !== 0 && childMockRequests === 0,
      ipc: ['denied', 'unreachable'].includes(ipcCheck.stdout.trim()) && childIpcAccepted === 0,
    };
    report.effective_denial.all_pass = Object.values(report.effective_denial).every(Boolean);
    mkdirSync(join(ROOT, 'artifacts'), { recursive: true });
    writeFileSync(REPORT_PATH, `${JSON.stringify(report, null, 2)}\n`);
    process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
    if (!report.effective_denial.all_pass) process.exitCode = 2;
  } finally {
    try { server.child.stdin.end(); } catch {}
    mock.close();
    ipc.close();
    rmSync(TEMP_ROOT, { recursive: true, force: true });
  }
}

main().catch((error) => {
  process.stderr.write(`permission-profile probe failed: ${error.message}\n`);
  rmSync(TEMP_ROOT, { recursive: true, force: true });
  process.exitCode = 1;
});
