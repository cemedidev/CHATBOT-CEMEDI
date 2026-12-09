# Contexto del proyecto: Chatbot CEDEMI

Documento de traspaso para retomar el proyecto en una conversación nueva.
Última actualización: 2 de noviembre de 2026.

## 1. Objetivo

Crear un chatbot informativo de WhatsApp para la clínica **CEDEMI**.

Alcance de esta versión:

- Responde consultas generales sobre servicios, laboratorio, ecografías,
  rayos X, estudios complementarios, horarios, ubicación, plataformas
  digitales, atención a domicilio, información institucional y privacidad.
- **No agenda citas.**
- **No guarda datos personales ni historial.**
- No da diagnósticos ni consejo médico.
- Deriva a una persona o a urgencias cuando corresponde.
- No inventa precios, teléfonos, correos, seguros, pagos, médicos ni
  requisitos porque no están en la base de conocimiento oficial.

La agenda de citas, la base de datos y el registro formal de consentimiento
quedan para una versión futura.

## 2. Decisiones tomadas

| Tema | Decisión |
|---|---|
| Lenguaje/backend | Python 3.11 + FastAPI |
| Canal | WhatsApp Cloud API (Meta oficial) |
| Base de datos | Ninguna en esta versión (sin estado) |
| Configuración | Archivos JSON editables (`data/`) |
| Sesiones | No se usan; cada mensaje se responde por palabra clave |
| Alternativa descartada | n8n (rápido, pero menos portable para la versión con citas) |
| Alternativa descartada | Java/C# (más peso y configuración para este alcance) |
| Hosting previsto | Render, Railway o Fly.io (o VPS con Docker) |
| Pruebas locales | Interfaz web propia + pytest + ngrok para WhatsApp |

## 3. Arquitectura

```
Usuario de WhatsApp
        |
        v
Meta WhatsApp Cloud API
        |  webhook HTTPS
        v
FastAPI (app/main.py)
        |
        +--> valida firma X-Hub-Signature-256
        +--> extrae mensajes de texto
        +--> app/router.py detecta intención
        +--> lee data/clinica.json y data/respuestas.json
        |
        v
Meta Graph API envia la respuesta
```

Sin base de datos: el bot es sin estado y todo el contenido sale de JSON.

## 4. Flujo conversacional

Primer mensaje: bienvenida con aviso de privacidad y referencia al Menú
Principal. Justo debajo de la bienvenida aparece la barra **Menú Principal**,
que abre una hoja inferior tipo WhatsApp con:

- Servicios
- Horarios
- Ubicación
- Resultados y Plataformas
- Atención al Paciente

La opción **Servicios** abre un submenú dentro de la misma hoja con:

- Exámenes de Laboratorio
- Ecografías
- Rayos X
- Estudios Complementarios

El submenú tiene una flecha para volver al Menú Principal. El aspa, el fondo
oscuro o la tecla Escape cierran el menú. Al elegir una opción se envía la
consulta y el menú se cierra.

Reglas:

- Emergencia: indica acudir a la puerta principal de emergencias del Hospital
  de Machachi, frente a CEDEMI.
- Humano: indica acudir a recepción; no hay teléfono ni correo en la base.
- Resultados: comparte la plataforma de laboratorio y aclara que solo sirve
  para resultados de laboratorio, no para imágenes.
- Texto no reconocido: fallback con el menú.
- Mensaje que no es texto: pide escribir texto o usar el menú.
- No hay estado: no se recuerda la opción anterior entre mensajes.

## 5. Privacidad

Como no se guardan datos, el bot solo informa. Texto actual:

> Este asistente no guarda datos personales ni historial de la conversación.
> La información que compartas se utilizará únicamente para atender tu
> consulta y brindarte soporte. Para conocer el aviso de protección de datos
> personales, solicítalo en recepción de CEDEMI. WhatsApp conserva el
> historial según sus propias políticas.

Para la versión futura con citas se deberá agregar:

