#!/usr/bin/env python3
"""Geser post teks terjadwal dari 12:15 ET ke 09:00 ET.

Tujuannya agar tidak bertabrakan dengan Reel harian pukul 12:00 ET.
Jalankan dengan --yes untuk benar-benar mengubah jadwal.
"""
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "content" / "bank.json"
CFG = ROOT / "tool" / "config.env"


def load_cfg():
    cfg = {}
    for line in CFG.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def api_post(path, params):
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"https://graph.facebook.com/{path}", data=data)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def main():
    apply = "--yes" in sys.argv
    cfg = load_cfg()
    page, token = cfg.get("PAGE_ID", ""), cfg.get("PAGE_ACCESS_TOKEN", "")
    if not page or not token:
        print("ERROR: PAGE_ID / PAGE_ACCESS_TOKEN kosong")
        return 1
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    changed = 0
    for post in bank:
        if not post.get("used") or not post.get("post_id") or not post.get("scheduled_at"):
            continue
        try:
            when = datetime.fromisoformat(post["scheduled_at"])
        except ValueError:
            continue
        if when.hour == 9 and when.minute == 0:
            continue
        if when < datetime.now(timezone.utc):
            print(post["id"], "dilewati: sudah lewat")
            continue
        target = when.replace(hour=9, minute=0, second=0, microsecond=0)
        print(post["id"], post["scheduled_at"], "->", target.isoformat())
        if not apply:
            continue
        try:
            res = api_post(post["post_id"], {
                "published": "false",
                "scheduled_publish_time": int(target.timestamp()),
                "access_token": token,
            })
            if res.get("success") or res.get("id"):
                post["scheduled_at"] = target.isoformat()
                changed += 1
            else:
                print("  GAGAL:", str(res)[:160])
        except Exception as exc:
            print("  GAGAL:", str(exc)[:160])
    if apply:
        BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
        print(f"selesai: {changed} post digeser ke 09:00 ET")
    else:
        print("dry-run — tambahkan --yes untuk mengubah jadwal")
    return 0


if __name__ == "__main__":
    sys.exit(main())
