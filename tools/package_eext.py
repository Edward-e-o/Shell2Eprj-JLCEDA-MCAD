"""Package the native JLCEDA Pro v4.1+ `.eext` extension archive (`extension/dist/eext-shell2eprj-studio_v1.0.0.eext`).

Zero third-party dependencies: creates a crisp 128x128 PNG icon via zlib/struct
and zips `extension.json`, `images/logo.png`, `dist/index.js`, and `dist/iframe/index.html`
matching the official JLCEDA Pro extension packaging spec.
"""

from __future__ import annotations

import json
import struct
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT_DIR = ROOT / "extension"


def _write_png_logo(path: Path, size: int = 128) -> None:
    """Generate a flat industrial 128x128 RGBA PNG logo (#1d4ed8 solid square + shell frame + PCB, no gradient)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for y in range(size):
        row = bytearray([0])  # filter type 0
        for x in range(size):
            # Flat rounded square (#1d4ed8, radius 14px, aligned with desktop-tool-tokens.md)
            dx = max(0, 14 - x, x - (size - 15))
            dy = max(0, 14 - y, y - (size - 15))
            in_bg = (dx * dx + dy * dy) <= 14 * 14
            if not in_bg:
                row.extend((0, 0, 0, 0))
                continue
            r, g, b = 29, 78, 216  # solid #1d4ed8
            # Outer white enclosure frame
            on_frame = (
                (24 <= x <= 103 and (24 <= y <= 31 or 96 <= y <= 103))
                or (24 <= y <= 103 and (24 <= x <= 31 or 96 <= x <= 103))
            )
            # Inner emerald PCB rectangle + gold pads
            in_pcb = 42 <= x <= 85 and 42 <= y <= 85
            in_pad = (
                (48 <= x <= 56 and 48 <= y <= 56)
                or (71 <= x <= 79 and 48 <= y <= 56)
                or (48 <= x <= 56 and 71 <= y <= 79)
                or (71 <= x <= 79 and 71 <= y <= 79)
            )
            if on_frame:
                row.extend((248, 250, 252, 255))
            elif in_pad:
                row.extend((250, 204, 21, 255))
            elif in_pcb:
                row.extend((21, 128, 61, 255))
            else:
                row.extend((r, g, b, 255))
        rows.append(bytes(row))

    raw = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def package_eext() -> Path:
    manifest = json.loads((EXT_DIR / "extension.json").read_text(encoding="utf-8"))
    name = manifest["name"]
    version = manifest["version"]
    logo_path = EXT_DIR / "images" / "logo.png"
    _write_png_logo(logo_path)

    # Sync single-source-of-truth Studio HTML directly into extension/iframe/index.html
    # (avoids HTTPS Mixed-Content blocking of nested http://127.0.0.1 iframes inside JLCEDA Pro)
    studio_src = ROOT / "src" / "shell2eprj" / "ui_studio.html"
    iframe_dst = EXT_DIR / "iframe" / "index.html"
    iframe_dst.parent.mkdir(parents=True, exist_ok=True)
    iframe_dst.write_text(studio_src.read_text(encoding="utf-8"), encoding="utf-8")

    out_path = EXT_DIR / "dist" / f"{name}_v{version}.eext"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    members = [
        "extension.json",
        "images/logo.png",
        "dist/index.js",
        "iframe/index.html",
    ]
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in members:
            src = EXT_DIR / rel
            if not src.exists():
                raise FileNotFoundError(f"Missing extension member: {src}")
            zf.write(src, arcname=rel)
    print(f"Packaged JLCEDA Pro extension: {out_path} ({out_path.stat().st_size} bytes)")
    return out_path


if __name__ == "__main__":
    package_eext()
