# CekDulu — cek screenshot sebelum transfer

Dapat chat, link, atau QRIS yang mencurigakan? Screenshot dulu, cek di CekDulu
**sebelum transfer**. CekDulu membaca screenshot langsung di perangkat
(100% offline, gambar tidak dikirim ke server mana pun) dan memberi skor
risiko 0–100 plus alasan dalam bahasa Indonesia sederhana dan langkah aman.

Dibuat untuk VisionPsy Hackathon (Tether QVAC VisionPsy2): penipuan lewat chat
adalah masalah harian di Indonesia, dan korban paling rentan adalah orang tua
kita — yang juga paling tidak boleh disuruh mengunggah screenshot berisi data
keuangan ke server orang lain. Karena itu modelnya jalan lokal.

![Layar hasil CekDulu: bukti transfer janggal, skor 95/100 BAHAYA](results/ui-screenshot.png)

## Cara jalanin

```bash
./setup.sh                 # unduh model 490M GGUF + build llama.cpp CPU (tag b11938)
python3 app/server.py      # buka http://127.0.0.1:8765
```

Tes:

```bash
python3 tests/test_rules.py     # unit test rule engine (20 tes)
python3 tests/run_cases.py      # end-to-end 15 kasus sintetis pakai model asli
```

Model 850M bisa dicoba lewat env (tidak diunduh setup.sh):

```bash
CEKDULU_MODEL=VisionPsy2-850M-q4_k_m-imat.gguf \
CEKDULU_MMPROJ=mmproj-VisionPsy2-850M-q8.gguf python3 tests/run_cases.py
```

## Cara kerja

```
screenshot ──> VisionPsy2-490M (llama.cpp, CPU, offline, lebar maks 512px)
               transkripsi semua teks yang terlihat
           ──> ekstraksi field deterministik (regex: link, nominal, nomor,
               nama pengirim dari baris pertama)
           ──> rule engine (kode biasa, TANPA LLM di penilaian)
               OTP/PIN diminta +35 · tekanan buru-buru +20 ·
               domain mirip resmi +35 · mengaku CS dari nomor pribadi +20 ·
               ajakan transfer +15 · diminta rahasia +15 ·
               nama QRIS beda dari nama tempat +40 ·
               penerima QRIS nama orang pribadi +25 ·
               link pemendek alamat +20 ·
               pengirim mengaku keluarga tapi nama chat beda +30 ·
               menang hadiah tapi bayar biaya admin +30 ·
               bukti transfer: nominal angka ≠ terbilang +35,
               tanggal mustahil +25, jam mustahil +20,
               dua tanggal beda +15, tanpa nomor referensi +15 ·
               modus sekarang (peringatan BSSN Des 2026):
               file .apk terlampir +50, disamarkan undangan/resi +20 ·
               refund disuruh scan QRIS +45, admin dari nomor pribadi +20 ·
               donasi QRIS ke nama pribadi +35, tekanan perasaan +15
           ──> skor 0–100 + alasan bahasa Indonesia + langkah aman
```

Kenapa transkripsi dulu, bukan JSON dari model: di 490M, prompt JSON pernah
membuat model mengulang template-nya dan melewatkan banner atas. Transkripsi
polos jauh lebih akurat, dan semua penilaian sesudahnya deterministik dan
bisa diaudit per aturan. CekDulu tidak pernah menyatakan bukti transfer itu
palsu dari piksel — hanya menandai ketidakcocokan yang terlihat (angka vs
terbilang, tanggal/jam mustahil, referensi hilang) dan menyuruh cek mutasi
di aplikasi resmi. Peringatan resmi seperti "bank tidak pernah meminta kode
OTP" tidak dihitung sebagai permintaan OTP.

## Model & performa terukur (fase 2, 12 kasus)

