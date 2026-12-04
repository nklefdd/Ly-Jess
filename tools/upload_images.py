import argparse
import mimetypes
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from decouple import config

try:
    import boto3
except ImportError:
    sys.exit("boto3 is not installed: pip install boto3")

ROOT = Path(__file__).resolve().parent.parent
IMAGE_GROUPS = ("products", "brands")
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
CACHE_CONTROL = "public, max-age=604800"


def make_client():
    account_id = config("R2_ACCOUNT_ID", default="")
    access_key = config("R2_ACCESS_KEY_ID", default="")
    secret_key = config("R2_SECRET_ACCESS_KEY", default="")
    if not (account_id and access_key and secret_key):
        sys.exit("Fill R2_ACCOUNT_ID, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY in .env")
    return boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
    )


def existing_keys(client, bucket, prefix):
    keys = set()
    paginator = client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        keys.update(item["Key"] for item in page.get("Contents", []))
    return keys


def upload(client, bucket, prefix, path):
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    client.upload_file(
        str(path),
        bucket,
        prefix + path.name,
        ExtraArgs={"ContentType": content_type, "CacheControl": CACHE_CONTROL},
    )


def main():
    parser = argparse.ArgumentParser(description="Upload storefront images to Cloudflare R2")
    parser.add_argument("--group", choices=IMAGE_GROUPS, default="products")
    parser.add_argument("--dry-run", action="store_true", help="only show the plan")
    parser.add_argument("--force", action="store_true", help="re-upload existing files")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    prefix = f"img/{args.group}/"
    directory = ROOT / "frontend" / prefix
    if not directory.is_dir():
        sys.exit(f"Folder not found: {directory}")
    files = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONS)

    bucket = config("R2_BUCKET", default="ly-jess-images")
    client = make_client()
    done = set() if args.force else existing_keys(client, bucket, prefix)
    todo = [p for p in files if prefix + p.name not in done]
    size_mb = sum(p.stat().st_size for p in todo) / 1024 / 1024

    print(f"Local photos: {len(files)}, already in bucket: {len(files) - len(todo)}")
    print(f"To upload: {len(todo)} files, {size_mb:.1f} MB -> bucket '{bucket}'")
    if args.dry_run or not todo:
        return

    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(upload, client, bucket, prefix, p): p for p in todo}
        for i, future in enumerate(as_completed(futures), 1):
            path = futures[future]
            try:
                future.result()
            except Exception as error:  # noqa: BLE001 - report and continue
                failed.append(path.name)
                print(f"  ! {path.name}: {error}")
            if i % 100 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}")

    print(f"Uploaded: {len(todo) - len(failed)}, failed: {len(failed)}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
