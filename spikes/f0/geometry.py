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
ANNOTATIONS = json.loads((ROOT / "geometry-annotations.json").read_text())
PLAN_SOURCE = json.loads((ROOT / "geometry-plan-source.json").read_text())
GROUND_TRUTH = json.loads((ROOT / "fixtures/geometry-ground-truth.json").read_text())
MODIFIED_GROUND_TRUTH = json.loads((ROOT / "fixtures/geometry-ground-truth-modified.json").read_text())
ARTIFACTS = ROOT / "artifacts"
SCALE_PT_PER_M = 100.0
PAGE_W, PAGE_H = 900, 550


def make_plan_pdf(plan_source, floor, label):
    """Render the synthetic vector plan source into a tagged, uncompressed PDF."""
    content = ["0 G", "1 w"]
    kinds = (("Room", "rooms"), ("Wall", "walls"), ("Stair", "stairs"), ("Instance", "instances"))
    for kind, collection in kinds:
        for item in floor[collection]:
            content.append(f"/{kind} << /id ({item['id']}) >> BDC")
            for x1, y1, x2, y2 in item["segments_pt"]:
                content.append(f"{x1:.3f} {y1:.3f} m {x2:.3f} {y2:.3f} l S")
            content.append("EMC")
    x1, y1, x2, y2 = plan_source["calibration_line_pt"]
    content.extend(["/Calibration << /id (scale) >> BDC",
                    f"{x1:.3f} {y1:.3f} m {x2:.3f} {y2:.3f} l S", "EMC",
                    f"BT /F1 14 Tf 50 515 Td ({label}) Tj ET"])
    stream = ("\n".join(content) + "\n").encode("ascii")
    page_w, page_h = plan_source["page_size_pt"]
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w} {page_h}] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>".encode(),
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n% synthetic vector plan\n")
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


def extract_tagged_vectors(pdf_bytes):
    """Extract tagged `m/l/S` paths from the bounded synthetic PDF form."""
    streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, flags=re.S)
    segment_pattern = re.compile(rb"(-?[0-9.]+)\s+(-?[0-9.]+)\s+m\s+(-?[0-9.]+)\s+(-?[0-9.]+)\s+l\s+S")
    group_pattern = re.compile(rb"/(Calibration|Room|Wall|Stair|Instance)\s+<<\s*/id\s+\(([^)]*)\)\s*>>\s+BDC(.*?)\bEMC", re.S)
    result = {}
    for stream in streams:
        for group in group_pattern.finditer(stream):
            kind, object_id, body = group.groups()
            key = (kind.decode("ascii"), object_id.decode("ascii"))
            if key in result:
                raise ValueError(f"duplicate tagged vector entity: {key}")
            result[key] = [tuple(float(x) for x in match.groups()) for match in segment_pattern.finditer(body)]
            if not result[key]:
                raise ValueError(f"tagged vector entity has no line segments: {key}")
    if not result or ("Calibration", "scale") not in result:
        raise ValueError("no supported tagged vector paths or calibration line found")
    return result


def _metric_point(point, origin, points_per_m):
    return [(point[0] - origin[0]) / points_per_m, (point[1] - origin[1]) / points_per_m]


def z_up_to_gltf_y_up(point):
    """Map Habitat's metric Z-up coordinates to glTF's Y-up coordinates."""
    x, y, z = point
    return (x, z, -y)


def gltf_y_up_to_z_up(point):
    x, y, z = point
    return (x, -z, y)


def rotate_quaternion(point, quaternion):
    x, y, z = point
    qx, qy, qz, qw = quaternion
    # q * v * conjugate(q), expanded for a vector.
    tx = 2 * (qy * z - qz * y)
    ty = 2 * (qz * x - qx * z)
    tz = 2 * (qx * y - qy * x)
    return (x + qw * tx + (qy * tz - qz * ty),
            y + qw * ty + (qz * tx - qx * tz),
            z + qw * tz + (qx * ty - qy * tx))


def wall_segment_specs(wall):
    """Return solid wall spans; opening gaps are deliberately absent."""
    result = []
    cursor = 0.0
    openings = sorted(wall["openings"], key=lambda item: item["offset_m"])
    for opening in openings:
        start = float(opening["offset_m"])
        end = start + float(opening["width_m"])
        sill = float(opening["sill_m"])
        head = float(opening["head_m"])
        if (start < cursor - 1e-7 or end <= start or end > wall["length_m"] + 1e-7
                or sill < 0 or head <= sill or head > wall["height_m"]):
            raise ValueError(f"invalid wall opening bounds: {opening.get('id', '<missing-id>')}")
        if start > cursor + 1e-7:
            result.append((cursor, start, 0.0, wall["height_m"], "solid", None))
        if sill > 0:
            result.append((start, end, 0.0, sill, f"{opening['id']}-sill", opening["id"]))
        if head < wall["height_m"]:
            result.append((start, end, head, wall["height_m"], f"{opening['id']}-lintel", opening["id"]))
        cursor = end
    if cursor < wall["length_m"] - 1e-7:
        result.append((cursor, wall["length_m"], 0.0, wall["height_m"], "solid", None))
    return result