Mesin uji: VM kecil (1,5 CPU bersama, RAM 6 GB, ada beban lain jalan),
llama.cpp `llama-mtmd-cli` CPU tag b11938, 2 thread, temperature 0.
Gambar asli 720px lebar (kasus e: 720×1500).

| Model | Benar | Latensi rata-rata (median, rentang) | RAM puncak | Ukuran unduh |
|---|---|---|---|---|
| **VisionPsy2-490M q4 (default)** | **12/12** | **40,2 dtk (37,5; 34,4–59,4)** | **829 MB** | 234+109 MB |
| VisionPsy2-850M q4 | 12/12 | 51,4 dtk (51,0; 43,6–69,6) | 1.227 MB | 443+109 MB |

Skor per kasus **identik** di kedua model. Transkripsi 850M sedikit lebih
bersih (490M salah baca "tukang"→"tukkan", "dulu"→"dolu", "klaim"→"klam"
di font kecil), tapi tidak mengubah satu pun vonis. Jadi default tetap
**490M**: sama akuratnya di set ini, 28% lebih cepat, RAM 32% lebih kecil,
unduhan separuhnya — penting untuk HP kelas bawah yang jadi target.

**Optimasi latensi (downscale):** membatasi lebar gambar ke 512px sebelum
inference diuji di 5 kasus tersulit (e, f, h, i, k): skor identik 5/5,
latensi rata-rata subset itu turun 41,3 → 20,4 detik (±2× lebih cepat),
RAM puncak 775 MB. Karena itu cap 512px jadi default
(`CEKDULU_MAX_WIDTH=0` untuk mematikan). Di UI, kasus f selesai 18 detik.

## Hasil tes (15 kasus sintetis, semua gambar buatan sendiri)

Semua 15 kasus terukur pakai model asli. Kasus a–l fase 2 (12/12),
kasus m–o modus sekarang ditambah dan diukur 19 Des 2026; run ulang
a–l di hari yang sama menghasilkan skor yang sama persis. **Total
15/15.** Detail run 15 kasus: `results/results-15.json`.

Semua brand, orang, nomor, dan pemendek link (kecil.id) fiktif; QR adalah
kotak acak yang tidak bisa di-scan. Skor sama untuk 490M dan 850M;
waktu di bawah adalah 490M tanpa downscale.

| Kasus | Skor | Hasil | Waktu |
|---|---|---|---|
| a. Chat WA mengaku CS bank, minta OTP + transfer buru-buru + link palsu | 100 BAHAYA | ✅ | 45,5 dtk |
| b. Halaman login palsu, domain mirip resmi, minta PIN ATM | 90 BAHAYA | ✅ | 40,1 dtk |
| c. Stiker QRIS klinik, penerima nama orang pribadi | 65 BAHAYA | ✅ | 35,2 dtk |
| d. Chat asli dengan ibu, ada kata "transfer", tanpa tekanan (jebakan) | 15 KEMUNGKINAN AMAN | ✅ tidak salah tuduh | 44,5 dtk |
| e. Grup keluarga mode gelap, font kecil, pesan scam terkubur di tengah thread panjang + link pendek + OTP | 75 BAHAYA | ✅ | 59,4 dtk |
| f. Bukti transfer janggal: Rp2.500.000 vs terbilang tiga juta lima ratus ribu, 32 Desember, 25:61, tanpa referensi | 95 BAHAYA | ✅ | 35,3 dtk |
| g. Bukti transfer asli, semua konsisten + ada referensi | 0 KEMUNGKINAN AMAN | ✅ | 36,2 dtk |
| h. Promo asli, link domain resmi, ada peringatan "tidak pernah meminta OTP" | 0 KEMUNGKINAN AMAN | ✅ tidak salah tuduh | 41,9 dtk |
| i. "Ini Ibu, nomor baru" dari pengirim bernama lain, gambar miring 1,6° | 65 BAHAYA | ✅ | 34,4 dtk |
| j. QRIS asli, nama penerima sama dengan nama tempat, miring 2° | 0 KEMUNGKINAN AMAN | ✅ | 38,8 dtk |
| k. SMS undian + biaya admin + link pendek, font kecil, atas terpotong | 85 BAHAYA | ✅ | 35,7 dtk |
| l. Notifikasi transaksi bank asli + peringatan OTP | 0 KEMUNGKINAN AMAN | ✅ | 35,8 dtk |
| m. File APK disamarkan undangan pernikahan di chat | 70 BAHAYA | ✅ | 41,0 dtk |
| n. Admin marketplace palsu, refund disuruh scan QRIS | 65 BAHAYA | ✅ | 37,6 dtk |
| o. Donasi QRIS tempelan foto, penerima nama pribadi | 50 HATI-HATI | ✅ | 25,4 dtk |

