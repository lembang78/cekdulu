#!/usr/bin/env python3
"""CekDulu local web UI. Stdlib only, no external calls at runtime.
Run: python3 app/server.py  ->  http://127.0.0.1:8765"""
import json
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from extract import extract          # noqa: E402
from rules import score              # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES = {
    "a": "a-wa-penipuan.png", "b": "b-login-palsu.png",
    "c": "c-qris-beda-nama.png", "d": "d-chat-asli.png",
    "e": "e-grup-gelap-terkubur.png", "f": "f-bukti-transfer-janggal.png",
    "g": "g-bukti-transfer-asli.png", "h": "h-promo-asli.png",
    "i": "i-ngaku-ibu-nomor-baru.png", "j": "j-qris-asli.png",
    "k": "k-undian-biaya-admin.png", "l": "l-notifikasi-asli.png",
    "m": "m-apk-undangan.png", "n": "n-refund-qris.png",
    "o": "o-donasi-qris.png",
}

import json as _json
PAGE = """<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CekDulu — cek screenshot sebelum transfer</title>
<style>
body{font-family:system-ui,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;color:#1c2430;background:#faf9f6}
h1{margin-bottom:4px}.sub{color:#55606e;margin-top:0}
.privacy{background:#e7f4ec;border:1px solid #9fd3ae;border-radius:10px;padding:10px 14px}
button{padding:10px 14px;border-radius:8px;border:1px solid #b9c2cc;background:#fff;cursor:pointer;margin:4px 4px 4px 0}
button.main{background:#0a6b4f;color:#fff;border-color:#0a6b4f;font-weight:600}
#score{font-size:44px;font-weight:800}
.bahaya{color:#b3261e}.hati{color:#b26a00}.aman{color:#0a6b4f}
.card{background:#fff;border:1px solid #e0ddd4;border-radius:12px;padding:16px;margin:14px 0}
img.prev{max-width:260px;border:1px solid #ddd;border-radius:8px}
pre{white-space:pre-wrap;background:#f4f2ec;padding:10px;border-radius:8px;font-size:13px}
</style></head><body>
<h1>CekDulu</h1>
<p class="sub">Dapat chat / link / QRIS mencurigakan? Screenshot dulu, cek di sini <b>sebelum transfer</b>.
Buat siapa pun yang sering dapat pesan penipuan — terutama orang tua kita.</p>
<p class="privacy">🔒 <b>100% offline.</b> Gambar dibaca model VisionPsy2 langsung di perangkat ini.
Tidak ada gambar yang dikirim ke server mana pun.</p>

<div class="card">
<input type="file" id="file" accept="image/*">
<button class="main" onclick="checkFile()">Cek screenshot saya</button>
<p>Atau coba contoh (gambar buatan, bukan data asli):</p>
<button onclick="checkCase('a')">Chat WA penipu</button>
<button onclick="checkCase('b')">Login palsu</button>
<button onclick="checkCase('c')">QRIS beda nama</button>
<button onclick="checkCase('d')">Chat asli (aman)</button>
<button onclick="checkCase('e')">Grup gelap, scam terkubur</button>
<button onclick="checkCase('f')">Bukti transfer janggal</button>
<button onclick="checkCase('g')">Bukti transfer asli (aman)</button>
<button onclick="checkCase('h')">Promo asli (aman)</button>
<button onclick="checkCase('i')">Ngaku Ibu nomor baru</button>
<button onclick="checkCase('j')">QRIS asli (aman)</button>
<button onclick="checkCase('k')">Undian biaya admin</button>
<button onclick="checkCase('l')">Notifikasi asli (aman)</button>
<button onclick="checkCase('m')">File APK undangan</button>
<button onclick="checkCase('n')">Refund scan QRIS</button>
<button onclick="checkCase('o')">Donasi QRIS nama pribadi</button>
</div>
<div id="out"></div>
<script>
const out=document.getElementById('out');
function busy(img){out.innerHTML='<div class="card">'+(img?'<img class="prev" src="'+img+'">':'')+
 '<p>Model lagi membaca gambar di perangkat ini… (CPU, bisa 1-3 menit)</p></div>'}
async function show(resp,img){const d=await resp.json();
 if(d.error){out.innerHTML='<div class="card">Gagal: '+d.error+'</div>';return}
 const cls=d.result.level==='BAHAYA'?'bahaya':(d.result.level==='HATI-HATI'?'hati':'aman');
 out.innerHTML='<div class="card">'+(img?'<img class="prev" src="'+img+'">':'')+
 '<div id="score" class="'+cls+'">'+d.result.score+'/100 — '+d.result.level+'</div>'+
 '<ul>'+d.result.reasons.map(r=>'<li>'+r.reason+' <small>(+'+r.points+')</small></li>').join('')+'</ul>'+
 '<p><b>Langkah aman:</b> '+d.result.action+'</p>'+
 '<small>Dibaca model '+d.model+' dalam '+d.seconds+' detik, RAM puncak ±'+d.peak_rss_mb+' MB, offline.</small>'+
 '<details><summary>Teks yang terbaca model</summary><pre>'+
 (d.extraction.all_text||JSON.stringify(d.extraction,null,1))+'</pre></details></div>'}
const CASE_FILES=__CASE_FILES__;
async function checkCase(k){busy('/cases/'+CASE_FILES[k]);
 show(await fetch('/check-case',{method:'POST',body:JSON.stringify({case:k})}),
      '/cases/'+CASE_FILES[k])}
async function checkFile(){const f=document.getElementById('file').files[0];
 if(!f){alert('Pilih gambar dulu ya');return}
 busy(URL.createObjectURL(f));
 show(await fetch('/check',{method:'POST',body:f}),URL.createObjectURL(f))}
const _auto=new URLSearchParams(location.search).get('case');
if(_auto&&CASE_FILES[_auto])checkCase(_auto);
</script></body></html>""".replace("__CASE_FILES__", _json.dumps(CASES))


def run_check(image_path):
    got = extract(image_path)
    return {**got, "result": score(got["extraction"])}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.split("?")[0] == "/":
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path.startswith("/cases/") and Path(self.path).name in CASES.values():
            self._send(200, (ROOT / "cases" / Path(self.path).name).read_bytes(), "image/png")
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            if self.path == "/check-case":
                name = CASES[json.loads(body)["case"]]
                result = run_check(ROOT / "cases" / name)
            elif self.path == "/check":
                with tempfile.NamedTemporaryFile(suffix=".img", delete=False) as tmp:
                    tmp.write(body)
                    result = run_check(tmp.name)
            else:
                return self._send(404, json.dumps({"error": "not found"}))
            self._send(200, json.dumps(result, ensure_ascii=False))
        except Exception as e:  # surface the real error, never fake a result
            self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("CekDulu jalan di http://127.0.0.1:8765 (Ctrl+C untuk berhenti)")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
