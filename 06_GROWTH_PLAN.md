# Rencana Pertumbuhan — Paycheck Playbook

Tujuan: **mudah ditemukan** dan **ramai secara organik**. Tidak ada beli follower, engagement pod, atau konten orang lain.

## 1. Yang sudah berjalan sendiri

| Sinyal | Otomasi | Efek |
|---|---|---|
| Konsistensi | 3 post teks/minggu pukul 09:00 ET (Senin/Rabu/Jumat) | Mayoritas feed tetap video; tidak bertabrakan dengan Reel |
| Format video | 1 Reel/hari jam 16:00 UTC (12:00 ET / 09:00 PT) | Reel punya jangkauan organik terbesar; jam puncak AS |
| Draf balasan | `auto-reply.yml` tiap 6 jam, template aman, maks. 10/run | Siap disalin manual; balas otomatis butuh App Review |
| Discoverability Google | `publish-site.yml` → 97 artikel unik di GitHub Pages + sitemap | Page & konten muncul di pencarian, bukan hanya di Facebook |
| Pengukuran | `weekly-insights.yml` tiap Senin 08:00 UTC | Lihat format mana yang menang, lalu sesuaikan |

Situs: **https://sunarno85.github.io/paycheck-playbook/**

## 2. Yang perlu diketuk sekali di UI Facebook

Buka Page → **Edit Page Info** / **Settings** (tidak bisa lewat Graph API karena token belum punya `pages_manage_metadata`).

- **Username:** `@paycheckplaybookus` (sudah aktif).
- **Bio / About** — salin:
  ```text
  Practical money habits for US paychecks. Budgeting, savings, credit, debt, and retirement — explained simply. For educational purposes only. Not financial advice.
  ```
- **Website:** `https://sunarno85.github.io/paycheck-playbook/`
- **Pin post:** welcome post (sudah diterbitkan) → titik tiga → **Pin to top of page**.
- **Page verification:** Settings → **Page Verification** → ikuti panduan Meta.
- **Hubungkan Instagram:** Settings → **Instagram** →Connect account (butuh akun IG yang kamu kelola).
- **Undang audiens awal:** Page → titik tiga → **Invite friends** (pilih yang relevan, jangan spam).
- **Matikan Wireless Debugging** di HP setelah semua selesai.

Kalau kamu mau, kirim saja screenshot halaman **Edit Page Info** — saya beri teks siap tempel untuk tiap kolom.

## 3. Cara membaca hasil (2 minggu ke depan)

Buka `04_TRACKER.csv` tiap Senin. Yang diperhatikan:

1. **Reel Views** naik tiap minggu → format/video sudah cocok.
2. **Retensi 3 detik %** rendah (<30%) → hook di 2 detik pertama perlu lebih tajam (saya bisa ganti hook tanpa mengubah isi).
3. **Shares & Saves** lebih penting daripada likes → konten "save this" memang dibuat untuk itu.
4. **Link clicks** dari situs → tanda SEO mulai bekerja.

Kirim screenshot **Insights → Reels → Retention** kalau mau saya sesuaikan panjang dan hook Reel.

## 4. Target 1 juta tayangan (realistis)

Tidak ada tombol API untuk ini. 1 juta tayangan adalah hasil dari **ratusan Reel dengan retensi tinggi**, bukan satu setting ajaib.

- Funnel yang diukur: **tayang → tahan 3 detik → tonton sampai akhir → share/save → follower baru**.
- Rata-rata 10.000 tayangan/Reel × 100 Reel = 1 juta. Kita punya 34 skrip baru; saya akan terus menambah sebelum habis.
- Jam tayang sudah digeser ke **12:00 ET / 09:00 PT** (16:00 UTC), bukan jam 05:00 ET seperti sebelumnya.
- Setiap caption sekarang punya **CTA share**. Komentar pertama dari Page tidak bisa dipost otomatis tanpa izin App Review, jadi drafnya disiapkan di `tool/replies_queue.md`.
- Kalau retensi 3 detik < 30%, saya ganti hook-nya (tanpa mengubah isi). Kirim screenshot **Insights → Reels → Retention** bila perlu.
- Istilah "1 juta" hanya realistis dalam berbulan-bulan dengan konten yang cocok. **Jangan** membeli view — itu melanggar Meta dan merusak jangkauan masa depan.

## 5. Yang tidak dilakukan

- Membeli follower / likes / views.
- Mengikuti engagement pod atau grup saling comment.
- Mengambil video atau caption orang lain tanpa izin (stok Pixabay sudah berlisensi).
- Memberi nasihat investasi/spesifik per orang — semua konten memakai disclaimer.
