# CekDulu demo video plan (≤2 min, target ~90s)

Status: RENDERED 19 Dec 2026 — demo/cekdulu-demo-v2.mp4, 90.0s, 1280x720,
English voiceover (demo/VO-SCRIPT.md) + burned captions; v1 had no audio.
Rendered by demo/make_video.py. Upload to YouTube is Roby's January step. Real UI + real case images + real scores from
results JSON; inference waits sped up, stated on screen. English
captions burned in, Indonesian UI visible. No warung/becak imagery.

1. 0–5s Hook: "A wedding invitation just arrived in chat. It's an APK."
   Case m image full screen.
2. 5–30s APK case m -> BAHAYA + reasons. Caption: "Invitations and
   courier receipts are never APK files. CekDulu reads the screenshot
   on-device — nothing is uploaded."
3. 30–55s Refund-QRIS case n -> BAHAYA. Caption: "A 'marketplace admin'
   asks you to scan QRIS to receive a refund. Scanning QRIS means YOU
   pay. Real refunds never work like this."
4. 55–75s Legit tricky case d (real chat with Mom, contains "transfer")
   -> 15/100 likely safe. Caption: "And it does not cry wolf: a real
   family chat stays low-risk."
5. 75–90s Close: donation case o flash + architecture line. Caption:
   "VisionPsy2-490M on-device, deterministic rules, reasons in simple
   Indonesian. Built for our parents. What's next: phone app via QVAC
   SDK, voice readout."
