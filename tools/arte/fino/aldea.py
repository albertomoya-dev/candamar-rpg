"""La aldea entera: plano, suelo, piezas y luces. Uso: python aldea.py
Deja las imágenes y aldea.json en assets/img/aldea, y el mapa de casillas en data/mapa_aldea.json.
Todo se coloca en unidades del mundo: una casilla son 32×24 y un píxel, 1/1,5."""
import json, math, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import campo, obra
from obra import tuft
from pieza import *

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets/img/aldea"
S, CW, CH = 1.5, 32, 24
COLS, ROWS = 50, 31
W, H = COLS * CW, ROWS * CH
at = lambda cx, cy: (cx * CW, cy * CH)

RIVER = [(1452, -40), (1446, 70), (1460, 180), (1452, 280), (1462, 352), (1512, 404), (1660, 420)]
ROADS = [  # puntos en casillas y medio ancho en unidades
    ([(10.5, 9.6), (10.6, 11), (12.5, 12.4), (17, 12.7), (25.5, 12.9), (33, 12.6), (37, 12.5), (38.6, 11.5), (38.5, 10.4)], 21),
    ([(25.5, 10.6), (25.6, 13), (25.3, 17), (24.6, 22), (25.4, 26), (25.2, 32)], 22),
    ([(12.5, 22.7), (13, 24), (17, 24.6), (21, 23.9), (24.6, 22.6)], 15),
]
TRAIL = ([(25.6, 20.5), (30, 21.6), (35, 23.6), (39, 24.4), (41, 24.6)], 7)
PLAZA = (25.4, 15.6, 128, 62)  # centro en casillas y radios

# nombre, función, x e y de la base en unidades, casillas que tapa (x0, y0, x1, y1), condiciones
HOME, TAVERN, MILL, JIMENA = (302, 238), (812, 262), (1278, 262), (386, 550)
PIECES = [
    ("casa", (obra.home,), *HOME, (6, 7, 12, 9), {}),
    ("taberna", (obra.tavern,), *TAVERN, (20, 8, 30, 10), {}),
    ("molino", (obra.mill,), *MILL, (36, 8, 43, 10), {"unless": "pelea"}),
    ("molino_roto", (obra.mill, True), *MILL, (36, 8, 43, 10), {"if": "pelea"}),
    ("jimena", (obra.jimena,), *JIMENA, (9, 20, 14, 22), {"unless": "robo"}),
    ("quemada", (obra.burnt,), *JIMENA, (9, 20, 14, 22), {"if": "robo"}),
    ("roble", (campo.oak,), 1360, 566, None, {}),
    ("pozo", (campo.well,), *at(28.5, 17.0), (28, 16, 28, 16), {}),
    ("carro", (campo.cart,), *at(18.5, 15.9), (17, 15, 19, 15), {"event": "buhonera"}),
    ("banco", (campo.bench,), *at(31.5, 17.45), None, {}),
    ("lena", (campo.woodpile,), *at(4.9, 9.9), (4, 9, 5, 9), {}),
    ("tocon", (campo.stump,), *at(7.5, 14.9), (7, 14, 7, 14), {}),
    ("tendedero", (campo.clothes,), *at(18.0, 21.8), (16, 21, 19, 21), {"unless": "robo"}),
    ("cartel", (campo.signpost,), *at(30.5, 14.9), (30, 14, 30, 14), {}),
    ("caja", (campo.crate,), *at(34.9, 10.9), (34, 10, 35, 10), {}),
    ("heno", (campo.hay,), *at(33.6, 10.8), (33, 10, 33, 10), {}),
    ("heno", (campo.hay,), *at(6.2, 25.9), (5, 25, 6, 25), {}),
    ("valla3", (campo.fence, 3), *at(16.5, 9.95), (15, 9, 17, 9), {}),
    ("valla3", (campo.fence, 3), *at(16.5, 6.95), (15, 6, 17, 6), {}),
    ("vallav2", (campo.post, 3), *at(18.1, 9.9), (18, 7, 18, 9), {}),
    ("valla3", (campo.fence, 3), *at(4.6, 19.95), (3, 19, 6, 19), {}),
    ("vallav3", (campo.post, 4, 5), *at(6.2, 23.9), (6, 20, 6, 23), {}),
    ("valla3", (campo.fence, 3), *at(4.6, 23.95), (3, 23, 6, 23), {}),
    ("valla2", (campo.fence, 2), *at(25.3, 27.95), (24, 27, 26, 27), {}),
    ("valla3", (campo.fence, 3), *at(34.6, 18.95), (33, 18, 36, 18), {}),
    ("valla_rota", (campo.fence, 3, 4, True), *at(34.6, 21.95), (33, 21, 36, 21), {}),
]
GARDENS = [(at(16.5, 8.3), 1), (at(4.6, 21.9), 2), (at(34.7, 20.3), 3)]
# lo que se elige al pulsar en cualquier parte del dibujo
DOORS = {"jimena": (12, 22), "quemada": (12, 22), "casa": (10, 9), "taberna": (25, 10), "molino": (38, 10), "molino_roto": (38, 10), "roble": (42, 23)}
HOUSES = ("casa", "taberna", "molino", "molino_roto", "jimena", "quemada")
# árboles sueltos dentro de la aldea: casilla, clase
INNER = [(15, 5, "t1"), (33, 6, "t0"), (4, 14, "d0"), (9, 17, "t3"), (21, 20, "t1"), (38, 19, "t0"), (31, 27, "d1"), (20, 27, "b0"), (36, 27, "p1"), (14, 27, "b1"), (46, 20, "p0"), (47, 24, "t1"), (39, 20, "b0"), (3, 16, "b1"), (22, 15, "b1"), (31, 20, "b2"), (8, 26, "b0"), (44, 26, "b1"), (16, 18, "r0"), (35, 15, "r1"), (41, 17, "r0"), (29, 24, "r1"), (10, 14, "b2"), (45, 18, "r1")]
CLASSES = {"t0": (campo.tree, 0), "t1": (campo.tree, 1), "t2": (campo.tree, 2, 0.88), "t3": (campo.tree, 3, 1.1), "d0": (campo.dead, 0), "d1": (campo.dead, 4, 0.9), "p0": (campo.pine, 0), "p1": (campo.pine, 1, 0.82), "p2": (campo.pine, 2, 1.1),
           "b0": (campo.bush, 0), "b1": (campo.bush, 1, True), "b2": (campo.bush, 2, True), "r0": (campo.rock, 0), "r1": (campo.rock, 1), "j0": (campo.reeds, 0), "j1": (campo.reeds, 1)}


