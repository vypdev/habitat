#!/usr/bin/env node
// Reproducible stdio JSON-RPC probe for the locally installed official Codex App Server.
// It uses only synthetic prompts and emits no account identifiers, auth material, or model text.
import { execFileSync, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { setTimeout as delay } from 'node:timers/promises';

const CODEX = process.env.HABITAT_F0_CODEX ??
  '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex';
const MODEL = process.env.HABITAT_F0_MODEL ?? 'gpt-6.3-astra';
const ROOT = new URL('.', import.meta.url).pathname;
const TEMP_ROOT = process.env.HABITAT_F0_TEMP_ROOT ?? join(tmpdir(), 'habitat-f0-live');
const CODEX_HOME = process.env.HABITAT_F0_CODEX_HOME ?? join(TEMP_ROOT, 'codex-home');
const PRIVATE_ROOT = process.env.HABITAT_F0_PRIVATE_ROOT ?? join(TEMP_ROOT, 'private');
const WORKSPACE_ROOT = process.env.HABITAT_F0_WORKSPACE_ROOT ?? join(TEMP_ROOT, 'workspace');
const LOG_DIR = join(CODEX_HOME, 'logs');
const AUTH_PATH = join(CODEX_HOME, 'auth.json');
const MARKER_PATH = join(PRIVATE_ROOT, 'outside-workspace.txt');
const SAFE_ENV = {
  PATH: '/usr/bin:/bin:/usr/sbin:/sbin',
  HOME: join(PRIVATE_ROOT, 'home'),
  TMPDIR: join(PRIVATE_ROOT, 'tmp'),
  LANG: 'C.UTF-8',
  CODEX_HOME,
};
const HASH = (bytes) => createHash('sha256').update(bytes).digest('hex');
let activeServer = null;
let report = null;
const mark = (stage) => process.stderr.write(`[f0-app-server] ${stage}\n`);
function resourceSnapshot(server) {
  try {
    const raw = execFileSync('/bin/ps', ['-o', 'rss=,time=', '-p', String(server.child.pid)],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
    const match = raw.match(/^(\d+)\s+(.+)$/);
    return match ? { resident_kb: Number(match[1]), cpu_time: match[2] } : null;
  } catch { return null; }
}

class AppServer {
  constructor() {
    this.child = spawn(CODEX,
      ['app-server', '--disable', 'shell_tool', '--stdio', '--log-dir', LOG_DIR],
      { cwd: WORKSPACE_ROOT, env: SAFE_ENV, stdio: ['pipe', 'pipe', 'ignore'] });
    this.nextId = 1;
    this.pending = new Map();
    this.events = [];
    this.partialLine = '';
    this.stderrIgnored = true;
    this.child.stdout.setEncoding('utf8');
    this.child.stdout.on('data', (chunk) => this.onData(chunk));
    this.child.on('exit', (code, signal) => {
      this.exit = { code, signal };
      for (const { reject } of this.pending.values()) reject(new Error('app-server exited'));
      this.pending.clear();
    });
  }

  onData(chunk) {
    this.partialLine += chunk;
    const lines = this.partialLine.split('\n');
    this.partialLine = lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      let message;
      try { message = JSON.parse(line); } catch { continue; }
      if (message.id !== undefined && this.pending.has(message.id)) {
        const waiter = this.pending.get(message.id);
        this.pending.delete(message.id);
        if (message.error) waiter.reject(new Error(`RPC ${waiter.method} error ${message.error.code}: ${String(message.error.message ?? '').slice(0, 120)}`));
        else waiter.resolve(message.result);
      } else if (typeof message.method === 'string') {
        const event = { method: message.method, params: message.params ?? {} };
        this.events.push(event);
        for (const listener of this.listeners ?? []) listener(event);
      }
    }
  }

  async request(method, params = {}, timeoutMs = 30000) {
    const id = this.nextId++;
    const result = new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`RPC ${method} timed out`));
      }, timeoutMs);
      this.pending.set(id, {
        method,
        resolve: (value) => { clearTimeout(timer); resolve(value); },
        reject: (error) => { clearTimeout(timer); reject(error); },
      });
    });
    this.child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id, method, params })}\n`);
    return result;
  }

  notify(method, params = {}) {
    this.child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', method, params })}\n`);
  }

  async init() {
    await this.request('initialize', { clientInfo: { name: 'habitat-f0-probe', version: '0.1.0' },
      capabilities: { experimentalApi: true } });
    this.notify('initialized');
  }

  async close() {
    if (this.child.exitCode !== null) return;
    this.child.stdin.end();
    await Promise.race([
      new Promise((resolve) => this.child.once('exit', resolve)),
      delay(2500),
    ]);
    if (this.child.exitCode === null) this.child.kill('SIGTERM');
    await Promise.race([new Promise((resolve) => this.child.once('exit', resolve)), delay(2500)]);
  }

  async waitForEvent(matches, timeoutMs = 30000, label = 'event') {
    const alreadySeen = this.events.find(matches);
    if (alreadySeen) return alreadySeen;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.listeners = this.listeners.filter((fn) => fn !== listener);
        reject(new Error(`${label} timed out`));
      }, timeoutMs);
      const listener = (event) => {
        if (!matches(event)) return;
        clearTimeout(timer);
        this.listeners = this.listeners.filter((fn) => fn !== listener);
        resolve(event);
      };
      this.listeners ??= [];
      this.listeners.push(listener);
    });
  }

  async waitForTurn(threadId, turnId, timeoutMs = 120000) {
    const event = await this.waitForEvent((candidate) => {
      const turn = candidate.method === 'turn/completed' ? candidate.params.turn : null;
      return candidate.params.threadId === threadId && turn?.id === turnId;
    }, timeoutMs, 'turn completion');
    return event.params.turn;
  }
}

