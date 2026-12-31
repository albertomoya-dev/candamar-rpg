"""Paleta, lienzo y piezas de exterior. Uso: python generar.py (escribe en assets/img/lugares)."""
import math, os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "img")

def ramp(text):
    return [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in text.split()]

# Paleta: tonos apagados que tienden al morado en la sombra y al ocre en la luz.
INK = (20, 15, 24)
GRASS = ramp("1f2523 2d332a 40442f 575438 77704a")
EARTH = ramp("2c2228 433333 5e4a3e 7b634c 9a8261")
STONE = ramp("23222d 393945 55565f 777679 9c9890")
WOOD = ramp("21181e 382728 543a31 74533d 987350")
PLASTER = ramp("453a40 675853 877565 a8957a c6b494")
ROOF = ramp("251a25 3b2530 563238 734441 94604c")
LEAF = ramp("16211f 1f3029 2e4230 455837 647041 8a8c50")
SKIN = ramp("5a3336 91584a c08562 e2b088")
HAIR = ramp("1e151a 37232a 553531 7b5141")
DRESS = ramp("4a2b28 7a4a30 a9713a d09c54")
IRON_ = (115, 123, 134)
APRON = ramp("6d6463 a39888 d3c8b0")
RED = ramp("571f2c 8f2f35 bf4b41")
SHOE = ramp("2a1c1e 4a3029")
FIRE = ramp("b8562b eb9c3f ffd879 fff4c4")  # estos y los de RUNE brillan: la luz no los oscurece (luz.gdshader)
RUNE = ramp("3f7f93 7fc4c4 c4f0dc f4fff0")

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)

    def px(self, x, y, c, alpha=255):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = (*c, alpha)

    def rect(self, x, y, w, h, c):
        for j in range(int(y), int(y + h)):
            for i in range(int(x), int(x + w)):
                self.px(i, j, c)

    def filled(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and self.a[y, x, 3] > 0

    def outline(self, c=INK, below_only=False):
        old = self.a[:, :, 3] > 0
        for y in range(self.h):
            for x in range(self.w):
                if old[y, x]:
                    continue
                near = [(0, -1)] if below_only else [(0, -1), (0, 1), (-1, 0), (1, 0)]
                if any(0 <= x + i < self.w and 0 <= y + j < self.h and old[y + j, x + i] for i, j in near):
                    self.px(x, y, c)

    def save(self, name, folder="lugares"):
        os.makedirs(os.path.join(OUT, folder), exist_ok=True)
        Image.fromarray(self.a, "RGBA").save(os.path.join(OUT, folder, name + ".png"))


def noise(w, h, scale, seed, octaves=3):
    """Ruido suave entre 0 y 1."""
    out, amp, total = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        s = max(1.0, scale / 2 ** o)
        g = np.random.default_rng(seed + o).random((int(h / s) + 3, int(w / s) + 3))
        ys, xs = np.arange(h) / s, np.arange(w) / s
        yi, xi = ys.astype(int), xs.astype(int)
        fy, fx = (ys - yi)[:, None], (xs - xi)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a, b = g[yi][:, xi], g[yi][:, xi + 1]
        c, d = g[yi + 1][:, xi], g[yi + 1][:, xi + 1]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        total += amp
        amp *= 0.5
    return out / total


def pick(colors, value, x=0, y=0, dither=0.0):
    """Color de la rampa para un valor de 0 a 1; el tramado suaviza el salto entre tonos."""
    v = value * len(colors) + (BAYER[y % 4, x % 4] - 0.5) * dither
    return colors[int(np.clip(v, 0, len(colors) - 1))]


# --- Suelo -----------------------------------------------------------------

W, H = 480, 270
PATH = [((122, 150), (122, 176)), ((122, 176), (166, 200)), ((166, 200), (300, 198)), ((300, 198), (382, 182)), ((382, 182), (382, 150)), ((300, 198), (490, 200)), ((166, 200), (120, 290)), ((-10, 206), (122, 190))]
PUDDLES = [(202, 206, 15, 5), (420, 201, 12, 4), (136, 246, 9, 4), (268, 192, 6, 2), (40, 204, 8, 3)]


def segment_distance(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - a[0] - t * dx, (y - a[1] - t * dy) * 1.25)


def ground(name="suelo", path_=PATH, puddles=PUDDLES, seed=3, width=11):
    c, r = Canvas(W, H), np.random.default_rng(seed)
    ys, xs = np.mgrid[0:H, 0:W]
    dist = np.min([segment_distance(xs, ys, a, b) for a, b in path_], axis=0)
    edge = dist + (noise(W, H, 9, seed + 8) - 0.5) * 11
    tone, fine = noise(W, H, 46, seed + 18), noise(W, H, 7, seed + 28)
    mud = noise(W, H, 16, seed + 38)
    path = edge < width
    for y in range(H):
        for x in range(W):
            if path[y, x]:
                v = 0.30 + mud[y, x] * 0.42 + (fine[y, x] - 0.5) * 0.25 - max(0, edge[y, x] - width + 5) * 0.045
                c.px(x, y, pick(EARTH, v, x, y, 0.15))
            else:
                v = 0.12 + tone[y, x] * 0.5 + (fine[y, x] - 0.5) * 0.18
                c.px(x, y, pick(GRASS, v, x, y, 0.15))
    # borde de la hierba sobre el camino
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if path[y, x] and not path[y - 1, x]:
                c.px(x, y, GRASS[0])
                if r.random() < 0.6:
                    c.px(x, y + 1, EARTH[0])
            elif path[y, x] and not path[y + 1, x] and r.random() < 0.45:
                c.px(x, y, GRASS[2])
                if r.random() < 0.5:
                    c.px(x, y - 1, GRASS[3])
    # briznas agrupadas, piedras y charcos
    clumps = [(r.integers(4, W - 4), r.integers(6, H - 2)) for _ in range(340)]
    for n in range(3400):
        bx, by = clumps[n % len(clumps)]
        x, y = int(np.clip(r.normal(bx, 4), 2, W - 3)), int(np.clip(r.normal(by, 2.2), 3, H - 2))
        if path[y, x] or noise_at(tone, x, y) < 0.35 + r.random() * 0.25:
            continue
        light = GRASS[3 if tone[y, x] < 0.62 else 4]
        kind = r.random()
        c.px(x, y, GRASS[1])
        c.px(x, y - 1, light)
        if kind < 0.6:
            c.px(x + 1, y - 2, light)
        if kind < 0.3:
            c.px(x - 1, y - 2, GRASS[3]); c.px(x - 1, y - 1, GRASS[2])
    for _ in range(200):
        x, y = int(r.integers(3, W - 4)), int(r.integers(3, H - 3))
        if edge[y, x] > width + 2 and r.random() < 0.8:
            continue
        w = int(r.integers(1, 4))
        colors = STONE if r.random() < 0.7 else EARTH
        c.rect(x, y, w, 1, colors[3]); c.rect(x, y + 1, w, 1, colors[1])
        if w > 2:
            c.rect(x, y - 1, w - 1, 1, colors[4])
    water = ramp("1d2430 2f3b4c 475666 71828c")
    for px_, py, rx, ry in puddles:
        shape = noise(rx * 2 + 9, ry * 2 + 9, 5, px_)
        for j in range(-ry - 2, ry + 3):
            for i in range(-rx - 3, rx + 4):
                d = math.hypot(i / rx, j / ry) + (shape[j + ry + 2, i + rx + 3] - 0.5) * 0.5
                if d < 1:
                    top = math.hypot(i / rx, (j - 1) / ry) + (shape[j + ry + 1, i + rx + 3] - 0.5) * 0.5 >= 1
                    c.px(px_ + i, py + j, EARTH[0] if top else water[2] if (j % 2 == 0 and shape[ry + 2 + j // 2, i + rx + 3] > 0.62) else water[1])
                elif d < 1.22:
                    c.px(px_ + i, py + j, EARTH[1])
    c.save(name)


def noise_at(n, x, y):
    return n[min(y, n.shape[0] - 1), min(x, n.shape[1] - 1)]


# --- Casa ------------------------------------------------------------------

def beam(c, x, y, w, h):
    c.rect(x, y, w, h, WOOD[2])
    if h >= w:
        c.rect(x, y, 1, h, WOOD[3]); c.rect(x + w - 1, y, 1, h, WOOD[1])
        for j in range(int(y) + 2, int(y + h) - 1, 5):
            c.px(x + 1, j + (x % 3), WOOD[1])
    else:
        c.rect(x, y, w, 1, WOOD[3]); c.rect(x, y + h - 1, w, 1, WOOD[1])
        for i in range(int(x) + 3, int(x + w) - 1, 7):
            c.px(i, y + 1, WOOD[1])


def plaster(c, x, y, w, h, seed):
    n, f = noise(w, h, 13, seed), noise(w, h, 4, seed + 9)
    for j in range(h):
        for i in range(w):
            v = 0.52 + (n[j, i] - 0.5) * 0.55 + (f[j, i] - 0.5) * 0.14 - (0.42 if j < 4 else 0.2 if j < 7 else 0) - max(0, j - h + 9) * 0.03
            c.px(x + i, y + j, pick(PLASTER, v, i, j, 0.35))


def masonry(c, x, y, w, h, seed):
    r = np.random.default_rng(seed)
    c.rect(x, y, w, h, STONE[0])
    j = 0
    while j < h:
        rh, i = min(int(r.integers(3, 5)), h - j), -int(r.integers(0, 4))
        while i < w:
            rw = int(r.integers(4, 8))
            t = int(r.choice([1, 2, 2, 2, 3]))
            for b in range(rh - 1):
                for a in range(rw - 1):
                    if 0 <= i + a < w and not (a in (0, rw - 2) and b == 0 and r.random() < 0.4):
                        c.px(x + i + a, y + j + b, STONE[min(4, t + 1)] if b == 0 and a < rw - 2 else STONE[t])
            i += rw
        j += rh


def shingles(c, inside, x0, x1, y0, y1, sag, seed, row=5):
    r = np.random.default_rng(seed)
    moss = noise(x1 - x0 + 20, y1 - y0 + 20, 14, seed + 5)
    zone = noise(x1 - x0 + 20, y1 - y0 + 20, 22, seed + 8)
    k = 0
    for y in range(y0, y1 + row, row):
        x = x0 - int(r.integers(0, 6))
        while x < x1:
            w = int(r.integers(4, 8))
            t = int(np.clip(round(2.7 - 1.2 * (y - y0) / (y1 - y0) + (zone[min(y - y0, zone.shape[0] - 1), int(np.clip(x - x0, 0, zone.shape[1] - 1))] - 0.5) * 2.4 + r.normal(0, 0.3)), 1, 4))
            drop = int(r.random() < 0.16)
            gone = r.random() < 0.02
            for a in range(w):
                for b in range(row + drop):
                    px_, py = x + a, y + b + int(sag(x + a))
                    if not inside(px_, py) or (drop and b == 0):
                        continue
                    if gone:
                        col = ROOF[0]
                    elif a == w - 1 or b == row + drop - 1:
                        col = ROOF[max(0, t - 2)]
                    elif b == 0:
                        col = ROOF[max(0, t - 1)]
                    elif b == row + drop - 2 and a < w - 2:
                        col = ROOF[min(4, t + (1 if r.random() < 0.7 else 0))]
                    else:
                        col = ROOF[t]
                    m = moss[min(py - y0 + 5, moss.shape[0] - 1), min(px_ - x0 + 5, moss.shape[1] - 1)]
                    if m > 0.66 and b not in (0,) and a != w - 1 and r.random() < (m - 0.6) * 6:
                        col = LEAF[2 if b > 2 else 3]
                    c.px(px_, py, col)
            x += w
        k += 1


def window(c, g, x, y, w, h, shutters=True):
    c.rect(x - 2, y - 2, w + 4, h + 4, WOOD[1])
    c.rect(x - 2, y - 2, w + 4, 1, WOOD[3])
    c.rect(x - 3, y + h + 2, w + 6, 2, WOOD[3]); c.rect(x - 3, y + h + 3, w + 6, 1, WOOD[0])
    c.rect(x, y, w, h, FIRE[1])
    for j in range(h):
        for i in range(w):
            v = 0.95 - abs(i - w / 2 + 0.5) / w - (j / h) * 0.35
            col = pick(FIRE[:3], v, i, j, 0.5)
            c.px(x + i, y + j, col); g.px(x + i, y + j, col)
    for i in range(w):
        c.px(x + i, y + h // 2, WOOD[1]); g.px(x + i, y + h // 2, WOOD[0])
    for j in range(h):
        c.px(x + w // 2, y + j, WOOD[1]); g.px(x + w // 2, y + j, WOOD[0])
    if shutters:
        for sx in (x - 8, x + w + 2):
            c.rect(sx, y - 2, 6, h + 4, WOOD[2])
            c.rect(sx, y - 2, 1, h + 4, WOOD[3]); c.rect(sx + 5, y - 2, 1, h + 4, WOOD[0])
            for j in (y + 1, y + h - 2):
                c.rect(sx, j, 6, 1, WOOD[1])
            c.rect(sx + 3, y - 1, 1, h + 2, WOOD[1])


def house(name="casa", burnt=False):
    c, g, r = Canvas(136, 124), Canvas(136, 124), np.random.default_rng(5)
    wall_x, wall_w, wall_y, base = 14, 108, 66, 108
    # chimenea
    masonry(c, 98, 2, 14, 26, 77)
    c.rect(96, 0, 18, 3, STONE[2]); c.rect(96, 0, 18, 1, STONE[4]); c.rect(96, 3, 18, 1, STONE[0])
    # muro principal
    plaster(c, wall_x, wall_y, wall_w, base - wall_y, 50)
    masonry(c, wall_x, base - 9, wall_w, 9, 60)
    c.rect(wall_x, base - 10, wall_w, 1, STONE[4])
    for x in (wall_x, 74, 119):
        beam(c, x, wall_y, 3, base - wall_y - 9)
    beam(c, wall_x, base - 13, wall_w, 3)
    for i in range(15):  # riostra
        c.rect(107 + i * 0.8, base - 14 - i, 2, 1, WOOD[2]); c.px(107 + i * 0.8, base - 14 - i, WOOD[3])
    window(c, g, 88, 78, 12, 12)
    # tejado
    x0, x1, y0, y1 = 5, 131, 16, 72
    sag = lambda x: 2.6 * math.sin(math.pi * (x - x0) / (x1 - x0))
    def on_roof(x, y):
        t = (y - y0) / (y1 - y0)
        left, right = x0 + 7 * (1 - t), x1 - 7 * (1 - t)
        return left <= x < right and y0 + sag(x) <= y <= y1 + sag(x) * 0.4
    shingles(c, on_roof, x0, x1, y0, y1, sag, 8)
    for x in range(x0 + 6, x1 - 6):  # caballete
        y = int(y0 + sag(x))
        c.px(x, y - 2, ROOF[4] if x % 7 else ROOF[2]); c.px(x, y - 1, ROOF[3] if x % 7 else ROOF[1]); c.px(x, y, ROOF[1])
    for x in range(wall_x, wall_x + wall_w):  # sombra del alero
        for y in range(int(y1 + sag(x) * 0.4) + 1, int(y1 + sag(x) * 0.4) + 5):
            c.px(x, y, PLASTER[0] if c.filled(x, y) and (x + y) % 2 or y < y1 + 4 else PLASTER[1])
    # cuerpo saliente con la puerta
    cx, apex, eave, half = 52, 30, 70, 25
    gw = 19
    plaster(c, cx - gw, 54, gw * 2, base + 5 - 54, 90)
    for y in range(apex, 56):
        k = int((y - apex) * half / (eave - apex))
        for x in range(cx - k, cx + k):
            c.px(x, y, pick(PLASTER, 0.5 - (0.25 if abs(x - cx) > k - 5 else 0), x, y, 0.5))
    masonry(c, cx - gw, base - 5, gw * 2, 10, 66)
    c.rect(cx - gw, base - 6, gw * 2, 1, STONE[4])
    for x in (cx - gw, cx + gw - 3):
        beam(c, x, 58, 3, base - 64)
    beam(c, cx - gw, 62, gw * 2, 3)
    beam(c, cx - 1, 37, 3, 9)
    for y in range(apex - 3, eave + 1):  # faldones
        k = (y - apex) * half / (eave - apex)
        for s in (-1, 1):
            for t in range(7):
                x = int(cx + s * (k + 1 - t) - (1 if s < 0 else 0))
                if (x - cx) * s < 0:
                    continue
                tone = 4 if t == 0 else 3 if t < 3 else 2 if t < 5 else 0
                if (y // 4 + (t > 3)) % 2 == 0 and t in (2, 3):
                    tone -= 1
                if y % 4 == 0 and t < 5:
                    tone = 1
                c.px(x, y, ROOF[max(0, tone - (1 if s > 0 else 0))])
    for y in range(apex + 6, eave + 2):  # sombra sobre el tejado principal
        k = int((y - apex) * half / (eave - apex)) + 2
        for t in range(3):
            if c.filled(cx + k + t, y):
                c.px(cx + k + t, y, ROOF[0] if t < 2 else ROOF[1])
    c.rect(cx - 5, 46, 10, 11, WOOD[1]); c.rect(cx - 5, 46, 10, 1, WOOD[3]); c.rect(cx - 6, 57, 12, 1, WOOD[3])
    c.rect(cx - 3, 48, 6, 7, ramp("1d2430")[0]); c.rect(cx - 3, 48, 2, 2, ramp("475666")[0]); c.rect(cx, 48, 1, 7, WOOD[1]); c.rect(cx - 3, 51, 6, 1, WOOD[1])
    # puerta
    dx, dy, dw, dh = cx - 8, 69, 16, 39
    for j in range(-3, dh):
        cut = {-3: 4, -2: 2, -1: 1}.get(j, 0)
        c.rect(dx - 3 + cut, dy + j, dw + 6 - 2 * cut, 1, STONE[2] if j % 4 else STONE[1])
        if j % 4 == 1:
            c.px(dx - 3 + cut, dy + j, STONE[4])
    for j in range(-1, dh):
        cut = {-1: 3, 0: 1}.get(j, 0)
        for i in range(cut, dw - cut):
            c.px(dx + i, dy + j, WOOD[0] if i % 4 == 3 else WOOD[2] if (i // 4 + j // 9) % 2 else WOOD[1])
    for j in (6, 29):
        c.rect(dx, dy + j, 9, 2, STONE[1]); c.rect(dx, dy + j, 9, 1, STONE[2])
    c.rect(dx + 12, dy + 20, 2, 2, STONE[4])
    c.rect(dx - 5, dy + dh, dw + 10, 3, STONE[3]); c.rect(dx - 5, dy + dh, dw + 10, 1, STONE[4]); c.rect(dx - 5, dy + dh + 2, dw + 10, 1, STONE[1])
    # farol
    c.rect(cx + 10, 76, 6, 1, INK); c.rect(cx + 15, 77, 1, 2, INK)
    c.rect(cx + 13, 79, 5, 7, INK); c.rect(cx + 14, 80, 3, 5, FIRE[2]); c.px(cx + 15, 78, STONE[2])
    g.rect(cx + 14, 80, 3, 5, FIRE[2]); g.rect(cx + 15, 81, 1, 3, FIRE[3])
    if burnt:
        char(c)
        c.outline(); c.save(name)
        return
    # abandono: yeso caído con el entramado a la vista, agujero tapado con tablas y un paño de luto
    ragged = noise(136, 124, 6, 31)
    for ox, oy, rx, ry in ((27, 84, 8, 6), (112, 79, 6, 4), (72, 92, 5, 3)):
        gone = lambda x, y: ((x - ox) / rx) ** 2 + ((y - oy) / ry) ** 2 + (ragged[y, x] - 0.5) * 2.2 < 0.8
        for y in range(oy - ry - 3, oy + ry + 4):
            for x in range(ox - rx - 3, ox + rx + 4):
                if gone(x, y):
                    c.px(x, y, INK if not gone(x, y - 1) else EARTH[1 if ragged[y, x] < 0.5 else 2])
                    if (x * 3 + y) % 11 == 0:
                        c.px(x, y, EARTH[3])
                elif gone(x, y - 1):
                    c.px(x, y, PLASTER[4])
    for i in range(28):
        for j in range(21):
            d = (i / 27 * 2 - 1) ** 2 + (j / 20 * 2 - 1) ** 2 + r.normal(0, 0.10)
            if d < 0.92:
                c.px(83 + i, 28 + j, INK if d < 0.74 else ROOF[0])
    for x in (90, 98, 105):  # vigas a la vista dentro del agujero
        c.rect(x, 31, 2, 15, WOOD[1])
    for y, lean, a, b in ((33, 0.12, 80, 112), (43, -0.10, 81, 114)):
        for x in range(a, b):
            j = int(y + (x - a) * lean)
            c.px(x, j - 1, INK); c.px(x, j, WOOD[4]); c.px(x, j + 1, WOOD[3] if x % 8 else WOOD[1]); c.px(x, j + 2, WOOD[1]); c.px(x, j + 3, INK)
        c.px(a + 2, int(y + 1), STONE[4]); c.px(b - 3, int(y + 1 + (b - a) * lean), STONE[4])
    cloth = ramp("2a1a33 48305a 6a4a7c 8b6b98")
    for j in range(27):  # paño morado de luto clavado en la puerta, rasgado abajo
        for i in range(7):
            if j < 21 + (i * 5 % 7):
                fold = (i + (j > 9) + (j > 17)) % 4
                c.px(cx - 4 + i, dy + 5 + j, cloth[0 if i == 6 or fold == 3 else 3 if fold == 1 and j % 7 < 5 else 2 if fold < 2 else 1])
    c.rect(cx - 5, dy + 4, 9, 2, cloth[1]); c.rect(cx - 5, dy + 4, 9, 1, cloth[3]); c.px(cx - 5, dy + 4, STONE[4]); c.px(cx + 3, dy + 4, STONE[4])
    # hiedra seca
    for _ in range(260):
        a = r.random()
        x, y = wall_x + int(abs(r.normal(0, 6))), int(base - a * 46)
        if x < 36 and r.random() > a * 0.55:
            t = int(r.choice([1, 2, 2, 3, 4]))
            c.px(x, y, LEAF[t]); c.px(x + 1, y, LEAF[max(0, t - 1)]); c.px(x, y + 1, LEAF[max(0, t - 2)])
    c.outline()
    c.save(name)


def char(c):
    """Convierte la casa en sus restos: tejado hundido, vigas negras, hollín y ventanas ciegas."""
    n, fine, r = noise(136, 124, 26, 91), noise(136, 124, 5, 17), np.random.default_rng(4)
    old = c.a.copy()
    burnt = lambda x, y: n[y, x] + (fine[y, x] - 0.5) * 0.35 + (0.12 if x > 60 else -0.08) - max(0, y - 58) * 0.03
    for y in range(124):
        for x in range(136):
            if old[y, x, 3] == 0:
                continue
            v = burnt(x, y)
            if tuple(old[y, x, :3]) in FIRE:
                c.px(x, y, INK)
            elif y < 74 and v > 0.56:  # agujero
                beam_ = (x + y // 3) % 13 < 2 or (y - 20) % 17 < 2
                c.px(x, y, (WOOD[1] if (x + y) % 5 else EARTH[1]) if beam_ else INK)
            else:
                soot = 0.42 + 0.5 * min(1, max(0, (0.56 - v) * 3.2)) if y < 74 else 0.52 + 0.4 * min(1, max(0, 0.7 - v + fine[y, x] * 0.3))
                base = old[y, x, :3].astype(float)
                gray = base.mean()
                c.px(x, y, tuple(int((ch * 0.55 + gray * 0.45) * soot) for ch in base))
    for y in range(26):  # el caballete cede
        for x in range(136):
            if y < 22 - 9 * abs(math.sin(x * 0.045)) and x > 40 and not (92 < x < 116):
                c.a[y, x] = 0
    for x, top, lean in ((58, 8, 0.10), (74, 4, -0.06), (88, 12, 0.14), (122, 10, -0.12)):  # vigas en pie
        for y in range(top, 46):
            c.rect(x + (y - top) * lean, y, 3, 1, WOOD[1]); c.px(x + (y - top) * lean, y, WOOD[2])


# --- Roble -----------------------------------------------------------------

def tree():
    w, h = 124, 140
    c, r = Canvas(w, h), np.random.default_rng(12)
    bark = noise(w, h, 5, 70)
    for y in range(62, 134):  # tronco y raíces
        t = (y - 62) / 72
        half = 8 + 3 * (1 - t) ** 2 + 13 * max(0, t - 0.80) ** 1.3 * 5
        mid = 62 + 2.5 * math.sin(y / 13)
        for x in range(int(mid - half), int(mid + half)):
            u = (x - mid) / half
            if y > 125 + 8 * abs(math.cos((x - mid) * 0.27)) ** 0.7 - abs(u) * 2:
                continue
            groove = math.sin(x * 1.5 + math.sin(y * 0.16) * 2.4) * 0.16
            v = 0.50 - u * 0.36 + groove + (bark[y, x] - 0.5) * 0.35 - max(0, 0.42 - t) * 1.1
            c.px(x, y, pick(WOOD, v, x, y, 0.2))
    for j in range(-5, 6):  # hueco
        for i in range(-3, 4):
            if (i / 3.4) ** 2 + (j / 5.2) ** 2 < 1:
                c.px(61 + i, 99 + j, WOOD[0] if i < 2 else INK)
    c.outline()
    blobs = [(60, 17, 17, 1.0), (40, 25, 17, 1.0), (82, 25, 17, 0.9), (62, 34, 20, 1.0), (24, 42, 16, 0.95), (100, 43, 16, 0.75),
             (44, 46, 18, 0.95), (82, 48, 18, 0.8), (14, 57, 12, 0.85), (110, 59, 12, 0.6), (62, 58, 18, 0.85), (30, 63, 15, 0.8),
             (94, 66, 15, 0.6), (47, 73, 13, 0.7), (76, 74, 13, 0.6), (18, 72, 9, 0.7), (108, 75, 8, 0.5)]
    shapes = [[(0, 0), (1, 0), (0, 1)], [(0, 0), (1, 0), (1, 1), (2, 1)], [(0, 0), (-1, 1), (0, 1)], [(0, 0), (1, 0), (2, 0), (1, 1)], [(0, 0), (0, 1), (1, 1)]]
    for (ax, ay), (ex, ey) in (((60, 74), (22, 44)), ((64, 74), (103, 46)), ((62, 72), (44, 18)), ((63, 70), (88, 14)), ((62, 70), (66, 2)), ((30, 50), (6, 38))):
        for i in range(60):  # ramas: algunas asoman secas por encima
            t = i / 59
            x, y = ax + (ex - ax) * t + math.sin(t * 7) * 2, ay + (ey - ay) * t
            for k in range(max(1, round(4 * (1 - t)))):
                c.px(x + k, y, WOOD[3 if k == 0 else 1])
    blobs = [b for b in blobs if b[:2] not in ((82, 25), (60, 17))]
    for bx, by, br, level in blobs:
        for j in range(int(-br), int(br) + 1):
            for i in range(int(-br), int(br) + 1):
                if (i / br) ** 2 + (j / br / 0.8) ** 2 < 0.8:
                    c.px(bx + i, by + j, LEAF[1])
        leaves = []
        for _ in range(int(br * br * 1.5)):
            a, q = r.random() * math.tau, math.sqrt(r.random()) * 1.06
            nx, ny = math.cos(a) * q, math.sin(a) * q
            light = -nx * 0.45 - ny * 0.75 + math.sqrt(max(0, 1 - q * q)) * 0.25
            leaves.append((light + r.normal(0, 0.10), bx + nx * br, by + ny * br * 0.8))
        leaves.sort()
        for light, x, y in leaves:
            t = int(np.clip((0.30 + light * 0.52) * level * 6.4 + 0.2, 0, 5))
            for n, (i, j) in enumerate(shapes[int(r.integers(len(shapes)))]):
                c.px(x + i, y + j, LEAF[t] if n == 0 else LEAF[max(0, t - (1 if n > 1 else 0))])
    c.outline(LEAF[0])
    c.save("roble")


# --- Objetos ---------------------------------------------------------------

def props():
    # valla: tres tramos de 32, uno roto
    for name, posts, rails in (("valla", ((4, 2), (21, 4)), ((8, 0, 34), (14, 0, 34))), ("valla2", ((3, 5), (20, 1)), ((9, 0, 34), (13, 0, 34))),
                               ("valla3", ((4, 3), (22, 9)), ((8, 0, 13), (14, 0, 34)))):
        c = Canvas(34, 26)
        for n, (y, a, b) in enumerate(rails):
            for x in range(a, b):
                j = y + (1 if (x + n * 5 + len(name) * 3) % 17 > 9 else 0) + (max(0, x - 8) if b < 34 else 0)
                c.px(x, j, WOOD[4] if x % 9 else WOOD[2]); c.px(x, j + 1, WOOD[2]); c.px(x, j + 2, WOOD[0])
        for x, top in posts:
            c.rect(x, top, 4, 20 - top, WOOD[2]); c.rect(x, top, 1, 20 - top, WOOD[4]); c.rect(x + 3, top, 1, 20 - top, WOOD[1])
            c.rect(x, top, 3, 1, WOOD[4]); c.px(x + 1, top + 5, WOOD[1]); c.px(x + 2, top + 9, WOOD[1])
        c.outline(); c.save(name)
    # cuervo, plato vacío y huerto muerto
    c = Canvas(14, 11)
    dark = ramp("1b1a26 2f2e40 4a4c63 6f7690")
    for y, a, b in ((1, 7, 9), (2, 6, 10), (3, 5, 9), (4, 3, 9), (5, 2, 8), (6, 1, 7), (7, 0, 4)):
        c.rect(a, y, b - a + 1, 1, dark[1]); c.px(a + 1, y, dark[2])
    c.rect(4, 4, 3, 1, dark[3]); c.px(7, 1, dark[3]); c.px(6, 3, dark[3]); c.px(8, 2, FIRE[2]); c.rect(10, 2, 3, 1, STONE[4]); c.px(5, 8, STONE[3]); c.px(7, 8, STONE[3])
    c.outline(); c.save("cuervo")
    c = Canvas(12, 7)
    c.rect(2, 1, 8, 4, APRON[1]); c.rect(1, 2, 10, 2, APRON[1]); c.rect(3, 1, 6, 1, APRON[2]); c.rect(3, 2, 6, 2, APRON[0]); c.rect(4, 3, 4, 1, STONE[1])
    c.outline(); c.save("plato")
    c, r = Canvas(52, 34), np.random.default_rng(6)
    edge = noise(52, 34, 7, 3)
    for y in range(34):
        for x in range(52):
            if abs((x - 25.5) / 25) ** 3 + abs((y - 18) / 15) ** 3 + (edge[y, x] - 0.5) * 1.1 < 0.72:
                c.px(x, y, EARTH[1 if edge[y, x] + r.normal(0, 0.05) > 0.45 else 0])
    for row, (a, b) in enumerate(((8, 44), (5, 40), (10, 48))):
        y0 = 11 + row * 8
        for x in range(a, b, 6):  # caballón roto en terrones
            w, x = int(r.integers(4, 7)), x + int(r.integers(-1, 2))
            c.rect(x, y0 - 1, w, 2, EARTH[2]); c.rect(x + 1, y0 - 2, w - 2, 1, EARTH[3]); c.rect(x + 1, y0 + 1, w - 1, 1, EARTH[0])
            kind = r.random()
            if kind < 0.3:  # col podrida
                c.rect(x + 1, y0 - 3, 4, 2, GRASS[1]); c.rect(x + 1, y0 - 4, 3, 1, GRASS[3]); c.px(x + 2, y0 - 3, GRASS[4])
            elif kind < 0.62:  # tallo seco, con la punta vencida
                bend, tall = 1, int(r.integers(4, 9))
                for k in range(tall):
                    c.px(x + 2 + bend * max(0, k - tall + 3), y0 - 2 - k, WOOD[4 if k > 3 else 3])
                c.px(x + 2 - bend, y0 - 4, GRASS[3]); c.px(x + 2 - bend * 2, y0 - 3, GRASS[2])
    c.save("huerto")
    # barril
    c = Canvas(18, 22)
    for y in range(2, 20):
        bulge = 6 + round(1.6 * math.sin(math.pi * (y - 2) / 17))
        for x in range(9 - bulge, 9 + bulge):
            u = (x - 9) / bulge
            c.px(x, y, pick(WOOD, 0.62 - u * 0.4 - (0.2 if x % 4 == 0 else 0), x, y))
        if y in (6, 15):
            for x in range(9 - bulge, 9 + bulge):
                c.px(x, y, STONE[3 if x < 8 else 2]); c.px(x, y + 1, STONE[0])
    c.rect(4, 2, 10, 3, WOOD[1]); c.rect(5, 2, 8, 2, ramp("2b3a50")[0]); c.rect(6, 2, 3, 1, ramp("6f8494")[0])
    c.outline(); c.save("barril")
    # leña
    c, r = Canvas(30, 20), np.random.default_rng(2)
    for row, (y, n, off) in enumerate(((13, 5, 1), (8, 4, 4), (3, 3, 7))):
        for i in range(n):
            x = off + i * 5 + 1
            c.rect(x, y, 5, 5, WOOD[1]); c.rect(x + 1, y, 3, 5, WOOD[4]); c.rect(x, y + 1, 5, 3, WOOD[4])
            c.rect(x + 1, y + 1, 3, 3, WOOD[3]); c.px(x + 2, y + 2, WOOD[1])
            c.px(x + 4, y + 3, WOOD[2]); c.px(x + 3, y + 4, WOOD[2])
    c.outline(); c.save("lena")
    # poste con farol
    c = Canvas(20, 44)
    c.rect(4, 6, 4, 37, WOOD[2]); c.rect(4, 6, 1, 37, WOOD[4]); c.rect(7, 6, 1, 37, WOOD[0]); c.rect(4, 5, 4, 1, WOOD[4])
    c.rect(2, 40, 8, 3, STONE[2]); c.rect(2, 40, 8, 1, STONE[4]); c.rect(3, 42, 7, 1, STONE[1])
    c.rect(8, 9, 8, 2, WOOD[2]); c.rect(8, 9, 8, 1, WOOD[4])
    for k in range(4):
        c.px(8 + k, 14 - k, WOOD[3])
    c.rect(14, 11, 1, 2, STONE[3]); c.rect(12, 13, 5, 1, STONE[1]); c.rect(11, 14, 7, 8, STONE[0])
    c.rect(12, 15, 5, 6, FIRE[1]); c.rect(13, 15, 3, 6, FIRE[2]); c.rect(14, 17, 1, 3, FIRE[3])
    c.outline(); c.save("poste")
    # matas y setas
    for name, seed in (("mata1", 1), ("mata2", 4), ("mata3", 9)):
        c, r = Canvas(16, 12), np.random.default_rng(seed)
        for _ in range(13):
            x, lean, tall = 8 + r.normal(0, 2.4), r.normal(0, 0.45), int(r.integers(4, 10))
            t = int(r.choice([1, 2, 3, 3, 4]))
            for j in range(tall):
                c.px(x + lean * j * j / 7, 11 - j, GRASS[min(4, max(0, t - 1 + (j > tall * 0.5)))])
        if seed == 9:
            for x, y in ((5, 4), (10, 3), (8, 6)):
                c.px(x, y, RED[2]); c.px(x + 1, y, RED[1]); c.px(x, y + 1, RED[1])
        c.save(name)


# --- Gallina ----------------------------------------------------------------

KEY = {"o": INK, "e": INK, "D": DRESS[3], "A": APRON[2], "a": APRON[1], "w": APRON[0], "R": RED[2], "r": RED[1]}


def stamp(c, grid, ox, oy):
    for y, line in enumerate(grid):
        for x, ch in enumerate(line):
            if ch != ".":
                c.px(ox + x, oy + y, KEY[ch])


HEN = [
    ".........rr...",
    "........oRRo..",
    "........oAAo..",
    ".oo....oAeADo.",
    "oAAo..oAAAro..",
    "oaAAooAAAAo...",
    ".oaAAAAaAAo...",
    ".oaaAwaaAAo...",
    "..owaawwao....",
    "...owwwao.....",
    "....oDoD......",
    "....DD.DD.....",
]
HEN_PECK = [
    "..............",
    "..............",
    "..............",
    ".oo...........",
    "oAAo..........",
    "oaAAooooo.....",
    ".oaAAAAAAo....",
    ".oaaAwaAAAoo..",
    "..owaawwAAAAr.",
    "...owwwaoAeARr",
    "....oDoD.oADo.",
    "....DD.DD.D...",
]


def hen():
    c = Canvas(28, 12)
    stamp(c, HEN, 0, 0); stamp(c, HEN_PECK, 14, 0)
    c.save("gallina")


# --- Interior: la casa de Jimena ------------------------------------------------

def room():
    c, r = Canvas(W, H), np.random.default_rng(8)
    c.rect(0, 0, W, H, INK)
    x0, x1, top, floor, bottom = 96, 384, 44, 104, 232
    grain, tone = noise(W, H, 5, 71), noise(W, H, 40, 72)
    for y in range(floor, bottom):  # tablas del suelo
        row = (y - floor) // 9
        for x in range(x0, x1):
            seam = (y - floor) % 9 == 8 or (x + row * 37) % 64 == 0
            v = 0.40 + (tone[y, x] - 0.5) * 0.5 + (grain[row * 3 % H, x] - 0.5) * 0.5 + (row * 7 % 5 - 2) * 0.03 - (0.25 if y < floor + 5 else 0)
            c.px(x, y, WOOD[0] if seam else pick(WOOD, v, x, y, 0.12))
            if (x + row * 37) % 64 in (2, 62) and (y - floor) % 9 in (2, 6):
                c.px(x, y, WOOD[0])
    plaster(c, x0, top, x1 - x0, floor - top, 33)
    masonry(c, x0, floor - 8, x1 - x0, 8, 44)
    c.rect(x0, floor - 9, x1 - x0, 1, STONE[4])
    for x in range(x0, x1, 72):
        beam(c, x, top, 5, floor - top - 9)
    beam(c, x0, top, x1 - x0, 4); beam(c, x0, top + 26, x1 - x0, 3)
    for x in (x0 - 8, x1):  # muros laterales y delantero, vistos desde arriba
        c.rect(x, top - 6, 8, bottom - top + 12, WOOD[1]); c.rect(x + 1, top - 6, 2, bottom - top + 12, WOOD[2])
    c.rect(x0 - 8, top - 8, x1 - x0 + 16, 8, WOOD[1]); c.rect(x0 - 8, top - 8, x1 - x0 + 16, 2, WOOD[2])
    c.rect(x0 - 8, bottom, x1 - x0 + 16, 8, WOOD[1]); c.rect(x0 - 8, bottom, x1 - x0 + 16, 2, WOOD[3])
    c.rect(226, bottom, 28, 8, WOOD[0]); c.rect(226, bottom, 28, 3, EARTH[3])
    for x in range(200, 284):  # alfombra gastada
        for y in range(150, 196):
            edge = min(x - 200, 283 - x, y - 150, 195 - y)
            if edge == 0 and (x + y) % 2:
                continue
            band = RED[0] if edge in (3, 4) else ramp("3a2a35")[0] if (abs(x - 242) + abs(y - 173)) % 14 < 2 else ramp("4a2c36")[0]
            c.px(x, y, band if grain[y, x] < 0.62 else EARTH[1])
    # ventana con la noche detrás
    c.rect(312, 58, 26, 26, WOOD[1]); c.rect(312, 58, 26, 1, WOOD[3]); c.rect(309, 84, 32, 3, WOOD[3])
    c.rect(315, 61, 20, 20, ramp("27344a")[0]); c.rect(315, 61, 20, 7, ramp("3d4f6b")[0]); c.rect(324, 61, 2, 20, WOOD[1]); c.rect(315, 70, 20, 2, WOOD[1])
    # estante con botes, casi vacío
    c.rect(180, 64, 40, 3, WOOD[3]); c.rect(180, 67, 40, 1, WOOD[0])
    for x, h, col in ((184, 7, EARTH[3]), (192, 5, STONE[2]), (212, 8, EARTH[2])):
        c.rect(x, 64 - h, 6, h, col); c.rect(x, 64 - h, 1, h, EARTH[4]); c.rect(x + 1, 63 - h, 4, 1, WOOD[2])
    c.save("interior")
    # hogar de piedra
    c = Canvas(64, 66)
    masonry(c, 4, 0, 56, 60, 12); c.rect(0, 20, 64, 5, WOOD[2]); c.rect(0, 20, 64, 1, WOOD[4]); c.rect(0, 24, 64, 1, WOOD[0])
    for y in range(30, 60):
        half = 17 if y > 34 else 17 - (35 - y) * 2
        c.rect(32 - half, y, half * 2, 1, INK)
    c.rect(4, 58, 56, 7, STONE[1]); c.rect(4, 58, 56, 1, STONE[3]); c.rect(10, 15, 5, 5, EARTH[3]); c.rect(48, 13, 3, 7, APRON[2]); c.rect(49, 11, 1, 2, FIRE[2])
    c.outline(); c.save("hogar")
    # mesa con vela y costura
    c = Canvas(72, 44)
    c.rect(4, 12, 64, 14, WOOD[3]); c.rect(4, 12, 64, 1, WOOD[4]); c.rect(4, 26, 64, 4, WOOD[1])
    for y in (16, 21):
        c.rect(4, y, 64, 1, WOOD[2])
    for x in (6, 61):
        c.rect(x, 30, 5, 12, WOOD[2]); c.rect(x, 30, 1, 12, WOOD[3])
    for y in range(9):  # tela morada que cose para el luto
        c.rect(38 + y // 3, 13 + y, 22 - y, 1, ramp("48305a 6a4a7c 8b6b98")[(y + 1) % 3])
    c.rect(56, 22, 6, 12, ramp("48305a")[0]); c.rect(56, 22, 1, 11, ramp("6a4a7c")[0])
    c.rect(16, 16, 9, 3, STONE[2]); c.rect(16, 16, 9, 1, STONE[4]); c.rect(19, 6, 3, 10, APRON[2]); c.rect(21, 6, 1, 10, APRON[1]); c.rect(20, 3, 1, 3, FIRE[2]); c.px(20, 5, FIRE[3])
    c.rect(30, 19, 6, 1, IRON_); c.rect(30, 21, 6, 1, IRON_)
    c.outline(); c.save("mesa")
    # cama deshecha
    c, n = Canvas(48, 62), noise(48, 62, 7, 5)
    c.rect(2, 2, 44, 58, WOOD[2]); c.rect(2, 2, 44, 2, WOOD[4]); c.rect(2, 4, 2, 56, WOOD[3]); c.rect(4, 6, 40, 50, APRON[1])
    c.rect(8, 8, 30, 11, APRON[2]); c.rect(8, 18, 30, 1, APRON[0]); c.rect(12, 11, 12, 1, APRON[1])
    for y in range(24, 56):
        for x in range(4, 44):
            if y > 24 + n[24, x] * 9:
                c.px(x, y, pick(ramp("2b3f49 41606a 567580"), 0.55 + math.sin(x * 0.5 + n[y, x] * 7) * 0.28 - (y - 24) * 0.006, x, y, 0.1))
    c.rect(2, 56, 44, 4, WOOD[1]); c.rect(2, 56, 44, 1, WOOD[3])
    c.outline(); c.save("cama")
    # maniquí con el vestido a medio hacer
    c = Canvas(26, 50)
    for y in range(6, 40):
        half = 3 if y < 9 else 6 if y < 17 else 4 if y < 21 else 5 + (y - 21) * 0.28
        for x in range(26):
            u = (x - 12.5) / half
            if abs(u) <= 1:
                c.px(x, y, pick(ramp("2a1a33 48305a 6a4a7c") if y > 12 and not (u > 0.1 and y < 26) else APRON, 0.55 - u * 0.4 + 0.15 * math.cos(u * 8) * (y > 21), x, y))
    c.rect(11, 2, 4, 4, WOOD[3]); c.rect(12, 40, 2, 6, WOOD[2]); c.rect(7, 45, 12, 2, WOOD[2])
    c.outline(); c.save("maniqui")


# --- El claro: otro lugar con piezas sueltas ----------------------------------

CLEARING = [((-10, 150), (130, 166)), ((130, 166), (260, 156)), ((260, 156), (380, 172)), ((380, 172), (490, 158))]


def clearing():
    ground("suelo2", CLEARING, [(92, 196, 13, 5), (330, 118, 10, 4)], 60, 46)
    # roca
    c, n = Canvas(30, 24), noise(30, 24, 8, 4)
    for y in range(2, 22):
        for x in range(2, 28):
            nx, ny = (x - 14.5) / 12.5, (y - 12) / 9.5
            if nx * nx + ny * ny + (n[y, x] - 0.5) * 0.7 < 0.92:
                facet = math.floor(n[y, x] * 7) / 7
                c.px(x, y, pick(STONE, 0.62 - nx * 0.24 - ny * 0.42 + (facet - 0.5) * 0.7, x, y, 0.1))
                if ny < -0.62 + (n[y, x] - 0.4) * 1.3 and ny < 0.1 and n[y, x] > 0.42:
                    c.px(x, y, LEAF[3 if (x + y) % 3 else 2])
    c.outline(); c.save("roca")
    # tronco caído
    c, n = Canvas(54, 20), noise(54, 20, 6, 9)
    for x in range(6, 52):
        for y in range(4, 17):
            v = (y - 4) / 12
            if abs(v - 0.5) > 0.5 - (0.12 if x > 48 else 0):
                continue
            c.px(x, y, pick(WOOD, 0.85 - v * 0.75 + math.sin(y * 1.7 + n[y, x] * 6) * 0.10, x, y, 0.1))
            if v < 0.30 + (n[y, x] - 0.5) * 0.9 and n[y, x] > 0.46:
                c.px(x, y, LEAF[3 if v < 0.15 else 2])
    for y in range(3, 18):
        for x in range(2, 12):
            d = math.hypot((x - 6.5) / 4.2, (y - 10) / 6.8)
            if d < 1:
                c.px(x, y, WOOD[4] if int(d * 4) % 2 == 0 else WOOD[3]) if d < 0.86 else c.px(x, y, WOOD[1])
    c.rect(34, 0, 3, 6, WOOD[2]); c.rect(34, 0, 1, 6, WOOD[4])
    c.outline(); c.save("tronco")
    # carro volcado
    c = Canvas(52, 36)
    for k in range(5):
        for x in range(8, 48):
            y = 8 + k * 4 + (x - 8) * 0.18
            c.rect(x, y, 1, 3, WOOD[3 if k % 2 else 2]); c.px(x, y, WOOD[4]); c.px(x, y + 3, WOOD[0])
    for x in (12, 28, 44):
        c.rect(x, 7 + (x - 8) * 0.18, 2, 21, WOOD[1]); c.rect(x, 7 + (x - 8) * 0.18, 1, 21, WOOD[3])
    c.rect(20, 16, 6, 5, INK)
    for a in range(720):
        q = math.radians(a / 2)
        for rad, tone in ((11, 1), (10, 4), (9, 2)):
            c.px(13 + math.cos(q) * rad, 23 + math.sin(q) * rad, WOOD[tone])
    for q in range(0, 180, 45):
        for t in range(-9, 10):
            c.px(13 + math.cos(math.radians(q + 12)) * t, 23 + math.sin(math.radians(q + 12)) * t, WOOD[3])
    c.rect(11, 21, 4, 4, WOOD[4]); c.rect(12, 22, 2, 2, IRON_)
    c.outline(); c.save("carro")
    # hoguera: tres fotogramas
    c = Canvas(72, 30)
    for f in range(3):
        ox, r = f * 24, np.random.default_rng(f + 2)
        for a in range(0, 360, 40):
            x, y = ox + 12 + math.cos(math.radians(a)) * 9, 23 + math.sin(math.radians(a)) * 4
            c.rect(x - 1, y - 1, 4, 3, STONE[2]); c.rect(x - 1, y - 1, 3, 1, STONE[4]); c.rect(x - 1, y + 1, 4, 1, STONE[1])
        for i in range(12):
            c.rect(ox + 6 + i, 24 - i * 0.3, 1, 2, WOOD[2]); c.rect(ox + 17 - i, 24 - i * 0.3, 1, 2, WOOD[1])
        for x in range(-5, 6):
            tall = (1 - (x / 5.6) ** 2) * (15 + r.normal(0, 2)) * (0.75 + 0.25 * math.sin(x * 1.7 + f * 2.1))
            for k in range(int(tall)):
                t = k / 16 + abs(x) / 9
                c.px(ox + 12 + x + round(math.sin(k * 0.5 + f * 2.1) * k / 9), 22 - k, FIRE[3 if t < 0.22 else 2 if t < 0.5 else 1 if t < 0.8 else 0])
    c.save("hoguera")
    # árbol seco
    c, r = Canvas(140, 118), np.random.default_rng(21)
    def branch(x, y, angle, length, thick):
        for i in range(int(length)):
            angle += r.normal(0, 0.055)
            x += math.cos(angle); y += math.sin(angle)
            w = max(1, thick * (1 - i / length * 0.45))
            for k in range(math.ceil(w)):
                c.px(x - w / 2 + k, y, WOOD[1 if k > w * 0.6 else 3 if k < w * 0.3 else 2])
        if thick > 1.2:
            for turn in (-0.45, 0.4, 0.05)[: 3 if thick > 5 else 2]:
                branch(x, y, angle + turn + r.normal(0, 0.14), length * r.uniform(0.62, 0.8), thick * 0.55)
    branch(56, 112, -math.pi / 2, 40, 10)
    for i in range(-9, 10):
        c.rect(56 + i, 108 + abs(i) * 0.4 + (i % 4 == 0), 1, 4 - (abs(i) > 6), WOOD[2 if i < 2 else 1])
    c.outline(); c.save("seco")


if __name__ == "__main__":
    for draw in (ground, house, lambda: house("casa_quemada", True), tree, props, hen, clearing, room):
        draw()
