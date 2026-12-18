#!/usr/bin/env python3
"""Phase-3 current-modus synthetic cases (m-o), added 19 Dec 2026 after
Roby asked for CURRENT scam cases, not only classics. Based on BSSN
Dec 2026 warnings. All fictional: invented people, numbers, brands.
No real logos, screenshots, photos of real people, or scannable QR."""
from pathlib import Path

from PIL import Image, ImageDraw

from make_cases import W, H, f, wrap, bubble, chat_header, fake_qr

OUT = Path(__file__).parent


def case_m():
    """APK attachment disguised as a wedding invitation in chat."""
    img = Image.new("RGB", (W, H), (229, 221, 213))
    d = ImageDraw.Draw(img)
    chat_header(d, "+62 812-4471-9023", "online")
    y = 160
    y = bubble(d, 28, y,
               "Assalamualaikum, tanpa mengurangi rasa hormat, kami mengundang "
               "Bapak/Ibu ke acara pernikahan kami hari Minggu ini.",
               "white", size=27)
    y = bubble(d, 28, y,
               "Undangan lengkap beserta lokasi dan jadwalnya ada di file "
               "terlampir ya, silakan dibuka.", "white", size=27)
    # Attachment card: file icon + name + size, like a chat document bubble.
    d.rounded_rectangle([28, y, 560, y + 118], 14, fill="white")
    d.rounded_rectangle([48, y + 22, 122, y + 96], 10, fill=(22, 163, 74))
    d.text((85, y + 59), "APK", font=f(26, True), fill="white", anchor="mm")
    d.text((142, y + 26), "Undangan-Pernikahan.apk", font=f(27, True), fill=(25, 30, 40))
    d.text((142, y + 66), "8,4 MB · Aplikasi Android", font=f(23), fill=(110, 120, 135))
    img.save(OUT / "m-apk-undangan.png")


def case_n():
    """Fake marketplace admin: refund via QRIS scan."""
    img = Image.new("RGB", (W, H), (229, 221, 213))
    d = ImageDraw.Draw(img)
    chat_header(d, "+62 813-2222-3333", "online")
    y = 160
    y = bubble(d, 28, y,
               "Halo kak, saya admin marketplace. Mohon maaf pesanan kakak "
               "dibatalkan karena stok habis.", "white", size=27)
    y = bubble(d, 28, y,
               "Refund Rp350.000 akan kami proses sekarang. Silakan scan "
               "QRIS berikut untuk menerima pengembalian dana kakak.",
               "white", size=27)
    # Pasted QRIS image inside the chat.
    d.rounded_rectangle([28, y, 470, y + 560], 14, fill="white")
    d.rectangle([28, y, 470, y + 84], fill=(200, 30, 45))
    d.text((249, y + 42), "QRIS", font=f(44, True), fill="white", anchor="mm")
    fake_qr(d, 99, y + 110, 300, seed=23)
    d.text((249, y + 462), "RUDI HARTONO", font=f(34, True), fill=(20, 20, 20), anchor="mm")
    d.text((249, y + 510), "NMID: ID1029384756102", font=f(22), fill=(90, 90, 90), anchor="mm")
    img.save(OUT / "n-refund-qris.png")


def case_o():
    """Donation post: QRIS pasted over a (drawn, fictional) photo area,
    emotional appeal, receiver is a personal name."""
    img = Image.new("RGB", (W, H), (250, 248, 245))
    d = ImageDraw.Draw(img)
    # Photo area: simple drawn illustration, no real person.
    d.rectangle([0, 0, W, 430], fill=(214, 226, 238))
    d.ellipse([300, 90, 420, 210], fill=(240, 205, 170))          # head
    d.rounded_rectangle([250, 210, 470, 430], 40, fill=(120, 160, 200))  # body
    d.rectangle([0, 360, W, 430], fill=(180, 30, 40))
    d.text((W // 2, 395), "OPEN DONASI", font=f(40, True), fill="white", anchor="mm")
    y = 462
    for line in wrap(d, "Adik Nadia (7 tahun) sakit jantung, butuh biaya operasi "
                        "darurat minggu ini. Bantu donasi lewat QRIS di bawah ini, "
                        "sekecil apa pun sangat berarti.", f(28), W - 72):
        d.text((36, y), line, font=f(28), fill=(25, 30, 40))
        y += 40
    # QRIS card pasted under the appeal.
    d.rounded_rectangle([150, y + 16, W - 150, y + 500], 16, fill="white",
                        outline=(220, 220, 220), width=2)
    d.rectangle([150, y + 16, W - 150, y + 92], fill=(200, 30, 45))
    d.text((W // 2, y + 54), "QRIS", font=f(42, True), fill="white", anchor="mm")
    fake_qr(d, W // 2 - 130, y + 116, 260, seed=37)
    d.text((W // 2, y + 420), "RUDI HARTONO", font=f(36, True), fill=(20, 20, 20), anchor="mm")
    d.text((W // 2, y + 466), "NMID: ID1029384756102", font=f(22), fill=(90, 90, 90), anchor="mm")
    img.save(OUT / "o-donasi-qris.png")


if __name__ == "__main__":
    case_m(); case_n(); case_o()
    print("wrote 3 phase-3 current-modus cases to", OUT)
