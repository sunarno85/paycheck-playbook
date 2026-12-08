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
URLS = ROOT / "tool" / "content" / "reel_urls.json"
BANK = ROOT / "content" / "bank.json"
LAST = ROOT / "tool" / "content" / "last_publish.json"
STATE = ROOT / "tool" / "content" / "reel_state.json"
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


def _known_url(reel_id):
    """URL Reel yang sudah pernah tayang, disimpan supaya tidak bergantung
    pada caption (caption sering diedit setelah publish)."""
    if not URLS.exists():
        return ""
    try:
        data = json.loads(URLS.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ""
    return _absolute((data.get(reel_id) or "").strip())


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
        try:
            vids = api(f"{PAGE}/videos",
                       fields="id,description,created_time,permalink_url",
                       limit="100").get("data", [])
        except (urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
            print(f"  cari caption gagal: {str(exc)[:100]}")
            return ""
        for v in vids:
            if (v.get("description") or "").strip() == caption.strip():
                return _absolute(v.get("permalink_url"))
        if i < attempts - 1:
            time.sleep(delay)
    return ""


_POST_INDEX = {}


def _norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def _post_index():
    """Peta prefix pesan -> post_id untuk post tayang & terjadwal."""
    if "v" in _POST_INDEX:
        return _POST_INDEX["v"]
    index = {}
    params = {"fields": "id,message", "limit": "100", "access_token": TOKEN}
    for edge in ("scheduled_posts", "posts"):
        url = (f"https://graph.facebook.com/v27.0/{PAGE}/{edge}?"
               + urllib.parse.urlencode(params))
        while url:
            try:
                with urllib.request.urlopen(url, timeout=30) as resp:
                    data = json.load(resp)
            except urllib.error.HTTPError:
                break
            for item in data.get("data", []):
                key = _norm(item.get("message"))[:70]
                if key:
                    index.setdefault(key, item.get("id", ""))
            url = data.get("paging", {}).get("next")
    _POST_INDEX["v"] = index
    return index


def resolve_target(token):
    """Target boleh berupa post_id Facebook atau id bank (mis. B27)."""
    token = (token or "").strip()
    if not (token.startswith("B") and token[1:].isdigit()):
        return token
    if not BANK.exists():
        return ""
    try:
        bank = json.loads(BANK.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ""
    entry = next((p for p in bank if p.get("id") == token), None)
    if not entry:
        print(f"  {token}: tidak ada di bank.json")
        return ""
    return _post_index().get(_norm(entry.get("message"))[:70], "")


def _published(reel_id):
    """True bila Reel ini sudah masuk antrean tayang (<= last di state)."""
    try:
        last = json.loads(STATE.read_text(encoding="utf-8")).get("last", "")
        return int(reel_id[1:]) <= int(last[1:])
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return True


def _remember_url(reel_id, url):
    """Simpan URL yang berhasil ditemukan agar run berikutnya deterministik."""
    try:
        data = json.loads(URLS.read_text(encoding="utf-8")) if URLS.exists() else {}
    except json.JSONDecodeError:
        data = {}
    if data.get(reel_id) == url:
        return
    data[reel_id] = url
    ordered = dict(sorted(data.items(), key=lambda kv: int(re.sub(r"\D", "", kv[0]) or 0)))
    URLS.write_text(json.dumps(ordered, indent=2) + "\n", encoding="utf-8")
    print(f"  simpan URL {reel_id} -> reel_urls.json")


def resolve_reel_url(reel_id, caption, force=False):
    url = _known_url(reel_id) or _from_last_publish(reel_id)
    if url:
        return url
    if not force and not _published(reel_id):
        return ""
    return find_reel_url(caption)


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
        try:
            url = resolve_reel_url(rid, reel.get("caption", ""),
                                   force=bool(args.reel and rid == args.reel))
        except Exception as exc:
            print(f"{rid}: gagal resolve URL: {str(exc)[:120]}")
            continue
        if not url:
            print(f"{rid}: video belum ditemukan (belum tayang/masih proses) — dilewati")
            continue
        print(f"{rid}: {url}")
        _remember_url(rid, url)
        for token in post_ids:
            pid = resolve_target(token)
            if not pid:
                print(f"  SKIP {token}: belum tayang/terjadwal")
                continue
            try:
                if set_link(pid, url, token):
                    changed += 1
            except urllib.error.HTTPError as exc:
                detail = exc.read()[:160].decode("utf-8", "ignore")
                print(f"  ERR {token}: {exc.code} {detail}")
    print(f"selesai: {changed} post diperbarui")
    return 0


if __name__ == "__main__":
    sys.exit(main())
