# CEDEMI Bot

Chatbot informativo de WhatsApp para CEDEMI. Responde consultas generales
sin agendar citas. Guarda el estado operativo del traspaso por chat. La información institucional
y el catálogo de servicios provienen de la carta de presentación oficial de
CEDEMI.

## Requisitos

- Python 3.11 o superior
- Cuenta de Meta for Developers con WhatsApp Cloud API
- ngrok para pruebas locales

## Instalación

```powershell
cd C:\Users\Ordenador\cemedi-bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `.env` con tus credenciales de Meta.

## Ejecutar localmente

```powershell
uvicorn app.main:app --reload --port 8000
```

Comprueba que responde:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

## Probar los textos sin WhatsApp

### Interfaz web de prueba

Con el servidor corriendo, abre:

```
http://localhost:8000
```

Verás un chat web sencillo. Al abrir la página aparece la
bienvenida con el aviso de privacidad y, justo debajo, la barra **Menú
Principal**, que abre una hoja inferior tipo WhatsApp con opciones de
información. La opción **Servicios** abre un submenú con laboratorio,
ecografías, rayos X y estudios complementarios. Las respuestas usan
`POST /demo` y no envían mensajes reales.

### Pruebas automáticas

```powershell
pytest -q
```

### Documentación de la API

Abre `http://localhost:8000/docs` para probar los endpoints manualmente.

## Conectar WhatsApp (pruebas)

1. Abre una terminal y ejecuta:

   ```powershell
   ngrok http 8000
   ```

2. Copia la URL HTTPS que entrega ngrok, por ejemplo
   `https://abc123.ngrok-free.app`.

3. En Meta for Developers, entra a WhatsApp > Configuración > Webhook.
4. URL del webhook: `https://abc123.ngrok-free.app/webhook`
5. Token de verificación: el mismo valor de `VERIFY_TOKEN` en `.env`.
6. Suscríbete al evento `messages`.
7. Escribe desde tu WhatsApp al número de prueba de Meta.

## Variables de entorno

| Variable | Descripción |
|---|---|
| `WHATSAPP_TOKEN` | Token de acceso de la app de Meta |
| `PHONE_NUMBER_ID` | ID del número de WhatsApp |
| `VERIFY_TOKEN` | Palabra secreta para verificar el webhook |
| `APP_SECRET` | Secreto de la app para validar la firma (obligatorio: sin él el webhook rechaza los mensajes) |
| `GRAPH_API_VERSION` | Versión de la API, por defecto `v27.0` |

## Base de conocimiento

El bot responde con la información oficial de CEDEMI:

- Identidad, misión, visión y principios institucionales.
- Laboratorio clínico: análisis rutinarios, microbiología y patología.
- Ecografía general y obstétrica, incluidas Doppler y otras ecografías.
- Rayos X corporales y dentales.
- Estudios complementarios: audiometría, espirometría, optometría y
  electrocardiograma.
- Horarios, ubicación y referencia.
- Plataformas de laboratorio e imágenes de rayos X.
- Atención a domicilio, oficinas y empresas.

Temas que el bot no debe inventar: precios, citas, disponibilidad, seguros,
formas de pago, teléfono, correo, médicos, preparación de exámenes, requisitos,
tiempos de entrega y cobertura. En esos casos indica que el personal de CEDEMI
debe confirmarlo.

El bot tampoco interpreta síntomas ni resultados, no recomienda medicamentos
ni tratamientos, y deriva a un profesional de salud.

## Personalizar la información

- `data/clinica.json`: datos institucionales, ubicación, horarios, plataformas
  y catálogo completo de servicios.
- `data/respuestas.json`: textos que envía el bot.

No hace falta tocar el código para cambiar la información de la clínica.

## Flujo

```
Abrir la demo
  -> bienvenida con aviso de privacidad
  -> habilitar Menú Principal

Mensaje entrante
  -> validar firma
  -> detectar intención por palabra clave o número de menú
  -> leer data/clinica.json
  -> responder con data/respuestas.json
  -> confirmar el webhook tras la aceptación de Meta
```

## Despliegue

### Opción rápida (Render, Railway o Fly.io)

1. Sube el proyecto a un repositorio de GitHub.
2. Crea un servicio web y conecta el repositorio.
3. Agrega las variables de entorno.
4. Comando de inicio: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Cambia el webhook de Meta a la URL pública del servicio.

### Opción con Docker

```powershell
docker build -t cemedi-bot .
docker run -p 8000:8000 --env-file .env cemedi-bot
```

En producción usa un proxy con HTTPS (Caddy o Nginx) o un PaaS que ya lo
incluya.

## Limitaciones de esta versión

- Guarda el identificador y las fechas de actividad de las atenciones humanas abiertas en SQLite. El bot no guarda el contenido de los mensajes.
- No agenda citas.
- No informa precios, seguros, formas de pago, teléfono, correo ni tiempos de
  resultados porque no están en la base de conocimiento oficial.
- Con Coexistencia, la opción de atención humana pausa el bot en ese chat.
- Responde solo mensajes de texto.
- La ventana de 24 horas de WhatsApp aplica: fuera de ella se necesitan
  plantillas aprobadas.
- El estado del traspaso se conserva tras un reinicio si se monta un volumen persistente.
- Las rutas `/` y `/demo` son una interfaz de prueba pública. Si no quieres
  exponerla en producción, elimínalas o protégelas antes de desplegar.


## Atención humana desde WhatsApp

Conecta el número mediante Coexistencia y suscribe el webhook a
`messages` y `smb_message_echoes`. Recepción atiende desde WhatsApp Business
o WhatsApp Web vinculado por QR. Verifica la recepción del evento al enviar
el primer mensaje del operador desde ese dispositivo.

Al pedir una persona, el bot confirma y espera en silencio. El plazo de
inactividad comienza con la primera respuesta de recepción. Cada mensaje
del paciente o del operador extiende la atención. Al vencer, el bot vuelve a
atender el chat y envía el aviso si sigue abierta la ventana de servicio de
WhatsApp. El bot revisa los vencimientos cada cinco segundos.

- `HANDOFF_IDLE_SECONDS`: 1800 segundos por defecto.
- `HANDOFF_DB_PATH`: archivo SQLite, por defecto `runtime/handoff.sqlite3`.
  En producción, monta un volumen persistente y apunta esta variable a un
  archivo del volumen, por ejemplo `/var/data/handoff.sqlite3`.
- Ejecuta una sola instancia con un solo worker, para que el webhook y la
  tarea de vencimiento coordinen cambios y envíos por chat.
