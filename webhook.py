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
  GET /privacy : politica de privacidad de la app Nadia (para Meta for Developers)
  GET /data-deletion : instrucciones para eliminar los datos de usuario
  GET /terms : terminos del servicio de la app Nadia (para Meta for Developers)
"""

TERMS_HTML = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Terminos del Servicio - Nadia</title></head><body>
<h1>Terminos del Servicio - Nadia</h1>
<p>Ultima actualizacion: 26 de noviembre de 2026.</p>
<p>Nadia es el asistente personal de Diego Segovia, asesor de telefonia. Esta aplicacion usa la API de WhatsApp Business de Meta unicamente para recibir y responder mensajes de WhatsApp enviados por clientes al numero de WhatsApp Business de Diego Segovia (+52 1 844 182 1125), con el fin de atenderlos, cotizar planes y equipos de AT&amp;T Prime, y agendar citas en sucursal, sin compromiso.</p>
<p>Las cotizaciones son informativas y sin compromiso; la contratacion, verificacion de identidad y entrega de equipos se realizan en sucursal. El usuario puede dejar de recibir mensajes en cualquier momento escribiendo "No me interesa" o pidiendo la eliminacion de sus datos en <a href="/data-deletion">/data-deletion</a>.</p>
<p>El servicio se presta tal cual, sin garantias, y puede cambiar o suspenderse en cualquier momento. Contacto: Diego Segovia, WhatsApp Business +52 1 844 182 1125.</p>
</body></html>"""

PRIVACY_HTML = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Politica de Privacidad - Nadia</title></head><body>
<h1>Politica de Privacidad - Nadia</h1>
<p>Ultima actualizacion: 26 de noviembre de 2026.</p>
<p>Nadia es el asistente personal de Diego Segovia, asesor de Prime, distribuidor autorizado de AT&amp;T en Mexico. Esta aplicacion usa la API de WhatsApp Business de Meta unicamente para recibir y responder mensajes de WhatsApp enviados por clientes al numero de WhatsApp Business de Diego Segovia (+52 1 844 182 1125), con el fin de atenderlos, cotizar planes y equipos, y agendar citas en sucursal.</p>
<h2>Datos que recopilamos</h2>
<p>Recibimos a traves del webhook de WhatsApp: el numero de telefono del remitente, el contenido del mensaje y la fecha y hora del mensaje. No recopilamos contrasenas, datos bancarios ni ubicacion.</p>
<h2>Uso de los datos</h2>
<p>Los datos se usan solo para responder al cliente que escribio, darle seguimiento a su cotizacion o cita, y mejorar la atencion. No vendemos, alquilamos ni compartimos los datos con terceros, excepto con Meta como proveedor de WhatsApp y con Render como proveedor de alojamiento del webhook.</p>
<h2>Conservacion</h2>
<p>Los mensajes se conservan solo el tiempo necesario para atender al cliente y despues se eliminan a peticion del usuario. El titular puede pedir la eliminacion de sus datos en cualquier momento, ver <a href="/data-deletion">/data-deletion</a>.</p>
<h2>Contacto</h2>
<p>Responsable: Diego Segovia, asesor AT&amp;T Prime. WhatsApp Business: +52 1 844 182 1125.</p>
</body></html>"""

DATA_DELETION_HTML = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Eliminacion de datos - Nadia</title></head><body>
<h1>Eliminacion de datos de usuario - Nadia</h1>
<p>Si escribiste al WhatsApp Business de Diego Segovia (+52 1 844 182 1125) y quieres que eliminemos tus mensajes y tu numero de telefono de nuestros registros, hazlo asi:</p>
<ol>
<li>Envia un mensaje de WhatsApp al +52 1 844 182 1125 con el texto: "Eliminar mis datos".</li>
<li>O escribe a Diego Segovia por ese mismo numero indicando tu numero y que quieres la eliminacion de tus datos.</li>
</ol>
<p>Eliminaremos tus mensajes y tu numero de nuestro webhook en un plazo maximo de 30 dias y te confirmaremos por WhatsApp cuando quede hecho. No conservamos copias despues de la eliminacion.</p>
</body></html>"""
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
        if parsed.path in ("/privacy", "/privacy/"):
            return self._send(200, PRIVACY_HTML.encode(), "text/html; charset=utf-8")
        if parsed.path in ("/data-deletion", "/data-deletion/"):
            return self._send(200, DATA_DELETION_HTML.encode(), "text/html; charset=utf-8")
        if parsed.path in ("/terms", "/terms/"):
            return self._send(200, TERMS_HTML.encode(), "text/html; charset=utf-8")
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
