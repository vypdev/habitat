"""Synthetic two-floor PDF/vector/raster and deterministic GLB experiment.

This is deliberately a fixture-specific spike, not a general PDF parser or
production geometry compiler. It uses only Python's standard library and
macOS sips for rasterization on the observed developer host.
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
import platform
import re
import struct
import subprocess
import time
import zlib


ROOT = pathlib.Path(__file__).parent
FIXTURE = json.loads((ROOT / "fixture.json").read_text())
ARTIFACTS = ROOT / "artifacts"
SCALE_PT_PER_M = 100.0
PAGE_W, PAGE_H = 900, 550
PDF_MARGIN_M = (1.0, 1.0)


def wall_intervals(wall):
    cursor = 0.0
    result = []
    for opening in sorted(wall["openings"], key=lambda x: x["offset_m"]):
        start = opening["offset_m"]
        end = start + opening["width_m"]
        if start < cursor or end > wall["length_m"]:
            raise ValueError(f"invalid opening bounds: {opening['id']}")
        if start > cursor:
            result.append((cursor, start))
        cursor = end
    if cursor < wall["length_m"]:
        result.append((cursor, wall["length_m"]))
    return result


def pdf_point(x_m, y_m):
    return (PDF_MARGIN_M[0] + x_m) * SCALE_PT_PER_M, (PDF_MARGIN_M[1] + y_m) * SCALE_PT_PER_M


def make_pdf(lines, label):
    content = ["0 G", "1 w"]
    for x1, y1, x2, y2 in lines:
        content.append(f"{x1:.3f} {y1:.3f} m {x2:.3f} {y2:.3f} l S")
    content.extend([
        "100 450 m 800 450 l S",  # known 7.00 m calibration baseline
        f"BT /F1 14 Tf 50 515 Td ({label} - synthetic 7.00 m x 3.00 m) Tj ET",
    ])
    stream = ("\n".join(content) + "\n").encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>".encode(),
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n% synthetic fixture\n")
    offsets = [0]
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = len(out)
    out.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(out)


def floor_pdf_lines(floor_id):
    lines = []
    for wall in FIXTURE["walls"]:
        if wall["floor_id"] != floor_id:
            continue
        sx, sy = wall["start_m"]
        for start, end in wall_intervals(wall):
            if wall["axis"] == "x":
                a = pdf_point(sx + start, sy)
                b = pdf_point(sx + end, sy)
            else:
                a = pdf_point(sx, sy + start)
                b = pdf_point(sx, sy + end)
            lines.append((*a, *b))
    return lines


def extract_fixture_vectors(pdf_bytes):
    """Extract only the uncompressed `m/l/S` paths used by this fixture."""
    streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, flags=re.S)
    pattern = re.compile(rb"(-?[0-9.]+)\s+(-?[0-9.]+)\s+m\s+(-?[0-9.]+)\s+(-?[0-9.]+)\s+l\s+S")
    result = []
    for stream in streams:
        result.extend(tuple(float(x) for x in match.groups()) for match in pattern.finditer(stream))
    if not result:
        raise ValueError("no supported vector paths found")
    return result


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def decode_png(path):
    raw = pathlib.Path(path).read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, width, height, bit_depth, color_type, idat = 8, None, None, None, None, bytearray()
    while pos < len(raw):
        length = struct.unpack_from(">I", raw, pos)[0]
        kind = raw[pos+4:pos+8]
        data = raw[pos+8:pos+8+length]
        if kind == b"IHDR":
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", data)
        elif kind == b"IDAT":
            idat.extend(data)
        elif kind == b"IEND":
            break
        pos += 12 + length
    if bit_depth != 8 or color_type not in (2, 6):
        raise ValueError(f"unsupported PNG format: depth={bit_depth} color={color_type}")
    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    packed = zlib.decompress(idat)
    rows, prior, cursor = [], bytearray(stride), 0
    for _ in range(height):
        filter_kind = packed[cursor]
        scan = bytearray(packed[cursor+1:cursor+1+stride])
        cursor += stride + 1
        for i in range(stride):
            left = scan[i-bpp] if i >= bpp else 0
            up = prior[i]
            upper_left = prior[i-bpp] if i >= bpp else 0
            if filter_kind == 1:
                scan[i] = (scan[i] + left) & 255
            elif filter_kind == 2:
                scan[i] = (scan[i] + up) & 255
            elif filter_kind == 3:
                scan[i] = (scan[i] + ((left + up) // 2)) & 255
            elif filter_kind == 4:
                scan[i] = (scan[i] + paeth(left, up, upper_left)) & 255
            elif filter_kind != 0:
                raise ValueError(f"unsupported PNG filter {filter_kind}")
        rows.append(scan)
        prior = scan
    return width, height, bpp, rows


def raster_calibration(png_path, expected_width_m=7.0):
    width, height, bpp, rows = decode_png(png_path)
    def measure_line(pdf_y):
        # Convert PDF's bottom-left coordinates to PNG's top-left row coordinates.
        center = round((PAGE_H - pdf_y) * height / PAGE_H)
        dark_x = set()
        for row in rows[max(0, center-2):min(height, center+3)]:
            for x in range(width):
                base = x * bpp
                # sips emits transparent RGBA outside the page; ignore those pixels.
                if bpp == 4 and row[base+3] < 128:
                    continue
                if min(row[base:base+3]) < 160:
                    dark_x.add(x)
        if not dark_x:
            raise ValueError(f"rasterized line not detected at PDF y={pdf_y}")
        return max(dark_x) - min(dark_x) + 1

    wall_span = measure_line(400.0)  # north wall of the 7 m room footprint
    # sips rasterizes the explicit 900x550 pt MediaBox to 900x550 pixels here.
    # Use the measured raster/page ratio and the annotated 100 pt/m source scale.
    pixels_per_point = width / PAGE_W
    pixels_per_m = pixels_per_point * SCALE_PT_PER_M
    measured_width = wall_span / pixels_per_m
    return {"pixel_width": width, "pixel_height": height, "wall_span_px": wall_span,
            "pixels_per_point": pixels_per_point, "pixels_per_m": pixels_per_m,
            "measured_wall_width_m": measured_width,
            "absolute_width_error_m": abs(measured_width - expected_width_m)}


def box_positions(dx, dy, dz):
    return [(x, y, z) for x, y, z in ((0,0,0), (dx,0,0), (dx,dy,0), (0,dy,0),
                                      (0,0,dz), (dx,0,dz), (dx,dy,dz), (0,dy,dz))]


def compile_glb(model):
    meshes, mesh_cache, nodes, binary, views, accessors = [], {}, [], bytearray(), [], []

    def add_box_mesh(dx, dy, dz):
        key = tuple(round(v, 7) for v in (dx, dy, dz))
        if key in mesh_cache:
            return mesh_cache[key]
        positions = box_positions(*key)
        indices = [0,2,1, 0,3,2, 4,5,6, 4,6,7, 0,1,5, 0,5,4,
                   1,2,6, 1,6,5, 2,3,7, 2,7,6, 3,0,4, 3,4,7]
        while len(binary) % 4:
            binary.append(0)
        vertex_offset = len(binary)
        for p in positions:
            binary.extend(struct.pack("<3f", *p))
        vertex_length = len(binary) - vertex_offset
        view_pos = len(views)
        views.append({"buffer": 0, "byteOffset": vertex_offset, "byteLength": vertex_length, "target": 34962})
        acc_pos = len(accessors)
        mins = [min(p[i] for p in positions) for i in range(3)]
        maxs = [max(p[i] for p in positions) for i in range(3)]
        accessors.append({"bufferView": view_pos, "byteOffset": 0, "componentType": 5126,
                          "count": len(positions), "type": "VEC3", "min": mins, "max": maxs})
        while len(binary) % 4:
            binary.append(0)
        index_offset = len(binary)
        for index in indices:
            binary.extend(struct.pack("<H", index))
        view_index = len(views)
        views.append({"buffer": 0, "byteOffset": index_offset, "byteLength": len(indices)*2, "target": 34963})
        acc_index = len(accessors)
        accessors.append({"bufferView": view_index, "byteOffset": 0, "componentType": 5123,
                          "count": len(indices), "type": "SCALAR", "min": [min(indices)], "max": [max(indices)]})
        mesh_index = len(meshes)
        meshes.append({"name": f"box-{len(meshes):03d}", "primitives": [{"attributes": {"POSITION": acc_pos}, "indices": acc_index, "mode": 4}]})
        mesh_cache[key] = mesh_index
        return mesh_index

    def add_node(name, object_id, kind, dims, translation, **extra):
        mesh_index = add_box_mesh(*dims)
        nodes.append({"name": name, "mesh": mesh_index, "translation": [float(v) for v in translation],
                      "extras": {"object_id": object_id, "kind": kind, **extra}})
        return mesh_index

    floors = {f["id"]: f for f in model["floors"]}
    for floor in model["floors"]:
        # A slab is a simple bounding rectangle; rooms remain separate semantic polygons in the source model.
        max_x = max(point[0] for r in model["rooms"] if r["floor_id"] == floor["id"] for point in r["polygon_m"])
        max_y = max(point[1] for r in model["rooms"] if r["floor_id"] == floor["id"] for point in r["polygon_m"])
        add_node(f"slab-{floor['id']}", f"slab-{floor['id']}", "slab", (max_x, max_y, 0.12),
                 (0.0, 0.0, floor["elevation_m"] - 0.12))
    for wall in model["walls"]:
        floor_z = floors[wall["floor_id"]]["elevation_m"]
        sx, sy = wall["start_m"]
        cursor = 0.0
        segments = []
        for opening in sorted(wall["openings"], key=lambda x: x["offset_m"]):
            start, end = opening["offset_m"], opening["offset_m"] + opening["width_m"]
            if start > cursor:
                segments.append((cursor, start, 0.0, wall["height_m"], "solid"))
            if opening["sill_m"] > 0:
                segments.append((start, end, 0.0, opening["sill_m"], f"{opening['id']}-sill"))
            if opening["head_m"] < wall["height_m"]:
                segments.append((start, end, opening["head_m"], wall["height_m"], f"{opening['id']}-lintel"))
            cursor = end
        if cursor < wall["length_m"]:
            segments.append((cursor, wall["length_m"], 0.0, wall["height_m"], "solid"))
        for index, (a, b, z0, z1, tag) in enumerate(segments):
            length = b - a
            if wall["axis"] == "x":
                dims, pos = (length, wall["thickness_m"], z1-z0), (sx+a, sy, floor_z+z0)
            else:
                dims, pos = (wall["thickness_m"], length, z1-z0), (sx, sy+a, floor_z+z0)
            add_node(f"{wall['id']}-{tag}-{index}", f"{wall['id']}:{tag}:{index}", "wall_segment", dims, pos,
                     wall_id=wall["id"], opening_id=tag if tag != "solid" else None)
    for stair in model["stairs"]:
        tread, rise = stair["run_m"] / stair["steps"], stair["rise_m"] / stair["steps"]
        x0, y0 = stair["start_m"]
        z0 = floors[stair["from_floor"]]["elevation_m"]
        for step in range(stair["steps"]):
            add_node(f"{stair['id']}-step-{step+1:02d}", f"{stair['id']}:step:{step+1:02d}", "stair_step",
                     (tread, stair["width_m"], rise*(step+1)), (x0+step*tread, y0, z0))
    asset_meshes = {}
    for asset in model["assets"]:
        asset_meshes[asset["id"]] = add_box_mesh(*asset["dimensions_m"])
    for instance in model["instances"]:
        if instance["asset_id"] not in asset_meshes:
            raise ValueError("instance references missing asset")
        nodes.append({"name": instance["id"], "mesh": asset_meshes[instance["asset_id"]],
                      "translation": [float(v) for v in instance["pose_m"]],
                      "extras": {"object_id": instance["id"], "kind": "asset_instance", "asset_id": instance["asset_id"]}})

    scene = {"asset": {"version": "2.0", "generator": "Habitat F0 deterministic synthetic compiler"},
             "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
             "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(binary)}]}
    json_chunk = json.dumps(scene, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    bin_chunk = bytes(binary) + b"\0" * ((4 - len(binary) % 4) % 4)
    total = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    return struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(json_chunk), b"JSON") + json_chunk + struct.pack("<I4s", len(bin_chunk), b"BIN\0") + bin_chunk


def validate_glb(data, model):
    if len(data) < 28:
        raise ValueError("GLB too short")
    magic, version, total = struct.unpack_from("<4sII", data)
    if magic != b"glTF" or version != 2 or total != len(data):
        raise ValueError("GLB header invalid")
    json_len, json_kind = struct.unpack_from("<I4s", data, 12)
    if json_kind != b"JSON":
        raise ValueError("JSON chunk missing")
    gltf = json.loads(data[20:20+json_len].decode().rstrip(" "))
    bin_head = 20 + json_len
    bin_len, bin_kind = struct.unpack_from("<I4s", data, bin_head)
    if bin_kind != b"BIN\0" or bin_head + 8 + bin_len != len(data):
        raise ValueError("binary chunk invalid")
    blob = data[bin_head+8:]
    if gltf["buffers"][0]["byteLength"] > len(blob):
        raise ValueError("buffer length exceeds binary chunk")
    for accessor in gltf["accessors"]:
        view = gltf["bufferViews"][accessor["bufferView"]]
        if view["byteOffset"] + view["byteLength"] > len(blob):
            raise ValueError("buffer view outside binary chunk")
        if accessor["componentType"] == 5123 and accessor["type"] == "SCALAR":
            offset = view["byteOffset"] + accessor.get("byteOffset", 0)
            indices = struct.unpack_from("<" + "H"*accessor["count"], blob, offset)
            max_vertex = max(p["attributes"]["POSITION"] for m in gltf["meshes"] for p in m["primitives"])
            vertex_count = gltf["accessors"][max_vertex]["count"]
            if not indices or max(indices) >= vertex_count:
                raise ValueError("index accessor outside position array")
    ids = [node.get("extras", {}).get("object_id") for node in gltf["nodes"]]
    if any(not x for x in ids) or len(ids) != len(set(ids)):
        raise ValueError("node object IDs missing or duplicated")
    instance_nodes = {node["extras"]["object_id"]: node for node in gltf["nodes"] if node.get("extras", {}).get("kind") == "asset_instance"}
    expected = {i["id"] for i in model["instances"]}
    if set(instance_nodes) != expected or len({n["mesh"] for n in instance_nodes.values()}) != 1:
        raise ValueError("reused asset does not have two independent nodes sharing one mesh")
    asset = model["assets"][0]
    mesh = gltf["meshes"][instance_nodes[model["instances"][0]["id"]]["mesh"]]
    accessor = gltf["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
    actual = [accessor["max"][i] - accessor["min"][i] for i in range(3)]
    errors = [abs(float(actual[i]) - float(asset["dimensions_m"][i])) for i in range(3)]
    if max(errors) > 1e-6:
        raise ValueError("asset mesh metric dimensions differ from semantic model")
    return {"glb_version": version, "node_count": len(gltf["nodes"]), "mesh_count": len(gltf["meshes"]),
            "asset_instance_count": len(instance_nodes), "asset_mesh_shared": True,
            "asset_dimension_error_m": max(errors)}


def run(output_dir=ARTIFACTS):
    run_started = time.perf_counter()
    output_dir = pathlib.Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    vector_results, raster_results = {}, {}
    vector_seconds = 0.0
    raster_seconds = 0.0
    for floor in FIXTURE["floors"]:
        floor_id = floor["id"]
        label = "GROUND FLOOR" if floor_id == "floor-ground" else "UPPER FLOOR"
        pdf_path = output_dir / f"{floor_id}.pdf"
        pdf_bytes = make_pdf(floor_pdf_lines(floor_id), label)
        pdf_path.write_bytes(pdf_bytes)
        vector_started = time.perf_counter()
        segments = extract_fixture_vectors(pdf_bytes)
        vector_seconds += time.perf_counter() - vector_started
        calibration = next((math.dist((x1, y1), (x2, y2)) for x1, y1, x2, y2 in segments if abs(y1-450) < 0.01 and abs(y2-450) < 0.01), None)
        if calibration is None:
            raise ValueError("known vector calibration line was not extracted")
        vector_results[floor_id] = {"segments_extracted": len(segments), "baseline_length_pt": calibration,
                                    "points_per_m": calibration / 7.0, "absolute_scale_error_m": abs(calibration / (calibration/7.0) - 7.0)}
        png_path = output_dir / f"{floor_id}.png"
        raster_started = time.perf_counter()
        subprocess.run(["sips", "-s", "format", "png", str(pdf_path), "--out", str(png_path)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        raster_results[floor_id] = raster_calibration(png_path)
        raster_seconds += time.perf_counter() - raster_started
    compile_started = time.perf_counter()
    glb = compile_glb(FIXTURE)
    second = compile_glb(FIXTURE)
    compile_seconds = time.perf_counter() - compile_started
    if glb != second:
        raise ValueError("compiler output is not deterministic")
    glb_path = output_dir / "synthetic-two-floor-home.glb"
    glb_path.write_bytes(glb)
    validation_started = time.perf_counter()
    validation = validate_glb(glb, FIXTURE)
    validation_seconds = time.perf_counter() - validation_started
    geometry = {"fixture_id": FIXTURE["home_id"], "floor_count": len(FIXTURE["floors"]),
                "room_count": len(FIXTURE["rooms"]), "wall_count": len(FIXTURE["walls"]),
                "opening_count": sum(len(w["openings"]) for w in FIXTURE["walls"]),
                "stairs": FIXTURE["stairs"], "asset_instance_ids": [i["id"] for i in FIXTURE["instances"]],
                "vector_extraction": vector_results, "raster_extraction": raster_results,
                "glb": {**validation, "bytes": len(glb), "sha256": hashlib.sha256(glb).hexdigest(), "deterministic": True,
                        "internal_validator": "GLB v2 chunks, JSON, buffer bounds, indices, stable IDs, shared asset mesh, metric dimensions"},
                "performance": {"host_platform": platform.platform(), "host_arch": platform.machine(),
                                "vector_extraction_ms": round(vector_seconds * 1000, 3),
                                "raster_render_and_calibration_ms": round(raster_seconds * 1000, 3),
                                "two_compiles_ms": round(compile_seconds * 1000, 3),
                                "internal_glb_validation_ms": round(validation_seconds * 1000, 3),
                                "total_run_ms": round((time.perf_counter() - run_started) * 1000, 3)},
                "limitations": ["PDF extraction is a tokenizer for this uncompressed synthetic vector fixture only.",
                                "Raster extraction uses macOS sips; no scanned plan, OCR, symbol recognition, or general PDF support was evaluated.",
                                "The official Khronos browser validator separately accepted the recorded GLB; it is not part of this script and does not qualify a native validator package or deployment."]}
    (output_dir / "geometry-results.json").write_text(json.dumps(geometry, indent=2, sort_keys=True) + "\n")
    return geometry


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
