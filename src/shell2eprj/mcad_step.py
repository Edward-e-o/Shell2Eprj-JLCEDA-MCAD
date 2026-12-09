"""MCAD STEP analysis helpers: board substrate, 3D interference, shell constraints."""

from __future__ import annotations

from pathlib import Path

import build123d as bd


def _solids_of(shape):
    return [s for s in shape.solids() if s.volume >= 0.01]


def _bbox(b) -> dict:
    return {
        "min_x": round(b.min.X, 3),
        "min_y": round(b.min.Y, 3),
        "min_z": round(b.min.Z, 3),
        "max_x": round(b.max.X, 3),
        "max_y": round(b.max.Y, 3),
        "max_z": round(b.max.Z, 3),
    }


def _aabb_overlap(a, b, tol: float = 0.0) -> bool:
    return (
        a.min.X < b.max.X - tol
        and a.max.X > b.min.X + tol
        and a.min.Y < b.max.Y - tol
        and a.max.Y > b.min.Y + tol
        and a.min.Z < b.max.Z - tol
        and a.max.Z > b.min.Z + tol
    )


def _intersection_metrics(a, b) -> tuple[float, float | None, float | None]:
    """Return (volume_mm3, min_z_mm, max_z_mm) for the 3D intersection of a and b."""
    try:
        inter = a.intersect(b)
    except Exception:
        return 0.0, None, None
    if inter is None:
        return 0.0, None, None
    total = 0.0
    min_z = None
    max_z = None
    solids = inter.solids() if hasattr(inter, "solids") else [inter]
    for s in solids:
        try:
            v = float(s.volume)
            if v <= 1e-6:
                continue
            total += v
            sb = s.bounding_box()
            min_z = sb.min.Z if min_z is None else min(min_z, sb.min.Z)
            max_z = sb.max.Z if max_z is None else max(max_z, sb.max.Z)
        except Exception:
            pass
    return total, min_z, max_z


def _intersection_volume(a, b) -> float:
    return _intersection_metrics(a, b)[0]


def analyze_exported_board_step(
    step_path: Path,
    components_meta: list[dict] | None = None,
    pcb_thickness_mm: float = 1.6,
) -> dict:
    shp = bd.import_step(str(step_path))
    valid_solids = [s for s in shp.solids() if s.volume >= 0.01]

    substrate = None
    sub_area = -1.0
    for s in valid_solids:
        b = s.bounding_box()
        if abs(b.min.Z) < 0.25 and abs((b.max.Z - b.min.Z) - pcb_thickness_mm) < 0.4:
            area = (b.max.X - b.min.X) * (b.max.Y - b.min.Y)
            if area > sub_area:
                sub_area = area
                substrate = s

    substrate_bbox = _bbox(substrate.bounding_box()) if substrate is not None else None
    rest = [s for s in valid_solids if s is not substrate]

    meta = [m for m in (components_meta or []) if m.get("designator")]
    grouped: dict[str, dict] = {}

    for idx, s in enumerate(rest):
        b = s.bounding_box()
        cx = 0.5 * (b.min.X + b.max.X)
        cy = 0.5 * (b.min.Y + b.max.Y)
        des = None
        if meta:
            inside = [
                m
                for m in meta
                if b.min.X - 2.0 <= float(m.get("x_mm", 0.0)) <= b.max.X + 2.0
                and b.min.Y - 2.0 <= float(m.get("y_mm", 0.0)) <= b.max.Y + 2.0
            ]
            pool = inside or meta
            best = min(
                pool,
                key=lambda m: (
                    (float(m.get("x_mm", 0.0)) - cx) ** 2
                    + (float(m.get("y_mm", 0.0)) - cy) ** 2
                ),
            )
            des = best["designator"]
        else:
            des = f"PART_{idx:02d}"

        if des not in grouped:
            grouped[des] = {"designator": des, "solids": [], "bbox": None, "_bb": None}
        grouped[des]["solids"].append(s)
        gb = grouped[des]["_bb"]
        grouped[des]["_bb"] = b if gb is None else gb.add(b)

    for des, info in grouped.items():
        info["bbox"] = _bbox(info["_bb"])
        info["volume_mm3"] = round(sum(s.volume for s in info["solids"]), 3)
        del info["_bb"]

    return {
        "substrate": substrate,
        "substrate_bbox": substrate_bbox,
        "grouped_components": grouped,
        "component_count": len(grouped),
    }


