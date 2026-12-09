"""Download every image referenced in question_bank.db into media/ (skips files already there).

Usage: python crawler/download_media.py
"""
import json
import random
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "question_bank.db"
MEDIA = ROOT / "media"
ALLOWED_HOST = "asset.moon.vn"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    MEDIA.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    urls = set()
    for (m,) in con.execute("SELECT media FROM questions WHERE media IS NOT NULL"):
        urls.update(json.loads(m))
    urls.update(u for (u,) in con.execute("SELECT url FROM lesson_media"))
    todo = [u for u in sorted(urls) if urllib.request.urlparse(u).hostname == ALLOWED_HOST
            and not (MEDIA / u.rsplit("/", 1)[-1]).exists()]
    print(f"{len(urls)} ảnh, cần tải {len(todo)}")
    ok = fail = 0
    for u in todo:
        dest = MEDIA / u.rsplit("/", 1)[-1]
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://moon.vn/"})
            with urllib.request.urlopen(req, timeout=30) as r:
                dest.write_bytes(r.read())
            ok += 1
        except Exception as e:  # noqa: BLE001
            fail += 1
            print("  ! lỗi", u, e)
        time.sleep(0.3 + random.random() * 0.4)
    print(f"Xong: {ok} tải mới, {fail} lỗi")


if __name__ == "__main__":
    main()
