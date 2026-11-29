#!/usr/bin/env python3
"""Genera un guion nuevo con la API gratis de Gemini (Google AI Studio).

Necesita la variable GEMINI_API_KEY (gratis en https://aistudio.google.com/apikey).
Evita temas repetidos leyendo temas_usados.txt.
Uso: python generar_guion.py  -> imprime la ruta del JSON creado
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

MODELO = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
USADOS = Path("temas_usados.txt")

PROMPT = """Eres guionista de un canal de YouTube Shorts en ESPAÑOL de curiosidades
(historia, ingeniería, ciencia cotidiana, trucos ingeniosos, inventos, leyes raras).

Fórmula de título (4-8 palabras, crea misterio): "Por qué...", "Cómo...",
"El/La [cosa concreta y rara] que [efecto inesperado]".
Ejemplos del estilo: "Por qué las vías perfectas no funcionan", "El preso que cavó un túnel hacia un banco",
"Por qué los marineros llevaban aceite para tormentas".

Estructura (35-45 segundos, 6-8 escenas, cada escena 1 frase de 12-22 palabras):
1. Gancho: afirmación sorprendente en la primera frase.
2. Contexto del problema.
3. Escalada contada como historia.
4. Revelación del truco o la explicación.
5. Última frase que conecta con la primera (para que el Short se vea en bucle).
Datos reales y verificables. Español neutro latino. Nada de "hola" ni "suscríbete".

NO repitas estos temas: {usados}

Devuelve SOLO JSON válido con este formato:
{{"titulo": "...", "titulo_youtube": "el título + 1 emoji al final", "pregunta": "pregunta corta para el comentario que invite a responder, con emoji 👇", "descripcion": "1-2 frases + 4 hashtags incluido #shorts",
 "tags": ["..."],
 "escenas": [{{"texto": "frase narrada", "imagen": "descripción EN INGLÉS (25-45 palabras) de una imagen que muestre EXACTAMENTE lo que dice la frase: el objeto o lugar concreto, época, encuadre (close-up, wide shot, low angle), iluminación y ambiente. Sin personas ni personajes, sin texto", "emocion": "una de: normal, sorprendido, enojado, feliz, preocupado (la reacción del personaje)", "posicion": "una de: abajo_izq, abajo_der, asoma_izq, asoma_der, centro, grande_izq, grande_der (variar en cada escena; asoma = se asoma inclinado por el costado, grande = primer plano)", "video": "2-3 palabras EN INGLÉS para buscar un clip de stock real de la escena, ej: rain railway"}}]}}"""



def main():
    # En GitHub Actions viene de un secreto; en las sesiones de Claude la pone el proxy (valor ficticio aquí)
    clave = os.environ.get("GEMINI_API_KEY", "PROXY_INYECTA_LA_CLAVE")
    usados = USADOS.read_text(encoding="utf-8").strip().splitlines() if USADOS.exists() else []
    ideas = Path("temas_ideas.txt")
    tema, pendientes = "", []
    if ideas.exists():  # usar primero los temas de la lista (los virales que apuntaste)
        pendientes = [t for t in ideas.read_text(encoding="utf-8").splitlines() if t.strip()]
        tema = pendientes[0] if pendientes else ""
    texto_prompt = (PROMPT.format(usados="; ".join(usados[-200:]) or "ninguno")
                    + (f"\n\nTEMA OBLIGATORIO de este video: {tema}" if tema else ""))
    # Endpoint de Gemini compatible con OpenAI: la clave va como "Authorization: Bearer"
    cuerpo = {"model": MODELO, "temperature": 1.0,
              "response_format": {"type": "json_object"},
              "messages": [{"role": "user", "content": texto_prompt}]}
    texto, ultimo_error = None, None
    for intento in range(3):                       # varios modelos por si uno está saturado (503)
        for modelo in [MODELO, "gemini-flash-latest", "gemini-flash-lite-latest", "gemini-pro-latest"]:
            cuerpo["model"] = modelo
            req = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                data=json.dumps(cuerpo).encode(),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {clave}"})
            try:
                with urllib.request.urlopen(req, timeout=100) as r:
                    texto = json.load(r)["choices"][0]["message"]["content"]
                break
            except Exception as e:
                ultimo_error = e
                print(f"   {modelo}: {e}", file=sys.stderr)
        if texto:
            break
        time.sleep(60)
    if not texto:
        raise RuntimeError(f"Gemini no respondió: {ultimo_error}")
    g = json.loads(re.sub(r"^```(json)?|```$", "", texto.strip()))

    nombre = datetime.now().strftime("%Y%m%d_%H%M")
    ruta = Path("guiones") / f"{nombre}.json"
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
    if tema:  # solo se quita de la lista si el guion salió bien
        ideas.write_text("".join(t + "\n" for t in pendientes[1:]), encoding="utf-8")
    with USADOS.open("a", encoding="utf-8") as f:
        f.write(g["titulo"] + "\n")
    print(ruta)


if __name__ == "__main__":
    sys.exit(main())
