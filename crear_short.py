#!/usr/bin/env python3
"""Genera un YouTube Short completo GRATIS a partir de un guion JSON.

- Voz: edge-tts (gratis, sin clave)
- Fondos: Pollinations.ai (gratis) + reescalado IA local Real-ESRGAN (nitidez)
- Personaje fijo (assets/personaje.png) animado encima de cada fondo
- Transiciones con "whoosh", música opcional (assets/musica/*.mp3)
- Subtítulos de 1-3 palabras con la palabra activa resaltada, en la zona baja

Uso: python crear_short.py guiones/vias_tren.json
"""
import asyncio, json, os, random, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import edge_tts

VOZ = "es-MX-JorgeNeural"
VELOCIDAD = "+12%"
W, H, FPS = 1080, 1920, 30
TRANS = 0.25                     # duración de cada transición (s)
AQUI = Path(__file__).resolve().parent
PJ_DIR = AQUI / "assets" / "personaje"
PJ_ALTO = 840
# formas de aparecer: abajo_izq, abajo_der, asoma_izq, asoma_der, centro, grande_izq, grande_der
POSICIONES = ["asoma_der", "abajo_izq", "centro", "asoma_izq", "grande_der", "abajo_der", "grande_izq"]


def pose(nombre):
    """Devuelve (alto, giro_grados, espejo, x, y) como expresiones de ffmpeg."""
    e = "max(0\\,(0.35-t))"           # entrada en los primeros 0.35 s
    rebote = "12*sin(t*7)"
    if nombre == "abajo_izq":
        return PJ_ALTO, 0, False, "-40", f"H-h+30+{e}*1500+{rebote}"
    if nombre == "abajo_der":
        return PJ_ALTO, 0, True, "W-w+40", f"H-h+30+{e}*1500+{rebote}"
    if nombre == "asoma_izq":   # se asoma inclinado desde el borde izquierdo
        return 1000, 28, False, f"-w*0.42-{e}*1800+8*sin(t*3)", "180+6*sin(t*5)"
    if nombre == "asoma_der":
        return 1000, -28, True, f"W-w*0.58+{e}*1800-8*sin(t*3)", "180+6*sin(t*5)"
    if nombre == "centro":      # salta desde abajo en el centro
        return 720, 0, False, "(W-w)/2", f"H-h+20+{e}*1800+10*abs(sin(t*6))"
    if nombre == "grande_izq":  # primer plano, cortado por el borde
        return 1300, 8, False, f"-w*0.36-{e}*1500", f"H-h*0.6+{rebote}"
    if nombre == "grande_der":
        return 1300, -8, True, f"W-w*0.64+{e}*1500", f"H-h*0.6+{rebote}"
    return pose("abajo_izq")


EMOCIONES = ["sorprendido", "normal", "preocupado", "normal", "feliz", "enojado", "feliz"]
MODELO_UPSCALE = AQUI / "models" / "realesr-animevideov3.pth"
URL_MODELO = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth"
ESTILO_FONDO = ("Semi-realistic 3D animated movie style, Pixar quality, vibrant colors, "
                "cinematic lighting, highly detailed, vertical composition, no text, no letters")
CF_CUENTA = os.environ.get("CF_ACCOUNT_ID", "ac0308a68cb3763283947288d63d4b33")  # no es secreto
# modelos de Cloudflare Workers AI (gratis), en orden de preferencia
CF_MODELOS = ["black-forest-labs/flux-2-klein-9b", "black-forest-labs/flux-2-dev",
              "leonardo/lucid-origin", "leonardo/phoenix-1.0"]