1. Aviso previo antes de pedir datos.
2. Botón o palabra "ACEPTO".
3. Registro de consentimiento con fecha, hora, versión del aviso y número.
4. Política de tratamiento de datos enlazada y accesible.
5. Revisión legal según el país de CEDEMI.

## 6. Archivos del proyecto

```
C:\Users\Ordenador\cemedi-bot\
├── app\
│   ├── __init__.py
│   ├── config.py        # variables de entorno y rutas
│   ├── main.py          # webhook, /health, /, /demo
│   ├── router.py        # intenciones por palabra clave y respuestas
│   └── whatsapp.py      # envío de mensajes a Meta Graph API
├── data\
│   ├── clinica.json     # información oficial y catálogo de servicios
│   └── respuestas.json  # textos del bot
├── tests\
│   ├── test_router.py   # pruebas de la lógica y del catálogo
│   └── test_web.py      # pruebas de la interfaz web
├── web\
│   └── index.html       # chat de prueba en el navegador
├── .env                 # credenciales locales (NO subir a Git)
├── .env.example         # plantilla de variables
├── .gitignore
├── Dockerfile
├── pytest.ini           # corrige el import de "app" al usar pytest
├── requirements.txt
├── README.md
└── CONTEXTO.md          # este documento
```

## 7. Estado actual

Completado y verificado:

- [x] Entorno virtual `.venv` creado con Python 3.11.4.
- [x] Dependencias instaladas.
- [x] Webhook GET para verificación de Meta.
- [x] Webhook POST con validación de firma HMAC.
- [x] Router de intenciones por palabras clave y opciones numéricas.
- [x] Respuestas desde JSON, sin tocar código.
- [x] Interfaz web de prueba en `http://localhost:8000`.
- [x] Mensaje de bienvenida con aviso de privacidad y referencia al menú.
- [x] Barra Menú Principal debajo de la bienvenida y hoja inferior tipo
  WhatsApp con submenú de servicios, overlay y cierre, sin catálogo complejo.
- [x] Endpoint `POST /demo` para probar respuestas sin WhatsApp.
- [x] Endpoint `/health`.
- [x] 49 pruebas pasando con `pytest -q`.
- [x] `.env` creado a partir de `.env.example` (con valores de ejemplo).
- [x] `pytest.ini` agregado para que `pytest` encuentre el paquete `app`.
- [x] Base de conocimiento oficial de CEDEMI cargada en `data/clinica.json`.
- [x] Catálogo completo de laboratorio, ecografías, rayos X corporales y
  dentales, y estudios complementarios.
- [x] Horarios, ubicación, referencia, plataformas digitales, misión, visión,
  principios y atención a domicilio.
- [x] Detección de exámenes específicos por nombre y sinónimos.
- [x] Respuestas de confirmación para datos no disponibles.
- [x] Protección médica: no interpreta síntomas ni resultados, no recomienda
  medicamentos y deriva a un profesional de salud.

Pendiente:

- [ ] Confirmar con CEDEMI si desea publicar teléfono, correo, precios,
  seguros, formas de pago y tiempos de resultados.
- [ ] Crear la app en Meta for Developers y obtener credenciales.
- [ ] Completar `.env` con token, phone number ID y app secret.
- [ ] Instalar ngrok (no está instalado todavía).
- [ ] Configurar el webhook en Meta y suscribirse a `messages`.
- [ ] Probar el flujo completo desde WhatsApp.
- [ ] Desplegar en Render/Railway/Fly.io o VPS.
- [ ] Versión futura: citas, base de datos PostgreSQL y consentimiento.

## 8. Cómo ejecutar

```powershell
cd C:\Users\Ordenador\cemedi-bot
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

Abrir:

- `http://localhost:8000` -> chat web de prueba.
- `http://localhost:8000/health` -> estado del servidor.
- `http://localhost:8000/docs` -> documentación de la API.

Pruebas:

```powershell
pytest -q
```

