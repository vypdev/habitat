import json
import os
import pathlib
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import unittest

from broker import BrokerError, ScopedBroker
from durable_broker import DurableScopedBroker
from job_lifecycle import F0JobLedger, LifecycleError


FIXTURE = pathlib.Path(__file__).with_name("fixture.json").read_text()


class F0JobLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="habitat-f0-job-ledger-")
        self.addCleanup(self.temp.cleanup)
        self.path = pathlib.Path(self.temp.name) / "synthetic-job-ledger.sqlite"
        self.ledger = F0JobLedger(self.path, clock=lambda: 1000.0)
        self.ledger.create_job(job_id="job-synth", home_id="home-synth")

    def start(self, no=1, grant=None):
        return self.ledger.start_attempt(job_id="job-synth", thread_id=f"thread-{no}",
                                         turn_id=f"turn-{no}", grant_id=grant or f"grant-{no}")

    def cancel(self, attempt, *, uncertain=False, revoke=None):
        revoked = []
        callback = revoke or revoked.append
        state = self.ledger.cancel_attempt(job_id=attempt.job_id, attempt_no=attempt.attempt_no,
                                           revoke_grant=callback, effect_uncertain=uncertain)
        return state, revoked

    def launch_orphaned_attempt_in_child(self):
        code = """import sys
import os
from job_lifecycle import F0JobLedger
ledger = F0JobLedger(sys.argv[1])
ledger.start_attempt(job_id='job-synth', thread_id='thread-1', turn_id='turn-1', grant_id='grant-1')
os._exit(0)
"""
        result = subprocess.run(
            [sys.executable, "-c", code, str(self.path)],
            cwd=pathlib.Path(__file__).parent,
            env={
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "PYTHONDONTWRITEBYTECODE": "1",
                **({"LD_LIBRARY_PATH": os.environ["LD_LIBRARY_PATH"]} if os.environ.get("LD_LIBRARY_PATH") else {}),
            },
            capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def launch_orphaned_attempt_with_durable_broker_grant(self, state_path):
        fixture_path = pathlib.Path(__file__).with_name("fixture.json")
        code = """import json
import os
import pathlib
import sys
from durable_broker import DurableScopedBroker
from job_lifecycle import F0JobLedger
fixture = json.loads(pathlib.Path(sys.argv[3]).read_text())
broker = DurableScopedBroker(fixture, state_path=sys.argv[2])
grant = broker.issue_grant(home_id=fixture['home_id'], thread_id='thread-1', turn_id='turn-1',
    source_ids=['source-ground-plan'], operations=['list_sources'], ttl_seconds=60)
ledger = F0JobLedger(sys.argv[1])
ledger.start_attempt(job_id='job-synth', thread_id='thread-1', turn_id='turn-1', grant_id=grant.grant_id)
os._exit(0)
"""
        result = subprocess.run(
            [sys.executable, "-c", code, str(self.path), str(state_path), str(fixture_path)],
            cwd=pathlib.Path(__file__).parent,
            env={
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "PYTHONDONTWRITEBYTECODE": "1",
                **({"LD_LIBRARY_PATH": os.environ["LD_LIBRARY_PATH"]} if os.environ.get("LD_LIBRARY_PATH") else {}),
            },
            capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def test_three_total_attempts_allow_only_two_retries(self):
        for attempt_no in (1, 2, 3):
            attempt = self.start(attempt_no)
            state, revoked = self.cancel(attempt)
            self.assertEqual(state, "interrupted")
            self.assertEqual(revoked, [attempt.grant_id])
        with self.assertRaisesRegex(LifecycleError, "attempts_exhausted"):
            self.start(4)
        self.assertEqual(self.ledger.status("job-synth")["attempt_count"], 3)

    def test_cancellation_revokes_broker_grant_before_retry(self):
        fixture = json.loads(FIXTURE)
        broker = ScopedBroker(fixture, clock=lambda: 1000.0)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-1", turn_id="turn-1",
                                   source_ids=["source-ground-plan"], operations=["list_sources"], ttl_seconds=60)
        attempt = self.start(grant=grant.grant_id)
        state, revoked = self.cancel(attempt, revoke=broker.revoke_grant)
        self.assertEqual(state, "interrupted")
        self.assertEqual(revoked, [])
        with self.assertRaisesRegex(BrokerError, "grant_denied"):
            broker.call("list_sources", {}, grant_id=grant.grant_id,
                        thread_id="thread-1", turn_id="turn-1")

    def test_uncertain_cancel_requires_reconciliation_before_retry(self):
        attempt = self.start()
        state, _ = self.cancel(attempt, uncertain=True)
        self.assertEqual(state, "recovery_required")
        with self.assertRaisesRegex(LifecycleError, "reconciliation_required"):
            self.start(2)
        with self.assertRaisesRegex(LifecycleError, "reconciliation_required"):
            self.ledger.resolve_recovery(job_id="job-synth", attempt_no=1, retry_safe=False)
        self.ledger.resolve_recovery(job_id="job-synth", attempt_no=1, retry_safe=True)
        self.assertEqual(self.start(2).attempt_no, 2)

    def test_restart_recovers_orphaned_attempt_and_revokes_its_grant(self):
        self.launch_orphaned_attempt_in_child()
        after_restart = F0JobLedger(self.path, clock=lambda: 1001.0)
        revoked = []
        result = after_restart.recover_after_restart(
            revoke_grant=revoked.append, retry_safe_attempts={("job-synth", 1)},
        )
        self.assertEqual(result, ["job-synth:1:interrupted"])
        self.assertEqual(revoked, ["grant-1"])
        self.assertEqual(after_restart.status("job-synth")["state"], "interrupted")
        self.assertEqual(after_restart.start_attempt(job_id="job-synth", thread_id="thread-2",
                                                     turn_id="turn-2", grant_id="grant-2").attempt_no, 2)

    def test_restart_recovery_revokes_persisted_broker_grant(self):
        state_path = pathlib.Path(self.temp.name) / "synthetic-broker-state.sqlite"
        self.launch_orphaned_attempt_with_durable_broker_grant(state_path)
        db = sqlite3.connect(self.path)
        try:
            grant_id = db.execute(
                "SELECT grant_id FROM attempts WHERE job_id='job-synth' AND attempt_no=1"
            ).fetchone()[0]
        finally:
            db.close()

        after_restart = F0JobLedger(self.path)
        broker_after_restart = DurableScopedBroker(json.loads(FIXTURE), state_path=state_path)
        before_recovery = broker_after_restart.call("list_sources", {}, grant_id=grant_id,
            thread_id="thread-1", turn_id="turn-1")
        self.assertEqual([source["id"] for source in before_recovery["sources"]], ["source-ground-plan"])
        result = after_restart.recover_after_restart(
            revoke_grant=broker_after_restart.revoke_grant, retry_safe_attempts={("job-synth", 1)},
        )
        self.assertEqual(result, ["job-synth:1:interrupted"])
        with self.assertRaisesRegex(BrokerError, "grant_denied"):
            broker_after_restart.call("list_sources", {}, grant_id=grant_id,
                thread_id="thread-1", turn_id="turn-1")
        self.assertEqual(after_restart.status("job-synth")["state"], "interrupted")

    def test_restart_with_uncertain_effect_blocks_until_reconciled(self):
        self.launch_orphaned_attempt_in_child()
        after_restart = F0JobLedger(self.path, clock=lambda: 1001.0)
        revoked = []
        result = after_restart.recover_after_restart(
            revoke_grant=revoked.append, retry_safe_attempts=set(),
        )
        self.assertEqual(result, ["job-synth:1:recovery_required"])
        self.assertEqual(revoked, ["grant-1"])
        with self.assertRaisesRegex(LifecycleError, "reconciliation_required"):
            after_restart.start_attempt(job_id="job-synth", thread_id="thread-2",
                                        turn_id="turn-2", grant_id="grant-2")

    def test_revocation_failure_leaves_durable_cancel_barrier(self):
        attempt = self.start()

        def fail(_grant_id):
            raise RuntimeError("synthetic revoke failure")

        with self.assertRaisesRegex(RuntimeError, "synthetic revoke failure"):
            self.cancel(attempt, revoke=fail)
        self.assertEqual(self.ledger.status("job-synth")["state"], "cancel_requested")
        with self.assertRaisesRegex(LifecycleError, "job_not_retryable"):
            self.start(2)

    def test_parallel_start_attempts_create_only_one_active_turn(self):
        barrier = threading.Barrier(2)

        def start(no):
            barrier.wait(timeout=3)
            try:
                result = F0JobLedger(self.path).start_attempt(
                    job_id="job-synth", thread_id=f"thread-{no}", turn_id=f"turn-{no}",
                    grant_id=f"grant-{no}",
                )
                return ("ok", result.attempt_no)
            except LifecycleError as exc:
                return (exc.code, None)

        threads = [threading.Thread(target=lambda n=no: outcomes.append(start(n))) for no in (1, 2)]
        outcomes = []
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        self.assertEqual(sorted(value[0] for value in outcomes), ["job_not_retryable", "ok"])
        self.assertEqual(self.ledger.status("job-synth")["attempt_count"], 1)

    def test_ledger_contains_no_payload_or_secret_fields(self):
        attempt = self.start()
        self.assertEqual(attempt.grant_id, "grant-1")
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        db = sqlite3.connect(self.path)
        try:
            tables = {"jobs": set(), "attempts": set()}
            for table in tables:
                tables[table] = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
        finally:
            db.close()
        self.assertEqual(tables["jobs"], {
            "job_id", "home_id", "state", "attempt_count", "active_attempt", "updated_at",
        })
        self.assertEqual(tables["attempts"], {
            "job_id", "attempt_no", "thread_id", "turn_id", "grant_id", "state",
            "effect_uncertain", "updated_at",
        })
        self.assertNotIn("grant_id", self.ledger.status("job-synth")["attempts"][0])


if __name__ == "__main__":
    unittest.main()
