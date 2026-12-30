from __future__ import annotations

import base64
import pathlib
import stat
import struct
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from worker_pairing import (
    DurableWorkerPairingRegistry,
    PairedWorkerSessionCoordinator,
    PairingError,
)


def public_key(seed: int) -> str:
    blob = (
        struct.pack(">I", len(b"ssh-ed25519"))
        + b"ssh-ed25519"
        + struct.pack(">I", 32)
        + bytes([seed]) * 32
    )
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii")


class WorkerPairingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.now = 1000.0
        self.registry = DurableWorkerPairingRegistry(
            self.root / "state.sqlite", clock=lambda: self.now,
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def pair(self, *, home_id="home-synthetic", worker_id="worker-synthetic"):
        authorization = self.registry.issue_pairing_code(
            home_id=home_id, worker_id=worker_id, ttl_seconds=60,
        )
        return authorization, self.registry.redeem_pairing_code(
            code=authorization.code,
            home_id=home_id,
            worker_id=worker_id,
            core_public_key=public_key(1),
            worker_host_public_key=public_key(2),
        )

    def test_pairing_code_is_scoped_single_use_and_not_persisted(self):
        authorization = self.registry.issue_pairing_code(
            home_id="home-synthetic", worker_id="worker-synthetic", ttl_seconds=60,
        )
        with self.assertRaisesRegex(PairingError, "pairing_scope_denied"):
            self.registry.redeem_pairing_code(
                code=authorization.code,
                home_id="home-other",
                worker_id="worker-synthetic",
                core_public_key=public_key(1),
                worker_host_public_key=public_key(2),
            )
        with self.assertRaisesRegex(PairingError, "pairing_scope_denied"):
            self.registry.redeem_pairing_code(
                code=authorization.code,
                home_id="home-synthetic",
                worker_id="worker-other",
                core_public_key=public_key(1),
                worker_host_public_key=public_key(2),
            )

        identity = self.registry.redeem_pairing_code(
            code=authorization.code,
            home_id="home-synthetic",
            worker_id="worker-synthetic",
            core_public_key=public_key(1),
            worker_host_public_key=public_key(2),
        )
        self.assertEqual(identity.state, "paired")
        self.assertEqual(identity.generation, 1)
        self.assertNotEqual(identity.core_key_fingerprint, identity.worker_host_key_fingerprint)
        with self.assertRaisesRegex(PairingError, "pairing_code_consumed"):
            self.registry.redeem_pairing_code(
                code=authorization.code,
                home_id="home-synthetic",
                worker_id="worker-synthetic",
                core_public_key=public_key(1),
                worker_host_public_key=public_key(2),
            )

        persisted = self.registry.path.read_bytes()
        self.assertNotIn(authorization.code.encode("ascii"), persisted)
        self.assertEqual(stat.S_IMODE(self.registry.path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.registry.path.parent.stat().st_mode), 0o700)

    def test_expired_code_is_denied(self):
        authorization = self.registry.issue_pairing_code(
            home_id="home-synthetic", worker_id="worker-synthetic", ttl_seconds=5,
        )
        self.now = authorization.expires_at
        with self.assertRaisesRegex(PairingError, "pairing_code_expired"):
            self.registry.redeem_pairing_code(
                code=authorization.code,
                home_id="home-synthetic",
                worker_id="worker-synthetic",
                core_public_key=public_key(1),
                worker_host_public_key=public_key(2),
            )

    def test_one_active_worker_per_home_and_authorized_replacement(self):
        _, first = self.pair(worker_id="worker-first")
        with self.assertRaisesRegex(PairingError, "home_already_paired"):
            self.registry.issue_pairing_code(
                home_id="home-synthetic", worker_id="worker-second", ttl_seconds=60,
            )
        revoked = self.registry.revoke_worker(
            home_id=first.home_id, worker_id=first.worker_id,
            expected_generation=first.generation,
        )
        self.assertEqual(revoked.state, "revoked")
        authorization = self.registry.issue_pairing_code(
            home_id="home-synthetic", worker_id="worker-second", ttl_seconds=60,
        )
        replacement = self.registry.redeem_pairing_code(
            code=authorization.code,
            home_id="home-synthetic",
            worker_id="worker-second",
            core_public_key=public_key(3),
            worker_host_public_key=public_key(4),
        )
        self.assertEqual(replacement.state, "paired")
        self.assertEqual(replacement.generation, 1)
        with self.assertRaisesRegex(PairingError, "worker_not_paired"):
            self.registry.get_identity(home_id=first.home_id, worker_id=first.worker_id)

    def test_worker_id_cannot_be_rebound_to_another_home(self):
        _, identity = self.pair(home_id="home-first", worker_id="worker-stable")
        self.registry.revoke_worker(
            home_id=identity.home_id, worker_id=identity.worker_id,
            expected_generation=identity.generation,
        )
        with self.assertRaisesRegex(PairingError, "worker_home_binding_immutable"):
            self.registry.issue_pairing_code(
                home_id="home-second", worker_id="worker-stable", ttl_seconds=60,
            )

    def test_key_rotation_uses_generation_compare_and_swap(self):
        _, identity = self.pair()
        core_rotated = self.registry.rotate_core_key(
            home_id=identity.home_id, worker_id=identity.worker_id,
            expected_generation=identity.generation, public_key=public_key(5),
        )
        self.assertEqual(core_rotated.generation, 2)
        self.assertNotEqual(core_rotated.core_key_fingerprint, identity.core_key_fingerprint)
        with self.assertRaisesRegex(PairingError, "key_generation_conflict"):
            self.registry.rotate_worker_host_key(
                home_id=identity.home_id, worker_id=identity.worker_id,
                expected_generation=identity.generation, public_key=public_key(6),
            )
        host_rotated = self.registry.rotate_worker_host_key(
            home_id=identity.home_id, worker_id=identity.worker_id,
            expected_generation=core_rotated.generation, public_key=public_key(6),
        )
        self.assertEqual(host_rotated.generation, 3)
        self.assertNotEqual(host_rotated.worker_host_key_fingerprint, identity.worker_host_key_fingerprint)

    def test_public_pairing_state_and_revocation_survive_registry_reopen(self):
        _, identity = self.pair()
        rotated_core = self.registry.rotate_core_key(
            home_id=identity.home_id, worker_id=identity.worker_id,
            expected_generation=identity.generation, public_key=public_key(5),
        )
        rotated = self.registry.rotate_worker_host_key(
            home_id=rotated_core.home_id, worker_id=rotated_core.worker_id,
            expected_generation=rotated_core.generation, public_key=public_key(6),
        )

        reopened = DurableWorkerPairingRegistry(self.registry.path, clock=lambda: self.now)
        recovered = reopened.get_identity(
            home_id=identity.home_id, worker_id=identity.worker_id,
        )
        self.assertEqual(recovered, rotated)
        self.assertEqual(recovered.generation, 3)
        self.assertEqual(
            DurableWorkerPairingRegistry.known_hosts_entry("ssh-worker", recovered),
            "ssh-worker " + public_key(6) + "\n",
        )
        self.assertEqual(
            DurableWorkerPairingRegistry.authorized_keys_entry(
                recovered, forced_command="/usr/local/bin/habitat-f0-sshd-launcher",
            ),
            'restrict,command="/usr/local/bin/habitat-f0-sshd-launcher" '
            + public_key(5) + "\n",
        )

        revoked = reopened.revoke_worker(
            home_id=recovered.home_id, worker_id=recovered.worker_id,
            expected_generation=recovered.generation,
        )
        after_revocation_restart = DurableWorkerPairingRegistry(
            self.registry.path, clock=lambda: self.now,
        )
        with self.assertRaisesRegex(PairingError, "worker_not_paired"):
            after_revocation_restart.get_identity(
                home_id=revoked.home_id, worker_id=revoked.worker_id,
            )
        self.assertEqual(stat.S_IMODE(self.registry.path.stat().st_mode), 0o600)

    def test_revocation_blocks_lookup_rotation_and_reconnect(self):
        _, identity = self.pair()
        revoked = self.registry.revoke_worker(
            home_id=identity.home_id, worker_id=identity.worker_id,
            expected_generation=identity.generation,
        )
        self.assertEqual(revoked.state, "revoked")
        with self.assertRaisesRegex(PairingError, "worker_not_paired"):
            self.registry.get_identity(home_id=identity.home_id, worker_id=identity.worker_id)
        with self.assertRaisesRegex(PairingError, "worker_not_paired"):
            self.registry.rotate_core_key(
                home_id=identity.home_id, worker_id=identity.worker_id,
                expected_generation=revoked.generation, public_key=public_key(7),
            )

    def test_pairing_revocation_closes_every_registered_active_session(self):
        _, identity = self.pair()
        sessions = PairedWorkerSessionCoordinator(self.registry)
        events = []
        sessions.register_session(identity, lambda: events.append("close-first"))
        sessions.register_session(identity, lambda: events.append("close-second"))

        revoked = sessions.revoke_worker(
            home_id=identity.home_id, worker_id=identity.worker_id,
            expected_generation=identity.generation,
            disable_new_sessions=lambda: events.append("disable-new-sessions"),
        )

        self.assertEqual(revoked.state, "revoked")
        self.assertEqual(events, ["disable-new-sessions", "close-first", "close-second"])
        self.assertEqual(sessions.active_session_count(home_id=identity.home_id, worker_id=identity.worker_id), 0)
        with self.assertRaisesRegex(PairingError, "worker_not_paired"):
            self.registry.get_identity(home_id=identity.home_id, worker_id=identity.worker_id)

    def test_storage_failure_still_closes_active_sessions_and_keeps_state_error(self):
        _, identity = self.pair()
        sessions = PairedWorkerSessionCoordinator(self.registry)
        closed = []
        sessions.register_session(identity, lambda: closed.append("closed"))

        def fail_revoke(**_kwargs):
            raise PairingError("pairing_store_unavailable")

        self.registry.revoke_worker = fail_revoke
        with self.assertRaisesRegex(PairingError, "pairing_store_unavailable"):
            sessions.revoke_worker(
                home_id=identity.home_id, worker_id=identity.worker_id,
                expected_generation=identity.generation,
                disable_new_sessions=lambda: None,
            )

        self.assertEqual(closed, ["closed"])
        self.assertEqual(sessions.active_session_count(home_id=identity.home_id, worker_id=identity.worker_id), 0)

    def assert_store_failure_closes_blocks_and_reconciles(self, make_unavailable):
        _, identity = self.pair()
        sessions = PairedWorkerSessionCoordinator(self.registry)
        events = []
        sessions.register_session(identity, lambda: events.append("closed"))
        database_snapshot = self.registry.path.read_bytes()
        make_unavailable()

        with self.assertRaisesRegex(PairingError, "pairing_store_unavailable"):
            sessions.revoke_worker(
                home_id=identity.home_id,
                worker_id=identity.worker_id,
                expected_generation=identity.generation,
                disable_new_sessions=lambda: events.append("disabled"),
            )

        self.assertEqual(events, ["disabled", "closed"])
        self.assertEqual(sessions.active_session_count(
            home_id=identity.home_id, worker_id=identity.worker_id,
        ), 0)
        with self.assertRaisesRegex(PairingError, "worker_revocation_pending"):
            sessions.register_session(identity, lambda: events.append("must-not-register"))
        self.assertNotIn("must-not-register", events)

        self.registry.path.write_bytes(database_snapshot)
        self.registry.path.chmod(0o600)
        revoked = sessions.reconcile_worker_revocation(
            home_id=identity.home_id,
            worker_id=identity.worker_id,
            disable_new_sessions=lambda: events.append("disabled-during-reconcile"),
        )
        self.assertEqual(revoked.state, "revoked")
        self.assertEqual(revoked.generation, identity.generation + 1)
        self.assertEqual(events, ["disabled", "closed", "disabled-during-reconcile"])
        with self.assertRaisesRegex(PairingError, "worker_not_paired"):
            self.registry.get_identity(home_id=identity.home_id, worker_id=identity.worker_id)
        with self.assertRaisesRegex(PairingError, "worker_not_paired"):
            sessions.register_session(identity, lambda: events.append("must-not-revive"))
        self.assertNotIn("must-not-revive", events)

    def test_missing_store_before_revoke_closes_blocks_and_reconciles_without_revival(self):
        self.assert_store_failure_closes_blocks_and_reconciles(self.registry.path.unlink)

    def test_unreadable_store_before_revoke_closes_blocks_and_reconciles_without_revival(self):
        self.assert_store_failure_closes_blocks_and_reconciles(
            lambda: self.registry.path.chmod(0o644),
        )

    def test_stale_revoke_generation_preserves_current_session_and_scope(self):
        _, original = self.pair()
        current = self.registry.rotate_core_key(
            home_id=original.home_id,
            worker_id=original.worker_id,
            expected_generation=original.generation,
            public_key=public_key(9),
        )
        sessions = PairedWorkerSessionCoordinator(self.registry)
        events = []
        sessions.register_session(current, lambda: events.append("closed"))

        with self.assertRaisesRegex(PairingError, "key_generation_conflict"):
            sessions.revoke_worker(
                home_id=current.home_id,
                worker_id=current.worker_id,
                expected_generation=original.generation,
                disable_new_sessions=lambda: events.append("disabled"),
            )

        self.assertEqual(events, [])
        self.assertEqual(sessions.active_session_count(
            home_id=current.home_id, worker_id=current.worker_id,
        ), 1)
        sessions.register_session(current, lambda: events.append("closed-second"))
        self.assertEqual(sessions.active_session_count(
            home_id=current.home_id, worker_id=current.worker_id,
        ), 2)

    def test_session_registration_rejects_stale_key_generation(self):
        _, identity = self.pair()
        rotated = self.registry.rotate_core_key(
            home_id=identity.home_id, worker_id=identity.worker_id,
            expected_generation=identity.generation, public_key=public_key(5),
        )
        sessions = PairedWorkerSessionCoordinator(self.registry)
        with self.assertRaisesRegex(PairingError, "key_generation_conflict"):
            sessions.register_session(identity, lambda: None)
        sessions.register_session(rotated, lambda: None)

    def test_simultaneous_redeem_consumes_code_once(self):
        authorization = self.registry.issue_pairing_code(
            home_id="home-synthetic", worker_id="worker-synthetic", ttl_seconds=60,
        )
        barrier = Barrier(2)

        def redeem():
            barrier.wait(timeout=2)
            try:
                self.registry.redeem_pairing_code(
                    code=authorization.code,
                    home_id="home-synthetic",
                    worker_id="worker-synthetic",
                    core_public_key=public_key(1),
                    worker_host_public_key=public_key(2),
                )
                return "paired"
            except PairingError as error:
                return error.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _index: redeem(), range(2)))
        self.assertEqual(outcomes.count("paired"), 1)
        self.assertEqual(outcomes.count("pairing_code_consumed"), 1)

    def test_ssh_entries_are_scoped_and_reject_command_injection(self):
        _, identity = self.pair()
        self.assertEqual(
            DurableWorkerPairingRegistry.known_hosts_entry("ssh-worker", identity),
            "ssh-worker " + public_key(2) + "\n",
        )
        entry = DurableWorkerPairingRegistry.authorized_keys_entry(
            identity, forced_command="/usr/local/bin/habitat-f0-sshd-launcher",
        )
        self.assertTrue(entry.startswith('restrict,command="/usr/local/bin/habitat-f0-sshd-launcher" ssh-ed25519 '))
        with self.assertRaisesRegex(PairingError, "forced_command_invalid"):
            DurableWorkerPairingRegistry.authorized_keys_entry(
                identity, forced_command='/usr/bin/true"; /bin/sh',
            )

    def test_malformed_public_key_is_rejected(self):
        authorization = self.registry.issue_pairing_code(
            home_id="home-synthetic", worker_id="worker-synthetic", ttl_seconds=60,
        )
        with self.assertRaisesRegex(PairingError, "ssh_public_key_invalid"):
            self.registry.redeem_pairing_code(
                code=authorization.code,
                home_id="home-synthetic",
                worker_id="worker-synthetic",
                core_public_key="ssh-ed25519 not-base64!",
                worker_host_public_key=public_key(2),
            )


if __name__ == "__main__":
    unittest.main()
