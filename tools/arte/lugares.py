"""Interiores por piezas: suelo y muros a la medida de su mapa, y muebles sueltos. Uso: python lugares.py

La casilla (0, 0) del mapa empieza en (0, TALL) de la imagen: el muro del fondo sube TALL píxeles por encima.
"""
import math
import numpy as np
from generar import BAYER, Canvas, INK, STONE, WOOD, EARTH, PLASTER, LEAF, GRASS, APRON, RED, FIRE, RUNE, beam, masonry, noise, pick, plaster, ramp

CW, CH, TALL = 32, 24, 40
IRON = ramp("23252f 454b58 737b86 b4bbbd")
FLOUR = ramp("6d6463 8f8677 b3a88f d3c8b0")
ROOT = ramp("15141c 292430 43393f 645957")  # raíces muertas: frías y apagadas
SACK = ramp("3a3029 5f4f3e 87735a ab9676")


def planks(c, x0, y0, x1, y1, seed, tone=0.40):
    grain, zone = noise(c.w, c.h, 5, seed), noise(c.w, c.h, 40, seed + 1)
    for y in range(y0, y1):
        row = (y - y0) // 8
        for x in range(x0, x1):
            joint = (x + row * 37) % 58
            v = tone + (zone[y, x] - 0.5) * 0.5 + (grain[(row * 13 + seed) % c.h, x] - 0.5) * 0.5 + (row * 7 % 5 - 2) * 0.035
            c.px(x, y, WOOD[0] if (y - y0) % 8 == 7 or joint == 0 else pick(WOOD, v, x, y, 0.12))
            if joint in (2, 56) and (y - y0) % 8 in (2, 5):
                c.px(x, y, WOOD[0])


def soil(c, x0, y0, x1, y1, seed, colors=EARTH, tone=0.34):
    big, fine = noise(c.w, c.h, 34, seed), noise(c.w, c.h, 6, seed + 1)
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.px(x, y, pick(colors, tone + (big[y, x] - 0.5) * 0.45 + (fine[y, x] - 0.5) * 0.28, x, y, 0.15))


def vanish(c, tall=18):
    """La parte alta se pierde en la oscuridad del techo."""
    for y in range(tall):
        for x in range(c.w):
            if BAYER[y % 4, x % 4] > (y + 1) / tall:
                c.a[y, x] = 0


def blend(c, x, y, color, amount):
    """Mancha que deja ver lo que hay debajo."""
    c.px(x, y, tuple(int(a * (1 - amount) + b * amount) for a, b in zip(c.a[y, x, :3], color)))


def caps(c, cols, rows, gaps, tones, wide=9):
    """Cantos de los muros vistos desde arriba, con los huecos de las puertas. gaps: casillas (x, y) del borde."""
    w, h = cols * CW, TALL + rows * CH
    left, right, top, front = CW - wide, w - CW, TALL + CH, TALL + (rows - 1) * CH
    c.a[:, :left] = 0; c.a[:, right + wide:] = 0; c.a[front + wide:] = 0  # fuera se ven los alrededores (alrededores.py)
    for x in (left, right):
        c.rect(x, 0, wide, front + wide, tones[1]); c.rect(x, 0, 2, front + wide, tones[2]); c.rect(x + wide - 1, 0, 1, front + wide, tones[0])
    c.rect(left, front, right - left + wide, wide, tones[1]); c.rect(left, front, right - left + wide, 2, tones[3]); c.rect(left, front + wide - 1, right - left + wide, 1, tones[0])
    c.rect(left, 0, right - left + wide, 5, tones[1]); c.rect(left, 0, right - left + wide, 1, tones[2]); c.rect(left, 5, right - left + wide, 1, INK)
    return left, right, top, front


