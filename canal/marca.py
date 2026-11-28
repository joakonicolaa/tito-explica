"""Genera logo (800x800) y banner (2560x1440) del canal."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, random
R = Path(__file__).resolve().parent.parent
PJ = R / "assets" / "personaje"
FONT = str(R / "assets" / "fuentes" / "Inter-ExtraBold.otf")
NOMBRE = "TITO EXPLICA"
LEMA = "Curiosidades que no sabías · en menos de 1 minuto"

def tito(emocion="sorprendido", abierta=True):
    b = Image.open(PJ / f"cuerpo_{emocion}.png").convert("RGBA")
    b.alpha_composite(Image.open(PJ / f"boca_{emocion}_{'abierta' if abierta else 'cerrada'}.png"))
    return b

def degradado(w, h, c1, c2):
    im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h; d.line([(0, y), (w, y)], fill=tuple(int(c1[i]*(1-t)+c2[i]*t) for i in range(3)))
    return im

def signos(im, n, tam, alpha, semilla=3):
    random.seed(semilla); capa = Image.new("RGBA", im.size); d = ImageDraw.Draw(capa)
    for _ in range(n):
        f = ImageFont.truetype(FONT, random.randint(*tam))
        d.text((random.randint(0, im.width), random.randint(0, im.height)), random.choice("?¿!"),
               font=f, fill=(255, 255, 255, alpha))
    capa = capa.rotate(12, resample=Image.BICUBIC)
    im.alpha_composite(capa)

def texto_borde(d, xy, txt, f, fill, borde=10, anchor="mm", sombra=True):
    if sombra:
        d.text((xy[0]+8, xy[1]+12), txt, font=f, fill=(0,0,0,140), anchor=anchor, stroke_width=borde, stroke_fill=(0,0,0,140))
    d.text(xy, txt, font=f, fill=fill, anchor=anchor, stroke_width=borde, stroke_fill="#151515")

def logo():
    S = 800
    im = degradado(S, S, (255, 196, 61), (255, 120, 40)).convert("RGBA")
    signos(im, 18, (60, 140), 55)
    # rayos
    rayos = Image.new("RGBA", (S, S)); d = ImageDraw.Draw(rayos)
    for k in range(16):
        a = k * math.pi / 8
        d.polygon([(S/2, S/2), (S/2+900*math.cos(a-0.09), S/2+900*math.sin(a-0.09)),
                   (S/2+900*math.cos(a+0.09), S/2+900*math.sin(a+0.09))], fill=(255, 255, 255, 40))
    im.alpha_composite(rayos)
    cara = tito("feliz", True).crop((70, 95, 530, 580))
    cara = cara.resize((410, int(410*cara.height/cara.width)), Image.LANCZOS)
    im.alpha_composite(cara, ((S-cara.width)//2, 105))
    # cinta con nombre
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((170, 560, 630, 650), 30, fill="#24345E", outline="#151515", width=10)
    texto_borde(d, (S/2, 604), "TITO EXPLICA", ImageFont.truetype(FONT, 56), "#FFD23F", borde=6, sombra=False)
    # máscara circular (YouTube recorta en círculo)
    m = Image.new("L", (S, S), 0); ImageDraw.Draw(m).ellipse((0, 0, S, S), fill=255)
    out = Image.new("RGBA", (S, S)); out.paste(im, (0, 0), m)
    out.save(R / "canal" / "logo.png")
    im.convert("RGB").save(R / "canal" / "logo_cuadrado.png")

def banner():
    W, H = 2560, 1440
    im = degradado(W, H, (36, 52, 94), (16, 22, 48)).convert("RGBA")
    signos(im, 70, (80, 220), 28)
    d = ImageDraw.Draw(im)
    # franja central (zona segura 1546x423)
    d.polygon([(0, 560), (W, 470), (W, 960), (0, 1050)], fill=(255, 150, 45, 255))
    d.polygon([(0, 590), (W, 500), (W, 930), (0, 1020)], fill=(255, 196, 61, 255))
    texto_borde(d, (1410, 640), NOMBRE, ImageFont.truetype(FONT, 140), "#FFFFFF", borde=14)
    texto_borde(d, (1410, 770), LEMA, ImageFont.truetype(FONT, 38), "#24345E", borde=0, sombra=False)
    # Tito asomándose
    # Tito (cabeza y torso) dentro de la zona segura del móvil (x 507-2053, y 508-931)
    t = tito("sorprendido", True).crop((40, 80, 560, 830))
    t = t.resize((int(t.width * 410 / t.height), 410), Image.LANCZOS)
    im.alpha_composite(t, (560, 515))
    # sello "video nuevo cada día"
    d.rounded_rectangle((1170, 828, 1650, 897), 34, fill="#D93A3A", outline="#151515", width=6)
    d.text((1410, 862), "NUEVO VIDEO CADA DÍA", font=ImageFont.truetype(FONT, 32), fill="white", anchor="mm")
    im.convert("RGB").save(R / "canal" / "banner.png")
    # vista previa con zona segura marcada
    p = im.copy(); ImageDraw.Draw(p).rectangle(((W-1546)//2, (H-423)//2, (W+1546)//2, (H+423)//2), outline="red", width=6)
    p.convert("RGB").resize((1280, 720)).save(R / "canal" / "banner_zona_segura.png")

logo(); banner(); print("ok")
