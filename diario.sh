#!/usr/bin/env bash
# Proceso diario completo: guion nuevo -> video -> carpeta listos/ con los datos para YouTube.
# Uso: bash diario.sh            (genera un guion nuevo con Gemini)
#      bash diario.sh guiones/X.json   (usa un guion ya hecho)
set -euo pipefail
cd "$(dirname "$0")"

pendiente=""
for f in $(ls -r guiones/20*.json 2>/dev/null); do   # guion ya escrito que aún no tiene video
  [ -f "listos/$(basename "$f" .json).mp4" ] || { pendiente="$f"; break; }
done
if [ $# -ge 1 ]; then
  guion="$1"
elif [ -n "$pendiente" ]; then
  guion="$pendiente"
else
  guion=$(GEMINI_API_KEY="${GEMINI_API_KEY:-proxy-injected}" python3 generar_guion.py)
fi
echo "Guion: $guion"

python3 crear_short.py "$guion"
base=$(basename "$guion" .json)

mkdir -p listos
cp "salida/$base.mp4" "listos/$base.mp4"
python3 - "$guion" "listos/$base.txt" <<'EOF'
import json, sys
g = json.load(open(sys.argv[1], encoding="utf-8"))
txt = f"""TÍTULO:
{g.get('titulo_youtube') or g['titulo']}

DESCRIPCIÓN:
{g.get('descripcion', '')}

COMENTARIO PARA FIJAR:
{g.get('pregunta', '')}

ETIQUETAS:
{', '.join(g.get('tags', []))}
"""
open(sys.argv[2], "w", encoding="utf-8").write(txt)
print(txt)
EOF
echo "LISTO: listos/$base.mp4"
