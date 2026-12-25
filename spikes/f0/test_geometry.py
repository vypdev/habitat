import json
import pathlib
import tempfile
import unittest

import geometry


class GeometryTests(unittest.TestCase):
    def test_synthetic_fixture_contains_required_topology_and_reuse(self):
        model = geometry.FIXTURE
        self.assertEqual(len(model["floors"]), 2)
        self.assertGreaterEqual(len(model["rooms"]), 4)
        self.assertGreaterEqual(sum(len(w["openings"]) for w in model["walls"]), 1)
        self.assertEqual(len(model["stairs"]), 1)
        self.assertEqual(len(model["instances"]), 2)
        self.assertEqual({i["asset_id"] for i in model["instances"]}, {model["assets"][0]["id"]})

    def test_vector_fixture_calibration(self):
        pdf = geometry.make_pdf(geometry.floor_pdf_lines("floor-ground"), "GROUND FLOOR")
        lines = geometry.extract_fixture_vectors(pdf)
        baselines = [geometry.math.dist((x1, y1), (x2, y2)) for x1, y1, x2, y2 in lines if y1 == 450 and y2 == 450]
        self.assertEqual(baselines, [700.0])
        self.assertEqual(baselines[0] / 7.0, 100.0)

    def test_glb_is_deterministic_and_structurally_valid(self):
        first = geometry.compile_glb(geometry.FIXTURE)
        second = geometry.compile_glb(geometry.FIXTURE)
        self.assertEqual(first, second)
        report = geometry.validate_glb(first, geometry.FIXTURE)
        self.assertEqual(report["asset_instance_count"], 2)
        self.assertTrue(report["asset_mesh_shared"])
        self.assertEqual(report["asset_dimension_error_m"], 0.0)

    def test_native_raster_round_trip_and_artifacts(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-geometry-") as temp:
            result = geometry.run(temp)
            self.assertEqual(result["floor_count"], 2)
            self.assertTrue(result["glb"]["deterministic"])
            self.assertEqual(result["raster_extraction"]["floor-ground"]["absolute_width_error_m"], 0.0)
            self.assertTrue((pathlib.Path(temp) / "synthetic-two-floor-home.glb").is_file())
            loaded = json.loads((pathlib.Path(temp) / "geometry-results.json").read_text())
            self.assertEqual(loaded["glb"]["sha256"], result["glb"]["sha256"])


if __name__ == "__main__":
    unittest.main()
