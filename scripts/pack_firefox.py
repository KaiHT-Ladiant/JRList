#!/usr/bin/env python3
"""Build the Firefox extension from the shared Chrome extension sources.

Usage:
  python3 scripts/pack_firefox.py

Outputs:
  dist/firefox/manifest.json   (load this for temporary installation)
  dist/JRList-firefox.zip      (upload to Firefox Add-ons)
"""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
OUT = DIST / "firefox"
ZIP_PATH = DIST / "JRList-firefox.zip"

INCLUDE_DIRS = ("background", "content", "lib", "popup", "icons")


def firefox_manifest(chrome_manifest: dict) -> dict:
    manifest = json.loads(json.dumps(chrome_manifest))
    worker = manifest["background"]["service_worker"]
    # Firefox MV3 uses event pages instead of background service workers.
    manifest["background"] = {"scripts": [worker]}
    manifest["browser_specific_settings"] = {
        "gecko": {
            "id": "jrlist@kaiht-ladiant.github.io",
            # data_collection_permissions is supported from Firefox 140.
            "strict_min_version": "140.0",
            "data_collection_permissions": {"required": ["none"]},
        },
        "gecko_android": {"strict_min_version": "142.0"},
    }
    return manifest


def pack() -> None:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    manifest = firefox_manifest(manifest)

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    for dirname in INCLUDE_DIRS:
        base = ROOT / dirname
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT)
            if any(part.startswith(".") for part in rel.parts):
                continue
            target = OUT / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)

    license_path = ROOT / "LICENSE"
    if license_path.is_file():
        shutil.copy2(license_path, OUT / "LICENSE")

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(OUT.rglob("*")):
            if path.is_file():
                zf.write(path, arcname=path.relative_to(OUT).as_posix())

    print(f"[+] wrote {OUT / 'manifest.json'}")
    print(f"[+] wrote {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    pack()
