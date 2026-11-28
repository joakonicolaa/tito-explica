#!/usr/bin/env python3
"""Sube un Short a YouTube, lo programa y deja un comentario con una pregunta.

Variables necesarias (ver README): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Opcionales:
  YT_HORA      hora de publicación en Argentina, "19:00" por defecto.
               Si el video se sube después de esa hora, se programa para el día siguiente.
  YT_PRIVACY   "programado" (por defecto) | public | unlisted | private

Ojo: mientras tu proyecto de Google Cloud no pase la auditoría gratuita de YouTube,
los videos subidos por API quedan bloqueados en privado (no se pueden programar).

Uso: python subir_youtube.py guiones/X.json salida/X.mp4
"""
import json, os, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# force-ssl permite además publicar el comentario con la pregunta
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]
ARG = timezone(timedelta(hours=-3))


def hora_publicacion():
    h, m = map(int, os.environ.get("YT_HORA", "19:00").split(":"))
    ahora = datetime.now(ARG)
    cuando = ahora.replace(hour=h, minute=m, second=0, microsecond=0)
    if cuando < ahora + timedelta(minutes=20):
        cuando += timedelta(days=1)
    return cuando.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def subir(ruta_guion, ruta_video):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    g = json.loads(Path(ruta_guion).read_text(encoding="utf-8"))
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                       client_id=os.environ["YT_CLIENT_ID"],
                       client_secret=os.environ["YT_CLIENT_SECRET"],
                       token_uri="https://oauth2.googleapis.com/token", scopes=SCOPES)
    yt = build("youtube", "v3", credentials=cred)

    modo = os.environ.get("YT_PRIVACY", "programado")
    status = {"selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    if modo == "programado":
        status.update(privacyStatus="private", publishAt=hora_publicacion())
    else:
        status["privacyStatus"] = modo

    titulo = g.get("titulo_youtube") or g["titulo"]
    body = {"snippet": {"title": titulo[:100], "description": g.get("descripcion", ""),
                        "tags": g.get("tags", []), "categoryId": "27",
                        "defaultLanguage": "es", "defaultAudioLanguage": "es"},
            "status": status}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(ruta_video, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    print(f"Subido: https://youtube.com/shorts/{vid}  ({status.get('publishAt', modo)})")

    pregunta = g.get("pregunta")
    if pregunta:
        try:
            yt.commentThreads().insert(part="snippet", body={"snippet": {
                "videoId": vid, "topLevelComment": {"snippet": {"textOriginal": pregunta}}}}).execute()
            print("Comentario publicado:", pregunta)
        except Exception as e:  # en videos aún privados YouTube puede rechazarlo
            print("No se pudo comentar todavía:", e)
            Path("comentarios_pendientes.txt").open("a", encoding="utf-8").write(f"{vid}\t{pregunta}\n")


def comentar_pendientes():
    """Publica los comentarios que fallaron porque el video aún no era público."""
    p = Path("comentarios_pendientes.txt")
    if not p.exists():
        return
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                       client_id=os.environ["YT_CLIENT_ID"],
                       client_secret=os.environ["YT_CLIENT_SECRET"],
                       token_uri="https://oauth2.googleapis.com/token", scopes=SCOPES)
    yt = build("youtube", "v3", credentials=cred)
    quedan = []
    for linea in p.read_text(encoding="utf-8").splitlines():
        vid, pregunta = linea.split("\t", 1)
        try:
            yt.commentThreads().insert(part="snippet", body={"snippet": {
                "videoId": vid, "topLevelComment": {"snippet": {"textOriginal": pregunta}}}}).execute()
            print("Comentario publicado en", vid)
        except Exception:
            quedan.append(linea)
    p.write_text("".join(l + "\n" for l in quedan), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["--pendientes"]:
        comentar_pendientes()
    else:
        subir(sys.argv[1], sys.argv[2])
