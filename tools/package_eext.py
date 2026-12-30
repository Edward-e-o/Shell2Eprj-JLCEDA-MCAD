"""Package the native JLCEDA Pro v4.1+ `.eext` extension archive (`extension/dist/eext-shell2eprj-studio_v2.0.0.eext`).

Zero third-party dependencies: creates a crisp 128x128 flat PNG icon via zlib/struct,
syncs `ui_studio.html` -> `extension/iframe/index.html` and root `LICENSE` -> `extension/LICENSE`,
zips all official JLCEDA Extension Marketplace (`https://jlc-ext.com/`) required members
(`extension.json`, `images/logo.png`, `dist/index.js`, `iframe/index.html`, `README.md`,
`CHANGELOG.md`, `LICENSE`), and runs an automated 8-rule marketplace pre-submission audit.
"""

from __future__ import annotations

import json
import re
import struct
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT_DIR = ROOT / "extension"

REQUIRED_MANIFEST_KEYS = ("name", "uuid", "displayName", "description", "version", "license", "categories", "entry")
PRIVACY_PATTERNS = [
    (r"C:\\Users\\[A-Za-z0-9_.-]+", "Windows user path"),
    (r"C:/Users/[A-Za-z0-9_.-]+", "Windows forward-slash user path"),
    (r"/Users/[A-Za-z0-9_.-]+", "macOS user path"),
    (r"(?<!\d)1[3-9]\d{9}(?!\d)", "CN mobile phone number"),
    (r"\b(?:ghp|github_pat|sk)-[A-Za-z0-9_-]{12,}\b", "API/GitHub token"),
]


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


def audit_eext_marketplace(out_path: Path, manifest: dict) -> None:
    """Enforce all 8 official JLCEDA Extension Marketplace (jlc-ext.com) pre-submission rules."""
    errors: list[str] = []
    # Rule 1 & 2: manifest required fields + 32-char uuid + categories
    for k in REQUIRED_MANIFEST_KEYS:
        if not manifest.get(k):
            errors.append(f"extension.json missing required field: {k}")
    uuid_val = str(manifest.get("uuid", ""))
    if not re.fullmatch(r"[0-9a-fA-F]{32}", uuid_val):
        errors.append(f"uuid must be 32 hex chars, got: {uuid_val!r}")
    if not manifest.get("homepage") or not manifest.get("repository"):
        errors.append("extension.json should include homepage and repository URLs")

    with zipfile.ZipFile(out_path, "r") as zf:
        names = set(zf.namelist())
        # Rule 3, 4, 6, 7: required members inside archive
        for req in ("extension.json", "images/logo.png", "dist/index.js", "iframe/index.html", "README.md", "CHANGELOG.md", "LICENSE"):
            if req not in names:
                errors.append(f"archive missing required member: {req}")
        if "images/logo.png" in names:
            logo_bytes = zf.read("images/logo.png")
            if not logo_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                errors.append("images/logo.png is not a valid PNG")
            elif len(logo_bytes) > 5 * 1024 * 1024:
                errors.append(f"images/logo.png exceeds 5 MiB ({len(logo_bytes)} bytes)")
            else:
                w, h = struct.unpack(">II", logo_bytes[16:24])
                if w != h or w < 64:
                    errors.append(f"images/logo.png must be 1:1 >=64px, got {w}x{h}")
        # Rule 8: zero personal privacy leakage in any text file inside .eext
        for member in sorted(names):
            if member.endswith((".json", ".js", ".html", ".md")) or member == "LICENSE":
                text = zf.read(member).decode("utf-8", errors="replace")
                if member in ("README.md", "CHANGELOG.md") and len(text.strip()) < 80:
                    errors.append(f"{member} content is too short")
                for pat, label in PRIVACY_PATTERNS:
                    if re.search(pat, text):
                        errors.append(f"privacy hit ({label}) in {member}")
    if errors:
        raise RuntimeError("JLCEDA Marketplace 8-rule audit FAILED:\n- " + "\n- ".join(errors))


def package_eext() -> Path:
    manifest = json.loads((EXT_DIR / "extension.json").read_text(encoding="utf-8"))
    name = manifest["name"]
    version = manifest["version"]
    logo_path = EXT_DIR / "images" / "logo.png"
    _write_png_logo(logo_path)

    # Sync single-source-of-truth Studio HTML directly into extension/iframe/index.html
    studio_src = ROOT / "src" / "shell2eprj" / "ui_studio.html"
    iframe_dst = EXT_DIR / "iframe" / "index.html"
    iframe_dst.parent.mkdir(parents=True, exist_ok=True)
    iframe_dst.write_text(studio_src.read_text(encoding="utf-8"), encoding="utf-8")

    # Sync root MIT LICENSE into extension/LICENSE
    root_license = ROOT / "LICENSE"
    ext_license = EXT_DIR / "LICENSE"
    if root_license.exists():
        ext_license.write_text(root_license.read_text(encoding="utf-8"), encoding="utf-8")

    out_path = EXT_DIR / "dist" / f"{name}_v{version}.eext"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    members = [
        "extension.json",
        "images/logo.png",
        "dist/index.js",
        "iframe/index.html",
        "README.md",
        "CHANGELOG.md",
        "LICENSE",
    ]
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in members:
            src = EXT_DIR / rel
            if not src.exists():
                raise FileNotFoundError(f"Missing extension member: {src}")
            zf.write(src, arcname=rel)

    audit_eext_marketplace(out_path, manifest)
    print(f"Packaged & marketplace-audited JLCEDA Pro extension: {out_path} ({out_path.stat().st_size} bytes, {len(members)} members)")
    return out_path


if __name__ == "__main__":
    package_eext()