# ---------- imágenes ----------
def _cloudflare(modelo, prompt, semilla):
    """Genera una imagen 768x1344 con Cloudflare Workers AI. El token lo pone el proxy."""
    import base64, uuid
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_CUENTA}/ai/run/@cf/{modelo}"
    token = os.environ.get("CF_API_TOKEN", "proxy-injected")
    campos = {"prompt": prompt[:1900], "width": 576, "height": 1024, "seed": semilla}  # el reescalador lo lleva a 2K
    if modelo.startswith("black-forest-labs/flux-2"):   # FLUX.2 pide multipart/form-data
        lim = uuid.uuid4().hex
        cuerpo = b"".join(
            f"--{lim}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
            for k, v in campos.items()) + f"--{lim}--\r\n".encode()
        tipo = f"multipart/form-data; boundary={lim}"
    else:
        cuerpo, tipo = json.dumps({**campos, "num_steps": 25}).encode(), "application/json"
    req = urllib.request.Request(url, data=cuerpo, headers={
        "Authorization": f"Bearer {token}", "Content-Type": tipo})
    with urllib.request.urlopen(req, timeout=240) as r:
        datos, ctype = r.read(), r.headers.get("Content-Type", "")
    if "json" in ctype:
        return base64.b64decode(json.loads(datos)["result"]["image"])
    return datos


def _pollinations(prompt, semilla):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:900])
           + f"?width=768&height=1344&nologo=true&seed={semilla}")
    with urllib.request.urlopen(url, timeout=180) as r:
        return r.read()


_cuota_cf_agotada = False


def descargar_imagen(prompt, destino, semilla):
    """Cloudflare (FLUX.2, buena calidad) y, si falla, Pollinations como último recurso."""
    global _cuota_cf_agotada
    for modelo in CF_MODELOS:
        if _cuota_cf_agotada:
            break
        for intento in range(2):
            try:
                destino.write_bytes(_cloudflare(modelo, prompt, semilla))
                return
            except urllib.error.HTTPError as e:
                if e.code == 429:   # cupo diario gratis agotado: es compartido por todos los modelos
                    print("   Cupo diario gratis de Cloudflare agotado (se renueva a las 21:00 hora Argentina)")
                    _cuota_cf_agotada = True
                    break
                print(f"   {modelo.split('/')[-1]} falló ({e}); reintento")
                time.sleep(5)
            except Exception as e:
                print(f"   {modelo.split('/')[-1]} falló ({e}); reintento")
                time.sleep(5)
    if os.environ.get("PERMITIR_POLLINATIONS") != "1":
        raise RuntimeError("Sin cupo de Cloudflare: no genero imágenes de baja calidad "
                           "(PERMITIR_POLLINATIONS=1 para permitirlo)")
    for intento in range(5):
        try:
            destino.write_bytes(_pollinations(prompt, semilla))
            time.sleep(5)
            return
        except Exception as e:
            print(f"   reintento Pollinations ({e})")
            time.sleep(15 + 10 * intento)
    raise RuntimeError("No se pudo generar la imagen")


