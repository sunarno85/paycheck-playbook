#!/usr/bin/env python3
"""Bangun ulang antrean post teks agar sesuai strategi 3x/minggu.

Kondisi lama bisa menyisakan post terjadwal setiap hari (warisan jadwal
sebelum strategi video-first). Skrip ini:

- menghapus semua post teks yang sedang terjadwal di Facebook,
- menjadwalkan ulang `--keep` post pertama ke Senin/Rabu/Jumat 09:00 ET,
- mengembalikan sisanya ke bank sebagai pending agar dijadwalkan
  bertahap oleh workflow mingguan.

Default hanya menampilkan rencana (dry-run). Tambahkan --yes untuk
benar-benar mengubah Facebook dan content/bank.json.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tool"))
import control_panel as cp  # noqa: E402


def slots(count):
    """Tanggal Senin/Rabu/Jumat berikutnya, mulai besok (ET)."""
    cursor = datetime.now(timezone.utc).date() + timedelta(days=1)
    picked = []
    while len(picked) < count:
        if cursor.weekday() in (0, 2, 4):
            picked.append(cursor)
        cursor += timedelta(days=1)
    return picked


def when_et(day, hour=9):
    offset = timezone(timedelta(hours=cp.et_offset(day)))
    return datetime(day.year, day.month, day.day, hour, 0, tzinfo=offset)


def delete_post(post_id):
    data = urllib.parse.urlencode({"access_token": cp.TOKEN}).encode()
    req = urllib.request.Request(
        f"https://graph.facebook.com/{post_id}", data=data, method="DELETE")
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.load(resp)


def fetch_scheduled():
    return cp.api_get(f"{cp.PAGE}/scheduled_posts",
                      fields="id,message,scheduled_publish_time",
                      limit="100").get("data", [])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", type=int, default=6,
                        help="jumlah post yang tetap dijadwalkan (default 6)")
    parser.add_argument("--yes", action="store_true",
                        help="benar-benar terapkan perubahan")
    args = parser.parse_args()

    if not cp.PAGE or not cp.TOKEN:
        raise SystemExit("ERROR: PAGE_ID / PAGE_ACCESS_TOKEN tidak ada")

    bank = cp.load_bank()
    by_msg = {(p.get("message") or "").strip(): p for p in bank}
    scheduled = fetch_scheduled()
    live_ids = {item.get("id") for item in scheduled}

    tracked, unmatched = [], []
    seen = set()
    for item in sorted(scheduled, key=lambda x: x.get("scheduled_publish_time", 0)):
        post = by_msg.get((item.get("message") or "").strip())
        if not post:
            unmatched.append((item, post))
            continue
        tracked.append((item, post))
        seen.add(post["id"])
    if unmatched:
        print(f"ABORT: {len(unmatched)} post terjadwal tidak cocok dengan bank.")
        for item, _ in unmatched[:5]:
            print("  -", item.get("id"), (item.get("message") or "")[:50])
        return 1

    # Post yang tercatat di bank sebagai terjadwal tetapi sudah tidak ada di
    # Facebook (mis. terhapus manual) tetap perlu dijadwalkan ulang.
    now = datetime.now(timezone.utc)
    for post in bank:
        if post["id"] in seen or not post.get("used"):
            continue
        try:
            when = datetime.fromisoformat(post.get("scheduled_at") or "")
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        if when <= now:
            continue
        tracked.append(({"id": post.get("post_id"),
                         "message": post.get("message"),
                         "scheduled_publish_time": int(when.timestamp())}, post))
        seen.add(post["id"])

    if not tracked:
        print("Tidak ada post terjadwal. Tidak ada yang perlu diubah.")
        return 0

    tracked.sort(key=lambda x: x[0].get("scheduled_publish_time", 0))
    keep = tracked[:max(0, args.keep)]
    drop = tracked[len(keep):]
    days = slots(len(keep))
    plan = [(post, when_et(day)) for (_, post), day in zip(keep, days)]

    print(f"Terjadwal sekarang: {len(tracked)} post")
    print(f"Tetap dijadwalkan: {len(plan)} post (3x/minggu, 09:00 ET)")
    for post, when in plan:
        print(f"  {post['id']} {when.isoformat()}  {post['title']}")
    print(f"Dikembalikan ke pending: {len(drop)} post")
    for _, post in drop:
        print(f"  {post['id']}  {post['title']}")

    if not args.yes:
        print("\nDRY-RUN. Tambahkan --yes untuk menerapkan.")
        return 0

    # 1. Hapus semua post terjadwal yang terlacak.
    failed = []
    for item, post in tracked:
        if item.get("id") not in live_ids:
            print(f"lewati {post['id']}: sudah tidak ada di Facebook")
            continue
        try:
            delete_post(item["id"])
            print(f"hapus {post['id']}")
        except urllib.error.HTTPError as exc:
            failed.append((post["id"], exc.code, exc.read()[:120].decode("utf-8", "ignore")))
        except Exception as exc:  # noqa: BLE001
            failed.append((post["id"], "?", str(exc)[:120]))
        time.sleep(0.5)
    if failed:
        print("\nABORT: gagal menghapus sebagian post; bank tidak diubah.")
        for item in failed:
            print("  ", item)
        return 1

    # 2. Jadwalkan ulang post yang dipertahankan.
    for post, when in plan:
        try:
            res = cp.api_post(f"{cp.PAGE}/feed",
                              message=post["message"],
                              published="false",
                              scheduled_publish_time=int(when.timestamp()))
            if not res.get("id"):
                raise RuntimeError(str(res)[:120])
            post["used"] = True
            post["scheduled_at"] = when.isoformat()
            post["post_id"] = res["id"]
            print(f"jadwal {post['id']} -> {when.isoformat()} ({res['id']})")
        except Exception as exc:  # noqa: BLE001
            post["used"] = False
            post["scheduled_at"] = None
            post["post_id"] = None
            print(f"GAGAL jadwal {post['id']}: {str(exc)[:120]}")
        time.sleep(0.5)

    # 3. Kembalikan sisanya ke pending.
    for _, post in drop:
        post["used"] = False
        post["scheduled_at"] = None
        post["post_id"] = None
    cp.save_bank(bank)

    # 4. Verifikasi.
    now = fetch_scheduled()
    print(f"\nVerifikasi: {len(now)} post terjadwal di Facebook.")
    for item in sorted(now, key=lambda x: x.get("scheduled_publish_time", 0)):
        when = datetime.fromtimestamp(
            item.get("scheduled_publish_time", 0),
            timezone(timedelta(hours=cp.et_offset(datetime.fromtimestamp(
                item.get("scheduled_publish_time", 0), timezone.utc).date()))))
        post = by_msg.get((item.get("message") or "").strip())
        print(f"  {when.strftime('%Y-%m-%d %H:%M ET')}  {post['id'] if post else '?'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