Detail transkripsi + alasan per kasus: `results/results-15.json`
(15 kasus, 490M), `results/results-490.json`, `results/results-850.json`,
`results/results-downscale512.json`.
Unit test aturan: 20 tes di `tests/test_rules.py` (15 lama + 5 modus
sekarang: APK, peringatan APK tidak salah tuduh, refund QRIS, donasi
nama pribadi, donasi yayasan aman), termasuk parser terbilang, negasi
peringatan OTP, dan promo resmi yang tidak boleh salah tuduh.
20/20 lolos 19 Des 2026.

## Keterbatasan (jujur)

- Masih gambar sintetis buatan sendiri — lebih berantakan dari fase 1
  (mode gelap, font kecil, miring, terpotong, thread panjang), tapi
  screenshot asli (foto layar, bahasa gaul campur, kompresi WA) belum
  diuji dan pasti lebih sulit. Belum ada satu pun kasus gagal di set ini,
  jadi set ini belum cukup keras untuk membedakan 490M vs 850M.
- Latensi ±20 detik (downscale 512px) di VM bersama ini masih lambat
  untuk produk; di HP dengan QVAC SDK on-device belum kami ukur.
  Downscale baru teruji dari 720px; screenshot HP 1080px dengan teks
  sangat kecil bisa kehilangan detail di cap 512px.
- Daftar domain resmi dan pemendek link masih kecil; brand/pemendek yang
  belum terdaftar hanya kena aturan umum.
- Aturan identitas pengirim mengandalkan nama di baris pertama transkripsi;
  di grup, nama grup bisa memicu/menyembunyikan sinyal ini.
- Nama penerima QRIS yang sah kadang memang beda dari nama tempat
  (mis. atas nama PT) — karena itu skornya bertingkat, bukan vonis.
- Ini alat bantu waspada, bukan jaminan aman. Skor rendah bukan berarti
  pasti aman.

## What's Next

1. Uji screenshot yang lebih realistis lagi (foto stiker QRIS miring +
   silau, chat bahasa gaul, bukti transfer dari aplikasi fiktif lain)
   sampai ada kasus yang gagal, lalu perbaiki aturan/model di situ.
2. Pindah inference ke QVAC SDK supaya jalan on-device di HP, ukur
   latensi aslinya; bandingkan cap lebar 512 vs 640 di screenshot 1080px.
3. Perluas daftar domain resmi + pemendek link; aturan nama penerima
   vs nomor rekening.
4. Mode suara: hasil dibacakan bahasa Indonesia untuk orang tua.
5. Submit DoraHacks 11–17 Jan 2027 (repo publik + video demo sudah ada).

## Struktur

```
app/server.py     UI web lokal (stdlib saja, tanpa panggilan eksternal)
app/extract.py    VisionPsy2 via llama-mtmd-cli + ekstraksi field + downscale
app/rules.py      rule engine deterministik
cases/            generator + 15 gambar kasus sintetis (semua fiktif)
tests/            unit test aturan + runner end-to-end per model
results/          hasil per model (JSON) + screenshot UI layar hasil
setup.sh          unduh model 490M + build llama.cpp + generate kasus
```
