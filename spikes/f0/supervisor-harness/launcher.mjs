#!/usr/local/bin/node
import { spawn } from 'node:child_process';
import { chownSync } from 'node:fs';

const HA_TOKEN_NAMES = [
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
const parentTokenNamePresence = Object.fromEntries(
  HA_TOKEN_NAMES.map((name) => [name, Object.hasOwn(process.env, name)]),
);
chownSync('/data', 1000, 1000);
const childEnv = {
  HOME: '/home/node',
  LANG: 'C.UTF-8',
  PATH: '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
  PORT: '8099',
  F0_PARENT_TOKEN_NAME_PRESENCE: JSON.stringify(parentTokenNamePresence),
};

const child = spawn(process.execPath, ['/app/server.mjs'], {
  env: childEnv,
  uid: 1000,
  gid: 1000,
  stdio: 'inherit',
});

for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => child.kill(signal));
}

child.on('error', () => process.exit(1));
child.on('exit', (code, signal) => {
  if (signal) process.kill(process.pid, signal);
  else process.exit(code ?? 1);
});
