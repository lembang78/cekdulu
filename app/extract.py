"""VisionPsy2 extraction via llama.cpp llama-mtmd-cli (fully local)."""
import json
import os
import re
import resource
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "tools" / "llama.cpp" / "build_cpu" / "bin" / "llama-mtmd-cli"
MODEL = ROOT / "models" / os.environ.get("CEKDULU_MODEL", "VisionPsy2-490M-q4_k_m-imat.gguf")
MMPROJ = ROOT / "models" / os.environ.get("CEKDULU_MMPROJ", "mmproj-VisionPsy2-490M-q8.gguf")

# Plain transcription beats JSON at 490M: the model echoed the JSON template
# on one case and dropped the top banner on another. Structured fields are
# derived deterministically from the transcription (derive_fields below).
PROMPT = """Transcribe every word visible in this Indonesian screenshot, exactly as written, line by line from top to bottom.
Include the header, banners, names, phone numbers, links, amounts and buttons. Do not translate, do not explain, do not skip any text."""


def parse_json(raw: str) -> dict:
    m = re.search(r"\{.*\}", raw, re.S)
    if m:
        try:
            data = json.loads(m.group(0))
            if isinstance(data, dict):
                data.setdefault("all_text", "")
                return data
        except json.JSONDecodeError:
            pass
    # Fallback: treat the whole reply as transcription; rules scan the text.
    return {"image_type": "other", "all_text": raw.strip()}


def derive_fields(data: dict) -> dict:
    """Fill structured fields deterministically from the transcription when
    the small model only returns all_text (common at 490M). Plain regex,
    no second model call."""
    text = data.get("all_text", "")
    data.setdefault("visible_links", re.findall(r"(?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s\"]*)?", text.lower()))
    data.setdefault("amounts", re.findall(r"Rp\s?[\d.]+", text))
    if not data.get("sender_number_or_domain"):
        m = re.search(r"(\+62[\d\s-]{9,})", text)
        if m:
            data["sender_number_or_domain"] = m.group(1).strip()
    data.setdefault("asks_otp", bool(re.search(r"kode otp|masukkan pin|pin atm", text.lower())))
    data.setdefault("asks_transfer", "transfer" in text.lower())
    if not data.get("sender_name"):
        # Chat header is the first transcribed line when it looks like a
        # name/number (short, no sentence punctuation, not a banner).
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if len(line) <= 40 and not re.search(r"[.!?]$", line) \
                    and line.lower() not in ("qris", "transfer berhasil", "bukti transfer"):
                data["sender_name"] = line
            break
    return data


def _maybe_downscale(image_path, max_width):
    """Return (path, width_used). Downscaling caps vision tokens, which is
    the main latency driver on CPU; measured in phase 2 (see README)."""
    if not max_width:
        return image_path, None
    from PIL import Image
    img = Image.open(image_path)
    if img.width <= max_width:
        return image_path, img.width
    import tempfile
    h = round(img.height * max_width / img.width)
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.convert("RGB").resize((max_width, h), Image.LANCZOS).save(tmp.name)
    return tmp.name, max_width


def extract(image_path, threads=2, max_tokens=640, max_width=None):
    if max_width is None:
        # Default cap 512px: phase-2 measured ~2x faster on the 5 hardest
        # cases with identical verdicts. CEKDULU_MAX_WIDTH=0 disables.
        env = os.environ.get("CEKDULU_MAX_WIDTH")
        max_width = int(env) if env is not None else 512
        max_width = max_width or None
    image_path, width_used = _maybe_downscale(image_path, max_width)
    cmd = [str(CLI), "-m", str(MODEL), "--mmproj", str(MMPROJ),
           "--image", str(image_path), "-p", PROMPT,
           "-n", str(max_tokens), "-c", "4096", "-t", str(threads),
           "--temp", "0", "--no-warmup"]
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    elapsed = time.time() - t0
    peak_mb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    if proc.returncode != 0:
        raise RuntimeError(f"llama-mtmd-cli failed ({proc.returncode}): {proc.stderr[-1500:]}")
    raw = proc.stdout.strip()
    extraction = derive_fields(parse_json(raw))
    return {"extraction": extraction, "raw": raw,
            "seconds": round(elapsed, 1), "peak_rss_mb": round(peak_mb),
            "image_width": width_used, "model": MODEL.name}
