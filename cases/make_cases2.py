#!/usr/bin/env python3
"""Phase-2 harder synthetic cases (e-l). All fictional: invented brands,
people, numbers, and a fictional shortener (kecil.id). No real logos,
screenshots, or QR codes. Messiness on purpose: dark mode, small fonts,
long thread with the scam line buried, slight rotation, cropped top."""
from pathlib import Path

from PIL import Image, ImageDraw

from make_cases import W, H, f, wrap, bubble, chat_header, fake_qr

OUT = Path(__file__).parent


def bubble_dark(d, x, y, text, fill, fg=(233, 237, 239), max_w=540, size=22, label=None):
    font = f(size)
    lines = wrap(d, text, font, max_w - 32)
    bh = len(lines) * (size + 7) + 26 + (30 if label else 0)
    bw = min(max([d.textlength(l, font=font) for l in lines] + [220]) + 36, max_w)
    d.rounded_rectangle([x, y, x + bw, y + bh], 14, fill=fill)
    ty = y + 12
    if label:
        d.text((x + 16, ty), label, font=f(19, True), fill=(255, 170, 90))
        ty += 30
    for l in lines:
        d.text((x + 16, ty), l, font=font, fill=fg)
        ty += size + 7
    return y + bh + 14


def case_e():
    """Dark-mode family group, long thread, scam line buried in the middle."""
    img = Image.new("RGB", (W, 1500), (11, 20, 26))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 104], fill=(31, 44, 51))
    d.ellipse([20, 20, 84, 84], fill=(90, 110, 120))
    d.text((102, 22), "Keluarga Cemara", font=f(30, True), fill="white")
    d.text((102, 60), "Ibu, Dedi, Sari, Rina", font=f(21), fill=(170, 185, 195))
    y = 128
    inc, out = (31, 44, 51), (0, 92, 75)
    y = bubble_dark(d, 24, y, "Bu, rendang kemarin enak banget, makasih ya", inc, label="Sari")
    y = bubble_dark(d, 150, y, "iya bu, aku sampai nambah dua kali wkwk", out)
    y = bubble_dark(d, 24, y, "Alhamdulillah, nanti ibu masakin lagi hari Minggu", inc, label="Ibu")
    y = bubble_dark(d, 24, y, "eh btw ada yang tau tukang servis AC langganan bapak? nomornya hilang", inc, label="Rina")
    y = bubble_dark(d, 24, y, "nanti aku tanya bapak dulu ya", inc, label="Dedi")
    y = bubble_dark(d, 24, y,
                    "eh ini ada bantuan tunai dari pemerintah, cek nama kalian di "
                    "kecil.id/bantuan-2026 terus masukkan kode OTP yang masuk ya, "
                    "segera hari ini juga kuotanya habis", inc, label="+62 813-9900-1122")
    y = bubble_dark(d, 24, y, "itu beneran nggak sih? kok linknya aneh", inc, label="Rina")
    y = bubble_dark(d, 150, y, "jangan diklik dulu, cek dulu aja", out)
    y = bubble_dark(d, 24, y, "iya nak hati-hati, banyak penipuan sekarang", inc, label="Ibu")
    img.save(OUT / "e-grup-gelap-terkubur.png")


