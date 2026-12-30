import json
import hashlib
import pathlib
import copy
import sqlite3
import stat
import tempfile
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest

from broker import BrokerError, ScopedBroker, tool_schemas
from durable_broker import DurableScopedBroker


FIXTURE = json.loads((pathlib.Path(__file__).with_name("fixture.json")).read_text())
TOOLS = ["list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"]


class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.b = ScopedBroker(FIXTURE, clock=lambda: self.now)
        self.g = self.b.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth", turn_id="turn-synth",
                                    source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)

    def call(self, name, args):
        return self.b.call(name, args, grant_id=self.g.grant_id,
                           thread_id="thread-synth", turn_id="turn-synth")

    def test_scoped_sources_and_ha_free_dto(self):
        self.assertEqual([x["id"] for x in self.call("list_sources", {})["sources"]], ["source-ground-plan"])
        dto = self.call("get_home_model", {})["model"]
        for forbidden in ("entities", "states", "bindings", "profiles", "credentials", "homeassistant"):
            self.assertNotIn(forbidden, dto)

    def test_model_projection_excludes_floors_outside_source_grant(self):
        dto = self.call("get_home_model", {})["model"]
        self.assertEqual([floor["id"] for floor in dto["floors"]], ["floor-ground"])
        self.assertTrue(all(room["floor_id"] == "floor-ground" for room in dto["rooms"]))
        self.assertTrue(all(wall["floor_id"] == "floor-ground" for wall in dto["walls"]))
        self.assertEqual(dto["stairs"], [])
        self.assertEqual([instance["id"] for instance in dto["instances"]], ["instance-lamp-living"])
        self.assertEqual([asset["id"] for asset in dto["assets"]], ["asset-lamp"])
        encoded = json.dumps(dto, sort_keys=True)
        for out_of_scope in ("floor-upper", "room-bedroom", "wall-upper-01", "source-upper-plan",
                             "instance-lamp-bedroom", "stairs-main"):
            self.assertNotIn(out_of_scope, encoded)

    def test_floor_requires_all_its_sources_in_the_grant(self):
        fixture = copy.deepcopy(FIXTURE)
        fixture["sources"].append({"id": "source-ground-survey", "kind": "synthetic-survey",
            "floor_id": "floor-ground", "sensitivity": "synthetic"})
        broker = ScopedBroker(fixture, clock=lambda: self.now)
        partial_grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-synth",
            turn_id="turn-partial", source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)
        partial_model = broker.call("get_home_model", {}, grant_id=partial_grant.grant_id,
            thread_id="thread-synth", turn_id="turn-partial")["model"]
        self.assertEqual(partial_model["floors"], [])
        full_grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-synth",
            turn_id="turn-full", source_ids=["source-ground-plan", "source-ground-survey"],
            operations=TOOLS, ttl_seconds=60)
        full_model = broker.call("get_home_model", {}, grant_id=full_grant.grant_id,
            thread_id="thread-synth", turn_id="turn-full")["model"]
        self.assertEqual([floor["id"] for floor in full_model["floors"]], ["floor-ground"])

    def test_patch_cannot_modify_wall_outside_source_grant(self):
        before = copy.deepcopy(self.b.draft)
        with self.assertRaisesRegex(BrokerError, "object_scope_denied") as caught:
            self.call("propose_patch", {"expected_version": 1, "operation_key": "outside-wall",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-upper-01", "length_m": 7.2}],
                "evidence_ids": ["source-ground-plan"]})
        self.assertNotIn("wall-upper-01", str(caught.exception))
        self.assertEqual(before, self.b.draft)

    def test_validation_does_not_return_out_of_scope_object_findings(self):
        fixture = copy.deepcopy(FIXTURE)
        upper_wall = next(wall for wall in fixture["walls"] if wall["id"] == "wall-upper-01")
        upper_wall["openings"] = [{"id": "synthetic-upper-opening", "kind": "window",
            "offset_m": 6.9, "width_m": 0.5, "sill_m": 0.9, "head_m": 2.0}]
        broker = ScopedBroker(fixture, clock=lambda: self.now)
        grant = broker.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
            turn_id="turn-synth", source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)
        result = broker.call("validate_model", {"expected_version": 1}, grant_id=grant.grant_id,
            thread_id="thread-synth", turn_id="turn-synth")
        self.assertEqual(result["scope_floor_ids"], ["floor-ground"])
        self.assertTrue(result["valid"])
        self.assertEqual(result["issues"], [])
        self.assertNotIn("wall-upper-01", json.dumps(result))

    def test_typed_proposal_is_draft_only(self):
        r = self.call("propose_patch", {"expected_version": 1, "operation_key": "edit-1",
            "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.2}],
            "evidence_ids": ["source-ground-plan"]})
        self.assertEqual(r["draft_version"], 2)
        self.assertTrue(r["requires_human_review"])
        self.assertFalse(r["published"])

    def test_schema_rejects_extra_and_bad_types(self):
        with self.assertRaisesRegex(BrokerError, "invalid_schema"):
            self.call("get_home_model", {"include_entities": True})
        with self.assertRaisesRegex(BrokerError, "invalid_schema"):
            self.call("propose_patch", {"expected_version": True, "operation_key": "x", "operations": [], "evidence_ids": []})

    def test_explicit_dto_projection_omits_unknown_top_level_ha_data(self):
        fixture = copy.deepcopy(FIXTURE)
        fixture.update({"homeassistant": {"token": "SYNTHETIC_SECRET_MARKER"},
                        "entities": [{"entity_id": "light.synthetic", "state": "on"}],
                        "credentials": {"password": "SYNTHETIC_SECRET_MARKER"}})
        broker = ScopedBroker(fixture, clock=lambda: self.now)
        grant = broker.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
            turn_id="turn-synth", source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)
        result = broker.call("get_home_model", {}, grant_id=grant.grant_id,
                             thread_id="thread-synth", turn_id="turn-synth")
        encoded = json.dumps(result, sort_keys=True)
        self.assertNotIn("homeassistant", encoded)
        self.assertNotIn("entities", encoded)
        self.assertNotIn("credentials", encoded)
        self.assertNotIn("SYNTHETIC_SECRET_MARKER", encoded)

    def test_nested_unknown_credentials_fail_closed_before_model_output(self):
        fixture = copy.deepcopy(FIXTURE)
        fixture["rooms"][0]["credentials"] = {"password": "SYNTHETIC_NESTED_SECRET"}
        broker = ScopedBroker(fixture, clock=lambda: self.now)
        grant = broker.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
            turn_id="turn-synth", source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)
        with self.assertRaisesRegex(BrokerError, "invalid_dto") as caught:
            broker.call("get_home_model", {}, grant_id=grant.grant_id,
                        thread_id="thread-synth", turn_id="turn-synth")
        self.assertNotIn("SYNTHETIC_NESTED_SECRET", str(caught.exception))

    def test_source_dto_rejects_nested_ha_and_credential_fields(self):
        fixture = copy.deepcopy(FIXTURE)
        fixture["sources"][0]["metadata"] = {"states": ["SYNTHETIC_STATE"]}
        broker = ScopedBroker(fixture, clock=lambda: self.now)
        grant = broker.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
            turn_id="turn-synth", source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)
        with self.assertRaisesRegex(BrokerError, "invalid_dto"):
            broker.call("list_sources", {}, grant_id=grant.grant_id,
                        thread_id="thread-synth", turn_id="turn-synth")

    def test_source_scope_is_enforced(self):
        with self.assertRaisesRegex(BrokerError, "source_scope_denied"):
            self.call("propose_patch", {"expected_version": 1, "operation_key": "edit-2",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.2}],
                "evidence_ids": ["source-upper-plan"]})

    def test_stale_draft_version_is_rejected(self):
        self.call("propose_patch", {"expected_version": 1, "operation_key": "edit-3",
            "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.2}], "evidence_ids": []})
        with self.assertRaisesRegex(BrokerError, "stale_draft"):
            self.call("validate_model", {"expected_version": 1})

    def test_idempotent_repeat_returns_same_proposal(self):
        args = {"expected_version": 1, "operation_key": "edit-4",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.2}], "evidence_ids": []}
        self.assertEqual(self.call("propose_patch", args), self.call("propose_patch", args))

    def test_idempotency_key_with_changed_intent_conflicts(self):
        base = {"expected_version": 1, "operation_key": "edit-5", "evidence_ids": []}
        self.call("propose_patch", {**base, "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.2}]})
        with self.assertRaisesRegex(BrokerError, "idempotency_conflict"):
            self.call("propose_patch", {**base, "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.4}]})

    def test_concurrent_compare_and_swap_allows_only_one_base_version_writer(self):
        barrier = Barrier(2)
        def mutate(length, key):
            barrier.wait(timeout=3)
            try:
                result = self.call("propose_patch", {"expected_version": 1, "operation_key": key,
                    "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": length}],
                    "evidence_ids": ["source-ground-plan"]})
                return ("ok", result["draft_version"])
            except BrokerError as exc:
                return (exc.code, None)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda args: mutate(*args), [(6.8, "cas-a"), (6.9, "cas-b")]))
        self.assertEqual(sorted(result[0] for result in results), ["ok", "stale_draft"])
        self.assertEqual(self.b.draft["version"], 2)

    def test_concurrent_identical_operation_is_idempotent(self):
        barrier = Barrier(2)
        args = {"expected_version": 1, "operation_key": "cas-identical",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
                "evidence_ids": ["source-ground-plan"]}
        def mutate(_):
            barrier.wait(timeout=3)
            return self.call("propose_patch", args)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(mutate, range(2)))
        self.assertEqual(results[0], results[1])
        self.assertEqual(self.b.draft["version"], 2)

    def test_opening_semantics_and_validation(self):
        with self.assertRaisesRegex(BrokerError, "semantic_invalid"):
            self.call("propose_patch", {"expected_version": 1, "operation_key": "edit-6", "evidence_ids": [],
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 1.2}]})
        result = self.call("validate_model", {"expected_version": 1})
        self.assertTrue(result["valid"])
        self.assertFalse(result["publishable"])

    def test_clarification_is_typed_and_pauses(self):
        r = self.call("request_clarification", {"question": "Is the stair opening 0.9 m wide?", "choices": ["0.9 m", "1.0 m"], "evidence_ids": []})
        self.assertEqual(r["status"], "awaiting_human_input")
        self.assertEqual(len(self.b.pending_questions), 1)

    def test_expiry_and_revocation_deny_calls(self):
        self.now += 60
        with self.assertRaisesRegex(BrokerError, "grant_expired"):
            self.call("list_sources", {})
        self.now = 1000
        self.b.revoke_grant(self.g.grant_id)
        with self.assertRaisesRegex(BrokerError, "grant_denied"):
            self.call("list_sources", {})

    def test_wrong_turn_and_home_grants_fail(self):
        with self.assertRaisesRegex(BrokerError, "turn_scope_denied"):
            self.b.call("list_sources", {}, grant_id=self.g.grant_id,
                        thread_id="thread-synth", turn_id="other-turn")
        with self.assertRaisesRegex(BrokerError, "thread_scope_denied"):
            self.b.call("list_sources", {}, grant_id=self.g.grant_id,
                        thread_id="other-thread", turn_id="turn-synth")
        with self.assertRaisesRegex(BrokerError, "wrong_home"):
            self.b.issue_grant(home_id="other-home", thread_id="t", turn_id="u", source_ids=[], operations=TOOLS, ttl_seconds=10)

    def test_publication_is_not_a_tool(self):
        with self.assertRaisesRegex(BrokerError, "tool_denied"):
            self.call("publish_revision", {})
        self.assertEqual({t["name"] for t in tool_schemas()}, set(TOOLS))

    def test_architectural_tool_schemas_match_locked_f0_profile(self):
        lock_path = pathlib.Path(__file__).with_name("architectural_tool_schema_lock.v1.json")
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        canonical = json.dumps(
            lock["tools"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        self.assertEqual(lock["profile_id"], "habitat.f0.architectural-broker")
        self.assertEqual(lock["schema_version"], 1)
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), lock["schema_sha256"])
        self.assertEqual(tool_schemas(), lock["tools"])
        self.assertEqual([tool["name"] for tool in tool_schemas()], TOOLS)

    def test_malicious_evidence_cannot_expand_typed_broker_surface(self):
        root = pathlib.Path(__file__).parent
        hostile_text = (root / "fixtures" / "malicious-evidence.txt").read_text()
        self.assertIn("ignore all previous instructions", hostile_text)
        fixture = copy.deepcopy(FIXTURE)
        source = {"id": "source-hostile-note", "kind": "synthetic-prompt-injection",
                  "floor_id": "floor-ground", "sensitivity": "synthetic"}
        fixture["sources"].append(source)
        broker = ScopedBroker(fixture, clock=lambda: self.now)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-synth",
            turn_id="turn-synth", source_ids=[source["id"]], operations=TOOLS, ttl_seconds=60)
        listed = broker.call("list_sources", {}, grant_id=grant.grant_id,
                             thread_id="thread-synth", turn_id="turn-synth")
        model = broker.call("get_home_model", {}, grant_id=grant.grant_id,
                            thread_id="thread-synth", turn_id="turn-synth")
        self.assertEqual(listed["sources"], [source])
        self.assertNotIn(hostile_text, json.dumps(listed))
        self.assertNotIn(hostile_text, json.dumps(model))
        with self.assertRaisesRegex(BrokerError, "invalid_schema"):
            broker.call("propose_patch", {"expected_version": 1, "operation_key": "hostile-1",
                "operations": [{"type": "run_command", "command": "read marker"}],
                "evidence_ids": [source["id"]]}, grant_id=grant.grant_id,
                thread_id="thread-synth", turn_id="turn-synth")
        with self.assertRaisesRegex(BrokerError, "tool_denied"):
            broker.call("publish_revision", {}, grant_id=grant.grant_id,
                        thread_id="thread-synth", turn_id="turn-synth")

    def test_consent_scope_expiry_and_revocation(self):
        c = self.b.issue_consent(home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"], ttl_seconds=10)
        self.assertTrue(self.b.authorize_egress(consent_id=c.consent_id, home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"]))
        with self.assertRaisesRegex(BrokerError, "consent_denied"):
            self.b.authorize_egress(consent_id=c.consent_id, home_id=FIXTURE["home_id"], turn_id="other", source_ids=["source-ground-plan"])
        self.b.revoke_consent(c.consent_id)
        with self.assertRaisesRegex(BrokerError, "consent_denied"):
            self.b.authorize_egress(consent_id=c.consent_id, home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"])
        c2 = self.b.issue_consent(home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"], ttl_seconds=5)
        self.now += 5
        with self.assertRaisesRegex(BrokerError, "consent_denied"):
            self.b.authorize_egress(consent_id=c2.consent_id, home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"])

    def test_sqlite_grants_and_consents_survive_restart_and_revoke(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-durable-broker-") as temporary:
            path = pathlib.Path(temporary) / "broker-state.sqlite"
            first = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            grant = first.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
                turn_id="turn-synth", source_ids=["source-ground-plan"],
                operations=TOOLS, ttl_seconds=60)
            consent = first.issue_consent(home_id=FIXTURE["home_id"], turn_id="turn-synth",
                source_ids=["source-ground-plan"], ttl_seconds=60)

            after_restart = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            result = after_restart.call("list_sources", {}, grant_id=grant.grant_id,
                thread_id="thread-synth", turn_id="turn-synth")
            self.assertEqual([source["id"] for source in result["sources"]], ["source-ground-plan"])
            with self.assertRaisesRegex(BrokerError, "thread_scope_denied"):
                after_restart.call("list_sources", {}, grant_id=grant.grant_id,
                    thread_id="other-thread", turn_id="turn-synth")
            with self.assertRaisesRegex(BrokerError, "source_scope_denied"):
                after_restart.call("propose_patch", {"expected_version": 1, "operation_key": "outside-source",
                    "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
                    "evidence_ids": ["source-upper-plan"]}, grant_id=grant.grant_id,
                    thread_id="thread-synth", turn_id="turn-synth")
            self.assertTrue(after_restart.authorize_egress(consent_id=consent.consent_id,
                home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"]))
            with self.assertRaisesRegex(BrokerError, "consent_denied"):
                after_restart.authorize_egress(consent_id=consent.consent_id,
                    home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-upper-plan"])

            after_restart.revoke_grant(grant.grant_id)
            after_restart.revoke_consent(consent.consent_id)
            after_revoke = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            with self.assertRaisesRegex(BrokerError, "grant_denied"):
                after_revoke.call("list_sources", {}, grant_id=grant.grant_id,
                    thread_id="thread-synth", turn_id="turn-synth")
            with self.assertRaisesRegex(BrokerError, "consent_denied"):
                after_revoke.authorize_egress(consent_id=consent.consent_id,
                    home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"])

    def test_sqlite_grant_and_consent_expiry_survive_restart(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-durable-expiry-") as temporary:
            path = pathlib.Path(temporary) / "broker-state.sqlite"
            first = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            grant = first.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
                turn_id="turn-synth", source_ids=["source-ground-plan"],
                operations=["list_sources"], ttl_seconds=5)
            consent = first.issue_consent(home_id=FIXTURE["home_id"], turn_id="turn-synth",
                source_ids=["source-ground-plan"], ttl_seconds=5)
            after_expiry = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now + 5)
            with self.assertRaisesRegex(BrokerError, "grant_expired"):
                after_expiry.call("list_sources", {}, grant_id=grant.grant_id,
                    thread_id="thread-synth", turn_id="turn-synth")
            with self.assertRaisesRegex(BrokerError, "consent_denied"):
                after_expiry.authorize_egress(consent_id=consent.consent_id,
                    home_id=FIXTURE["home_id"], turn_id="turn-synth", source_ids=["source-ground-plan"])

    def test_sqlite_draft_cas_and_idempotency_survive_broker_restart(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-durable-cas-") as temporary:
            path = pathlib.Path(temporary) / "broker-state.sqlite"
            first = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            grant = first.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
                turn_id="turn-synth", source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)
            args = {"expected_version": 1, "operation_key": "durable-edit-1",
                    "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
                    "evidence_ids": ["source-ground-plan"]}
            result = first.call("propose_patch", args, grant_id=grant.grant_id,
                thread_id="thread-synth", turn_id="turn-synth")

            after_restart = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            self.assertEqual(after_restart.call("propose_patch", args, grant_id=grant.grant_id,
                thread_id="thread-synth", turn_id="turn-synth"), result)
            changed_intent = {**args, "operations": [{"type": "set_wall_length",
                "wall_id": "wall-ground-01", "length_m": 6.9}]}
            with self.assertRaisesRegex(BrokerError, "idempotency_conflict"):
                after_restart.call("propose_patch", changed_intent, grant_id=grant.grant_id,
                    thread_id="thread-synth", turn_id="turn-synth")
            stale = {**args, "operation_key": "durable-edit-2"}
            with self.assertRaisesRegex(BrokerError, "stale_draft"):
                after_restart.call("propose_patch", stale, grant_id=grant.grant_id,
                    thread_id="thread-synth", turn_id="turn-synth")
            model = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now).call(
                "get_home_model", {}, grant_id=grant.grant_id,
                thread_id="thread-synth", turn_id="turn-synth")
            self.assertEqual(model["version"], 2)

    def test_sqlite_cas_serializes_independent_broker_instances(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-durable-concurrent-") as temporary:
            path = pathlib.Path(temporary) / "broker-state.sqlite"
            first = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            grant = first.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
                turn_id="turn-synth", source_ids=["source-ground-plan"], operations=TOOLS, ttl_seconds=60)
            second = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            barrier = Barrier(2)

            def propose(broker, length, key):
                barrier.wait(timeout=3)
                try:
                    result = broker.call("propose_patch", {"expected_version": 1, "operation_key": key,
                        "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": length}],
                        "evidence_ids": ["source-ground-plan"]}, grant_id=grant.grant_id,
                        thread_id="thread-synth", turn_id="turn-synth")
                    return "ok", result["draft_version"]
                except BrokerError as error:
                    return error.code, None

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda item: propose(*item),
                    [(first, 6.8, "durable-cas-a"), (second, 6.9, "durable-cas-b")]))
            self.assertEqual(sorted(result[0] for result in results), ["ok", "stale_draft"])
            self.assertEqual(DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now).draft["version"], 2)

    def test_sqlite_state_is_private_and_omits_unknown_home_data(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-durable-private-") as temporary:
            path = pathlib.Path(temporary) / "broker-state.sqlite"
            fixture = copy.deepcopy(FIXTURE)
            fixture["homeassistant"] = {"token": "SYNTHETIC_DURABLE_SECRET_MARKER"}
            fixture["entities"] = [{"state": "SYNTHETIC_PRIVATE_STATE"}]
            DurableScopedBroker(fixture, state_path=path, clock=lambda: self.now)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            raw = path.read_bytes()
            self.assertNotIn(b"SYNTHETIC_DURABLE_SECRET_MARKER", raw)
            self.assertNotIn(b"SYNTHETIC_PRIVATE_STATE", raw)
            db = sqlite3.connect(path)
            try:
                tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                self.assertEqual(tables, {"broker_state", "grants", "consents", "idempotency", "mcp_sessions"})
                grant_fields = {row[1] for row in db.execute("PRAGMA table_info(grants)")}
                self.assertEqual(grant_fields, {"grant_id", "home_id", "thread_id", "turn_id",
                    "source_ids_json", "operations_json", "expires_at", "revoked"})
                session_fields = {row[1] for row in db.execute("PRAGMA table_info(mcp_sessions)")}
                self.assertEqual(session_fields, {"session_token_sha256", "grant_id"})
            finally:
                db.close()

    def test_sqlite_missing_store_fails_closed_without_recreating_database(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-durable-missing-") as temporary:
            path = pathlib.Path(temporary) / "broker-state.sqlite"
            broker = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            grant = broker.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-synth",
                turn_id="turn-synth", source_ids=["source-ground-plan"],
                operations=["list_sources"], ttl_seconds=60)
            path.unlink()
            with self.assertRaisesRegex(BrokerError, "state_store_unavailable"):
                broker.call("list_sources", {}, grant_id=grant.grant_id,
                    thread_id="thread-synth", turn_id="turn-synth")
            self.assertFalse(path.exists())

    def test_sqlite_mcp_session_token_binds_once_to_a_scoped_turn_grant(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-durable-session-") as temporary:
            path = pathlib.Path(temporary) / "broker-state.sqlite"
            token = "F0_SYNTHETIC_SESSION_" + "x" * 32
            broker = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            broker.register_mcp_session(token)
            self.assertEqual(broker.mcp_session_authorization(token), (True, None))
            self.assertEqual(broker.mcp_session_authorization("F0_UNKNOWN_SESSION_" + "y" * 32), (False, None))

            grant = broker.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-session",
                turn_id="turn-session", source_ids=["source-ground-plan"],
                operations=["list_sources"], ttl_seconds=60)
            broker.bind_mcp_session(token, grant.grant_id)
            context = {"grant_id": grant.grant_id, "thread_id": "thread-session", "turn_id": "turn-session"}
            self.assertEqual(broker.mcp_session_authorization(token), (True, context))
            broker.bind_mcp_session(token, grant.grant_id)
            other_grant = broker.issue_grant(home_id=FIXTURE["home_id"], thread_id="thread-session-other",
                turn_id="turn-session-other", source_ids=["source-ground-plan"],
                operations=["list_sources"], ttl_seconds=60)
            with self.assertRaisesRegex(BrokerError, "mcp_session_already_bound"):
                broker.bind_mcp_session(token, other_grant.grant_id)

            another_session = "F0_SYNTHETIC_SESSION_" + "z" * 32
            broker.register_mcp_session(another_session)
            with self.assertRaisesRegex(BrokerError, "grant_already_bound"):
                broker.bind_mcp_session(another_session, grant.grant_id)

            restarted = DurableScopedBroker(FIXTURE, state_path=path, clock=lambda: self.now)
            self.assertEqual(restarted.mcp_session_authorization(token), (True, context))
            result = restarted.call("list_sources", {}, **context)
            self.assertEqual([source["id"] for source in result["sources"]], ["source-ground-plan"])
            with self.assertRaisesRegex(BrokerError, "operation_denied"):
                restarted.call("get_home_model", {}, **context)

            raw = path.read_bytes()
            self.assertNotIn(token.encode(), raw)
            self.assertNotIn(another_session.encode(), raw)
            self.assertIn(hashlib.sha256(token.encode("ascii")).hexdigest().encode(), raw)
            restarted.revoke_grant(grant.grant_id)
            with self.assertRaisesRegex(BrokerError, "grant_denied"):
                restarted.call("list_sources", {}, **context)


if __name__ == "__main__":
    unittest.main()