Si PowerShell bloquea la activación:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 9. Variables de entorno

| Variable | Uso |
|---|---|
| `WHATSAPP_TOKEN` | Token de acceso de Meta |
| `PHONE_NUMBER_ID` | ID del número de WhatsApp |
| `VERIFY_TOKEN` | Secreto para verificar el webhook |
| `APP_SECRET` | Secreto de la app para validar la firma |
| `GRAPH_API_VERSION` | Versión de la API (`v27.0`) |

Importante: nunca compartir `.env`, tokens ni el app secret. El archivo
`.env` está excluido en `.gitignore`.

## 10. Cómo probar con WhatsApp

1. Crear app en `https://developers.facebook.com` (tipo Empresa).
2. Agregar el producto WhatsApp.
3. Obtener token temporal, Phone Number ID y App Secret.
4. Pegarlos en `.env` y reiniciar uvicorn.
5. Agregar el número personal como destinatario de prueba en Meta.
6. Instalar ngrok y ejecutar `ngrok http 8000`.
7. En Meta, configurar webhook:
   - URL: `https://URL-DE-NGROK/webhook`
   - Token: el mismo `VERIFY_TOKEN` del `.env`.
   - Suscribirse al evento `messages`.
8. Escribir al número de prueba desde WhatsApp.

Casos de prueba: `hola`, `1`, `2`, `3`, `4`, `5`, `6`, `7`,
`exámenes de sangre`, `ecografía 4D`, `Doppler de miembros inferiores`,
`radiografía de tórax`, `radiografía panorámica`, `audiometría`,
`exámenes a domicilio`, `resultados`, `precios`, `humano`, `emergencia`,
`xyz`.

## 11. Próximo paso inmediato

La información oficial ya está cargada. Para terminar:

1. Probar en `http://localhost:8000` la bienvenida y las preguntas
   del catálogo.
2. Confirmar con CEDEMI los datos que aún no existen en la base: teléfono,
   correo, precios, seguros, formas de pago, médicos, preparación de exámenes,
   requisitos, tiempos de resultados y cobertura a domicilio.
3. Crear la app en Meta, completar `.env` y probar con el número de prueba.
4. Instalar ngrok y configurar el webhook.
5. Desplegar en Render/Railway/Fly.io o VPS.

La versión futura incluirá citas, base de datos PostgreSQL y consentimiento.

## 12. Prompt para retomar en otra conversación

Copiar y pegar esto al iniciar un chat nuevo:

```
Estoy trabajando en el proyecto C:\Users\Ordenador\cemedi-bot.
Es un chatbot informativo de WhatsApp para CEDEMI, hecho con Python 3.11 +
FastAPI y WhatsApp Cloud API. Esta versión NO agenda citas y NO guarda datos:
responde con la base de conocimiento oficial sobre laboratorio, ecografías,
rayos X, estudios complementarios, horarios, ubicación, plataformas,
atención a domicilio, información institucional y privacidad. Cuando no hay
un dato (precios, teléfono, seguros, etc.) indica que el personal debe
confirmarlo.

Lee el archivo C:\Users\Ordenador\cemedi-bot\CONTEXTO.md para el contexto
completo, revisa el estado actual del código y continúa desde ahí. No
rehagas lo que ya funciona. El siguiente paso es probar el catálogo en la
interfaz web, completar los datos faltantes con CEDEMI, configurar Meta y
desplegar. Mantén el código simple, en español, sin base de datos en esta
fase y sin dar consejo médico.
```

## 13. Advertencias

- Las credenciales de Meta son temporales (el token de prueba dura 24 h).
- La URL gratuita de ngrok cambia al reiniciar.
- WhatsApp permite responder texto libre dentro de la ventana de 24 h;
  fuera de ella se necesitan plantillas aprobadas.
- Las rutas `/` y `/demo` son públicas. Si se despliega, eliminarlas o
  protegerlas si no se quieren exponer.
- La política de privacidad definitiva debe ser revisada por un abogado.
