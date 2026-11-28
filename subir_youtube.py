#!/usr/bin/env python3
"""Sube un Short a YouTube con la YouTube Data API (gratis, ~6 subidas/día).

Variables necesarias (ver README): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Opcional: YT_PRIVACY = private | unlisted | public (por defecto private).
Ojo: mientras tu proyecto de Google Cloud no pase la auditoría gratuita,
YouTube deja los videos subidos por API en privado aunque pidas "public".

Uso: python subir_youtube.py guiones/X.json salida/X.mp4
     python subir_youtube.py --autorizar   (una sola vez, en tu PC, para sacar el refresh token)
"""
import json, os, sys
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def autorizar():
    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
    cred = flow.run_local_server(port=0)
    print("\nGuarda esto como secreto YT_REFRESH_TOKEN en GitHub:\n", cred.refresh_token)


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
    titulo = g["titulo"][:95]
    body = {"snippet": {"title": titulo, "description": g.get("descripcion", ""),
                        "tags": g.get("tags", []), "categoryId": "27", "defaultLanguage": "es"},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "private"),
                       "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(ruta_video, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    print("Subido: https://youtube.com/shorts/" + resp["id"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--autorizar"]:
        autorizar()
    else:
        subir(sys.argv[1], sys.argv[2])
