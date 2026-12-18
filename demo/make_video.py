#!/usr/bin/env python3
"""Render CekDulu demo video (~90s) from real case images + measured scores.
Scenes are PIL cards; ffmpeg concatenates with fades. Inference waits are
not shown in real time - disclosed on screen in every result scene."""
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"
FRAMES = DEMO / "frames"
FRAMES.mkdir(exist_ok=True)
W, H = 1280, 720
BG = (16, 35, 28)
CREAM = (245, 242, 235)
MUTED = (190, 205, 198)
RED = (255, 107, 94)
GREEN = (94, 234, 160)
AMBER = (255, 196, 86)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(size, bold=True):
    return ImageFont.truetype(FB if bold else FR, size)


def wrap(draw, text, fnt, width):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for w in words:
            t = f"{cur} {w}".strip()
            if draw.textlength(t, font=fnt) <= width:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def scene(name, img_path, kicker, title, score, score_color, bullets, caption):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    case = Image.open(img_path).convert("RGB")
    case.thumbnail((360, 600))
    x, y = 56, (H - 92 - case.height) // 2
    d.rounded_rectangle([x - 6, y - 6, x + case.width + 6, y + case.height + 6],
                        14, fill=(255, 255, 255))
    im.paste(case, (x, y))
    tx, tw = 470, 750
    d.text((tx, 44), kicker, font=font(24), fill=AMBER)
    yy = 84
    for line in wrap(d, title, font(44), tw):
        d.text((tx, yy), line, font=font(44), fill=CREAM)
        yy += 54
    if score:
        yy += 8
        size = 64
        while d.textlength(score, font=font(size)) > tw and size > 30:
            size -= 2
        d.text((tx, yy), score, font=font(size), fill=score_color)
        yy += 84
    for b in bullets:
        for i, line in enumerate(wrap(d, b, font(27, False), tw - 34)):
            d.text((tx + (0 if i == 0 else 34), yy),
                   ("• " + line) if i == 0 else line,
                   font=font(27, False), fill=CREAM)
            yy += 36
        yy += 10
    d.rectangle([0, H - 92, W, H], fill=(0, 0, 0))
    cap_lines = wrap(d, caption, font(27), W - 80)
    cy = H - 92 + (92 - len(cap_lines) * 34) // 2
    for line in cap_lines:
        d.text(((W - d.textlength(line, font=font(27))) / 2, cy), line,
               font=font(27), fill=(255, 255, 255))
        cy += 34
    out = FRAMES / name
    im.save(out)
    return out


SCENES = [
    (scene("s1.png", ROOT / "cases/m-apk-undangan.png",
           "CEKDULU — OFFLINE SCREENSHOT SCAM CHECKER",
           "A wedding invitation just arrived in chat.\nIt's an APK.",
           None, RED,
           ["Chat scams target our parents every day in Indonesia.",
            "CekDulu checks the screenshot before anyone transfers."],
           "A wedding invitation just arrived in chat. It's an APK."), 5),
    (scene("s2.png", ROOT / "cases/m-apk-undangan.png",
           "CURRENT MODUS 1 — APK DISGUISED AS INVITATION",
           "Never install it.", "70/100 — BAHAYA (DANGER)", RED,
           ["An .apk file is attached (+50)",
            "Disguised as an invitation (+20)",
            "Reasons in simple Indonesian, safe next step included."],
           "Invitations and courier receipts are never APK files. "
           "Read on-device, nothing uploaded. (Real run, wait sped up.)"), 23),
    (scene("s3.png", ROOT / "cases/n-refund-qris.png",
           "CURRENT MODUS 2 — FAKE ADMIN, REFUND BY QRIS",
           "\"Scan QRIS to receive your refund.\"",
           "65/100 — BAHAYA (DANGER)", RED,
           ["Refund by QRIS scan (+45): scanning QRIS means YOU pay.",
            "“Marketplace admin” chatting from a personal number (+20)"],
           "A fake admin asks you to scan QRIS for a refund. "
           "Real refunds never work like this. (Real run, wait sped up.)"), 24),
    (scene("s4.png", ROOT / "cases/d-chat-asli.png",
           "THE TRICKY CASE — A REAL CHAT WITH MOM",
           "It does not cry wolf.", "15/100 — LIKELY SAFE", GREEN,
           ["The chat mentions “transfer”, but no pressure, no OTP, no link.",
            "Legit promo, legit QRIS and legit proof also score 0."],
           "And a real family chat stays low-risk — no false accusation. "
           "(Real run, wait sped up.)"), 20),
    (scene("s5.png", ROOT / "cases/o-donasi-qris.png",
           "15/15 SYNTHETIC CASES CORRECT",
           "VisionPsy2-490M on-device.\nDeterministic rules.",
           "50/100 — HATI-HATI (CAREFUL)", AMBER,
           ["Donation QRIS paying a personal name, not a foundation.",
            "100% offline: screenshots never leave the device.",
            "Next: phone app via QVAC SDK, voice readout for parents."],
           "CekDulu — screenshot first, check before you transfer. "
           "Built for our parents."), 18),
]

inputs, filters = [], []
for i, (path, dur) in enumerate(SCENES):
    inputs += ["-loop", "1", "-t", str(dur), "-i", str(path)]
    filters.append(f"[{i}:v]fps=30,format=yuv420p[v{i}]")
chain = "".join(f"[v{i}]" for i in range(len(SCENES)))
filters.append(f"{chain}concat=n={len(SCENES)}:v=1:a=0[out]")
out = DEMO / "cekdulu-demo.mp4"
subprocess.run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters),
                "-map", "[out]", "-c:v", "libx264", "-crf", "20",
                "-movflags", "+faststart", str(out)],
               check=True, capture_output=True, text=True)
print(out, out.stat().st_size)
