"""Lámina de 2560×1440: A, lo que hay; B, mejor dibujado al tamaño de hoy; C, mejor dibujado a 1,5."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import gente, lugar
from pieza import noise
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
IMG = os.path.join(ROOT, "assets", "img")
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
MILL = ((0.56, 0.53, 0.66), [(222, 36, 175, 0.95, (1.0, 0.66, 0.36)), (179, 130, 125, 0.80, (1.0, 0.66, 0.36)), (110, 60, 130, 0.35, (0.55, 0.68, 0.95))])
DUSK = ((0.74, 0.73, 0.82), [(154, 122, 74, 0.55, (1.0, 0.62, 0.30)), (241, 122, 82, 0.60, (1.0, 0.64, 0.32)), (150, 184, 46, 0.62, (1.0, 0.66, 0.30)), (218, 180, 44, 0.45, (1.0, 0.66, 0.34))])


def light_maps(shape, S, mood):
    """La misma luz por bandas que usa el juego (luz.gdshader): por cuánto multiplica cada punto y cuánto le suma."""
    ambient, lamps = mood
    h, w = shape
    y, x = np.mgrid[0:h, 0:w]
    d = 0.5 + (BAYER[y % 4, x % 4] - 0.5) * 0.45
    total = np.zeros((h, w, 3))
    for lx, ly, radius, power, tint in lamps:
        a = np.clip(1 - np.hypot(x / S - lx, (y / S - ly) * 1.25) / radius, 0, 1)
        total += (np.floor(a * a * 9 + d) / 9 * power)[:, :, None] * np.array(tint)
    total *= np.minimum(1, 0.95 / np.maximum(0.001, total.max(2)))[:, :, None]
    return np.array(ambient) + total, total * 255 * 0.02


def light(rgb, glow, S, mood):
    gain, add = light_maps(rgb.shape[:2], S, mood)
    out = rgb * gain + add
    out[glow] = rgb[glow]
    return np.clip(out, 0, 255).astype(np.uint8)


SIZE = 0.92  # el cuerpo del humano queda en 40 píxeles en B y 60 en C


def stand(rgb, glow, S, figure, x, y, ring=None):
    """Pone un personaje con su sombra; (x, y) es donde pisa, en unidades."""
    a = figure.image()
    cx, cy = round(x * S), round(y * S)
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    s = ((xx - cx - 1.5 * S) / (11 * S)) ** 2 + ((yy - cy) / (3.4 * S)) ** 2 <= 1
    rgb[s] = rgb[s] * 0.55
    if ring:  # el aro del combate
        q = ((xx - cx) / (15 * S)) ** 2 + ((yy - cy) / (6 * S)) ** 2
        hit = (q <= 1) & (((xx - cx) / (13.4 * S)) ** 2 + ((yy - cy) / (4.8 * S)) ** 2 > 1)
        rgb[hit] = ring; glow[hit] = True
    x0, y0 = cx + round(figure.left * figure.S), cy + round(figure.top * figure.S)
    m = a[:, :, 3] > 0
    rgb[y0:y0 + a.shape[0], x0:x0 + a.shape[1]][m] = a[m, :3]; glow[y0:y0 + a.shape[0], x0:x0 + a.shape[1]][m] = False


def scene(S, rings=False):
    out = []
    for make, mood, people in ((lugar.mill, MILL, ((gente.human, 112, 182), (gente.boss, 236, 192))), (lugar.house, DUSK, ((gente.human, 150, 218),))):
        p = make(S)
        rgb, glow = p.image(False)[:, :, :3].astype(float), p.glow.copy()
        if rings and make is lugar.mill:  # casillas a las que puede ir el héroe
            for cx, cy in ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1), (0, -1), (1, -1), (-1, 0), (-1, 1)):
                x0, y0, x1, y1 = (round(v * S) for v in (96 + cx * 32, 170 + cy * 24, 128 + cx * 32, 194 + cy * 24))
                rgb[y0:y1, x0:x1] = rgb[y0:y1, x0:x1] * 0.72 + np.array((120, 130, 190)) * 0.28
                rgb[y0, x0:x1] = rgb[y0:y1, x0] = (150, 158, 205)
        for k, (f, x, y) in enumerate(people):
            stand(rgb, glow, S, f(S * SIZE), x, y, ((240, 197, 92), (208, 78, 62))[k] if rings else None)
        out.append(Image.fromarray(light(rgb, glow, S, mood)).resize((852, 720), 0))
    return out


def today():
    """El molino con las piezas del juego y la aldea tal como se ve ahora."""
    import json
    base = Image.open(os.path.join(IMG, "lugares", "molino.png")).convert("RGBA").crop((120, 5, 404, 245))
    def put(name, x, y, folder="lugares"):
        im = Image.open(os.path.join(IMG, folder, name + ".png")).convert("RGBA"); base.alpha_composite(im, (x, y))
    put("sacos", 30, 50); put("mesa_1", 158, 118)
    for name, x, y in (("humano", 112, 172), ("jefa", 226, 180)):
        book = json.load(open(os.path.join(IMG, "gente", name + ".json")))["frames"]["quieto"][0][0]
        im = Image.open(os.path.join(IMG, "gente", name + ".png")).convert("RGBA").crop((book[0], book[1], book[0] + book[2], book[1] + book[3]))
        dark = Image.new("RGBA", base.size); ImageDraw.Draw(dark).ellipse((x - 10, y - 3, x + 12, y + 3), fill=(10, 6, 12, 115)); base.alpha_composite(dark)
        base.alpha_composite(im, (x + book[4], y + book[5]))
    rgb = np.array(base)[:, :, :3].astype(float)
    a = Image.fromarray(light(rgb, np.zeros(rgb.shape[:2], bool), 1, MILL)).resize((852, 720), 0)
    b = Image.open("C:/Users/Timonlia/AppData/Local/Temp/claude/s/576758248238/scratchpad/mesa3/resto/3_aldea.png").convert("RGB").crop((972, 32, 1824, 752))
    return [a, b]


if __name__ == "__main__":
    dest = sys.argv[1]
    os.makedirs(dest, exist_ok=True)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:
        a, b, c, e = pool.submit(today), pool.submit(scene, 1.0), pool.submit(scene, 1.5), pool.submit(scene, 1.5, True)
        cols = {"A": a.result(), "B": b.result(), "C": c.result()}
        e.result()[0].save(f"{dest}/C_casillas.png")
    sheet = Image.new("RGB", (2560, 1440), (12, 9, 14))
    font = ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", "georgiab.ttf"), 34)
    small = ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", "georgiab.ttf"), 24)
    pen = ImageDraw.Draw(sheet)
    for k, (name, (top, low)) in enumerate(cols.items()):
        x = k * 854
        sheet.paste(top, (x, 0)); sheet.paste(low, (x, 720))
        for y, label in ((0, {"A": "A · Hoy", "B": "B · Mejor dibujado, mismo tamaño", "C": "C · Mejor dibujado y más fino"}[name]), (720, "A · Hoy (aldea provisional)" if name == "A" else "")):
            if label:
                wide = pen.textlength(label, font=small)
                pen.rectangle((x + 10, y + 10, x + wide + 34, y + 52), fill=(12, 9, 14)); pen.text((x + 22, y + 31), label, fill=(239, 230, 210), font=small, anchor="lm")
        top.save(f"{dest}/{name}_molino.png"); low.save(f"{dest}/{name}_casa.png")
    sheet.save(f"{dest}/lamina.png")
    # las caras de cerca, para ver qué gana cada paso
    close = Image.new("RGB", (1500, 620), (58, 50, 48))
    book = __import__("json").load(open(os.path.join(IMG, "gente", "humano.json")))["frames"]["quieto"][0][0]
    old = Image.open(os.path.join(IMG, "gente", "humano.png")).convert("RGBA").crop((book[0], book[1], book[0] + book[2], book[1] + book[3]))
    for k, (name, im, zoom) in enumerate((("A", old, 12), ("B", Image.fromarray(gente.human(SIZE).image()), 12), ("C", Image.fromarray(gente.human(1.5 * SIZE).image()), 8))):
        im = im.crop(im.getbbox()); im = im.resize((im.width * zoom, im.height * zoom), 0)
        close.paste(im, (k * 500 + 250 - im.width // 2, 600 - im.height), im)
        ImageDraw.Draw(close).text((k * 500 + 30, 20), name, fill=(239, 230, 210), font=font)
    close.save(f"{dest}/de_cerca.png")
