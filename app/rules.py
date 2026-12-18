"""Deterministic scam-signal rule engine for CekDulu.

No LLM in scoring: input is the structured extraction (dict) plus the raw
transcribed text, output is an explainable 0-100 risk score with reasons
in simple Bahasa Indonesia. Every point comes from a named rule below.
"""
import calendar
import re

# Official domains of brands scammers commonly impersonate (names only).
OFFICIAL_DOMAINS = {
    "banknusa": "banknusa.co.id",  # fictional brand used in demo cases
    "bca": "bca.co.id",
    "bri": "bri.co.id",
    "mandiri": "bankmandiri.co.id",
    "bni": "bni.co.id",
    "dana": "dana.id",
    "ovo": "ovo.id",
    "gopay": "gopay.co.id",
    "shopeepay": "shopee.co.id",
}
SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".site", ".online", ".icu", ".vip", ".buzz")
# Link shorteners hide the real destination. kecil.id is the fictional
# shortener used in our synthetic cases; the rest are real services.
SHORTLINK_DOMAINS = {"bit.ly", "s.id", "tinyurl.com", "rb.gy", "cutt.ly",
                     "t.co", "shorturl.at", "kecil.id", "pendek.id"}
MONTHS_ID = {"januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5,
             "juni": 6, "juli": 7, "agustus": 8, "september": 9,
             "oktober": 10, "november": 11, "desember": 12,
             "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7,
             "agu": 8, "sep": 9, "okt": 10, "nov": 11, "des": 12}

URGENCY = [
    "segera", "sekarang juga", "dalam 10 menit", "dalam 5 menit",
    "akun diblokir", "akan diblokir", "diblokir permanen", "hangus",
    "buru-buru", "cepat transfer", "hari ini juga", "jangan ditunda",
]
NEGATION = ("tidak usah", "nggak usah", "ga usah", "tidak perlu", "santai", "jangan buru")
SECRECY = ["jangan bilang siapa", "rahasia", "jangan beritahu", "jangan kasih tahu"]
OTP_ASK = ["kode otp", "kirimkan otp", "kirim otp", "masukkan pin", "pin atm",
           "password anda", "kode verifikasi yang masuk"]


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def _domains_in(text):
    t = text.lower()
    # OCR often splits a domain: "banknusa-login Aman.com" -> join it back,
    # but only when the first chunk already looks like part of a domain
    # (contains a hyphen or a brand name), so "di banknusa.co.id" stays intact.
    def _join(m):
        head = m.group(1)
        if "-" in head or any(b in head.replace("-", "") for b in OFFICIAL_DOMAINS):
            return head + "-" + m.group(2)
        return m.group(0)
    t = re.sub(r"([a-z0-9-]+)\s+([a-z0-9-]+\.[a-z]{2,})", _join, t)
    # Join OCR-split dots ("banknusa . co . id") only when the right side
    # looks like a TLD or the left side carries a brand — otherwise a
    # sentence break ("...2026. BankNusa tidak...") becomes a fake domain.
    tlds = {"com", "id", "co", "xyz", "top", "click", "site", "online",
            "net", "org", "icu", "vip", "buzz", "ly", "at", "gy"}
    def _dot(m):
        left, right = m.group(1), m.group(2)
        if right in tlds or any(b in left.replace("-", "") for b in OFFICIAL_DOMAINS):
            return left + "." + right
        return m.group(0)
    t = re.sub(r"([a-z0-9-]+)\s*\.\s*([a-z]{2,})", _dot, t)
    found = re.findall(r"(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})(?:/[^\s]*)?", t)
    return [d for d in found if not d.endswith((".png", ".jpg"))]


def _name_tokens(name):
    stop = {"pt", "cv", "toko", "klinik", "bank", "the", "dan"}
    return {t for t in re.findall(r"[a-z]+", _norm(name)) if t not in stop and len(t) > 2}