_modelo = None
def reescalar(origen, destino):
    """Real-ESRGAN x4 en CPU (~6 s por imagen). Si falla, usa lanczos."""
    global _modelo
    from PIL import Image
    try:
        import numpy as np, torch
        from spandrel import ModelLoader
        if _modelo is None:
            if not MODELO_UPSCALE.exists():
                MODELO_UPSCALE.parent.mkdir(exist_ok=True)
                urllib.request.urlretrieve(URL_MODELO, MODELO_UPSCALE)
            _modelo = ModelLoader().load_from_file(str(MODELO_UPSCALE)).eval()
        im = np.asarray(Image.open(origen).convert("RGB")).astype("float32") / 255
        with torch.no_grad():
            o = _modelo(torch.from_numpy(im).permute(2, 0, 1)[None])
        img = Image.fromarray((o[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).astype("uint8"))
    except Exception as e:
        print(f"   (reescalado IA no disponible: {e}; uso lanczos)")
        img = Image.open(origen).convert("RGB")
    # recortar la franja inferior (marca de agua) y llevar a 2x de 1080x1920
    w, h = img.size
    img = img.crop((0, 0, w, int(h * 0.96)))
    escala = max(W * 2 / img.width, H * 2 / img.height)
    img = img.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
    x, y = (img.width - W * 2) // 2, (img.height - H * 2) // 2
    img.crop((x, y, x + W * 2, y + H * 2)).save(destino, quality=95)


# ---------- clips de video reales (Pexels, gratis con clave) ----------
def buscar_video_pexels(consulta, destino, usados):
    """Descarga un clip vertical HD de Pexels. Devuelve True si lo consigue."""
    clave = os.environ.get("PEXELS_API_KEY")
    if not clave or not consulta:
        return False
    url = ("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": consulta, "orientation": "portrait", "size": "medium", "per_page": 15}))
    try:
        req = urllib.request.Request(url, headers={"Authorization": clave, "User-Agent": "shorts-bot"})
        with urllib.request.urlopen(req, timeout=60) as r:
            videos = json.load(r).get("videos", [])
        for v in videos:
            if v["id"] in usados or v.get("duration", 0) < 4:
                continue
            archivos = [f for f in v["video_files"] if f.get("height") and f["height"] >= 1280
                        and f["height"] > f["width"] and f["file_type"] == "video/mp4"]
            if not archivos:
                continue
            mejor = min(archivos, key=lambda f: abs(f["height"] - 1920))
            req = urllib.request.Request(mejor["link"], headers={"User-Agent": "shorts-bot"})
            with urllib.request.urlopen(req, timeout=180) as r:
                destino.write_bytes(r.read())
            usados.add(v["id"])
            return True
    except Exception as e:
        print(f"   (Pexels no disponible: {e}; uso imagen IA)")
    return False


# ---------- voz ----------
async def narrar(texto, destino):
    com = edge_tts.Communicate(texto, VOZ, rate=VELOCIDAD, boundary="WordBoundary",
                               proxy=os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"))
    palabras = []
    with open(destino, "wb") as f:
        async for c in com.stream():
            if c["type"] == "audio":
                f.write(c["data"])
            elif c["type"] == "WordBoundary":
                ini = c["offset"] / 1e7
                palabras.append((c["text"], ini, ini + c["duration"] / 1e7))
    return palabras


def duracion(archivo):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(archivo)]).strip())


# ---------- subtítulos ----------
def ts(s):
    return f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:05.2f}"


