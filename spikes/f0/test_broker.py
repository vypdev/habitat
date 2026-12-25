import json
import pathlib
import copy
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest

from broker import BrokerError, ScopedBroker, tool_schemas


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


if __name__ == "__main__":
    unittest.main()
