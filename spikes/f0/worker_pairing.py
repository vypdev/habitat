"""Synthetic durable worker pairing state for the F0 OpenSSH spike.

This module is a test adapter, not product Core. It stores only public SSH
keys and pairing-code digests. Private keys and pairing codes are never stored.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import os
import re
import secrets
import sqlite3
import stat
import struct
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Callable, Iterator


_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_SSH_ALIAS = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_FORCED_COMMAND = re.compile(r"^/[A-Za-z0-9_./-]{1,200}$")
_PAIRING_TTL_MAX_SECONDS = 900
_PAIRING_CODE_BYTES = 32
_PAIRING_STORE_FAILURES = frozenset({
    "pairing_store_unavailable",
    "pairing_store_path_invalid",
    "pairing_store_directory_not_private",
    "pairing_store_file_not_private",
})


class PairingError(RuntimeError):
    """Sanitized error code for a failed pairing state transition."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class PairingAuthorization:
    home_id: str
    worker_id: str
    code: str
    expires_at: float


@dataclass(frozen=True)
class WorkerIdentity:
    home_id: str
    worker_id: str
    core_public_key: str
    worker_host_public_key: str
    generation: int
    state: str

    @property
    def core_key_fingerprint(self) -> str:
        return ssh_ed25519_fingerprint(self.core_public_key)

    @property
    def worker_host_key_fingerprint(self) -> str:
        return ssh_ed25519_fingerprint(self.worker_host_public_key)


def _bounded_identifier(value: object) -> str:
    if not isinstance(value, str) or _IDENTIFIER.fullmatch(value) is None:
        raise PairingError("pairing_identifier_invalid")
    return value


def _public_key_blob(value: object) -> tuple[str, bytes]:
    if not isinstance(value, str) or len(value) > 4096 or "\n" in value or "\r" in value:
        raise PairingError("ssh_public_key_invalid")
    fields = value.strip().split()
    if len(fields) < 2 or fields[0] != "ssh-ed25519":
        raise PairingError("ssh_public_key_invalid")
    try:
        blob = base64.b64decode(fields[1], validate=True)
    except (ValueError, binascii.Error):
        raise PairingError("ssh_public_key_invalid") from None
    if len(blob) < 4:
        raise PairingError("ssh_public_key_invalid")
    algorithm_size = struct.unpack(">I", blob[:4])[0]
    algorithm_start = 4
    algorithm_end = algorithm_start + algorithm_size
    if algorithm_end + 4 > len(blob) or blob[algorithm_start:algorithm_end] != b"ssh-ed25519":
        raise PairingError("ssh_public_key_invalid")
    key_size = struct.unpack(">I", blob[algorithm_end:algorithm_end + 4])[0]
    key_start = algorithm_end + 4
    if key_size != 32 or key_start + key_size != len(blob):
        raise PairingError("ssh_public_key_invalid")
    return f"ssh-ed25519 {fields[1]}", blob


def ssh_ed25519_fingerprint(public_key: str) -> str:
    _, blob = _public_key_blob(public_key)
    digest = base64.b64encode(hashlib.sha256(blob).digest()).decode("ascii").rstrip("=")
    return f"SHA256:{digest}"