def forest():
    """Borde de bosque: dos o tres filas de árboles que cierran la aldea. Devuelve (x, y, clase) en unidades."""
    g, out = np.random.default_rng(7), []
    kinds = ["t0", "t1", "t2", "t3", "p0", "p1", "p2", "t1", "p0"]
    def put(x, y):
        if abs(x - river_x(y)) > 58 or y > 480:
            out.append((float(x), float(y), str(g.choice(kinds))))
    for row, y in enumerate((20, 52, 84)):
        for x in np.arange(-10 + row * 21, W + 30, 62):
            if row < 2 or not (190 < x < 420 or 640 < x < 1000 or 1150 < x < 1400):
                put(x + g.uniform(-12, 12), y + g.uniform(-9, 9))
    for side in (0, 1):
        for y in np.arange(118, H + 60, 42):
            for k in range(2):
                x = 6 + k * 34 + g.uniform(-8, 8)
                put(W - x if side else x, y + k * 20 + g.uniform(-8, 8))
    for x in np.arange(90, W - 60, 56):
        for k in range(2):
            if abs(x + k * 27 - 812) < 62:
                continue  # el camino del sur se ve salir
            put(x + k * 27 + g.uniform(-9, 9), H + 22 + k * 34 + g.uniform(-9, 9))
    return sorted(out, key=lambda t: t[1])


def river_x(y):
    pts = spline(RIVER, False)
    return min(pts, key=lambda q: abs(q[1] - y))[0]


