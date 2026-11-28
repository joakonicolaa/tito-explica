#!/usr/bin/env python3
"""Genera un YouTube Short completo GRATIS a partir de un guion JSON.

Voz: edge-tts (Microsoft Edge, gratis, sin clave)
Imágenes: Pollinations.ai (gratis, sin clave)
Subtítulos palabra por palabra: tiempos que devuelve edge-tts
Montaje: FFmpeg

Uso: python crear_short.py guiones/vias_tren.json
"""
import asyncio, json, os, random, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

import edge_tts

VOZ = "es-MX-JorgeNeural"
VELOCIDAD = "+12%"
W, H, FPS = 1080, 1920, 30


def descargar_imagen(prompt, destino, semilla):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
           + f"?width=768&height=1344&nologo=true&seed={semilla}")
    import time
    for intento in range(8):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                destino.write_bytes(r.read())
            time.sleep(5)  # respetar límite gratuito
            return
        except Exception as e:
            print(f"   reintento imagen ({e})")
            time.sleep(15 + 10 * intento)
    raise RuntimeError("No se pudo generar la imagen")


async def narrar(texto, destino):
    """Crea el mp3 y devuelve [(palabra, inicio_s, fin_s)]."""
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


def ts(s):
    return f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:05.2f}"


def crear_ass(palabras, destino):
    cab = f"""[Script Info]
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,Inter,105,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lineas = []
    for i, (p, ini, fin) in enumerate(palabras):
        fin = palabras[i + 1][1] if i + 1 < len(palabras) else fin + 0.3
        # palabra activa en amarillo con pequeño "pop"
        txt = r"{\fscx80\fscy80\t(0,80,\fscx100\fscy100)}" + p.upper()
        if len(p) > 6 or p[-1:] in ",.!?":
            txt = r"{\c&H00E5FF&}" + txt
        lineas.append(f"Dialogue: 0,{ts(ini)},{ts(fin)},S,,0,0,0,,{txt}")
    destino.write_text(cab + "\n".join(lineas), encoding="utf-8")


def clip_escena(img, dur, destino):
    frames = int(dur * FPS) + 1
    zoom = random.choice([
        "zoompan=z='1+0.12*on/{f}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'",
        "zoompan=z='1.12-0.12*on/{f}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'",
        "zoompan=z='1.1':x='(iw-iw/zoom)*on/{f}':y='ih/2-ih/zoom/2'",
    ]).format(f=frames)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(img),
        "-vf", f"scale={W*2}:{H*2},{zoom}:d={frames}:s={W}x{H}:fps={FPS},format=yuv420p",
        "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", str(destino)],
        check=True)


async def main(ruta_guion):
    g = json.loads(Path(ruta_guion).read_text(encoding="utf-8"))
    tmp = Path("salida") / Path(ruta_guion).stem
    tmp.mkdir(parents=True, exist_ok=True)
    semilla = random.randint(1, 10**6)  # misma semilla = estilo más uniforme

    todas, t0, clips, audios = [], 0.0, [], []
    for i, esc in enumerate(g["escenas"]):
        print(f"Escena {i+1}/{len(g['escenas'])}: {esc['texto'][:50]}...")
        mp3, img, mp4 = tmp / f"{i}.mp3", tmp / f"{i}.jpg", tmp / f"{i}.mp4"
        palabras = await narrar(esc["texto"], mp3)
        if not img.exists():
            descargar_imagen(f"{g['estilo']}, {esc['imagen']}", img, semilla)
        d = duracion(mp3)
        clip_escena(img, d, mp4)
        todas += [(p, a + t0, b + t0) for p, a, b in palabras]
        t0 += d
        clips.append(mp4); audios.append(mp3)

    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    alista = tmp / "alista.txt"
    alista.write_text("".join(f"file '{a.resolve()}'\n" for a in audios))
    crear_ass(todas, tmp / "subs.ass")

    final = Path("salida") / f"{Path(ruta_guion).stem}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(lista),
        "-f", "concat", "-safe", "0", "-i", str(alista),
        "-vf", f"ass={tmp/'subs.ass'}", "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)], check=True)
    print(f"\nListo: {final} ({duracion(final):.1f} s)")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