def earth_rim(c, cols, rows, colors):
    """El borde de una cámara excavada: tierra desmoronada, sin una sola línea recta."""
    w, h = c.w, c.h
    n, fine = noise(w, h, 9, 88), noise(w, h, 4, 89)
    front = TALL + (rows - 1) * CH
    for y in range(h):
        for x in range(w):
            d = math.hypot(max(CW - x, x - (w - CW) + 1, 0), max(5 - y, y - front + 1, 0))
            if d > 5 + n[y, x] * 11:
                c.a[y, x] = 0
            elif d > 0:
                shade = max(0, 1 - abs(d - 1 - n[y, x] * 6) / 3) * (0.10 + fine[y, x] * 0.35)  # el labio, a trozos en sombra
                c.px(x, y, pick(colors, 0.42 + (fine[y, x] - 0.5) * 0.4 - shade, x, y, 0.25))


def spill_door(c, cell, cols, rows, wide=9):
    """El hueco de una puerta y la claridad que entra por él."""
    x, y = cell[0] * CW, TALL + cell[1] * CH
    if cell[0] == 0:
        for j in range(CH):
            for i in range(CW - wide, CW):  # el umbral, gastado
                c.px(x + i, y + j, pick(EARTH, 0.40 + (i - j % 3) / CW * 0.12, i, j, 0.4))
        c.rect(CW - wide, y - 2, wide, 2, WOOD[3]); c.rect(CW - wide, y + CH, wide, 3, WOOD[3]); c.rect(CW - wide, y + CH + 3, wide, 1, WOOD[0])
    elif cell[1] == rows - 1:
        for j in range(CH):
            for i in range(CW):
                c.px(x + i, y + j, pick(EARTH, 0.45 + j / CH * 0.3, i, j, 0.4))
        c.rect(x - 2, y, 2, wide, WOOD[3]); c.rect(x + CW, y, 2, wide, WOOD[3])


def cog(c, cx, cy, radius, teeth, flat=1.0):
    """Rueda dentada de madera."""
    for y in range(int(cy - radius - 5), int(cy + radius + 6)):
        for x in range(int(cx - radius - 5), int(cx + radius + 6)):
            dx, dy = x - cx, (y - cy) / flat
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            tooth = math.cos(a * teeth) > 0.1
            light = 0.62 - (dx + dy) / radius * 0.18
            if radius < r <= radius + 4 and tooth:
                c.px(x, y, WOOD[1] if r > radius + 3 else pick(WOOD, light, x, y))
            elif radius - 6 < r <= radius:
                c.px(x, y, WOOD[0] if r > radius - 1 or r < radius - 5 else pick(WOOD, light + 0.08, x, y, 0.2))
            elif r <= radius - 6:
                spoke = min(abs(dx * math.cos(q) + dy * math.sin(q)) for q in (0.3, 0.3 + math.pi / 3, 0.3 + 2 * math.pi / 3))
                if spoke < 2.2:
                    c.px(x, y, pick(WOOD, light - (0.2 if spoke > 1.2 else 0), x, y))
                elif spoke < 3.2:
                    c.px(x, y, INK)
    for y in range(-5, 6):
        for x in range(-5, 6):
            if x * x + y * y < 26:
                c.px(cx + x, cy + y, IRON[1] if x * x + y * y > 16 else IRON[3] if x + y < -2 else IRON[2])


# --- El molino -----------------------------------------------------------------

