#!/usr/bin/env python3
"""Helper token Facebook lewat browser HP.

Menyajikan halaman lokal di 127.0.0.1 supaya link OAuth yang panjang tidak
terpotong saat dikirim lewat chat. Setelah login, tempel URL akhir / token ke
halaman ini; helper menyimpan ke ~/facebook_token lalu menjalankan
refresh_token.py. Token tidak pernah ditampilkan di layar atau log.
"""
from __future__ import annotations

import html
import json
import re
import socket
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_ID = "3183018081903193"
PAGE_ID = "1541228159063639"
SCOPES = ("pages_show_list,pages_read_engagement,pages_manage_posts,read_insights,"
          "pages_read_user_content,pages_manage_engagement")
REDIRECT = "https://www.facebook.com/connect/login_success.html"
ROOT = Path(__file__).resolve().parent.parent
USER_TOKEN = Path.home() / "facebook_token"

OAUTH_URL = (
    "https://www.facebook.com/v27.0/dialog/oauth?"
    + urllib.parse.urlencode(
        {
            "client_id": APP_ID,
            "redirect_uri": REDIRECT,
            "response_type": "token",
            "scope": SCOPES,
            "auth_type": "rerequest",
            "display": "touch",
        }
    )
)
EXPLORER_URL = f"https://developers.facebook.com/tools/explorer/?app_id={APP_ID}"
SYSTEM_USERS_URL = "https://business.facebook.com/settings/system-users"


def redact(text: str) -> str:
    text = re.sub(r"access_token=[^&\s\"']+", "access_token=<disembunyikan>", text)
    text = re.sub(r"EAA[A-Za-z0-9._-]{20,}", "EAA<disembunyikan>", text)
    return text


