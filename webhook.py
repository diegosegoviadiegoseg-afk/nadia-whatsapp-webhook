#!/usr/bin/env python3
"""Webhook de WhatsApp para Nadia / Diego Segovia.
Solo libreria estandar de Python, sin dependencias.
Env vars en Render:
  VERIFY_TOKEN : mismo token que se pega en Meta como Identificador de verificacion
  INBOX_KEY : clave secreta para leer /inbox, solo la conoce Nadia
  WEBHOOK_PORT : puerto, Render usa 10000
Rutas:
  GET /webhook : verificacion de Meta, devuelve hub.challenge si el token coincide
  POST /webhook : Meta entrega mensajes, se guardan en inbox.json
  GET /inbox?key=... : Nadia lee mensajes nuevos, con ?clear=1 los borra tras leerlos
  GET /health : ok
"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

BASE = os.path.dirname(os.path.abspath(__file__))
INBOX_FILE = os.path.join(BASE, "inbox.json")
PORT = int(os.environ.get("PORT", os.environ.get("WEBHOOK_PORT", "10000")))

def verify_token():
    t = os.environ.get("VERIFY_TOKEN", "").strip()
    if t:
        return t
    try:
        with open(os.path.join(BASE, "verify_token.txt")) as f:
            return f.read().strip()
    except Exception:
        return ""

def inbox_key():
    return os.environ.get("INBOX_KEY", "").strip()

def load_inbox():
    try:
        with open(INBOX_FILE) as f:
            return json.load(f)
    except Exception:
        return []

def save_inbox(items):
    with open(INBOX_FILE, "w") as f:
        json.dump(items, f, ensure_ascii=False)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}", flush=True)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            return self._send(200, b"ok", "text/plain")
        if parsed.path in ("/webhook", "/webhook/"):
            qs = parse_qs(parsed.query)
            mode = qs.get("hub.mode", [""])[0]
            token = qs.get("hub.verify_token", [""])[0]
            challenge = qs.get("hub.challenge", [""])[0]
            if mode == "subscribe" and token == verify_token() and challenge:
                return self._send(200, challenge.encode(), "text/plain")
            return self._send(403, b"verification failed", "text/plain")
        if parsed.path in ("/inbox", "/inbox/"):
            qs = parse_qs(parsed.query)
            key = qs.get("key", [""])[0]
            if not inbox_key() or key != inbox_key():
                return self._send(403, b"forbidden", "text/plain")
            items = load_inbox()
            if qs.get("clear", [""])[0] == "1":
                save_inbox([])
            body = json.dumps({"messages": items}, ensure_ascii=False).encode()
            return self._send(200, body, "application/json")
        return self._send(404, b"not found", "text/plain")

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/webhook", "/webhook/"):
            return self._send(404, b"not found", "text/plain")
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(body.decode("utf-8"))
        except Exception:
            data = {"raw": body.decode("utf-8", errors="replace")}
        items = load_inbox()
        items.append(data)
        save_inbox(items[-100:])
        print("incoming saved, total: " + str(len(items)), flush=True)
        return self._send(200, b"EVENT_RECEIVED", "text/plain")

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    print(f"webhook listening on 0.0.0.0:{PORT}", flush=True)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
