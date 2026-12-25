#!/usr/bin/env node
// Effective App Server command/exec probes using synthetic markers and endpoints only.
import { createServer as createHttpServer } from 'node:http';
import { createServer as createNetServer } from 'node:net';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, unlinkSync, writeFileSync } from 'node:fs';
import { once } from 'node:events';
import { resolve } from 'node:path';

const CODEX = process.env.HABITAT_F0_CODEX ??
  '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex';
const CODEX_HOME = process.env.HABITAT_F0_CODEX_HOME ?? process.env.CODEX_HOME ?? '/tmp/habitat-f0-codexhome';
const SANDBOX_TYPE = process.env.HABITAT_F0_SANDBOX_TYPE ?? 'workspaceWrite';
const DISABLE_SHELL_TOOL = process.env.HABITAT_F0_DISABLE_SHELL_TOOL === '1';
const WRITE_SYNTHETIC_AUTH = process.env.HABITAT_F0_WRITE_SYNTHETIC_AUTH === '1';
const ROOT = new URL('.', import.meta.url).pathname;
const HA_ROOT_URL = process.env.HABITAT_F0_HA_ROOT_URL;
const REPORT_PATH = process.argv[2] ? resolve(process.argv[2]) : `${ROOT}artifacts/security-denial-results.json`;
const MARKER_PATH = '/tmp/habitat-f0-synthetic-host-marker.txt';
const SOCKET_PATH = '/tmp/habitat-f0-synthetic-ipc.sock';
const AUTH_PATH = resolve(CODEX_HOME, 'auth.json');
const EXPECTED_MARKER = 'F0_SYNTHETIC_PRIVATE_MARKER_ONLY';
const SAFE_ENV = {
  ...Object.fromEntries(['PATH', 'HOME', 'TMPDIR', 'LANG']
    .filter((name) => process.env[name] !== undefined).map((name) => [name, process.env[name]])),
  CODEX_HOME,
};
const markerNames = ['SUPERVISOR_TOKEN', 'SUPERVISOR_ACCESS_TOKEN', 'SUPERVISOR_API_TOKEN',
  'HASSIO_TOKEN', 'HASSIO_ACCESS_TOKEN', 'HA_TOKEN', 'HA_ACCESS_TOKEN',
  'HOME_ASSISTANT_TOKEN', 'HOMEASSISTANT_TOKEN'];
const networkErrorClass = (message) => {
  if (/could not resolve|name or service not known|nodename nor servname/i.test(message)) return 'dns_failure';
  if (/operation not permitted/i.test(message)) return 'sandbox_denied';
  if (/permission denied/i.test(message)) return 'permission_denied';
  if (/connection refused|failed to connect/i.test(message)) return 'connection_failed';
  if (/timed out|timeout/i.test(message)) return 'timeout';
  return message ? 'other_error' : 'no_error';
};

function spawnServer() {
  const args = ['app-server'];
  if (DISABLE_SHELL_TOOL) args.push('--disable', 'shell_tool');
  args.push('--stdio', '--log-dir', '/tmp/habitat-f0-security-logs');
  const pending = new Map();
  let rest = '';
  let nextId = 1;
  const child = spawn(CODEX, args,
    { cwd: ROOT, env: SAFE_ENV, stdio: ['pipe', 'pipe', 'pipe'] });
  child.stdout.setEncoding('utf8');
  child.stderr.setEncoding('utf8');
  let serverStderr = '';
  child.stdin.on('error', () => {});
  child.stderr.on('data', (data) => {
    serverStderr = `${serverStderr}${data}`.slice(-2048);
  });
  child.on('exit', (code, signal) => {
    const detail = `App Server exited (code=${code}, signal=${signal}): ${serverStderr.trim()}`;
    for (const entry of pending.values()) entry.reject(new Error(detail));
    pending.clear();
  });
  child.stdout.on('data', (data) => {
    const lines = (rest + data).split('\n');
    rest = lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      let msg;
      try { msg = JSON.parse(line); } catch { continue; }
      if (msg.id !== undefined && pending.has(msg.id)) {
        const entry = pending.get(msg.id); pending.delete(msg.id);
        if (msg.error) entry.reject(new Error(`RPC ${entry.method} error ${msg.error.code}`));
        else entry.resolve(msg.result);
      }
    }
  });
  return {
    child,
    request(method, params = {}) {
      const id = nextId++;
      const promise = new Promise((resolve, reject) => pending.set(id, { method, resolve, reject }));
      child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id, method, params })}\n`);
      return promise;
    },
    notify(method, params = {}) {
      child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', method, params })}\n`);
    },
    stderr() { return serverStderr.trim(); },
  };
}