def _otp_asked(text, flag):
    """OTP ask, ignoring warnings like 'jangan berikan kode OTP' /
    'bank tidak pernah meminta kode OTP' (legit promos/notifications)."""
    hits = [m.start() for k in OTP_ASK for m in re.finditer(re.escape(k), text)]
    if not hits:
        return bool(flag)
    for pos in hits:
        clause_start = max(text.rfind(c, 0, pos) for c in ".\n;") + 1
        clause = text[clause_start:pos + 30]
        if re.search(r"(jangan|tidak pernah|tidak akan|waspada)[^.]{0,40}"
                     r"(berikan|bagikan|kasih|meminta|minta|memberikan)", clause):
            continue  # this mention is a warning, not an ask
        return True
    return False


_WORD_NUM = {"satu": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5,
             "enam": 6, "tujuh": 7, "delapan": 8, "sembilan": 9,
             "sepuluh": 10, "sebelas": 11}


def parse_terbilang(words):
    """Indonesian number words -> int, or None if unparseable.
    Handles ratus/ribu/juta/miliar/triliun (seratus/seribu included)."""
    toks = [t for t in re.findall(r"[a-z]+", _norm(words)) if t != "rupiah"]
    if not toks:
        return None
    total, current, pending, last_scale = 0, 0, 0, 1
    scales = {"ribu": 1_000, "juta": 1_000_000, "miliar": 1_000_000_000,
              "milyar": 1_000_000_000, "triliun": 1_000_000_000_000}
    for t in toks:
        if t in ("sepuluh", "sebelas"):
            current += _WORD_NUM[t]
        elif t in _WORD_NUM:
            pending += _WORD_NUM[t]
        elif t == "belas":
            current += pending + 10
            pending = 0
        elif t == "puluh":
            current += max(pending, 1) * 10
            pending = 0
        elif t == "ratus":
            current += max(pending, 1) * 100
            pending = 0
        elif t == "seratus":
            current += 100
        elif t == "seribu":
            total += 1_000
            last_scale = 1_000
        elif t in scales:
            if scales[t] >= last_scale and total:
                return None  # out-of-order scale: not a clean terbilang
            total += max(current + pending, 1) * scales[t]
            current, pending, last_scale = 0, 0, scales[t]
        else:
            return None
    return total + current + pending


def _proof_inconsistencies(text):
    """Transfer-proof checks. Flags inconsistencies only — never declares
    a proof fake from pixels/text alone. Returns list of (points, reason)."""
    out = []
    is_proof = "bukti transfer" in text or "transfer berhasil" in text
    # Amount in digits vs amount in words (terbilang).
    m_amt = re.search(r"(?:nominal|jumlah|total)[^\d]{0,25}rp?\s?([\d][\d.]*)", text) \
        or re.search(r"rp\s?([\d][\d.]*)", text)
    m_words = re.search(r"terbilang[:\s]*([a-z ]+?)(?:rupiah|\n|$)", text)
    if m_amt and m_words:
        digits = int(m_amt.group(1).replace(".", ""))
        words_val = parse_terbilang(m_words.group(1))
        if words_val is not None and words_val != digits:
            out.append((35, f"Nominal angka (Rp{digits:,}) beda dengan nominal terbilang "
                            f"di bukti ini. Bukti transfer resmi tidak pernah beda begitu — "
                            "cek mutasi di aplikasi resmi, jangan percaya gambar ini saja."
                        .replace(",", ".")))
    # Impossible dates / times.
    dates = []
    for d, mon, y in re.findall(r"\b(\d{1,2})\s+([a-z]+)\s+(\d{4})\b", text):
        if mon in MONTHS_ID:
            day, month, year = int(d), MONTHS_ID[mon], int(y)
            if day > calendar.monthrange(year, month)[1]:
                out.append((25, f"Tanggal di gambar ini tidak mungkin ada: {d} {mon} {y}. "
                                "Itu tanda gambarnya dibuat/diedit, bukan tangkapan layar asli."))
            else:
                dates.append((year, month, day))
    for hh, mm in re.findall(r"\b(\d{1,2}):(\d{2})\b", text):
        if int(hh) > 23 or int(mm) > 59:
            out.append((20, f"Jam di gambar ini tidak mungkin ada: {hh}:{mm}. "
                            "Itu tanda gambarnya dibuat/diedit."))
            break
    # Two different transaction dates on one proof.
    if is_proof and len(set(dates)) > 1:
        out.append((15, "Ada dua tanggal berbeda di bukti transfer ini. "
                        "Cocokkan dengan mutasi di aplikasi resmi sebelum percaya."))
    # Missing reference number on a claimed transfer proof.
    if is_proof and not re.search(r"(no\.?\s*ref|referensi|id transaksi|no\.?\s*transaksi|ref\s*:)", text):
        out.append((15, "Bukti transfer ini tidak ada nomor referensinya. Bukti resmi "
                        "selalu punya nomor referensi/ID transaksi yang bisa dicek."))
    return out