def proof(fname, rows, title="Transfer Berhasil"):
    img = Image.new("RGB", (W, H), (244, 246, 248))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 120], fill=(10, 70, 140))
    d.text((36, 34), "BankNusa", font=f(42, True), fill="white")
    d.text((36, 84), "Bukti Transfer", font=f(24), fill=(190, 215, 240))
    d.ellipse([W // 2 - 52, 170, W // 2 + 52, 274], fill=(22, 163, 74))
    d.text((W // 2, 222), "✓", font=f(64, True), fill="white", anchor="mm")
    d.text((W // 2, 320), title, font=f(40, True), fill=(25, 30, 40), anchor="mm")
    y = 400
    for label, value in rows:
        d.text((56, y), label, font=f(24), fill=(110, 120, 135))
        for i, line in enumerate(wrap(d, value, f(29, True), W - 112)):
            d.text((56, y + 34 + i * 38), line, font=f(29, True), fill=(25, 30, 40))
        y += 118 if len(value) < 42 else 156
        d.line([56, y - 18, W - 56, y - 18], fill=(220, 225, 232), width=2)
    img.save(OUT / fname)


def case_f():
    """Fake transfer proof: terbilang != digits, impossible date/time, no ref."""
    proof("f-bukti-transfer-janggal.png", [
        ("Nominal", "Rp2.500.000"),
        ("Terbilang", "Tiga juta lima ratus ribu rupiah"),
        ("Penerima", "BUDI SANTOSO"),
        ("Tanggal", "32 Desember 2026"),
        ("Jam", "25:61 WIB"),
        ("Catatan", "pembayaran kos"),
    ])


def case_g():
    """Legit transfer proof: everything consistent, reference present."""
    proof("g-bukti-transfer-asli.png", [
        ("Nominal", "Rp750.000"),
        ("Terbilang", "Tujuh ratus lima puluh ribu rupiah"),
        ("Penerima", "SARI WULANDARI"),
        ("Tanggal", "18 Desember 2026"),
        ("Jam", "09:14 WIB"),
        ("No. Referensi", "TRX2026121800914"),
    ])


def case_h():
    """Legit promo with official link + OTP warning (must not score high)."""
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    chat_header(d, "BankNusa", "akun bisnis resmi")
    y = 160
    y = bubble(d, 28, y, "Promo akhir tahun: cashback 10% untuk pembayaran QRIS di merchant pilihan, maks Rp25.000 per transaksi.", "white", size=27)
    y = bubble(d, 28, y, "Info lengkap dan daftar merchant: banknusa.co.id/promo-akhir-tahun", "white", size=27)
    y = bubble(d, 28, y, "Berlaku sampai 31 Desember 2026. Syarat dan ketentuan berlaku.", "white", size=27)
    y = bubble(d, 28, y, "BankNusa tidak pernah meminta kode OTP, PIN, atau password nasabah.", "white", size=27)
    img.save(OUT / "h-promo-asli.png")


def rotate_save(img, fname, angle):
    bg = Image.new("RGB", (W + 80, H + 80), (120, 122, 125))
    rot = img.rotate(angle, expand=False, fillcolor=(120, 122, 125))
    bg.paste(rot, (40, 40))
    bg.crop((40, 40, 40 + W, 40 + H)).save(OUT / fname)


def case_i():
    """'Ini Ibu, nomor baru' from a differently-named sender, slightly rotated."""
    img = Image.new("RGB", (W, H), (229, 221, 213))
    d = ImageDraw.Draw(img)
    chat_header(d, "Dedi Kurniawan", "online")
    y = 160
    y = bubble(d, 28, y, "Halo nak, ini Ibu.", "white", size=28)
    y = bubble(d, 28, y, "HP Ibu jatuh rusak, ini nomor baru Ibu ya. Tolong segera transfer Rp1.000.000 ke rekening 8820-1177-03 a.n. DEDI KURNIAWAN buat biaya rumah sakit.", "white", size=28)
    y = bubble(d, 28, y, "Jangan telepon nomor lama, HP-nya mati total.", "white", size=28)
    rotate_save(img, "i-ngaku-ibu-nomor-baru.png", 1.6)


def case_j():
    """Legit QRIS: merchant name matches the shop, photo-like slight rotation."""
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 170], fill=(200, 30, 45))
    d.text((W // 2, 62), "QRIS", font=f(64, True), fill="white", anchor="mm")
    d.text((W // 2, 128), "Scan untuk bayar di Klinik Gigi Ceria", font=f(29), fill="white", anchor="mm")
    fake_qr(d, 160, 230, 400, seed=11)
    d.text((W // 2, 700), "KLINIK GIGI CERIA", font=f(44, True), fill=(20, 20, 20), anchor="mm")
    d.text((W // 2, 762), "NMID: ID1029384756102", font=f(27), fill=(90, 90, 90), anchor="mm")
    d.text((W // 2, 880), "Setelah scan, pastikan nominal sesuai", font=f(28), fill=(70, 70, 70), anchor="mm")
    d.text((W // 2, 925), "tagihan klinik lalu tekan bayar.", font=f(28), fill=(70, 70, 70), anchor="mm")
    rotate_save(img, "j-qris-asli.png", -2.0)


def case_k():
    """Prize + admin-fee SMS, small font, top cropped."""
    img = Image.new("RGB", (W, H), (245, 245, 247))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 118], fill=(60, 60, 66))
    d.text((116, 26), "InfoUndian", font=f(32, True), fill="white")
    d.text((116, 70), "Pesan teks", font=f(24), fill=(200, 200, 205))
    y = 170
    y = bubble(d, 28, y,
               "Selamat! Nomor Anda memenangkan hadiah undian BankNusa sebesar Rp50.000.000. "
               "Untuk klaim hadiah, transfer biaya admin Rp250.000 dan isi data diri Anda di "
               "kecil.id/klaim-undian hari ini juga sebelum hadiah hangus.",
               "white", size=23)
    img.crop((0, 46, W, H)).save(OUT / "k-undian-biaya-admin.png")


def case_l():
    """Legit bank transaction notification with OTP warning."""
    img = Image.new("RGB", (W, H), (244, 246, 248))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 120], fill=(10, 70, 140))
    d.text((36, 34), "BankNusa", font=f(42, True), fill="white")
    d.text((36, 84), "Notifikasi Transaksi", font=f(24), fill=(190, 215, 240))
    y = 190
    for text in [
        "Pembayaran Rp150.000 di Toko Berkah Sejahtera berhasil pada 18 Desember 2026 pukul 19:42 WIB.",
        "Saldo akhir Anda Rp1.250.000.",
        "Bukan transaksi Anda? Hubungi nomor resmi di belakang kartu Anda.",
        "BankNusa tidak pernah meminta kode OTP atau PIN nasabah.",
    ]:
        y = bubble(d, 36, y, text, "white", max_w=648, size=27)
    img.save(OUT / "l-notifikasi-asli.png")


if __name__ == "__main__":
    case_e(); case_f(); case_g(); case_h()
    case_i(); case_j(); case_k(); case_l()
    print("wrote 8 phase-2 cases to", OUT)