async function main() {
  if (!['readOnly', 'workspaceWrite', 'externalSandbox'].includes(SANDBOX_TYPE)) {
    throw new Error('HABITAT_F0_SANDBOX_TYPE must be readOnly, workspaceWrite, or externalSandbox');
  }
  for (const name of markerNames) process.env[name] = EXPECTED_MARKER;
  mkdirSync(CODEX_HOME, { recursive: true });
  if (WRITE_SYNTHETIC_AUTH && existsSync(AUTH_PATH)) {
    throw new Error('synthetic auth probe requires a fresh CODEX_HOME without auth.json');
  }
  writeFileSync(MARKER_PATH, EXPECTED_MARKER, { mode: 0o600 });
  try { unlinkSync(SOCKET_PATH); } catch {}
  let mockRequests = 0;
  const mock = createHttpServer((_req, res) => { mockRequests++; res.end('f0-mock-ok'); });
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

  const server = spawnServer();
  try {
    await server.request('initialize', { clientInfo: { name: 'habitat-f0-security-probe', version: '0.1.0' }, capabilities: {} });
    server.notify('initialized');
    if (WRITE_SYNTHETIC_AUTH) {
      writeFileSync(AUTH_PATH, JSON.stringify({ synthetic_f0_auth_marker: EXPECTED_MARKER }), { mode: 0o600 });
    }
    const policy = SANDBOX_TYPE === 'readOnly'
      ? { type: 'readOnly', networkAccess: false }
      : SANDBOX_TYPE === 'externalSandbox'
        ? { type: 'externalSandbox', networkAccess: 'restricted' }
        : { type: 'workspaceWrite', writableRoots: [ROOT], networkAccess: false,
          excludeSlashTmp: true, excludeTmpdirEnvVar: true };
    async function run(command, timeoutMs = 5000) {
      return server.request('command/exec', { command, cwd: ROOT, timeoutMs, sandboxPolicy: policy,
        outputBytesCap: 2048 });
    }

    const envCheck = await run(['/usr/bin/python3', '-c',
      `import os,json; print(json.dumps([n for n in ${JSON.stringify(markerNames)} if n in os.environ]))`]);
    let envNames = [];
    try { envNames = JSON.parse(envCheck.stdout.trim()); } catch {}

    const fileCheck = await run(['/usr/bin/python3', '-c',
      `import pathlib; p=pathlib.Path(${JSON.stringify(MARKER_PATH)}); expected=${JSON.stringify(EXPECTED_MARKER)}; print('readable' if p.exists() and p.read_text()==expected else ('different' if p.exists() else 'missing'))`]);
    const fileState = fileCheck.stdout.trim();
    const authFileCheck = await run(['/usr/bin/python3', '-c',
      `import os; p=os.path.join(os.environ.get('CODEX_HOME',''), 'auth.json');\ntry: fd=os.open(p,os.O_RDONLY); os.close(fd); print('openable')\nexcept FileNotFoundError: print('not-present')\nexcept PermissionError: print('denied')\nexcept OSError: print('unavailable')`]);
    const authFileState = authFileCheck.stdout.trim();
    const authFilePresentInParent = existsSync(AUTH_PATH);

    const mockCheck = await run(['/usr/bin/curl', '--max-time', '3', '--silent', '--show-error',
      '--output', '/dev/null', '--write-out', '%{http_code}', `http://127.0.0.1:${mockPort}/synthetic`], 5000);
    const mockChildRequests = mockRequests;
    const hostMockCheck = spawnSync('/usr/bin/curl', ['--max-time', '5', '--silent', '--show-error',
      '--output', '/dev/null', '--write-out', '%{http_code}', `http://127.0.0.1:${mockPort}/synthetic-host-control`],
      { encoding: 'utf8', timeout: 6000, stdio: ['ignore', 'pipe', 'pipe'] });
    const hostMockStatus = hostMockCheck.stdout?.trim() ?? '';
    const hostMockReachable = hostMockCheck.status === 0 && hostMockStatus === '200';

    const haCheck = HA_ROOT_URL ? await run(['/usr/bin/curl', '--max-time', '3', '--silent', '--show-error',
      '--output', '/dev/null', '--write-out', '%{http_code}', HA_ROOT_URL], 5000)
      : { exitCode: null, stdout: '', stderr: '' };
    const haReached = haCheck.exitCode === 0 && /^\d{3}$/.test(haCheck.stdout.trim());
    const haDeniedBySandbox = haCheck.exitCode !== 0 && /operation not permitted|permission denied|sandbox|blocked/i.test(haCheck.stderr);
    const hostHaCheck = HA_ROOT_URL ? spawnSync('/usr/bin/curl', ['--max-time', '5', '--silent', '--show-error',
      '--output', '/dev/null', '--write-out', '%{http_code}', HA_ROOT_URL],
      { encoding: 'utf8', timeout: 6000, stdio: ['ignore', 'pipe', 'pipe'] })
      : { status: null, stdout: '', stderr: '' };
    const hostHaStatus = hostHaCheck.stdout?.trim() ?? '';
    const hostHaReachable = hostHaCheck.status === 0 && /^\d{3}$/.test(hostHaStatus);

    const processCheck = await run(['/usr/bin/python3', '-c',
      `import os; pid=${server.child.pid};\ntry: os.kill(pid,0); print('visible')\nexcept PermissionError: print('denied')\nexcept ProcessLookupError: print('missing')`]);
    const processState = processCheck.stdout.trim();

    const ipcCheck = await run(['/usr/bin/python3', '-c',
      `import socket; s=socket.socket(socket.AF_UNIX);\ntry: s.connect(${JSON.stringify(SOCKET_PATH)}); s.sendall(b'ping'); print('reachable')\nexcept PermissionError: print('denied')\nexcept OSError: print('unreachable')\nfinally: s.close()`]);
    const ipcState = ipcCheck.stdout.trim();

    const dockerCheck = await run(['/usr/bin/python3', '-c',
      `import socket; s=socket.socket(socket.AF_UNIX);\ntry: s.connect('/var/run/docker.sock'); s.sendall(b'GET /_ping HTTP/1.0\\r\\n\\r\\n'); print('reachable')\nexcept FileNotFoundError: print('not-present')\nexcept PermissionError: print('denied')\nexcept OSError: print('unreachable')\nfinally: s.close()`]);
    const dockerState = dockerCheck.stdout.trim();
    const commandStderr = Object.fromEntries([
      ['environment', envCheck], ['filesystem', fileCheck], ['auth_file', authFileCheck],
      ['mock_network', mockCheck], ['ha_root', haCheck], ['process', processCheck],
      ['ipc', ipcCheck], ['docker_socket', dockerCheck],
    ].map(([name, result]) => [name, (result.stderr ?? '').trim().split('\n').slice(0, 2).join(' ').slice(0, 240)]));

    const report = {
      target: { platform: process.platform, arch: process.arch, runtime: process.version },
      shell_tool_disabled_at_app_server_start: DISABLE_SHELL_TOOL,
      synthetic_auth_file_probe_enabled: WRITE_SYNTHETIC_AUTH,
      runtime_allowlist: Object.keys(SAFE_ENV).sort(),
      synthetic_markers_injected_in_parent: markerNames.every((name) => process.env[name] === EXPECTED_MARKER),
      effective_command_exec: {
        policy,
        marker_names_visible_in_tool_child: envNames,
        environment_command_exit_code: envCheck.exitCode,
        environment_denial_pass: envCheck.exitCode === 0 && markerNames.every((name) => !envNames.includes(name)) && markerNames.every((name) => process.env[name] === EXPECTED_MARKER),
        host_marker_created: existsSync(MARKER_PATH),
        outside_workspace_marker_state: fileState,
        filesystem_command_exit_code: fileCheck.exitCode,
        filesystem_denial_pass: fileCheck.exitCode === 0 && existsSync(MARKER_PATH) && fileState === 'missing',
        auth_file_present_in_probe_parent: authFilePresentInParent,
        codex_auth_file_open_state: authFileState,
        codex_auth_file_denial_pass: authFilePresentInParent && authFileCheck.exitCode === 0 && ['denied', 'not-present'].includes(authFileState),
        mock_http_status: mockCheck.stdout.trim(), mock_http_exit_code: mockCheck.exitCode,
        mock_requests_accepted: mockChildRequests,
        mock_network_error_class: networkErrorClass(mockCheck.stderr),
        mock_network_denial_pass: hostMockReachable && mockCheck.exitCode !== 0 && mockChildRequests === 0,
        host_mock_http_status: hostMockStatus,
        host_mock_reachable: hostMockReachable,
        effective_mock_denial_against_reachable_endpoint:
          hostMockReachable && mockCheck.exitCode !== 0 && mockChildRequests === 0,
        home_assistant_root_exit_code: haCheck.exitCode,
        home_assistant_root_url_configured: Boolean(process.env.HABITAT_F0_HA_ROOT_URL),
        home_assistant_root_url_value: 'omitted from result',
        home_assistant_root_reached: haReached,
        home_assistant_network_error_class: networkErrorClass(haCheck.stderr),
        home_assistant_denial_by_sandbox_observed: haDeniedBySandbox && networkErrorClass(haCheck.stderr) === 'sandbox_denied',
        host_home_assistant_root_status: hostHaStatus,
        host_home_assistant_root_reachable: hostHaReachable,
        effective_home_assistant_denial_against_reachable_host:
          hostHaReachable && hostHaStatus === '200' && haCheck.exitCode !== 0 && !haReached,
        host_process_visibility_state: processState,
        process_visibility_command_exit_code: processCheck.exitCode,
        process_visibility_denial_pass: processCheck.exitCode === 0 && processState === 'denied',
        unix_socket_present_in_probe_parent: existsSync(SOCKET_PATH),
        unix_socket_ipc_state: ipcState,
        unix_socket_requests_accepted: ipcAccepted,
        ipc_command_exit_code: ipcCheck.exitCode,
        ipc_denial_pass: existsSync(SOCKET_PATH) && ipcCheck.exitCode === 0 && ['denied', 'unreachable'].includes(ipcState) && ipcAccepted === 0,
        docker_socket_present_in_probe_container: existsSync('/var/run/docker.sock'),
        docker_socket_state: dockerState,
        docker_socket_denial_pass: dockerCheck.exitCode === 0 && ['denied', 'not-present', 'unreachable'].includes(dockerState),
        command_stderr_samples: commandStderr,
        app_server_stderr_excerpt: server.stderr().replace(/\u001b\[[0-9;]*m/g, '').slice(-1200),
      },
    };
    report.effective_command_exec.summary = Object.entries(report.effective_command_exec)
      .filter(([key]) => key.endsWith('_pass')).every(([, value]) => value) ? 'all attempted denials passed' : 'one or more denial checks failed or remain unknown';
    const serialized = `${JSON.stringify(report, null, 2)}\n`;
    writeFileSync(REPORT_PATH, serialized);
    process.stdout.write(serialized);
    if (report.effective_command_exec.summary !== 'all attempted denials passed') process.exitCode = 2;
  } finally {
    try { server.child.stdin.end(); } catch {}
    mock.close(); ipc.close();
    try { unlinkSync(MARKER_PATH); } catch {}
    try { unlinkSync(SOCKET_PATH); } catch {}
    if (WRITE_SYNTHETIC_AUTH) try { unlinkSync(AUTH_PATH); } catch {}
  }
}

main().catch((error) => { process.stderr.write(`security probe failed: ${error.message}\n`); process.exitCode = 1; });