def reconstruct_model(pdf_by_floor, annotations=ANNOTATIONS):
    """Reconstruct the metric semantic DTO only from PDF vectors and annotations."""
    model = {key: json.loads(json.dumps(annotations[key])) for key in ("version", "home_id", "draft_id", "sources", "assets")}
    origin = annotations["origin_pt"]
    calibration_m = annotations["calibration_length_m"]
    model.update({"floors": [], "rooms": [], "walls": [], "stairs": [], "instances": []})
    for floor_annotations in annotations["floors"]:
        floor_id = floor_annotations["id"]
        vectors = extract_tagged_vectors(pdf_by_floor[floor_id])
        baseline = vectors[("Calibration", "scale")][0]
        measured_pt = math.dist(baseline[:2], baseline[2:])
        if measured_pt <= 0:
            raise ValueError("calibration baseline has zero length")
        points_per_m = measured_pt / calibration_m
        model["floors"].append({"id": floor_id, "elevation_m": floor_annotations["elevation_m"],
                                "rooms": [room["id"] for room in floor_annotations["rooms"]]})

        for room in floor_annotations["rooms"]:
            segments = vectors[("Room", room["id"])]
            polygon = [_metric_point((line[0], line[1]), origin, points_per_m) for line in segments]
            ends = [(line[2], line[3]) for line in segments]
            if not segments or any(math.dist(ends[i], segments[(i + 1) % len(segments)][:2]) > 1e-5 for i in range(len(segments))):
                raise ValueError(f"room boundary is not a closed ordered loop: {room['id']}")
            model["rooms"].append({"id": room["id"], "floor_id": floor_id, "name": room["name"], "polygon_m": polygon})

        for wall in floor_annotations["walls"]:
            segments = vectors[("Wall", wall["id"])]
            if wall["axis"] == "x":
                fixed = [line[1] for line in segments] + [line[3] for line in segments]
                if max(fixed) - min(fixed) > 1e-5:
                    raise ValueError(f"wall vector is not horizontal: {wall['id']}")
                intervals_pt = sorted((min(line[0], line[2]), max(line[0], line[2])) for line in segments)
                start_pt = [min(a for a, _ in intervals_pt), fixed[0]]
            else:
                fixed = [line[0] for line in segments] + [line[2] for line in segments]
                if max(fixed) - min(fixed) > 1e-5:
                    raise ValueError(f"wall vector is not vertical: {wall['id']}")
                intervals_pt = sorted((min(line[1], line[3]), max(line[1], line[3])) for line in segments)
                start_pt = [fixed[0], min(a for a, _ in intervals_pt)]
            start_m = _metric_point(start_pt, origin, points_per_m)
            openings = []
            cursor = intervals_pt[0][0]
            for (begin, end) in intervals_pt[1:]:
                previous_end = max(x[1] for x in intervals_pt if x[1] <= begin + 1e-5)
                if begin - previous_end > 1e-5:
                    gap_start = previous_end
                    gap_end = begin
                    annotation = wall["openings"][len(openings)] if len(openings) < len(wall["openings"]) else None
                    if annotation is None:
                        raise ValueError(f"unannotated wall opening: {wall['id']}")
                    openings.append({"id": annotation["id"], "kind": annotation["kind"],
                                     "offset_m": (gap_start - intervals_pt[0][0]) / points_per_m,
                                     "width_m": (gap_end - gap_start) / points_per_m,
                                     "sill_m": annotation["sill_m"], "head_m": annotation["head_m"]})
                cursor = max(cursor, end)
            if len(openings) != len(wall["openings"]):
                raise ValueError(f"vector gaps do not match opening annotations: {wall['id']}")
            end_pt = max(b for _, b in intervals_pt)
            model["walls"].append({"id": wall["id"], "floor_id": floor_id, "axis": wall["axis"],
                                   "start_m": start_m, "length_m": (end_pt - intervals_pt[0][0]) / points_per_m,
                                   "thickness_m": wall["thickness_m"], "height_m": wall["height_m"], "openings": openings})

        for stair in floor_annotations["stairs"]:
            segments = vectors[("Stair", stair["id"])]
            xs = [coordinate for line in segments for coordinate in (line[0], line[2])]
            ys = [coordinate for line in segments for coordinate in (line[1], line[3])]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            along_x = stair["axis"] == "x"
            run_pt, width_pt = (x1 - x0, y1 - y0) if along_x else (y1 - y0, x1 - x0)
            internal = {round(line[0], 5) for line in segments if abs(line[0] - line[2]) < 1e-5 and x0 < line[0] < x1}
            elevations = {f["id"]: f["elevation_m"] for f in annotations["floors"]}
            model["stairs"].append({"id": stair["id"], "from_floor": stair["from_floor"], "to_floor": stair["to_floor"],
                                    "start_m": _metric_point((x0, y0), origin, points_per_m),
                                    "run_m": run_pt / points_per_m, "width_m": width_pt / points_per_m,
                                    "steps": len(internal) + 1,
                                    "rise_m": elevations[stair["to_floor"]] - floor_annotations["elevation_m"]})

        for instance in floor_annotations["instances"]:
            segments = vectors[("Instance", instance["id"])]
            xs = [coordinate for line in segments for coordinate in (line[0], line[2])]
            ys = [coordinate for line in segments for coordinate in (line[1], line[3])]
            floor_z = floor_annotations["elevation_m"]
            model["instances"].append({"id": instance["id"], "floor_id": floor_id, "asset_id": instance["asset_id"],
                                       "room_id": instance["room_id"],
                                       "pose_m": [ (min(xs) - origin[0]) / points_per_m,
                                                   (min(ys) - origin[1]) / points_per_m, floor_z ]})
    return model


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

    def add_mesh(key, name, positions, indices):
        if key in mesh_cache:
            return mesh_cache[key]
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
        meshes.append({"name": f"{name}-{len(meshes):03d}", "primitives": [{"attributes": {"POSITION": acc_pos}, "indices": acc_index, "mode": 4}]})
        mesh_cache[key] = mesh_index
        return mesh_index

    def add_box_mesh(dx, dy, dz):
        dimensions = tuple(round(float(value), 7) for value in (dx, dy, dz))
        positions = box_positions(*dimensions)
        indices = [0,2,1, 0,3,2, 4,5,6, 4,6,7, 0,1,5, 0,5,4,
                   1,2,6, 1,6,5, 2,3,7, 2,7,6, 3,0,4, 3,4,7]
        return add_mesh(("box", dimensions), "box", positions, indices)

    def add_room_floor_mesh(polygon, thickness):
        points = tuple((round(float(point[0]), 7), round(float(point[1]), 7)) for point in polygon)
        if len(points) < 3 or len(set(points)) != len(points):
            raise ValueError("room floor polygon must have at least three unique vertices")
        turns = []
        for index, point in enumerate(points):
            following = points[(index + 1) % len(points)]
            after = points[(index + 2) % len(points)]
            turns.append((following[0] - point[0]) * (after[1] - following[1])
                         - (following[1] - point[1]) * (after[0] - following[0]))
        nonzero_turns = [turn for turn in turns if abs(turn) > 1e-8]
        if not nonzero_turns or min(nonzero_turns) < 0 < max(nonzero_turns):
            raise ValueError("bounded F0 room-floor compiler requires a convex polygon")
        if sum(points[index][0] * points[(index + 1) % len(points)][1]
               - points[(index + 1) % len(points)][0] * points[index][1]
               for index in range(len(points))) < 0:
            points = tuple(reversed(points))
        thickness = round(float(thickness), 7)
        count = len(points)
        positions = [(x, y, 0.0) for x, y in points] + [(x, y, thickness) for x, y in points]
        indices = []
        for index in range(1, count - 1):
            indices.extend((count, count + index, count + index + 1))
            indices.extend((0, index + 1, index))
        for index in range(count):
            following = (index + 1) % count
            indices.extend((index, following, count + following,
                            index, count + following, count + index))
        return add_mesh(("room-floor", points, thickness), "room-floor", positions, indices)

    def add_node(name, object_id, kind, dims, translation, **extra):
        mesh_index = add_box_mesh(*dims)
        nodes.append({"name": name, "mesh": mesh_index, "translation": [float(v) for v in translation],
                      "extras": {"object_id": object_id, "kind": kind, **extra}})
        return mesh_index

    floors = {f["id"]: f for f in model["floors"]}
    room_floor_thickness = 0.12
    for room in model["rooms"]:
        floor = floors.get(room["floor_id"])
        if floor is None:
            raise ValueError(f"room references missing floor: {room['id']}")
        mesh_index = add_room_floor_mesh(room["polygon_m"], room_floor_thickness)
        nodes.append({"name": f"room-floor-{room['id']}", "mesh": mesh_index,
                      "translation": [0.0, 0.0, floor["elevation_m"] - room_floor_thickness],
                      "extras": {"object_id": room["id"], "kind": "room_floor",
                                 "room_id": room["id"], "floor_id": room["floor_id"]}})
    for wall in model["walls"]:
        floor_z = floors[wall["floor_id"]]["elevation_m"]
        sx, sy = wall["start_m"]
        for index, (a, b, z0, z1, tag, opening_id) in enumerate(wall_segment_specs(wall)):
            length = b - a
            if wall["axis"] == "x":
                dims, pos = (length, wall["thickness_m"], z1-z0), (sx+a, sy, floor_z+z0)
            else:
                dims, pos = (wall["thickness_m"], length, z1-z0), (sx, sy+a, floor_z+z0)
            add_node(f"{wall['id']}-{tag}-{index}", f"{wall['id']}:{tag}:{index}", "wall_segment", dims, pos,
                     wall_id=wall["id"], floor_id=wall["floor_id"], opening_id=opening_id)
        for opening in wall["openings"]:
            if wall["axis"] == "x":
                opening_pos = (sx + opening["offset_m"], sy, floor_z + opening["sill_m"])
            else:
                opening_pos = (sx, sy + opening["offset_m"], floor_z + opening["sill_m"])
            nodes.append({"name": opening["id"], "translation": [float(value) for value in opening_pos],
                          "extras": {"object_id": opening["id"], "kind": "wall_opening",
                                     "wall_id": wall["id"], "floor_id": wall["floor_id"],
                                     "opening_kind": opening["kind"], "offset_m": opening["offset_m"],
                                     "width_m": opening["width_m"], "sill_m": opening["sill_m"],
                                     "head_m": opening["head_m"]}})
    for stair in model["stairs"]:
        tread, rise = stair["run_m"] / stair["steps"], stair["rise_m"] / stair["steps"]
        x0, y0 = stair["start_m"]
        z0 = floors[stair["from_floor"]]["elevation_m"]
        for step in range(stair["steps"]):
            add_node(f"{stair['id']}-step-{step+1:02d}", f"{stair['id']}:step:{step+1:02d}", "stair_step",
                     (tread, stair["width_m"], rise*(step+1)), (x0+step*tread, y0, z0),
                     from_floor=stair["from_floor"], to_floor=stair["to_floor"], stair_id=stair["id"])
    asset_meshes = {}
    for asset in model["assets"]:
        asset_meshes[asset["id"]] = add_box_mesh(*asset["dimensions_m"])
    for instance in model["instances"]:
        if instance["asset_id"] not in asset_meshes:
            raise ValueError("instance references missing asset")
        nodes.append({"name": instance["id"], "mesh": asset_meshes[instance["asset_id"]],
                      "translation": [float(v) for v in instance["pose_m"]],
                      "extras": {"object_id": instance["id"], "kind": "asset_instance",
                                 "asset_id": instance["asset_id"], "floor_id": instance["floor_id"],
                                 "room_id": instance["room_id"]}})

    child_nodes = list(range(len(nodes)))
    frame_node = len(nodes)
    nodes.append({"name": "habitat-z-up-to-gltf-y-up", "children": child_nodes,
                  "rotation": [-math.sqrt(0.5), 0.0, 0.0, math.sqrt(0.5)],
                  "extras": {"coordinate_transform": "(x,y,z)->(x,z,-y)"}})
    scene = {"asset": {"version": "2.0", "generator": "Habitat F0 deterministic synthetic compiler"},
             "scene": 0, "scenes": [{"nodes": [frame_node]}], "nodes": nodes, "meshes": meshes,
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
    for view in gltf["bufferViews"]:
        if view.get("byteOffset", 0) + view["byteLength"] > len(blob):
            raise ValueError("buffer view outside binary chunk")

    def primitive_positions(mesh_index):
        primitive = gltf["meshes"][mesh_index]["primitives"][0]
        accessor_index = primitive["attributes"]["POSITION"]
        accessor = gltf["accessors"][accessor_index]
        view = gltf["bufferViews"][accessor["bufferView"]]
        offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        positions = [struct.unpack_from("<3f", blob, offset + index * 12)
                     for index in range(accessor["count"])]
        return primitive, accessor, positions

    for mesh in gltf["meshes"]:
        for primitive in mesh["primitives"]:
            position_accessor = gltf["accessors"][primitive["attributes"]["POSITION"]]
            index_accessor = gltf["accessors"][primitive["indices"]]
            if index_accessor["componentType"] != 5123 or index_accessor["type"] != "SCALAR":
                raise ValueError("unsupported index accessor")
            index_view = gltf["bufferViews"][index_accessor["bufferView"]]
            index_offset = index_view.get("byteOffset", 0) + index_accessor.get("byteOffset", 0)
            indices = struct.unpack_from("<" + "H" * index_accessor["count"], blob, index_offset)
            if not indices or max(indices) >= position_accessor["count"]:
                raise ValueError("index accessor outside its primitive position array")

    root_nodes = gltf["scenes"][gltf["scene"]]["nodes"]
    if len(root_nodes) != 1:
        raise ValueError("GLB must have one coordinate-frame root")
    frame = gltf["nodes"][root_nodes[0]]
    expected_rotation = [-math.sqrt(0.5), 0.0, 0.0, math.sqrt(0.5)]
    if frame.get("rotation") != expected_rotation or frame.get("extras", {}).get("coordinate_transform") != "(x,y,z)->(x,z,-y)":
        raise ValueError("GLB coordinate-frame transform is missing or incorrect")
    if set(frame.get("children", [])) != set(range(root_nodes[0])):
        raise ValueError("GLB coordinate-frame root does not own every semantic node")
    ids = [node.get("extras", {}).get("object_id") for node in gltf["nodes"][:root_nodes[0]]]
    if any(not x for x in ids) or len(ids) != len(set(ids)):
        raise ValueError("node object IDs missing or duplicated")

    room_nodes = [node for node in gltf["nodes"] if node.get("extras", {}).get("kind") == "room_floor"]
    room_node_by_id = {node["extras"].get("room_id"): node for node in room_nodes}
    expected_rooms = {room["id"]: room for room in model["rooms"]}
    if len(room_node_by_id) != len(room_nodes) or set(room_node_by_id) != set(expected_rooms):
        raise ValueError("GLB room-floor nodes differ from the semantic room topology")
    floors = {floor["id"]: floor for floor in model["floors"]}
    room_floor_thickness = 0.12
    room_floor_y_elevations = []
    for room_id, room in expected_rooms.items():
        node = room_node_by_id[room_id]
        floor = floors.get(room["floor_id"])
        if (floor is None or node["extras"].get("object_id") != room_id
                or node["extras"].get("floor_id") != room["floor_id"]):
            raise ValueError("GLB room-floor identity or floor reference is invalid")
        expected_translation = [0.0, 0.0, floor["elevation_m"] - room_floor_thickness]
        if max(abs(node["translation"][axis] - expected_translation[axis]) for axis in range(3)) > 1e-6:
            raise ValueError("GLB room-floor elevation differs from the semantic floor")
        _, position_accessor, positions = primitive_positions(node["mesh"])
        polygon = room["polygon_m"]
        expected_xy = sorted((round(point[0], 6), round(point[1], 6)) for point in polygon for _ in range(2))
        actual_xy = sorted((round(point[0], 6), round(point[1], 6)) for point in positions)
        expected_z = sorted([0.0] * len(polygon) + [room_floor_thickness] * len(polygon))
        actual_z = sorted(round(point[2], 6) for point in positions)
        if (len(positions) != 2 * len(polygon) or actual_xy != expected_xy
                or actual_z != [round(value, 6) for value in expected_z]
                or position_accessor["count"] != 2 * len(polygon)):
            raise ValueError("GLB room-floor mesh does not preserve the calibrated room polygon")
        index_accessor = gltf["accessors"][gltf["meshes"][node["mesh"]]["primitives"][0]["indices"]]
        if index_accessor["count"] != 12 * (len(polygon) - 1):
            raise ValueError("GLB room-floor mesh is not a closed polygon prism")
        top = rotate_quaternion((0.0, 0.0, node["translation"][2] + room_floor_thickness), frame["rotation"])
        if abs(top[1] - floor["elevation_m"]) > 1e-6:
            raise ValueError("room-floor top is not on its declared glTF Y elevation")
        room_floor_y_elevations.append(top[1])

    expected_openings = {}
    expected_wall_segments = {}
    for wall in model["walls"]:
        floor_z = floors[wall["floor_id"]]["elevation_m"]
        sx, sy = wall["start_m"]
        for opening in wall["openings"]:
            if opening["id"] in expected_openings:
                raise ValueError("duplicate semantic opening ID")
            position = ((sx + opening["offset_m"], sy, floor_z + opening["sill_m"])
                        if wall["axis"] == "x"
                        else (sx, sy + opening["offset_m"], floor_z + opening["sill_m"]))
            expected_openings[opening["id"]] = (wall, opening, position)
        for index, (start, end, lower, upper, tag, opening_id) in enumerate(wall_segment_specs(wall)):
            length = end - start
            if wall["axis"] == "x":
                dimensions, position = (length, wall["thickness_m"], upper - lower), (sx + start, sy, floor_z + lower)
            else:
                dimensions, position = (wall["thickness_m"], length, upper - lower), (sx, sy + start, floor_z + lower)
            object_id = f"{wall['id']}:{tag}:{index}"
            expected_wall_segments[object_id] = (wall, opening_id, position, dimensions)

    opening_nodes = [node for node in gltf["nodes"] if node.get("extras", {}).get("kind") == "wall_opening"]
    opening_node_by_id = {node["extras"].get("object_id"): node for node in opening_nodes}
    if len(opening_node_by_id) != len(opening_nodes) or set(opening_node_by_id) != set(expected_openings):
        raise ValueError("GLB opening nodes differ from semantic opening IDs")
    for opening_id, (wall, opening, position) in expected_openings.items():
        node = opening_node_by_id[opening_id]
        extras = node["extras"]
        expected_metadata = {
            "wall_id": wall["id"], "floor_id": wall["floor_id"], "opening_kind": opening["kind"],
            "offset_m": opening["offset_m"], "width_m": opening["width_m"],
            "sill_m": opening["sill_m"], "head_m": opening["head_m"],
        }
        if node.get("mesh") is not None or any(extras.get(key) != value for key, value in expected_metadata.items()):
            raise ValueError("GLB opening node metadata differs from semantic opening")
        if max(abs(node["translation"][axis] - position[axis]) for axis in range(3)) > 1e-6:
            raise ValueError("GLB opening node position differs from semantic opening")

    wall_nodes = [node for node in gltf["nodes"] if node.get("extras", {}).get("kind") == "wall_segment"]
    wall_node_by_id = {node["extras"].get("object_id"): node for node in wall_nodes}
    if len(wall_node_by_id) != len(wall_nodes) or set(wall_node_by_id) != set(expected_wall_segments):
        raise ValueError("GLB wall segments do not preserve all solid spans around openings")
    for object_id, (wall, opening_id, position, dimensions) in expected_wall_segments.items():
        node = wall_node_by_id[object_id]
        extras = node["extras"]
        if (extras.get("wall_id") != wall["id"] or extras.get("floor_id") != wall["floor_id"]
                or extras.get("opening_id") != opening_id):
            raise ValueError("GLB wall-segment identity or opening association is invalid")
        if max(abs(node["translation"][axis] - position[axis]) for axis in range(3)) > 1e-6:
            raise ValueError("GLB wall segment position differs from the semantic model")
        _, accessor, _ = primitive_positions(node["mesh"])
        actual_dimensions = [accessor["max"][axis] - accessor["min"][axis] for axis in range(3)]
        if max(abs(actual_dimensions[axis] - dimensions[axis]) for axis in range(3)) > 1e-6:
            raise ValueError("GLB wall segment dimensions differ from the semantic model")

    stair_nodes = [node for node in gltf["nodes"] if node.get("extras", {}).get("kind") == "stair_step"]
    stair_node_by_id = {node["extras"].get("object_id"): node for node in stair_nodes}
    expected_stairs = {f"{stair['id']}:step:{step+1:02d}": stair
                       for stair in model["stairs"] for step in range(stair["steps"])}
    if len(stair_node_by_id) != len(stair_nodes) or set(stair_node_by_id) != set(expected_stairs):
        raise ValueError("GLB stair-step nodes differ from semantic stair topology")
    for object_id, stair in expected_stairs.items():
        extras = stair_node_by_id[object_id]["extras"]
        if (extras.get("stair_id") != stair["id"] or extras.get("from_floor") != stair["from_floor"]
                or extras.get("to_floor") != stair["to_floor"]):
            raise ValueError("GLB stair-step floor references are invalid")

    instance_nodes = {node["extras"]["object_id"]: node for node in gltf["nodes"]
                      if node.get("extras", {}).get("kind") == "asset_instance"}
    expected = {i["id"] for i in model["instances"]}
    if set(instance_nodes) != expected or len({n["mesh"] for n in instance_nodes.values()}) != 1:
        raise ValueError("reused asset does not have two independent nodes sharing one mesh")
    asset = model["assets"][0]
    mesh = gltf["meshes"][instance_nodes[model["instances"][0]["id"]]["mesh"]]
    accessor = gltf["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
    actual = [accessor["max"][i] - accessor["min"][i] for i in range(3)]
    expected_display_dimensions = [asset["dimensions_m"][0], asset["dimensions_m"][2], asset["dimensions_m"][1]]
    actual_display_dimensions = [actual[0], actual[2], actual[1]]
    errors = [abs(float(actual[i]) - float(asset["dimensions_m"][i])) for i in range(3)]
    errors.extend(abs(float(actual_display_dimensions[i]) - float(expected_display_dimensions[i])) for i in range(3))
    if max(errors) > 1e-6:
        raise ValueError("transformed asset mesh metric dimensions differ from semantic model")
    instance_floors = {item["id"]: item["pose_m"][2] for item in model["instances"]}
    instance_by_id = {item["id"]: item for item in model["instances"]}
    for object_id, floor_z in instance_floors.items():
        node = instance_nodes[object_id]
        semantic_instance = instance_by_id[object_id]
        if (node["extras"].get("floor_id") != semantic_instance["floor_id"]
                or node["extras"].get("room_id") != semantic_instance["room_id"]
                or node["extras"].get("asset_id") != semantic_instance["asset_id"]):
            raise ValueError("GLB asset-instance identity or topology is invalid")
        if max(abs(node["translation"][axis] - semantic_instance["pose_m"][axis]) for axis in range(3)) > 1e-6:
            raise ValueError("GLB asset-instance pose differs from the semantic model")
        transformed = rotate_quaternion(node["translation"], frame["rotation"])
        if abs(transformed[1] - floor_z) > 1e-6:
            raise ValueError("floor vertical separation is not represented on glTF Y")
        recovered = rotate_quaternion(transformed, [-x for x in frame["rotation"][:3]] + [frame["rotation"][3]])
        if max(abs(recovered[i] - node["translation"][i]) for i in range(3)) > 1e-6:
            raise ValueError("inverse picking transform does not recover the semantic pose")
    floor_vertical_separation_m = (
        round(max(room_floor_y_elevations) - min(room_floor_y_elevations), 9)
        if room_floor_y_elevations else 0.0
    )
    return {"glb_version": version, "node_count": len(gltf["nodes"]), "mesh_count": len(gltf["meshes"]),
            "asset_instance_count": len(instance_nodes), "asset_mesh_shared": True,
            "room_floor_node_count": len(room_nodes), "room_topology_preserved": True,
            "opening_node_count": len(opening_nodes), "opening_ids_preserved": sorted(expected_openings),
            "wall_opening_gaps_preserved": True, "stair_step_count": len(stair_nodes),
            "asset_dimension_error_m": max(errors), "coordinate_transform": "(x,y,z)->(x,z,-y)",
            "inverse_picking_round_trip": True, "floor_vertical_axis": "glTF Y",
            "floor_vertical_separation_m": floor_vertical_separation_m}


def run(output_dir=ARTIFACTS):
    run_started = time.perf_counter()
    output_dir = pathlib.Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    vector_results, raster_results = {}, {}
    vector_seconds = 0.0
    raster_seconds = 0.0
    source_pdf_dir = ROOT / "fixtures" / "vector-source"
    pdf_by_floor = {}
    for floor in ANNOTATIONS["floors"]:
        floor_id = floor["id"]
        pdf_path = source_pdf_dir / f"{floor_id}.pdf"
        pdf_bytes = pdf_path.read_bytes()
        pdf_by_floor[floor_id] = pdf_bytes
        output_pdf = output_dir / f"{floor_id}.pdf"
        output_pdf.write_bytes(pdf_bytes)
        vector_started = time.perf_counter()
        vectors = extract_tagged_vectors(pdf_bytes)
        vector_seconds += time.perf_counter() - vector_started
        baseline = vectors[("Calibration", "scale")][0]
        calibration = math.dist(baseline[:2], baseline[2:])
        vector_results[floor_id] = {"tagged_entities_extracted": len(vectors),
                                    "segments_extracted": sum(len(v) for v in vectors.values()),
                                    "baseline_length_pt": calibration,
                                    "calibrated_points_per_m": calibration / ANNOTATIONS["calibration_length_m"],
                                    "scale_error_points_per_m": abs(calibration / ANNOTATIONS["calibration_length_m"] - SCALE_PT_PER_M)}
        png_path = output_dir / f"{floor_id}.png"
        raster_started = time.perf_counter()
        subprocess.run(["sips", "-s", "format", "png", str(output_pdf), "--out", str(png_path)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        truth_floor = next(f for f in GROUND_TRUTH["floors"] if f["id"] == floor_id)
        truth_rooms = [r for r in GROUND_TRUTH["rooms"] if r["floor_id"] == floor_id]
        expected_width = max(point[0] for r in truth_rooms for point in r["polygon_m"])
        raster_results[floor_id] = raster_calibration(png_path, expected_width_m=expected_width)
        raster_seconds += time.perf_counter() - raster_started

    model = reconstruct_model(pdf_by_floor)
    baseline_accuracy = geometry_accuracy(model, GROUND_TRUTH)
    if not baseline_accuracy["topology_match"]:
        raise ValueError("reconstructed baseline model differs structurally from independent ground truth")
    modified_source = modified_plan_source(PLAN_SOURCE)
    modified_pdfs = {floor["id"]: make_plan_pdf(modified_source, floor,
                                                "GROUND FLOOR MODIFIED" if floor["id"] == "floor-ground" else "UPPER FLOOR")
                     for floor in modified_source["floors"]}
    modified_model = reconstruct_model(modified_pdfs)
    modified_accuracy = geometry_accuracy(modified_model, MODIFIED_GROUND_TRUTH)
    if not modified_accuracy["topology_match"]:
        raise ValueError("reconstructed modified model differs structurally from independent ground truth")

    modified_compile_started = time.perf_counter()
    modified_glb = compile_glb(modified_model)
    modified_second = compile_glb(modified_model)
    modified_compile_seconds = time.perf_counter() - modified_compile_started
    if modified_glb != modified_second:
        raise ValueError("modified-plan compiler output is not deterministic")
    modified_glb_path = output_dir / "synthetic-two-floor-home-modified.glb"
    modified_glb_path.write_bytes(modified_glb)
    modified_validation = validate_glb(modified_glb, modified_model)

    compile_started = time.perf_counter()
    glb = compile_glb(model)
    second = compile_glb(model)
    compile_seconds = time.perf_counter() - compile_started
    if glb != second:
        raise ValueError("compiler output is not deterministic")
    glb_path = output_dir / "synthetic-two-floor-home.glb"
    glb_path.write_bytes(glb)
    validation_started = time.perf_counter()
    validation = validate_glb(glb, model)
    validation_seconds = time.perf_counter() - validation_started
    geometry = {"fixture_id": model["home_id"], "floor_count": len(model["floors"]),
                "room_count": len(model["rooms"]), "wall_count": len(model["walls"]),
                "opening_count": sum(len(w["openings"]) for w in model["walls"]),
                "stairs": model["stairs"], "asset_instance_ids": [i["id"] for i in model["instances"]],
                "reconstruction": {"input": "checked-in tagged synthetic vector PDFs plus metric annotations",
                                   "compiled_model_source": "reconstructed model from PDF vectors",
                                   "baseline_independent_ground_truth": baseline_accuracy,
                                   "modified_plan_independent_ground_truth": modified_accuracy},
                "vector_extraction": vector_results, "raster_extraction": raster_results,
                "glb": {**validation, "bytes": len(glb), "sha256": hashlib.sha256(glb).hexdigest(), "deterministic": True,
                        "internal_validator": "GLB v2 chunks, JSON, buffer bounds, indices, stable IDs, shared asset mesh, metric dimensions"},
                "modified_glb": {**modified_validation, "bytes": len(modified_glb),
                                 "sha256": hashlib.sha256(modified_glb).hexdigest(), "deterministic": True,
                                 "internal_validator": "GLB v2 chunks, JSON, buffer bounds, indices, stable IDs, shared asset mesh, metric dimensions"},
                "performance": {"host_platform": platform.platform(), "host_arch": platform.machine(),
                                "vector_extraction_ms": round(vector_seconds * 1000, 3),
                                "raster_render_and_calibration_ms": round(raster_seconds * 1000, 3),
                                "two_compiles_ms": round(compile_seconds * 1000, 3),
                                "modified_two_compiles_ms": round(modified_compile_seconds * 1000, 3),
                                "internal_glb_validation_ms": round(validation_seconds * 1000, 3),
                                "total_run_ms": round((time.perf_counter() - run_started) * 1000, 3)},
                "limitations": ["PDF extraction is a tokenizer for this uncompressed synthetic vector fixture only.",
                                "The bounded F0 room-floor compiler supports convex polygons and rejects concave polygons; it is not a general triangulation implementation.",
                                "Raster extraction uses macOS sips; no scanned plan, OCR, symbol recognition, or general PDF support was evaluated.",
                                "The internal validator is separate from browser-local Khronos validation; correlate external validation to the emitted GLB SHA-256."]}
    (output_dir / "geometry-results.json").write_text(json.dumps(geometry, indent=2, sort_keys=True) + "\n")
    return geometry


def modified_plan_source(plan_source):
    """Return a synthetic edit that shortens the ground-floor east edge by 0.2 m."""
    changed = json.loads(json.dumps(plan_source))
    for floor in changed["floors"]:
        if floor["id"] != "floor-ground":
            continue
        for collection in ("rooms", "walls"):
            for item in floor[collection]:
                for segment in item["segments_pt"]:
                    for point_index in (0, 2):
                        if segment[point_index] == 800:
                            segment[point_index] = 780
    return changed


def geometry_accuracy(actual, expected):
    """Compare semantic topology and numeric values with independent synthetic truth."""
    topology_match = True
    max_error = 0.0
    compared_numbers = 0

    def compare(left, right):
        nonlocal topology_match, max_error, compared_numbers
        if isinstance(left, dict) and isinstance(right, dict):
            if set(left) != set(right):
                topology_match = False
                return
            for key in left:
                compare(left[key], right[key])
        elif isinstance(left, list) and isinstance(right, list):
            if len(left) != len(right):
                topology_match = False
                return
            for a, b in zip(left, right):
                compare(a, b)
        elif isinstance(left, (int, float)) and isinstance(right, (int, float)):
            compared_numbers += 1
            max_error = max(max_error, abs(float(left) - float(right)))
        elif left != right:
            topology_match = False

    for key in ("version", "home_id", "draft_id", "sources", "assets", "floors", "rooms", "walls", "stairs", "instances"):
        compare(actual.get(key), expected.get(key))
    return {"topology_match": topology_match, "numeric_values_compared": compared_numbers,
            "max_absolute_metric_error_m": max_error,
            "ground_truth": "independent synthetic semantic fixture"}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
