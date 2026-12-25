"""Synthetic F0 job/turn lifecycle ledger.

This SQLite spike exercises the approved retry and cancellation contract. It
stores identifiers and lifecycle state only; it is not the product job store.
"""
from __future__ import annotations

import os
import sqlite3
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator


MAX_ATTEMPTS = 3  # Includes the initial attempt.
TERMINAL_ATTEMPT_STATES = {"interrupted", "recovery_required", "completed"}


class LifecycleError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


@dataclass(frozen=True)
class Attempt:
    job_id: str
    attempt_no: int
    thread_id: str
    turn_id: str
    grant_id: str
    state: str


class F0JobLedger:
    """Small durable state machine used only by synthetic F0 tests."""

    def __init__(self, path: str | Path, *, clock: Callable[[], float] = time.time):
        self.path = Path(path)
        self.clock = clock
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not self.path.exists():
            try:
                descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(descriptor)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        db = self._connect()
        try:
            yield db
        finally:
            db.close()

    def _initialize(self) -> None:
        with self._lock, self._connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    home_id TEXT NOT NULL,
                    state TEXT NOT NULL CHECK (state IN (
                        'queued', 'active', 'cancel_requested', 'interrupted',
                        'recovery_required', 'completed'
                    )),
                    attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count BETWEEN 0 AND 3),
                    active_attempt INTEGER,
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS attempts (
                    job_id TEXT NOT NULL REFERENCES jobs(job_id),
                    attempt_no INTEGER NOT NULL CHECK (attempt_no BETWEEN 1 AND 3),
                    thread_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL UNIQUE,
                    grant_id TEXT NOT NULL,
                    state TEXT NOT NULL CHECK (state IN (
                        'active', 'cancel_requested', 'interrupted',
                        'recovery_required', 'completed'
                    )),
                    effect_uncertain INTEGER NOT NULL DEFAULT 0 CHECK (effect_uncertain IN (0, 1)),
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (job_id, attempt_no)
                );
            """)
        os.chmod(self.path, 0o600)

    @staticmethod
    def _bounded_id(value: str, where: str) -> str:
        if (not isinstance(value, str) or not 1 <= len(value) <= 160
                or any(ord(char) < 32 for char in value)):
            raise LifecycleError("invalid_id", f"{where} must be a bounded identifier")
        return value

    def create_job(self, *, job_id: str, home_id: str) -> None:
        job_id = self._bounded_id(job_id, "job_id")
        home_id = self._bounded_id(home_id, "home_id")
        with self._lock, self._connection() as db:
            try:
                db.execute("INSERT INTO jobs(job_id, home_id, state, updated_at) VALUES (?, ?, 'queued', ?)",
                           (job_id, home_id, self.clock()))
            except sqlite3.IntegrityError as exc:
                raise LifecycleError("job_conflict", "job identifier already exists") from exc

    def start_attempt(self, *, job_id: str, thread_id: str, turn_id: str, grant_id: str) -> Attempt:
        job_id = self._bounded_id(job_id, "job_id")
        thread_id = self._bounded_id(thread_id, "thread_id")
        turn_id = self._bounded_id(turn_id, "turn_id")
        grant_id = self._bounded_id(grant_id, "grant_id")
        with self._lock, self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                job = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
                if job is None:
                    raise LifecycleError("unknown_job", "job does not exist")
                if job["state"] == "recovery_required":
                    raise LifecycleError("reconciliation_required", "reconcile the uncertain effect before retry")
                if job["state"] not in {"queued", "interrupted"}:
                    raise LifecycleError("job_not_retryable", "job is not ready for an explicit attempt")
                if job["attempt_count"] >= MAX_ATTEMPTS:
                    raise LifecycleError("attempts_exhausted", "three total attempts have already been used")
                attempt_no = job["attempt_count"] + 1
                now = self.clock()
                db.execute("""INSERT INTO attempts
                    (job_id, attempt_no, thread_id, turn_id, grant_id, state, updated_at)
                    VALUES (?, ?, ?, ?, ?, 'active', ?)""",
                           (job_id, attempt_no, thread_id, turn_id, grant_id, now))
                db.execute("""UPDATE jobs SET state='active', attempt_count=?, active_attempt=?, updated_at=?
                    WHERE job_id=?""", (attempt_no, attempt_no, now, job_id))
                db.commit()
            except Exception:
                db.rollback()
                raise
        return Attempt(job_id, attempt_no, thread_id, turn_id, grant_id, "active")

    def complete_attempt(self, *, job_id: str, attempt_no: int) -> None:
        self._finish(job_id, attempt_no, state="completed", effect_uncertain=False)

    def cancel_attempt(self, *, job_id: str, attempt_no: int, revoke_grant: Callable[[str], None],
                       effect_uncertain: bool) -> str:
        """Persist cancel intent, revoke first, then classify the terminal state."""
        if type(effect_uncertain) is not bool:
            raise LifecycleError("invalid_effect_state", "effect_uncertain must be boolean")
        attempt = self._set_cancel_requested(job_id, attempt_no)
        # If revocation raises, cancel_requested remains durable and blocks retries.
        revoke_grant(attempt.grant_id)
        final_state = "recovery_required" if effect_uncertain else "interrupted"
        self._finish(job_id, attempt_no, state=final_state, effect_uncertain=effect_uncertain,
                     allowed_from={"cancel_requested"})
        return final_state

    def recover_after_restart(self, *, revoke_grant: Callable[[str], None],
                              retry_safe_attempts: set[tuple[str, int]]) -> list[str]:
        """Revoke every orphaned turn; unknown effects require reconciliation."""
        with self._lock, self._connection() as db:
            rows = db.execute("""SELECT job_id, attempt_no, thread_id, turn_id, grant_id, state
                FROM attempts WHERE state IN ('active', 'cancel_requested') ORDER BY job_id, attempt_no""").fetchall()
        recovered: list[str] = []
        for row in rows:
            job_id, attempt_no = row["job_id"], row["attempt_no"]
            if row["state"] == "active":
                self._set_cancel_requested(job_id, attempt_no)
            revoke_grant(row["grant_id"])
            retry_safe = (job_id, attempt_no) in retry_safe_attempts
            state = "interrupted" if retry_safe else "recovery_required"
            self._finish(job_id, attempt_no, state=state, effect_uncertain=not retry_safe,
                         allowed_from={"cancel_requested"})
            recovered.append(f"{job_id}:{attempt_no}:{state}")
        return recovered

    def resolve_recovery(self, *, job_id: str, attempt_no: int, retry_safe: bool) -> None:
        """Allow an explicit retry only after an operator reconciles the effect."""
        if type(retry_safe) is not bool or not retry_safe:
            raise LifecycleError("reconciliation_required", "retry requires a positive reconciliation result")
        with self._lock, self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                job = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
                attempt = db.execute("SELECT * FROM attempts WHERE job_id=? AND attempt_no=?",
                                     (job_id, attempt_no)).fetchone()
                if job is None or attempt is None:
                    raise LifecycleError("unknown_attempt", "job attempt does not exist")
                if job["state"] != "recovery_required" or attempt["state"] != "recovery_required":
                    raise LifecycleError("not_recovering", "job is not awaiting effect reconciliation")
                now = self.clock()
                db.execute("UPDATE attempts SET state='interrupted', effect_uncertain=0, updated_at=? "
                           "WHERE job_id=? AND attempt_no=?", (now, job_id, attempt_no))
                db.execute("UPDATE jobs SET state='interrupted', active_attempt=NULL, updated_at=? "
                           "WHERE job_id=?", (now, job_id))
                db.commit()
            except Exception:
                db.rollback()
                raise

    def status(self, job_id: str) -> dict:
        with self._lock, self._connection() as db:
            job = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if job is None:
                raise LifecycleError("unknown_job", "job does not exist")
            attempts = db.execute("SELECT attempt_no, thread_id, turn_id, state, effect_uncertain "
                                  "FROM attempts WHERE job_id=? ORDER BY attempt_no", (job_id,)).fetchall()
        return {"job_id": job["job_id"], "home_id": job["home_id"], "state": job["state"],
                "attempt_count": job["attempt_count"], "active_attempt": job["active_attempt"],
                "attempts": [dict(row) for row in attempts]}

    def _set_cancel_requested(self, job_id: str, attempt_no: int) -> Attempt:
        with self._lock, self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                attempt = db.execute("SELECT * FROM attempts WHERE job_id=? AND attempt_no=?",
                                     (job_id, attempt_no)).fetchone()
                job = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
                if attempt is None or job is None:
                    raise LifecycleError("unknown_attempt", "job attempt does not exist")
                if attempt["state"] == "cancel_requested":
                    db.commit()
                    return Attempt(job_id, attempt_no, attempt["thread_id"], attempt["turn_id"],
                                   attempt["grant_id"], "cancel_requested")
                if attempt["state"] != "active" or job["active_attempt"] != attempt_no:
                    raise LifecycleError("attempt_not_active", "only the active attempt can be cancelled")
                now = self.clock()
                db.execute("UPDATE attempts SET state='cancel_requested', updated_at=? "
                           "WHERE job_id=? AND attempt_no=?", (now, job_id, attempt_no))
                db.execute("UPDATE jobs SET state='cancel_requested', updated_at=? "
                           "WHERE job_id=?", (now, job_id))
                db.commit()
                return Attempt(job_id, attempt_no, attempt["thread_id"], attempt["turn_id"],
                               attempt["grant_id"], "cancel_requested")
            except Exception:
                db.rollback()
                raise

    def _finish(self, job_id: str, attempt_no: int, *, state: str, effect_uncertain: bool,
                allowed_from: set[str] | None = None) -> None:
        if state not in TERMINAL_ATTEMPT_STATES:
            raise LifecycleError("invalid_state", "terminal attempt state is invalid")
        allowed_from = allowed_from or {"active"}
        with self._lock, self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                attempt = db.execute("SELECT state FROM attempts WHERE job_id=? AND attempt_no=?",
                                     (job_id, attempt_no)).fetchone()
                job = db.execute("SELECT active_attempt FROM jobs WHERE job_id=?", (job_id,)).fetchone()
                if attempt is None or job is None:
                    raise LifecycleError("unknown_attempt", "job attempt does not exist")
                if attempt["state"] not in allowed_from:
                    raise LifecycleError("attempt_not_active", "attempt is already terminal")
                now = self.clock()
                db.execute("UPDATE attempts SET state=?, effect_uncertain=?, updated_at=? "
                           "WHERE job_id=? AND attempt_no=?",
                           (state, int(effect_uncertain), now, job_id, attempt_no))
                db.execute("UPDATE jobs SET state=?, active_attempt=NULL, updated_at=? WHERE job_id=?",
                           (state, now, job_id))
                db.commit()
            except Exception:
                db.rollback()
                raise
