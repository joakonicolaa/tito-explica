# Shorts Bot: curiosidades en español, 100 % gratis

Cada día GitHub Actions hace esto solo:
1. **Guion:** Gemini (gratis) inventa un tema nuevo con la fórmula viral.
2. **Voz:** edge-tts (gratis).
3. **Imágenes:** Pollinations.ai (gratis).
4. **Montaje:** FFmpeg, con zoom y subtítulos palabra por palabra.
5. **Subida:** la YouTube Data API (gratis) lo sube a tu canal.

## Configuración (una sola vez)

### 1. Clave de Gemini (obligatoria)
Créala en https://aistudio.google.com/apikey y guárdala en el repo, en
**Settings → Secrets and variables → Actions → New repository secret**, con el nombre `GEMINI_API_KEY`.

Con eso ya funciona: en **Actions → Short diario → Run workflow** se genera un video,
que puedes descargar desde la ejecución (sección *Artifacts*).

### Clips de video reales (opcional, gratis)
Crea una clave en https://www.pexels.com/api/ y guárdala como secreto `PEXELS_API_KEY`
(en tu PC: `set PEXELS_API_KEY=tu_clave` en Windows). Así cada escena usa un clip HD real de fondo;
si no hay clave, usa la imagen de IA reescalada.

### 2. Subida automática a YouTube (se puede hacer desde el móvil)
1. En https://console.cloud.google.com crea un proyecto llamado "Tito Explica".
2. Busca **YouTube Data API v3** y pulsa **Habilitar**.
3. Ve a **Pantalla de consentimiento OAuth**: tipo **Externo**, con tu correo como usuario de prueba. Después pulsa **Publicar app** (si no, el permiso caduca a los 7 días).
4. Ve a **Credenciales → Crear credenciales → ID de cliente OAuth** de tipo **Aplicación web**,
   y en "URI de redireccionamiento autorizados" pon: `https://developers.google.com/oauthplayground`
   Copia el **ID de cliente** y el **Secreto de cliente**.
5. Abre https://developers.google.com/oauthplayground, toca ⚙️ y marca **Use your own OAuth credentials**; pega el ID y el secreto.
6. En el paso 1, escribe estos dos permisos y pulsa **Authorize APIs**:
   `https://www.googleapis.com/auth/youtube.upload` y `https://www.googleapis.com/auth/youtube.force-ssl`
   Entra con la cuenta del canal **Tito Explica** y acepta.
7. En el paso 2, pulsa **Exchange authorization code for tokens** y copia el **Refresh token**.
8. Guarda en GitHub (Settings → Secrets → Actions) los secretos `YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN`.

Cada día, a las 11:17 (hora de Argentina), el bot genera el video, lo sube **programado para las 19:00**
y deja un comentario con una pregunta. Para cambiar la hora: Settings → Variables → `YT_HORA` (por ejemplo, `20:30`).

⚠️ Mientras Google no audite tu proyecto (la auditoría es gratis y se pide en el formulario de la API de YouTube),
los videos subidos por API quedan en **privado**. Puedes publicarlos o programarlos desde YouTube Studio.

## Uso manual
```
pip install -r requirements.txt     # además necesitas FFmpeg instalado (no hace falta tarjeta gráfica)
python crear_short.py guiones/vias_tren.json
```

## Ajustes
- **Voz y velocidad:** cambia `VOZ` y `VELOCIDAD` en `crear_short.py` (voces: `edge-tts --list-voices | grep es-`).
- **Horarios:** cambia el `cron` en `.github/workflows/short_diario.yml`. Está en UTC; por defecto genera 1 video al día (19:13 hora Argentina).
- **Estilo de los fondos:** cambia `ESTILO_FONDO` en `crear_short.py`. **Personaje (Tito):** colores y expresiones en `personaje.py` (ejecútalo para regenerarlo).
