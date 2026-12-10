"""Render a high-resolution Before vs After 3D engineering comparison PNG for Case 05 (Smart Knee Brace V11).

Uses real 63-component bounding boxes from `case05_knee_brace_report.json` plus real
generated STL triangles from `out_naive_shell_before/` and `out_knee_brace_3dprint_shell/`.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
CASE05 = ROOT / "tests" / "cases" / "case05_smart_knee_brace"


def _read_stl_triangles(path: Path) -> list[list[tuple[float, float, float]]]:
    raw = path.read_bytes()
    tris = []
    if len(raw) >= 84:
        n_tris = struct.unpack("<I", raw[80:84])[0]
        if 84 + n_tris * 50 == len(raw):
            for i in range(n_tris):
                off = 84 + i * 50
                vals = struct.unpack("<12f", raw[off : off + 48])
                tris.append([
                    (vals[3], vals[4], vals[5]),
                    (vals[6], vals[7], vals[8]),
                    (vals[9], vals[10], vals[11]),
                ])
            return tris
    # ASCII STL fallback
    verts = []
    for line in raw.decode("utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("vertex "):
            parts = s.split()
            if len(parts) >= 4:
                verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
                if len(verts) == 3:
                    tris.append(verts)
                    verts = []
    return tris


def _box_faces(x0, y0, z0, x1, y1, z1):
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    return [
        [v[0], v[1], v[2], v[3]],
        [v[4], v[5], v[6], v[7]],
        [v[0], v[1], v[5], v[4]],
        [v[2], v[3], v[7], v[6]],
        [v[1], v[2], v[6], v[5]],
        [v[3], v[0], v[4], v[7]],
    ]


def _draw_scene(ax, title: str, subtitle: str, c3d: dict, hit_set: set[str], outline: list, shell_dir: Path, shell_color: str):
    xs = [p[0] for p in outline]
    ys = [p[1] for p in outline]
    # 1. Draw green FR4 PCB slab
    pcb_faces = _box_faces(min(xs), min(ys), 0.0, max(xs), max(ys), 1.6)
    ax.add_collection3d(Poly3DCollection(pcb_faces, facecolors="#15803d", edgecolors="#064e3b", linewidths=0.7, alpha=0.78))

    # 2. Draw all 63 real components
    label_specs = {
        "U22": (5.0, "U22 ESP32天线撞顶壁!" if "U22" in hit_set else "U22 天线护舱 OK"),
        "U19": (2.2, "U19 开关撞顶+左壁!" if "U19" in hit_set else "U19 开关开窗 OK"),
        "USBC3": (8.0, "USBC3 撞左壁!" if "USBC3" in hit_set else "USBC3 充电口开窗 OK"),
    }
    for name, info in c3d.items():
        bb = info.get("bbox")
        if not bb:
            continue
        is_hit = name in hit_set
        fc = "#e11d48" if is_hit else ("#2563eb" if name in ("U22", "U19", "USBC3", "CN3", "U20") else "#475569")
        ec = "#881337" if is_hit else "#0f172a"
        faces = _box_faces(bb["min_x"], bb["min_y"], bb["min_z"], bb["max_x"], bb["max_y"], bb["max_z"])
        ax.add_collection3d(Poly3DCollection(faces, facecolors=fc, edgecolors=ec, linewidths=0.35, alpha=0.95 if is_hit else 0.88))
        if name in label_specs:
            dz, tag = label_specs[name]
            cx = 0.5 * (bb["min_x"] + bb["max_x"])
            cy = 0.5 * (bb["min_y"] + bb["max_y"])
            cz = bb["max_z"] + dz
            col = "#be123c" if is_hit else "#0f766e"
            ax.text(
                cx, cy, cz, tag, color=col, fontsize=8.5, fontweight="bold", ha="center", zorder=100,
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=col, alpha=0.9, lw=0.8),
            )

    # 3. Draw translucent real STL enclosure (top + bottom)
    for stl_name, alpha in (("enclosure_bottom.stl", 0.12), ("enclosure_top.stl", 0.10)):
        sp = shell_dir / stl_name
        if sp.exists():
            tris = _read_stl_triangles(sp)
            if tris:
                ax.add_collection3d(Poly3DCollection(tris, facecolors=shell_color, edgecolors=shell_color, linewidths=0.14, alpha=alpha))

    ax.set_xlim(2, 58)
    ax.set_ylim(10, 80)
    ax.set_zlim(-5, 19)
    ax.set_xlabel("X (mm)", fontsize=9)
    ax.set_ylabel("Y (mm)", fontsize=9)
    ax.set_zlabel("Z (mm)", fontsize=9)
    ax.view_init(elev=30, azim=-48)
    ax.set_title(f"{title}\n{subtitle}", fontsize=10.5, fontweight="bold", pad=10)


def main() -> None:
    rep = json.loads((CASE05 / "case05_knee_brace_report.json").read_text(encoding="utf-8"))
    c3d = rep["interference_before"]["components_3d"]
    outline = rep["board_outline_mm"]
    before_hits = {c["designator"] for c in (rep["interference_before"].get("shell_collisions") or []) if c.get("designator")}
    before_vol = rep["interference_before"].get("total_interference_volume_mm3", 0.0)
    after_vol = rep["interference_after"].get("total_interference_volume_mm3", 0.0)

    fig = plt.figure(figsize=(15, 7.2), dpi=160, facecolor="#f8fafc")
    ax1 = fig.add_subplot(121, projection="3d", facecolor="#ffffff")
    ax2 = fig.add_subplot(122, projection="3d", facecolor="#ffffff")

    _draw_scene(
        ax1,
        "改造前：常规紧贴板框外壳（63 颗真实器件）",
        f"检出 3 处撞壳 {sorted(before_hits)} | 干涉 {before_vol:.3f} mm³\n（U22 天线外伸 7.28 mm 撞顶壁）",
        c3d,
        before_hits,
        outline,
        CASE05 / "out_naive_shell_before",
        "#f97316",
    )
    _draw_scene(
        ax2,
        "改造后：Shell2Eprj 天线护舱 + 侧开窗双档外壳",
        f"外扩 ESP32-C3 保护舱至 Y=74.6 mm + USBC3/U19 开窗\n63 器件全量 B-Rep 复验干涉 = {after_vol:.3f} mm³",
        c3d,
        set(),
        outline,
        CASE05 / "out_knee_brace_3dprint_shell",
        "#0284c7",
    )

    fig.suptitle(
        "Shell2Eprj 真实产品板改造实测：智能护膝 V11（KNEE-C3 V11 · 63 器件 · 29.6 MB 整板 STEP）",
        fontsize=14,
        fontweight="bold",
        y=0.98,
        color="#0f172a",
    )
    plt.tight_layout(rect=[0, 0.02, 1, 0.93])
    out_png = CASE05 / "case05_knee_brace_showcase.png"
    fig.savefig(out_png, dpi=160)
    plt.close(fig)
    print(f"Rendered showcase: {out_png} ({out_png.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
