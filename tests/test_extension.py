import json
from pathlib import Path


def test_extension_is_local_only():
    root = Path("browser-extension")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3
    assert manifest.get("host_permissions") == ["http://127.0.0.1:8000/*"]
    assert "permissions" not in manifest
    assert "http" not in (root / "newtab.html").read_text(encoding="utf-8")
    assert "BBT Radar is not running" in (root / "newtab.html").read_text(encoding="utf-8")
