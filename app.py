#!/usr/bin/env python3
"""FitFirst - HackTheFashion Global'26 prototype.
Stdlib only. Mock mode (no key) clearly labelled; live mode calls Clothsy AI
server-side only. Key from env CLOTHSY_API_KEY, never sent to browser/repo.
Live flow (official docs 2026-12-17): POST /api/v1/tryons with
personImageUrl/garmentImageUrl/title/consent:true + Idempotency-Key,
then poll GET /api/v1/tryons/{id} every 2.5s until success/failed.
"""
import json, os, time, urllib.request, urllib.error, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

API = "https://api.clothsyai.fabricvton.com/api/v1"
KEY = os.environ.get("CLOTHSY_API_KEY", "").strip()
ROOT = Path(__file__).parent
CATALOG = [
 {"id":"denim","title":"Cropped denim jacket","occasion":["casual","travel"],"price":89,"sizes":"XS-XL","fit":"Regular","return_risk":"Low - structured shoulders"},
 {"id":"dress","title":"Linen summer dress","occasion":["event","travel"],"price":129,"sizes":"XS-XXL","fit":"Relaxed","return_risk":"Medium - check length"},
 {"id":"blazer","title":"Tailored navy blazer","occasion":["work","event"],"price":179,"sizes":"S-XXL","fit":"Slim","return_risk":"Medium - check sleeve"},
 {"id":"knit","title":"Oversized cream knit sweater","occasion":["casual","work"],"price":99,"sizes":"S-XL","fit":"Oversized","return_risk":"Low - forgiving drape"},
]

def clothsy(method, path, body=None, idem=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                 **({"Idempotency-Key": idem} if idem else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except Exception: return e.code, {"code": "HTTP_ERROR"}

class H(BaseHTTPRequestHandler):
    def send_json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            b = (ROOT/"static/index.html").read_bytes()
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path == "/api/catalog":
            self.send_json(200, {"mode": "live" if KEY else "mock", "items": CATALOG})
        elif self.path == "/api/health":
            self.send_json(200, {"ok": True, "mode": "live" if KEY else "mock"})
        else: self.send_json(404, {"error": "not found"})
    def do_POST(self):
        if self.path != "/api/tryon": return self.send_json(404, {"error":"not found"})
        try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        except Exception: return self.send_json(400, {"error":"bad json"})
        if data.get("consent") is not True or data.get("adult") is not True:
            return self.send_json(422, {"code":"CONSENT_REQUIRED","error":"Adult + photo-owner consent required."})
        item = next((c for c in CATALOG if c["id"]==data.get("garmentId")), None)
        if not item: return self.send_json(400, {"error":"unknown garment"})
        if not KEY:  # mock: no fabricated Clothsy render; UI overlays labelled simulation
            return self.send_json(200, {"mode":"mock","status":"success","resultUrl":None,
                "message":"MOCK MODE - no API key set. This is a labelled simulation, not a Clothsy render.",
                "garment": item})
        person, garment = data.get("personImageUrl",""), data.get("garmentImageUrl","")
        if not (person.startswith("https://") and garment.startswith("https://")):
            return self.send_json(400, {"error":"Live mode needs public HTTPS person + garment image URLs (JPEG/PNG <=4MB, no redirects)."})
        code, body = clothsy("POST","/tryons",{"personImageUrl":person,"garmentImageUrl":garment,
            "title":item["title"],"consent":True}, idem=str(uuid.uuid4()))
        if code not in (200,202) or "id" not in body:
            return self.send_json(502, {"mode":"live","error":body.get("code","START_FAILED"),"detail":body})
        tid = body["id"]
        for _ in range(24):  # ~60s poll
            time.sleep(2.5)
            code, body = clothsy("GET", f"/tryons/{tid}")
            if body.get("status") in ("success","failed"): break
        self.send_json(200, {"mode":"live","id":tid,"status":body.get("status"),
            "resultUrl":body.get("resultUrl"),"garment":item})
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT","8765"))
    print(f"FitFirst http://localhost:{port} mode={'live' if KEY else 'mock'}")
    ThreadingHTTPServer(("127.0.0.1",port), H).serve_forever()
