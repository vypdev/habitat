#!/usr/bin/env node
// Read only the unauthenticated Home Assistant WebSocket greeting.
// No token, auth message, subscription, or API request is sent.
import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const endpoint = process.env.HABITAT_F0_HA_WS_URL;
if (!endpoint) throw new Error('Set HABITAT_F0_HA_WS_URL to an operator-approved local HA endpoint');
const reportPath = process.argv[2] ? resolve(process.argv[2]) : undefined;
const timeoutMs = 8000;

const report = await new Promise((resolveReport, reject) => {
  const ws = new WebSocket(endpoint);
  const timeout = setTimeout(() => {
    ws.close();
    reject(new Error('timed out waiting for the unauthenticated greeting'));
  }, timeoutMs);
  ws.addEventListener('message', (event) => {
    clearTimeout(timeout);
    try {
      const greeting = JSON.parse(String(event.data));
      const result = {
        observed_at: new Date().toISOString(),
        transport: 'WebSocket',
        runtime: process.version,
        authentication_sent: false,
        first_message_type: typeof greeting.type === 'string' ? greeting.type : 'unknown',
        ha_core_version: typeof greeting.ha_version === 'string' ? greeting.ha_version : null,
        result: greeting.type === 'auth_required' ? 'authentication_required' : 'unexpected_greeting',
      };
      ws.close();
      resolveReport(result);
    } catch (error) {
      ws.close();
      reject(new Error(`greeting was not valid JSON: ${error.message}`));
    }
  }, { once: true });
  ws.addEventListener('error', () => {
    clearTimeout(timeout);
    reject(new Error('WebSocket connection failed'));
  }, { once: true });
});

const serialized = `${JSON.stringify(report, null, 2)}\n`;
if (reportPath) writeFileSync(reportPath, serialized);
process.stdout.write(serialized);
if (report.result !== 'authentication_required' || !report.ha_core_version) process.exitCode = 2;
