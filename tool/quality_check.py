#!/usr/bin/env python3
"""Gerbang kualitas konten dan video Paycheck Playbook.

Dijalankan sebelum build/publish. Gagal (exit 1) kalau ada:
- post/Reel duplikat
- caption tanpa CTA share / disclaimer / hashtag US
- overlay terpotong (lebih dari 3 baris atau melewati margin)
- video tanpa audio, resolusi salah, atau durasi tidak cocok
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "content" / "bank.json"
REELS = ROOT / "tool" / "content" / "reels.json"
OUT = ROOT / "output"
DISCLAIMER = "For educational purposes only. Not financial advice."
NON_US = re.compile(r"\b(RM|Ringgit|WIB|Shopee|Indonesia|Jakarta|rupiah|sen\b)\b", re.I)
RISKY = re.compile(r"\b(risk[- ]free|guaranteed returns?|pasti untung|dijamin)\b", re.I)

errors = []
warnings = []


def norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def check_duplicates(items, label, field):
    seen = {}
    for item in items:
        key = norm(item.get(field))
        if not key:
            continue
        if key in seen:
            errors.append(f"{label}: {item.get('id')} duplikat {field} dengan {seen[key]}")
        else:
            seen[key] = item.get("id")


def check_bank(bank):
    check_duplicates(bank, "bank", "message")
    check_duplicates(bank, "bank", "title")
    for post in bank:
        pid = post.get("id", "?")
        msg = post.get("message", "")
        if len(msg) < 200:
            errors.append(f"bank {pid}: pesan terlalu pendek ({len(msg)} char)")
        if len(msg) > 1200:
            errors.append(f"bank {pid}: pesan terlalu panjang ({len(msg)} char)")
        if DISCLAIMER not in msg:
            errors.append(f"bank {pid}: disclaimer tidak ada")
        if "#USMoney" not in msg:
            errors.append(f"bank {pid}: hashtag #USMoney tidak ada")
        if NON_US.search(msg):
            errors.append(f"bank {pid}: istilah non-US terdeteksi")
        if RISKY.search(msg):
            errors.append(f"bank {pid}: klaim berisiko terdeteksi")
        if msg.count("\n") < 3:
            warnings.append(f"bank {pid}: struktur terlalu padat")


def check_reels(reels):
    check_duplicates(list(reels.values()), "reel", "title")
    check_duplicates(list(reels.values()), "reel", "vo")
    check_duplicates(list(reels.values()), "reel", "caption")
    try:
        sys.path.insert(0, str(ROOT / "tool"))
        from factory import prepare_overlay
    except Exception as exc:  # pragma: no cover
        errors.append(f"gagal import prepare_overlay: {exc}")
        prepare_overlay = None

    for rid, reel in reels.items():
        for field in ("title", "vo", "overlays", "stock_queries", "caption"):
            if not reel.get(field):
                errors.append(f"reel {rid}: field {field} kosong")
        vo = reel.get("vo", "")
        words = len(vo.split())
        if words < 30 or words > 100:
            errors.append(f"reel {rid}: VO {words} kata (target 30-100)")
        caption = reel.get("caption", "")
        if "share this" not in caption.lower():
            errors.append(f"reel {rid}: caption tanpa CTA share")
        if DISCLAIMER not in caption:
            errors.append(f"reel {rid}: caption tanpa disclaimer")
        if "#USMoney" not in caption:
            errors.append(f"reel {rid}: caption tanpa #USMoney")
        overlays = reel.get("overlays", [])
        if len(overlays) < 3:
            errors.append(f"reel {rid}: overlay kurang dari 3")
        if len(set(norm(x) for x in overlays)) != len(overlays):
            errors.append(f"reel {rid}: overlay duplikat")
        if len(reel.get("stock_queries", [])) < 3:
            errors.append(f"reel {rid}: stock query kurang dari 3")
        if prepare_overlay:
            for text in overlays:
                wrapped, size, border, _ = prepare_overlay(text)
                if "…" in wrapped:
                    errors.append(f"reel {rid}: overlay terpotong: {text!r}")
                widest = max((len(line) for line in wrapped.split("\n")), default=0)
                if widest * size * 0.62 + 2 * border > 990:
                    errors.append(f"reel {rid}: overlay terlalu lebar: {text!r}")
        first = re.split(r"(?<=[.!?])\s", vo, maxsplit=1)[0]
        if len(first.split()) > 18:
            warnings.append(f"reel {rid}: hook panjang ({len(first.split())} kata)")


def probe(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,width,height",
         "-of", "json", str(path)], text=True, capture_output=True)
    if r.returncode != 0:
        return None
    return json.loads(r.stdout or "{}")


def check_videos():
    if not OUT.exists():
        return
    for video in sorted(OUT.glob("*.mp4")):
        info = probe(video)
        if not info:
            errors.append(f"video {video.name}: tidak bisa dibaca")
            continue
        streams = info.get("streams", [])
        v = next((s for s in streams if s.get("codec_type") == "video"), {})
        a = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if (v.get("width"), v.get("height")) != (1080, 1920):
            errors.append(f"video {video.name}: resolusi {v.get('width')}x{v.get('height')}")
        if not a:
            errors.append(f"video {video.name}: tidak ada audio")
        if video.stat().st_size < 50000:
            errors.append(f"video {video.name}: file terlalu kecil")
        try:
            dur = float(info.get("format", {}).get("duration", 0))
        except (TypeError, ValueError):
            dur = 0
        if dur < 5:
            errors.append(f"video {video.name}: durasi {dur:.1f}s terlalu pendek")
        if a:
            vol = subprocess.run(
                ["ffmpeg", "-v", "info", "-i", str(video), "-af", "volumedetect",
                 "-f", "null", "-"], text=True, capture_output=True)
            m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", vol.stderr)
            if m and float(m.group(1)) < -45:
                errors.append(f"video {video.name}: audio hampir diam ({m.group(1)} dB)")


def main():
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    reels = json.loads(REELS.read_text(encoding="utf-8"))
    check_bank(bank)
    check_reels(reels)
    check_videos()
    print(f"quality: bank {len(bank)} post, reels {len(reels)} skrip, "
          f"video {len(list(OUT.glob('*.mp4'))) if OUT.exists() else 0}")
    for w in warnings:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  ERROR {e}")
    if errors:
        print(f"quality: GAGAL ({len(errors)} error, {len(warnings)} warning)")
        return 1
    print(f"quality: LULUS ({len(warnings)} warning)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
