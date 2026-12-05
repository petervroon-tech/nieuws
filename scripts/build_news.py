#!/usr/bin/env python3
"""Genereert static/data/news.json voor GitHub Pages."""

from datetime import datetime, timezone
import json
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from server import refresh_cache  # noqa: E402


def main() -> None:
    items, statuses, last_updated = refresh_cache(force=True)
    sources = sorted({item["source"] for item in items})
    out_dir = os.path.join(ROOT_DIR, "static", "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "news.json")
    payload = {
        "lastUpdated": datetime.fromtimestamp(last_updated, tz=timezone.utc).isoformat(),
        "sources": sources,
        "sourcesStatus": statuses,
        "items": items,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print(f"Geschreven: {out_path} ({len(items)} items)")


if __name__ == "__main__":
    main()
