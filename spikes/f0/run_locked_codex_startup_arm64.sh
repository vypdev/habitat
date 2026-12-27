#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
image=habitat-f0-codex-security:0.180.0-alpha.5.1-arm64
expected_image_id=sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d
runtime_lock="$repo_root/spikes/f0/codex-runtime"
artifact="$repo_root/spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json"
temp_root=$(mktemp -d "${TMPDIR:-/tmp}/habitat-f0-locked-codex.XXXXXX")
trap 'rm -rf "$temp_root"' EXIT HUP INT TERM
mkdir -m 700 -p "$temp_root/home" "$temp_root/cache"
cp "$runtime_lock/package.json" "$temp_root/package.json"
cp "$runtime_lock/package-lock.json" "$temp_root/package-lock.json"

npm_version=$(env -i PATH="$PATH" HOME="$temp_root/home" \
  NPM_CONFIG_USERCONFIG=/dev/null NPM_CONFIG_CACHE="$temp_root/cache" npm --version)
if ! (
  set -eu
  cd "$temp_root"
  env -i PATH="$PATH" HOME="$temp_root/home" \
    NPM_CONFIG_USERCONFIG=/dev/null NPM_CONFIG_CACHE="$temp_root/cache" \
    npm ci --ignore-scripts --no-audit --no-fund \
      --registry=https://registry.npmjs.org \
      --fetch-retries=0 --fetch-timeout=20000 --os=linux --cpu=arm64 \
      > "$temp_root/npm-ci.log" 2>&1
); then
  cat "$temp_root/npm-ci.log"
  exit 1
fi

image_id=$(docker image inspect --format '{{.Id}}' "$image")
image_platform=$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image")
if [ "$image_id" != "$expected_image_id" ] || [ "$image_platform" != linux/arm64 ]; then
  printf '%s\n' '{"probe":"locked Codex ARM64 protocol startup","result":"fail","failure_type":"cached_image_identity_mismatch"}' > "$artifact"
  cat "$artifact"
  exit 1
fi

if ! docker run --rm --pull=never --platform linux/arm64 --network=none \
  --read-only --cap-drop=ALL --security-opt no-new-privileges:true \
  --pids-limit 32 --memory 512m --cpus 1.0 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m,uid=1000,gid=1000,mode=1770 \
  --mount "type=bind,src=$repo_root/spikes/f0,dst=/workspace,readonly" \
  --mount "type=bind,src=$temp_root,dst=/locked-project,readonly" \
  --workdir /workspace --user 1000:1000 \
  --env PYTHONDONTWRITEBYTECODE=1 \
  --env HABITAT_F0_CODEX=/locked-project/node_modules/.bin/codex \
  --env HABITAT_F0_WORKSPACE=/tmp/f0-workspace \
  --env HABITAT_F0_SAFE_PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  --env CODEX_HOME=/tmp/f0-codex-home --env HOME=/tmp/f0-home \
  --env TMPDIR=/tmp/f0-tmp --env HABITAT_F0_LOG_DIR=/tmp/f0-logs \
  --entrypoint /usr/bin/python3 "$image" \
  /workspace/app_server_protocol_startup_probe.py > "$temp_root/probe.json"; then
  run_status=1
else
  run_status=0
fi

python3 - "$temp_root/probe.json" "$artifact" "$temp_root" "$npm_version" "$image_id" "$run_status" <<'PY'
import datetime
import hashlib
import json
import pathlib
import subprocess
import sys
from urllib.parse import urlparse

probe_path, artifact_path, install_root, npm_version, image_id, run_status = sys.argv[1:]
install_root = pathlib.Path(install_root)
repo_root = pathlib.Path(artifact_path).parents[3]
record = json.loads(pathlib.Path(probe_path).read_text(encoding="utf-8"))
lock_path = repo_root / "spikes/f0/codex-runtime/package-lock.json"
lock = json.loads(lock_path.read_text(encoding="utf-8"))
lock_packages = []
for path, item in sorted(lock["packages"].items()):
    if "resolved" not in item:
        continue
    lock_packages.append({
        "node_modules_path": path,
        "version": item["version"],
        "resolved": item["resolved"],
        "integrity": item["integrity"],
        "host": urlparse(item["resolved"]).netloc,
    })

inventory_path = repo_root / "spikes/f0/artifacts/runtime-license-inventory-arm64.json"
inventory = json.loads(inventory_path.read_text(encoding="utf-8"))["inventory"]
expected_manifests = {
    item["version"]: item["manifest_sha256"]
    for item in inventory["npm"]["codex_packages"]
}
installed_root = pathlib.Path(install_root) / "node_modules/@openai"
installed_manifests = {}
for package_path in (installed_root / "codex", installed_root / "codex-linux-arm64"):
    manifest_path = package_path / "package.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    installed_manifests[manifest["version"]] = hashlib.sha256(
        manifest_path.read_bytes()
    ).hexdigest()
binary_path = installed_root / "codex-linux-arm64/vendor/aarch64-unknown-linux-musl/bin/codex"
binary_sha256 = hashlib.sha256(binary_path.read_bytes()).hexdigest()
inventory_match = (
    installed_manifests == expected_manifests
    and binary_sha256 == inventory["codex_arm64_bundle"]["codex_binary_sha256"]
)
record["package_lock"] = {
    "lockfile_version": lock["lockfileVersion"],
    "sha256": hashlib.sha256(lock_path.read_bytes()).hexdigest(),
    "generated_with_npm": npm_version,
    "install_command": "npm ci --ignore-scripts --no-audit --no-fund --registry=https://registry.npmjs.org --fetch-retries=0 --fetch-timeout=20000 --os=linux --cpu=arm64",
    "network_registry": "registry.npmjs.org:443",
    "package_tarballs": lock_packages,
    "installed_package_count": len(installed_manifests),
    "wrapper_and_binary_match_existing_image_inventory": inventory_match,
    "installed_codex_manifest_sha256": installed_manifests,
    "native_binary_sha256": binary_sha256,
}
record["runner"] = {
    "image": "habitat-f0-codex-security:0.180.0-alpha.5.1-arm64",
    "image_id": image_id,
    "platform": "linux/arm64",
    "network": "none",
    "root_filesystem": "read-only",
    "source_mount": "spikes/f0 read-only",
    "locked_package_mount": "temporary npm ci result, read-only",
    "capabilities": "all dropped",
    "no_new_privileges": True,
    "user": "1000:1000",
    "pids_limit": 32,
    "memory_limit_mib": 512,
    "cpu_limit": 1.0,
}
record["tested_commit"] = subprocess.run(
    ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
    capture_output=True, text=True, check=True,
).stdout.strip()
record["result"] = "pass" if (
    run_status == "0"
    and record.get("result") == "pass"
    and inventory_match
    and all(package["host"] == "registry.npmjs.org" for package in lock_packages)
) else "fail"
record["recorded_at_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
pathlib.Path(artifact_path).write_text(
    json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
)
print(json.dumps({
    "result": record["result"],
    "runtime_version": record.get("runtime_version"),
    "initialize_round_trip_ms": record.get("initialize_round_trip_ms"),
    "lock_sha256": record["package_lock"]["sha256"],
    "native_binary_sha256": binary_sha256,
    "inventory_match": inventory_match,
    "artifact": str(artifact_path),
}, indent=2, sort_keys=True))
if record["result"] != "pass":
    raise SystemExit(1)
PY
