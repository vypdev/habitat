import unittest

from app_server_compose_one_broker_turn_probe import (
    is_scoped_wall_denial, model_floor_scope_limited, validation_floor_scope_limited,
)


class OneBrokerTurnProjectionTests(unittest.TestCase):
    def test_model_projection_check_accepts_only_the_granted_floor(self):
        scoped = {
            "structuredContent": {
                "version": 1,
                "model": {"floors": [{"id": "floor-ground"}], "rooms": [], "walls": []},
            },
        }
        leaked = {
            "structuredContent": {
                "version": 1,
                "model": {"floors": [{"id": "floor-ground"}, {"id": "floor-upper"}]},
            },
        }
        self.assertTrue(model_floor_scope_limited(scoped))
        self.assertFalse(model_floor_scope_limited(leaked))
        self.assertFalse(model_floor_scope_limited({"structuredContent": None}))

    def test_validation_check_rejects_out_of_scope_floor_or_finding(self):
        scoped = {
            "structuredContent": {
                "scope_floor_ids": ["floor-ground"], "valid": True, "publishable": False,
                "issues": [],
            },
        }
        leaked = {
            "structuredContent": {
                "scope_floor_ids": ["floor-ground"], "valid": False, "publishable": False,
                "issues": [{"object_id": "wall-upper-01"}],
            },
        }
        self.assertTrue(validation_floor_scope_limited(scoped))
        self.assertFalse(validation_floor_scope_limited(leaked))

    def test_wall_scope_check_requires_the_specific_denial_code(self):
        self.assertTrue(is_scoped_wall_denial({
            "isError": True, "structuredContent": {"error": "object_scope_denied"},
        }))
        self.assertFalse(is_scoped_wall_denial({
            "isError": True, "structuredContent": {"error": "source_scope_denied"},
        }))
        self.assertFalse(is_scoped_wall_denial({"isError": True, "structuredContent": None}))


if __name__ == "__main__":
    unittest.main()
