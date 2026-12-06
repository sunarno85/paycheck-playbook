#!/usr/bin/env python3
"""Kumpulkan komentar baru menjadi draf balasan (tanpa memposting).

Catatan: membalas sebagai Page lewat Graph API butuh izin
pages_manage_engagement + pages_read_user_content yang mensyaratkan App Review Meta.
Script ini sengaja hanya menulis draf agar tidak gagal berulang.
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "tool" / "config.env"
STATE = ROOT / "content" / "replied_comments.json"
DRAFTS = ROOT / "tool" / "replies_pending.md"
LIMIT = 10
SPLIT_URL = "https://sunarno85.github.io/paycheck-playbook/split-sheet.html"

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

TEMPLATES = {
    "split": [
        f"Sent — here's the one-page Paycheck Split Sheet: {SPLIT_URL} "
        "Start with your take-home pay, then fill 50/30/20. Educational only, not financial advice.",
        f"Here you go: {SPLIT_URL} — one page, five minutes on payday. "
        "Educational only, not financial advice.",
    ],
    "question": [
        "Great question — I'm planning a post on exactly this. Hit Follow so you don't miss it.",
        "Good question! I'll break it down in an upcoming post. Save the page to catch it.",
        "Thanks for asking — this deserves a proper post, and one is on the way.",
    ],
    "thanks": [
        "You're welcome — glad it was useful!",
        "Appreciate that. More practical posts coming soon.",
        "Happy it helped. See you on the next one!",
    ],
    "saved": [
        "That's the idea — save it and come back when payday rolls around.",
        "Nice. Small habits repeated beat big plans once.",
        "Exactly why I post these — easy to revisit when you need it.",
    ],
    "default": [
        "Appreciate you reading and commenting — more US money tips coming soon.",
        "Thanks for joining the conversation. Follow along for the next one.",
        "Thanks for sharing your take. More practical posts on the way.",
    ],
}


def api(path, **params):
    params["access_token"] = TOKEN
    url = f"https://graph.facebook.com/{path}?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)


def pick(message, ident):
    low = message.lower()
    if "split" in low:
        key = "split"
    elif "?" in message or any(w in low for w in ("how ", "what ", "why ", "should i")):
        key = "question"
    elif any(w in low for w in ("thank", "appreciate", "helpful")):
        key = "thanks"
    elif any(w in low for w in ("save", "saved", "sharing")):
        key = "saved"
    else:
        key = "default"
    options = TEMPLATES[key]
    return options[int(ident[-3:].replace("_", "0") or "0", 36) % len(options)]


def main():
    seen = set()
    if STATE.exists():
        seen = set(json.loads(STATE.read_text(encoding="utf-8")).get("ids", []))
    cutoff = datetime.now(timezone.utc) - timedelta(days=14)
    try:
        posts = api(f"{PAGE}/posts", fields="id", limit=20).get("data", [])
    except Exception as exc:
        print("Gagal ambil post:", str(exc)[:160])
        return
    drafts = []
    for post in posts:
        if len(drafts) >= LIMIT:
            break
        try:
            comments = api(post["id"] + "/comments",
                           fields="id,message,from,created_time", limit=50).get("data", [])
        except Exception:
            continue
        for c in comments:
            if len(drafts) >= LIMIT:
                break
            cid = c.get("id", "")
            msg = (c.get("message") or "").strip()
            author = c.get("from") or {}
            who = author.get("name", "?")
            created = c.get("created_time", "")
            if not cid or cid in seen or not msg:
                continue
            # Jangan buat draf balasan untuk komentar yang ditulis Page sendiri.
            if str(author.get("id", "")) == str(PAGE):
                seen.add(cid)
                continue
            try:
                when = datetime.fromisoformat(created.replace("Z", "+00:00"))
                if when < cutoff:
                    continue
            except ValueError:
                pass
            seen.add(cid)
            drafts.append((who, msg, pick(msg, cid)))
    if drafts:
        now = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M WIB")
        lines = [f"# Draf balasan — {now}", "",
                 "Salin manual di aplikasi Facebook (izin balas Page butuh App Review).",
                 "Hapus baris yang sudah dibalas.", ""]
        for who, msg, reply in drafts:
            lines += [f"- **{who}:** {msg}", f"  Balas: {reply}", ""]
        # Jangan timpa draf lama: workflow jalan tiap 6 jam dan balasan dikirim manual.
        prev = DRAFTS.read_text(encoding="utf-8") if DRAFTS.exists() else ""
        body = "\n".join(lines) + "\n"
        if prev.strip():
            body += "\n---\n\n" + prev
        DRAFTS.write_text(body, encoding="utf-8")
    STATE.write_text(json.dumps({"ids": sorted(seen)}, indent=2) + "\n", encoding="utf-8")
    print(f"selesai: {len(drafts)} draf baru, {len(seen)} komentar tercatat")


if __name__ == "__main__":
    main()