def check_3d_interferences(
    board_step_path: Path,
    components_meta: list[dict] | None = None,
    shell_step_path: Path | None = None,
    shell_solids: list | None = None,
    pcb_thickness_mm: float = 1.6,
) -> dict:
    board = analyze_exported_board_step(board_step_path, components_meta, pcb_thickness_mm)
    substrate = board["substrate"]
    sb = board["substrate_bbox"]
    grouped = board["grouped_components"]

    substrate_collisions: list[dict] = []
    if substrate is not None and sb is not None:
        sub_box = substrate.bounding_box()
        for des, info in grouped.items():
            cb = info["bbox"]
            # Case A1: sunken component cuts off an isolated board-thickness FR4 fragment near an edge
            # Check per individual solid so co-located component 3D solids do not mask the fragment's Z bounds
            frag_solids = []
            for s in info["solids"]:
                fsb = s.bounding_box()
                if (
                    abs(fsb.min.Z - sb["min_z"]) < 0.15
                    and abs(fsb.max.Z - sb["max_z"]) < 0.15
                    and s.volume >= 5.0
                ):
                    frag_solids.append(s)

            vol = 0.0
            collision_kind = "SUBSTRATE_COLLISION"
            notch_bbox = cb
            if frag_solids:
                vol = sum(float(s.volume) for s in frag_solids)
                collision_kind = "SUBSTRATE_FRAGMENT_HAZARD"
                fbb = frag_solids[0].bounding_box()
                for s in frag_solids[1:]:
                    fbb = fbb.add(s.bounding_box())
                notch_bbox = _bbox(fbb)
            elif cb["min_z"] < sb["max_z"] - 0.05:
                for s in info["solids"]:
                    if _aabb_overlap(s.bounding_box(), sub_box):
                        vol += _intersection_volume(substrate, s)
            if vol < 1.0:
                continue

            d_left = notch_bbox["min_x"] - sb["min_x"]
            d_right = sb["max_x"] - notch_bbox["max_x"]
            d_bottom = notch_bbox["min_y"] - sb["min_y"]
            d_top = sb["max_y"] - notch_bbox["max_y"]
            edge = min(
                (("left", d_left), ("right", d_right), ("bottom", d_bottom), ("top", d_top)),
                key=lambda t: t[1],
            )[0]

            if edge in ("left", "right"):
                center = 0.5 * (notch_bbox["min_y"] + notch_bbox["max_y"])
                span = notch_bbox["max_y"] - notch_bbox["min_y"]
                depth = (notch_bbox["max_x"] - sb["min_x"]) if edge == "left" else (sb["max_x"] - notch_bbox["min_x"])
            else:
                center = 0.5 * (notch_bbox["min_x"] + notch_bbox["max_x"])
                span = notch_bbox["max_x"] - notch_bbox["min_x"]
                depth = (notch_bbox["max_y"] - sb["min_y"]) if edge == "bottom" else (sb["max_y"] - notch_bbox["min_y"])

            substrate_collisions.append(
                {
                    "type": collision_kind,
                    "designator": des,
                    "intersection_volume_mm3": round(vol, 3),
                    "z_sunken_depth_mm": round(max(0.0, sb["max_z"] - notch_bbox["min_z"]), 3),
                    "comp_bbox_mm": notch_bbox,
                    "recommended_notch": {
                        "edge": edge,
                        "center_mm": round(center, 3),
                        "span_mm": round(span, 3),
                        "depth_mm": round(depth, 3),
                        "clearance_mm": 0.3,
                    },
                }
            )

    shell_list: list = []
    if shell_step_path is not None:
        shell_list.extend(_solids_of(bd.import_step(str(shell_step_path))))
    if shell_solids:
        shell_list.extend([s for s in shell_solids if getattr(s, "volume", 0.0) >= 0.01])

    shell_collisions: list[dict] = []
    for des, info in grouped.items():
        cb = info["bbox"]
        vol = 0.0
        hit_min_z = None
        for cs in info["solids"]:
            cbox = cs.bounding_box()
            for ss in shell_list:
                if not _aabb_overlap(cbox, ss.bounding_box()):
                    continue
                v, imin_z, _imax_z = _intersection_metrics(ss, cs)
                if v > 0:
                    vol += v
                    if imin_z is not None:
                        hit_min_z = imin_z if hit_min_z is None else min(hit_min_z, imin_z)
        if vol >= 0.05:
            base_z = hit_min_z if hit_min_z is not None else cb["min_z"]
            shell_collisions.append(
                {
                    "type": "SHELL_COLLISION",
                    "designator": des,
                    "intersection_volume_mm3": round(vol, 3),
                    "z_intrusion_mm": round(max(0.0, cb["max_z"] - base_z), 3),
                    "comp_bbox_mm": cb,
                }
            )

    total = sum(c["intersection_volume_mm3"] for c in substrate_collisions) + sum(
        c["intersection_volume_mm3"] for c in shell_collisions
    )

    components_3d = {
        des: {"bbox": info["bbox"], "volume_mm3": info["volume_mm3"], "solid_count": len(info["solids"])}
        for des, info in grouped.items()
    }

    return {
        "ok_zero_collision": len(substrate_collisions) == 0 and len(shell_collisions) == 0,
        "substrate_collision_count": len(substrate_collisions),
        "shell_collision_count": len(shell_collisions),
        "total_interference_volume_mm3": round(total, 3),
        "substrate_collisions": substrate_collisions,
        "shell_collisions": shell_collisions,
        "components_3d": components_3d,
    }


