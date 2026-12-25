"""SQLite-backed synthetic broker state for F0 restart and CAS experiments.

This adapter is not used by the App Server or the HTTP MCP composition root.
It stores only the synthetic architectural draft, typed proposal results,
turn grants, consent metadata, and pending questions. It stores no auth token
or Home Assistant state.
"""
from __future__ import annotations

import json
import hashlib
import math
import os
import sqlite3
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from broker import BrokerError, Consent, Grant, ScopedBroker, project_architectural_model


class SqliteBrokerState:
    def __init__(self, path: str | Path, fixture: dict[str, Any]):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        try:
            if stat.S_IMODE(self.path.parent.stat().st_mode) & 0o077:
                raise BrokerError("state_directory_not_private", "broker state directory must be private")
            if self.path.is_symlink():
                raise BrokerError("state_path_invalid", "broker state file cannot be a symbolic link")
            if not self.path.exists():
                try:
                    descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError:
                    pass
                else:
                    os.close(descriptor)
            if not self.path.is_file():
                raise BrokerError("state_path_invalid", "broker state path must be a regular file")
            self._initialize(fixture)
            os.chmod(self.path, 0o600)
        except BrokerError:
            raise
        except (OSError, sqlite3.Error):
            raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None

    def _connect(self) -> sqlite3.Connection:
        uri = f"{self.path.absolute().as_uri()}?mode=rw"
        db = sqlite3.connect(uri, uri=True, timeout=5.0, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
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

    @staticmethod
    def normalize_draft(value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise BrokerError("state_invalid", "stored draft must be an object")
        version = value.get("version")
        if type(version) is not int or version < 1:
            raise BrokerError("state_invalid", "stored draft version is invalid")
        return {
            "home_id": _bounded_identifier(value.get("home_id"), "home_id"),
            "draft_id": _bounded_identifier(value.get("draft_id"), "draft_id"),
            "version": version,
            **project_architectural_model(value),
        }

    def _initialize(self, fixture: dict[str, Any]) -> None:
        draft = self.normalize_draft(fixture)
        db = self._connect()
        try:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS broker_state (
                    home_id TEXT PRIMARY KEY,
                    draft_id TEXT NOT NULL,
                    draft_json TEXT NOT NULL,
                    pending_questions_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS grants (
                    grant_id TEXT PRIMARY KEY,
                    home_id TEXT NOT NULL,
                    thread_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    source_ids_json TEXT NOT NULL,
                    operations_json TEXT NOT NULL,
                    expires_at REAL NOT NULL,
                    revoked INTEGER NOT NULL CHECK (revoked IN (0, 1))
                );
                CREATE TABLE IF NOT EXISTS consents (
                    consent_id TEXT PRIMARY KEY,
                    home_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    source_ids_json TEXT NOT NULL,
                    expires_at REAL NOT NULL,
                    revoked INTEGER NOT NULL CHECK (revoked IN (0, 1))
                );
                CREATE TABLE IF NOT EXISTS idempotency (
                    grant_id TEXT NOT NULL,
                    operation_key TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    PRIMARY KEY (grant_id, operation_key)
                );
                CREATE TABLE IF NOT EXISTS mcp_sessions (
                    session_token_sha256 TEXT PRIMARY KEY,
                    grant_id TEXT UNIQUE
                );
            """)
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("SELECT home_id, draft_id, draft_json FROM broker_state").fetchall()
            if not rows:
                db.execute(
                    "INSERT INTO broker_state(home_id, draft_id, draft_json, pending_questions_json) VALUES (?, ?, ?, '[]')",
                    (draft["home_id"], draft["draft_id"], _json(draft)),
                )
            elif (len(rows) != 1 or rows[0]["home_id"] != draft["home_id"]
                  or rows[0]["draft_id"] != draft["draft_id"]):
                raise BrokerError("state_home_mismatch", "stored broker state does not match this synthetic home")
            else:
                try:
                    stored = self.normalize_draft(json.loads(rows[0]["draft_json"]))
                except (json.JSONDecodeError, TypeError):
                    raise BrokerError("state_invalid", "stored draft cannot be decoded") from None
                if stored["home_id"] != draft["home_id"] or stored["draft_id"] != draft["draft_id"]:
                    raise BrokerError("state_home_mismatch", "stored broker state does not match this synthetic home")
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def load_broker_state(self, db: sqlite3.Connection) -> tuple[dict[str, Any], list[dict[str, Any]], dict[tuple[str, str], tuple[str, dict[str, Any]]]]:
        row = db.execute(
            "SELECT draft_json, pending_questions_json FROM broker_state LIMIT 1"
        ).fetchone()
        if row is None:
            raise BrokerError("state_invalid", "durable broker state is missing")
        try:
            draft = self.normalize_draft(json.loads(row["draft_json"]))
            questions = json.loads(row["pending_questions_json"])
        except (json.JSONDecodeError, TypeError):
            raise BrokerError("state_invalid", "durable broker state cannot be decoded") from None
        if not isinstance(questions, list) or any(not isinstance(item, dict) for item in questions):
            raise BrokerError("state_invalid", "stored clarification state is invalid")
        idempotency: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
        for item in db.execute("SELECT grant_id, operation_key, fingerprint, result_json FROM idempotency"):
            try:
                result = json.loads(item["result_json"])
            except json.JSONDecodeError:
                raise BrokerError("state_invalid", "stored idempotency result cannot be decoded") from None
            if not isinstance(result, dict) or not isinstance(item["fingerprint"], str):
                raise BrokerError("state_invalid", "stored idempotency record is invalid")
            idempotency[(item["grant_id"], item["operation_key"])] = (item["fingerprint"], result)
        return draft, questions, idempotency

    def save_broker_state(
        self,
        db: sqlite3.Connection,
        draft: dict[str, Any],
        questions: list[dict[str, Any]],
        idempotency: dict[tuple[str, str], tuple[str, dict[str, Any]]],
    ) -> None:
        normalized = self.normalize_draft(draft)
        cursor = db.execute(
            "UPDATE broker_state SET draft_id=?, draft_json=?, pending_questions_json=? WHERE home_id=?",
            (normalized["draft_id"], _json(normalized), _json(questions), normalized["home_id"]),
        )
        if cursor.rowcount != 1:
            raise BrokerError("state_invalid", "durable broker state changed homes")
        for (grant_id, operation_key), (fingerprint, result) in idempotency.items():
            db.execute(
                """INSERT INTO idempotency(grant_id, operation_key, fingerprint, result_json)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(grant_id, operation_key) DO UPDATE SET
                     fingerprint=excluded.fingerprint, result_json=excluded.result_json""",
                (grant_id, operation_key, fingerprint, _json(result)),
            )

    def create_grant(self, grant: Grant) -> None:
        with self.transaction() as db:
            db.execute(
                """INSERT INTO grants
                   (grant_id, home_id, thread_id, turn_id, source_ids_json, operations_json, expires_at, revoked)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (grant.grant_id, grant.home_id, grant.thread_id, grant.turn_id,
                 _json(sorted(grant.source_ids)), _json(sorted(grant.operations)), grant.expires_at,
                 int(grant.revoked)),
            )

    def get_grant(self, grant_id: str) -> Grant | None:
        db = self._connect()
        try:
            row = db.execute("SELECT * FROM grants WHERE grant_id=?", (grant_id,)).fetchone()
        finally:
            db.close()
        if row is None:
            return None
        try:
            source_ids = json.loads(row["source_ids_json"])
            operations = json.loads(row["operations_json"])
            if (not isinstance(source_ids, list) or any(not isinstance(value, str) for value in source_ids)
                    or not isinstance(operations, list) or any(not isinstance(value, str) for value in operations)
                    or type(row["revoked"]) is not int or row["revoked"] not in (0, 1)):
                raise ValueError
            expires_at = float(row["expires_at"])
            if not math.isfinite(expires_at):
                raise ValueError
            identifiers = (row["grant_id"], row["home_id"], row["thread_id"], row["turn_id"])
            if any(not isinstance(value, str) or not value for value in identifiers):
                raise ValueError
            return Grant(*identifiers, frozenset(source_ids), frozenset(operations), expires_at,
                         bool(row["revoked"]))
        except (ValueError, TypeError, json.JSONDecodeError):
            raise BrokerError("grant_state_invalid", "stored grant is invalid") from None

    def revoke_grant(self, grant_id: str) -> None:
        with self.transaction() as db:
            cursor = db.execute("UPDATE grants SET revoked=1 WHERE grant_id=?", (grant_id,))
            if cursor.rowcount != 1:
                raise BrokerError("unknown_grant", "grant not found")

    def create_consent(self, consent: Consent) -> None:
        with self.transaction() as db:
            db.execute(
                """INSERT INTO consents
                   (consent_id, home_id, turn_id, source_ids_json, expires_at, revoked)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (consent.consent_id, consent.home_id, consent.turn_id,
                 _json(sorted(consent.source_ids)), consent.expires_at, int(consent.revoked)),
            )

    def get_consent(self, consent_id: str) -> Consent | None:
        db = self._connect()
        try:
            row = db.execute("SELECT * FROM consents WHERE consent_id=?", (consent_id,)).fetchone()
        finally:
            db.close()
        if row is None:
            return None
        try:
            source_ids = json.loads(row["source_ids_json"])
            if (not isinstance(source_ids, list) or any(not isinstance(value, str) for value in source_ids)
                    or type(row["revoked"]) is not int or row["revoked"] not in (0, 1)):
                raise ValueError
            expires_at = float(row["expires_at"])
            if not math.isfinite(expires_at):
                raise ValueError
            identifiers = (row["consent_id"], row["home_id"], row["turn_id"])
            if any(not isinstance(value, str) or not value for value in identifiers):
                raise ValueError
            return Consent(*identifiers, frozenset(source_ids), expires_at, bool(row["revoked"]))
        except (ValueError, TypeError, json.JSONDecodeError):
            raise BrokerError("consent_state_invalid", "stored consent is invalid") from None

    def revoke_consent(self, consent_id: str) -> None:
        with self.transaction() as db:
            cursor = db.execute("UPDATE consents SET revoked=1 WHERE consent_id=?", (consent_id,))
            if cursor.rowcount != 1:
                raise BrokerError("unknown_consent", "consent not found")

    @staticmethod
    def session_token_digest(session_token: str) -> str:
        if (not isinstance(session_token, str) or not 32 <= len(session_token) <= 256
                or any(ord(char) < 33 or ord(char) > 126 for char in session_token)):
            raise BrokerError("session_token_invalid", "MCP session token is invalid")
        return hashlib.sha256(session_token.encode("ascii")).hexdigest()

    def register_mcp_session(self, session_token: str) -> None:
        digest = self.session_token_digest(session_token)
        with self.transaction() as db:
            db.execute(
                "INSERT OR IGNORE INTO mcp_sessions(session_token_sha256, grant_id) VALUES (?, NULL)",
                (digest,),
            )

    def bind_mcp_session(self, session_token: str, grant_id: str, *, now: float) -> None:
        digest = self.session_token_digest(session_token)
        with self.transaction() as db:
            grant = db.execute(
                "SELECT expires_at, revoked FROM grants WHERE grant_id=?", (grant_id,)
            ).fetchone()
            if grant is None or bool(grant["revoked"]):
                raise BrokerError("grant_denied", "grant cannot be bound to an MCP session")
            if now >= float(grant["expires_at"]):
                raise BrokerError("grant_expired", "grant cannot be bound to an MCP session")
            session = db.execute(
                "SELECT grant_id FROM mcp_sessions WHERE session_token_sha256=?", (digest,)
            ).fetchone()
            if session is None:
                raise BrokerError("mcp_session_unknown", "MCP session is not registered")
            current_grant_id = session["grant_id"]
            if current_grant_id is not None and current_grant_id != grant_id:
                raise BrokerError("mcp_session_already_bound", "MCP session is already bound")
            try:
                db.execute(
                    "UPDATE mcp_sessions SET grant_id=? WHERE session_token_sha256=?",
                    (grant_id, digest),
                )
            except sqlite3.IntegrityError:
                raise BrokerError("grant_already_bound", "grant is already bound to an MCP session") from None

    def mcp_session_grant_id(self, session_token: str) -> tuple[bool, str | None]:
        digest = self.session_token_digest(session_token)
        db = self._connect()
        try:
            row = db.execute(
                "SELECT grant_id FROM mcp_sessions WHERE session_token_sha256=?", (digest,)
            ).fetchone()
        finally:
            db.close()
        return (False, None) if row is None else (True, row["grant_id"])


class DurableScopedBroker(ScopedBroker):
    """Synthetic SQLite-backed broker used only for F0 restart/CAS tests."""

    def __init__(self, fixture: dict[str, Any], *, state_path: str | Path, clock=None):
        if clock is None:
            super().__init__(fixture)
        else:
            super().__init__(fixture, clock=clock)
        self.state = SqliteBrokerState(state_path, fixture)
        db = self.state._connect()
        try:
            self.draft, self.pending_questions, self.idempotency = self.state.load_broker_state(db)
            self._check_home_state()
        except sqlite3.Error:
            raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None
        finally:
            db.close()

    def _check_home_state(self) -> None:
        if (self.draft.get("home_id") != self.home.get("home_id")
                or self.draft.get("draft_id") != self.home.get("draft_id")):
            raise BrokerError("state_home_mismatch", "stored broker state does not match this synthetic home")

    def issue_grant(self, **kwargs: Any) -> Grant:
        with self._state_lock:
            grant = super().issue_grant(**kwargs)
            try:
                self.state.create_grant(grant)
            except (OSError, sqlite3.Error):
                self.grants.pop(grant.grant_id, None)
                raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None
            return grant

    def revoke_grant(self, grant_id: str) -> None:
        with self._state_lock:
            try:
                self.state.revoke_grant(grant_id)
            except (OSError, sqlite3.Error):
                raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None
            grant = self.grants.get(grant_id)
            if grant is not None:
                grant.revoked = True

    def issue_consent(self, **kwargs: Any) -> Consent:
        with self._state_lock:
            consent = super().issue_consent(**kwargs)
            try:
                self.state.create_consent(consent)
            except (OSError, sqlite3.Error):
                self.consents.pop(consent.consent_id, None)
                raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None
            return consent

    def revoke_consent(self, consent_id: str) -> None:
        with self._state_lock:
            try:
                self.state.revoke_consent(consent_id)
            except (OSError, sqlite3.Error):
                raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None
            consent = self.consents.get(consent_id)
            if consent is not None:
                consent.revoked = True

    def _lookup_grant(self, grant_id: str) -> Grant | None:
        try:
            return self.state.get_grant(grant_id)
        except (OSError, sqlite3.Error):
            raise BrokerError("grant_state_unavailable", "grant authorization is unavailable") from None

    def _lookup_consent(self, consent_id: str) -> Consent | None:
        try:
            return self.state.get_consent(consent_id)
        except (OSError, sqlite3.Error):
            raise BrokerError("consent_state_unavailable", "consent authorization is unavailable") from None

    def register_mcp_session(self, session_token: str) -> None:
        try:
            self.state.register_mcp_session(session_token)
        except (OSError, sqlite3.Error):
            raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None

    def bind_mcp_session(self, session_token: str, grant_id: str) -> None:
        try:
            self.state.bind_mcp_session(session_token, grant_id, now=self.clock())
        except (OSError, sqlite3.Error):
            raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None

    def mcp_session_authorization(self, session_token: str) -> tuple[bool, dict[str, str] | None]:
        try:
            known, grant_id = self.state.mcp_session_grant_id(session_token)
            if not known or grant_id is None:
                return known, None
            grant = self.state.get_grant(grant_id)
            if grant is None:
                raise BrokerError("grant_state_invalid", "MCP session grant is missing")
            return True, {
                "grant_id": grant.grant_id,
                "thread_id": grant.thread_id,
                "turn_id": grant.turn_id,
            }
        except (OSError, sqlite3.Error):
            raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None

    def call(self, tool: str, arguments: Any, *, grant_id: str,
             thread_id: str, turn_id: str) -> dict[str, Any]:
        with self._state_lock:
            try:
                with self.state.transaction() as db:
                    self.draft, self.pending_questions, self.idempotency = self.state.load_broker_state(db)
                    self._check_home_state()
                    result = super().call(tool, arguments, grant_id=grant_id,
                                          thread_id=thread_id, turn_id=turn_id)
                    self.state.save_broker_state(db, self.draft, self.pending_questions, self.idempotency)
                    return result
            except BrokerError:
                raise
            except (OSError, sqlite3.Error):
                raise BrokerError("state_store_unavailable", "durable broker state is unavailable") from None


def _bounded_identifier(value: Any, where: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 160 or any(ord(char) < 32 for char in value):
        raise BrokerError("state_invalid", f"stored {where} is invalid")
    return value


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
