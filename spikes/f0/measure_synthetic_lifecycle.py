"""Measure synthetic SQLite job-ledger cancel and restart recovery paths.

This is a local F0 microbenchmark. It does not start Codex, an SSH channel,
Home Assistant, or a provider connection, and it does not measure stream
cancellation or product worker restart.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from job_lifecycle import F0JobLedger


def summarize(samples_ms: list[float]) -> dict[str, float]:
    ordered = sorted(samples_ms)
    p95_index = min(len(ordered) - 1, int(0.95 * (len(ordered) - 1)))
    return {
        "median_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[p95_index], 3),
        "max_ms": round(max(ordered), 3),
    }


def measure(samples: int) -> dict[str, object]:
    cancel_samples: list[float] = []
    recovery_samples: list[float] = []
    with tempfile.TemporaryDirectory(prefix="habitat-f0-ledger-bench-") as temp:
        root = Path(temp)
        for i in range(samples):
            path = root / f"cancel-{i}.sqlite"
            ledger = F0JobLedger(path)
            ledger.create_job(job_id=f"job-{i}", home_id="home-synthetic")
            attempt = ledger.start_attempt(
                job_id=f"job-{i}", thread_id=f"thread-{i}",
                turn_id=f"turn-{i}", grant_id=f"grant-{i}",
            )
            start = time.perf_counter_ns()
            final_state = ledger.cancel_attempt(
                job_id=attempt.job_id,
                attempt_no=attempt.attempt_no,
                revoke_grant=lambda _grant_id: None,
                effect_uncertain=False,
            )
            if final_state != "interrupted":
                raise RuntimeError("synthetic cancellation did not reach interrupted")
            cancel_samples.append((time.perf_counter_ns() - start) / 1_000_000)

        for i in range(samples):
            path = root / f"recovery-{i}.sqlite"
            ledger = F0JobLedger(path)
            ledger.create_job(job_id=f"recovery-{i}", home_id="home-synthetic")
            ledger.start_attempt(
                job_id=f"recovery-{i}", thread_id=f"thread-r-{i}",
                turn_id=f"turn-r-{i}", grant_id=f"grant-r-{i}",
            )
            start = time.perf_counter_ns()
            restarted = F0JobLedger(path)
            recovered = restarted.recover_after_restart(
                revoke_grant=lambda _grant_id: None,
                retry_safe_attempts=set(),
            )
            if recovered != [f"recovery-{i}:1:recovery_required"]:
                raise RuntimeError("synthetic orphan recovery did not require reconciliation")
            recovery_samples.append((time.perf_counter_ns() - start) / 1_000_000)

    return {
        "schema": "habitat.f0.synthetic_lifecycle_measurement.v1",
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "samples_per_operation": samples,
        "measurements": {
            "cancel_with_in_process_noop_revoke_callback": summarize(cancel_samples),
            "ledger_reopen_and_recover_orphan_with_in_process_noop_revoke_callback": summarize(
                recovery_samples
            ),
        },
        "scope": (
            "Synthetic SQLite ledger only. The callback is an in-process no-op; "
            "there is no SSH channel, App Server stream, worker process restart, "
            "provider, Home Assistant, or household data."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=50)
    args = parser.parse_args()
    if not 1 <= args.samples <= 500:
        parser.error("--samples must be between 1 and 500")
    print(json.dumps(measure(args.samples), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
