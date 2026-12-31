"""WP24 Web Playground & ui-deslop automated compliance tests (zero jargon, <500KB, Node JS check, /api/check)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.check_engine import BANNED_DEFAULT_JARGON, CHECK_SCHEMA_VERSION
from shell2eprj.ecosystem_gate import validate_against_schema
from shell2eprj.ui_server import JobManager, make_handler

NODE_EXE = Path("D:/node.exe")


def test_wp24_docs_index_html_zero_jargon_size_and_js_syntax() -> None:
    index_path = ROOT / "docs" / "index.html"
    assert index_path.is_file(), "docs/index.html missing; run python tools/build_web_playground.py"
    size_bytes = index_path.stat().st_size
    assert size_bytes < 512_000, f"docs/index.html too large: {size_bytes} bytes (>= 500 KB)"

    html = index_path.read_text(encoding="utf-8")
    # Extract inline script and verify syntax with Node
    scripts = re.findall(r"<script>([\s\S]*?)</script>", html)
    assert len(scripts) == 1
    if NODE_EXE.exists():
        with tempfile.TemporaryDirectory() as td:
            js_file = Path(td) / "index_check.js"
            js_file.write_text(scripts[0], encoding="utf-8")
            proc = subprocess.run([str(NODE_EXE), "--check", str(js_file)], capture_output=True, text=True)
            assert proc.returncode == 0, f"Node --check failed:\n{proc.stderr}"

    # Strip <script> and <details> to audit default visible DOM strictly
    dom_only = re.sub(r"<script>[\s\S]*?</script>", "", html)
    visible_dom = re.sub(r"<details[\s\S]*?</details>", "", dom_only)
    low_vis = visible_dom.lower()
    for term in BANNED_DEFAULT_JARGON:
        assert term.lower() not in low_vis, f"Default visible DOM leaked banned jargon '{term}'"

    # Must contain all 3 plain-language questions, 3 shell forms & bare-board toggle
    for required in ("装得进吗", "会发烫吗", "能下单吗", "3D 打印外壳", "FR4 夹心板", "标准铝型材", "裸板散热"):
        assert required in html, f"Missing required WP24 UX text: {required}"

    # ui-deslop: zero purple/aurora gradient & zero emoji in UI chrome
    assert "linear-gradient" not in dom_only.lower()
    assert "#7c3aed" not in dom_only.lower()
    assert not re.search(r"[\U0001F300-\U0001FAFF]", visible_dom), "UI chrome must not contain Emoji"


def test_wp24_studio_api_check_endpoint() -> None:
    schema = json.loads((ROOT / "schemas" / "shell2eprj-check.v1.schema.json").read_text(encoding="utf-8"))
    job_mgr = JobManager()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(job_mgr, Path("D:/lceda-pro/lceda-pro.exe")))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        eprj3 = str(ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/check",
            data=json.dumps({"project": eprj3, "shell_form": "fr4_sandwich", "bare_board": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        assert payload["ok"] is True
        res = payload["result"]
        assert res["schema_version"] == CHECK_SCHEMA_VERSION
        assert validate_against_schema(res, schema) == []
        assert res["shell_form"] == "fr4_sandwich"
        assert res["bare_board"] is True
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    test_wp24_docs_index_html_zero_jargon_size_and_js_syntax()
    test_wp24_studio_api_check_endpoint()
    print("WP24 Web Playground, ui-deslop & Studio /api/check tests PASS (2/2)")