class DurableWorkerPairingRegistry:
    """One-home-at-a-time SSH pairing state used by synthetic F0 probes."""

    def __init__(self, path: str | Path, *, clock=time.time):
        self.path = Path(path)
        self.clock = clock
        try:
            self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            self._assert_private_parent()
            if self.path.is_symlink():
                raise PairingError("pairing_store_path_invalid")
            if not self.path.exists():
                try:
                    descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError:
                    pass
                else:
                    os.close(descriptor)
            self._assert_private_file()
            self._initialize()
            os.chmod(self.path, 0o600)
        except PairingError:
            raise
        except (OSError, sqlite3.Error):
            raise PairingError("pairing_store_unavailable") from None

    def _assert_private_parent(self) -> None:
        mode = stat.S_IMODE(self.path.parent.stat().st_mode)
        if mode & 0o077:
            raise PairingError("pairing_store_directory_not_private")

    def _assert_private_file(self) -> None:
        if self.path.is_symlink() or not self.path.is_file():
            raise PairingError("pairing_store_path_invalid")
        if stat.S_IMODE(self.path.stat().st_mode) & 0o077:
            raise PairingError("pairing_store_file_not_private")

    def _connect(self) -> sqlite3.Connection:
        self._assert_private_parent()
        self._assert_private_file()
        uri = f"{self.path.absolute().as_uri()}?mode=rw"
        db = sqlite3.connect(uri, uri=True, timeout=5.0, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _initialize(self) -> None:
        db = self._connect()
        try:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS pairing_codes (
                    code_sha256 TEXT PRIMARY KEY,
                    home_id TEXT NOT NULL,
                    worker_id TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    consumed_at REAL,
                    revoked_at REAL
                );
                CREATE TABLE IF NOT EXISTS worker_identities (
                    worker_id TEXT PRIMARY KEY,
                    home_id TEXT NOT NULL,
                    core_public_key TEXT NOT NULL,
                    worker_host_public_key TEXT NOT NULL,
                    generation INTEGER NOT NULL CHECK (generation > 0),
                    state TEXT NOT NULL CHECK (state IN ('paired', 'revoked')),
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    revoked_at REAL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS one_paired_worker_per_home
                    ON worker_identities(home_id) WHERE state='paired';
                CREATE INDEX IF NOT EXISTS pairing_code_scope
                    ON pairing_codes(home_id, worker_id, expires_at);
            """)
            os.chmod(self.path, 0o600)
        finally:
            db.close()

    @staticmethod
    def _identity(row: sqlite3.Row) -> WorkerIdentity:
        return WorkerIdentity(
            home_id=row["home_id"],
            worker_id=row["worker_id"],
            core_public_key=row["core_public_key"],
            worker_host_public_key=row["worker_host_public_key"],
            generation=int(row["generation"]),
            state=row["state"],
        )

    def issue_pairing_code(
        self, *, home_id: str, worker_id: str, ttl_seconds: int = 300,
    ) -> PairingAuthorization:
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= _PAIRING_TTL_MAX_SECONDS:
            raise PairingError("pairing_ttl_invalid")
        now = float(self.clock())
        code = secrets.token_urlsafe(_PAIRING_CODE_BYTES)
        code_sha256 = hashlib.sha256(code.encode("ascii")).hexdigest()
        try:
            with self._transaction() as db:
                previous = db.execute(
                    "SELECT home_id, state FROM worker_identities WHERE worker_id=?",
                    (worker_id,),
                ).fetchone()
                if previous is not None and previous["home_id"] != home_id:
                    raise PairingError("worker_home_binding_immutable")
                active = db.execute(
                    "SELECT worker_id FROM worker_identities WHERE home_id=? AND state='paired'",
                    (home_id,),
                ).fetchone()
                if active is not None:
                    raise PairingError("home_already_paired")
                db.execute(
                    "UPDATE pairing_codes SET revoked_at=? WHERE home_id=? AND worker_id=? "
                    "AND consumed_at IS NULL AND revoked_at IS NULL",
                    (now, home_id, worker_id),
                )
                db.execute(
                    "INSERT INTO pairing_codes(code_sha256, home_id, worker_id, created_at, expires_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (code_sha256, home_id, worker_id, now, now + ttl_seconds),
                )
        except PairingError:
            raise
        except (OSError, sqlite3.Error):
            raise PairingError("pairing_store_unavailable") from None
        return PairingAuthorization(home_id, worker_id, code, now + ttl_seconds)

    def redeem_pairing_code(
        self,
        *,
        code: str,
        home_id: str,
        worker_id: str,
        core_public_key: str,
        worker_host_public_key: str,
    ) -> WorkerIdentity:
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        if not isinstance(code, str) or not code or len(code) > 128:
            raise PairingError("pairing_code_invalid")
        core_key, _ = _public_key_blob(core_public_key)
        host_key, _ = _public_key_blob(worker_host_public_key)
        code_sha256 = hashlib.sha256(code.encode("utf-8")).hexdigest()
        now = float(self.clock())
        try:
            with self._transaction() as db:
                row = db.execute(
                    "SELECT home_id, worker_id, expires_at, consumed_at, revoked_at "
                    "FROM pairing_codes WHERE code_sha256=?",
                    (code_sha256,),
                ).fetchone()
                if row is None:
                    raise PairingError("pairing_code_invalid")
                if row["home_id"] != home_id or row["worker_id"] != worker_id:
                    raise PairingError("pairing_scope_denied")
                if row["revoked_at"] is not None:
                    raise PairingError("pairing_code_revoked")
                if row["consumed_at"] is not None:
                    raise PairingError("pairing_code_consumed")
                if now >= float(row["expires_at"]):
                    raise PairingError("pairing_code_expired")
                previous = db.execute(
                    "SELECT home_id, generation, state FROM worker_identities WHERE worker_id=?",
                    (worker_id,),
                ).fetchone()
                if previous is not None and previous["home_id"] != home_id:
                    raise PairingError("worker_home_binding_immutable")
                active = db.execute(
                    "SELECT worker_id FROM worker_identities WHERE home_id=? AND state='paired'",
                    (home_id,),
                ).fetchone()
                if active is not None:
                    raise PairingError("home_already_paired")
                generation = int(previous["generation"]) + 1 if previous is not None else 1
                if previous is None:
                    db.execute(
                        "INSERT INTO worker_identities(worker_id, home_id, core_public_key, "
                        "worker_host_public_key, generation, state, created_at, updated_at) "
                        "VALUES (?, ?, ?, ?, ?, 'paired', ?, ?)",
                        (worker_id, home_id, core_key, host_key, generation, now, now),
                    )
                else:
                    db.execute(
                        "UPDATE worker_identities SET core_public_key=?, worker_host_public_key=?, "
                        "generation=?, state='paired', updated_at=?, revoked_at=NULL "
                        "WHERE worker_id=? AND home_id=? AND state='revoked'",
                        (core_key, host_key, generation, now, worker_id, home_id),
                    )
                consumed = db.execute(
                    "UPDATE pairing_codes SET consumed_at=? WHERE code_sha256=? "
                    "AND consumed_at IS NULL AND revoked_at IS NULL AND expires_at>?",
                    (now, code_sha256, now),
                )
                if consumed.rowcount != 1:
                    raise PairingError("pairing_code_state_conflict")
                identity = db.execute(
                    "SELECT * FROM worker_identities WHERE worker_id=? AND home_id=?",
                    (worker_id, home_id),
                ).fetchone()
                if identity is None or identity["state"] != "paired":
                    raise PairingError("pairing_state_invalid")
                result = self._identity(identity)
        except PairingError:
            raise
        except (OSError, sqlite3.Error):
            raise PairingError("pairing_store_unavailable") from None
        return result

    def get_identity(self, *, home_id: str, worker_id: str) -> WorkerIdentity:
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        try:
            db = self._connect()
            try:
                row = db.execute(
                    "SELECT * FROM worker_identities WHERE home_id=? AND worker_id=?",
                    (home_id, worker_id),
                ).fetchone()
            finally:
                db.close()
        except (OSError, sqlite3.Error):
            raise PairingError("pairing_store_unavailable") from None
        if row is None or row["state"] != "paired":
            raise PairingError("worker_not_paired")
        return self._identity(row)

    def _rotate_key(
        self,
        *,
        home_id: str,
        worker_id: str,
        expected_generation: int,
        public_key: str,
        column: str,
    ) -> WorkerIdentity:
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        normalized_key, _ = _public_key_blob(public_key)
        if column not in {"core_public_key", "worker_host_public_key"}:
            raise PairingError("key_rotation_invalid")
        if type(expected_generation) is not int or expected_generation < 1:
            raise PairingError("key_generation_invalid")
        now = float(self.clock())
        try:
            with self._transaction() as db:
                row = db.execute(
                    "SELECT generation, state FROM worker_identities WHERE home_id=? AND worker_id=?",
                    (home_id, worker_id),
                ).fetchone()
                if row is None or row["state"] != "paired":
                    raise PairingError("worker_not_paired")
                if int(row["generation"]) != expected_generation:
                    raise PairingError("key_generation_conflict")
                update = db.execute(
                    f"UPDATE worker_identities SET {column}=?, generation=generation+1, updated_at=? "
                    "WHERE home_id=? AND worker_id=? AND state='paired' AND generation=?",
                    (normalized_key, now, home_id, worker_id, expected_generation),
                )
                if update.rowcount != 1:
                    raise PairingError("key_generation_conflict")
                identity = db.execute(
                    "SELECT * FROM worker_identities WHERE home_id=? AND worker_id=?",
                    (home_id, worker_id),
                ).fetchone()
                if identity is None:
                    raise PairingError("pairing_state_invalid")
                result = self._identity(identity)
        except PairingError:
            raise
        except (OSError, sqlite3.Error):
            raise PairingError("pairing_store_unavailable") from None
        return result

    def rotate_core_key(
        self, *, home_id: str, worker_id: str, expected_generation: int, public_key: str,
    ) -> WorkerIdentity:
        return self._rotate_key(
            home_id=home_id, worker_id=worker_id, expected_generation=expected_generation,
            public_key=public_key, column="core_public_key",
        )

    def rotate_worker_host_key(
        self, *, home_id: str, worker_id: str, expected_generation: int, public_key: str,
    ) -> WorkerIdentity:
        return self._rotate_key(
            home_id=home_id, worker_id=worker_id, expected_generation=expected_generation,
            public_key=public_key, column="worker_host_public_key",
        )

    def revoke_worker(
        self, *, home_id: str, worker_id: str, expected_generation: int,
    ) -> WorkerIdentity:
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        if type(expected_generation) is not int or expected_generation < 1:
            raise PairingError("key_generation_invalid")
        now = float(self.clock())
        try:
            with self._transaction() as db:
                update = db.execute(
                    "UPDATE worker_identities SET state='revoked', generation=generation+1, "
                    "updated_at=?, revoked_at=? WHERE home_id=? AND worker_id=? "
                    "AND state='paired' AND generation=?",
                    (now, now, home_id, worker_id, expected_generation),
                )
                if update.rowcount != 1:
                    row = db.execute(
                        "SELECT state, generation FROM worker_identities WHERE home_id=? AND worker_id=?",
                        (home_id, worker_id),
                    ).fetchone()
                    if row is None or row["state"] != "paired":
                        raise PairingError("worker_not_paired")
                    raise PairingError("key_generation_conflict")
                db.execute(
                    "UPDATE pairing_codes SET revoked_at=? WHERE home_id=? AND worker_id=? "
                    "AND consumed_at IS NULL AND revoked_at IS NULL",
                    (now, home_id, worker_id),
                )
                identity = db.execute(
                    "SELECT * FROM worker_identities WHERE home_id=? AND worker_id=?",
                    (home_id, worker_id),
                ).fetchone()
                if identity is None:
                    raise PairingError("pairing_state_invalid")
                result = self._identity(identity)
        except PairingError:
            raise
        except (OSError, sqlite3.Error):
            raise PairingError("pairing_store_unavailable") from None
        return result

    def reconcile_revocation(
        self, *, home_id: str, worker_id: str, expected_generation: int,
    ) -> WorkerIdentity:
        """Persist or confirm one exact-generation revocation after store recovery."""
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        if type(expected_generation) is not int or expected_generation < 1:
            raise PairingError("key_generation_invalid")
        now = float(self.clock())
        try:
            with self._transaction() as db:
                row = db.execute(
                    "SELECT * FROM worker_identities WHERE home_id=? AND worker_id=?",
                    (home_id, worker_id),
                ).fetchone()
                if row is None:
                    raise PairingError("worker_not_paired")
                generation = int(row["generation"])
                if row["state"] == "revoked":
                    if generation != expected_generation + 1:
                        raise PairingError("key_generation_conflict")
                    result = self._identity(row)
                else:
                    if row["state"] != "paired":
                        raise PairingError("pairing_state_invalid")
                    if generation != expected_generation:
                        raise PairingError("key_generation_conflict")
                    update = db.execute(
                        "UPDATE worker_identities SET state='revoked', generation=generation+1, "
                        "updated_at=?, revoked_at=? WHERE home_id=? AND worker_id=? "
                        "AND state='paired' AND generation=?",
                        (now, now, home_id, worker_id, expected_generation),
                    )
                    if update.rowcount != 1:
                        raise PairingError("key_generation_conflict")
                    db.execute(
                        "UPDATE pairing_codes SET revoked_at=? WHERE home_id=? AND worker_id=? "
                        "AND consumed_at IS NULL AND revoked_at IS NULL",
                        (now, home_id, worker_id),
                    )
                    revoked = db.execute(
                        "SELECT * FROM worker_identities WHERE home_id=? AND worker_id=?",
                        (home_id, worker_id),
                    ).fetchone()
                    if revoked is None or revoked["state"] != "revoked":
                        raise PairingError("pairing_state_invalid")
                    result = self._identity(revoked)
        except PairingError:
            raise
        except (OSError, sqlite3.Error):
            raise PairingError("pairing_store_unavailable") from None
        return result

    @staticmethod
    def known_hosts_entry(alias: str, identity: WorkerIdentity) -> str:
        if _SSH_ALIAS.fullmatch(alias) is None:
            raise PairingError("ssh_host_alias_invalid")
        key, _ = _public_key_blob(identity.worker_host_public_key)
        return f"{alias} {key}\n"

    @staticmethod
    def authorized_keys_entry(identity: WorkerIdentity, *, forced_command: str) -> str:
        if _FORCED_COMMAND.fullmatch(forced_command) is None or ".." in forced_command.split("/"):
            raise PairingError("forced_command_invalid")
        key, _ = _public_key_blob(identity.core_public_key)
        return f'restrict,command="{forced_command}" {key}\n'


class PairedWorkerSessionCoordinator:
    """Test adapter that couples durable pairing revocation to open channels.

    A store failure creates an in-process admission barrier that stays in
    place until the requested generation is durably revoked or confirmed
    revoked. Product Core must persist its own admission-disable callback state
    across process restart; this test adapter does not provide that guarantee.
    """

    def __init__(self, registry: DurableWorkerPairingRegistry):
        self.registry = registry
        self._lock = RLock()
        self._sessions: dict[tuple[str, str], dict[str, Callable[[], None]]] = {}
        self._pending_revocations: dict[tuple[str, str], int] = {}

    def register_session(self, identity: WorkerIdentity, close: Callable[[], None]) -> str:
        if not callable(close):
            raise PairingError("worker_session_close_invalid")
        with self._lock:
            key = (identity.home_id, identity.worker_id)
            if key in self._pending_revocations:
                raise PairingError("worker_revocation_pending")
            current = self.registry.get_identity(home_id=identity.home_id, worker_id=identity.worker_id)
            if current.generation != identity.generation:
                raise PairingError("key_generation_conflict")
            session_id = secrets.token_urlsafe(18)
            self._sessions.setdefault(key, {})[session_id] = close
            return session_id

    def active_session_count(self, *, home_id: str, worker_id: str) -> int:
        with self._lock:
            return len(self._sessions.get((home_id, worker_id), {}))

    def revoke_worker(
        self,
        *,
        home_id: str,
        worker_id: str,
        expected_generation: int,
        disable_new_sessions: Callable[[], None],
    ) -> WorkerIdentity:
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        if type(expected_generation) is not int or expected_generation < 1:
            raise PairingError("key_generation_invalid")
        if not callable(disable_new_sessions):
            raise PairingError("worker_session_disable_invalid")
        key = (home_id, worker_id)
        callbacks: list[tuple[str, Callable[[], None]]] = []
        identity: WorkerIdentity | None = None
        operation_error: PairingError | None = None
        disable_failed = False
        with self._lock:
            if key in self._pending_revocations:
                raise PairingError("worker_revocation_pending")
            try:
                current = self.registry.get_identity(home_id=home_id, worker_id=worker_id)
            except PairingError as error:
                if error.code not in _PAIRING_STORE_FAILURES and error.code != "worker_not_paired":
                    raise
                self._pending_revocations[key] = expected_generation
                callbacks = list(self._sessions.get(key, {}).items())
                operation_error = (
                    PairingError("pairing_store_unavailable")
                    if error.code in _PAIRING_STORE_FAILURES else error
                )
            else:
                if current.generation != expected_generation:
                    raise PairingError("key_generation_conflict")
                self._pending_revocations[key] = expected_generation
                callbacks = list(self._sessions.get(key, {}).items())
            try:
                disable_new_sessions()
            except Exception:
                disable_failed = True
            if operation_error is None:
                try:
                    identity = self.registry.revoke_worker(
                        home_id=home_id, worker_id=worker_id,
                        expected_generation=expected_generation,
                    )
                except PairingError as error:
                    operation_error = error

        close_failed = self._close_registered_sessions(key, callbacks)

        if close_failed:
            raise PairingError("worker_session_close_failed")
        if disable_failed:
            raise PairingError("worker_session_disable_failed")
        if operation_error is not None:
            if operation_error.code in _PAIRING_STORE_FAILURES:
                raise PairingError("pairing_store_unavailable") from None
            raise operation_error
        if identity is None or identity.state != "revoked":
            raise PairingError("pairing_state_invalid")
        with self._lock:
            if self._pending_revocations.get(key) == expected_generation:
                self._pending_revocations.pop(key, None)
        return identity

    def reconcile_worker_revocation(
        self,
        *,
        home_id: str,
        worker_id: str,
        disable_new_sessions: Callable[[], None],
    ) -> WorkerIdentity:
        """Retry a pending revocation using its original scoped generation."""
        home_id = _bounded_identifier(home_id)
        worker_id = _bounded_identifier(worker_id)
        if not callable(disable_new_sessions):
            raise PairingError("worker_session_disable_invalid")
        key = (home_id, worker_id)
        callbacks: list[tuple[str, Callable[[], None]]]
        identity: WorkerIdentity | None = None
        operation_error: PairingError | None = None
        disable_failed = False
        with self._lock:
            expected_generation = self._pending_revocations.get(key)
            if expected_generation is None:
                raise PairingError("worker_revocation_not_pending")
            callbacks = list(self._sessions.get(key, {}).items())
            try:
                disable_new_sessions()
            except Exception:
                disable_failed = True
            try:
                identity = self.registry.reconcile_revocation(
                    home_id=home_id, worker_id=worker_id,
                    expected_generation=expected_generation,
                )
            except PairingError as error:
                operation_error = error

        close_failed = self._close_registered_sessions(key, callbacks)

        if close_failed:
            raise PairingError("worker_session_close_failed")
        if disable_failed:
            raise PairingError("worker_session_disable_failed")
        if operation_error is not None:
            if operation_error.code in _PAIRING_STORE_FAILURES:
                raise PairingError("pairing_store_unavailable") from None
            raise operation_error
        if identity is None or identity.state != "revoked":
            raise PairingError("pairing_state_invalid")
        with self._lock:
            if self._pending_revocations.get(key) == expected_generation:
                self._pending_revocations.pop(key, None)
        return identity

    def _close_registered_sessions(
        self,
        key: tuple[str, str],
        callbacks: list[tuple[str, Callable[[], None]]],
    ) -> bool:
        closed_ids: set[str] = set()
        close_failed = False
        for session_id, close in callbacks:
            try:
                close()
            except Exception:
                close_failed = True
            else:
                closed_ids.add(session_id)
        with self._lock:
            sessions = self._sessions.get(key, {})
            for session_id in closed_ids:
                sessions.pop(session_id, None)
            if not sessions:
                self._sessions.pop(key, None)
        return close_failed
