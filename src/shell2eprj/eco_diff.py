"""WP5 增量 ECO 双向差分与归属锁（对标 SolidWorks CircuitWorks IDX v3.0）。

纯标准库实现，无 build123d/OCP 依赖。
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

__all__ = [
    "FeatureNode",
    "build_board_snapshot",
    "build_feature_nodes",
    "compute_semantic_diff",
    "ShellLockFile",
    "arbitrate_eco",
    "resolve_arbitration",
    "summarize_arbitration",
]


def _r3(v: Any) -> float:
    try:
        return round(float(v), 3)
    except (TypeError, ValueError):
        return 0.0


def _norm_outline(outline: Any) -> list[list[float]]:
    pts: list[list[float]] = []
    for p in outline or []:
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            pts.append([_r3(p[0]), _r3(p[1])])
        elif isinstance(p, dict):
            x = p.get("x_mm", p.get("x"))
            y = p.get("y_mm", p.get("y"))
            if x is not None and y is not None:
                pts.append([_r3(x), _r3(y)])
    return pts


def _norm_holes(holes: Any) -> list[dict[str, float]]:
    out: list[dict[str, float]] = []
    for h in holes or []:
        if isinstance(h, dict):
            out.append({
                "x_mm": _r3(h.get("x_mm", h.get("x", 0.0))),
                "y_mm": _r3(h.get("y_mm", h.get("y", 0.0))),
                "d_mm": _r3(h.get("diameter_mm", h.get("d_mm", h.get("d", 0.0)))),
            })
    out.sort(key=lambda item: (item["x_mm"], item["y_mm"], item["d_mm"]))
    return out


def _outline_bbox(outline_mm: list[list[float]]) -> tuple[float, float, float, float] | None:
    if not outline_mm:
        return None
    xs = [p[0] for p in outline_mm]
    ys = [p[1] for p in outline_mm]
    return (min(xs), max(xs), min(ys), max(ys))


def _max_overhang_outside(comps: dict[str, dict[str, Any]], outline_mm: list[list[float]]) -> float:
    bb = _outline_bbox(outline_mm)
    if bb is None or not comps:
        return 0.0
    ox0, ox1, oy0, oy1 = bb
    ov = 0.0
    for c in comps.values():
        cb = c.get("bbox_mm")
        if isinstance(cb, dict) and "min_x" in cb:
            ov = max(
                ov,
                ox0 - float(cb["min_x"]),
                float(cb["max_x"]) - ox1,
                oy0 - float(cb["min_y"]),
                float(cb["max_y"]) - oy1,
            )
        else:
            x = float(c.get("x_mm", 0.0))
            y = float(c.get("y_mm", 0.0))
            ov = max(ov, ox0 - x, x - ox1, oy0 - y, y - oy1)
    return max(0.0, ov)


def _outlines_equal(a: list[list[float]], b: list[list[float]], tol_mm: float = 0.05) -> bool:
    if len(a) != len(b):
        return False
    for pa, pb in zip(a, b):
        if abs(pa[0] - pb[0]) > tol_mm or abs(pa[1] - pb[1]) > tol_mm:
            return False
    return True


def _holes_equal(a: list[dict[str, float]], b: list[dict[str, float]], tol_mm: float = 0.05) -> bool:
    if len(a) != len(b):
        return False
    for ha, hb in zip(a, b):
        if (
            abs(ha["x_mm"] - hb["x_mm"]) > tol_mm
            or abs(ha["y_mm"] - hb["y_mm"]) > tol_mm
            or abs(ha["d_mm"] - hb["d_mm"]) > tol_mm
        ):
            return False
    return True


@dataclass
class FeatureNode:
    id: str
    kind: str
    owner: str = "ECAD"
    source_designator: str | None = None
    source_hash: str = ""
    params: dict[str, Any] = field(default_factory=dict)
    bbox_mm: dict[str, float] | None = None
    locked: bool = False
    note: str = ""

    def compute_hash(self) -> str:
        payload = {
            "kind": self.kind,
            "source_designator": self.source_designator,
            "params": self.params,
        }
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["source_hash"] = self.source_hash or self.compute_hash()
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "FeatureNode":
        return cls(
            id=str(d["id"]),
            kind=str(d["kind"]),
            owner=str(d.get("owner", "ECAD")),
            source_designator=d.get("source_designator"),
            source_hash=str(d.get("source_hash", "")),
            params=dict(d.get("params") or {}),
            bbox_mm=dict(d["bbox_mm"]) if isinstance(d.get("bbox_mm"), dict) else None,
            locked=bool(d.get("locked", False)),
            note=str(d.get("note", "")),
        )


def _load_epcb(epcb_or_path: Any) -> Any:
    if isinstance(epcb_or_path, (str, Path)):
        from .eprj3_io import EpcbDocument

        p = Path(epcb_or_path)
        if p.is_dir() or p.suffix.lower() == ".eprj3":
            root = p.parent if p.is_file() else p
            cands = sorted(root.rglob("*.epcb2"))
            if not cands:
                raise FileNotFoundError(f"No .epcb2 found under {root}")
            p = max(cands, key=lambda x: x.stat().st_size)
        return EpcbDocument.load(p)
    return epcb_or_path


def build_board_snapshot(
    epcb_or_path: Any,
    grouped_components: dict[str, dict[str, Any]] | None = None,
    pcb_thickness_mm: float = 1.6,
) -> dict[str, Any]:
    """Capture a canonical JSON snapshot of board outline, mounting holes, and components."""
    doc = _load_epcb(epcb_or_path)
    if hasattr(doc, "get_board_outline_mm"):
        outline = doc.get_board_outline_mm()
        holes = doc.list_mounting_holes_mm() if hasattr(doc, "list_mounting_holes_mm") else []
        comps = doc.list_components() if hasattr(doc, "list_components") else []
    elif isinstance(doc, dict):
        outline = doc.get("outline_mm", doc.get("outline", []))
        holes = doc.get("mounting_holes_mm", doc.get("mounting_holes", []))
        comps = doc.get("components", {})
    else:
        outline, holes, comps = [], [], {}

    components: dict[str, dict[str, Any]] = {}
    if isinstance(comps, (list, tuple)):
        for c in comps:
            if not isinstance(c, dict):
                continue
            des = str(c.get("designator") or c.get("des") or c.get("name") or "").strip()
            if not des:
                continue
            components[des] = {
                "x_mm": _r3(c.get("x_mm", c.get("x", 0.0))),
                "y_mm": _r3(c.get("y_mm", c.get("y", 0.0))),
                "angle": _r3(c.get("rotation_deg", c.get("angle", c.get("rotation", 0.0)))),
                "layer_id": int(c.get("layer_id", c.get("layer", 1)) or 1),
                "footprint_name": str(c.get("footprint_name", c.get("footprint", "")) or ""),
                "height_mm": _r3(c.get("height_mm", c.get("height", 0.0))),
                "bbox_mm": c.get("bbox_mm"),
            }
    elif isinstance(comps, dict):
        for des, v in comps.items():
            if not isinstance(v, dict):
                continue
            components[str(des)] = {
                "x_mm": _r3(v.get("x_mm", v.get("x", 0.0))),
                "y_mm": _r3(v.get("y_mm", v.get("y", 0.0))),
                "angle": _r3(v.get("rotation_deg", v.get("angle", v.get("rotation", 0.0)))),
                "layer_id": int(v.get("layer_id", v.get("layer", 1)) or 1),
                "footprint_name": str(v.get("footprint_name", v.get("footprint", "")) or ""),
                "height_mm": _r3(v.get("height_mm", v.get("height", 0.0))),
                "bbox_mm": v.get("bbox_mm"),
            }

    if grouped_components:
        for des, info in grouped_components.items():
            if not isinstance(info, dict):
                continue
            cb = info.get("bbox") or info.get("bbox_mm")
            h_override = info.get("height_mm")
            if h_override is None and isinstance(cb, dict) and "max_z" in cb and "min_z" in cb:
                top_h = max(0.0, float(cb["max_z"]) - float(pcb_thickness_mm))
                bot_h = max(0.0, -float(cb["min_z"]))
                h_override = max(top_h, bot_h)
            if des in components:
                if h_override is not None:
                    components[des]["height_mm"] = _r3(h_override)
                if isinstance(cb, dict):
                    components[des]["bbox_mm"] = {k: _r3(val) for k, val in cb.items() if isinstance(val, (int, float))}
            elif isinstance(cb, dict) and "min_x" in cb:
                components[des] = {
                    "x_mm": _r3(0.5 * (float(cb["min_x"]) + float(cb["max_x"]))),
                    "y_mm": _r3(0.5 * (float(cb["min_y"]) + float(cb["max_y"]))),
                    "angle": 0.0,
                    "layer_id": 1 if float(cb.get("max_z", 0.0)) >= 0 else 2,
                    "footprint_name": "",
                    "height_mm": _r3(h_override or 0.0),
                    "bbox_mm": {k: _r3(val) for k, val in cb.items() if isinstance(val, (int, float))},
                }

    snap: dict[str, Any] = {
        "schema": "shell2eprj.snapshot.v1",
        "pcb_thickness_mm": _r3(pcb_thickness_mm),
        "outline_mm": _norm_outline(outline),
        "mounting_holes_mm": _norm_holes(holes),
        "components": components,
    }
    raw = json.dumps(snap, sort_keys=True, ensure_ascii=False, default=str)
    snap["snapshot_hash"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return snap


def build_feature_nodes(
    shell_res: dict[str, Any] | None,
    ports_info: dict[str, Any] | None,
    mounting_holes: list[dict[str, Any]] | None,
    outline_mm: list[Any] | None,
) -> list[FeatureNode]:
    """Build deterministic FeatureNodes for every shell feature."""
    nodes: list[FeatureNode] = []
    sres = shell_res if isinstance(shell_res, dict) else {}

    # 1. Base shell body
    body_params = {
        "outline_mm": _norm_outline(outline_mm),
        "process": sres.get("process", "fdm"),
        "wall_thickness_mm": sres.get("wall_thickness_mm"),
        "z_bounds_mm": sres.get("z_bounds_mm"),
    }
    body_node = FeatureNode(
        id="shell_body",
        kind="shell_body",
        owner="ECAD",
        params=body_params,
        bbox_mm=sres.get("bbox_mm") if isinstance(sres.get("bbox_mm"), dict) else None,
    )
    body_node.source_hash = body_node.compute_hash()
    nodes.append(body_node)

    # 2. Side wall port cutouts
    pinfo = ports_info if isinstance(ports_info, dict) else {}
    ports = pinfo.get("side_ports", pinfo.get("ports", {})) or []
    if isinstance(ports, dict):
        for des, info in sorted(ports.items()):
            fn = FeatureNode(
                id=f"port:{des}",
                kind="side_port",
                owner="ECAD",
                source_designator=str(des),
                params=dict(info or {}),
                bbox_mm=(info or {}).get("comp_bbox_mm") if isinstance(info, dict) else None,
            )
            fn.source_hash = fn.compute_hash()
            nodes.append(fn)
    elif isinstance(ports, list):
        for idx, p in enumerate(ports):
            if not isinstance(p, dict):
                continue
            des = str(p.get("designator") or p.get("des") or f"P{idx}")
            fn = FeatureNode(
                id=f"port:{des}",
                kind="side_port",
                owner="ECAD",
                source_designator=des,
                params={k: v for k, v in p.items() if k != "comp_bbox_mm"},
                bbox_mm=p.get("comp_bbox_mm") if isinstance(p.get("comp_bbox_mm"), dict) else None,
            )
            fn.source_hash = fn.compute_hash()
            nodes.append(fn)

    # 3. Top lid cutouts
    tops = pinfo.get("top_cutouts", pinfo.get("top", {})) or []
    if isinstance(tops, dict):
        for des, info in sorted(tops.items()):
            fn = FeatureNode(
                id=f"top:{des}",
                kind="top_cutout",
                owner="ECAD",
                source_designator=str(des),
                params=dict(info or {}),
            )
            fn.source_hash = fn.compute_hash()
            nodes.append(fn)
    elif isinstance(tops, list):
        for idx, t in enumerate(tops):
            if not isinstance(t, dict):
                continue
            des = str(t.get("designator") or t.get("des") or f"T{idx}")
            fn = FeatureNode(
                id=f"top:{des}",
                kind="top_cutout",
                owner="ECAD",
                source_designator=des,
                params=dict(t),
            )
            fn.source_hash = fn.compute_hash()
            nodes.append(fn)

    # 4. Mounting bosses
    for i, h in enumerate(mounting_holes or []):
        name = h.get("name") if isinstance(h, dict) else None
        idx = name if name else i
        fn = FeatureNode(
            id=f"boss:{idx}",
            kind="mounting_boss",
            owner="ECAD",
            params=dict(h) if isinstance(h, dict) else {"hole": h},
        )
        fn.source_hash = fn.compute_hash()
        nodes.append(fn)

    # 5. Ventilation grid & anti-fooling key
    vent = sres.get("vent_grid", sres.get("vent_count"))
    if vent:
        fn = FeatureNode(id="vent_grid", kind="vent_grid", owner="ECAD", params={"vent": vent})
        fn.source_hash = fn.compute_hash()
        nodes.append(fn)

    afk = sres.get("anti_fool_key")
    if afk:
        fn = FeatureNode(id="anti_fool_key", kind="anti_fool_key", owner="ECAD", params={"afk": afk})
        fn.source_hash = fn.compute_hash()
        nodes.append(fn)

    return nodes


def compute_semantic_diff(
    before_snap: dict[str, Any] | None,
    after_snap: dict[str, Any] | None,
    *,
    move_tol_mm: float = 0.05,
    angle_tol_deg: float = 0.5,
    height_tol_mm: float = 0.05,
) -> dict[str, Any]:
    """Compute 5-class semantic ECAD ECO diff: Add / Move / Delete / Rotate / Height."""
    b_snap = before_snap or {}
    a_snap = after_snap or {}
    before_comps = b_snap.get("components", {}) or {}
    after_comps = a_snap.get("components", {}) or {}

    added: list[str] = []
    deleted: list[str] = []
    moved: list[dict[str, Any]] = []
    rotated: list[dict[str, Any]] = []
    height: list[dict[str, Any]] = []
    footprint_changed: list[dict[str, Any]] = []

    for des in sorted(set(before_comps) | set(after_comps)):
        if des in before_comps and des not in after_comps:
            deleted.append(des)
            continue
        if des not in before_comps and des in after_comps:
            added.append(des)
            continue
        b = before_comps[des]
        a = after_comps[des]
        dx = round(float(a.get("x_mm", 0.0)) - float(b.get("x_mm", 0.0)), 4)
        dy = round(float(a.get("y_mm", 0.0)) - float(b.get("y_mm", 0.0)), 4)
        if abs(dx) > move_tol_mm or abs(dy) > move_tol_mm:
            moved.append({"designator": des, "dx_mm": dx, "dy_mm": dy})
        da = float(a.get("angle", 0.0)) - float(b.get("angle", 0.0))
        while da > 180.0:
            da -= 360.0
        while da < -180.0:
            da += 360.0
        if abs(da) > angle_tol_deg:
            rotated.append({"designator": des, "d_angle_deg": round(da, 3)})
        bh = float(b.get("height_mm", 0.0))
        ah = float(a.get("height_mm", 0.0))
        dh = round(ah - bh, 4)
        if abs(dh) > height_tol_mm:
            height.append({"designator": des, "before_h_mm": bh, "after_h_mm": ah, "dh_mm": dh})
        bfp = str(b.get("footprint_name") or "").strip()
        afp = str(a.get("footprint_name") or "").strip()
        if bfp != afp:
            footprint_changed.append({"designator": des, "before_fp": bfp, "after_fp": afp})

    b_outline = _norm_outline(b_snap.get("outline_mm"))
    a_outline = _norm_outline(a_snap.get("outline_mm"))
    outline_changed = not _outlines_equal(b_outline, a_outline, tol_mm=move_tol_mm)

    b_holes = _norm_holes(b_snap.get("mounting_holes_mm"))
    a_holes = _norm_holes(a_snap.get("mounting_holes_mm"))
    holes_changed = not _holes_equal(b_holes, a_holes, tol_mm=move_tol_mm)

    before_max_h = max((float(c.get("height_mm", 0.0)) for c in before_comps.values()), default=0.0)
    after_max_h = max((float(c.get("height_mm", 0.0)) for c in after_comps.values()), default=0.0)
    max_height_increased = after_max_h > before_max_h + height_tol_mm

    # Moving a connector along the same PCB edge (including curved edges) does NOT expand outer overhang
    # beyond the shell's built-in XY clearance (>=0.35mm).
    before_ov = _max_overhang_outside(before_comps, b_outline)
    after_ov = _max_overhang_outside(after_comps, a_outline)
    outer_overhang_expanded = (after_ov > before_ov + max(0.35, move_tol_mm)) if (b_outline and a_outline) else False

    affected = sorted(
        set(added)
        | set(deleted)
        | {m["designator"] for m in moved}
        | {r["designator"] for r in rotated}
        | {h["designator"] for h in height}
        | {f["designator"] for f in footprint_changed}
    )

    fallback_reasons: list[str] = []
    if outline_changed:
        fallback_reasons.append("outline_changed")
    if holes_changed:
        fallback_reasons.append("holes_changed")
    if max_height_increased:
        fallback_reasons.append("max_height_increased")
    if outer_overhang_expanded:
        fallback_reasons.append("outer_overhang_expanded")
    if rotated:
        fallback_reasons.append("component_rotated_non_translation")
    if footprint_changed:
        fallback_reasons.append("footprint_changed_non_translation")

    requires_rebuild = bool(fallback_reasons)

    return {
        "Add": added,
        "Move": moved,
        "Delete": deleted,
        "Rotate": rotated,
        "Height": height,
        "FootprintChanged": footprint_changed,
        "outline_changed": outline_changed,
        "holes_changed": holes_changed,
        "max_height_increased": max_height_increased,
        "outer_overhang_expanded": outer_overhang_expanded,
        "affected_designators": affected,
        "requires_base_shell_rebuild": requires_rebuild,
        "fallback_reasons": fallback_reasons,
    }


class ShellLockFile:
    def __init__(self) -> None:
        self.schema = "shell2eprj.lock.v1"
        self.snapshot: dict[str, Any] | None = None
        self.features: dict[str, FeatureNode] = {}
        self.history: list[dict[str, Any]] = []

    @classmethod
    def from_nodes(cls, snapshot: dict[str, Any] | None, nodes: list[FeatureNode]) -> "ShellLockFile":
        obj = cls()
        obj.snapshot = snapshot
        for n in nodes:
            obj.features[n.id] = n
        return obj

    def lock_feature(self, feature_id: str, owner: str = "MCAD", note: str = "") -> bool:
        if feature_id in self.features:
            self.features[feature_id].owner = owner
            self.features[feature_id].locked = True
            self.features[feature_id].note = note
            return True
        return False

    def unlock_feature(self, feature_id: str) -> bool:
        if feature_id in self.features:
            self.features[feature_id].locked = False
            self.features[feature_id].owner = "ECAD"
            return True
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "snapshot": self.snapshot,
            "features": {k: v.to_dict() for k, v in self.features.items()},
            "history": self.history,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ShellLockFile":
        obj = cls()
        obj.schema = str(d.get("schema", "shell2eprj.lock.v1"))
        obj.snapshot = d.get("snapshot")
        obj.features = {k: FeatureNode.from_dict(v) for k, v in (d.get("features") or {}).items()}
        obj.history = list(d.get("history") or [])
        return obj

    def save(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return p

    @classmethod
    def load(cls, path: str | Path) -> "ShellLockFile":
        d = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return cls.from_dict(d)


def _node_designator(node: FeatureNode) -> str | None:
    if node.source_designator:
        return node.source_designator
    if ":" in node.id:
        prefix, rest = node.id.split(":", 1)
        if prefix in ("port", "top"):
            return rest
    return None


def arbitrate_eco(
    lock_file: ShellLockFile,
    eco_diff: dict[str, Any],
    proposed_nodes: list[FeatureNode],
) -> dict[str, Any]:
    """Arbitrate ECAD proposed feature updates against MCAD ownership locks."""
    affected = set(eco_diff.get("affected_designators") or [])
    deleted_des = set(eco_diff.get("Delete") or [])
    requires_base = bool(eco_diff.get("requires_base_shell_rebuild"))
    proposed_map = {n.id: n for n in proposed_nodes}
    results: list[dict[str, Any]] = []

    for fid, old_node in lock_file.features.items():
        proposed = proposed_map.get(fid)
        old_hash = old_node.source_hash or old_node.compute_hash()
        prop_hash = (proposed.source_hash or proposed.compute_hash()) if proposed is not None else ""

        des = _node_designator(old_node)
        is_affected = (
            (des is not None and des in affected)
            or (fid in affected)
            or (fid == "shell_body" and requires_base)
            or (old_node.kind == "mounting_boss" and bool(eco_diff.get("holes_changed")))
        )

        # Unchanged hash & not deleted -> bit-for-bit reuse
        if proposed is not None and prop_hash == old_hash and prop_hash != "":
            results.append({"feature_id": fid, "status": "unchanged_reused", "change_kind": "none", "node": old_node})
            continue

        if not is_affected and proposed is not None:
            results.append({"feature_id": fid, "status": "unchanged_reused", "change_kind": "none", "node": old_node})
            continue

        if proposed is None and not is_affected and (des not in deleted_des):
            results.append({"feature_id": fid, "status": "unchanged_reused", "change_kind": "none", "node": old_node})
            continue

        locked = (old_node.owner == "MCAD") or old_node.locked
        change_kind = "delete" if proposed is None else "modify"
        if locked:
            results.append({
                "feature_id": fid,
                "status": "pending_mcad_approval",
                "change_kind": change_kind,
                "owner": old_node.owner,
                "note": old_node.note,
                "locked_params": dict(old_node.params),
                "proposed_params": dict(proposed.params) if proposed is not None else {},
                "node": old_node,
            })
        else:
            if proposed is None:
                results.append({"feature_id": fid, "status": "auto_deleted", "change_kind": "delete", "node": None})
            else:
                results.append({"feature_id": fid, "status": "auto_accepted", "change_kind": "modify", "node": proposed})

    for pid, pn in proposed_map.items():
        if pid not in lock_file.features:
            results.append({"feature_id": pid, "status": "auto_accepted", "change_kind": "add", "node": pn})

    return {
        "requires_base_shell_rebuild": requires_base,
        "decisions_pending": [r["feature_id"] for r in results if r["status"] == "pending_mcad_approval"],
        "auto_accepted": [r["feature_id"] for r in results if r["status"] == "auto_accepted"],
        "unchanged_reused": [r["feature_id"] for r in results if r["status"] == "unchanged_reused"],
        "items": results,
    }


def resolve_arbitration(
    arb: dict[str, Any],
    lock_file: ShellLockFile,
    decisions: dict[str, str] | None = None,
    *,
    after_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Apply MCAD accept/reject decisions to build the merged node list and next lock file."""
    decisions = decisions or {}
    merged: dict[str, FeatureNode] = {}
    changelog: list[dict[str, Any]] = []
    new_lock = ShellLockFile.from_dict(lock_file.to_dict())
    if after_snapshot is not None:
        new_lock.snapshot = after_snapshot

    for item in arb.get("items") or []:
        fid = item["feature_id"]
        status = item["status"]
        node = item.get("node")

        if status == "pending_mcad_approval":
            dec = str(decisions.get(fid, "reject")).lower().strip()
            old_node = lock_file.features[fid]
            if dec == "accept":
                if item.get("change_kind") == "delete":
                    new_lock.features.pop(fid, None)
                    changelog.append({"feature_id": fid, "action": "accepted_delete"})
                else:
                    new_node = FeatureNode.from_dict(old_node.to_dict())
                    new_node.params = dict(item.get("proposed_params") or old_node.params)
                    new_node.source_hash = new_node.compute_hash()
                    new_node.owner = old_node.owner
                    new_node.locked = old_node.locked
                    merged[fid] = new_node
                    new_lock.features[fid] = new_node
                    changelog.append({"feature_id": fid, "action": "accepted", "params": new_node.params})
            else:
                merged[fid] = old_node
                new_lock.features[fid] = old_node
                changelog.append({"feature_id": fid, "action": "rejected", "params": old_node.params})
        elif status == "auto_deleted":
            new_lock.features.pop(fid, None)
            changelog.append({"feature_id": fid, "action": "auto_deleted"})
        elif node is not None:
            merged[fid] = node
            new_lock.features[fid] = node
            if status == "auto_accepted":
                changelog.append({"feature_id": fid, "action": "auto_accepted", "change_kind": item.get("change_kind", "modify")})

    entry = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "changes": changelog,
    }
    new_lock.history = list(lock_file.history) + [entry]
    return {
        "merged_nodes": list(merged.values()),
        "lock_file": new_lock,
        "changelog_entry": entry,
    }


def summarize_arbitration(arb: dict[str, Any]) -> dict[str, Any]:
    """Return a compact JSON-serializable summary of arbitration (safe for <2KB receipts)."""
    return {
        "requires_base_rebuild": bool(arb.get("requires_base_shell_rebuild")),
        "pending_mcad": list(arb.get("decisions_pending") or []),
        "auto_accepted": list(arb.get("auto_accepted") or []),
        "reused_count": len(arb.get("unchanged_reused") or []),
    }