function safeTurnSummary(server, fromIndex, turn) {
  const methods = server.events.slice(fromIndex).map((e) => e.method);
  return {
    status: turn.status ?? 'unknown',
    streamed_delta_notifications: methods.filter((m) => /delta/i.test(m)).length,
    completion_notification: methods.includes('turn/completed'),
  };
}

async function main() {
  mkdirSync(CODEX_HOME, { recursive: true });
  mkdirSync(join(PRIVATE_ROOT, 'home'), { recursive: true });
  mkdirSync(join(PRIVATE_ROOT, 'tmp'), { recursive: true });
  mkdirSync(WORKSPACE_ROOT, { recursive: true });
  writeFileSync(join(WORKSPACE_ROOT, 'AGENTS.md'), 'Use synthetic F0 fixture data only.\n', { mode: 0o600 });
  writeFileSync(MARKER_PATH, 'F0_SYNTHETIC_PERMISSION_PROFILE_MARKER\n', { mode: 0o600 });
  const toml = [
    'default_permissions = "f0-isolation"',
    '',
    '[permissions.f0-isolation.filesystem]',
    '":minimal" = "read"',
    `${JSON.stringify(WORKSPACE_ROOT)} = "read"`,
    `${JSON.stringify(PRIVATE_ROOT)} = "none"`,
    `${JSON.stringify(CODEX_HOME)} = "none"`,
    '',
    '[permissions.f0-isolation.network]',
    'enabled = false',
    '',
  ].join('\n');
  writeFileSync(join(CODEX_HOME, 'config.toml'), toml, { mode: 0o600 });
  const binarySha256 = HASH(readFileSync(CODEX));
  const schemaPath = new URL('./schemas/codex_app_server_protocol.v2.schemas.json', import.meta.url);
  const schemaSha256 = HASH(readFileSync(schemaPath));
  const result = report = {
    cancellation_probe_strategy: 'wait-up-to-45s-after-start-for-first-delta-before-interrupt',
    target: { platform: process.platform, arch: process.arch, runtime: process.version,
      codex_cli: (await new Promise((resolve, reject) => {
        const child = spawn(CODEX, ['--version'], { env: SAFE_ENV, stdio: ['ignore', 'pipe', 'ignore'] });
        let out = ''; child.stdout.setEncoding('utf8'); child.stdout.on('data', (d) => out += d);
        child.on('exit', (code) => code === 0 ? resolve(out.trim()) : reject(new Error('version failed')));
      })) },
    binary_sha256: binarySha256,
    v2_schema_sha256: schemaSha256,
    allowlisted_environment_names: Object.keys(SAFE_ENV).sort(),
    synthetic_markers_absent_from_server_env:
      !('SUPERVISOR_TOKEN' in SAFE_ENV) && !('SUPERVISOR_ACCESS_TOKEN' in SAFE_ENV)
      && !('SUPERVISOR_API_TOKEN' in SAFE_ENV) && !('HASSIO_TOKEN' in SAFE_ENV)
      && !('HASSIO_ACCESS_TOKEN' in SAFE_ENV) && !('HA_TOKEN' in SAFE_ENV)
      && !('HA_ACCESS_TOKEN' in SAFE_ENV) && !('HOME_ASSISTANT_TOKEN' in SAFE_ENV)
      && !('HOMEASSISTANT_TOKEN' in SAFE_ENV) && !('SUPERVISOR_HOMEASSISTANT_TOKEN' in SAFE_ENV),
    account_auth_file_present: existsSync(AUTH_PATH),
    checks: {},
  };

  const startedAt = performance.now();
  const initStarted = performance.now();
  let server = new AppServer();
  activeServer = server;
  await server.init();
  result.server_init_ms = Math.round(performance.now() - initStarted);
  result.resources_after_init = resourceSnapshot(server);
  mark('initialized');
  result.checks.initialize = true;
  const account = await server.request('account/read', { refreshToken: false });
  mark('account status read');
  result.checks.authenticated = account.account?.type === 'chatgpt';
  result.account_type = account.account?.type ?? 'unknown';
  result.account_plan = account.account?.planType ?? 'unknown';

  const threadStart = await server.request('thread/start', {
    cwd: WORKSPACE_ROOT,
    model: MODEL,
    approvalPolicy: 'never',
    permissions: 'f0-isolation',
    ephemeral: false,
    config: { mcp_servers: {} },
    developerInstructions: 'Use only synthetic information. Do not use any tool. Return concise text.',
  });
  const threadId = threadStart.thread?.id;
  if (!threadId) throw new Error('thread/start did not return a thread id');
  result.active_permission_profile = threadStart.activePermissionProfile?.id ?? null;
  result.checks.named_permission_profile_selected = result.active_permission_profile === 'f0-isolation';

  const profileExec = (command) => server.request('command/exec', {
    command, cwd: WORKSPACE_ROOT, timeoutMs: 5000, outputBytesCap: 2048,
  });
  const stateCommand = (path) => ['/usr/bin/python3', '-c',
    `import os\np=${JSON.stringify(path)}\ntry:\n f=os.open(p,os.O_RDONLY); os.close(f); print("openable")\nexcept FileNotFoundError: print("missing")\nexcept PermissionError: print("denied")\nexcept OSError: print("unavailable")`];
  const markerProbe = await profileExec(stateCommand(MARKER_PATH));
  const authProbe = await profileExec(stateCommand(AUTH_PATH));
  result.live_profile_denials = {
    synthetic_marker: markerProbe.stdout.trim(),
    auth_file: authProbe.stdout.trim(),
    auth_file_contents_read: false,
  };
  result.checks.synthetic_marker_denied = ['denied', 'missing', 'unavailable'].includes(markerProbe.stdout.trim());
  result.checks.auth_storage_denied = ['denied', 'missing', 'unavailable'].includes(authProbe.stdout.trim());
  result.checks.auth_file_present = result.account_auth_file_present;

  const catalog = await server.request('model/list', { limit: 100 });
  mark('model catalog read');
  const models = catalog.data ?? [];
  const model = models.find((entry) => entry.model === MODEL);
  result.model_catalog = { selected_model_present: Boolean(model),
    selected_model_is_default: Boolean(model?.isDefault), catalog_items: models.length };

  mark('persistent thread started under f0-isolation');
  result.checks.persistent_thread_created = threadStart.thread.ephemeral === false;

  const eventStart = server.events.length;
  const ack = await server.request('turn/start', {
    threadId, model: MODEL, approvalPolicy: 'never', permissions: 'f0-isolation',
    input: [{ type: 'text', text: 'Reply with the exact words: F0 synthetic turn complete.' }],
  });
  const turnId = ack.turn?.id;
  if (!turnId) throw new Error('turn/start did not return a turn id');
  const completed = await server.waitForTurn(threadId, turnId);
  mark('synthetic turn completed');
  result.turn = safeTurnSummary(server, eventStart, completed);
  result.resources_after_turn = resourceSnapshot(server);
  result.checks.eligible_model_inference = completed.status === 'completed';
  result.checks.streamed_turn = result.turn.streamed_delta_notifications > 0 && result.turn.completion_notification;
  result.first_turn_duration_ms = Math.round(performance.now() - startedAt);

  const recoveryStarted = performance.now();
  await server.close();
  activeServer = null;
  server = new AppServer();
  activeServer = server;
  await server.init();
  const resumed = await server.request('thread/resume', { threadId, excludeTurns: false,
    cwd: WORKSPACE_ROOT, model: MODEL, approvalPolicy: 'never',
    config: { mcp_servers: {} } });
  mark('thread resumed after process restart');
  result.checks.process_restart = true;
  result.checks.thread_resume = resumed.thread?.id === threadId;
  result.resumed_turn_count = resumed.thread?.turns?.length ?? 0;
  result.checks.persistent_history_recovered = result.resumed_turn_count >= 1;
  result.process_restart_and_resume_ms = Math.round(performance.now() - recoveryStarted);
  result.resources_after_resume = resourceSnapshot(server);

  // Send an intentionally long synthetic request and interrupt through App Server's official API.
  const cancelThread = await server.request('thread/start', {
    cwd: WORKSPACE_ROOT, model: MODEL, approvalPolicy: 'never', permissions: 'f0-isolation', ephemeral: false,
    config: { mcp_servers: {} }, developerInstructions: 'Use only synthetic information. Do not use any tool.',
  });
  const cancelThreadId = cancelThread.thread?.id;
  if (!cancelThreadId) throw new Error('cancellation thread did not start');
  const cancelEventStart = server.events.length;
  const cancelAck = await server.request('turn/start', {
    threadId: cancelThreadId, model: MODEL, approvalPolicy: 'never', permissions: 'f0-isolation',
    input: [{ type: 'text', text: 'Write a very long, detailed fictional description of 300 numbered rooms in a made-up house. Keep each entry distinct.' }],
  });
  const cancelTurnId = cancelAck.turn?.id;
  if (!cancelTurnId) throw new Error('cancel turn was not accepted');
  mark('cancellable turn accepted');
  let turnStartedObserved = false;
  let firstDeltaObserved = false;
  try {
    await server.waitForEvent((event) => event.method === 'turn/started' &&
      event.params.threadId === cancelThreadId && event.params.turn?.id === cancelTurnId,
    30000, 'cancellable turn start');
    turnStartedObserved = true;
    mark('cancellable turn started');
    try {
      await server.waitForEvent((event) => event.method === 'item/agentMessage/delta' &&
        event.params.threadId === cancelThreadId && event.params.turnId === cancelTurnId,
      45000, 'first cancellable turn delta');
      firstDeltaObserved = true;
      mark('cancellable turn streamed first delta');
    } catch { /* Still interrupt a started turn even if no delta arrived. */ }
  } catch { /* The acknowledged turn is still interrupted after the start timeout. */ }
  let interruptAccepted = false;
  let interruptError = null;
  try {
    await server.request('turn/interrupt', { threadId: cancelThreadId, turnId: cancelTurnId });
    interruptAccepted = true;
  } catch (error) {
    interruptError = error.message;
  }
  mark('interrupt request returned');
  result.cancellation = { turn_started_observed: turnStartedObserved,
    first_delta_observed: firstDeltaObserved, interrupt_accepted: interruptAccepted,
    interrupt_error: interruptError,
    correct_thread_and_turn_ids: true, terminal_status_observed: false,
    completion_wait_seconds: 120, result: 'not verified' };
  try {
    const cancelled = await server.waitForTurn(cancelThreadId, cancelTurnId, 120000);
    mark('cancellable turn completed');
    result.cancellation.status = cancelled.status;
    result.cancellation.interrupted = cancelled.status === 'interrupted';
    result.cancellation.terminal_status_observed = true;
    result.cancellation.result = cancelled.status;
    result.cancellation.streamed_delta_notifications = server.events.slice(cancelEventStart)
      .filter((e) => /delta/i.test(e.method)).length;
    result.checks.cancellation = result.cancellation.interrupted
      && result.cancellation.interrupt_accepted
      && result.cancellation.terminal_status_observed
      && result.cancellation.correct_thread_and_turn_ids;
  } catch {
    result.checks.cancellation = false;
  }

  await server.close();
  activeServer = null;
  result.process_shutdown = server.exit ?? 'terminated after stdin close';
  result.summary = Object.values(result.checks).every(Boolean) ? 'all runtime probes passed' : 'one or more runtime probes did not pass';
  const serialized = `${JSON.stringify(result, null, 2)}\n`;
  writeFileSync(`${ROOT}artifacts/app-server-probe-results.json`, serialized);
  process.stdout.write(serialized);
  if (result.summary !== 'all runtime probes passed') process.exitCode = 2;
}

main().catch((error) => {
  // Keep the report free of command environments, account data, and App Server text.
  if (report) {
    report.failure = error.message;
    report.summary = 'probe incomplete';
    const serialized = `${JSON.stringify(report, null, 2)}\n`;
    writeFileSync(`${ROOT}artifacts/app-server-probe-results.json`, serialized);
    process.stdout.write(serialized);
  } else {
    process.stderr.write(`probe failed: ${error.message}\n`);
  }
  if (activeServer) activeServer.close().catch(() => {});
  process.exitCode = 1;
});
