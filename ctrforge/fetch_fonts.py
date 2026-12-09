#!/usr/bin/env python3
"""Fetch open-licensed (OFL) display fonts from the google/fonts repo via api.github.com.

api.github.com is the only GitHub host reachable from this sandbox (raw.githubusercontent.com
is not), so we pull individual files through the contents API and base64-decode them.
"""
import base64
import json
import os
import subprocess
import sys

FONTS = [
    ("Anton", "ofl/anton/Anton-Regular.ttf"),
    ("ArchivoBlack", "ofl/archivoblack/ArchivoBlack-Regular.ttf"),
    ("BebasNeue", "ofl/bebasneue/BebasNeue-Regular.ttf"),
    ("RussoOne", "ofl/russoone/RussoOne-Regular.ttf"),
    ("AlfaSlabOne", "ofl/alfaslabone/AlfaSlabOne-Regular.ttf"),
    ("Poppins-ExtraBold", "ofl/poppins/Poppins-ExtraBold.ttf"),
]

DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


def fetch(path, dest):
    url = f"https://api.github.com/repos/google/fonts/contents/{path}"
    out = subprocess.run(
        ["curl", "-sSL", "--max-time", "60", "-H", "Accept: application/vnd.github+json", url],
        capture_output=True,
    )
    if out.returncode != 0:
        return False, out.stderr.decode()[:200]
    try:
        meta = json.loads(out.stdout)
    except json.JSONDecodeError:
        return False, "non-JSON response"
    if "content" not in meta:
        return False, str(meta.get("message", "no content field"))[:200]
    data = base64.b64decode(meta["content"])
    with open(dest, "wb") as f:
        f.write(data)
    return True, f"{len(data)} bytes"


def main():
    os.makedirs(DEST, exist_ok=True)
    ok = 0
    for name, path in FONTS:
        dest = os.path.join(DEST, os.path.basename(path))
        if os.path.exists(dest) and os.path.getsize(dest) > 10000:
            print(f"[skip] {name:18s} already present")
            ok += 1
            continue
        success, msg = fetch(path, dest)
        print(f"[{'ok  ' if success else 'FAIL'}] {name:18s} {msg}")
        ok += 1 if success else 0
    print(f"\n{ok}/{len(FONTS)} fonts available in {DEST}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