def score(extraction: dict) -> dict:
    """extraction keys (all optional): image_type, sender_name,
    sender_number_or_domain, visible_links, amounts, merchant_name,
    shop_name, asks_otp, urgency_phrases, asks_transfer, all_text."""
    text = _norm(extraction.get("all_text", ""))
    links = [str(x).lower() for x in extraction.get("visible_links") or []]
    domains = set()
    for link in links:
        domains.update(_domains_in(link))
    domains.update(_domains_in(text))
    sender = _norm(extraction.get("sender_name", ""))
    sender_id = _norm(extraction.get("sender_number_or_domain", ""))

    points, reasons = 0, []

    def add(p, reason):
        nonlocal points
        points += p
        reasons.append({"points": p, "reason": reason})

    # 1) Asking for OTP / PIN / password — real banks never do this.
    if _otp_asked(text, extraction.get("asks_otp")):
        add(35, "Minta kode OTP / PIN / password. Bank dan e-wallet asli TIDAK PERNAH minta itu ke nasabah.")

    # 2) Urgency / pressure (negated phrases like "tidak usah buru-buru" don't count).
    hits = []
    for phrase in URGENCY:
        for m in re.finditer(re.escape(phrase), text):
            before = text[max(0, m.start() - 30):m.start()]
            if not any(n in before for n in NEGATION):
                hits.append(phrase)
                break
    if hits:
        add(20, "Ada tekanan buru-buru / ancaman blokir (" + ", ".join(sorted(set(hits))[:3]) +
            "). Penipu pakai cara ini supaya korban tidak sempat mikir.")

    # 3) Lookalike domain: brand name inside a domain that is not official.
    for dom in sorted(domains):
        brand = next((b for b in OFFICIAL_DOMAINS if b in dom.replace("-", "")), None)
        official = OFFICIAL_DOMAINS.get(brand) if brand else None
        if brand and dom != official and not dom.endswith("." + official):
            add(35, f"Alamat situs '{dom}' meniru nama {brand.upper()}, tapi alamat resminya {official}. Ini tanda situs palsu.")
            break
        if dom.endswith(SUSPICIOUS_TLDS):
            add(25, f"Alamat situs '{dom}' memakai akhiran yang sering dipakai penipu. Jangan klik.")
            break

    # 4) Claims to be official CS but writes from a personal number.
    claims_official = any(k in text or k in sender for k in
                          ("cs bank", "customer service", "dari bank", "pihak bank", "admin bank"))
    personal_number = bool(re.search(r"(\+?62|0)[\s-]?8[\d\s-]{7,}", sender_id + " " + sender + " " + text[:200]))
    if claims_official and personal_number:
        add(20, "Mengaku CS/pihak bank tapi chat dari nomor HP pribadi. CS resmi tidak chat nasabah dari nomor pribadi.")

    # 5) Transfer request (weak signal alone; legit chats mention transfers
    # too). A transfer *proof* mentioning the word is not a request.
    if extraction.get("asks_transfer") or "transfer" in text:
        proof_only = ("bukti transfer" in text or "transfer berhasil" in text) and not re.search(
            r"(tolong|segera|cepat|mohon|harap|silakan|ayo)\s+transfer"
            r"|transfer\s+(ke|saldo|biaya|uang|sebesar|rp)", text)
        if not proof_only:
            add(15, "Ada ajakan transfer uang. Pastikan dulu penerima dan alasannya benar lewat jalur resmi.")

    # 6) Secrecy pressure.
    if any(k in text for k in SECRECY):
        add(15, "Diminta merahasiakan dari orang lain. Penipu takut korban cerita dan ketahuan.")

    # 7) QRIS merchant mismatch: printed shop name vs merchant name on the QR.
    shop = extraction.get("shop_name") or ""
    merchant = extraction.get("merchant_name") or ""
    if not shop:  # fallback: "scan untuk bayar di <nama tempat>" on its own line
        for line in extraction.get("all_text", "").splitlines():
            m = re.search(r"bayar di (.+)$", line.strip(), re.I)
            if m:
                shop = m.group(1).strip()
                break
    if not merchant:  # fallback: an ALL-CAPS name line in the transcription
        m = re.search(r"\b([A-Z]{3,}(?: [A-Z]{3,})+)\b", extraction.get("all_text", ""))
        if m and "QRIS" not in m.group(1):
            merchant = m.group(1).title()
    if shop and merchant and not (_name_tokens(shop) & _name_tokens(merchant)):
        add(40, f"Nama tempat '{shop}' beda dengan nama penerima QRIS '{merchant}'. "
                "Uangmu masuk ke orang lain, bukan ke tempat itu. Ini pola stiker QRIS palsu.")
        business = {"klinik", "toko", "apotek", "cafe", "kafe", "resto", "restoran",
                    "pt", "cv", "usaha", "jaya", "berkah", "sejahtera", "mart", "store"}
        mtoks = _name_tokens(merchant)
        if 2 <= len(mtoks) <= 3 and not (mtoks & business):
            add(25, f"Penerima QRIS atas nama orang pribadi ('{merchant}'), bukan nama usaha. "
                    "QRIS tempat usaha seharusnya atas nama usaha itu.")

    # 8) Shortlink: destination hidden behind a link shortener.
    for dom in sorted(domains & SHORTLINK_DOMAINS):
        add(20, f"Linknya pakai pemendek alamat ('{dom}'), jadi tujuan aslinya "
                "disembunyikan. Bank/e-wallet resmi tidak kirim link pendek ke nasabah.")
        break

    # 9) Sender identity mismatch: claims to be family/official, but the
    # chat header name is somebody else (classic "ini Ibu, nomor baru").
    role = re.search(r"\bini (ibu|mama|ayah|bapak|papa|kakak|adik)\b", text) or \
        re.search(r"\b(ibu|mama|ayah|bapak) (ganti nomor|nomor baru)\b", text)
    new_number = any(k in text for k in ("nomor baru", "ganti nomor", "hp rusak",
                                          "hp jatuh", "nomor lama"))
    if role and role.group(1) not in sender and (new_number or "transfer" in text):
        add(30, f"Pengirim mengaku '{role.group(1)}' tapi nama di atas chat bukan itu"
                + (f" ('{extraction.get('sender_name')}')" if extraction.get("sender_name") else "")
                + ", dan ceritanya nomor baru/HP rusak. Ini pola penipuan mengaku keluarga. "
                "Telepon nomor lama yang kamu simpan dulu sebelum percaya.")
    else:
        claimed = re.search(r"\b(?:saya|ini|nama saya)\s+([a-z]+(?: [a-z]+)?)\s+dari\s+"
                            r"(bank|cs|customer service|pihak)", text)
        if claimed and sender and claimed.group(1).split()[0] not in sender \
                and not re.search(r"\d", sender):
            add(25, f"Pengirim mengaku bernama '{claimed.group(1)}' dari pihak resmi, "
                    f"tapi nama di atas chat '{extraction.get('sender_name')}'. "
                    "Nama pengirim dan pengakuannya tidak cocok.")

    # 10) Prize + admin-fee pattern.
    if re.search(r"(menang|memenangkan|hadiah|undian)", text) and "biaya admin" in text:
        add(30, "Katanya menang hadiah/undian tapi harus bayar biaya admin dulu. "
                "Hadiah asli tidak pernah minta pemenang transfer biaya apa pun.")

    # 11) Transfer-proof inconsistencies (flagged, never declared fake).
    for p, reason in _proof_inconsistencies(text):
        add(p, reason)

    # 12) APK attachment disguised as courier receipt / wedding invitation
    # (current modus, BSSN warnings Dec 2026). A warning ABOUT apk files
    # ("jangan install file .apk") is not an attachment — don't flag it.
    apk_file = re.search(r"[\w-]+\.apk\b", text)
    apk_warning = re.search(r"(jangan|waspada|hati-hati)[^.]{0,40}(install|pasang|buka|klik)[^.]{0,30}apk", text)
    if apk_file and not apk_warning:
        add(50, f"Ada file aplikasi '{apk_file.group(0)}' terlampir. Undangan, resi paket, "
                "dan surat resmi TIDAK PERNAH dikirim sebagai file .apk. Jangan install — "
                "file seperti ini bisa mencuri OTP dan menguras rekening.")
        if re.search(r"(undangan|resi|paket|kurir|pengiriman|surat tilang|tagihan)", text):
            add(20, "File .apk itu disamarkan sebagai undangan/resi/surat. Itu modus penipuan "
                    "yang lagi marak — hapus pesannya, jangan dibuka filenya.")

    # 13) Fake marketplace admin: refund via QRIS scan. Real refunds go
    # back to the original payment method / in-app balance, never by
    # scanning a QR code (scanning QRIS means YOU pay).
    if re.search(r"(refund|pengembalian dana|dana kembali|uang kembali)", text) and \
            re.search(r"(scan|pindai)[^.]{0,30}(qris|qr\b|kode qr)", text):
        add(45, "Katanya refund/pengembalian dana, tapi disuruh scan QRIS. Refund asli "
                "tidak pernah lewat scan QRIS — scan QRIS itu artinya KAMU yang bayar. "
                "Refund resmi masuk ke saldo/metode pembayaran awal di aplikasi.")
        if re.search(r"admin", text) and personal_number:
            add(20, "Mengaku admin marketplace tapi chat dari nomor HP pribadi. "
                    "Admin resmi hanya lewat fitur chat di dalam aplikasi.")

    # 14) Donation appeal with QRIS pasted on a photo, receiver is a
    # personal name (not a foundation/lembaga). Emotional story + QRIS
    # to a person = verify through an official foundation first.
    if re.search(r"(donasi|galang dana|bantu|sedekah|open donasi)", text) and "qris" in text:
        merch = merchant
        if not merch:
            m = re.search(r"\b([A-Z]{3,}(?: [A-Z]{3,})+)\b", extraction.get("all_text", ""))
            if m and "QRIS" not in m.group(1):
                merch = m.group(1).title()
        foundation = {"yayasan", "lembaga", "foundation", "dompet", "rumah", "zakat",
                      "infaq", "wakaf", "peduli", "kemanusiaan", "sosial"}
        mtoks = _name_tokens(merch) if merch else set()
        if merch and 2 <= len(mtoks) <= 3 and not (mtoks & foundation) \
                and not (mtoks & {"klinik", "toko", "apotek", "pt", "cv", "mart", "store"}):
            add(35, f"Ajakan donasi lewat QRIS, tapi penerima dananya nama orang pribadi "
                    f"('{merch}'), bukan yayasan/lembaga resmi. Donasi lewat yayasan resmi "
                    "yang bisa dicek izinnya, jangan asal scan QR di foto.")
            if re.search(r"(sakit|operasi|rumah sakit|yatim|darurat|kritis|meninggal|banjir|kebakaran)", text):
                add(15, "Ceritanya menekan perasaan (sakit/darurat) supaya kamu buru-buru "
                        "donasi tanpa cek dulu. Berhenti sebentar, cek nama penerima dan "
                        "yayasan-nya lewat jalur resmi.")

    points = min(points, 100)
    if points >= 60:
        level, action = "BAHAYA", ("Jangan transfer, jangan klik link, jangan kasih OTP/PIN. "
                                   "Blokir nomornya, lalu hubungi bank/e-wallet lewat nomor resmi di kartu atau aplikasi resmi.")
    elif points >= 30:
        level, action = "HATI-HATI", ("Berhenti dulu. Cek lewat aplikasi resmi atau telepon nomor resmi, "
                                      "jangan pakai nomor/link dari pesan ini.")
    else:
        level, action = "KEMUNGKINAN AMAN", ("Tidak ketemu tanda penipuan yang kuat. Tetap cek nama penerima "
                                             "sebelum transfer, seperti biasa.")
    return {"score": points, "level": level, "reasons": reasons, "action": action}
