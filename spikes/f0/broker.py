"""Experimental, in-memory scoped architectural broker for synthetic F0 data."""
from __future__ import annotations

import copy
import hashlib
import json
import time
import uuid
from dataclasses import dataclass
from typing import Any


class BrokerError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


@dataclass
class Grant:
    grant_id: str
    home_id: str
    thread_id: str
    turn_id: str
    source_ids: frozenset[str]
    operations: frozenset[str]
    expires_at: float
    revoked: bool = False


@dataclass
class Consent:
    consent_id: str
    home_id: str
    turn_id: str
    source_ids: frozenset[str]
    expires_at: float
    revoked: bool = False


def canonical_digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


def strict_object(value: Any, required: set[str], optional: set[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise BrokerError("invalid_schema", f"{where} must be an object")
    missing = required - value.keys()
    extra = value.keys() - required - optional
    if missing or extra:
        raise BrokerError("invalid_schema", f"{where} missing={sorted(missing)} extra={sorted(extra)}")
    return value


class ScopedBroker:
    TOOL_NAMES = frozenset({"list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"})

    def __init__(self, fixture: dict[str, Any], clock=time.time):
        self.home = copy.deepcopy(fixture)
        self.draft = copy.deepcopy(fixture)
        self.clock = clock
        self.grants: dict[str, Grant] = {}
        self.consents: dict[str, Consent] = {}
        self.idempotency: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
        self.pending_questions: list[dict[str, Any]] = []

    def issue_grant(self, *, home_id: str, thread_id: str, turn_id: str,
                    source_ids: list[str], operations: list[str], ttl_seconds: float) -> Grant:
        if home_id != self.home["home_id"]:
            raise BrokerError("wrong_home", "grant home does not match the installation")
        known_sources = {s["id"] for s in self.home["sources"]}
        if not set(source_ids) <= known_sources:
            raise BrokerError("unknown_source", "grant contains an unknown source")
        if not set(operations) <= self.TOOL_NAMES:
            raise BrokerError("unknown_operation", "grant contains an unsupported operation")
        if not 0 < ttl_seconds <= 900:
            raise BrokerError("invalid_expiry", "grant lifetime must be within 1..900 seconds")
        grant = Grant("grant_" + uuid.uuid4().hex, home_id, thread_id, turn_id,
                      frozenset(source_ids), frozenset(operations), self.clock() + ttl_seconds)
        self.grants[grant.grant_id] = grant
        return grant

    def revoke_grant(self, grant_id: str) -> None:
        grant = self.grants.get(grant_id)
        if grant is None:
            raise BrokerError("unknown_grant", "grant not found")
        grant.revoked = True

    def issue_consent(self, *, home_id: str, turn_id: str, source_ids: list[str], ttl_seconds: float) -> Consent:
        known_sources = {s["id"] for s in self.home["sources"]}
        if home_id != self.home["home_id"] or not set(source_ids) <= known_sources:
            raise BrokerError("invalid_consent_scope", "consent must match this home and known sources")
        if not 0 < ttl_seconds <= 900:
            raise BrokerError("invalid_expiry", "consent lifetime must be within 1..900 seconds")
        consent = Consent("consent_" + uuid.uuid4().hex, home_id, turn_id,
                          frozenset(source_ids), self.clock() + ttl_seconds)
        self.consents[consent.consent_id] = consent
        return consent

    def revoke_consent(self, consent_id: str) -> None:
        consent = self.consents.get(consent_id)
        if consent is None:
            raise BrokerError("unknown_consent", "consent not found")
        consent.revoked = True

    def authorize_egress(self, *, consent_id: str, home_id: str, turn_id: str,
                         source_ids: list[str]) -> bool:
        consent = self.consents.get(consent_id)
        if (consent is None or consent.revoked or self.clock() >= consent.expires_at
                or consent.home_id != home_id or consent.turn_id != turn_id
                or not source_ids or not set(source_ids) <= consent.source_ids):
            raise BrokerError("consent_denied", "external evidence transfer is not authorized")
        return True

    def _authorize(self, tool: str, grant_id: str, turn_id: str) -> Grant:
        if tool not in self.TOOL_NAMES:
            raise BrokerError("tool_denied", "tool is not in the architectural allowlist")
        grant = self.grants.get(grant_id)
        if grant is None or grant.revoked:
            raise BrokerError("grant_denied", "grant is missing or revoked")
        if self.clock() >= grant.expires_at:
            raise BrokerError("grant_expired", "grant has expired")
        if turn_id != grant.turn_id:
            raise BrokerError("turn_scope_denied", "grant is bound to another turn")
        if tool not in grant.operations:
            raise BrokerError("operation_denied", "operation is outside the grant")
        return grant

    def call(self, tool: str, arguments: Any, *, grant_id: str, turn_id: str) -> dict[str, Any]:
        grant = self._authorize(tool, grant_id, turn_id)
        if tool == "list_sources":
            strict_object(arguments, set(), set(), "arguments")
            return {"sources": [copy.deepcopy(s) for s in self.home["sources"] if s["id"] in grant.source_ids]}
        if tool == "get_home_model":
            strict_object(arguments, set(), set(), "arguments")
            model = {k: copy.deepcopy(v) for k, v in self.draft.items()
                     if k not in {"sources", "homeassistant", "entities", "states", "bindings", "profiles", "credentials"}}
            return {"home_id": grant.home_id, "draft_id": self.draft["draft_id"],
                    "version": self.draft["version"], "model": model}
        if tool == "propose_patch":
            return self._propose_patch(arguments, grant)
        if tool == "validate_model":
            strict_object(arguments, {"expected_version"}, set(), "arguments")
            if type(arguments["expected_version"]) is not int:
                raise BrokerError("invalid_schema", "expected_version must be an integer")
            if arguments["expected_version"] != self.draft["version"]:
                raise BrokerError("stale_draft", "draft version changed")
            return self._validate()
        if tool == "request_clarification":
            strict_object(arguments, {"question", "choices", "evidence_ids"}, set(), "arguments")
            question, choices, evidence = arguments["question"], arguments["choices"], arguments["evidence_ids"]
            if not isinstance(question, str) or not 1 <= len(question) <= 500:
                raise BrokerError("invalid_schema", "question must contain 1..500 characters")
            if (not isinstance(choices, list) or not 2 <= len(choices) <= 6
                    or any(not isinstance(x, str) or not 1 <= len(x) <= 120 for x in choices)):
                raise BrokerError("invalid_schema", "choices must contain 2..6 short strings")
            self._check_sources(evidence, grant)
            item = {"question_id": "question_" + uuid.uuid4().hex,
                    "question": question, "choices": choices, "evidence_ids": evidence,
                    "status": "awaiting_human_input"}
            self.pending_questions.append(item)
            return item
        raise BrokerError("tool_denied", "tool is not in the architectural allowlist")

    def _check_sources(self, evidence_ids: Any, grant: Grant) -> None:
        if (not isinstance(evidence_ids, list) or any(not isinstance(x, str) for x in evidence_ids)
                or len(evidence_ids) != len(set(evidence_ids))):
            raise BrokerError("invalid_schema", "evidence_ids must be a unique string array")
        if not set(evidence_ids) <= grant.source_ids:
            raise BrokerError("source_scope_denied", "evidence source is outside the grant")

    def _propose_patch(self, arguments: Any, grant: Grant) -> dict[str, Any]:
        strict_object(arguments, {"expected_version", "operation_key", "operations", "evidence_ids"}, set(), "arguments")
        self._check_sources(arguments["evidence_ids"], grant)
        if type(arguments["expected_version"]) is not int:
            raise BrokerError("invalid_schema", "expected_version must be an integer")
        key = arguments["operation_key"]
        if not isinstance(key, str) or not 1 <= len(key) <= 100:
            raise BrokerError("invalid_schema", "operation_key must be a short string")
        fingerprint = canonical_digest(arguments)
        ledger_key = (grant.grant_id, key)
        prior = self.idempotency.get(ledger_key)
        if prior:
            if prior[0] != fingerprint:
                raise BrokerError("idempotency_conflict", "operation key was reused with different intent")
            return copy.deepcopy(prior[1])
        if arguments["expected_version"] != self.draft["version"]:
            raise BrokerError("stale_draft", "draft version changed")
        ops = arguments["operations"]
        if not isinstance(ops, list) or not 1 <= len(ops) <= 32:
            raise BrokerError("invalid_schema", "operations must contain 1..32 typed operations")
        candidate = copy.deepcopy(self.draft)
        normalized = []
        for op in ops:
            strict_object(op, {"type", "wall_id", "length_m"}, set(), "operation")
            if op["type"] != "set_wall_length" or not isinstance(op["wall_id"], str):
                raise BrokerError("invalid_schema", "unsupported typed patch operation")
            value = op["length_m"]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.1 <= value <= 100:
                raise BrokerError("invalid_schema", "wall length must be a finite metric value in range")
            wall = next((w for w in candidate["walls"] if w["id"] == op["wall_id"]), None)
            if wall is None:
                raise BrokerError("unknown_object", "wall does not exist in this draft")
            if not all(wall["openings"][i]["offset_m"] + wall["openings"][i]["width_m"] <= value
                       for i in range(len(wall["openings"]))):
                raise BrokerError("semantic_invalid", "wall would no longer contain its openings")
            before = wall["length_m"]
            wall["length_m"] = float(value)
            normalized.append({"type": op["type"], "wall_id": op["wall_id"],
                               "before_m": before, "after_m": float(value)})
        candidate["version"] += 1
        self.draft = candidate
        result = {"proposal_id": "proposal_" + uuid.uuid4().hex,
                  "home_id": grant.home_id, "draft_id": self.draft["draft_id"],
                  "base_version": arguments["expected_version"], "draft_version": self.draft["version"],
                  "operations": normalized, "evidence_ids": arguments["evidence_ids"],
                  "requires_human_review": True, "published": False}
        self.idempotency[ledger_key] = (fingerprint, copy.deepcopy(result))
        return result

    def _validate(self) -> dict[str, Any]:
        floor_ids = {f["id"] for f in self.draft["floors"]}
        issues = []
        for room in self.draft["rooms"]:
            if room["floor_id"] not in floor_ids:
                issues.append({"code": "unknown_floor", "object_id": room["id"]})
        for wall in self.draft["walls"]:
            if wall["floor_id"] not in floor_ids or wall["length_m"] <= 0:
                issues.append({"code": "invalid_wall", "object_id": wall["id"]})
            for opening in wall["openings"]:
                if opening["offset_m"] < 0 or opening["width_m"] <= 0 or opening["offset_m"] + opening["width_m"] > wall["length_m"]:
                    issues.append({"code": "opening_outside_wall", "object_id": opening["id"]})
        return {"draft_id": self.draft["draft_id"], "version": self.draft["version"],
                "valid": not issues, "issues": issues, "publishable": False}


def tool_schemas() -> list[dict[str, Any]]:
    obj = lambda properties: {"type": "object", "properties": properties,
                              "required": list(properties), "additionalProperties": False}
    string = {"type": "string"}
    return [
        {"name": "list_sources", "description": "List only source metadata inside the current grant.", "inputSchema": obj({})},
        {"name": "get_home_model", "description": "Read the current architectural draft without HA data.", "inputSchema": obj({})},
        {"name": "propose_patch", "description": "Submit typed metric edits to the draft for human review.", "inputSchema": obj({
            "expected_version": {"type": "integer", "minimum": 1}, "operation_key": {"type": "string", "minLength": 1, "maxLength": 100},
            "operations": {"type": "array", "minItems": 1, "maxItems": 32, "items": obj({"type": {"const": "set_wall_length"}, "wall_id": string, "length_m": {"type": "number", "minimum": 0.1, "maximum": 100}})},
            "evidence_ids": {"type": "array", "uniqueItems": True, "items": string}})},
        {"name": "validate_model", "description": "Validate a draft version; cannot publish.", "inputSchema": obj({"expected_version": {"type": "integer", "minimum": 1}})},
        {"name": "request_clarification", "description": "Pause the job for an authorized human answer.", "inputSchema": obj({
            "question": {"type": "string", "minLength": 1, "maxLength": 500},
            "choices": {"type": "array", "minItems": 2, "maxItems": 6, "items": {"type": "string", "minLength": 1, "maxLength": 120}},
            "evidence_ids": {"type": "array", "uniqueItems": True, "items": string}})}
    ]