def distance(X, Y, points, squash=1.3):
    """La distancia es suave: se calcula en uno de cada cuatro píxeles y se amplía."""
    h, w = X.shape
    small = far_from(*np.meshgrid((np.arange(w // 4) + 0.5) * 4 / S, (np.arange(h // 4) + 0.5) * 4 / S), points, squash)
    return np.asarray(Image.fromarray(small.astype(np.float32)).resize((w, h), Image.BILINEAR), float)


def far_from(X, Y, points, squash):
    pts = np.array(spline(points, False, 10)); best = np.full(X.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ay, by = ay * squash, by * squash
        dx, dy = bx - ax, by - ay
        t = np.clip(((X - ax) * dx + (Y * squash - ay) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(X - ax - t * dx, Y * squash - ay - t * dy))
    return best


def broad(X, scale, seed, squash=1.0):
    h, w = X.shape
    x, y = np.meshgrid((np.arange(w // 4) + 0.5) * 4 / S, (np.arange(h // 4) + 0.5) * 4 / S)
    return np.asarray(Image.fromarray(noise(x + 300, y * squash + 300, scale, seed).astype(np.float32)).resize((w, h), Image.BILINEAR), float)


def draw(job):
    name, f, args = job
    return name, finish(f(*args))


def cells(mask, x0, y0, x1, y1):
    return mask[int(y0 * S):int(y1 * S), int(x0 * S):int(x1 * S)]


def shade_of(sprite, anchor, x, y, shape):
    """Sombra larga de media tarde: cada punto cae a la derecha y un poco abajo según su altura."""
    out = np.zeros(shape, bool)
    ys, xs = np.where(sprite[:, :, 3] > 0)
    tall = np.maximum(0, anchor[1] - ys)
    for extra in (0, 1):
        tx = (x * S + xs - anchor[0] + tall * 0.42).astype(int) + extra; ty = (y * S + tall * 0.17 - 1).astype(int)
        ok = (tx >= 0) & (tx < shape[1]) & (ty >= 0) & (ty < shape[0]); out[ty[ok], tx[ok]] = True
    return out


def ground(art, trees):
    p = Piece(0, 0, W, H, S); X, Y = p.X, p.Y
    big, mid, fine = broad(X, 90, 3, 1.4), broad(X, 26, 5, 1.4), noise(X + 300, Y * 1.3 + 300, 5, 4)
    blade = noise(X * 1.3 + 300, Y * 0.55 + 300, 1.9, 6, 1)
    wood = np.clip(1 - np.minimum(np.minimum(X, W - X) - 62, np.minimum((Y - 92) * 1.2, (H - Y) - 40)) / 40, 0, 1)  # penumbra bajo el bosque
    v = 0.52 + (big - 0.5) * 0.42 + (mid - 0.5) * 0.26 + (fine - 0.5) * 0.12 + np.where(blade > 0.76, 0.09, 0) - np.where(blade < 0.23, 0.09, 0) - wood * 0.22
    p.put(p.flat(X > -1), GRASS, value=v, sep=False, cast=0)
    r = np.random.default_rng(12)
    # caminos
    rough = (noise(X + 300, Y + 300, 9, 16) - 0.5) * 12
    way = np.full(X.shape, 99.0)
    for pts, half in ROADS:
        way = np.minimum(way, (distance(X, Y, [at(*q) for q in pts]) + rough) / half)
    cx, cy, rx, ry = PLAZA
    way = np.minimum(way, np.hypot((X - cx * CW) / rx, (Y - cy * CH) / ry) + rough / 90)
    trail = (distance(X, Y, [at(*q) for q in TRAIL[0]]) + rough * 0.8) / TRAIL[1]
    dirt = way < 1
    worn = (trail < 1) & (noise(X + 300, Y + 300, 7, 18) > 0.34) | (way >= 1) & (way < 1.35) & (fine > 0.56)
    tone = 0.58 + (mid - 0.5) * 0.30 + (noise(X * 0.5 + 300, Y + 300, 5, 8) - 0.5) * 0.24
    p.put(p.flat(dirt | worn), DIRT, value=tone - np.where(way > 0.90, 0.16, 0) + np.where((way < 0.5) & (mid > 0.5), 0.05, 0), sep=False, cast=0)
    for pts, half in ROADS[:2]:  # rodadas de carro
        for s in (-7, 7):
            d = distance(X, Y, [(q[0] * CW + (s if abs(pts[0][0] - pts[-1][0]) < 2 else 0), q[1] * CH + (0 if abs(pts[0][0] - pts[-1][0]) < 2 else s * 0.8)) for q in pts]) + (noise(X + 300, Y + 300, 6, 9) - 0.5) * 3
            p.last = dirt & (way < 0.85); p.mod((d < 1.6) & (broad(X, 30, 10) > 0.38), -0.13)
    # losas delante de la taberna y alrededor del pozo
    for k in range(150):
        if k < 80:
            x, y = float(r.normal(25.5 * CW, 46)), 262 + abs(float(r.normal(0, 20))) + 5
        else:
            a = float(r.uniform(0, math.tau)); d = 32 + abs(float(r.normal(0, 9))); x, y = 28.5 * CW + math.cos(a) * d, 16.55 * CH + math.sin(a) * d * 0.55
        a = float(r.uniform(4, 7.5)); b = a * float(r.uniform(0.5, 0.65))
        q = Window(p, x - a - 3, y - b - 3, x + a + 3, y + b + 3)
        if not q.empty and not (q.mat == p.ramps.index(STONE) if STONE in p.ramps else np.zeros(1, bool)).any():
            e = ((q.X - x) / a) ** 2 + ((q.Y - y) / b) ** 2 + (noise(q.X + 300, q.Y + 300, 5, 31) - 0.5) * 0.7
            q.put(q.flat(e < 1.25), DIRT, value=0.22, sep=False, cast=0)
            q.put(q.flat(e < 1), STONE, value=0.60 + float(r.normal(0, 0.06)) - (e > 0.72) * np.sign(q.X - x + q.Y - y) * 0.13 + (noise(q.X + 300, q.Y + 300, 4, 32) - 0.5) * 0.2, sep=False, cast=0)
    for _ in range(520):  # piedrecillas en la tierra
        x, y = float(r.uniform(0, W)), float(r.uniform(0, H))
        if 0.35 < way[int(y * S), int(x * S)] < 1.1:
            oval(p, x, y, float(r.uniform(0.8, 2.0)), float(r.uniform(0.7, 1.2)), STONE, lift=-0.04, sep=False, cast=0.14)
    # río: orilla de tierra, agua por profundidad
    d = distance(X, Y, RIVER, 1.0) + (broad(X, 16, 21) - 0.5) * 16 + (noise(X + 300, Y + 300, 4, 22) - 0.5) * 3
    water = d < 38
    p.put(p.flat(d < 47), DIRT, value=0.50 + (noise(X + 300, Y + 300, 4, 23) - 0.5) * 0.3 - np.where(d > 44.5, 0.2, 0) - np.where(d < 41, 0.22, 0), sep=False, cast=0)
    lip = shift(~water, 0, 9) & water  # cara del ribazo de arriba
    p.put(p.flat(water), WATER, value=0.62 - np.clip((38 - d) / 30, 0, 1) * 0.34 + (noise(X * 0.6 + 300, Y * 1.6 + 300, 8, 24) - 0.5) * 0.16, sep=False, cast=0)
    p.put(p.flat(lip), DIRT, value=0.22 + (noise(X * 1.2 + 300, Y * 0.3 + 300, 3, 25) - 0.5) * 0.3, sep=False, cast=0)
    wet = water & ~lip
    g = np.random.default_rng(3)
    for _ in range(70):  # cantos en la orilla
        x, y = float(g.uniform(1380, W)), float(g.uniform(0, 470))
        if 36 < d[min(d.shape[0] - 1, int(y * S)), min(d.shape[1] - 1, int(x * S))] < 47:
            oval(p, x, y, float(g.uniform(2, 4.5)), float(g.uniform(1.5, 2.8)), STONE, lift=-0.02)
    for (gx, gy), seed in GARDENS:
        a, anchor = art["huerto%d" % seed]
        stamp(p, a, round(gx * S) - anchor[0], round(gy * S) - anchor[1])
    # adornos del suelo
    far = lambda x, y, k: way[min(way.shape[0] - 1, int(y * S)), min(way.shape[1] - 1, int(x * S))] > k and d[min(d.shape[0] - 1, int(y * S)), min(d.shape[1] - 1, int(x * S))] > 50
    for _ in range(1500):
        x, y = float(r.uniform(4, W - 4)), float(r.uniform(6, H - 2))
        if far(x, y, 1.12) and mid[int(y * S), int(x * S)] > 0.40:
            tuft(p, x, y, r, lift=float(r.uniform(-0.02, 0.16)), tall=float(r.uniform(3.2, 5.6)))
    for _ in range(20):  # corros de flores
        x, y = float(r.uniform(70, W - 70)), float(r.uniform(110, H - 70)); c = (LILAC, BONE, BONE)[int(r.integers(3))]
        for _ in range(int(r.integers(4, 10))):
            a, b = x + float(r.normal(0, 11)), y + float(r.normal(0, 7))
            if far(a, b, 1.2) and 0 < a < W and 0 < b < H:
                limb(p, [(a, b), (a + 0.3, b - 3)], (1.0, 1.0), LEAF, sep=False, cast=0); oval(p, a + 0.3, b - 3.6, 1.35, 1.2, c, lift=0.14, sep=False, cast=0.16)
    # sombras; la casa quemada lleva las suyas y el suelo negro
    clean, water_k, images = p.val.copy(), p.ramps.index(WATER), []
    base = np.zeros(X.shape, bool)
    for name, x, y, more in trees:
        base |= shade_of(*art[name], x, y, X.shape)
        if name[0] in "tpd":  # la sombra nace pegada a las raíces
            q = Window(p, x - 20, y - 8, x + 34, y + 12)
            if not q.empty:
                i, j = round((q.X[0, 0] - p.X[0, 0]) * S), round((q.Y[0, 0] - p.Y[0, 0]) * S)
                e = ((q.X - x - 6) / 19) ** 2 + ((q.Y - y - 1) / 6.5) ** 2 < 1
                base[j:j + e.shape[0], i:i + e.shape[1]] |= e
    base |= shade_of(art["noria"][0][:, :art["noria"][0].shape[1] // 6], art["noria"][1], *WHEEL, X.shape)
    for burnt in (False, True):
        dark = base.copy()
        for name, _, x, y, _, more in PIECES:
            if "event" not in more and name not in ("molino_roto", *(("jimena", "tendedero") if burnt else ("quemada",))):
                dark |= shade_of(*art[name], x, y, X.shape)
        dark = ~grow(grow(~grow(grow(dark))))
        p.val = clean.copy()
        q = p
        if burnt:
            q = Window(p, *PATCH); s = np.hypot((q.X - JIMENA[0]) / 150, (q.Y - JIMENA[1] + 14) / 46) + (noise(q.X + 300, q.Y + 300, 14, 41) - 0.5) * 0.8
            q.put(q.flat(s < 1), CHAR, value=0.44 + (noise(q.X + 300, q.Y * 1.3 + 300, 5, 4) - 0.5) * 0.5 + np.clip(s, 0, 1) * 0.1, sep=False, cast=0)
        p.val[dark] -= np.where(p.mat == water_k, 0.10, 0.19)[dark]
        images.append(q.image(False)[:, :, :3])
    return images, wet, way, d


def stamp(p, a, x, y):
    """Pega una imagen ya pintada buscando su color en las rampas."""
    for c in np.unique(a[a[:, :, 3] > 0][:, :3], axis=0):
        for colors in (DIRT, LEAF, STONE):
            if tuple(int(q) for q in c) in colors:
                if colors not in p.ramps:
                    p.ramps.append(colors)
                ys, xs = np.where((a[:, :, :3] == c).all(2) & (a[:, :, 3] > 0))
                p.mat[ys + y, xs + x], p.val[ys + y, xs + x] = p.ramps.index(colors), colors.index(tuple(int(q) for q in c)) / 5 + 0.1
                break


WHEEL = (1424, 270)
PATCH = (JIMENA[0] - 210, JIMENA[1] - 110, JIMENA[0] + 250, JIMENA[1] + 90)


def tufts_sheet():
    """Tres matas por cuatro inclinaciones del viento."""
    sheet = np.zeros((3 * 20, 4 * 18, 4), np.uint8)
    for k in range(3):
        for lean in range(4):
            p, r = Piece(-6, -12, 6, 1.34, S), np.random.default_rng(20 + k)
            for _ in range(7 + k):
                b, h, a = float(r.normal(0, 2.0)), float(r.uniform(5, 9.5)), float(r.normal(0, 0.28)) + (lean - 0.7) * 0.22
                limb(p, [(b, 0.6), (b + a * h * 0.3, -h * 0.55), (b + a * h, -h)], (1.5, 1.2, 0.7), GRASS, value=0.44 + float(r.uniform(0, 0.36)), sep=False, cast=0.12)
            a = p.image(False); sheet[k * 20:k * 20 + a.shape[0], lean * 18:lean * 18 + a.shape[1]] = a
    return sheet


def wheel_sheet():
    got = [finish_fixed(obra.wheel(k)) for k in range(6)]
    return np.concatenate([a for a, _ in got], 1), got[0][1]


def finish_fixed(p):
    return p.image(), (round(-p.left * p.S), round(-p.top * p.S))


def rows(wet):
    """El mapa de casillas que leen las reglas."""
    grid = [["."] * COLS for _ in range(ROWS)]
    for y in range(ROWS):
        for x in range(COLS):
            if x < 2 or x > COLS - 3 or y < 3 or y > ROWS - 4:
                grid[y][x] = "T"
            if cells(wet, x * CW, y * CH, x * CW + CW, y * CH + CH).mean() > 0.30:
                grid[y][x] = "W"
    for name, _, _, _, box_, more in PIECES:
        if box_ and (not more or name in ("molino", "molino_roto", "jimena", "quemada")):
            for y in range(box_[1], box_[3] + 1):
                for x in range(box_[0], box_[2] + 1):
                    grid[y][x] = "R" if name in HOUSES else "X"
    for x, y, _ in INNER:
        grid[y][x] = "T"
    for y in (22, 23):
        for x in (41, 42, 43):
            grid[y][x] = "O"
    for x in (43, 44):
        grid[10][x] = "W"
    return ["".join(r) for r in grid]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = {n: (n, f, a) for n, (f, *a), *_ in PIECES} | {n: (n, f, a) for n, (f, *a) in CLASSES.items()} | {"huerto%d" % s: ("huerto%d" % s, campo.garden, (s,)) for _, s in GARDENS}
    with ProcessPoolExecutor(10) as pool:
        art = dict(pool.map(draw, jobs.values()))
        art["noria"] = wheel_sheet()
        trees = [(k, x, y, {}) for x, y, k in forest()] + [(k, (x + 0.5) * CW, (y + 0.82) * CH, {}) for x, y, k in INNER]
        g = np.random.default_rng(5)
        for y in np.arange(20, 470, 26):  # juncos a los lados del río
            for s in (-1, 1):
                if g.random() < 0.55 and not (230 < y < 300 and s < 0):
                    trees.append(("j%d" % int(g.integers(2)), river_x(float(y)) + s * (40 + float(g.uniform(-3, 4))) if y < 340 else 1400 + float(y) % 97, float(y), {}))
        trees = [t for t in trees if not (t[0][0] == "j" and t[2] >= 340)]
    (img, charred), wet, way, d = ground(art, trees)
    Image.fromarray(img).save(OUT / "suelo.png")
    x0, y0 = round(PATCH[0] * S), round(PATCH[1] * S)
    Image.fromarray(charred).save(OUT / "suelo_quemado.png")
    Image.fromarray(np.where(wet, 255, 0).astype(np.uint8)).save(OUT / "agua.png")
    Image.fromarray(tufts_sheet(), "RGBA").save(OUT / "matas.png")
    for name, (a, _) in art.items():
        if not name.startswith("huerto"):
            Image.fromarray(a, "RGBA").save(OUT / f"{name}.png")
    px = lambda v: round(v * S)
    pieces = [dict(img=n, x=px(x), y=px(y), ax=art[n][1][0], ay=art[n][1][1], **more, **({"door": DOORS[n]} if n in DOORS else {}), **({"house": True} if n in HOUSES else {})) for n, _, x, y, _, more in PIECES] + [dict(img=n, x=px(x), y=px(y), ax=art[n][1][0], ay=art[n][1][1]) for n, x, y, _ in trees]
    pieces.append(dict(img="noria", x=px(WHEEL[0]), y=px(WHEEL[1]), ax=art["noria"][1][0], ay=art["noria"][1][1], frames=6))
    r = np.random.default_rng(77); tufts = []
    while len(tufts) < 620:
        x, y = float(r.uniform(60, W - 60)), float(r.uniform(100, H - 60))
        a, b = int(y * S), int(x * S)
        if way[a, b] > 1.18 and d[a, b] > 52:
            tufts.append([px(x), px(y), int(r.integers(3))])
    lamp = lambda o, x, y, radius, power, **more: dict(x=px(o[0] + x), y=px(o[1] + y), radius=radius, power=power, **more)
    lamps = [lamp(HOME, 53, -30, 150, 0.9), lamp(HOME, -32, -30, 110, 0.6), lamp(TAVERN, -16, -34, 170, 0.9), lamp(TAVERN, 25, -34, 170, 0.9), lamp(TAVERN, -84, -30, 130, 0.55), lamp(TAVERN, 90, -30, 130, 0.55),
             lamp(MILL, -23, -34, 150, 0.8, unless="pelea"), lamp(JIMENA, -48, -28, 120, 0.7, unless="robo"), lamp(JIMENA, 64, -28, 100, 0.5, unless="robo"), lamp(at(18.5, 15.9), 47, -48, 120, 0.7, event="buhonera")]
    # charcos de luz en el suelo, delante de puertas y ventanas
    for o, xs, more in ((HOME, (53, -32), {}), (TAVERN, (-112, -54, 4, 62, 126), {}), (MILL, (-46,), {"unless": "pelea"}), (JIMENA, (-48, 8, 60), {"unless": "robo"})):
        lamps += [lamp(o, x, 17, 78, 0.62, **more) for x in xs]
    smokes = [lamp(HOME, -48, -194, 0, 0), lamp(TAVERN, -96, -262, 0, 0), lamp(JIMENA, 50, -180, 0, 0, unless="robo"), lamp(JIMENA, -40, -8, 0, 0, **{"if": "robo"}), lamp(JIMENA, 16, -6, 0, 0, **{"if": "robo"})]
    data = dict(size=[px(W), px(H)], pieces=pieces, tufts=tufts, lamps=lamps, smokes=smokes, patches=[{"img": "suelo_quemado", "x": x0, "y": y0, "if": "robo"}])
    (OUT / "aldea.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    got = rows(wet)
    blocks = [dict(cells=[[x, y] for y in range(b[1], b[3] + 1) for x in range(b[0], b[2] + 1)], **more) for n, _, _, _, b, more in PIECES if b and more and n in ("carro", "tendedero")]
    text = json.dumps(dict(map=got), ensure_ascii=False, indent=1)[:-2] + ',\n "blocks": ' + json.dumps(blocks) + "\n}\n"
    (ROOT / "data/mapa_aldea.json").write_text(text, encoding="utf8", newline="\n")
    for robo in (False, True):  # el mapa pequeño, según lo que haya pasado
        for fight in (False, True):
            small = sheet(None, data, {k for k, on in (("robo", robo), ("pelea", fight)) if on})
            small.resize((216, round(216 * H / W)), Image.LANCZOS).save(OUT / ("mini%s%s.png" % ("_robo" * robo, "_pelea" * fight)))
    return data


def sheet(path, data, flags=frozenset()):
    """Composición rápida para mirarla sin abrir el juego."""
    im = Image.open(OUT / "suelo.png").convert("RGBA")
    for q in data["patches"]:
        if q["if"] in flags:
            im.paste(Image.open(OUT / (q["img"] + ".png")), (q["x"], q["y"]))
    for q in sorted(data["pieces"], key=lambda q: q["y"]):
        if q.get("if", "") not in {"", *flags} or q.get("unless") in flags or q.get("event"):
            continue
        a = np.asarray(Image.open(OUT / (q["img"] + ".png"))).copy()
        for k, c in enumerate(FIRE[1:]):  # de día los cristales están apagados, como en pieza.gdshader
            a[(a[:, :, :3] == c).all(2), :3] = (107, 120, 128) if k else (61, 71, 84)
        a = Image.fromarray(a, "RGBA")
        if "frames" in q:
            a = a.crop((0, 0, a.width // q["frames"], a.height))
        im.paste(a, (q["x"] - q["ax"], q["y"] - q["ay"]), a)
    im = im.convert("RGB")
    if path:
        im.save(path)
    return im


if __name__ == "__main__":
    data = main()
    if len(sys.argv) > 1:
        sheet(sys.argv[1], data)
