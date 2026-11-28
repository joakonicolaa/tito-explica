#!/usr/bin/env python3
"""Dibuja el personaje del canal ("Tito") como capas PNG transparentes.

Capas por emoción (assets/personaje/):
  cuerpo_<emocion>.png   cuerpo + cabeza + ojos + cejas
  boca_<emocion>_cerrada.png / boca_<emocion>_abierta.png
  parpado.png            ojos cerrados (para parpadear)
Todas tienen el mismo tamaño y se superponen en la misma posición.

Uso: python personaje.py
"""
from pathlib import Path
import cairosvg

W, H = 600, 1100
OUT = Path(__file__).resolve().parent / "assets" / "personaje"
NEGRO = "#151515"
TRAZO = 13

# ---- colores (cámbialos para otro "toque") ----
GORRO = "#E8562A"       # gorro de aviador naranja
GORRO_SOMBRA = "#B83F1C"
GAFAS = "#7FD3F7"
TRAJE = "#24345E"        # traje azul marino
TRAJE_SOMBRA = "#1A2647"
CORBATA = "#D93A3A"      # corbata roja

CX, CY, R = 300, 360, 205   # cabeza

OJOS = {  # (dx, rx, ry, pupila_dx, pupila_dy, pupila_r)
    "normal":     (78, 44, 52, 4, 6, 20),
    "sorprendido": (80, 52, 64, 0, 0, 14),
    "enojado":    (78, 44, 40, 0, 10, 20),
    "feliz":      None,
    "preocupado": (78, 46, 54, -4, 8, 19),
}
CEJAS = {  # (izq y1,y2  der y1,y2) relativas a CY
    "normal":     (-95, -100, -100, -95),
    "sorprendido": (-140, -150, -150, -140),
    "enojado":    (-110, -70, -70, -110),
    "feliz":      (-105, -112, -112, -105),
    "preocupado": (-85, -120, -120, -85),
}


def svg(contenido):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}">{contenido}</svg>')


