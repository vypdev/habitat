"""Measure the synthetic vector reconstruction and GLB compile on Linux."""
from __future__ import annotations

import hashlib
import json
import platform
import resource
import time

import geometry


def main() -> int:
    started = time.perf_counter()
    cpu_started = resource.getrusage(resource.RUSAGE_SELF)
    fixture_dir = geometry.ROOT / "fixtures" / "vector-source"
    vector_started = time.perf_counter()
    pdfs = {
        floor["id"]: (fixture_dir / f"{floor['id']}.pdf").read_bytes()
        for floor in geometry.ANNOTATIONS["floors"]
    }
    extracted = {floor_id: geometry.extract_tagged_vectors(pdf) for floor_id, pdf in pdfs.items()}
    vector_ms = (time.perf_counter() - vector_started) * 1000

    reconstruction_started = time.perf_counter()
    model = geometry.reconstruct_model(pdfs)
    accuracy = geometry.geometry_accuracy(model, geometry.GROUND_TRUTH)
    changed_source = geometry.modified_plan_source(geometry.PLAN_SOURCE)
    changed_pdfs = {
        floor["id"]: geometry.make_plan_pdf(changed_source, floor, "SYNTHETIC MODIFIED PLAN")
        for floor in changed_source["floors"]
    }
    changed_model = geometry.reconstruct_model(changed_pdfs)
    changed_accuracy = geometry.geometry_accuracy(changed_model, geometry.MODIFIED_GROUND_TRUTH)
    reconstruction_ms = (time.perf_counter() - reconstruction_started) * 1000

    compile_started = time.perf_counter()
    first = geometry.compile_glb(model)
    second = geometry.compile_glb(model)
    compile_ms = (time.perf_counter() - compile_started) * 1000
    modified_compile_started = time.perf_counter()
    modified_first = geometry.compile_glb(changed_model)
    modified_second = geometry.compile_glb(changed_model)
    modified_compile_ms = (time.perf_counter() - modified_compile_started) * 1000
    validation_started = time.perf_counter()
    validation = geometry.validate_glb(first, model)
    modified_validation = geometry.validate_glb(modified_first, changed_model)
    validation_ms = (time.perf_counter() - validation_started) * 1000
    cpu_finished = resource.getrusage(resource.RUSAGE_SELF)
    report = {
        "probe": "synthetic PDF vector reconstruction and GLB compilation on Linux ARM64",
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "input": "checked-in synthetic tagged vector PDFs and annotations",
        "compiled_model_source": "reconstructed model from PDF vectors",
        "vector_extraction_ms": round(vector_ms, 3),
        "reconstruction_and_independent_comparison_ms": round(reconstruction_ms, 3),
        "two_compiles_ms": round(compile_ms, 3),
        "modified_two_compiles_ms": round(modified_compile_ms, 3),
        "internal_validation_ms": round(validation_ms, 3),
        "total_ms": round((time.perf_counter() - started) * 1000, 3),
        "cpu_user_ms": round((cpu_finished.ru_utime - cpu_started.ru_utime) * 1000, 3),
        "cpu_system_ms": round((cpu_finished.ru_stime - cpu_started.ru_stime) * 1000, 3),
        "peak_rss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "pdf_count": len(pdfs),
        "tagged_segments_by_floor": {key: sum(map(len, value.values())) for key, value in extracted.items()},
        "baseline_ground_truth": accuracy,
        "modified_ground_truth": changed_accuracy,
        "glb_bytes": len(first),
        "glb_sha256": hashlib.sha256(first).hexdigest(),
        "deterministic": first == second,
        "validation": validation,
        "modified_glb_bytes": len(modified_first),
        "modified_glb_sha256": hashlib.sha256(modified_first).hexdigest(),
        "modified_deterministic": modified_first == modified_second,
        "modified_validation": modified_validation,
        "raster_rendered": False,
        "network_used": False,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if (accuracy["topology_match"] and changed_accuracy["topology_match"]
                 and first == second and modified_first == modified_second) else 1


if __name__ == "__main__":
    raise SystemExit(main())
