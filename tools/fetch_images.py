from collections import Counter
import hashlib
import json
import time
from tempfile import NamedTemporaryFile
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
    name = product["name"]
    queries = [
        f"{name} {product['size']}",
        f"{name} склад упаковка",
        f"{name} {product['brand']}",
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
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=DATA.parent, delete=False) as output:
        json.dump(data, output, ensure_ascii=False, indent=2)
        output.write("\n")
        temporary = Path(output.name)
    temporary.replace(DATA)


def gallery(product):
    photos = product.get("images") or ([product["image"]] if product.get("image") else [])
    return list(dict.fromkeys(photos))


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    counters = Counter()
    products = {}
    for product in data["products"]:
        cat = product["category"]
        counters[cat] += 1
        sku = product.get("sku") or f"{cat}-{counters[cat]:02d}"
        products[sku] = product

    inherited = downloaded = incomplete = 0
    with DDGS() as ddgs:
        for sku, product in products.items():
            paths = gallery(product)
            if len(paths) >= 3:
                continue

            source_sku = product.get("photo_source_sku")
            if source_sku in products:
                inherited_paths = gallery(products[source_sku])
                if inherited_paths:
                    paths = list(dict.fromkeys([*paths, *inherited_paths]))[:MAX_PHOTOS]
                    inherited += 1

            if len(paths) < 3:
                print(f"{sku}: {product['name']} {product['size']}", flush=True)
                seen = set()
                for path in paths:
                    local = ROOT / "frontend" / path
                    if local.is_file():
                        seen.add(hashlib.md5(local.read_bytes()).hexdigest())
                photos = collect_photos(ddgs, product, seen, MAX_PHOTOS - len(paths))
                for n, (content, ext) in enumerate(photos, start=len(paths) + 1):
                    filename = f"{sku}-{n}{ext}"
                    (IMG_DIR / filename).write_bytes(content)
                    paths.append(f"img/products/{filename}")
                    downloaded += 1

            if len(paths) < 3:
                incomplete += 1
            if paths and paths != gallery(product):
                product["images"] = paths
                product["image"] = paths[0]
                if not source_sku:
                    save(data)

    save(data)
    print(f"Done: {inherited} galleries reused, {downloaded} files downloaded, "
          f"{incomplete} products with fewer than 3 photos.")


if __name__ == "__main__":
    main()
