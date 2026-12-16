"""Genera los logos de la web a partir de design/logos/original-transparente.png.

Uso: python design/generar_logos.py design/logos/original-transparente.png <carpeta_salida>
Luego se exportan a WebP en frontend/public/logos (ver historial de git del cambio de marca).
Las coordenadas EMBLEMA/NOMBRE/SUBTITULO corresponden al original de 2000x2000.
"""
import colorsys, sys
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
t = Image.open(src).convert("RGBA")
EMBLEMA = (538, 414, 1434, 1214)
NOMBRE = (240, 1257, 1748, 1427)
SUBTITULO = (265, 1436, 1719, 1516)  # incluye las tildes
TODO = (240, 414, 1748, 1516)
NAVY = (20, 26, 38, 255)

def oscurecer_grises(img, caja, rgb=(61, 69, 85)):
    """Pinta de gris oscuro los píxeles grises (no azules ni rojos) dentro de la caja."""
    img = img.copy(); px = img.load()
    for y in range(caja[1], caja[3]):
        for x in range(caja[0], caja[2]):
            r, g, b, a = px[x, y]
            if a == 0: continue
            _, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
            if s < 0.25:  # gris / plateado
                f = 1 - l  # conserva algo del relieve
                px[x, y] = (int(rgb[0] + 60*f*0), int(rgb[1]), int(rgb[2]), a)
    return img

def ajustar(img, alto=None, ancho=None):
    img = img.copy()
    if alto: img = img.resize((round(img.width * alto / img.height), alto), Image.LANCZOS)
    if ancho: img = img.resize((ancho, round(img.height * ancho / img.width)), Image.LANCZOS)
    return img

claro = oscurecer_grises(t, SUBTITULO)
versiones = {"tema-oscuro": t, "tema-claro": claro}

for tema, base in versiones.items():
    # Completo (vertical): inicio y cotización
    completo = base.crop((TODO[0]-20, TODO[1]-20, TODO[2]+20, TODO[3]+20))
    ajustar(completo, ancho=1000).save(f"{out}/logo-completo-{tema}.png", optimize=True)
    # Horizontal: emblema + nombre, para navbar, menú y footer
    alto = 120
    emb = ajustar(base.crop(EMBLEMA), alto=alto)
    nom = ajustar(base.crop(NOMBRE), alto=round(alto * 0.34))
    gap = round(alto * 0.12)
    h = Image.new("RGBA", (emb.width + gap + nom.width, alto), (0, 0, 0, 0))
    h.alpha_composite(emb, (0, 0)); h.alpha_composite(nom, (emb.width + gap, (alto - nom.height) // 2 + 2))
    h.save(f"{out}/logo-horizontal-{tema}.png", optimize=True)

# Vista previa para compartir el enlace (WhatsApp, Facebook): 1200x630 en azul marino
og = Image.new("RGBA", (1200, 630), NAVY)
c = ajustar(t.crop(TODO), alto=520)
og.alpha_composite(c, ((1200 - c.width)//2, (630 - c.height)//2))
og.convert("RGB").save(f"{out}/og-image.png", optimize=True)

# Iconos: emblema sobre azul marino
emb = t.crop(EMBLEMA)
def icono(lado, margen):
    fondo = Image.new("RGBA", (lado, lado), NAVY)
    e = emb.copy(); e.thumbnail((lado - 2*margen, lado - 2*margen), Image.LANCZOS)
    fondo.alpha_composite(e, ((lado - e.width)//2, (lado - e.height)//2))
    return fondo
icono(180, 18).convert("RGB").save(f"{out}/apple-touch-icon.png", optimize=True)
icono(512, 40).save(f"{out}/icon-512.png", optimize=True)
icono(256, 16).save(f"{out}/favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
print("logos generados")