def _walk_wire_points(wire) -> list[tuple[float, float]]:
    edges = list(wire.edges())
    if not edges:
        return []
    def pt(e, end):
        return e.position_at(end) if hasattr(e, "position_at") else (e @ end)
    def key(p):
        return (round(p.X, 3), round(p.Y, 3))

    start = pt(edges[0], 0)
    cur = edges[0]
    remaining = edges[1:]
    pts = [key(start)]
    nxt = pt(cur, 1)
    pts.append(key(nxt))

    for _ in range(len(remaining)):
        best_i, best_rev = None, False
        for i, e in enumerate(remaining):
            a, b = pt(e, 0), pt(e, 1)
            if key(a) == key(nxt):
                best_i, best_rev = i, False
                break
            if key(b) == key(nxt):
                best_i, best_rev = i, True
                break
        if best_i is None:
            break
        e = remaining.pop(best_i)
        nxt = pt(e, 0) if best_rev else pt(e, 1)
        pts.append(key(nxt))

    out: list[tuple[float, float]] = []
    for p in pts:
        if not out or out[-1] != p:
            out.append(p)
    if len(out) > 1 and out[0] == out[-1]:
        out.pop()
    return out


def extract_pcb_constraints_from_shell_step(
    shell_step_path: Path,
    pcb_mount_z_mm: float = 0.0,
    pcb_thickness_mm: float = 1.6,
    wall_clearance_mm: float = 0.3,
) -> dict:
    shp = bd.import_step(str(shell_step_path))
    shell_solids = _solids_of(shp)
    B = shp.bounding_box()

    z_mid = pcb_mount_z_mm + pcb_thickness_mm * 0.5
    probe = bd.Pos(
        0.5 * (B.min.X + B.max.X), 0.5 * (B.min.Y + B.max.Y), z_mid
    ) * bd.Box(B.size.X - 0.2, B.size.Y - 0.2, 0.2)
    for s in shell_solids:
        try:
            probe = probe - s
        except Exception:
            pass

    cavity = None
    best_score = None
    p_min_x, p_max_x = B.min.X + 0.1, B.max.X - 0.1
    p_min_y, p_max_y = B.min.Y + 0.1, B.max.Y - 0.1
    for c in probe.solids():
        try:
            v = c.volume
        except Exception:
            continue
        cb = c.bounding_box()
        # A genuine enclosed inner cavity never touches the outer probe frame boundaries
        touches_outer_frame = (
            abs(cb.min.X - p_min_x) < 0.05
            or abs(cb.max.X - p_max_x) < 0.05
            or abs(cb.min.Y - p_min_y) < 0.05
            or abs(cb.max.Y - p_max_y) < 0.05
        )
        dist = ((0.5 * (cb.min.X + cb.max.X)) ** 2 + (0.5 * (cb.min.Y + cb.max.Y)) ** 2) ** 0.5
        score = (0 if touches_outer_frame else 1, v, -dist)
        if best_score is None or score > best_score:
            best_score = score
            cavity = c

    outline_points: list[list[float]] = []
    if cavity is not None:
        faces = sorted(cavity.faces(), key=lambda f: f.center().Z)
        top_face = faces[-1]
        shrunk = None
        try:
            shrunk = bd.offset(top_face, amount=-wall_clearance_mm, kind=bd.Kind.INTERSECTION)
        except Exception:
            shrunk = None

        target_face = None
        if shrunk is not None:
            cands = []
            try:
                cands = list(shrunk.faces())
            except Exception:
                cands = []
            if not cands and isinstance(shrunk, bd.Face):
                cands = [shrunk]
            if cands:
                target_face = max(cands, key=lambda f: f.area)
        if target_face is None:
            target_face = top_face

        pts = _walk_wire_points(target_face.outer_wire())
        outline_points = [[round(x, 3), round(y, 3)] for x, y in pts]

    mounting_holes: list[dict] = []
    seen: set[tuple[float, float]] = set()
    for f in shp.faces():
        try:
            if f.geom_type != bd.GeomType.CYLINDER:
                continue
        except Exception:
            continue
        fb = f.bounding_box()
        dx, dy = fb.size.X, fb.size.Y
        d = round(max(dx, dy), 3)
        if abs(dx - dy) < 0.3 and 1.6 <= d <= 3.6:
            cx, cy = round(fb.center().X, 2), round(fb.center().Y, 2)
            if (cx, cy) in seen:
                continue
            seen.add((cx, cy))
            mounting_holes.append(
                {
                    "x_mm": cx,
                    "y_mm": cy,
                    "diameter_mm": d,
                    "spec": "M3" if d >= 2.7 else "M2",
                }
            )

    pcb_top_z = pcb_mount_z_mm + pcb_thickness_mm
    ceilings = []
    for f in shp.faces():
        try:
            if f.geom_type != bd.GeomType.PLANE:
                continue
            if f.normal_at().Z >= -0.95:
                continue
        except Exception:
            continue
        fc = f.center()
        if fc.Z <= pcb_top_z + 0.5 or f.area <= 25.0:
            continue
        ceilings.append((fc.Z, f))

    height_regions: list[dict] = []
    if len({round(z, 2) for z, _ in ceilings}) > 1:
        max_z = max(z for z, _ in ceilings)
        idx = 0
        for z, f in sorted(ceilings, key=lambda t: t[0]):
            if z >= max_z - 0.5:
                continue
            idx += 1
            fb = f.bounding_box()
            height_regions.append(
                {
                    "name": f"LOW_Z_{idx}",
                    "x_mm": round(fb.min.X, 3),
                    "y_mm": round(fb.min.Y, 3),
                    "w_mm": round(fb.size.X, 3),
                    "h_mm": round(fb.size.Y, 3),
                    "ceiling_z_mm": round(z, 3),
                    "max_component_height_mm": round(z - pcb_top_z - 0.3, 3),
                }
            )

    return {
        "shell_bbox_mm": _bbox(B),
        "pcb_mount_z_mm": round(pcb_mount_z_mm, 3),
        "pcb_thickness_mm": round(pcb_thickness_mm, 3),
        "outline_points_mm": outline_points,
        "outline_point_count": len(outline_points),
        "mounting_holes_mm": mounting_holes,
        "height_regions_mm": height_regions,
    }
