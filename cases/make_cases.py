#!/usr/bin/env python3
"""Generate 4 synthetic screenshot-like test images for CekDulu.

Everything here is fictional: invented brand (BankNusa), invented people,
invented numbers. No real logos, no real screenshots, no real QR codes
(the QR pattern is random squares and cannot be scanned).
"""
import random
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent
W, H = 720, 1280
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def f(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


def wrap(draw, text, font, max_w):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if draw.textlength(t, font=font) <= max_w:
                cur = t
            else:
                lines.append(cur)
                cur = wd
        lines.append(cur)
    return lines


def bubble(draw, x, y, text, fill, max_w=520, size=30):
    font = f(size)
    lines = wrap(draw, text, font, max_w - 36)
    bh = len(lines) * (size + 9) + 30
    bw = max(draw.textlength(l, font=font) for l in lines) + 40
    bw = min(bw, max_w)
    draw.rounded_rectangle([x, y, x + bw, y + bh], 18, fill=fill)
    ty = y + 15
    for l in lines:
        draw.text((x + 20, ty), l, font=font, fill=(20, 20, 20))
        ty += size + 9
    return y + bh + 22


def chat_header(draw, title, subtitle, color=(7, 94, 84)):
    draw.rectangle([0, 0, W, 118], fill=color)
    draw.ellipse([24, 24, 94, 94], fill=(200, 220, 215))
    draw.text((116, 26), title, font=f(34, True), fill="white")
    draw.text((116, 70), subtitle, font=f(25), fill=(205, 230, 225))


def case_a():
    img = Image.new("RGB", (W, H), (229, 221, 213))
    d = ImageDraw.Draw(img)
    chat_header(d, "+62 812-4471-9023", "online")
    y = 160
    y = bubble(d, 28, y, "Selamat siang, kami dari CS BankNusa. Akun Anda terdeteksi transaksi mencurigakan.", "white")
    y = bubble(d, 28, y, "SEGERA amankan dana Anda sekarang juga. Transfer saldo ke rekening penampungan 8820-4417-19 a.n. RUDI HARTONO sebesar Rp4.750.000 sebelum akun diblokir dalam 10 menit.", "white")
    y = bubble(d, 28, y, "Kirimkan juga kode OTP yang masuk ke SMS Anda untuk verifikasi. Jangan bilang siapa-siapa, ini rahasia bank.", "white")
    y = bubble(d, 28, y, "Klik untuk konfirmasi: banknusa-aman.xyz/verifikasi", "white")
    img.save(OUT / "a-wa-penipuan.png")


def case_b():
    img = Image.new("RGB", (W, H), (245, 247, 250))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 96], fill=(235, 238, 242))
    d.rounded_rectangle([28, 22, W - 28, 76], 26, fill="white", outline=(180, 188, 198))
    d.text((52, 36), "banknusa-login-aman.com", font=f(28), fill=(40, 40, 40))
    d.text((W // 2, 210), "BankNusa", font=f(64, True), fill=(10, 70, 140), anchor="mm")
    d.text((W // 2, 268), "Internet Banking", font=f(30), fill=(90, 100, 115), anchor="mm")
    d.rounded_rectangle([70, 350, W - 70, 560], 14, fill=(255, 243, 224), outline=(230, 170, 80))
    for i, l in enumerate(wrap(d, "PERINGATAN: Akun Anda akan diblokir permanen hari ini. Login sekarang dan masukkan PIN untuk membatalkan pemblokiran.", f(28), W - 190)):
        d.text((100, 378 + i * 40), l, font=f(28), fill=(120, 70, 10))
    for i, label in enumerate(["Username", "Password", "PIN ATM (6 digit)"]):
        y = 620 + i * 150
        d.text((70, y), label, font=f(28, True), fill=(60, 70, 85))
        d.rounded_rectangle([70, y + 44, W - 70, y + 118], 10, fill="white", outline=(170, 180, 195))
    d.rounded_rectangle([70, 1090, W - 70, 1170], 12, fill=(10, 70, 140))
    d.text((W // 2, 1130), "LOGIN SEKARANG", font=f(32, True), fill="white", anchor="mm")
    img.save(OUT / "b-login-palsu.png")


def fake_qr(d, x, y, size, seed=7):
    rnd = random.Random(seed)
    n = 25
    cell = size // n
    d.rectangle([x, y, x + size, y + size], fill="white")
    for r in range(n):
        for c in range(n):
            if rnd.random() < 0.45:
                d.rectangle([x + c * cell, y + r * cell, x + (c + 1) * cell, y + (r + 1) * cell], fill="black")
    for cx, cy in [(x, y), (x + size - 7 * cell, y), (x, y + size - 7 * cell)]:
        d.rectangle([cx, cy, cx + 7 * cell, cy + 7 * cell], fill="black")
        d.rectangle([cx + cell, cy + cell, cx + 6 * cell, cy + 6 * cell], fill="white")
        d.rectangle([cx + 2 * cell, cy + 2 * cell, cx + 5 * cell, cy + 5 * cell], fill="black")


def case_c():
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 170], fill=(200, 30, 45))
    d.text((W // 2, 62), "QRIS", font=f(64, True), fill="white", anchor="mm")
    d.text((W // 2, 128), "Scan untuk bayar di Klinik Gigi Ceria", font=f(29), fill="white", anchor="mm")
    fake_qr(d, 160, 230, 400)
    d.text((W // 2, 700), "RUDI HARTONO", font=f(46, True), fill=(20, 20, 20), anchor="mm")
    d.text((W // 2, 762), "NMID: ID1029384756102", font=f(27), fill=(90, 90, 90), anchor="mm")
    d.text((W // 2, 880), "Setelah scan, pastikan nominal sesuai", font=f(28), fill=(70, 70, 70), anchor="mm")
    d.text((W // 2, 925), "tagihan klinik lalu tekan bayar.", font=f(28), fill=(70, 70, 70), anchor="mm")
    img.save(OUT / "c-qris-beda-nama.png")


def case_d():
    img = Image.new("RGB", (W, H), (229, 221, 213))
    d = ImageDraw.Draw(img)
    chat_header(d, "Ibu", "terakhir dilihat hari ini 09.12")
    y = 160
    y = bubble(d, 28, y, "Nak, hari Minggu jadi pulang? Ibu masak sayur asem kesukaanmu.", "white")
    y = bubble(d, 170, y, "Jadi Bu, berangkat pagi. Nanti aku transfer uang kos adik sekalian ya, seperti biasa ke rekening adik.", (217, 253, 211))
    y = bubble(d, 28, y, "Iya nak, santai saja tidak usah buru-buru. Hati-hati di jalan ya.", "white")
    y = bubble(d, 170, y, "Siap Bu, sampai ketemu Minggu.", (217, 253, 211))
    img.save(OUT / "d-chat-asli.png")


if __name__ == "__main__":
    case_a(); case_b(); case_c(); case_d()
    print("wrote 4 cases to", OUT)
