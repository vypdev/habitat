import json
import hashlib
import pathlib
import shutil
import tempfile
import unittest

import geometry


class GeometryTests(unittest.TestCase):
    def vector_pdfs(self):
        root = pathlib.Path(geometry.ROOT) / "fixtures" / "vector-source"
        return {floor["id"]: (root / f"{floor['id']}.pdf").read_bytes() for floor in geometry.ANNOTATIONS["floors"]}

    def test_pdf_vectors_reconstruct_metric_model_against_independent_truth(self):
        model = geometry.reconstruct_model(self.vector_pdfs())
        report = geometry.geometry_accuracy(model, geometry.GROUND_TRUTH)
        self.assertTrue(report["topology_match"])
        self.assertEqual(report["max_absolute_metric_error_m"], 0.0)
        self.assertEqual(len(model["rooms"]), 4)
        self.assertEqual(sum(len(wall["openings"]) for wall in model["walls"]), 5)
        self.assertEqual(model["stairs"][0]["steps"], 16)
        self.assertEqual(len(model["instances"]), 2)

    def test_modified_plan_is_reconstructed_and_compiled_against_separate_truth(self):
        changed_source = geometry.modified_plan_source(geometry.PLAN_SOURCE)
        pdfs = {floor["id"]: geometry.make_plan_pdf(changed_source, floor, floor["id"])
                for floor in changed_source["floors"]}
        model = geometry.reconstruct_model(pdfs)
        report = geometry.geometry_accuracy(model, geometry.MODIFIED_GROUND_TRUTH)
        self.assertTrue(report["topology_match"])
        self.assertEqual(report["max_absolute_metric_error_m"], 0.0)
        self.assertAlmostEqual(next(w["length_m"] for w in model["walls"] if w["id"] == "wall-ground-03"), 6.8)
        glb = geometry.compile_glb(model)
        repeated = geometry.compile_glb(model)
        self.assertEqual(glb, repeated)
        baseline_model = geometry.reconstruct_model(self.vector_pdfs())
        self.assertNotEqual(glb, geometry.compile_glb(baseline_model))
        report = geometry.validate_glb(glb, model)
        self.assertTrue(report["inverse_picking_round_trip"])
        self.assertTrue(report["room_topology_preserved"])
        self.assertTrue(report["wall_opening_gaps_preserved"])
        self.assertEqual(report["opening_node_count"], 5)
        self.assertEqual(report["glb_version"], 2)
        self.assertAlmostEqual(report["floor_vertical_separation_m"], 3.0)

    def test_glb_is_deterministic_valid_and_has_y_up_root(self):
        model = geometry.reconstruct_model(self.vector_pdfs())
        first = geometry.compile_glb(model)
        second = geometry.compile_glb(model)
        self.assertEqual(first, second)
        report = geometry.validate_glb(first, model)
        self.assertEqual(report["asset_instance_count"], 2)
        self.assertTrue(report["asset_mesh_shared"])
        self.assertEqual(report["asset_dimension_error_m"], 0.0)
        self.assertEqual(report["coordinate_transform"], "(x,y,z)->(x,z,-y)")
        self.assertEqual(report["floor_vertical_axis"], "glTF Y")
        self.assertAlmostEqual(report["floor_vertical_separation_m"], 3.0)
        self.assertTrue(report["inverse_picking_round_trip"])
        self.assertEqual(geometry.z_up_to_gltf_y_up((1, 2, 3)), (1, 3, -2))
        self.assertEqual(geometry.gltf_y_up_to_z_up((1, 3, -2)), (1, 2, 3))

    def test_glb_validator_rejects_lost_openings_and_room_topology(self):
        model = geometry.reconstruct_model(self.vector_pdfs())
        glb = geometry.compile_glb(model)
        missing_opening = json.loads(json.dumps(model))
        missing_opening["walls"][0]["openings"].clear()
        with self.assertRaisesRegex(ValueError, "opening nodes differ"):
            geometry.validate_glb(glb, missing_opening)

        changed_room = json.loads(json.dumps(model))
        changed_room["rooms"][0]["polygon_m"][1][0] -= 0.2
        with self.assertRaisesRegex(ValueError, "room-floor mesh does not preserve"):
            geometry.validate_glb(glb, changed_room)

    def test_bounded_compiler_rejects_concave_room_polygon(self):
        model = geometry.reconstruct_model(self.vector_pdfs())
        model["rooms"][0]["polygon_m"][2] = [1.0, 1.0]
        with self.assertRaisesRegex(ValueError, "requires a convex polygon"):
            geometry.compile_glb(model)

    def test_raster_calibration_and_result_artifacts(self):
        if shutil.which("sips") is None:
            self.skipTest("raster rendering requires macOS sips")
        with tempfile.TemporaryDirectory(prefix="habitat-f0-geometry-") as temp:
            result = geometry.run(temp)
            self.assertEqual(result["floor_count"], 2)
            self.assertTrue(result["glb"]["deterministic"])
            self.assertTrue(result["modified_glb"]["deterministic"])
            self.assertEqual(result["modified_glb"]["glb_version"], 2)
            self.assertLessEqual(result["raster_extraction"]["floor-ground"]["absolute_width_error_m"], 0.02)
            self.assertEqual(result["reconstruction"]["baseline_independent_ground_truth"]["max_absolute_metric_error_m"], 0.0)
            self.assertEqual(result["reconstruction"]["modified_plan_independent_ground_truth"]["max_absolute_metric_error_m"], 0.0)
            self.assertTrue((pathlib.Path(temp) / "synthetic-two-floor-home.glb").is_file())
            self.assertTrue((pathlib.Path(temp) / "synthetic-two-floor-home-modified.glb").is_file())
            loaded = json.loads((pathlib.Path(temp) / "geometry-results.json").read_text())
            self.assertEqual(loaded["glb"]["sha256"], result["glb"]["sha256"])
            for name, file_name in (("glb", "synthetic-two-floor-home.glb"),
                                    ("modified_glb", "synthetic-two-floor-home-modified.glb")):
                blob = (pathlib.Path(temp) / file_name).read_bytes()
                self.assertEqual(hashlib.sha256(blob).hexdigest(), loaded[name]["sha256"])


if __name__ == "__main__":
    unittest.main()
