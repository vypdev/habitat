"""Experimental, in-memory scoped architectural broker for synthetic F0 data."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import time
import uuid
from dataclasses import dataclass
from threading import RLock
from typing import Any, Literal, TypedDict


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


class SourceDTO(TypedDict):
    id: str
    kind: str
    floor_id: str
    sensitivity: str


class OpeningDTO(TypedDict):
    id: str
    kind: Literal["door", "window"]
    offset_m: float
    width_m: float
    sill_m: float
    head_m: float


class FloorDTO(TypedDict):
    id: str
    elevation_m: float
    rooms: list[str]


class RoomDTO(TypedDict):
    id: str
    floor_id: str
    name: str
    polygon_m: list[list[float]]


class WallDTO(TypedDict):
    id: str
    floor_id: str
    axis: Literal["x", "y"]
    start_m: list[float]
    length_m: float
    height_m: float
    thickness_m: float
    openings: list[OpeningDTO]


class StairDTO(TypedDict):
    id: str
    from_floor: str
    to_floor: str
    start_m: list[float]
    run_m: float
    rise_m: float
    width_m: float
    steps: int


class AssetDTO(TypedDict):
    id: str
    revision: int
    dimensions_m: list[float]


class InstanceDTO(TypedDict):
    id: str
    asset_id: str
    floor_id: str
    room_id: str
    pose_m: list[float]


class ArchitecturalModelDTO(TypedDict):
    floors: list[FloorDTO]
    rooms: list[RoomDTO]
    walls: list[WallDTO]
    stairs: list[StairDTO]
    assets: list[AssetDTO]
    instances: list[InstanceDTO]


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


def dto_object(value: Any, fields: set[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != fields:
        raise BrokerError("invalid_dto", f"{where} does not match the architectural DTO allowlist")
    return value


def dto_string(value: Any, where: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 160 or any(ord(char) < 32 for char in value):
        raise BrokerError("invalid_dto", f"{where} must be a bounded text identifier")
    return value


def dto_number(value: Any, where: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise BrokerError("invalid_dto", f"{where} must be a finite number")
    number = float(value)
    if minimum is not None and number < minimum:
        raise BrokerError("invalid_dto", f"{where} is below its minimum")
    return number


def dto_vector(value: Any, length: int, where: str) -> list[float]:
    if not isinstance(value, list) or len(value) != length:
        raise BrokerError("invalid_dto", f"{where} must be a {length}-component vector")
    return [dto_number(component, f"{where}[{index}]") for index, component in enumerate(value)]


def dto_id_list(value: Any, where: str) -> list[str]:
    if not isinstance(value, list):
        raise BrokerError("invalid_dto", f"{where} must be an array")
    return [dto_string(item, f"{where}[{index}]") for index, item in enumerate(value)]


def project_source(value: Any) -> SourceDTO:
    source = dto_object(value, {"id", "kind", "floor_id", "sensitivity"}, "source")
    return {key: dto_string(source[key], f"source.{key}")
            for key in ("id", "kind", "floor_id", "sensitivity")}


def project_opening(value: Any) -> OpeningDTO:
    opening = dto_object(value, {"id", "kind", "offset_m", "width_m", "sill_m", "head_m"}, "opening")
    kind = dto_string(opening["kind"], "opening.kind")
    if kind not in {"door", "window"}:
        raise BrokerError("invalid_dto", "opening.kind is outside the architectural allowlist")
    return {"id": dto_string(opening["id"], "opening.id"), "kind": kind,
            "offset_m": dto_number(opening["offset_m"], "opening.offset_m", minimum=0),
            "width_m": dto_number(opening["width_m"], "opening.width_m", minimum=0.001),
            "sill_m": dto_number(opening["sill_m"], "opening.sill_m", minimum=0),
            "head_m": dto_number(opening["head_m"], "opening.head_m", minimum=0)}


def project_floor(value: Any) -> FloorDTO:
    floor = dto_object(value, {"id", "elevation_m", "rooms"}, "floor")
    return {"id": dto_string(floor["id"], "floor.id"),
            "elevation_m": dto_number(floor["elevation_m"], "floor.elevation_m"),
            "rooms": dto_id_list(floor["rooms"], "floor.rooms")}


def project_room(value: Any) -> RoomDTO:
    room = dto_object(value, {"id", "floor_id", "name", "polygon_m"}, "room")
    polygon = room["polygon_m"]
    if not isinstance(polygon, list) or len(polygon) < 3:
        raise BrokerError("invalid_dto", "room.polygon_m must contain at least three points")
    return {"id": dto_string(room["id"], "room.id"),
            "floor_id": dto_string(room["floor_id"], "room.floor_id"),
            "name": dto_string(room["name"], "room.name"),
            "polygon_m": [dto_vector(point, 2, f"room.polygon_m[{index}]")
                          for index, point in enumerate(polygon)]}


def project_wall(value: Any) -> WallDTO:
    wall = dto_object(value, {"id", "floor_id", "axis", "start_m", "length_m", "height_m", "thickness_m", "openings"}, "wall")
    axis = dto_string(wall["axis"], "wall.axis")
    if axis not in {"x", "y"}:
        raise BrokerError("invalid_dto", "wall.axis is outside the architectural allowlist")
    openings = wall["openings"]
    if not isinstance(openings, list):
        raise BrokerError("invalid_dto", "wall.openings must be an array")
    return {"id": dto_string(wall["id"], "wall.id"),
            "floor_id": dto_string(wall["floor_id"], "wall.floor_id"),
            "axis": axis, "start_m": dto_vector(wall["start_m"], 2, "wall.start_m"),
            "length_m": dto_number(wall["length_m"], "wall.length_m", minimum=0.001),
            "height_m": dto_number(wall["height_m"], "wall.height_m", minimum=0.001),
            "thickness_m": dto_number(wall["thickness_m"], "wall.thickness_m", minimum=0.001),
            "openings": [project_opening(item) for item in openings]}


def project_stair(value: Any) -> StairDTO:
    stair = dto_object(value, {"id", "from_floor", "to_floor", "start_m", "run_m", "rise_m", "width_m", "steps"}, "stair")
    steps = stair["steps"]
    if type(steps) is not int or not 1 <= steps <= 256:
        raise BrokerError("invalid_dto", "stair.steps must be an integer in range")
    return {"id": dto_string(stair["id"], "stair.id"),
            "from_floor": dto_string(stair["from_floor"], "stair.from_floor"),
            "to_floor": dto_string(stair["to_floor"], "stair.to_floor"),
            "start_m": dto_vector(stair["start_m"], 2, "stair.start_m"),
            "run_m": dto_number(stair["run_m"], "stair.run_m", minimum=0.001),
            "rise_m": dto_number(stair["rise_m"], "stair.rise_m", minimum=0.001),
            "width_m": dto_number(stair["width_m"], "stair.width_m", minimum=0.001), "steps": steps}


def project_asset(value: Any) -> AssetDTO:
    asset = dto_object(value, {"id", "revision", "dimensions_m"}, "asset")
    revision = asset["revision"]
    if type(revision) is not int or revision < 1:
        raise BrokerError("invalid_dto", "asset.revision must be a positive integer")
    dimensions = dto_vector(asset["dimensions_m"], 3, "asset.dimensions_m")
    if any(dimension <= 0 for dimension in dimensions):
        raise BrokerError("invalid_dto", "asset dimensions must be positive")
    return {"id": dto_string(asset["id"], "asset.id"), "revision": revision, "dimensions_m": dimensions}


def project_instance(value: Any) -> InstanceDTO:
    instance = dto_object(value, {"id", "asset_id", "floor_id", "room_id", "pose_m"}, "instance")
    return {"id": dto_string(instance["id"], "instance.id"),
            "asset_id": dto_string(instance["asset_id"], "instance.asset_id"),
            "floor_id": dto_string(instance["floor_id"], "instance.floor_id"),
            "room_id": dto_string(instance["room_id"], "instance.room_id"),
            "pose_m": dto_vector(instance["pose_m"], 3, "instance.pose_m")}


def project_architectural_model(value: Any) -> ArchitecturalModelDTO:
    if not isinstance(value, dict):
        raise BrokerError("invalid_dto", "architectural model must be an object")
    projectors = {"floors": project_floor, "rooms": project_room, "walls": project_wall,
                  "stairs": project_stair, "assets": project_asset, "instances": project_instance}
    result = {}
    for field, projector in projectors.items():
        items = value.get(field)
        if not isinstance(items, list):
            raise BrokerError("invalid_dto", f"architectural model {field} must be an array")
        result[field] = [projector(item) for item in items]
    return result


def scope_architectural_model(model: ArchitecturalModelDTO,
                              allowed_floor_ids: set[str]) -> ArchitecturalModelDTO:
    floors = [floor for floor in model["floors"] if floor["id"] in allowed_floor_ids]
    rooms = [room for room in model["rooms"] if room["floor_id"] in allowed_floor_ids]
    room_ids = {room["id"] for room in rooms}
    instances = [instance for instance in model["instances"]
                 if instance["floor_id"] in allowed_floor_ids and instance["room_id"] in room_ids]
    asset_ids = {instance["asset_id"] for instance in instances}
    return {
        "floors": floors,
        "rooms": rooms,
        "walls": [wall for wall in model["walls"] if wall["floor_id"] in allowed_floor_ids],
        "stairs": [stair for stair in model["stairs"]
                   if stair["from_floor"] in allowed_floor_ids and stair["to_floor"] in allowed_floor_ids],
        "assets": [asset for asset in model["assets"] if asset["id"] in asset_ids],
        "instances": instances,
    }


class ScopedBroker:
    TOOL_NAMES = frozenset({"list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"})

    def __init__(self, fixture: dict[str, Any], clock=time.time):
        self.home = copy.deepcopy(fixture)
        self.draft = copy.deepcopy(fixture)
        self.clock = clock
        self._state_lock = RLock()
        self.grants: dict[str, Grant] = {}
        self.consents: dict[str, Consent] = {}
        self.idempotency: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
        self.pending_questions: list[dict[str, Any]] = []

    def issue_grant(self, *, home_id: str, thread_id: str, turn_id: str,
                    source_ids: list[str], operations: list[str], ttl_seconds: float) -> Grant:
        with self._state_lock:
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
            return copy.deepcopy(grant)

    def revoke_grant(self, grant_id: str) -> None:
        with self._state_lock:
            grant = self.grants.get(grant_id)
            if grant is None:
                raise BrokerError("unknown_grant", "grant not found")
            grant.revoked = True

    def issue_consent(self, *, home_id: str, turn_id: str, source_ids: list[str], ttl_seconds: float) -> Consent:
        with self._state_lock:
            known_sources = {s["id"] for s in self.home["sources"]}
            if home_id != self.home["home_id"] or not set(source_ids) <= known_sources:
                raise BrokerError("invalid_consent_scope", "consent must match this home and known sources")
            if not 0 < ttl_seconds <= 900:
                raise BrokerError("invalid_expiry", "consent lifetime must be within 1..900 seconds")
            consent = Consent("consent_" + uuid.uuid4().hex, home_id, turn_id,
                              frozenset(source_ids), self.clock() + ttl_seconds)
            self.consents[consent.consent_id] = consent
            return copy.deepcopy(consent)

    def revoke_consent(self, consent_id: str) -> None:
        with self._state_lock:
            consent = self.consents.get(consent_id)
            if consent is None:
                raise BrokerError("unknown_consent", "consent not found")
            consent.revoked = True

    def _lookup_grant(self, grant_id: str) -> Grant | None:
        return self.grants.get(grant_id)

    def _lookup_consent(self, consent_id: str) -> Consent | None:
        return self.consents.get(consent_id)

    def authorize_egress(self, *, consent_id: str, home_id: str, turn_id: str,
                         source_ids: list[str]) -> bool:
        with self._state_lock:
            consent = self._lookup_consent(consent_id)
            if (consent is None or consent.revoked or self.clock() >= consent.expires_at
                    or home_id != self.home["home_id"] or consent.home_id != home_id or consent.turn_id != turn_id
                    or not source_ids or not set(source_ids) <= consent.source_ids):
                raise BrokerError("consent_denied", "external evidence transfer is not authorized")
            return True

    def _authorize(self, tool: str, grant_id: str, thread_id: str, turn_id: str) -> Grant:
        if tool not in self.TOOL_NAMES:
            raise BrokerError("tool_denied", "tool is not in the architectural allowlist")
        grant = self._lookup_grant(grant_id)
        if grant is None or grant.revoked:
            raise BrokerError("grant_denied", "grant is missing or revoked")
        if grant.home_id != self.home["home_id"]:
            raise BrokerError("wrong_home", "grant does not match the installation")
        if self.clock() >= grant.expires_at:
            raise BrokerError("grant_expired", "grant has expired")
        if thread_id != grant.thread_id:
            raise BrokerError("thread_scope_denied", "grant is bound to another thread")
        if turn_id != grant.turn_id:
            raise BrokerError("turn_scope_denied", "grant is bound to another turn")
        if tool not in grant.operations:
            raise BrokerError("operation_denied", "operation is outside the grant")
        return grant

    def call(self, tool: str, arguments: Any, *, grant_id: str,
             thread_id: str, turn_id: str) -> dict[str, Any]:
        with self._state_lock:
            grant = self._authorize(tool, grant_id, thread_id, turn_id)
            return self._call_authorized(tool, arguments, grant)

    def _call_authorized(self, tool: str, arguments: Any, grant: Grant) -> dict[str, Any]:
        if tool == "list_sources":
            strict_object(arguments, set(), set(), "arguments")
            return {"sources": [project_source(s) for s in self.home["sources"] if s["id"] in grant.source_ids]}
        if tool == "get_home_model":
            strict_object(arguments, set(), set(), "arguments")
            model = self._project_granted_model(grant)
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
            return self._validate(self._project_granted_model(grant))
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

    def _project_granted_model(self, grant: Grant) -> ArchitecturalModelDTO:
        source_ids_by_floor: dict[str, set[str]] = {}
        for raw_source in self.home["sources"]:
            source = project_source(raw_source)
            source_ids_by_floor.setdefault(source["floor_id"], set()).add(source["id"])
        allowed_floor_ids = {floor_id for floor_id, source_ids in source_ids_by_floor.items()
                             if source_ids <= grant.source_ids}
        model = project_architectural_model(self.draft)
        return scope_architectural_model(model, allowed_floor_ids)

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
        allowed_wall_ids = {wall["id"] for wall in self._project_granted_model(grant)["walls"]}
        candidate = copy.deepcopy(self.draft)
        normalized = []
        for op in ops:
            strict_object(op, {"type", "wall_id", "length_m"}, set(), "operation")
            if op["type"] != "set_wall_length" or not isinstance(op["wall_id"], str):
                raise BrokerError("invalid_schema", "unsupported typed patch operation")
            if op["wall_id"] not in allowed_wall_ids:
                raise BrokerError("object_scope_denied", "object is outside the grant scope")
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

    def _validate(self, model: ArchitecturalModelDTO) -> dict[str, Any]:
        floor_ids = {f["id"] for f in model["floors"]}
        issues = []
        for room in model["rooms"]:
            if room["floor_id"] not in floor_ids:
                issues.append({"code": "unknown_floor", "object_id": room["id"]})
        for wall in model["walls"]:
            if wall["floor_id"] not in floor_ids or wall["length_m"] <= 0:
                issues.append({"code": "invalid_wall", "object_id": wall["id"]})
            for opening in wall["openings"]:
                if opening["offset_m"] < 0 or opening["width_m"] <= 0 or opening["offset_m"] + opening["width_m"] > wall["length_m"]:
                    issues.append({"code": "opening_outside_wall", "object_id": opening["id"]})
        return {"draft_id": self.draft["draft_id"], "version": self.draft["version"],
                "scope_floor_ids": sorted(floor_ids),
                "valid": not issues, "issues": issues, "publishable": False}


def tool_schemas() -> list[dict[str, Any]]:
    obj = lambda properties: {"type": "object", "properties": properties,
                              "required": list(properties), "additionalProperties": False}
    string = {"type": "string"}
    return [
        {"name": "list_sources", "description": "List only source metadata inside the current grant.", "inputSchema": obj({})},
        {"name": "get_home_model", "description": "Read the current architectural draft only for floors whose evidence is inside the current grant; excludes out-of-scope floors.", "inputSchema": obj({})},
        {"name": "propose_patch", "description": "Submit typed metric edits to the draft for human review.", "inputSchema": obj({
            "expected_version": {"type": "integer", "minimum": 1}, "operation_key": {"type": "string", "minLength": 1, "maxLength": 100},
            "operations": {"type": "array", "minItems": 1, "maxItems": 32, "items": obj({"type": {"const": "set_wall_length"}, "wall_id": string, "length_m": {"type": "number", "minimum": 0.1, "maximum": 100}})},
            "evidence_ids": {"type": "array", "uniqueItems": True, "items": string}})},
        {"name": "validate_model", "description": "Validate the current grant-scoped architectural draft; cannot publish.", "inputSchema": obj({"expected_version": {"type": "integer", "minimum": 1}})},
        {"name": "request_clarification", "description": "Pause the job for an authorized human answer.", "inputSchema": obj({
            "question": {"type": "string", "minLength": 1, "maxLength": 500},
            "choices": {"type": "array", "minItems": 2, "maxItems": 6, "items": {"type": "string", "minLength": 1, "maxLength": 120}},
            "evidence_ids": {"type": "array", "uniqueItems": True, "items": string}})}
    ]
