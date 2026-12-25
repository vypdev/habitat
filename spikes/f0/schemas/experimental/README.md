# Experimental App Server schema overlay

These are the targeted experimental protocol schemas emitted by the pinned
ChatGPT Desktop Codex CLI `0.180.0-alpha.5.1` executable on Darwin arm64.
They complement the checked-in default protocol schema bundle; they do not
replace it. The generator was the runtime itself:

```sh
export HABITAT_F0_SCHEMA_TEMP="$(mktemp -d "${TMPDIR:-/tmp}/habitat-f0-schema.XXXXXX")"
mkdir -p "$HABITAT_F0_SCHEMA_TEMP/codex-home"
CODEX_HOME="$HABITAT_F0_SCHEMA_TEMP/codex-home" \
  /Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex \
  app-server generate-json-schema --experimental \
  --out "$HABITAT_F0_SCHEMA_TEMP/generated-schemas"
rm -rf "$HABITAT_F0_SCHEMA_TEMP"
```

The focused files are copied verbatim from that generated directory. Their
SHA-256 values are:

| File | SHA-256 |
|---|---|
| `ClientRequest.json` | `799647340b5ba7bbf45647feb70795a57c19aa5bf01b6a4793e181ba01eb6f48` |
| `v1/InitializeParams.json` | `c608ff6bdd94e661423dca9b44cd1dcea7eac610f74e1310284c61eab64280bc` |
| `v2/ThreadStartParams.json` | `337b2a853d85baf9ac9dadffdc3ca52c589674f05668c17ebd261a6dc25aba33` |
| `v2/ThreadStartResponse.json` | `7a1308a79691c77423adcc7245290f300bbeee3caa3c04fc4876350219d9a620` |

`InitializeParams` defines the experimental API capability. `ThreadStartParams`
defines the named `permissions` selector, which cannot be combined with the
legacy `sandbox` field. `ThreadStartResponse` exposes `activePermissionProfile`
so the client can verify which profile was selected. `ClientRequest` contains
the corresponding request union and adjacent experimental permission surfaces.
The selected profile and effective synthetic denials were exercised by
[`permission_profile_probe.mjs`](../../permission_profile_probe.mjs); see its
[recorded result](../../artifacts/permission-profile-results.json).

The field is experimental. This evidence does not establish a stable public
compatibility promise, a built-in tool allowlist, or deployment qualification.