def mill():
    cols, rows = 14, 9
    w, h = cols * CW, TALL + rows * CH
    c, r = Canvas(w, h), np.random.default_rng(4)
    floor = TALL + CH
    planks(c, CW - 4, floor, w - CW + 4, h - CH, 21)
    # el surco que dejó la mula alrededor de la muela, y harina vieja por todas partes
    cx, cy, dust, fine = 7.5 * CW, TALL + 5 * CH, noise(w, h, 26, 31), noise(w, h, 4, 32)
    for y in range(floor, h - CH):
        for x in range(CW, w - CW):
            ring = abs(math.hypot((x - cx) / 66, (y - cy) / 50) - 1)
            white = dust[y, x] * 0.9 + fine[y, x] * 0.35 - 0.66 + max(0, 0.30 - math.hypot((x - cx) / 120, (y - cy) / 90) * 0.3)
            if ring < 0.12 + (fine[y, x] - 0.5) * 0.12:
                blend(c, x, y, EARTH[1 if fine[y, x] < 0.5 else 2], 0.55)
            elif white > 0.18 and fine[y, x] > 0.40:
                blend(c, x, y, FLOUR[2], 0.34 if white > 0.32 else 0.20)
    for y in range(floor, floor + 5):  # sombra al pie del muro
        for x in range(CW, w - CW):
            if (x + y) % 2 or y < floor + 3:
                c.px(x, y, WOOD[0])
    # muro del fondo: piedra abajo, tablas arriba
    for x in range(CW, w - CW):
        board, shade = (x - CW) // 11, noise_row(31, x)
        for y in range(5, 38):
            seam = (x - CW) % 11 == 10
            c.px(x, y, WOOD[0] if seam else pick(WOOD, 0.36 + (board * 7 % 5 - 2) * 0.045 + (shade - 0.5) * 0.3 - (0.2 if y < 11 else 0) + (0.06 if (y + board * 5) % 13 == 0 else 0), x, y, 0.15))
    masonry(c, CW, 36, w - 2 * CW, floor - 36, 44)
    c.rect(CW, 34, w - 2 * CW, 3, WOOD[2]); c.rect(CW, 34, w - 2 * CW, 1, WOOD[4]); c.rect(CW, 37, w - 2 * CW, 1, WOOD[0])
    for x in range(CW, w - CW, 96):
        beam(c, x, 5, 6, floor - 5)
        for k in range(9):  # escuadra
            c.rect(x + 6 + k, 5 + 9 - k, 2, 2, WOOD[2])
    # ventanas altas: una con tablas, otra rota
    for x, broken in ((78, False), (344, True)):
        c.rect(x, 12, 26, 18, WOOD[0]); c.rect(x - 1, 11, 28, 1, WOOD[4]); c.rect(x - 2, 30, 30, 2, WOOD[3]); c.rect(x + 1, 13, 24, 16, ramp("8b99a8")[0]); c.rect(x + 1, 13, 24, 6, ramp("a9b4bb")[0])
        c.rect(x + 12, 13, 2, 16, WOOD[1])
        if broken:
            c.rect(x + 1, 20, 24, 2, WOOD[1])
        else:
            for k, y in enumerate((14, 23)):
                for i in range(30):
                    j = y + (i // 9 if k else -i // 10)
                    c.px(x - 2 + i, j, WOOD[4]); c.px(x - 2 + i, j + 1, WOOD[3]); c.px(x - 2 + i, j + 2, WOOD[1])
    cog(c, 240, 25, 25, 18)  # el engranaje mayor, sujeto al muro
    # cuerda con gancho, estante con cedazos y manchas de humedad
    c.rect(152, 5, 1, 34, SACK[2]); c.rect(150, 39, 5, 1, IRON[3]); c.rect(150, 40, 1, 4, IRON[2]); c.rect(151, 44, 3, 1, IRON[2])
    c.rect(292, 26, 40, 3, WOOD[3]); c.rect(292, 29, 40, 1, WOOD[0])
    for x, tall in ((295, 7), (306, 5), (318, 9)):
        c.rect(x, 26 - tall, 9, tall, SACK[1]); c.rect(x, 26 - tall, 9, 2, SACK[3]); c.rect(x + 1, 27 - tall, 7, 1, INK); c.rect(x, 26 - tall, 1, tall, SACK[2])
    caps(c, cols, rows, [(0, 4)], WOOD)
    spill_door(c, (0, 4), cols, rows)
    c.save("molino")
    millstone(); post(); tables(); sacks()


def noise_row(seed, x, cache={}):
    if seed not in cache:
        cache[seed] = noise(700, 1, 5, seed)[0]
    return cache[seed][x]


def millstone():
    """La muela y su árbol: ocupa dos casillas de fondo."""
    c, n = Canvas(48, 92), noise(48, 92, 5, 3)
    for y in range(92):  # base de obra
        for x in range(48):
            d = math.hypot((x - 23.5) / 19, (y - 72) / 13)
            if d < 1 or (abs(x - 23.5) < 19 and 72 <= y < 80 and math.hypot((x - 23.5) / 19, (y - 80) / 10) < 1.0) or (abs(x - 23.5) <= 19 * math.sqrt(max(0, 1 - max(0, (y - 80) / 10) ** 2)) and 72 < y < 90):
                side = y - 72 > 13 * math.sqrt(max(0, 1 - ((x - 23.5) / 19) ** 2))
                c.px(x, y, pick(STONE, (0.30 if side else 0.5) - (x - 23.5) / 60 + (n[y, x] - 0.5) * 0.4, x, y, 0.1) if not (side and (y % 6 == 0 or (x + y // 6 * 5) % 9 == 0)) else STONE[0])
    for y in range(92):  # muela corredera, tumbada, con sus estrías
        for x in range(48):
            top, low = math.hypot((x - 23.5) / 16, (y - 60) / 10), math.hypot((x - 23.5) / 16, (y - 69) / 10)
            if top < 1:
                a = math.atan2((y - 60) / 10, (x - 23.5) / 16)
                groove = math.cos(a * 9 + top * 3) > 0.72 and top > 0.32
                c.px(x, y, STONE[1] if groove else pick(STONE, 0.68 - (x - 23.5) / 70 - (y - 60) / 60 + (n[y, x] - 0.5) * 0.35, x, y, 0.1))
            elif low < 1 or (abs(x - 23.5) < 16 and 60 < y < 69):
                c.px(x, y, pick(STONE, 0.36 - (x - 23.5) / 50 + (n[y, x] - 0.5) * 0.3, x, y, 0.1))
    for k in range(9):  # harina que rebosa
        x = 9 + k * 3.4
        c.rect(x, 71 + 5 * math.sqrt(max(0, 1 - ((x - 23.5) / 17) ** 2)), 3, 2, FLOUR[2 + k % 2])
    for y in range(0, 60):  # árbol
        c.rect(20, y, 7, 1, WOOD[2]); c.px(20, y, WOOD[4]); c.px(21, y, WOOD[3]); c.px(26, y, WOOD[0]); c.px(25, y, WOOD[1])
        if y % 11 == 4:
            c.px(23, y, WOOD[1]); c.px(23, y + 1, WOOD[1])
    c.rect(19, 50, 9, 3, IRON[1]); c.rect(19, 50, 9, 1, IRON[3]); c.rect(19, 12, 9, 3, IRON[1]); c.rect(19, 12, 9, 1, IRON[3])
    for x in range(26, 46):  # palanca donde enganchaban la mula
        y = 41 + (x - 26) * 0.35
        c.px(x, y, WOOD[4]); c.px(x, y + 1, WOOD[3]); c.px(x, y + 2, WOOD[1])
    c.outline(); vanish(c); c.save("muela")


def post():
    """Pilar de madera con farol, y otro sin él."""
    for name, lamp in (("pilar", True), ("pilar2", False)):
        c = Canvas(34, 74)
        for y in range(2, 70):
            for x in range(12, 22):
                c.px(x, y, pick(WOOD, 0.66 - (x - 12) * 0.055 + (noise_row(9, y * 3 + x // 3) - 0.5) * 0.25, x, y, 0.1))
        c.rect(9, 64, 16, 7, STONE[2]); c.rect(9, 64, 16, 1, STONE[4]); c.rect(9, 70, 16, 1, STONE[0])
        c.rect(9, 0, 16, 5, WOOD[2]); c.rect(9, 0, 16, 1, WOOD[4]); c.rect(9, 4, 16, 1, WOOD[0])
        for y in (18, 48):
            c.rect(11, y, 12, 2, IRON[1]); c.rect(11, y, 12, 1, IRON[2])
        if lamp:
            c.rect(22, 24, 6, 1, IRON[1]); c.rect(27, 25, 1, 2, IRON[2]); c.rect(24, 27, 7, 9, INK); c.rect(25, 28, 5, 7, FIRE[1]); c.rect(26, 29, 3, 6, FIRE[2]); c.rect(27, 31, 1, 3, FIRE[3]); c.rect(25, 26, 5, 1, IRON[2])
        else:
            for k in range(12):  # cuchilladas de los bandidos en la madera
                c.px(14 + k % 3, 30 + k, WOOD[0]); c.px(17 + k % 3, 32 + k // 2, WOOD[0])
        c.outline(); c.save(name)


def table_top(c, x, y, w, d, seed):
    n = noise(c.w, c.h, 4, seed)
    for j in range(d):
        for i in range(w):
            seam = j % 5 == 4
            c.px(x + i, y + j, WOOD[1] if seam else pick(WOOD, 0.62 - j * 0.012 + (n[y + j, x + i] - 0.5) * 0.35, i, j, 0.1))
    c.rect(x, y, w, 1, WOOD[4]); c.rect(x, y + d, w, 3, WOOD[1]); c.rect(x, y + d, w, 1, WOOD[2])


def tables():
    """Mesas: de pie (tres, según lo que haya encima), a medio volcar y volcada."""
    for k in range(3):
        c = Canvas(34, 32)
        for x in (4, 26):
            c.rect(x, 20, 4, 10, WOOD[2]); c.rect(x, 20, 1, 10, WOOD[3]); c.rect(x + 3, 20, 1, 10, WOOD[0])
        table_top(c, 2, 5, 30, 14, k + 2)
        if k == 0:  # jarras y dados
            for x, y in ((8, 4), (21, 8)):
                c.rect(x, y, 4, 5, IRON[2]); c.rect(x, y, 4, 1, IRON[3]); c.rect(x + 1, y, 2, 1, RED[1]); c.px(x + 4, y + 2, IRON[1])
            c.rect(15, 12, 2, 2, APRON[2]); c.rect(18, 14, 2, 2, APRON[1])
        elif k == 1:  # vela y botín
            c.rect(15, 5, 3, 6, APRON[2]); c.rect(17, 5, 1, 6, APRON[1]); c.rect(16, 2, 1, 3, FIRE[2]); c.px(16, 3, FIRE[3])
            for x, y in ((22, 11), (24, 12), (21, 13), (25, 10), (8, 12)):
                c.rect(x, y, 2, 1, FIRE[1]); c.px(x, y + 1, WOOD[1])
        else:  # restos de comida
            c.rect(6, 9, 9, 4, APRON[0]); c.rect(7, 8, 7, 4, APRON[1]); c.rect(9, 9, 4, 2, RED[0]); c.rect(20, 7, 7, 4, SACK[2]); c.rect(20, 7, 6, 1, SACK[3])
        c.outline(); c.save("mesa_%d" % (k + 1))
    c = Canvas(34, 36)  # en el aire
    for k in range(18):
        lean = k * 0.45
        c.rect(3 + lean, 12 + k * 0.7 - 6, 26, 2, WOOD[3 if k % 5 else 1])
    c.rect(3, 6, 26, 1, WOOD[4])
    for x in (8, 26):
        c.rect(x, 1, 3, 9, WOOD[2])
    c.outline(); c.save("mesa_vuelo")
    c = Canvas(36, 34)  # volcada: el tablero de pie hace de parapeto
    n = noise(36, 34, 4, 9)
    for x in range(2, 34):
        for y in range(6, 28):
            seam = (x - 2) % 7 == 6
            c.px(x, y, WOOD[1] if seam else pick(WOOD, 0.58 - (y - 6) * 0.012 + (n[y, x] - 0.5) * 0.4, x, y, 0.1))
    c.rect(2, 5, 32, 2, WOOD[4]); c.rect(2, 28, 32, 2, WOOD[0])
    for y in (11, 22):
        c.rect(3, y, 30, 2, WOOD[3]); c.rect(3, y + 2, 30, 1, WOOD[0])
    for x, y in ((9, 15), (22, 18), (27, 9)):  # muescas de flecha
        c.rect(x, y, 2, 1, INK); c.px(x + 1, y + 1, WOOD[0])
    for x in (4, 29):
        c.rect(x, 1, 3, 5, WOOD[2]); c.rect(x, 1, 1, 5, WOOD[4])
    c.outline(); c.save("mesa_volcada")
    c, r = Canvas(40, 18), np.random.default_rng(3)  # hecha astillas
    for k in range(16):
        x, y, a, long = r.integers(6, 32), r.integers(5, 14), r.uniform(-0.7, 0.7), int(r.integers(5, 14))
        for i in range(long):
            c.px(x + i * math.cos(a) - long / 2, y + i * math.sin(a), WOOD[4 if k % 3 else 3]); c.px(x + i * math.cos(a) - long / 2, y + 1 + i * math.sin(a), WOOD[1])
    c.outline(below_only=True); c.save("mesa_rota")


def sacks():
    c, n = Canvas(44, 34), noise(44, 34, 6, 8)
    for x0, y0, rx, ry in ((12, 23, 10, 9), (31, 24, 11, 9), (21, 13, 10, 9)):
        for y in range(34):
            for x in range(44):
                d = abs((x - x0) / rx) ** 2.6 + abs((y - y0) / ry) ** 2.4
                if d < 1:
                    c.px(x, y, INK if d > 0.86 else pick(SACK, 0.66 - (x - x0) / rx * 0.22 - (y - y0) / ry * 0.24 + (n[y, x] - 0.5) * 0.35, x, y, 0.1))
        c.rect(x0 - 2, y0 - ry - 1, 5, 3, SACK[2]); c.rect(x0 - 2, y0 - ry + 2, 5, 1, SACK[0])
    for x, y in ((33, 20), (34, 21), (35, 23), (36, 26), (35, 29), (38, 31), (33, 31)):  # uno, rajado
        c.rect(x, y, 3, 2, FLOUR[3])
    c.outline(); c.save("sacos")


# --- Bajo el roble ---------------------------------------------------------------

def root_line(c, points, thick, dark=0.0, end=1.0, wood=None):
    """Una raíz redondeada que sigue los puntos y se afina hasta 'end'."""
    path = [points[0], *points, points[-1]]
    pts = []
    for p0, p1, p2, p3 in zip(path, path[1:], path[2:], path[3:]):  # curva que pasa por todos los puntos
        steps = max(2, int(math.dist(p1, p2) / 0.7))
        for k in range(steps):
            t = k / steps
            pts.append(tuple(0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t ** 3) for a, b, d, e in zip(p0, p1, p2, p3)))
    long_, last = len(pts), len(pts) - 1
    for layer, (k, (x, y)) in ((n, item) for n in (0, 1) for item in enumerate(pts)):  # borde y después cuerpo
        half = (thick + (end - thick) * k / long_) / 2
        x += math.sin(k * 0.12) * half * 0.35
        nx, ny = (pts[min(k + 3, last)][1] - pts[max(0, k - 3)][1]), -(pts[min(k + 3, last)][0] - pts[max(0, k - 3)][0])
        long = math.hypot(nx, ny) or 1
        if layer == 0:
            for t in np.arange(-half - 0.7, half + 0.71, 0.5):
                c.px(x + nx / long * t, y + ny / long * t, INK)
            continue
        for t in np.arange(-half, half + 0.01, 0.5):
            px_, py = x + nx / long * t, y + ny / long * t
            lit = -(nx / long * t * 0.75 + ny / long * t * 0.55) / max(0.5, half)
            c.px(px_, py, pick((wood or ROOT)[1:], 0.45 + lit * 0.4 - dark + (0.10 if thick > 6 and k % 13 < 2 else 0), int(px_), int(py), 0.1))


WALL_ROOTS = ((60, 8, 11), (96, -14, 7), (150, 22, 13), (196, -6, 8), (262, 12, 9), (300, -20, 14), (352, 10, 8), (396, -12, 12))  # x, caída y grosor


def cave():
    cols, rows = 14, 9
    w, h = cols * CW, TALL + rows * CH
    c, r = Canvas(w, h), np.random.default_rng(9)
    mud = ramp("191620 2a2229 3d302f 54423a 6e5846")
    soil(c, 0, 0, w, h, 61, mud, 0.36)
    floor = TALL + CH
    # muro de tierra: capas, piedras hundidas y raíces del roble que bajan
    layers = noise(w, h, 20, 71)
    for y in range(0, floor):
        for x in range(CW - 6, w - CW + 6):
            c.px(x, y, pick(mud, 0.16 + y / floor * 0.20 + math.sin(y * 0.5 + layers[y, x] * 6) * 0.07 + (layers[y, x] - 0.5) * 0.2, x, y, 0.2))
    for _ in range(34):
        x, y, size = int(r.integers(CW, w - CW)), int(r.integers(10, floor - 6)), int(r.integers(3, 8))
        c.rect(x, y, size, size * 0.6 + 1, STONE[1]); c.rect(x, y, size - 1, 1, STONE[2]); c.rect(x, y + size * 0.6 + 1, size, 1, INK)
    earth_rim(c, cols, rows, mud)
    for x, lean, thick in WALL_ROOTS:
        root_line(c, [(x, -4), (x + lean * 0.4, 22), (x + lean, 44), (x + lean * 1.6, floor + 4), (x + lean * 2.4, floor + 12)], thick, 0.12, thick * 0.3)
    for _ in range(46):  # raicillas colgantes
        x, long = int(r.integers(CW, w - CW)), int(r.integers(5, 22))
        for j in range(long):
            c.px(x + math.sin(j * 0.4 + x) * 1.2, 4 + j, ROOT[2 if j < long * 0.6 else 3])
    for x in range(CW, w - CW):  # borde del suelo
        edge = floor + int(layers[10, x] * 4) - 2
        c.rect(x, edge, 1, 3, INK if x % 3 else mud[0])
    # suelo: raíces que afloran, guijarros, huesecillos y pisadas viejas
    for pts, thick in (([(40, 120), (92, 132), (130, 118), (182, 130)], 5), ([(180, 246), (236, 228), (270, 240)], 5),
                       ([(60, 214), (110, 206), (150, 218)], 4), ([(250, 80), (262, 120), (240, 160)], 4)):
        root_line(c, pts, thick, 0.05, 1.2)
    for _ in range(170):
        x, y, size = int(r.integers(CW, w - CW)), int(r.integers(floor + 4, h - CH - 2)), int(r.integers(1, 4))
        c.rect(x, y, size, 1, STONE[3] if r.random() < 0.3 else mud[4]); c.rect(x, y + 1, size, 1, INK)
    for x, y in ((118, 196), (326, 172), (388, 236), (172, 92)):  # objetos que la tierra se tragó: cuchara, zapato, cuenco
        pick_ = (x // 7) % 3
        if pick_ == 0:
            c.rect(x, y, 7, 1, IRON[2]); c.rect(x + 6, y - 1, 3, 3, IRON[3]); c.px(x + 7, y, IRON[1])
        elif pick_ == 1:
            c.rect(x, y, 6, 3, WOOD[2]); c.rect(x, y - 3, 3, 3, WOOD[2]); c.rect(x, y - 3, 3, 1, WOOD[4]); c.rect(x, y + 3, 7, 1, INK)
        else:
            c.rect(x, y, 7, 3, APRON[0]); c.rect(x, y, 7, 1, APRON[2]); c.rect(x + 1, y + 3, 5, 1, INK)
    front = TALL + (rows - 1) * CH
    for y in range(6, front):  # cantos irregulares, de tierra
        for x, s_ in ((CW, 1), (w - CW - 1, -1)):
            for k in range(int(layers[y, x] * 9) - 1):
                c.px(x + s_ * k, y, mud[1] if k < 3 else mud[0])
    for x in range(CW, w - CW):
        for k in range(int(layers[front, x] * 8) - 1):
            c.px(x, front - k, mud[2] if k < 2 else mud[1])
    for pts, thick in (([(150, 243), (104, 236), (70, 241), (40, 252)], 8), ([(150, 243), (196, 240), (232, 235), (266, 249)], 8), ([(362, 238), (330, 241), (296, 252)], 7), ([(362, 238), (408, 244), (442, 230)], 7),
                       ([(424, 50), (423, 26), (436, -2)], 9), ([(424, 50), (427, 80), (444, 108)], 9), ([(24, 70), (22, 48), (8, 26)], 8), ([(24, 70), (22, 98), (5, 124)], 8)):
        root_line(c, pts, thick, 0.08, 0.8)  # raíces que muerden el borde sin pisar casillas: del medio hacia las puntas
    # por la entrada baja claridad; al fondo, el nicho
    y = TALL + 4 * CH
    for j in range(-3, CH + 3):
        for i in range(CW + 10):
            if abs(j - CH / 2) < CH / 2 + 3 - max(0, i - CW) * 0.6 and i / CW * 1.25 > BAYER[j % 4][i % 4] + 0.10 + abs(j - CH / 2) / CH * 0.5:
                c.px(i, y + j, pick(mud, 0.30 + i / CW * 0.25, i, j, 0.4))
    for j in range(-6, CH + 5):  # el nicho, excavado en la pared del fondo
        deep = 8.5 * math.sqrt(max(0, 1 - ((j - CH / 2) / 17) ** 2)) + (layers[y + j, 5] - 0.5) * 3
        for i in range(-3, round(deep) + 1):
            c.px(w - CW + i, y + j, mud[2] if i >= deep - 1 else mud[1] if i >= deep - 2.5 or j < -2 else INK if i > 1 else mud[0])
    for j, half in ((15, 1), (16, 2), (17, 2)):  # la llama, en el suelo del nicho
        c.rect(w - CW + 4 - half, y + j - 3, half * 2, 1, FIRE[1 if j > 15 else 2])
    c.rect(w - CW + 3, y + 13, 2, 2, FIRE[3]); c.rect(w - CW + 1, y + 15, 6, 1, STONE[1])
    c.save("cueva")
    pillars(); mushrooms()


def pillars():
    """Raíces maestras que hacen de columna: tres formas."""
    for k, (top, bend, spread) in enumerate(((9, 4, 11), (7, -5, 9), (11, 2, 12))):
        c, r = Canvas(48, 80), np.random.default_rng(k + 3)
        for s_ in (-1, 1, -0.45, 0.5):
            root_line(c, [(24 + bend * 0.6, 44), (24 + s_ * spread * 0.6, 63), (24 + s_ * spread, 73 - abs(s_) * 3), (24 + s_ * (spread + 6), 75 - abs(s_) * 2)], 8, 0.12 * (s_ > 0), 1.5)
        root_line(c, [(24 - bend, -6), (24 + bend, 16), (24 - bend * 0.4, 36), (24 + bend * 0.6, 56), (24, 71)], top + 4, 0.0, top + 2)
        root_line(c, [(24 + bend + 5, -6), (24 - bend - 2, 14), (24 + bend + 4, 36), (24 - bend - 1, 60)], 5, -0.05, 4)
        root_line(c, [(24 - bend - 5, -6), (24 + bend + 1, 22), (24 - 6, 48), (24 + 8, 69)], 4.4, 0.15, 3)
        for _ in range(14):
            x, y = int(r.integers(15, 33)), int(r.integers(8, 70))
            if c.filled(x, y):
                c.rect(x, y, 2, 1, LEAF[3]); c.px(x, y + 1, LEAF[2])
        c.outline(); vanish(c); c.save("raiz_%d" % (k + 1))


def mushrooms():
    """Setas pálidas: dan luz fría en la cueva."""
    glow = ramp("6f8a72 a3bf95 d6e3b8")
    for name, spots in (("setas", ((6, 14, 5), (13, 17, 4), (18, 12, 6))), ("setas2", ((6, 16, 4), (12, 13, 6)))):
        c = Canvas(26, 24)
        for x, y, size in spots:
            c.rect(x, y, 2, 22 - y, APRON[1]); c.px(x + 1, 21, APRON[0])
            for j in range(4):
                half = size * (0.45 + j * 0.2)
                c.rect(x + 1 - half, y - 4 + j, half * 2, 1, glow[2 - min(2, j // 2 + (j == 3))])
            c.rect(x + 1 - size * 0.8, y, size * 1.6, 1, glow[0])
        c.outline(); c.save(name)


if __name__ == "__main__":
    mill(); cave()
