# Webhook de WhatsApp para Nadia

Servidor gratis en Render, solo Python estandar, sin dependencias.

## Despliegue en Render (gratis)
1. Crea cuenta gratis en render.com (con Google).
2. New > Web Service > Build and deploy from a Git repository > elige este repo.
3. Name: nadia-whatsapp-webhook, Region: la que te salga, Branch: main.
4. Build Command: vacio. Start Command: `python3 webhook.py`
5. Instance Type: Free.
6. Environment Variables, anade estas dos:
   - `VERIFY_TOKEN` = tu token de verificacion (el que Nadia te dio, no lo subas al repo)
   - `INBOX_KEY` = la clave que te de Nadia, solo para leer la bandeja
7. Create Web Service. Copia la URL, por ejemplo https://nadia-whatsapp-webhook.onrender.com

## En Meta
- Developers > Nadia > Conectar en WhatsApp > Paso 2 > Configurar Webhooks
- URL de devolucion de llamada: https://nadia-whatsapp-webhook.onrender.com/webhook
- Identificador de verificacion: el mismo VERIFY_TOKEN de arriba
- Verificar y guardar, suscribirse a messages.

## Como lee Nadia los mensajes
Nadia consulta cada pocos minutos:
`GET https://nadia-whatsapp-webhook.onrender.com/inbox?key=INBOX_KEY&clear=1`

Nota: el plan Free de Render se duerme tras 15 minutos sin trafico y tarda unos segundos en despertar con el primer mensaje. Es gratis y sirve para empezar.
