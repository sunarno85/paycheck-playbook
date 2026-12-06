#!/usr/bin/env python3
"""Tautkan Reel yang sudah tayang ke post teks lama yang relevan.

Dijalankan workflow setelah publish Reel. Idempoten: baris link lama
diganti, bukan ditumpuk, dan post yang sudah benar dilewati.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "tool" / "config.env"
REELS = ROOT / "tool" / "content" / "reels.json"
MAP = ROOT / "tool" / "content" / "text_reel_links.json"
LAST = ROOT / "tool" / "content" / "last_publish.json"
MARK = "For educational purposes only. Not financial advice."
LINK_RE = re.compile(r"\n*▶ Watch the 40-second version: \S+\n*")

cfg = {}
if CFG.exists():
    for line in CFG.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
PAGE = os.environ.get("PAGE_ID") or cfg.get("PAGE_ID", "")
TOKEN = os.environ.get("PAGE_ACCESS_TOKEN") or cfg.get("PAGE_ACCESS_TOKEN", "")
if not PAGE or not TOKEN:
    raise SystemExit("ERROR: PAGE_ID / PAGE_ACCESS_TOKEN tidak ada")


def api(path, **params):
    params["access_token"] = TOKEN
    url = f"https://graph.facebook.com/v27.0/{path}?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)


def api_post(path, **fields):
    data = urllib.parse.urlencode({**fields, "access_token": TOKEN}).encode()
    req = urllib.request.Request(
        f"https://graph.facebook.com/v27.0/{path}", data=data, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def _absolute(perm):
    if not perm:
        return ""
    return perm if perm.startswith("http") else "https://www.facebook.com" + perm


def _from_last_publish(reel_id, attempts=6, delay=10):
    """Pakai post_id dari factory.publish (paling andal)."""
    if not LAST.exists():
        return ""
    try:
        data = json.loads(LAST.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ""
    if data.get("reel") != reel_id or not data.get("post_id"):
        return ""
    for i in range(attempts):
        try:
            perm = api(data["post_id"], fields="permalink_url").get("permalink_url", "")
            if perm:
                return _absolute(perm)
        except urllib.error.HTTPError:
            pass
        if i < attempts - 1:
            time.sleep(delay)
    return ""


def find_reel_url(caption, attempts=6, delay=10):
    """Fallback: cari URL Reel lewat caption unik."""
    for i in range(attempts):
        vids = api(f"{PAGE}/videos",
                   fields="id,description,created_time,permalink_url",
                   limit="100").get("data", [])
        for v in vids:
            if (v.get("description") or "").strip() == caption.strip():
                return _absolute(v.get("permalink_url"))
        if i < attempts - 1:
            time.sleep(delay)
    return ""


def resolve_reel_url(reel_id, caption):
    return _from_last_publish(reel_id) or find_reel_url(caption)


def set_link(post_id, url, label):
    msg = api(post_id, fields="message").get("message", "")
    if url in msg:
        print(f"  SKIP {label}: sudah ada")
        return False
    line = f"▶ Watch the 40-second version: {url}"
    cleaned = LINK_RE.sub("\n\n", msg)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if MARK in cleaned:
        new = cleaned.replace(MARK, line + "\n\n" + MARK, 1)
    else:
        new = cleaned + "\n\n" + line
    result = api_post(post_id, message=new)
    ok = result.get("success") is True
    print(f"  {'OK' if ok else 'FAIL'} {label}: {url}")
    return ok


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reel", help="hanya proses Reel ini, mis. R19")
    args = parser.parse_args()

    mapping = json.loads(MAP.read_text(encoding="utf-8"))
    reels = json.loads(REELS.read_text(encoding="utf-8"))
    targets = mapping.items()
    if args.reel:
        targets = [(args.reel, mapping.get(args.reel, []))]

    changed = 0
    for rid, post_ids in targets:
        if not post_ids:
            continue
        reel = reels.get(rid)
        if not reel:
            print(f"{rid}: tidak ada di reels.json")
            continue
        url = resolve_reel_url(rid, reel.get("caption", ""))
        if not url:
            print(f"{rid}: video belum ditemukan (belum tayang/masih proses) — dilewati")
            continue
        print(f"{rid}: {url}")
        for pid in post_ids:
            try:
                if set_link(pid, url, pid):
                    changed += 1
            except urllib.error.HTTPError as exc:
                detail = exc.read()[:160].decode("utf-8", "ignore")
                print(f"  ERR {pid}: {exc.code} {detail}")
    print(f"selesai: {changed} post diperbarui")
    return 0


if __name__ == "__main__":
    sys.exit(main())