def extract_token(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return ""
    # Tempelan berupa URL redirect (token ada di fragmen #access_token=...).
    match = re.search(r"access_token=([^&\s#\"']+)", raw)
    if match:
        return urllib.parse.unquote(match.group(1)).strip()
    # Tempelan berupa JSON dari Graph API Explorer.
    try:
        obj = json.loads(raw)
    except Exception:
        obj = None
    if isinstance(obj, dict):
        for key in ("access_token", "token"):
            value = obj.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    # Token mentah (tanpa spasi / tanda kutip).
    if re.fullmatch(r"[A-Za-z0-9._\-]+", raw):
        return raw
    return ""


def page(title: str, body: str) -> bytes:
    doc = f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>
:root{{color-scheme:dark}}
body{{font:16px/1.5 system-ui,-apple-system,sans-serif;margin:0;padding:20px;
background:#0b1220;color:#e8eefc;max-width:720px;margin:auto}}
h1{{font-size:1.35rem;margin:.2rem 0 1rem}}
h2{{font-size:1.05rem;margin:1.6rem 0 .5rem;color:#9fc2ff}}
.card{{background:#141d30;border:1px solid #24324d;border-radius:14px;padding:16px;margin:14px 0}}
a.btn,button{{display:block;width:100%;box-sizing:border-box;background:#1877f2;color:#fff;
border:0;border-radius:10px;padding:14px 16px;font-size:1rem;font-weight:600;
text-align:center;text-decoration:none;margin:10px 0;cursor:pointer}}
a.alt,button.alt{{background:#2b3a57}}
textarea{{width:100%;box-sizing:border-box;min-height:110px;border-radius:10px;border:1px solid #33456a;
background:#0f1728;color:#e8eefc;padding:12px;font-size:14px}}
pre{{white-space:pre-wrap;word-break:break-word;background:#0f1728;border-radius:10px;
padding:12px;font-size:13px;border:1px solid #24324d;max-height:340px;overflow:auto}}
code{{background:#0f1728;padding:2px 5px;border-radius:5px;font-size:.85em}}
.small{{font-size:.88rem;color:#a9b7d0}}
.ok{{color:#5ee08a}}.bad{{color:#ff8f8f}}
ul{{padding-left:20px}}li{{margin:.35rem 0}}
</style></head><body><h1>{html.escape(title)}</h1>{body}</body></html>"""
    return doc.encode("utf-8")


def index() -> bytes:
    oauth = html.escape(OAUTH_URL, quote=True)
    body = f"""
<p class="small">Halaman ini hanya berjalan di HP ini (<code>127.0.0.1</code>).
Token tidak dikirim ke mana pun selain Facebook Graph API.</p>

<div class="card">
<h2>Token sudah aktif? Perpanjang dulu</h2>
<p class="small">Token dari Explorer hanya berlaku ±1 hari. Kalau token sudah masuk,
segera perpanjang agar Reel harian tidak berhenti:</p>
<button type="button" class="alt" onclick="copyToken()">1. Copy token aktif</button>
<a class="btn" href="https://developers.facebook.com/tools/debug/accesstoken/" target="_blank" rel="noopener">2. Buka Access Token Debugger</a>
<p class="small">Di Debugger: tempel token → <b>Debug</b> → scroll ke bawah →
tap <b>Extend Access Token</b> → copy token baru → tempel di kotak bawah →
<b>Simpan &amp; aktifkan token</b>.</p>
</div>

<div class="card">
<h2>1. Buka izin Facebook</h2>
<a class="btn" href="{oauth}" target="_blank" rel="noopener">Buka halaman izin</a>
<p class="small">Login dengan akun Facebook yang menjadi <b>admin Page Paycheck Lab</b>.
Setujui semua izin yang diminta.</p>
</div>

<div class="card">
<h2>2. Salin URL akhir</h2>
<p class="small">Setelah menekan <b>Lanjutkan/Bolehkan</b>, browser pindah ke halaman
kosong <code>facebook.com/connect/login_success.html#access_token=...</code>.
Salin <b>seluruh URL</b> dari address bar (termasuk bagian setelah <code>#</code>).</p>
<p class="small">Kalau URL tidak muncul, buka menu <b>⋮ → Copy link address</b>.</p>
</div>

<div class="card">
<h2>3. Tempel di sini</h2>
<form method="post" action="/save">
<textarea name="token" inputmode="text" autocomplete="off" spellcheck="false"
placeholder="Tempel URL redirect atau token di sini..."></textarea>
<button type="button" class="alt" onclick="pasteClipboard()">Tempel dari clipboard</button>
<button type="submit">Simpan &amp; aktifkan token</button>
</form>
<p class="small">Kalau tombol clipboard tidak bekerja, tekan lama di kotak lalu pilih
<b>Paste</b>.</p>
<script>
async function copyToken() {{
  try {{
    const r = await fetch('/token', {{cache: 'no-store'}});
    if (!r.ok) throw new Error('no token');
    const text = (await r.text()).trim();
    await navigator.clipboard.writeText(text);
    alert('Token disalin. Buka Access Token Debugger, tempel di kotak Access Token, lalu Debug → Extend Access Token.');
  }} catch (err) {{
    alert('Gagal menyalin token. Pastikan token sudah tersimpan, lalu coba lagi.');
  }}
}}

async function pasteClipboard() {{
  const box = document.querySelector('textarea[name=token]');
  try {{
    const text = await navigator.clipboard.readText();
    if (!text) {{ alert('Clipboard kosong. Salin URL/token dulu.'); return; }}
    box.value = text;
    box.focus();
  }} catch (err) {{
    alert('Tidak bisa membaca clipboard otomatis. Tekan lama di kotak lalu pilih Paste.');
  }}
}}
</script>
</div>

<div class="card">
<h2>Kalau halaman izin tetap gagal</h2>
<p class="small">Coba jalur kedua ini, lalu tempel tokennya di kotak atas:</p>
<a class="alt btn" href="{html.escape(EXPLORER_URL, quote=True)}" target="_blank" rel="noopener">Buka Graph API Explorer</a>
<ul class="small">
<li>Pilih app <b>Paycheck Lab</b>.</li>
<li><b>Get User Access Token</b> → centang <code>pages_show_list</code>,
<code>pages_read_engagement</code>, <code>pages_manage_posts</code>,
<code>read_insights</code>, <code>pages_read_user_content</code>,
<code>pages_manage_engagement</code>.</li>
<li>Kalau <code>pages_read_user_content</code> tidak muncul/tidak bisa dicentang,
buka <b>App Review → Permissions and Features</b> di dashboard app lalu minta
akses permission itu (lihat <code>tool/GET_TOKEN.md</code>).</li>
<li><b>Generate Access Token</b> → izinkan → salin token.</li>
</ul>
<p class="small">Butuh token permanen? Business Suite →
<a href="{html.escape(SYSTEM_USERS_URL, quote=True)}" target="_blank" rel="noopener">System Users</a>
→ buat system user → beri akses Page + app → Generate Token (Never).</p>
</div>
"""
    return page("Aktifkan Token Facebook", body)


def run_refresh() -> tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tool" / "refresh_token.py")],
        cwd=str(ROOT),
        text=True,
        capture_output=True,
        timeout=180,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode == 0, redact(output.strip())


class Handler(BaseHTTPRequestHandler):
    server_version = "TokenHelper/1.0"

    def log_message(self, fmt: str, *args) -> None:  # jangan catat query/body
        sys.stderr.write("token-helper: %s\n" % (fmt % args))

    def send_html(self, status: int, data: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/token":
            if not USER_TOKEN.exists():
                self.send_error(404)
                return
            data = USER_TOKEN.read_text(encoding="utf-8").strip().encode("utf-8")
            if not data:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        if path not in ("/", "/index.html"):
            self.send_error(404)
            return
        self.send_html(200, index())

    def do_POST(self) -> None:
        if self.path.split("?", 1)[0] != "/save":
            self.send_error(404)
            return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 20000)
            data = self.rfile.read(length).decode("utf-8", "replace")
            fields = urllib.parse.parse_qs(data, keep_blank_values=True)
            raw = (fields.get("token") or [""])[0]
        except Exception:
            raw = ""
        token = extract_token(raw)
        if not token:
            body = (
                '<p class="bad">Tidak ada token yang bisa dibaca. Tempel URL lengkap '
                "setelah <code>#access_token=</code>, atau token mentah.</p>"
                '<p><a class="btn alt" href="/">Kembali</a></p>'
            )
            self.send_html(400, page("Token tidak terbaca", body))
            return

        USER_TOKEN.write_text(token + "\n", encoding="utf-8")
        USER_TOKEN.chmod(0o600)
        ok, output = run_refresh()
        if ok:
            body = (
                '<p class="ok"><b>Berhasil.</b> Token tersimpan, Page token sudah '
                "diperbarui di <code>config.env</code> dan GitHub Secret.</p>"
                "<p>Mulai sekarang Reel harian bisa jalan lagi.</p>"
                f"<pre>{html.escape(output)}</pre>"
                '<p><a class="btn alt" href="/">Selesai</a></p>'
            )
            self.send_html(200, page("Token aktif", body))
        else:
            body = (
                '<p class="bad"><b>Token tersimpan, tetapi validasi gagal.</b> '
                "Periksa pesan di bawah, lalu coba lagi dengan akun yang menjadi "
                "admin Page.</p>"
                f"<pre>{html.escape(output)}</pre>"
                '<p><a class="btn" href="/">Coba lagi</a></p>'
            )
            self.send_html(400, page("Validasi gagal", body))


def pick_port() -> int:
    for port in range(8765, 8786):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise SystemExit("Tidak ada port lokal yang bebas (8765-8785).")


def main() -> int:
    port = pick_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Token helper: http://127.0.0.1:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
