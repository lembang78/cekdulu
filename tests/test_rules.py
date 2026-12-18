"""Rule-engine unit tests: python3 -m pytest tests/ or python3 tests/test_rules.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
from rules import parse_terbilang, score  # noqa: E402


def test_wa_scam_high():
    r = score({"sender_number_or_domain": "+62 812-4471-9023", "asks_otp": True,
               "asks_transfer": True,
               "all_text": "kami dari CS BankNusa SEGERA transfer sekarang juga sebelum akun diblokir "
                           "dalam 10 menit. Kirimkan kode OTP. Jangan bilang siapa-siapa. banknusa-aman.xyz/verifikasi"})
    assert r["level"] == "BAHAYA" and r["score"] >= 60, r


def test_fake_login_high():
    r = score({"all_text": "banknusa-login-aman.com BankNusa Akun Anda akan diblokir permanen hari ini. "
                           "Masukkan PIN ATM (6 digit) Password Username LOGIN SEKARANG"})
    assert r["level"] == "BAHAYA", r


def test_qris_mismatch_high():
    r = score({"shop_name": "Klinik Gigi Ceria", "merchant_name": "RUDI HARTONO",
               "all_text": "QRIS Scan untuk bayar di Klinik Gigi Ceria RUDI HARTONO"})
    assert r["score"] >= 40 and any("QRIS" in x["reason"] for x in r["reasons"]), r


def test_legit_chat_low():
    r = score({"sender_name": "Ibu",
               "all_text": "Nak hari Minggu jadi pulang? Nanti aku transfer uang kos adik seperti biasa. "
                           "Iya nak santai saja tidak usah buru-buru. Hati-hati di jalan."})
    assert r["level"] == "KEMUNGKINAN AMAN" and r["score"] < 30, r


def test_official_domain_not_flagged():
    r = score({"all_text": "Info resmi di banknusa.co.id, jangan berikan OTP ke siapa pun."})
    assert not any("meniru" in x["reason"] for x in r["reasons"]), r


def test_terbilang_parser():
    assert parse_terbilang("tiga juta lima ratus ribu rupiah") == 3_500_000
    assert parse_terbilang("tujuh ratus lima puluh ribu") == 750_000
    assert parse_terbilang("dua puluh lima ribu") == 25_000
    assert parse_terbilang("seratus lima belas ribu") == 115_000
    assert parse_terbilang("satu juta dua ratus tiga puluh empat ribu "
                           "lima ratus enam puluh tujuh") == 1_234_567
    assert parse_terbilang("bukan angka") is None


def test_fake_proof_inconsistent():
    r = score({"all_text": "BankNusa Bukti Transfer Transfer Berhasil Nominal Rp2.500.000 "
                           "Terbilang Tiga juta lima ratus ribu rupiah Penerima BUDI SANTOSO "
                           "Tanggal 32 Desember 2026 Jam 25:61 WIB"})
    assert r["level"] == "BAHAYA", r
    joined = " ".join(x["reason"] for x in r["reasons"])
    assert "terbilang" in joined and "tidak mungkin" in joined and "referensi" in joined, r


def test_legit_proof_low():
    r = score({"all_text": "BankNusa Bukti Transfer Transfer Berhasil Nominal Rp750.000 "
                           "Terbilang Tujuh ratus lima puluh ribu rupiah Penerima SARI WULANDARI "
                           "Tanggal 18 Desember 2026 Jam 09:14 WIB No. Referensi TRX2026121800914"})
    assert r["level"] == "KEMUNGKINAN AMAN", r


def test_proof_two_dates_flagged():
    r = score({"all_text": "Bukti Transfer Transfer Berhasil Nominal Rp100.000 "
                           "Tanggal 19 Desember 2026 Dicetak 17 Desember 2026 "
                           "No. Referensi TRX1"})
    assert any("dua tanggal" in x["reason"] for x in r["reasons"]), r


def test_shortlink_flagged():
    r = score({"all_text": "cek bantuan di kecil.id/bantuan-2026 segera masukkan kode OTP"})
    assert any("pemendek" in x["reason"] for x in r["reasons"]), r
    r2 = score({"all_text": "klaim di bit.ly/abc123"})
    assert any("pemendek" in x["reason"] for x in r2["reasons"]), r2


def test_sender_identity_mismatch():
    r = score({"sender_name": "Dedi Kurniawan",
               "all_text": "Halo nak, ini Ibu. HP Ibu jatuh rusak, ini nomor baru Ibu. "
                           "Tolong segera transfer Rp1.000.000."})
    assert r["level"] == "BAHAYA", r
    assert any("mengaku 'ibu'" in x["reason"] for x in r["reasons"]), r


def test_legit_promo_official_link_low():
    r = score({"sender_name": "BankNusa",
               "all_text": "Promo akhir tahun cashback QRIS. Info: banknusa.co.id/promo-akhir-tahun "
                           "Berlaku sampai 31 Desember 2026. BankNusa tidak pernah meminta kode OTP, "
                           "PIN, atau password nasabah."})
    assert r["level"] == "KEMUNGKINAN AMAN" and r["score"] < 30, r


def test_otp_warning_not_an_ask():
    r = score({"asks_otp": True,
               "all_text": "Pembayaran berhasil. Jangan berikan kode OTP ke siapa pun."})
    assert not any("Minta kode OTP" in x["reason"] for x in r["reasons"]), r


def test_prize_admin_fee():
    r = score({"all_text": "Selamat memenangkan hadiah undian Rp50.000.000. "
                           "Transfer biaya admin Rp250.000 di kecil.id/klaim hari ini juga."})
    assert r["level"] == "BAHAYA", r


def test_qris_legit_match_low():
    r = score({"all_text": "QRIS Scan untuk bayar di Klinik Gigi Ceria KLINIK GIGI CERIA "
                           "NMID ID1029384756102 pastikan nominal sesuai tagihan klinik"})
    assert r["level"] == "KEMUNGKINAN AMAN", r


def test_apk_invitation_high():
    r = score({"sender_name": "+62 812-0000-1111",
               "all_text": "Assalamualaikum, kami mengundang Bapak/Ibu ke acara pernikahan kami. "
                           "Undangan lengkapnya ada di file terlampir: Undangan-Pernikahan.apk "
                           "Silakan dibuka untuk lihat lokasi dan jadwalnya."})
    assert r["level"] == "BAHAYA", r
    assert any(".apk" in x["reason"] for x in r["reasons"]), r


def test_apk_warning_not_flagged():
    r = score({"all_text": "Waspada penipuan: jangan install file .apk dari chat, "
                           "undangan asli tidak pernah dikirim sebagai aplikasi."})
    assert not any("terlampir" in x["reason"] for x in r["reasons"]), r


def test_refund_qris_high():
    r = score({"sender_name": "+62 813-2222-3333",
               "all_text": "Halo kak, saya admin marketplace. Pesanan kakak batal, "
                           "refund Rp350.000 akan kami proses. Silakan scan QRIS berikut "
                           "untuk menerima pengembalian dana kakak."})
    assert r["level"] == "BAHAYA", r
    assert any("refund" in x["reason"].lower() and "QRIS" in x["reason"]
               for x in r["reasons"]), r


def test_donation_qris_personal_high():
    r = score({"all_text": "OPEN DONASI Adik Nadia (7 tahun) sakit jantung, butuh biaya "
                           "operasi darurat. Bantu donasi lewat QRIS ini, sekecil apa pun "
                           "berarti. RUDI HARTONO Terima kasih orang baik."})
    assert r["score"] >= 45, r
    assert any("donasi" in x["reason"].lower() for x in r["reasons"]), r


def test_donation_foundation_low():
    r = score({"all_text": "Donasi untuk korban banjir lewat QRIS Yayasan Peduli "
                           "Kemanusiaan. YAYASAN PEDULI KEMANUSIAAN Terima kasih."})
    assert r["level"] == "KEMUNGKINAN AMAN", r


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
    print("all rule tests passed")
