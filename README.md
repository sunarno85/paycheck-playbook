# Facebook US Money Page — Operational Kit

Folder ini dibuat untuk kelola Page Facebook baru dengan target audiens **Amerika Serikat**.

Baca urut:

0. **`PANDUAN_5_MENIT.md`** — mulai dari sini; semua teks & klik sudah disiapkan.
1. `00_STRATEGI.md` — keputusan niche, audiens, roadmap uang, aturan aman.
2. `05_CHECKLIST_SETUP.md` — yang harus kamu lakukan sekali di awal (buat Page, setting, tools).
3. `CLOUD.md` — cara menjalankan tool lewat GitHub Actions (storage HP penuh).
4. `01_KALENDER_30_HARI.md` — jadwal 30 hari siap pakai.
5. `02_SKRIP_REELS.md` — 12 skrip voice-over lengkap (hook, VO, teks layar, stok video, caption).
6. `03_TEMPLATE_POST.md` — bio, pinned post, caption carousel, balasan DM, pitch sponsor.
7. `04_TRACKER.csv` — isi harian dengan angka dari Insights; saya yang analisis.

## Tool otomatis (`tool/`)

`tool/factory.py` membuat voice-over, mengambil stok video, merender Reels 9:16 dengan teks, menulis paket unggahan, dan bisa mempublish lewat Meta Graph API.

```bash
cd ~/fb-us-money/tool
bash setup.sh
python factory.py check
python factory.py build R1
python factory.py publish R1        # dry-run
python factory.py publish R1 --yes  # posting
```

Baca `tool/README.md` dan `tool/GET_TOKEN.md` untuk token Page & kunci Pexels. `DRY_RUN=1` default agar tidak posting tidak sengaja.

## Aset visual

`assets/logo.svg`, `assets/cover.svg`, `assets/slide_50_30_20.svg` — bisa dibuka di Canva/browser lalu diekspor ke PNG.

## Pembagian kerja

- **Saya:** strategi, skrip, caption, copy affiliate/sponsor, kode tool, analisis data yang kamu kirim.
- **Tool:** voice-over AI, stok video, render video + teks, paket unggahan, publish via API resmi.
- **Kamu:** buat Page, isi `config.env` (token & API key), jalankan tool, kirim screenshot Insights tiap 3 hari.

⚠️ Jangan pernah kirim password **atau token** Facebook/email ke saya. Token tersimpan lokal di `config.env` perangkatmu.

## Status saat ini

- Repo: **https://github.com/sunarno85/paycheck-playbook** (`config.env` sengaja tidak ikut).
- Page: **Paycheck Lab** / `@paychecklab` — aktif.
- **15 Reels sudah tayang** memakai footage stok asli (Pixabay), caption + hashtag lengkap. Versi lama ber-background solid sudah dihapus; R13 sudah dirender ulang dengan pipeline anti-terpotong.
- Token Page, `PAGE_ID`, dan API key tersimpan lokal di `tool/config.env` (`600`) dan GitHub Secrets.
- Workflow build + publish sudah aktif di tab **Actions**.

### Perintah penting

```bash
bash ~/fb-us-money/tool/set_secrets.sh                       # sinkronkan config.env -> GitHub Secrets
bash ~/fb-us-money/tool/publish_all.sh                       # build + publish semua Reels
bash ~/fb-us-money/tool/publish_from_dir.sh /path/ke/output   # publish dari artifact tanpa rebuild
python ~/fb-us-money/tool/rebuild_schedule.py                 # pratinjau antrean 3x/minggu
python ~/fb-us-money/tool/rebuild_schedule.py --yes           # rapikan antrean di Facebook
```

### Control Panel (dashboard HP)

```bash
bash ~/fb-us-money/tool/start_panel.sh
```

Buka **http://127.0.0.1:8765** di browser HP, lalu pilih **Add to Home Screen** supaya tampil seperti aplikasi. Panel menampilkan status Page, token/izin, jadwal, Insights, dan draf balasan komentar. Tombol **Pratinjau** menunjukkan tanggal sebelum menjadwalkan 3 konten berikutnya dari `content/bank.json`.

Postingan dikirim oleh Facebook lewat `scheduled_publish_time` — HP tidak perlu menyala terus.

### Berjalan otomatis (tanpa campur tangan)

- `weekly-insights.yml` — Senin 08:00 UTC: tarik Insights, isi `04_TRACKER.csv`, buat draf balasan.
- `auto-schedule.yml` — Senin 08:30 UTC: jadwalkan **3 konten berikutnya** (Senin/Rabu/Jumat 09:00 ET) dari `content/bank.json`, supaya tidak bertabrakan dengan Reel 12:00 ET.
- `weekly-reel.yml` — **tiap hari 16:00 UTC (12:00 ET / 09:00 PT)**: build + publish 1 Reel baru dari `tool/content/reels.json` (stok Pixabay, voice-over, tanpa fallback warna, CTA share). Melewati jadwal bila ada Reel < 20 jam (anti-dobel), sehingga catch-up tetap bisa jalan tiap hari.
- `auto-reply.yml` — tiap 6 jam: kumpulkan **draf** balasan komentar ke `tool/replies_queue.md` (maks. 10/run). Membalas otomatis sebagai Page butuh izin `pages_manage_engagement` yang mensyaratkan App Review Meta.
- `publish-site.yml` — regenerate situs SEO di `docs/` (GitHub Pages): **https://sunarno85.github.io/paycheck-playbook/**
- Bank berisi **97 konten teks unik** (± 30 minggu pada 3 post/minggu) dan **51 skrip Reel** (R1–R51). Facebook yang mengirim post pada jamnya — HP tidak perlu menyala.
- `tool/rebuild_schedule.py` merapikan antrean lama: hanya Senin/Rabu/Jumat 09:00 ET yang tersisa, sisanya dikembalikan ke bank sebagai pending.
- `tool/link_reels.py` menambahkan tautan Reel ke post teks pasangannya (`tool/content/text_reel_links.json`). Target boleh `post_id` Facebook atau id bank (mis. `B27`); URL Reel yang sudah tayang disimpan di `tool/content/reel_urls.json` supaya penautan tidak bergantung pada caption yang bisa diedit. Dijalankan otomatis setelah publish Reel dan setelah auto-schedule.
- `tool/quality_check.py` menjadi gerbang wajib sebelum build/publish: menolak duplikat, caption tanpa CTA/disclaimer, overlay terpotong, video tanpa audio, dan durasi yang tidak cocok.

Baca **`06_GROWTH_PLAN.md`** untuk rencana discoverability + langkah UI yang tersisa.

### Yang masih butuh kamu (tidak bisa lewat API)

- Token dengan `pages_manage_metadata` — hanya untuk foto profil, cover, bio, dan website (opsional).
- Verifikasi Page, hubungkan Instagram, dan pin welcome post (UI Facebook).
- Matikan **Wireless Debugging** di HP.
- Screenshot menu **Monetization** / Insights detail bila ingin analisis retensi lebih dalam.
