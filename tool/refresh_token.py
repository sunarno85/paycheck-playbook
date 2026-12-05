#!/usr/bin/env python3
"""Validasi user token, ambil Page token, simpan ke config.env + GitHub secret.

Jalankan setelah menyimpan user token ke ~/facebook_token (chmod 600).
Tidak pernah mencetak nilai token.
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "tool" / "config.env"
USER_TOKEN = Path.home() / "facebook_token"
GH_TOKEN = Path.home() / "token_github"
REPO = "sunarno85/paycheck-playbook"


def api(path, **params):
    url = f"https://graph.facebook.com/{path}?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)


def read_cfg():
    cfg = {}
    if CFG.exists():
        for line in CFG.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def write_cfg(cfg):
    lines = []
    if CFG.exists():
        lines = CFG.read_text(encoding="utf-8").splitlines()
    out, seen = [], set()
    for line in lines:
        if "=" in line and not line.strip().startswith("#"):
            k = line.split("=", 1)[0].strip()
            if k in cfg:
                out.append(f"{k}={cfg[k]}")
                seen.add(k)
                continue
        out.append(line)
    for k, v in cfg.items():
        if k not in seen:
            out.append(f"{k}={v}")
    CFG.write_text("\n".join(out) + "\n", encoding="utf-8")
    CFG.chmod(0o600)


def main():
    if not USER_TOKEN.exists() or not USER_TOKEN.read_text().strip():
        print(f"ERROR: {USER_TOKEN} kosong. Simpan user token dulu.")
        return 1
    raw = USER_TOKEN.read_text().strip()
    # Terima token mentah atau seluruh URL redirect yang berisi access_token.
    match = re.search(r"access_token=([^&\s]+)", raw)
    token = urllib.parse.unquote(match.group(1)) if match else raw
    if match:
        USER_TOKEN.write_text(token + "\n", encoding="utf-8")
        USER_TOKEN.chmod(0o600)
    try:
        dbg = api("debug_token", input_token=token, access_token=token).get("data", {})
    except Exception as exc:
        print(f"ERROR: token tidak bisa divalidasi: {str(exc)[:160]}")
        return 1
    if not dbg.get("is_valid"):
        print("ERROR: token Facebook tidak valid / sudah kedaluwarsa.")
        return 1
    print("Token user valid. Scope:", ",".join(dbg.get("scopes", [])))

    cfg = read_cfg()
    page_id = cfg.get("PAGE_ID", "")
    try:
        accounts = api("me/accounts", fields="id,name,access_token",
                       access_token=token).get("data", [])
    except Exception as exc:
        print(f"ERROR: gagal ambil Page: {str(exc)[:160]}")
        return 1
    page = next((a for a in accounts if a.get("id") == page_id), None)
    if not page:
        page = next((a for a in accounts
                     if a.get("name", "").lower() == "paycheck playbook"), None)
    if not page or not page.get("access_token"):
        print("ERROR: Page Paycheck Playbook tidak ditemukan di akun ini.")
        return 1

    page_token = page["access_token"]
    try:
        pdbg = api("debug_token", input_token=page_token,
                   access_token=page_token).get("data", {})
    except Exception:
        pdbg = {}
    expires = pdbg.get("expires_at") or 0
    if expires:
        days = (datetime.fromtimestamp(expires, timezone.utc) -
                datetime.now(timezone.utc)).days
        print(f"Page token berlaku ±{days} hari.")
        if days < 7:
            print("PERINGATAN: token sebentar lagi habis. Perpanjang user token dulu.")
    else:
        print("Page token tidak menunjukkan tanggal kedaluwarsa.")

    cfg["PAGE_ID"] = page["id"]
    cfg["PAGE_ACCESS_TOKEN"] = page_token
    write_cfg(cfg)
    cfg_env = os.environ.copy()
    if GH_TOKEN.exists():
        cfg_env["GH_TOKEN"] = GH_TOKEN.read_text().strip()
    r = subprocess.run(
        ["gh", "secret", "set", "PAGE_ACCESS_TOKEN", "--repo", REPO],
        input=page_token, text=True, capture_output=True, env=cfg_env)
    if r.returncode != 0:
        print("ERROR: gagal update GitHub secret:", (r.stderr or r.stdout)[-160:])
        return 1
    print("Selesai: config.env + GitHub secret PAGE_ACCESS_TOKEN diperbarui.")
    print("Page:", page.get("name"), page.get("id"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
