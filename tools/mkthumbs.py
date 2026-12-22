#!/usr/bin/env python3
"""Generate missing thumbnail sizes for the YOBE shop.

Reads the shop's public Firebase data (shop/img: id -> data URI) and writes:
  thumbs/<id>.webp     563px wide  (product page / large screens)
  thumbs/s/<id>.webp   400px wide  (grid cards on phones)

Existing files are never overwritten, so re-running is cheap and safe.
Designed to run from a GitHub Action after the admin adds new products.
"""
import base64
import io
import json
import os
import sys
import urllib.request

from PIL import Image

DB = "https://majnoon-a3785-default-rtdb.europe-west1.firebasedatabase.app/shop/img.json"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "thumbs")
LARGE, SMALL, Q = 563, 400, 80


def fetch_images():
    req = urllib.request.Request(DB, headers={"User-Agent": "yobe-thumbs/1"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def save(im, path, width):
    w, h = im.size
    if w > width:
        im = im.resize((width, max(1, round(h * width / w))), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, "WEBP", quality=Q, method=6)


def main():
    data = fetch_images()
    made = 0
    for pid, uri in data.items():
        if not isinstance(uri, str) or not uri.startswith("data:image"):
            continue
        safe = pid.replace("/", "_")
        big = os.path.join(ROOT, safe + ".webp")
        small = os.path.join(ROOT, "s", safe + ".webp")
        if os.path.exists(big) and os.path.exists(small):
            continue
        try:
            im = Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1]))).convert("RGB")
        except Exception as e:  # noqa: BLE001
            print("skip", pid, e, file=sys.stderr)
            continue
        if not os.path.exists(big):
            save(im, big, LARGE)
            made += 1
        if not os.path.exists(small):
            save(im, small, SMALL)
            made += 1
    print("thumbnails written:", made)


if __name__ == "__main__":
    main()