def crear_ass(palabras, destino):
    grupos, actual = [], []
    for i, (p, a, b) in enumerate(palabras):
        actual.append((p, a, b))
        sig = palabras[i + 1] if i + 1 < len(palabras) else None
        largo = sum(len(w) for w, _, _ in actual) + len(actual) - 1
        prox = len(sig[0]) + 1 if sig else 0
        if len(actual) == 3 or not sig or sig[1] - b > 0.18 or largo + prox > 17:
            grupos.append(actual); actual = []
    cab = f"""[Script Info]
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,Inter ExtraBold,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,1,0,1,9,5,2,50,50,870,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    eventos = []
    for gi, g in enumerate(grupos):
        fin_grupo = grupos[gi + 1][0][1] if gi + 1 < len(grupos) else g[-1][2] + 0.4
        for wi, (p, a, b) in enumerate(g):
            fin = g[wi + 1][1] if wi + 1 < len(g) else fin_grupo
            partes = [(r"{\c&H00D7FF&\fscx112\fscy112}" + q + r"{\c&HFFFFFF&\fscx100\fscy100}")
                      if wj == wi else q for wj, (q, _, _) in enumerate(g)]
            pop = r"{\fscx85\fscy85\t(0,90,\fscx100\fscy100)}" if wi == 0 else ""
            eventos.append(f"Dialogue: 0,{ts(a)},{ts(fin)},S,,0,0,0,,{pop}{' '.join(partes)}")
    destino.write_text(cab + "\n".join(eventos), encoding="utf-8")


# ---------- vídeo ----------
def clip_escena(fondo, dur, destino, idx, palabras, emocion, posicion, es_video=False):
    frames = int(dur * FPS) + 1
    zoom = [
        "z='1+0.10*on/{f}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'",
        "z='1.10-0.10*on/{f}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'",
        "z='1.08':x='(iw-iw/zoom)*on/{f}':y='ih/2-ih/zoom/2'",
        "z='1.08':x='(iw-iw/zoom)*(1-on/{f})':y='ih/2-ih/zoom/2'",
    ][idx % 4].format(f=frames)
    if es_video:
        fondo_f = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                   f"fps={FPS},setpts=PTS-STARTPTS,")
        entrada = ["-stream_loop", "-1", "-i", str(fondo)]
    else:
        fondo_f = f"[0:v]zoompan={zoom}:d={frames}:s={W}x{H}:fps={FPS},"
        entrada = ["-loop", "1", "-i", str(fondo)]

    alto, giro, espejo, x, y = pose(posicion)
    flip = ",hflip" if espejo else ""
    if giro:
        flip += f",rotate={giro}*PI/180:c=none:ow=rotw({giro}*PI/180):oh=roth({giro}*PI/180)"
    # boca: abierta a ratos mientras dice cada palabra (lip-sync simple)
    habla = "+".join(f"between(t\\,{a:.2f}\\,{b:.2f})" for _, a, b in palabras) or "0"
    abierta = f"gt({habla}\\,0)*lt(mod(t\\,0.2)\\,0.12)"
    parpadeo = f"lt(mod(t+{idx*0.7:.1f}\\,3.2)\\,0.13)"
    capas = [f"cuerpo_{emocion}.png", f"boca_{emocion}_cerrada.png",
             f"boca_{emocion}_abierta.png", "parpado.png"]
    for c in capas:
        entrada += ["-loop", "1", "-i", str(PJ_DIR / c)]
    f = [fondo_f + "eq=saturation=1.12:contrast=1.04,unsharp=5:5:0.6[bg]"]
    for i in range(4):
        f.append(f"[{i+1}:v]scale=-1:{alto},format=rgba{flip}[c{i}]")
    ov = f"overlay=x='{x}':y='{y}':eval=frame"
    f.append(f"[bg][c0]{ov}[v0]")
    f.append(f"[v0][c1]{ov}:enable='not({abierta})'[v1]")
    f.append(f"[v1][c2]{ov}:enable='{abierta}'[v2]")
    if emocion == "feliz":          # ojos ya cerrados en arco: no parpadea
        parpadeo = "0"
    f.append(f"[v2][c3]{ov}:enable='{parpadeo}',format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *entrada,
        "-filter_complex", ";".join(f), "-map", "[v]",
        "-frames:v", str(frames), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "16", str(destino)], check=True)


def whoosh(destino):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
        "anoisesrc=d=0.45:c=pink:a=0.9", "-af",
        "highpass=f=400,lowpass=f=5000,afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.25,volume=0.35",
        str(destino)], check=True)


async def main(ruta_guion):
    g = json.loads(Path(ruta_guion).read_text(encoding="utf-8"))
    if not (PJ_DIR / "parpado.png").exists():   # dibujar el personaje si falta
        sys.path.insert(0, str(AQUI)); import personaje; personaje.main()
    nombre = Path(ruta_guion).stem
    tmp = Path("salida") / nombre
    tmp.mkdir(parents=True, exist_ok=True)
    semilla = random.randint(1, 10**6)
    estilo = g.get("estilo_fondo", ESTILO_FONDO)

    todas, inicios, clips, audios, t0 = [], [], [], [], 0.0
    pexels_usados = set()
    n = len(g["escenas"])
    for i, esc in enumerate(g["escenas"]):
        print(f"Escena {i+1}/{n}: {esc['texto'][:50]}...")
        mp3, raw, fondo, mp4 = (tmp / f"{i}.mp3", tmp / f"{i}_raw.jpg",
                                tmp / f"{i}_hd.jpg", tmp / f"{i}.mp4")
        palabras = await narrar(esc["texto"], mp3)
        d = duracion(mp3)
        emocion = esc.get("emocion") or EMOCIONES[i % len(EMOCIONES)]
        posicion = esc.get("posicion") or POSICIONES[i % len(POSICIONES)]
        if not (PJ_DIR / f"cuerpo_{emocion}.png").exists():
            emocion = "normal"
        clip_pexels = tmp / f"{i}_pexels.mp4"
        if clip_pexels.exists() or buscar_video_pexels(esc.get("video"), clip_pexels, pexels_usados):
            print("   fondo: video real de Pexels")
            clip_escena(clip_pexels, d + TRANS, mp4, i, palabras, emocion, posicion, es_video=True)
            todas += [(p, a + t0, b + t0) for p, a, b in palabras]
            inicios.append(t0); t0 += d
            clips.append(mp4); audios.append(mp3)
            continue
        if not raw.exists():
            descargar_imagen(f"{estilo}. {esc['imagen']}. No people, no characters.", raw, semilla + i)
        if not fondo.exists():
            reescalar(raw, fondo)
        clip_escena(fondo, d + TRANS, mp4, i, palabras, emocion, posicion)
        todas += [(p, a + t0, b + t0) for p, a, b in palabras]
        inicios.append(t0); t0 += d
        clips.append(mp4); audios.append(mp3)

    crear_ass(todas, tmp / "subs.ass")

    # 1) vídeo: escenas unidas con transiciones sincronizadas con la voz + subtítulos
    efectos = ["slideleft", "smoothup", "circleopen", "slideright", "wipeleft", "smoothdown"]
    entradas, filtro, prev = [], [], "[0:v]"
    for c in clips:
        entradas += ["-i", str(c)]
    for i in range(1, n):
        filtro.append(f"{prev}[{i}:v]xfade=transition={efectos[i % len(efectos)]}:"
                      f"duration={TRANS}:offset={inicios[i]:.3f}[x{i}]")
        prev = f"[x{i}]"
    subs = str(tmp / "subs.ass").replace("\\", "/").replace(":", "\\:")
    fuentes = str(AQUI / "assets" / "fuentes").replace("\\", "/").replace(":", "\\:")
    filtro.append(f"{prev}ass='{subs}':fontsdir='{fuentes}'[v]")
    video = tmp / "video.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *entradas, "-filter_complex",
        ";".join(filtro), "-map", "[v]", "-c:v", "libx264", "-preset", "medium",
        "-crf", "18", "-pix_fmt", "yuv420p", str(video)], check=True)

    # 2) audio: voz + whoosh en cada transición + música opcional
    alista = tmp / "alista.txt"
    alista.write_text("".join(f"file '{a.resolve()}'\n" for a in audios))
    voz = tmp / "voz.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
        "-i", str(alista), str(voz)], check=True)
    wh = tmp / "whoosh.wav"; whoosh(wh)

    ins = ["-i", str(voz)]                     # entrada 1
    partes, etiquetas = [], ["[1:a]"]
    for i in range(1, n):                      # entradas 2..n
        ins += ["-i", str(wh)]
        partes.append(f"[{i+1}:a]adelay={max(0, int((inicios[i]-0.15)*1000))}:all=1[w{i}]")
        etiquetas.append(f"[w{i}]")
    musicas = sorted((AQUI / "assets" / "musica").glob("*.mp3"))
    if musicas:
        ins += ["-stream_loop", "-1", "-i", str(random.choice(musicas))]
        partes.append(f"[{n+1}:a]volume=0.12[mus]"); etiquetas.append("[mus]")
    partes.append(f"{''.join(etiquetas)}amix=inputs={len(etiquetas)}:duration=first:"
                  f"normalize=0,loudnorm=I=-14:TP=-1.5[a]")
    final = Path("salida") / f"{nombre}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), *ins,
        "-filter_complex", ";".join(partes), "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)], check=True)
    print(f"\nListo: {final} ({duracion(final):.1f} s)")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
