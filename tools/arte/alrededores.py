"""Lo que rodea a cada sala y llena la pantalla. Uso: python alrededores.py

Cada imagen mide W x H y la sala cae en (BX, BY). Las matas que mueve el viento van aparte, en un JSON.
"""
import json
import math
import os
import numpy as np
from generar import APRON, BAYER, Canvas, EARTH, GRASS, INK, LEAF, OUT, STONE, WOOD, noise, ramp
from lugares import CH, CW, FLOUR, IRON, ROOT, SACK, TALL, WALL_ROOTS, masonry, root_line

W, H, BX, BY = 1728, 816, 640, 272
ROOM_W, ROOM_H = 14 * CW, TALL + 9 * CH
MUD = ramp("191620 2a2229 3d302f 54423a 6e5846")
HAY = ramp("3a3029 6b5637 947a45 b89c5c")
DEAD = ramp("17141b 2b2328 43363a 5f4d47")  # madera de árbol seco
PINE = ramp("10181a 172524 21342e 2f4638 43593f")
YS, XS = np.mgrid[0:H, 0:W]
GRID = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]


def paint(c, where, colors, value, dither=0.15):
    """Como pick, pero para toda la imagen de una vez."""
    index = np.clip((value * len(colors) + (GRID - 0.5) * dither).astype(int), 0, len(colors) - 1)
    c.a[where, :3] = np.array(colors, np.uint8)[index][where]
    c.a[where, 3] = 255


def along(points):
    """Distancia de cada píxel a un camino de varios tramos."""
    best = np.full((H, W), 1e9)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((XS - ax) * dx + (YS - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(XS - ax - t * dx, (YS - ay - t * dy) * 1.25))
    return best


def to_room():
    """Distancia a la sala: 0 dentro."""
    dx = np.maximum(np.maximum(BX + 23 - XS, XS - (BX + ROOM_W - 23)), 0)
    dy = np.maximum(np.maximum(BY - YS, YS - (BY + ROOM_H - 15)), 0)
    return np.hypot(dx, dy * 1.2)


def darken(c, amount, tint=(0.86, 0.90, 1.0)):
    """Baja la luz por bandas con tramado, para que mande la sala."""
    steps = np.floor(np.clip(amount, 0, 1) * 8 + GRID) / 8
    for k in range(3):
        c.a[:, :, k] = (c.a[:, :, k] * (1 - steps * (1.06 - tint[k] * 0.12))).clip(0, 255)


# --- Plantas -----------------------------------------------------------------------------------------

def dead_tree(c, x, y, tall, seed, lean=0):
    r = np.random.default_rng(seed)
    for s in (-1, 1):
        root_line(c, [(x, y - 8), (x + s * 6, y - 1), (x + s * 13, y + 2)], 6, 0.1 * (s > 0), 1.2, DEAD)
    top = (x + lean, y - tall)
    root_line(c, [(x, y + 1), (x + lean * 0.2 - 3, y - tall * 0.4), (x + lean * 0.7 + 2, y - tall * 0.75), top], 10, 0, 2.2, DEAD)
    for k in range(7):
        at, s = 0.36 + k * 0.085, 1 if k % 2 else -1
        bx, by, long = x + lean * at, y - tall * at, tall * r.uniform(0.24, 0.42) * (1.2 - at * 0.6)
        end = (bx + s * long, by - long * r.uniform(0.45, 0.9))
        root_line(c, [(bx, by), (bx + s * long * 0.5, by - long * 0.18), end], 4.4 - k * 0.35, 0.05, 0.8, DEAD)
        for _ in range(2):
            fx, fy = bx + s * long * r.uniform(0.45, 0.9), by - long * r.uniform(0.15, 0.6)
            root_line(c, [(fx, fy), (fx + s * r.uniform(2, 9), fy - r.uniform(7, 15))], 1.8, 0.05, 0.6, DEAD)


def pine(c, x, y, tall, seed):
    r = np.random.default_rng(seed)
    c.rect(x - 2, y - 9, 4, 9, DEAD[1]); c.rect(x - 2, y - 9, 1, 9, DEAD[2])
    for j in range(tall):
        t = j / tall
        tier = (t * 6) % 1
        half = 1 + tall * 0.30 * t * (0.62 + 0.38 * tier) + r.normal(0, 0.7)
        yy = y - 6 - tall + j
        for i in range(-int(half) - 1, int(half) + 2):
            if abs(i) > half:
                c.px(x + i, yy, INK)
                continue
            v = 0.60 - i / max(3, half) * 0.24 - tier * 0.34 + r.normal(0, 0.07)
            c.px(x + i, yy, PINE[int(np.clip(v * 5, 0, 4))])


def bush(c, x, y, rx, ry, seed, colors=LEAF):
    n, r = noise(rx * 2 + 9, ry * 2 + 9, 6, seed), np.random.default_rng(seed)
    for j in range(-ry - 3, ry + 4):
        for i in range(-rx - 3, rx + 4):
            d = math.hypot(i / rx, j / ry) + (n[j + ry + 4, i + rx + 4] - 0.5) * 0.75
            if d < 1.0:
                v = 0.42 - i / rx * 0.16 - j / ry * 0.24 + (n[j + ry + 4, i + rx + 4] - 0.5) * 0.7 + r.normal(0, 0.05)
                c.px(x + i, y - ry + j, INK if d > 0.94 else colors[int(np.clip(v * 5, 0, 4))])


# --- Trastos -----------------------------------------------------------------------------------------

def wheel(c, cx, cy, radius, squash=1.0, colors=WOOD):
    for a in range(0, 360, 2):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)) * squash
        for k, col in ((radius + 1, INK), (radius, colors[3] if ca + sa < 0 else colors[2]), (radius - 1, colors[2]), (radius - 2, colors[0])):
            c.px(cx + ca * k, cy + sa * k, col)
    for a in range(0, 180, 45):
        for k in range(-radius + 2, radius - 1):
            c.px(cx + math.cos(math.radians(a + 12)) * k, cy + math.sin(math.radians(a + 12)) * k * squash, colors[3 if k < 0 else 1])
    c.rect(cx - 1, cy - 1, 3, 3, IRON[1]); c.px(cx - 1, cy - 1, IRON[3])