def cuerpo(emocion):
    s = []
    # piernas y brazos (palitos)
    s.append(f'<g stroke="{NEGRO}" stroke-width="{TRAZO+3}" stroke-linecap="round" fill="none">'
             f'<path d="M270 790 L235 1010"/><path d="M330 790 L365 1010"/>')
    if emocion == "feliz":
        s.append('<path d="M232 640 L150 560 L120 470"/><path d="M368 640 L450 560 L480 470"/>')
    elif emocion == "enojado":
        s.append('<path d="M232 640 L160 700 L215 745"/><path d="M368 640 L440 700 L385 745"/>')
    elif emocion == "sorprendido":
        s.append('<path d="M232 640 L140 600 L110 520"/><path d="M368 640 L455 700 L470 790"/>')
    else:
        s.append('<path d="M232 640 L170 740 L150 830"/><path d="M368 640 L430 740 L450 830"/>')
    s.append('</g>')
    # zapatos
    s.append(f'<g fill="{NEGRO}"><ellipse cx="220" cy="1020" rx="48" ry="22"/>'
             f'<ellipse cx="380" cy="1020" rx="48" ry="22"/></g>')
    # traje: saco, camisa blanca, corbata y pañuelo
    s.append(f'<path d="M222 590 Q300 562 378 590 L396 812 Q300 836 204 812 Z" fill="{TRAJE}" '
             f'stroke="{NEGRO}" stroke-width="{TRAZO}" stroke-linejoin="round"/>')
    s.append(f'<path d="M262 578 L300 690 L338 578 Z" fill="#FFFFFF" stroke="{NEGRO}" stroke-width="8" stroke-linejoin="round"/>')
    s.append(f'<path d="M290 596 L310 596 L318 612 L308 680 L300 694 L292 680 L282 612 Z" fill="{CORBATA}" '
             f'stroke="{NEGRO}" stroke-width="6" stroke-linejoin="round"/>')
    s.append(f'<path d="M258 582 L300 700 L262 650 L240 600 Z" fill="{TRAJE_SOMBRA}" stroke="{NEGRO}" stroke-width="7" stroke-linejoin="round"/>'
             f'<path d="M342 582 L300 700 L338 650 L360 600 Z" fill="{TRAJE_SOMBRA}" stroke="{NEGRO}" stroke-width="7" stroke-linejoin="round"/>')
    s.append(f'<path d="M300 700 L300 820" stroke="{NEGRO}" stroke-width="6"/>'
             f'<circle cx="314" cy="735" r="7" fill="#E8C35A"/><circle cx="314" cy="780" r="7" fill="#E8C35A"/>'
             f'<path d="M332 668 L366 668 L362 690 L336 690 Z" fill="{CORBATA}" stroke="{NEGRO}" stroke-width="5"/>')
    # cabeza
    s.append(f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="#FFFFFF" stroke="{NEGRO}" stroke-width="{TRAZO}"/>')
    # gorro de aviador con gafas
    s.append(f'<path d="M{CX-R+8} {CY-40} Q{CX-R+10} {CY-R-40} {CX} {CY-R-38} '
             f'Q{CX+R-10} {CY-R-40} {CX+R-8} {CY-40} Q{CX} {CY-120} {CX-R+8} {CY-40} Z" '
             f'fill="{GORRO}" stroke="{NEGRO}" stroke-width="{TRAZO}" stroke-linejoin="round"/>')
    s.append(f'<path d="M{CX-R+12} {CY-45} L{CX-R-10} {CY+90} Q{CX-R+20} {CY+110} {CX-R+40} {CY+40}" '
             f'fill="{GORRO_SOMBRA}" stroke="{NEGRO}" stroke-width="{TRAZO-2}" stroke-linejoin="round"/>'
             f'<path d="M{CX+R-12} {CY-45} L{CX+R+10} {CY+90} Q{CX+R-20} {CY+110} {CX+R-40} {CY+40}" '
             f'fill="{GORRO_SOMBRA}" stroke="{NEGRO}" stroke-width="{TRAZO-2}" stroke-linejoin="round"/>')
    s.append(f'<path d="M{CX-170} {CY-150} Q{CX} {CY-200} {CX+170} {CY-150}" stroke="{NEGRO}" '
             f'stroke-width="18" fill="none"/>')
    for gx in (CX - 70, CX + 70):
        s.append(f'<circle cx="{gx}" cy="{CY-175}" r="44" fill="{GAFAS}" stroke="{NEGRO}" '
                 f'stroke-width="{TRAZO}"/><path d="M{gx-20} {CY-190} Q{gx-5} {CY-200} {gx+12} {CY-192}" '
                 f'stroke="#FFFFFF" stroke-width="8" fill="none" stroke-linecap="round"/>')
    # ojos
    o = OJOS[emocion]
    if o is None:  # feliz: ojos cerrados en arco
        for sx in (-1, 1):
            ex = CX + sx * 78
            s.append(f'<path d="M{ex-38} {CY+5} Q{ex} {CY-45} {ex+38} {CY+5}" stroke="{NEGRO}" '
                     f'stroke-width="{TRAZO+2}" fill="none" stroke-linecap="round"/>')
    else:
        dx, rx, ry, pdx, pdy, pr = o
        for sx in (-1, 1):
            ex = CX + sx * dx
            s.append(f'<ellipse cx="{ex}" cy="{CY}" rx="{rx}" ry="{ry}" fill="#FFFFFF" '
                     f'stroke="{NEGRO}" stroke-width="{TRAZO-3}"/>'
                     f'<circle cx="{ex+pdx}" cy="{CY+pdy}" r="{pr}" fill="{NEGRO}"/>'
                     f'<circle cx="{ex+pdx+7}" cy="{CY+pdy-8}" r="{max(5, pr//3)}" fill="#FFFFFF"/>')
        if emocion == "enojado":  # párpado superior tenso
            for sx in (-1, 1):
                ex = CX + sx * dx
                s.append(f'<path d="M{ex-rx-4} {CY-ry+6} L{ex+rx+4} {CY-ry+6} L{ex+rx+4} {CY-ry-10} '
                         f'L{ex-rx-4} {CY-ry-10} Z" fill="#FFFFFF"/>')
    # cejas
    a1, a2, b1, b2 = CEJAS[emocion]
    s.append(f'<g stroke="{NEGRO}" stroke-width="15" stroke-linecap="round">'
             f'<path d="M{CX-125} {CY+a1} L{CX-35} {CY+a2}"/><path d="M{CX+35} {CY+b1} L{CX+125} {CY+b2}"/></g>')
    # mejillas
    if emocion in ("feliz", "normal"):
        s.append(f'<g fill="#FF8FA3" opacity="0.55"><ellipse cx="{CX-140}" cy="{CY+70}" rx="28" ry="16"/>'
                 f'<ellipse cx="{CX+140}" cy="{CY+70}" rx="28" ry="16"/></g>')
    return svg("".join(s))


def boca(emocion, abierta):
    y = CY + 110
    if abierta:
        if emocion == "enojado":
            d = f'<path d="M{CX-55} {y-5} L{CX+55} {y-5} L{CX+45} {y+35} L{CX-45} {y+35} Z" fill="{NEGRO}"/>' \
                f'<path d="M{CX-50} {y} L{CX+50} {y} L{CX+48} {y+10} L{CX-48} {y+10} Z" fill="#FFFFFF"/>'
        elif emocion == "sorprendido":
            d = f'<ellipse cx="{CX}" cy="{y+15}" rx="32" ry="42" fill="{NEGRO}"/>' \
                f'<ellipse cx="{CX}" cy="{y+38}" rx="18" ry="12" fill="#FF6B6B"/>'
        else:
            d = f'<path d="M{CX-58} {y-8} Q{CX} {y-2} {CX+58} {y-8} Q{CX+40} {y+62} {CX} {y+62} ' \
                f'Q{CX-40} {y+62} {CX-58} {y-8} Z" fill="{NEGRO}"/>' \
                f'<ellipse cx="{CX}" cy="{y+44}" rx="26" ry="13" fill="#FF6B6B"/>'
    else:
        if emocion == "enojado":
            d = f'<path d="M{CX-45} {y+15} Q{CX} {y-12} {CX+45} {y+15}" stroke="{NEGRO}" stroke-width="13" fill="none" stroke-linecap="round"/>'
        elif emocion == "sorprendido":
            d = f'<ellipse cx="{CX}" cy="{y+10}" rx="16" ry="20" fill="{NEGRO}"/>'
        elif emocion == "preocupado":
            d = f'<path d="M{CX-45} {y+10} Q{CX-20} {y-5} {CX} {y+10} Q{CX+20} {y+25} {CX+45} {y+8}" stroke="{NEGRO}" stroke-width="12" fill="none" stroke-linecap="round"/>'
        else:
            d = f'<path d="M{CX-50} {y} Q{CX} {y+40} {CX+50} {y}" stroke="{NEGRO}" stroke-width="13" fill="none" stroke-linecap="round"/>'
    return svg(d)


def parpado():
    s = []
    for sx in (-1, 1):
        ex = CX + sx * 78
        s.append(f'<ellipse cx="{ex}" cy="{CY}" rx="56" ry="68" fill="#FFFFFF"/>'
                 f'<path d="M{ex-40} {CY+5} Q{ex} {CY+25} {ex+40} {CY+5}" stroke="{NEGRO}" '
                 f'stroke-width="{TRAZO+1}" fill="none" stroke-linecap="round"/>')
    return svg("".join(s))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for e in OJOS:
        cairosvg.svg2png(bytestring=cuerpo(e).encode(), write_to=str(OUT / f"cuerpo_{e}.png"))
        cairosvg.svg2png(bytestring=boca(e, False).encode(), write_to=str(OUT / f"boca_{e}_cerrada.png"))
        cairosvg.svg2png(bytestring=boca(e, True).encode(), write_to=str(OUT / f"boca_{e}_abierta.png"))
    cairosvg.svg2png(bytestring=parpado().encode(), write_to=str(OUT / "parpado.png"))
    print("Personaje generado en", OUT)


if __name__ == "__main__":
    main()
