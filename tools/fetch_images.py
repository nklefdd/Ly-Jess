"""Download product photos for data/products.json.

Usage (from the project root):
    pip install ddgs
    python tools/fetch_images.py

For every product the script saves up to MAX_PHOTOS different photos to
frontend/img/products/ and fills two fields:
    "images" - list of all photos, the first one is the cover
    "image"  - the cover photo (same as images[0])

Products that already have photos are skipped, so the script can be re-run
after an interruption.
"""
import hashlib
import json
import time
from pathlib import Path

import requests

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "products.json"
IMG_DIR = ROOT / "frontend" / "img" / "products"

MAX_PHOTOS = 4
EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
MIN_BYTES = 5_000


def download(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
    except requests.RequestException:
        return None, None
    ctype = resp.headers.get("Content-Type", "").split(";")[0].strip()
    if resp.status_code != 200 or ctype not in EXT or len(resp.content) < MIN_BYTES:
        return None, None
    return resp.content, EXT[ctype]


def search(ddgs, query):
    try:
        return ddgs.images(query, max_results=10)
    except Exception as exc:
        print(f"  search error: {exc}")
        return []


def collect_photos(ddgs, product, seen, limit):
    """Return up to `limit` (content, ext) photos not in `seen`, cover first."""
    name = product["name"]
    queries = [
        f"{name} {product['size']}",        # cover: front of the package
        f"{name} склад упаковка",           # back of the package
        f"{name} {product['brand']}",       # other angles
    ]
    photos = []
    for query in queries:
        for item in search(ddgs, query):
            if len(photos) >= limit:
                return photos
            content, ext = download(item.get("image", ""))
            if not content:
                continue
            digest = hashlib.md5(content).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            photos.append((content, ext))
        time.sleep(1.5)
    return photos


def save(data):
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    counters = {}
    ok = failed = 0

    with DDGS() as ddgs:
        for product in data["products"]:
            cat = product["category"]
            counters[cat] = counters.get(cat, 0) + 1
            if product.get("images"):
                continue

            stem = f"{cat}-{counters[cat]:02d}"
            print(f"{stem}: {product['name']} {product['size']}")

            # Keep a cover downloaded earlier and only add extra photos.
            paths, seen = [], set()
            cover = product.get("image")
            if cover and (ROOT / "frontend" / cover).is_file():
                paths.append(cover)
                seen.add(hashlib.md5((ROOT / "frontend" / cover).read_bytes()).hexdigest())

            photos = collect_photos(ddgs, product, seen, MAX_PHOTOS - len(paths))
            for n, (content, ext) in enumerate(photos, start=len(paths) + 1):
                filename = f"{stem}-{n}{ext}"
                (IMG_DIR / filename).write_bytes(content)
                paths.append(f"img/products/{filename}")

            if not paths:
                print("  not found")
                failed += 1
                continue
            product["images"] = paths
            product["image"] = paths[0]
            print(f"  {len(paths)} photo(s)")
            ok += 1
            save(data)

    print(f"\nDone: {ok} products with photos, {failed} not found.")


if __name__ == "__main__":
    main()