def old_millstone(c, x, y, radius):
    """Una muela gastada, apoyada."""
    n = noise(radius * 2 + 9, radius * 2 + 9, 5, radius)
    for j in range(-radius, radius + 1):
        for i in range(-radius, radius + 4):
            d, back = math.hypot(i, j), math.hypot(i - 3, j)
            if d <= radius:
                a = math.atan2(j, i)
                v = 0.62 - (i + j) / radius * 0.16 + (n[j + radius, i + radius] - 0.5) * 0.4 - (0.22 if math.cos(a * 8 + d * 0.12) > 0.8 and d > 5 else 0)
                c.px(x + i, y + j, INK if d > radius - 0.6 or d < 2.6 else STONE[int(np.clip(v * 5, 0, 4))])
            elif back <= radius:
                c.px(x + i, y + j, INK if back > radius - 0.6 else STONE[1])


def cart(c, x, y):
    """Carro vencido sobre una rueda rota."""
    for i in range(62):
        top = y - 16 + i * 0.16
        for j in range(12):
            c.px(x + i, top + j, INK if j in (0, 11) else WOOD[0] if j % 5 == 4 else WOOD[3 if j == 1 else 2 if (i // 9 + j // 5) % 2 else 1])
    for i in range(0, 62, 15):
        c.rect(x + i, y - 24 + i * 0.16, 3, 20, INK); c.rect(x + i, y - 24 + i * 0.16, 2, 19, WOOD[3])
    for i in range(34):
        c.px(x - i, y - 3 + i * 0.3, WOOD[3]); c.px(x - i, y - 2 + i * 0.3, WOOD[1]); c.px(x - i, y - 1 + i * 0.3, INK)
    wheel(c, x + 14, y, 11)
    wheel(c, x + 66, y + 7, 10, 0.45)


def haystack(c, x, y):
    n, r = noise(70, 60, 4, 5), np.random.default_rng(8)
    for j in range(44):
        half = 25 * math.sqrt(min(1, (j + 2) / 34)) + r.normal(0, 0.7)
        for i in range(-int(half) - 1, int(half) + 2):
            v = 0.62 - i / 60 - j / 120 + (n[j, i + 30] - 0.5) * 0.7 - (0.2 if (i * 2 + j) % 9 == 0 else 0)
            c.px(x + i, y - 44 + j, INK if abs(i) > half - 0.5 else HAY[int(np.clip(v * 4, 0, 3))])
    c.rect(x - 1, y - 56, 2, 14, WOOD[2]); c.rect(x - 1, y - 56, 1, 14, WOOD[3])
    for _ in range(60):
        i, j = int(r.normal(0, 22)), int(r.uniform(-3, 6))
        c.rect(x + i, y + j, 3, 1, HAY[int(r.integers(1, 4))])


def fence(c, x0, y0, x1, y1, seed):
    r, posts = np.random.default_rng(seed), max(2, int(abs(x1 - x0) / 24))
    for k in range(posts + 1):
        x, y = x0 + (x1 - x0) * k / posts, y0 + (y1 - y0) * k / posts
        lean, down = r.normal(0, 1.3), k < posts and r.random() < 0.22
        if k < posts:
            nx, ny = x0 + (x1 - x0) * (k + 1) / posts, y0 + (y1 - y0) * (k + 1) / posts
            for rail in (11, 5):
                if r.random() < 0.18:
                    continue
                drop = rail - 1 if down and rail == 11 else 0
                for i in range(int(abs(nx - x))):
                    t = i / abs(nx - x)
                    yy = y - rail + (ny - y) * t + drop * t
                    xx = x + (nx - x) * t
                    c.px(xx, yy, WOOD[3]); c.px(xx, yy + 1, WOOD[1]); c.px(xx, yy + 2, INK)
        for j in range(17):
            c.rect(x + lean * (16 - j) / 16 - 1, y - 15 + j, 4, 1, INK); c.rect(x + lean * (16 - j) / 16, y - 15 + j, 2, 1, WOOD[3 if j < 2 else 2])


def stump(c, x, y):
    c.rect(x - 8, y - 8, 17, 9, INK); c.rect(x - 7, y - 8, 15, 8, WOOD[1]); c.rect(x - 7, y - 8, 4, 8, WOOD[2])
    for a in range(0, 360, 3):
        for k in range(8):
            c.px(x + math.cos(math.radians(a)) * k, y - 8 + math.sin(math.radians(a)) * k * 0.45, WOOD[4 if k % 3 == 1 else 3] if k < 7 else INK)
    for k in range(17):  # hacha clavada
        c.px(x + 2 + k * 0.8, y - 11 - k * 0.7, WOOD[4]); c.px(x + 2 + k * 0.8, y - 10 - k * 0.7, WOOD[1])
    c.rect(x - 3, y - 14, 6, 5, IRON[2]); c.rect(x - 3, y - 14, 1, 5, IRON[3]); c.rect(x - 3, y - 9, 6, 1, INK)


def trough(c, x, y):
    """Abrevadero de la mula, con el agua verde."""
    c.rect(x, y - 12, 44, 14, INK); c.rect(x + 1, y - 11, 42, 5, WOOD[3]); c.rect(x + 3, y - 10, 38, 4, ramp("1d2f2c")[0]); c.rect(x + 8, y - 9, 12, 1, ramp("476657")[0])
    c.rect(x + 1, y - 6, 42, 6, WOOD[2]); c.rect(x + 1, y - 6, 42, 1, WOOD[4]); c.rect(x + 1, y - 2, 42, 1, WOOD[1])
    for k in (4, 36):
        c.rect(x + k, y, 4, 4, WOOD[1])


def flour_trail(c, x0, y0, x1, y1, seed):
    r = np.random.default_rng(seed)
    for _ in range(150):
        t = r.random()
        c.rect(x0 + (x1 - x0) * t + r.normal(0, 5), y0 + (y1 - y0) * t + r.normal(0, 3), int(r.integers(1, 4)), 1, FLOUR[int(r.integers(0, 3))])


# --- El molino por fuera -------------------------------------------------------------------------------

def mill_yard():
    c, r = Canvas(W, H), np.random.default_rng(12)
    tone, mid, fine = noise(W, H, 70, 3), noise(W, H, 17, 9), noise(W, H, 5, 14)
    door = (BX + 20, BY + TALL + 4 * CH + 12)
    road = np.minimum(along([door, (door[0] - 90, door[1] + 2), (door[0] - 250, door[1] + 52), (-30, door[1] + 70)]),
                      along([(door[0] - 90, door[1] + 2), (door[0] - 62, BY + ROOM_H + 34), (BX + 250, BY + ROOM_H + 58), (W + 30, BY + ROOM_H + 20)]))
    away = to_room()
    worn = np.minimum(road - 13, away - 15) + (mid - 0.5) * 17 + (fine - 0.5) * 5  # lo pisado: el camino y el pie de los muros
    earth = worn < 0
    paint(c, np.ones((H, W), bool), GRASS, 0.12 + tone * 0.52 + (mid - 0.5) * 0.30 + (fine - 0.5) * 0.16)
    paint(c, earth, EARTH, 0.22 + mid * 0.42 + (fine - 0.5) * 0.30 - np.clip(worn + 6, 0, 6) * 0.03)
    above, below = np.roll(earth, 1, 0), np.roll(earth, -1, 0)
    paint(c, earth & ~above, [GRASS[0]], tone); paint(c, earth & ~below & (fine > 0.5), [GRASS[3]], tone)
    for side in (-1, 1):  # rodadas del carro
        rut = np.abs(np.abs(road) - 5) < 1.1
        paint(c, rut & earth & (away > 12) & (fine > 0.38), [EARTH[1]], tone)
    for _ in range(620):
        x, y, size = int(r.integers(2, W - 5)), int(r.integers(3, H - 3)), int(r.integers(1, 5))
        if earth[y, x] or r.random() < 0.25:
            c.rect(x, y, size, 1, STONE[3]); c.rect(x, y + 1, size, 1, STONE[1]); c.rect(x, y + 2, size, 1, EARTH[0])
    tufts = []
    for _ in range(9000):  # matas: unas quietas, dibujadas aquí; otras las mueve el viento
        x, y = int(r.integers(6, W - 6)), int(r.integers(12, H - 3))
        if worn[y, x] < 3 or away[y, x] < 9 or tone[y, x] + (mid[y, x] - 0.5) * 0.8 < 0.36 + r.random() * 0.22:
            continue
        if len(tufts) < 1500 and r.random() < 0.55:
            tufts.append([x - BX, y - BY, int(r.integers(0, 4)) if r.random() < 0.94 else 4])
        else:
            light = GRASS[3 if tone[y, x] < 0.6 else 4]
            c.px(x, y, GRASS[1]); c.px(x, y - 1, light); c.px(x + 1, y - 2, light); c.px(x - 1, y - 1, GRASS[2])
    # sombra del edificio y zócalo de piedra bajo el muro de delante
    paint(c, (away > 0) & (away < 9) & (fine > 0.2), [EARTH[0]], tone)
    base = BY + ROOM_H - 15
    c.rect(BX + 17, base + 12, ROOM_W - 34, 3, INK)
    masonry(c, BX + 23, base, ROOM_W - 46, 12, 21)
    for x in (BX + 17, BX + ROOM_W - 28):  # sillares que rematan las dos esquinas
        for j, wide in ((-10, 11), (-3, 9), (4, 11)):
            left = x if x < BX + 99 else x + 11 - wide
            c.rect(left - 1, base + j - 1, wide + 2, 9, INK); c.rect(left, base + j, wide, 7, STONE[2]); c.rect(left, base + j, wide, 1, STONE[4]); c.rect(left, base + j, 1, 7, STONE[3]); c.rect(left, base + j + 6, wide, 1, STONE[1])
    things = [
        (BY - 6, lambda: [pine(c, BX + x, BY - 4 + d, t, s) for x, d, t, s in ((34, 0, 74, 1), (78, -14, 96, 2), (128, -4, 66, 3), (322, -10, 88, 4), (372, -2, 72, 5), (418, -16, 104, 6))]),
        (BY + 40, lambda: dead_tree(c, BX - 98, BY + 46, 112, 8, -16)),
        (BY + 30, lambda: [pine(c, BX + x, BY + d, t, s) for x, d, t, s in ((-160, 10, 100, 11), (-34, 14, 84, 12), (476, 20, 92, 13), (596, 2, 112, 14), (548, -30, 88, 15))]),
        (BY + 96, lambda: [bush(c, BX + x, BY + y, rx, ry, s) for x, y, rx, ry, s in ((-150, 84, 24, 13, 1), (478, 64, 20, 12, 2), (612, 92, 28, 15, 3))]),
        (BY + 118, lambda: haystack(c, BX + 500, BY + 128)),
        (BY + 175, lambda: (flour_trail(c, door[0] - 4, door[1] + 4, door[0] - 120, door[1] + 22, 4), trough(c, BX - 74, BY + 196))),
        (BY + 205, lambda: cart(c, BX + 518, BY + 206)),
        (BY + 210, lambda: (old_millstone(c, BX + 4, BY + 226, 15), old_millstone(c, BX - 18, BY + 236, 12))),
        (BY + 214, lambda: stump(c, BX + 470, BY + 240)),
        (BY + 100, lambda: dead_tree(c, BX + 636, BY + 168, 104, 21, 12)),
    ]
    for _, draw in sorted(things, key=lambda item: item[0]):
        draw()
    fence(c, BX - 300, BY + 262, BX - 110, BY + 282, 5); fence(c, BX + 470, BY + 278, BX + 760, BY + 262, 6)
    for k in range(64):  # el bosque cierra el claro, más espeso cuanto más lejos
        a = r.uniform(0, math.tau)
        far = r.uniform(1.0, 1.75)
        x, y = BX + ROOM_W / 2 + math.cos(a) * 440 * far, BY + ROOM_H / 2 + math.sin(a) * 250 * far
        things.append((y, x, k))
    for y, x, k in sorted((t for t in things if len(t) == 3), key=lambda t: t[0]):
        if not (0 <= int(y) < H and 0 <= int(x) < W) or road[int(y), int(x)] < 40 or away[int(y), int(x)] < 120:
            continue
        if k % 5 == 0:
            dead_tree(c, int(x), int(y), 80 + k % 40, 100 + k, k % 23 - 11)
        elif k % 5 == 4:
            bush(c, int(x), int(y), 18 + k % 12, 11 + k % 5, 200 + k)
        else:
            pine(c, int(x), int(y), 80 + k * 7 % 46, 300 + k)
    darken(c, 0.12 + np.clip((away - 60) / 420, 0, 0.55) + (0.5 - tone) * 0.12)
    c.save("molino_fuera")
    keep(tufts, "molino_fuera")


def keep(tufts, name):
    with open(os.path.join(OUT, "lugares", name + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"tufts": sorted(tufts, key=lambda t: t[1])}, f, separators=(",", ":"))


def grass():
    """Cinco matas por filas; en columnas, inclinadas de izquierda a derecha por el viento."""
    c = Canvas(12 * 4, 14 * 5)
    blades = (((0, 6, 3), (-2, 4, 2), (2, 5, 4)), ((0, 8, 3), (2, 6, 4), (-2, 7, 2), (3, 4, 2)), ((-1, 5, 4), (1, 7, 3), (3, 4, 3)), ((0, 9, 4), (-2, 6, 3), (2, 7, 3), (-3, 4, 2)), ((0, 10, 3), (-2, 8, 2), (2, 7, 3)))
    for row, tuft in enumerate(blades):
        for frame, wind in enumerate((-0.6, 0.0, 1.0, 2.2)):
            for base, tall, color in tuft:
                for j in range(tall):
                    bend = wind * (j / tall) ** 1.6 * tall * 0.30 + base * j / tall * 0.5
                    c.px(frame * 12 + 5 + base * 0.6 + bend, row * 14 + 12 - j, GRASS[max(1, color - (1 if j < tall * 0.4 else 0))])
                if row == 4 and tall > 7:  # espiga
                    for j in range(3):
                        c.px(frame * 12 + 5 + base * 0.6 + wind * tall * 0.30 + base * 0.5, row * 14 + 12 - tall - j + 1, HAY[3 if j else 2])
    c.save("hierba")


# --- La tierra alrededor de la cueva ----------------------------------------------------------------------

SKULL = ("....ooooooo.....", "..oo1112211oo...", ".o112222211110..", ".o1222221111110.", "o11222111110oo1o", "o1112111110oooo1", "o011111110oooo1o", ".o0111o1110oo11o",
         ".eo001oo11111oo.", "eeeo00o1o1o1oe..", ".eeeeoooeoeoeeee")


def under_oak():
    c, r = Canvas(W, H), np.random.default_rng(30)
    big, mid, fine = noise(W, H, 90, 41), noise(W, H, 22, 42), noise(W, H, 5, 43)
    away = to_room()
    layers = np.sin((YS + (big - 0.5) * 90) * 0.16) * 0.05 + np.sin((YS + (mid - 0.5) * 40) * 0.047) * 0.07
    paint(c, np.ones((H, W), bool), MUD, 0.31 + layers + (mid - 0.5) * 0.22 + (fine - 0.5) * 0.12, 0.25)
    for _ in range(360):
        x, y, size = int(r.integers(4, W - 16)), int(r.integers(4, H - 12)), int(r.integers(3, 13))
        tall = max(2, int(size * 0.62))
        for j in range(-1, tall + 1):  # canto rodado, con su filo de luz arriba a la izquierda
            for i in range(-1, size + 1):
                d = math.hypot((i - size / 2 + 0.5) / (size / 2 + 0.6), (j - tall / 2 + 0.5) / (tall / 2 + 0.6)) + (fine[y + j, x + i] - 0.5) * 0.25
                if d < 1.25:
                    c.px(x + i, y + j, INK if d > 0.98 else STONE[2 if (i + j * 1.6) < size * 0.55 else 1])
    # el túnel por el que se baja, que sube hacia la luz
    mouth = (BX + 26, BY + TALL + 4 * CH + 12)
    shaft = [mouth, (mouth[0] - 90, mouth[1] + 4), (mouth[0] - 210, mouth[1] - 26), (mouth[0] - 330, mouth[1] - 22), (mouth[0] - 520, mouth[1] - 120), (mouth[0] - 700, mouth[1] - 150)]
    gap = along(shaft) + (mid - 0.5) * 12 + (fine - 0.5) * 3
    paint(c, gap < 25, [INK], big)
    paint(c, gap < 22, MUD, 0.30 + mid * 0.30 + (fine - 0.5) * 0.25)
    roof = (gap < 22) & (np.roll(gap, 12, 0) >= 22)  # la bóveda, en sombra
    paint(c, roof, MUD, 0.10 + fine * 0.12)
    for _ in range(150):
        x, y = int(r.integers(BX - 700, BX + 20)), int(r.integers(BY - 60, BY + 240))
        if 0 <= x < W and gap[y, x] < 14 and not roof[y, x]:
            c.rect(x, y, int(r.integers(1, 4)), 1, MUD[4]); c.rect(x, y + 1, 2, 1, INK)
    # las raíces maestras bajan del roble y abrazan la cámara
    mx = BX + ROOM_W // 2
    for pts, thick in (([(mx - 60, -10), (mx - 150, 90), (BX - 40, BY - 20), (BX - 96, BY + 70), (BX - 190, BY + 110)], 30),
                       ([(mx + 40, -10), (mx + 130, 100), (BX + ROOM_W + 30, BY + 10), (BX + ROOM_W + 60, BY + 130), (BX + ROOM_W + 20, BY + 280), (BX + ROOM_W - 120, BY + 330)], 32),
                       ([(mx - 10, -10), (mx - 24, 110), (mx - 110, BY - 30), (mx - 190, BY - 14)], 18),
                       ([(mx + 10, -10), (mx + 40, 120), (mx + 150, BY - 24), (mx + 230, BY - 34)], 16),
                       ([(mx + 160, -10), (mx + 330, 90), (mx + 480, BY - 10), (mx + 560, BY + 160), (mx + 720, BY + 240)], 24),
                       ([(mx - 170, -10), (mx - 350, 70), (mx - 520, BY - 60), (mx - 760, BY - 40)], 22),
                       ([(BX - 60, BY + 300), (BX + 60, BY + 288), (BX + 210, BY + 306), (BX + 330, BY + 290)], 13),
                       ([(BX - 190, BY + 200), (BX - 90, BY + 214), (BX - 20, BY + 262), (BX + 40, BY + 330)], 15)):
        root_line(c, pts, thick, 0.10, thick * 0.22)
        for _ in range(9):  # raicillas que salen de ella
            k = int(r.integers(0, len(pts) - 1)); t = r.random()
            x, y = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t
            s, long = r.choice([-1, 1]), r.uniform(24, 70)
            root_line(c, [(x, y), (x + s * long * 0.5, y + long * 0.35), (x + s * long * 0.8, y + long * r.uniform(0.7, 1.1))], thick * 0.24, 0.12, 0.8)
    BONE = APRON
    for x, y, kind in ((BX - 134, BY + 178, 0), (BX + 520, BY + 214, 1), (BX + 548, BY + 60, 2)):
        if kind == 0:  # calavera de perfil, medio enterrada, y las costillas que asoman detrás
            for j, row in enumerate(SKULL):
                for i, tone in enumerate(row):
                    if tone != ".":
                        c.px(x + i, y + j, INK if tone == "o" else MUD[1] if tone == "e" else BONE[int(tone)])
            for k, tall in enumerate((9, 11, 10, 7)):
                for j in range(tall):
                    i = x + 21 + k * 5 + math.sqrt(j) * 1.4
                    c.px(i, y + 11 - tall + j, BONE[1 if j < tall * 0.6 else 0]); c.px(i + 1, y + 11 - tall + j, INK)
        elif kind == 1:
            wheel(c, x, y, 14, 0.9, [DEAD[0], DEAD[1], DEAD[2], DEAD[3], DEAD[3]])
        else:  # espada oxidada
            for k in range(26):
                c.px(x + k, y + k * 0.5, IRON[2]); c.px(x + k, y + 1 + k * 0.5, IRON[1]); c.px(x + k, y + 2 + k * 0.5, INK)
            c.rect(x - 2, y - 4, 2, 8, IRON[1]); c.rect(x - 8, y - 4, 6, 2, WOOD[2])
    dx = np.maximum(np.maximum(BX + CW - XS, XS - (BX + ROOM_W - CW)), 0)
    dy = np.maximum(np.maximum(BY + 5 - YS, YS - (BY + TALL + 8 * CH)), 0)
    bank = (np.hypot(dx, dy) < 13 + (mid - 0.5) * 16) & (gap > 22)  # labio de tierra que rodea la cámara
    paint(c, bank, MUD, 0.40 + (fine - 0.5) * 0.4, 0.25)
    for x, lean, thick in WALL_ROOTS[::2]:  # las del muro del fondo vienen de más arriba
        root_line(c, [(BX + x - lean * 5, -12), (BX + x - lean * 4.2, BY - 190), (BX + x - lean * 1.2, BY - 110), (BX + x - lean * 1.6, BY - 46), (BX + x, BY + 4)], thick + 8, 0.10, thick)
    hollow = np.clip(1 - gap / 34, 0, 1)
    darken(c, np.clip(0.02 + away / 400, 0, 0.86) - hollow * np.clip((BX + 90 - XS) / 500, 0, 1) * 0.75, (0.90, 0.92, 1.0))
    c.save("cueva_fuera")
    keep([], "cueva_fuera")


if __name__ == "__main__":
    mill_yard(); under_oak(); grass()
