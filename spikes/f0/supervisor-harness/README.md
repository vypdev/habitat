# Synthetic Supervisor app contract harness

This disposable fixture tests a sample add-on launcher's environment allowlist,
fixed-IP request gate, `/data` persistence, and process lifecycle. It uses no
Home Assistant API and no household data. The marker strings in Compose are
synthetic and are never logged or returned; only presence booleans are reported.

## Requirements

- Docker Engine reachable through the selected Docker context
- Docker Compose CLI plugin
- Python 3.11+
- ARM64 host for the recorded native ARM64 and emulated AMD64 runs

From the repository root, run:

```sh
docker compose --project-name habitat-f0-config \
  --file spikes/f0/supervisor-harness/compose.yaml config -q
python3 spikes/f0/supervisor-harness/run.py --target-arch arm64
python3 spikes/f0/supervisor-harness/run.py --target-arch amd64
```

## HAOS package check

This fixture was installed as a local experimental app on the maintainer's
Home Assistant Green on 2026-12-25. The target reported Core 2026.12.3,
Supervisor 2026.12.4, and OS 18.4; the app server reported Node v24.20.0,
`arm64`, and UID 1000. This is a package-contract test only: the app contains
no Habitat runtime, Codex App Server, or agent.

The first package build (0.1.0) returned 404 for its `/f0/status` entry. Build
0.1.1 declared `/` explicitly and still returned 404 because Supervisor
constructed a double-slash entry. Build 0.1.2 omitted `ingress_entry`, using
Supervisor's default `/`, and the Open Web UI route returned 200. Updating the
installed app from 0.1.1 to 0.1.2 succeeded.

Observed on the real target:

- Authenticated Home Assistant UI Ingress returned 200. The app observed the
  forwarding-prefix and remote user ID headers by presence only. No header
  values or user identity were retained.
- A request from Terminal & SSH directly to the app hostname and port returned
  HTTP 403.
- The launcher's parent environment contained the names `SUPERVISOR_TOKEN`
  and `HASSIO_TOKEN`; the launcher checked name presence without reading
  values. Its explicitly allowlisted UID-1000 server child contained none of
  ten tested HA token names.
- The synthetic `/data` marker SHA-256 stayed stable over the initial start,
  a Supervisor restart action followed by a manual start, and an explicit
  stop/start. Three distinct process instance IDs were observed.
- One Home Assistant app UI snapshot showed 27.48 MB RAM and 0% CPU for this
  small server. This is not an App Server or agent performance measurement.

The sanitized results are in
[`haos-harness-result.json`](../artifacts/haos-harness-result.json). The app
is stopped. Home Assistant's uninstall dialog warned that private app data
would be permanently deleted; removal is waiting for explicit confirmation.

To repeat on another authorized disposable HAOS target, copy this whole folder
to `/local_apps/habitat_f0_supervisor_harness` using Samba or Terminal & SSH,
refresh Settings > Apps, then install and start the local app. Use a Core
version that supports `X-Forwarded-Prefix` (the manifest requires 2026.12.0).
Inspect only booleans, process instance IDs, and the synthetic marker digest;
never retain `X-Remote-User-Id`. Verify a direct request from another app gets
403, then exercise restart and stop/start and compare the marker digest and
instance IDs. Keep the agent disabled: this fixture cannot pass agent
isolation.

Version 0.1.3 added a process-environment access check; version 0.1.4 keeps
it and treats errors from `open()` separately from `close()` so only open
denials count. The server child attempts read-only opens of
`/proc/<parent-pid>/environ` and `/proc/1/environ`, immediately closing any
successful descriptor without reading bytes. Both opens were denied with
EACCES or EPERM in native ARM64 and emulated AMD64 Compose runs. The 0.1.4
package was also rechecked on HAOS: on 2026-12-27 it was started manually,
returned HTTP 200 through authenticated UI Ingress, reported `arm64`, Node
`v24.20.0`, UID 1000, and no tested token names in the child, then was stopped.
The already visible Terminal & SSH transcript showed HTTP 403 for a request to
the app's direct hostname; that request was not run during this revalidation.
No entity state, service, HA API, registry, token value, or user ID value was
read or retained. This is sample app contract evidence only; it does not
qualify the Habitat Agent Worker or either deployment.

A later authenticated Chrome UI recheck on 2026-12-27 found the installed
0.1.4 app stopped, started it manually for a health response, then stopped it
again. The response reported ARM64, Node `v24.20.0`, UID 1000, both ingress
header-presence checks, and an empty `forbidden_token_names_in_child` list.
Only parent token-name presence booleans were observed; no token values or
user ID value were retained. No entity state or service was accessed, and no
app settings changed. The [sanitized UI record](../artifacts/home-assistant-f0-harness-ui-20261227.json)
is another harness-only observation, not Agent Worker evidence.

The runner builds and starts the app, probes the synthetic Ingress peer and
direct peer, restarts the container, then stops and starts it. Each successful
0.1.4 run checks fourteen conditions, including synthetic path and user-header
presence, ten synthetic HA-token names removed from the child, a UID-1000
server child, and the two process-environment open denials. The root launcher chowns only `/data`,
then starts the server with an explicit environment allowlist. The Compose
fixture drops every capability, then adds only `CHOWN`, `SETGID`, and `SETUID`
for that setup and privilege drop. The Supervisor manifest requests no
additional capabilities; its actual runtime behavior remains untested. The
runner records warm Compose-to-first-probe, restart and stop/start timings plus
one `docker stats` sample, then writes a sanitized JSON artifact under
`spikes/f0/artifacts/`. The timing run used cached images; it is not a cold
build benchmark. Its `finally` block removes that run's containers,
network, and volume. The host needs permission to use its Docker daemon.

During iteration, the server-child privilege drop first failed with `spawn EPERM`
while Compose dropped every capability. The final Compose fixture adds
only `CHOWN`, `SETGID`, and `SETUID` so the root launcher can change `/data`
ownership and start the child as UID/GID 1000. This is a package-launch check,
not evidence that App Server tools or the agent are isolated.

`arm64` is native only when the daemon host is ARM64. `amd64` is emulated on the
recorded ARM64 daemon. The artifact records host and container architectures,
requested platform, checks, and synthetic marker digests.

## Limits

In Compose, the `172.30.32.2` peer and all headers are synthetic and do not
prove Home Assistant authentication or trusted-proxy identity. The HAOS run
used the actual Supervisor Ingress route and a direct request from the
Terminal & SSH app; the server discarded the remote user ID value and recorded
only header presence. The sample package was installed and checked on one
HAOS target, but it is not Habitat and does not launch Codex App Server. This
harness cannot pass effective agent filesystem, process, network, IPC,
built-in-tool, or credential isolation, and it does not qualify a Habitat
deployment on Supervisor/HAOS or standalone Compose.
