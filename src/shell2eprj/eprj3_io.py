"""读写嘉立创 EDA 专业版工程（.eprj3）与 PCB 文档（.epcb2）。

.epcb2 每行形如  <header json>||<body json>|  ，行尾是 "|"，文件以 "|\n" 结束。
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

MIL_TO_MM = 0.0254
MM_TO_MIL = 1.0 / 0.0254

BOARD_OUTLINE_LAYER = 11
DOCUMENT_LAYER = 12
DOCHEAD = "DOCHEAD"


def mm_to_mil(v: float, ndigits: int = 4) -> float:
    return round(float(v) * MM_TO_MIL, ndigits)


def mil_to_mm(v: float, ndigits: int = 4) -> float:
    return round(float(v) * MIL_TO_MM, ndigits)


def clone_eprj3_project(
    src_dir: Path, dst_dir: Path, new_name: str | None = None
) -> tuple[Path, Path]:
    """复制一个 .eprj3 工程目录，改名并同步 JSON 里的 name 字段。"""
    src_dir, dst_dir = Path(src_dir), Path(dst_dir)
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)

    name = new_name or dst_dir.name
    eprj3_files = sorted(dst_dir.glob("*.eprj3"))
    if not eprj3_files:
        raise FileNotFoundError(f"没有在 {dst_dir} 找到 .eprj3 文件")

    old = eprj3_files[0]
    eprj3_path = dst_dir / f"{name}.eprj3"
    if old.name != eprj3_path.name:
        if eprj3_path.exists():
            eprj3_path.unlink()
        old.rename(eprj3_path)

    data = json.loads(eprj3_path.read_text(encoding="utf-8-sig"))
    data["name"] = name
    eprj3_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )

    pcbs = sorted(dst_dir.rglob("PCB1.epcb2")) or sorted(dst_dir.rglob("*.epcb2"))
    if not pcbs:
        raise FileNotFoundError(f"没有在 {dst_dir} 找到 .epcb2 文件")
    return eprj3_path, pcbs[0]


class EpcbDocument:
    """一个 .epcb2 文档：按行保存 (header, body) 或原样行。"""

    def __init__(self) -> None:
        # 每项为 ("rec", header, body) 或 ("raw", text)
        self.records: list[tuple] = []
        self.pcb_start_idx = 0
        self.max_ticket = 0
        self.path: Path | None = None

    # ---------- 基础 ----------
    @classmethod
    def load(cls, epcb_path: Path) -> "EpcbDocument":
        doc = cls()
        doc.path = Path(epcb_path)
        text = doc.path.read_text(encoding="utf-8-sig")
        for line in text.splitlines():
            if not line.strip():
                continue
            if "||" in line:
                left, right = line.split("||", 1)
                header = json.loads(left)
                ticket = header.get("ticket")
                if isinstance(ticket, int) and ticket > doc.max_ticket:
                    doc.max_ticket = ticket
                body_raw = right.rstrip("|").strip()
                if not body_raw:
                    # JLCEDA tombstone/deleted record (e.g. header|||): preserve verbatim for lossless round-trip
                    doc.records.append(("raw", line))
                    continue
                body = json.loads(body_raw)
                doc.records.append(("rec", header, body))
                if header.get("type") == DOCHEAD and isinstance(body, dict) and body.get("docType") == "PCB":
                    doc.pcb_start_idx = len(doc.records) - 1
            else:
                doc.records.append(("raw", line))
        return doc

    def _recs(self, start: int = 0):
        for i in range(start, len(self.records)):
            item = self.records[i]
            if item[0] == "rec":
                yield i, item[1], item[2]

    def _drop(self, keep: callable) -> None:
        self.records = [it for i, it in enumerate(self.records) if keep(i, it)]

    def _add(self, rtype: str, body: dict, ident: str | None = None) -> dict:
        header = {"type": rtype, "ticket": self.next_ticket()}
        header["id"] = ident if ident is not None else self.new_id()
        self.records.append(("rec", header, body))
        return header

    def next_ticket(self) -> int:
        self.max_ticket += 1
        return self.max_ticket

    def new_id(self) -> str:
        return uuid.uuid4().hex[:16]

    # ---------- 保存 ----------
    def save(self, out_path: Path | None = None) -> Path:
        out = Path(out_path) if out_path else self.path
        if out is None:
            raise ValueError("没有指定输出路径")
        lines = []
        for item in self.records:
            if item[0] == "raw":
                lines.append(item[1])
            else:
                h, b = item[1], item[2]
                hs = json.dumps(h, ensure_ascii=False, separators=(",", ":"))
                bs = json.dumps(b, ensure_ascii=False, separators=(",", ":"))
                lines.append(f"{hs}||{bs}|")
        out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        return out

    # ---------- 板框 ----------
    def get_board_outline_mm(self) -> list[tuple[float, float]]:
        for _i, h, b in self._recs(self.pcb_start_idx):
            if h.get("type") == "POLY" and b.get("layerId") == BOARD_OUTLINE_LAYER:
                return self._path_to_points_mm(b.get("path") or [])
        return []

    @staticmethod
    def _sample_arc_mm(
        p0: tuple[float, float], p1: tuple[float, float], sweep_deg: float
    ) -> list[tuple[float, float]]:
        """Sample intermediate points along a JLCEDA ARC segment from p0 to p1 with sweep angle (deg)."""
        if abs(sweep_deg) < 1e-3 or abs(sweep_deg) >= 359.9:
            return [p1]
        x0, y0 = p0
        x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        chord = math.hypot(dx, dy)
        if chord < 1e-6:
            return [p1]
        rad = math.radians(sweep_deg)
        half = 0.5 * abs(rad)
        sin_h = math.sin(half)
        if abs(sin_h) < 1e-6:
            return [p1]
        r = chord / (2.0 * sin_h)
        h_dist = r * math.cos(half)
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        # Unit normal to chord pointing left of p0->p1
        nx, ny = -dy / chord, dx / chord
        # Positive sweep (CCW) puts center to the left when sweep < 180, right when sweep > 180
        sign = 1.0 if sweep_deg > 0 else -1.0
        if abs(sweep_deg) > 180.0:
            sign = -sign
        cx = mx + sign * h_dist * nx
        cy = my + sign * h_dist * ny
        a0 = math.atan2(y0 - cy, x0 - cx)
        steps = max(2, int(math.ceil(abs(sweep_deg) / 12.0)))
        pts: list[tuple[float, float]] = []
        for k in range(1, steps):
            ang = a0 + rad * (k / steps)
            pts.append((round(cx + r * math.cos(ang), 4), round(cy + r * math.sin(ang), 4)))
        pts.append(p1)
        return pts

    @classmethod
    def _path_to_points_mm(cls, path: list) -> list[tuple[float, float]]:
        """Parse JLCEDA Pro POLY path (`R`, `CIRCLE`, `L`, `ARC`) into ordered 2D mm vertices."""
        if not path:
            return []
        # 1. Rectangle / Rounded-Rectangle primitive: ["R", x, y, w, h, angle_deg, corner_r]
        if isinstance(path[0], str) and path[0].upper() == "R" and len(path) >= 5:
            x = mil_to_mm(float(path[1]))
            y = mil_to_mm(float(path[2]))
            w = mil_to_mm(float(path[3]))
            h = mil_to_mm(float(path[4]))
            ang = float(path[5]) if len(path) >= 6 and isinstance(path[5], (int, float)) else 0.0
            r = mil_to_mm(float(path[6])) if len(path) >= 7 and isinstance(path[6], (int, float)) else 0.0
            r = max(0.0, min(r, 0.49 * min(abs(w), abs(h))))
            # JLCEDA R: top-left (x, y), width +w right, height -h down
            x0, x1 = min(x, x + w), max(x, x + w)
            y0, y1 = min(y, y - h), max(y, y - h)
            if r > 0.05:
                raw_pts: list[tuple[float, float]] = []
                corners = [
                    (x1 - r, y0 + r, -math.pi / 2, 0.0),
                    (x1 - r, y1 - r, 0.0, math.pi / 2),
                    (x0 + r, y1 - r, math.pi / 2, math.pi),
                    (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
                ]
                for cx, cy, a0, a1 in corners:
                    for k in range(5):
                        a = a0 + (a1 - a0) * (k / 4.0)
                        raw_pts.append((round(cx + r * math.cos(a), 4), round(cy + r * math.sin(a), 4)))
            else:
                raw_pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            if abs(ang) > 1e-4:
                rad = math.radians(ang)
                ca, sa = math.cos(rad), math.sin(rad)
                rot_pts = []
                for px, py in raw_pts:
                    rx = x + (px - x) * ca - (py - y) * sa
                    ry = y + (px - x) * sa + (py - y) * ca
                    rot_pts.append((round(rx, 4), round(ry, 4)))
                raw_pts = rot_pts
            return raw_pts

        # 2. Circle primitive: ["CIRCLE", cx, cy, r]
        if isinstance(path[0], str) and path[0].upper() == "CIRCLE" and len(path) >= 4:
            cx, cy, cr = mil_to_mm(float(path[1])), mil_to_mm(float(path[2])), mil_to_mm(float(path[3]))
            return [
                (round(cx + cr * math.cos(2.0 * math.pi * k / 64), 4), round(cy + cr * math.sin(2.0 * math.pi * k / 64), 4))
                for k in range(64)
            ]

        # 3. General L / ARC path: [x0, y0, "L", x1, y1, ..., "ARC", sweep_deg, x2, y2, ...]
        pts: list[tuple[float, float]] = []
        i = 0
        while i < len(path):
            tok = path[i]
            if isinstance(tok, str):
                cmd = tok.upper()
                if cmd == "ARC" and i + 3 < len(path) and all(
                    isinstance(path[i + k], (int, float)) for k in (1, 2, 3)
                ):
                    sweep_deg = float(path[i + 1])
                    p1 = (mil_to_mm(path[i + 2]), mil_to_mm(path[i + 3]))
                    if pts:
                        pts.extend(cls._sample_arc_mm(pts[-1], p1, sweep_deg))
                    else:
                        pts.append(p1)
                    i += 4
                    continue
                i += 1
                continue
            if i + 1 < len(path) and isinstance(tok, (int, float)) and isinstance(path[i + 1], (int, float)):
                pts.append((mil_to_mm(tok), mil_to_mm(path[i + 1])))
                i += 2
            else:
                i += 1
        return pts

    def list_mounting_holes_mm(self, min_diameter_mm: float = 1.8, max_diameter_mm: float = 6.5) -> list[dict]:
        """Extract mechanical mounting holes (PAD/HOLE records with hole diameter >= 1.8mm) in mm."""
        holes: list[dict] = []
        seen: list[tuple[float, float]] = []
        for _i, h, b in self._recs(self.pcb_start_idx):
            t = h.get("type")
            if t not in ("PAD", "HOLE") or not isinstance(b, dict):
                continue
            cx_raw = b.get("centerX") if b.get("centerX") is not None else b.get("x")
            cy_raw = b.get("centerY") if b.get("centerY") is not None else b.get("y")
            if cx_raw is None or cy_raw is None:
                continue
            hd_mil = 0.0
            hole_obj = b.get("hole")
            if isinstance(hole_obj, dict):
                hd_mil = max(float(hole_obj.get("width") or 0.0), float(hole_obj.get("height") or 0.0))
            elif isinstance(hole_obj, list) and len(hole_obj) >= 2 and isinstance(hole_obj[1], (int, float)):
                hd_mil = float(hole_obj[1])
            elif b.get("holeDiameter") or b.get("diameter"):
                hd_mil = float(b.get("holeDiameter") or b.get("diameter") or 0.0)
            dia_mm = mil_to_mm(hd_mil)
            if not (min_diameter_mm <= dia_mm <= max_diameter_mm):
                continue
            x_mm, y_mm = mil_to_mm(float(cx_raw)), mil_to_mm(float(cy_raw))
            if any(math.hypot(x_mm - sx, y_mm - sy) < 0.5 for sx, sy in seen):
                continue
            seen.append((x_mm, y_mm))
            holes.append({
                "x_mm": x_mm,
                "y_mm": y_mm,
                "diameter_mm": round(dia_mm, 3),
                "name": str(b.get("num") or h.get("id") or f"MH{len(holes) + 1}"),
            })
        return holes

    @staticmethod
    def _points_to_path_mil(points_mm: list[tuple[float, float]]) -> list:
        if not points_mm:
            return []
        path: list = [mm_to_mil(points_mm[0][0]), mm_to_mil(points_mm[0][1])]
        if len(points_mm) > 1:
            path.append("L")
            for x, y in points_mm[1:]:
                path.extend([mm_to_mil(x), mm_to_mil(y)])
        return path

    def set_board_outline_mm(
        self,
        points_mm: list[tuple[float, float]],
        width_mil: float = 10.0,
        locked: bool = True,
        ident: str | None = None,
    ) -> str:
        pts = [(float(x), float(y)) for x, y in points_mm]
        if len(pts) >= 2:
            (x0, y0), (x1, y1) = pts[0], pts[-1]
            if ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 > 1e-4:
                pts.append((x0, y0))
        start = self.pcb_start_idx
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (
                i > start
                and it[0] == "rec"
                and it[1].get("type") == "POLY"
                and it[2].get("layerId") == BOARD_OUTLINE_LAYER
            )
        ]
        body = {
            "partitionId": "",
            "groupId": 0,
            "netName": "",
            "layerId": BOARD_OUTLINE_LAYER,
            "width": width_mil,
            "path": self._points_to_path_mil(pts),
            "locked": locked,
            "zIndex": -1,
            "specialColor": None,
            "polyType": "NORMAL",
        }
        header = self._add("POLY", body, ident=ident)
        return header["id"]

    def add_mounting_hole_mm(
        self,
        x_mm: float,
        y_mm: float,
        diameter_mm: float = 3.2,
        *,
        pad_diameter_mm: float | None = None,
        plated: bool = False,
        num: str | None = None,
        id_prefix: str = "s2e_v3_mh_",
    ) -> dict[str, Any]:
        """Write an idempotent native JLCEDA multi-layer mounting hole PAD record in mm."""
        x_val = round(float(x_mm), 3)
        y_val = round(float(y_mm), 3)
        dia_val = max(0.5, float(diameter_mm))
        pad_val = max(dia_val, float(pad_diameter_mm)) if pad_diameter_mm is not None else dia_val
        dia_mil = mm_to_mil(dia_val)
        pad_mil = mm_to_mil(pad_val)
        tag = re.sub(r"[^0-9A-Za-z_]+", "_", str(num or "")).strip("_")[:10]
        hshort = hashlib.sha1(f"{x_val:.3f}:{y_val:.3f}:{dia_val:.3f}".encode("utf-8")).hexdigest()[:6]
        hole_id = f"{id_prefix}{tag}_{hshort}" if tag else f"{id_prefix}{hshort}"

        start = self.pcb_start_idx
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (i > start and it[0] == "rec" and str(it[1].get("id") or "") == hole_id)
        ]
        self._add(
            "PAD",
            {
                "partitionId": "",
                "groupId": 0,
                "netName": "",
                "layerId": 12,
                "num": str(num or "MH"),
                "centerX": mm_to_mil(x_val),
                "centerY": mm_to_mil(y_val),
                "padAngle": 0,
                "hole": {"holeType": "ROUND", "width": dia_mil, "height": dia_mil},
                "defaultPad": {"padType": "ELLIPSE", "width": pad_mil, "height": pad_mil},
                "specialPad": [],
                "padOffsetX": 0,
                "padOffsetY": 0,
                "relativeAngle": 0,
                "plated": bool(plated),
                "padType": "NORMAL",
                "topSolderExpansion": None,
                "bottomSolderExpansion": None,
                "topPasteExpansion": None,
                "bottomPasteExpansion": None,
                "locked": False,
                "zIndex": -1,
                "connectMode": None,
                "spokeSpace": None,
                "spokeWidth": None,
                "spokeAngle": None,
                "unusedInnerLayers": [],
                "padLen": 0,
            },
            ident=hole_id,
        )
        return {"hole_id": hole_id, "x_mm": x_val, "y_mm": y_val, "diameter_mm": round(dia_val, 3)}

    # ---------- 缺口 ----------
    def _demote_conflicting_footprint_outlines(self) -> int:
        """Move footprint-scoped layer 11 (BoardOutline) helper lines to layer 12 (Document)
        once the main PCB board outline explicitly cuts the edge notch, preventing duplicate
        BoardOutline double-cut slivers in Gerber/3D export.
        """
        in_footprint = False
        moved = 0
        for i in range(self.pcb_start_idx):
            item = self.records[i]
            if item[0] != "rec":
                continue
            h, b = item[1], item[2]
            if h.get("type") == DOCHEAD:
                in_footprint = b.get("docType") == "FOOTPRINT"
                continue
            if in_footprint and h.get("type") == "POLY" and b.get("layerId") == BOARD_OUTLINE_LAYER:
                b["layerId"] = 12  # Document layer: preserve visual reference without double-cutting PCB
                moved += 1
        return moved

    def cut_edge_notch_mm(
        self,
        edge: str,
        center_mm: float,
        span_mm: float,
        depth_mm: float,
        clearance_mm: float = 0.25,
        demote_footprint_outline: bool = True,
    ) -> list[tuple[float, float]]:
        outline = self.get_board_outline_mm()
        if not outline:
            raise ValueError("当前文档没有板框，无法切缺口")
        xs = [p[0] for p in outline]
        ys = [p[1] for p in outline]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        c = float(center_mm)
        hs = span_mm / 2.0 + clearance_mm
        dp = depth_mm + clearance_mm

        if edge == "left":
            pts = [
                (x0, y0), (x1, y0), (x1, y1), (x0, y1),
                (x0, c + hs), (x0 + dp, c + hs), (x0 + dp, c - hs), (x0, c - hs),
            ]
        elif edge == "right":
            pts = [
                (x0, y0), (x1, y0),
                (x1, c - hs), (x1 - dp, c - hs), (x1 - dp, c + hs), (x1, c + hs),
                (x1, y1), (x0, y1),
            ]
        elif edge == "bottom":
            pts = [
                (x0, y0), (c - hs, y0), (c - hs, y0 + dp), (c + hs, y0 + dp), (c + hs, y0),
                (x1, y0), (x1, y1), (x0, y1),
            ]
        elif edge == "top":
            pts = [
                (x0, y0), (x1, y0), (x1, y1),
                (c + hs, y1), (c + hs, y1 - dp), (c - hs, y1 - dp), (c - hs, y1),
                (x0, y1),
            ]
        else:
            raise ValueError(f"不支持的边：{edge}")

        pts.append(pts[0])
        self.set_board_outline_mm(pts)
        if demote_footprint_outline:
            self._demote_conflicting_footprint_outlines()
        return pts

    # ---------- 封装库与器件 ----------
    @staticmethod
    def _infer_footprint_size_mm(fp_name: str) -> tuple[float, float]:
        """Fallback footprint XY size (mm) from standard package naming if geometry is empty."""
        name = str(fp_name or "")
        m_lw = re.search(r"L(\d+(?:\.\d+)?)\s*[-_xX]\s*W(\d+(?:\.\d+)?)", name)
        if m_lw:
            return round(float(m_lw.group(1)), 3), round(float(m_lw.group(2)), 3)
        for code, dims in (
            ("0201", (0.6, 0.3)),
            ("0402", (1.0, 0.5)),
            ("0603", (1.6, 0.8)),
            ("0805", (2.0, 1.25)),
            ("1206", (3.2, 1.6)),
            ("1210", (3.2, 2.5)),
            ("2512", (6.3, 3.2)),
            ("SOT-23", (2.9, 1.6)),
            ("USB-C", (9.0, 7.5)),
            ("TYPE-C", (9.0, 7.5)),
        ):
            if code in name.upper():
                return dims
        return (2.0, 2.0)

    def _extract_footprint_catalog(self) -> dict[str, dict]:
        """Extract local XY bounding boxes and 3D model hints for embedded FOOTPRINT definitions."""
        catalog: dict[str, dict] = {}
        cur_uuid: str | None = None
        cur_is_fp = False
        cur_pts: list[tuple[float, float]] = []
        cur_name = ""
        cur_model3d_attr: str | None = None
        cur_model3d_fmt: str = "unknown"

        def _flush() -> None:
            if not cur_uuid or not cur_is_fp:
                return
            if cur_pts:
                xs = [p[0] for p in cur_pts]
                ys = [p[1] for p in cur_pts]
                w_mm = round(max(0.4, max(xs) - min(xs)), 3)
                l_mm = round(max(0.4, max(ys) - min(ys)), 3)
            else:
                w_mm, l_mm = self._infer_footprint_size_mm(cur_name)
            catalog[cur_uuid] = {
                "uuid": cur_uuid,
                "name": cur_name,
                "width_mm": w_mm,
                "length_mm": l_mm,
                "model3d_attr": cur_model3d_attr,
                "model3d_format": cur_model3d_fmt,
            }

        for i in range(self.pcb_start_idx):
            item = self.records[i]
            if item[0] != "rec":
                continue
            h, b = item[1], item[2]
            t = h.get("type")
            if t == DOCHEAD:
                _flush()
                cur_is_fp = isinstance(b, dict) and b.get("docType") == "FOOTPRINT"
                cur_uuid = str(b.get("uuid") or "") if cur_is_fp else None
                cur_pts = []
                cur_name = ""
                cur_model3d_attr = None
                cur_model3d_fmt = "unknown"
                continue
            if not cur_is_fp or not isinstance(b, dict):
                continue
            if t == "META" and b.get("title") and not cur_name:
                cur_name = str(b.get("title"))
            elif t == "ATTR":
                k = str(b.get("key") or "")
                v = b.get("value")
                if k in ("Footprint", "Name") and v:
                    cur_name = str(v)
                elif "3d" in k.lower() or "model" in k.lower():
                    sv = str(v or "").strip()
                    cur_model3d_attr = sv
                    low = sv.lower()
                    if not sv or low in ("none", "null", "false"):
                        cur_model3d_fmt = "none"
                    elif any(ext in low for ext in (".obj", ".wrl", "mesh")):
                        cur_model3d_fmt = "mesh"
                    else:
                        cur_model3d_fmt = "step"
            elif t == "PAD":
                x = float(b.get("x") or 0.0)
                y = float(b.get("y") or 0.0)
                shape = b.get("shape")
                pw = ph = 20.0
                if isinstance(shape, list) and len(shape) >= 3:
                    nums = [float(v) for v in shape[1:] if isinstance(v, (int, float))]
                    if len(nums) >= 2:
                        pw, ph = nums[0], nums[1]
                    elif len(nums) == 1:
                        pw = ph = nums[0]
                cur_pts.append((mil_to_mm(x - pw * 0.5), mil_to_mm(y - ph * 0.5)))
                cur_pts.append((mil_to_mm(x + pw * 0.5), mil_to_mm(y + ph * 0.5)))
            elif t in ("POLY", "FILL") and isinstance(b.get("path"), list):
                for px, py in self._path_to_points_mm(b["path"]):
                    cur_pts.append((px, py))
            elif t == "RECT":
                rx, ry = float(b.get("x") or 0.0), float(b.get("y") or 0.0)
                rw, rh = float(b.get("width") or 0.0), float(b.get("height") or 0.0)
                cur_pts.append((mil_to_mm(rx), mil_to_mm(ry)))
                cur_pts.append((mil_to_mm(rx + rw), mil_to_mm(ry + rh)))
        _flush()
        return catalog

    def list_components(self) -> list[dict]:
        attrs_by_parent: dict[str, dict[str, Any]] = {}
        comps: list[tuple[dict, dict]] = []
        for _i, h, b in self._recs(self.pcb_start_idx):
            t = h.get("type")
            if t == "COMPONENT":
                comps.append((h, b))
            elif t == "ATTR":
                pid = b.get("parentId")
                k = b.get("key")
                if pid is not None and k is not None:
                    attrs_by_parent.setdefault(str(pid), {})[str(k)] = b.get("value")

        fp_cat = self._extract_footprint_catalog()
        out = []
        for h, b in comps:
            cid = h.get("id")
            pa = attrs_by_parent.get(str(cid), {})
            comp_attrs = b.get("attrs") if isinstance(b.get("attrs"), dict) else {}
            fp_uuid = str(pa.get("Footprint") or "")
            fp_info = fp_cat.get(fp_uuid, {})
            fp_name = str(fp_info.get("name") or pa.get("FootprintName") or "")
            angle = float(b.get("angle", 0) or 0)
            w_raw = float(fp_info.get("width_mm") or 2.0)
            l_raw = float(fp_info.get("length_mm") or 2.0)
            rad = math.radians(angle % 360.0)
            c_a, s_a = abs(math.cos(rad)), abs(math.sin(rad))
            fp_w_rot = round(w_raw * c_a + l_raw * s_a, 3)
            fp_l_rot = round(w_raw * s_a + l_raw * c_a, 3)

            # Inspect explicit 3D model markers on component or footprint attributes
            m3d_val = (
                pa.get("3D Model")
                or comp_attrs.get("3D Model")
                or comp_attrs.get("Shell2Eprj Model3D")
                or fp_info.get("model3d_attr")
            )
            m3d_fmt = str(
                comp_attrs.get("Shell2Eprj Model3D Format")
                or fp_info.get("model3d_format")
                or "unknown"
            ).lower()
            if m3d_val is not None:
                sv = str(m3d_val).strip().lower()
                if not sv or sv in ("none", "null", "false", "removed"):
                    model3d_present: bool | None = False
                    m3d_fmt = "none"
                elif any(ext in sv for ext in (".obj", ".wrl", "mesh")):
                    model3d_present = True
                    m3d_fmt = "mesh"
                else:
                    model3d_present = True
                    if m3d_fmt == "unknown":
                        m3d_fmt = "step"
            elif m3d_fmt == "none":
                model3d_present = False
            elif m3d_fmt in ("mesh", "obj", "wrl"):
                model3d_present = True
            else:
                model3d_present = None

            out.append(
                {
                    "id": cid,
                    "designator": pa.get("Designator"),
                    "layer_id": b.get("layerId"),
                    "x_mil": b.get("x"),
                    "y_mil": b.get("y"),
                    "x_mm": mil_to_mm(b.get("x", 0.0)),
                    "y_mm": mil_to_mm(b.get("y", 0.0)),
                    "angle": angle,
                    "locked": b.get("locked", False),
                    "footprint_uuid": fp_uuid,
                    "footprint_name": fp_name,
                    "footprint_width_mm": fp_w_rot,
                    "footprint_length_mm": fp_l_rot,
                    "model3d_present": model3d_present,
                    "model3d_format": m3d_fmt,
                }
            )
        return out

    def move_component_mm(
        self,
        designator: str,
        new_x_mm: float,
        new_y_mm: float,
        lock_after: bool = False,
    ) -> bool:
        target = None
        for _i, h, b in self._recs(self.pcb_start_idx):
            if h.get("type") == "COMPONENT":
                cid = h.get("id")
                for _j, hh, bb in self._recs(self.pcb_start_idx):
                    if (
                        hh.get("type") == "ATTR"
                        and bb.get("key") == "Designator"
                        and str(bb.get("parentId")) == str(cid)
                        and bb.get("value") == designator
                    ):
                        target = (h, b)
                        break
            if target:
                break
        if target is None:
            return False

        h, b = target
        cid = h.get("id")
        dx = mm_to_mil(new_x_mm) - float(b.get("x", 0.0))
        dy = mm_to_mil(new_y_mm) - float(b.get("y", 0.0))
        b["x"] = mm_to_mil(new_x_mm)
        b["y"] = mm_to_mil(new_y_mm)
        if lock_after:
            b["locked"] = True

        for _i, hh, bb in self._recs(self.pcb_start_idx):
            if hh.get("type") != "ATTR" or str(bb.get("parentId")) != str(cid):
                continue
            if bb.get("x") is None or bb.get("y") is None:
                continue
            bb["x"] = float(bb["x"]) + dx
            bb["y"] = float(bb["y"]) + dy
        return True

    # ---------- 规则区 / 禁止区 ----------
    @staticmethod
    def _compact_json(obj) -> str:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

    def _drop_rule_and_region(self, region_name: str, rname: str) -> None:
        reg_ids: set[str] = set()
        rule_id_compact = self._compact_json(["RULE", "HEIGHT", rname])
        rule_id_spaced = json.dumps(["RULE", "HEIGHT", rname], ensure_ascii=False)
        for i, h, b in self._recs(self.pcb_start_idx):
            if h.get("type") == "REGION" and b.get("name") == region_name:
                reg_ids.add(str(h.get("id")))
        keep: list[tuple] = []
        for i, it in enumerate(self.records):
            if i > self.pcb_start_idx and it[0] == "rec":
                h, b = it[1], it[2]
                t = h.get("type")
                if t == "REGION" and str(h.get("id")) in reg_ids:
                    continue
                if t == "RULE" and h.get("id") in (rule_id_compact, rule_id_spaced):
                    continue
                if t == "RULE_SELECTOR":
                    rid = str(h.get("id") or "")
                    if any(r in rid for r in reg_ids):
                        continue
            keep.append(it)
        self.records = keep

    def _ensure_default_height_rule(self, default_max_height_mm: float = 50.0) -> None:
        """Ensure a board-wide DEFAULT HEIGHT rule exists so regional rules only restrict their region."""
        has_default = False
        for _i, h, b in self._recs(self.pcb_start_idx):
            if (
                h.get("type") == "RULE"
                and '"HEIGHT"' in str(h.get("id") or "")
                and b.get("ruleState") == "DEFAULT"
            ):
                rc = b.get("ruleContext")
                if isinstance(rc, dict) and float(rc.get("maxHeight") or 0) <= 0:
                    # JLCEDA disables the Height DRC checker when DEFAULT maxHeight == 0
                    rc["maxHeight"] = mm_to_mil(default_max_height_mm)
                has_default = True
                break
        if not has_default:
            self._add(
                "RULE",
                {
                    "ruleState": "DEFAULT",
                    "ruleContext": {"unit": "mm", "maxHeight": mm_to_mil(default_max_height_mm)},
                },
                self._compact_json(["RULE", "HEIGHT", "Default"]),
            )

    def add_height_constraint_region_mm(
        self,
        name: str,
        x_mm: float,
        y_mm: float,
        w_mm: float,
        h_mm: float,
        max_height_mm: float,
        rule_name: str | None = None,
        region_id: str | None = None,
    ) -> dict:
        rname = rule_name or f"H_{name}"
        self._drop_rule_and_region(name, rname)
        self._ensure_default_height_rule()
        reg_id = str(region_id) if region_id else self.new_id()

        self._add(
            "RULE",
            {"ruleState": "NORMAL",
             "ruleContext": {"unit": "mm", "maxHeight": mm_to_mil(max_height_mm)}},
            self._compact_json(["RULE", "HEIGHT", rname]),
        )
        x0m, y0m = mm_to_mil(x_mm), mm_to_mil(y_mm)
        x1m, y1m = mm_to_mil(x_mm + w_mm), mm_to_mil(y_mm + h_mm)
        rect_poly = [x0m, y0m, "L", x1m, y0m, x1m, y1m, x0m, y1m, x0m, y0m]

        self._add(
            "REGION",
            {
                "partitionId": "",
                "groupId": 0,
                "layerId": 1,
                "width": 0.2,
                "prohibitType": [],
                "path": [rect_poly],
                "locked": False,
                "name": name,
                "regionType": "CONSTRAINT",
            },
            reg_id,
        )
        self._add(
            "RULE_SELECTOR",
            {"ruleOrder": 2,
             "ruleKeyValue": {"HEIGHT": rname},
             "copperValue": {},
             "innerPlaneValue": {},
             "parent": None},
            self._compact_json(["RULE_SELECTOR", ["REGION", reg_id]]),
        )
        return {"rule": rname, "region_id": reg_id}

    def add_prohibit_region_mm(
        self,
        name: str,
        x_mm: float,
        y_mm: float,
        w_mm: float,
        h_mm: float,
        prohibit_types: list[str] | None = None,
    ) -> str:
        reg_id = self.new_id()
        x0m, y0m = mm_to_mil(x_mm), mm_to_mil(y_mm)
        x1m, y1m = mm_to_mil(x_mm + w_mm), mm_to_mil(y_mm + h_mm)
        rect_poly = [x0m, y0m, "L", x1m, y0m, x1m, y1m, x0m, y1m, x0m, y0m]
        self._add(
            "REGION",
            {
                "partitionId": "",
                "groupId": 0,
                "layerId": 1,
                "width": 0.2,
                "prohibitType": list(prohibit_types or []),
                "path": [rect_poly],
                "locked": False,
                "name": name,
                "regionType": "PROHIBIT",
            },
            reg_id,
        )
        return reg_id

    # ---------- 原生外壳 ----------
    def upsert_native_shell_mm(
        self,
        outline_pts_mm: list[tuple[float, float]],
        shell_height_mm: float = 18.0,
        bottom_height_mm: float = 5.0,
        thickness_mm: float = 2.0,
        pcb_thickness_mm: float = 1.6,
        clearance_mm: float = 1.0,
        bosses_mm: list[dict] | None = None,
        side_slots_mm: list[dict] | None = None,
    ) -> dict:
        start = self.pcb_start_idx
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (
                i > start
                and it[0] == "rec"
                and it[1].get("type") in ("SHELL", "BOSS", "SHELL_ENTITY")
            )
        ]

        pts = [(float(x), float(y)) for x, y in outline_pts_mm]
        if len(pts) >= 2 and pts[0] != pts[-1]:
            pts.append(pts[0])
        flat = self._points_to_path_mil(pts)

        shell_id = self._add(
            "SHELL",
            {
                "partitionId": "",
                "groupId": 0,
                "shellType": "T&B",
                "shellHeight": mm_to_mil(shell_height_mm),
                "pcbHeight": mm_to_mil(pcb_thickness_mm),
                "strokeWidth": 10,
                "path": [flat],
                "locked": False,
                "zIndex": -1,
                "thickness": mm_to_mil(thickness_mm),
                "direction": "Y_AXIS_POSITIVE",
                "bottomHeight": mm_to_mil(bottom_height_mm),
                "topInnerHeight": mm_to_mil(clearance_mm),
                "bottomInnerHeight": mm_to_mil(clearance_mm),
            },
        )["id"]

        boss_ids = []
        for b in bosses_mm or []:
            boss_ids.append(
                self._add(
                    "BOSS",
                    {
                        "partitionId": "",
                        "groupId": 0,
                        "layerId": b.get("layer_id", 55),
                        "centerX": mm_to_mil(b["x_mm"]),
                        "centerY": mm_to_mil(b["y_mm"]),
                        "specification": b.get("spec", "M3"),
                        "depth": mm_to_mil(b.get("depth_mm", 4.5)),
                        "thickness": mm_to_mil(b.get("thickness_mm", 1.5)),
                        "holeDiameter": mm_to_mil(b.get("hole_d_mm", 3.0)),
                        "counterBore": {"height": 80, "diameter": 220},
                        "stiffener": None,
                        "locked": False,
                        "zIndex": -1,
                    },
                )["id"]
            )

        slot_ids = []
        for s in side_slots_mm or []:
            slot_ids.append(
                self._add(
                    "SHELL_ENTITY",
                    {
                        "partitionId": "",
                        "groupId": 0,
                        "layerId": s.get("layer_id", 54),
                        "depth": mm_to_mil(s.get("depth_mm", 3.0)),
                        "strokeWidth": 10,
                        "path": [["R", mm_to_mil(s["x_mm"]), mm_to_mil(s["y_mm"]),
                                  mm_to_mil(s["w_mm"]), mm_to_mil(s["h_mm"]), 0, 0]],
                        "locked": False,
                        "type": "SLOT",
                        "slotOptions": [],
                        "refs": [],
                        "zIndex": -1,
                    },
                )["id"]
            )

        return {"shell_id": shell_id, "boss_ids": boss_ids, "slot_ids": slot_ids}

    # ---------- 文档层侧壁开窗标注 (Opus 5.5 P0-2) ----------
    def clear_opening_annotations(self) -> int:
        """Remove prior Shell2Eprj opening annotations on Document layer (idempotent re-runs)."""
        start = self.pcb_start_idx
        before = len(self.records)
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (
                i > start
                and it[0] == "rec"
                and str(it[1].get("id") or "").startswith("s2e_open_")
            )
        ]
        return before - len(self.records)

    def add_document_opening_annotation_mm(
        self,
        opening_id: str,
        edge: str,
        span_start_mm: float,
        span_end_mm: float,
        edge_coord_mm: float,
        label_text: str,
        inward_tick_mm: float = 2.0,
    ) -> dict:
        """Write an opening projection bracket + centerline + text label on Document layer (12)."""
        edge = str(edge).lower()
        c_mid = 0.5 * (float(span_start_mm) + float(span_end_mm))
        if edge == "left":
            bracket_pts = [
                (edge_coord_mm + inward_tick_mm, span_start_mm),
                (edge_coord_mm, span_start_mm),
                (edge_coord_mm, span_end_mm),
                (edge_coord_mm + inward_tick_mm, span_end_mm),
            ]
            tick_pts = [(edge_coord_mm - 1.2, c_mid), (edge_coord_mm + inward_tick_mm + 0.8, c_mid)]
            tx, ty = edge_coord_mm + inward_tick_mm + 1.2, c_mid
        elif edge == "right":
            bracket_pts = [
                (edge_coord_mm - inward_tick_mm, span_start_mm),
                (edge_coord_mm, span_start_mm),
                (edge_coord_mm, span_end_mm),
                (edge_coord_mm - inward_tick_mm, span_end_mm),
            ]
            tick_pts = [(edge_coord_mm - inward_tick_mm - 0.8, c_mid), (edge_coord_mm + 1.2, c_mid)]
            tx, ty = edge_coord_mm - inward_tick_mm - 12.0, c_mid
        elif edge == "bottom":
            bracket_pts = [
                (span_start_mm, edge_coord_mm + inward_tick_mm),
                (span_start_mm, edge_coord_mm),
                (span_end_mm, edge_coord_mm),
                (span_end_mm, edge_coord_mm + inward_tick_mm),
            ]
            tick_pts = [(c_mid, edge_coord_mm - 1.2), (c_mid, edge_coord_mm + inward_tick_mm + 0.8)]
            tx, ty = span_start_mm, edge_coord_mm + inward_tick_mm + 1.2
        elif edge == "top":
            bracket_pts = [
                (span_start_mm, edge_coord_mm - inward_tick_mm),
                (span_start_mm, edge_coord_mm),
                (span_end_mm, edge_coord_mm),
                (span_end_mm, edge_coord_mm - inward_tick_mm),
            ]
            tick_pts = [(c_mid, edge_coord_mm - inward_tick_mm - 0.8), (c_mid, edge_coord_mm + 1.2)]
            tx, ty = span_start_mm, edge_coord_mm - inward_tick_mm - 2.2
        else:
            raise ValueError(f"不支持的边：{edge}")

        tag = re.sub(r"[^0-9A-Za-z_]+", "_", str(opening_id))[:12]
        bracket_id = self._add(
            "POLY",
            {
                "partitionId": "",
                "groupId": 0,
                "netName": "",
                "layerId": DOCUMENT_LAYER,
                "width": 8.0,
                "path": self._points_to_path_mil(bracket_pts),
                "locked": False,
                "zIndex": -1,
                "specialColor": None,
                "polyType": "NORMAL",
            },
            ident=f"s2e_open_b_{tag}",
        )["id"]
        tick_id = self._add(
            "POLY",
            {
                "partitionId": "",
                "groupId": 0,
                "netName": "",
                "layerId": DOCUMENT_LAYER,
                "width": 6.0,
                "path": self._points_to_path_mil(tick_pts),
                "locked": False,
                "zIndex": -1,
                "specialColor": None,
                "polyType": "NORMAL",
            },
            ident=f"s2e_open_c_{tag}",
        )["id"]
        text_id = self._add(
            "STRING",
            {
                "partitionId": "",
                "groupId": 0,
                "layerId": DOCUMENT_LAYER,
                "x": mm_to_mil(tx),
                "y": mm_to_mil(ty),
                "text": str(label_text),
                "fontFamily": "Arial",
                "fontSize": 32,
                "strokeWidth": 5,
                "bold": 0,
                "italic": 0,
                "origin": "LEFT_TOP",
                "angle": 0,
                "reverse": False,
                "expansion": 0,
                "mirror": False,
                "locked": False,
                "zIndex": -1,
                "specialColor": None,
            },
            ident=f"s2e_open_t_{tag}",
        )["id"]
        return {"bracket_id": bracket_id, "centerline_id": tick_id, "text_id": text_id, "layer_id": DOCUMENT_LAYER}

    # ---------- v3.0 原生结构禁布区与导热垫标注 ----------
    def clear_v3_mechanical_zones(self, prefix: str = "s2e_v3_") -> int:
        """Idempotently remove prior v3 mechanical keepout regions & TIM annotations matching prefix."""
        pfx = str(prefix or "s2e_v3_")
        start = self.pcb_start_idx
        dropped_region_ids: set[str] = set()
        for _i, h, _b in self._recs(start):
            rid = str(h.get("id") or "")
            if rid.startswith(pfx) and h.get("type") == "REGION":
                dropped_region_ids.add(rid)

        before = len(self.records)
        keep: list[tuple] = []
        for i, it in enumerate(self.records):
            if i > start and it[0] == "rec":
                h = it[1]
                rid = str(h.get("id") or "")
                if rid.startswith(pfx):
                    continue
                if dropped_region_ids and h.get("type") == "RULE_SELECTOR":
                    if any(reg_id in rid for reg_id in dropped_region_ids):
                        continue
            keep.append(it)
        self.records = keep
        return before - len(self.records)

    def add_component_keepout_zone_mm(
        self,
        name: str,
        poly_mm: list[tuple[float, float]] | tuple[tuple[float, float], ...],
        *,
        layer_id: int = 1,
        id_prefix: str = "s2e_v3_ko_",
    ) -> dict[str, Any]:
        """Write an idempotent native JLCEDA PROHIBIT REGION (prohibitType=['COMPONENT']) in mm."""
        pts = [(float(p[0]), float(p[1])) for p in (poly_mm or [])]
        if len(pts) < 3:
            raise ValueError("poly_mm 至少需要 3 个顶点以构成闭合禁布区多边形")
        if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-4:
            pts.append(pts[0])

        pfx = str(id_prefix or "s2e_v3_ko_")
        lid = int(layer_id)
        zone_name = str(name)
        slug = re.sub(r"[^0-9A-Za-z_]+", "_", zone_name).strip("_")[:18] or "zone"
        hshort = hashlib.sha1(f"{zone_name}:{lid}".encode("utf-8")).hexdigest()[:6]
        reg_id = f"{pfx}{slug}_{hshort}"

        # Idempotent upsert: remove existing record with same deterministic id or same (prefix, name, layerId)
        start = self.pcb_start_idx
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (
                i > start
                and it[0] == "rec"
                and it[1].get("type") == "REGION"
                and (
                    str(it[1].get("id") or "") == reg_id
                    or (
                        str(it[1].get("id") or "").startswith(pfx)
                        and str(it[2].get("name") or "") == zone_name
                        and int(it[2].get("layerId", 1)) == lid
                    )
                )
            )
        ]

        poly_mil = self._points_to_path_mil(pts)
        self._add(
            "REGION",
            {
                "partitionId": "",
                "groupId": 0,
                "layerId": lid,
                "width": 0.2,
                "prohibitType": ["COMPONENT"],
                "path": [poly_mil],
                "locked": False,
                "name": zone_name,
                "regionType": "PROHIBIT",
            },
            ident=reg_id,
        )
        return {
            "region_id": reg_id,
            "name": zone_name,
            "layer_id": lid,
            "region_type": "PROHIBIT",
            "prohibit_type": ["COMPONENT"],
        }

    def add_thermal_tim_annotation_mm(
        self,
        designator: str,
        cx_mm: float,
        cy_mm: float,
        width_mm: float,
        length_mm: float,
        *,
        tim_spec: str = "1.0mm 3.0W/mK",
        temp_c: float | None = None,
        id_prefix: str = "s2e_v3_tim_",
    ) -> dict[str, Any]:
        """Write an idempotent TIM pad bounding box + traceable text label on Document layer (12)."""
        des = str(designator).strip() or "IC"
        pfx = str(id_prefix or "s2e_v3_tim_")
        slug = re.sub(r"[^0-9A-Za-z_]+", "_", des).strip("_")[:16] or "IC"
        hshort = hashlib.sha1(des.encode("utf-8")).hexdigest()[:6]
        box_id = f"{pfx}box_{slug}_{hshort}"
        txt_id = f"{pfx}txt_{slug}_{hshort}"

        # Idempotent upsert for repeated runs on the same designator
        start = self.pcb_start_idx
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (
                i > start
                and it[0] == "rec"
                and str(it[1].get("id") or "") in (box_id, txt_id)
            )
        ]

        cx, cy = float(cx_mm), float(cy_mm)
        hw = 0.5 * max(0.5, float(width_mm))
        hl = 0.5 * max(0.5, float(length_mm))
        rect_pts = [
            (cx - hw, cy - hl),
            (cx + hw, cy - hl),
            (cx + hw, cy + hl),
            (cx - hw, cy + hl),
            (cx - hw, cy - hl),
        ]

        spec_str = str(tim_spec).strip()
        if temp_c is not None:
            label_text = f"TIM:{des} {spec_str} ({float(temp_c):.1f}C)" if spec_str else f"TIM:{des} ({float(temp_c):.1f}C)"
        else:
            label_text = f"TIM:{des} {spec_str}" if spec_str else f"TIM:{des}"

        self._add(
            "POLY",
            {
                "partitionId": "",
                "groupId": 0,
                "netName": "",
                "layerId": DOCUMENT_LAYER,
                "width": 8.0,
                "path": self._points_to_path_mil(rect_pts),
                "locked": False,
                "zIndex": -1,
                "specialColor": None,
                "polyType": "NORMAL",
            },
            ident=box_id,
        )
        self._add(
            "STRING",
            {
                "partitionId": "",
                "groupId": 0,
                "layerId": DOCUMENT_LAYER,
                "x": mm_to_mil(cx - hw),
                "y": mm_to_mil(cy + hl + 0.8),
                "text": label_text,
                "fontFamily": "Arial",
                "fontSize": 32,
                "strokeWidth": 5,
                "bold": 0,
                "italic": 0,
                "origin": "LEFT_TOP",
                "angle": 0,
                "reverse": False,
                "expansion": 0,
                "mirror": False,
                "locked": False,
                "zIndex": -1,
                "specialColor": None,
            },
            ident=txt_id,
        )
        return {
            "box_id": box_id,
            "text_id": txt_id,
            "label": label_text,
            "designator": des,
            "layer_id": DOCUMENT_LAYER,
        }

    # ---------- v4.0 WP16 原生导热过孔阵列（VIA）与双面散热铜皮（POUR） ----------
    def list_thermal_vias_mm(self, id_prefix: str = "s2e_v4_tvia_") -> list[dict[str, Any]]:
        """Return thermal VIA records (optionally filtered by id_prefix) in mm."""
        out: list[dict[str, Any]] = []
        for _i, h, b in self._recs(self.pcb_start_idx):
            if h.get("type") != "VIA" or not isinstance(b, dict):
                continue
            vid = str(h.get("id") or "")
            if id_prefix and not vid.startswith(id_prefix):
                continue
            cx_raw = b.get("centerX")
            cy_raw = b.get("centerY")
            if cx_raw is None or cy_raw is None:
                continue
            out.append(
                {
                    "id": vid,
                    "net": str(b.get("netName") or ""),
                    "x_mm": mil_to_mm(float(cx_raw)),
                    "y_mm": mil_to_mm(float(cy_raw)),
                    "drill_mm": mil_to_mm(float(b.get("holeDiameter") or 0.0)),
                    "od_mm": mil_to_mm(float(b.get("viaDiameter") or 0.0)),
                }
            )
        return out

    def add_thermal_via_array_mm(
        self,
        designator: str,
        cx_mm: float,
        cy_mm: float,
        width_mm: float,
        length_mm: float,
        *,
        pitch_mm: float = 1.2,
        drill_mm: float = 0.30,
        via_od_mm: float = 0.60,
        net_name: str = "GND",
        id_prefix: str = "s2e_v4_tvia_",
    ) -> dict[str, Any]:
        """Write an idempotent, deterministic grid of native JLCEDA VIA records under a heat-source pad."""
        des = str(designator).strip() or "U1"
        slug = re.sub(r"[^0-9A-Za-z_]+", "_", des).strip("_")[:12] or "U1"
        pfx = f"{id_prefix}{slug}_"

        # Idempotent cleanup for this designator
        start = self.pcb_start_idx
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (i > start and it[0] == "rec" and str(it[1].get("id") or "").startswith(pfx))
        ]

        pitch = max(0.8, float(pitch_mm))
        usable_w = max(0.5, float(width_mm) - 1.2)
        usable_l = max(0.5, float(length_mm) - 1.2)
        nx = max(2, min(8, int(math.floor(usable_w / pitch)) + 1))
        ny = max(2, min(8, int(math.floor(usable_l / pitch)) + 1))

        span_x = (nx - 1) * pitch
        span_y = (ny - 1) * pitch
        x0 = float(cx_mm) - 0.5 * span_x
        y0 = float(cy_mm) - 0.5 * span_y
        drill_mil = mm_to_mil(max(0.2, float(drill_mm)))
        od_mil = mm_to_mil(max(float(drill_mm) + 0.2, float(via_od_mm)))

        via_ids: list[str] = []
        for ix in range(nx):
            for iy in range(ny):
                vx = round(x0 + ix * pitch, 3)
                vy = round(y0 + iy * pitch, 3)
                vid = f"{pfx}{ix}_{iy}"
                self._add(
                    "VIA",
                    {
                        "partitionId": "",
                        "groupId": 0,
                        "netName": str(net_name),
                        "ruleName": "",
                        "centerX": mm_to_mil(vx),
                        "centerY": mm_to_mil(vy),
                        "holeDiameter": drill_mil,
                        "viaDiameter": od_mil,
                        "viaType": "NORMAL",
                        "topSolderExpansion": None,
                        "bottomSolderExpansion": None,
                        "locked": False,
                        "zIndex": -1,
                        "unusedInnerLayers": [],
                    },
                    ident=vid,
                )
                via_ids.append(vid)

        return {
            "designator": des,
            "via_count": len(via_ids),
            "grid": [nx, ny],
            "pitch_mm": round(pitch, 3),
            "drill_mm": round(float(drill_mm), 3),
            "od_mm": round(float(via_od_mm), 3),
            "cx_mm": round(float(cx_mm), 3),
            "cy_mm": round(float(cy_mm), 3),
            "width_mm": round(float(width_mm), 3),
            "length_mm": round(float(length_mm), 3),
        }

    def add_thermal_copper_pour_mm(
        self,
        designator: str,
        cx_mm: float,
        cy_mm: float,
        width_mm: float,
        length_mm: float,
        *,
        layer_ids: tuple[int, ...] = (1, 2),
        net_name: str = "GND",
        id_prefix: str = "s2e_v4_tpour_",
    ) -> dict[str, Any]:
        """Write idempotent native JLCEDA solid copper POUR heat-spreading patches on Top/Bottom layers."""
        des = str(designator).strip() or "U1"
        slug = re.sub(r"[^0-9A-Za-z_]+", "_", des).strip("_")[:12] or "U1"
        pfx = f"{id_prefix}{slug}_"

        start = self.pcb_start_idx
        self.records = [
            it
            for i, it in enumerate(self.records)
            if not (i > start and it[0] == "rec" and str(it[1].get("id") or "").startswith(pfx))
        ]

        hw = 0.5 * max(2.0, float(width_mm))
        hl = 0.5 * max(2.0, float(length_mm))
        x0 = float(cx_mm) - hw
        y1 = float(cy_mm) + hl
        w_mil = mm_to_mil(2.0 * hw)
        h_mil = mm_to_mil(2.0 * hl)
        rect_path = [["R", mm_to_mil(x0), mm_to_mil(y1), w_mil, h_mil, 0, 0]]

        pour_ids: list[str] = []
        for lid in layer_ids:
            pid = f"{pfx}L{int(lid)}"
            self._add(
                "POUR",
                {
                    "partitionId": "",
                    "groupId": 0,
                    "netName": str(net_name),
                    "layerId": int(lid),
                    "width": 0.2,
                    "name": f"TH_POUR_{slug}_L{int(lid)}",
                    "order": 0,
                    "path": rect_path,
                    "pourType": {"pourType": "SOLID", "fineness": 0},
                    "keepIsland": False,
                    "locked": False,
                    "zIndex": -1,
                },
                ident=pid,
            )
            pour_ids.append(pid)

        return {"designator": des, "pour_ids": pour_ids, "layer_ids": list(layer_ids)}
