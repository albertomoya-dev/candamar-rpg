"""Árboles y objetos sueltos de la aldea. El (0, 0) es el punto donde se apoyan."""
import math
import numpy as np
from pieza import *
from obra import *


def trunk(p, x, top, wide, seed, roots=1.0):
    k = wide / 9
    q = blob(p, [(x - 4.5 * k, top), (x + 3.5 * k, top), (x + 4.5 * k, -24), (x + 6 * k, -8), (x + 13 * k * roots, 1), (x + 4 * k, -0.5), (x - 1 * k, 2), (x - 6 * k, -0.5), (x - 13 * k * roots, 1.5), (x - 7.5 * k, -8), (x - 5.5 * k, -26)], WOOD, 5 * k, lift=-0.02)
    bark = noise(q.X * 1.2 + 500, q.Y * 0.16 + 90, 2.4, seed)
    q.mod(bark > 0.64, -0.2); q.mod(bark < 0.30, 0.14)


def tree(seed=0, size=1.0, colors=LEAF):
    """Árbol de copa redonda; seed cambia cómo se reparte la copa."""
    r = np.random.default_rng(seed + 200)
    p = Piece(-64, -142, 64, 8, S)
    h = -58 * size
    for s in (-1, 1):
        limb(p, [(s * 1.5, h + 24 * size), (s * 23 * size, h - 2 * size)], (5, 2.4), WOOD, lift=-0.1)
    trunk(p, 0, h, 9 * size, 40 + seed)
    base = [(16, -86, 23), (-24, -84, 23), (-4, -104, 26), (32, -68, 16), (-36, -66, 16), (4, -66, 20)]
    for k, (x, y, q) in enumerate(sorted(base, key=lambda b: b[1])):
        leaves(p, (x + float(r.uniform(-5, 5))) * size, (y + float(r.uniform(-4, 4))) * size, q * size * float(r.uniform(0.92, 1.1)), seed * 20 + k + 100, colors, 0.07 if y < -90 else 0.0)
    return p


def dead(seed=0, size=1.0):
    """Árbol seco: tronco y ramas peladas."""
    r = np.random.default_rng(seed + 900)
    p = Piece(-56, -128, 56, 8, S)
    def branch(x, y, a, long, wide, depth):
        bend = a + float(r.uniform(-0.35, 0.35))
        m = (x + math.cos(a) * long * 0.5, y - math.sin(a) * long * 0.5)
        e = (m[0] + math.cos(bend) * long * 0.5, m[1] - math.sin(bend) * long * 0.5)
        limb(p, [(x, y), m, e], (wide, wide * 0.72, max(1.1, wide * 0.4)), FUR, lift=-0.08, cast=0.12)
        if depth:
            for s in (-1, 1):
                q, t = (m, 0.8) if s < 0 else (e, 0.5)
                branch(*q, bend + s * t * float(r.uniform(0.7, 1.2)), long * float(r.uniform(0.5, 0.72)), wide * 0.55, depth - 1)
    top = -46 * size
    for a, long, wide in ((2.45, 40, 6), (0.75, 42, 6), (1.65, 46, 6.5)):
        branch(0, top + 8, a, long * size, wide * size, 2)
    trunk(p, 0, top, 9 * size, 70 + seed)
    return p


def pine(seed=0, size=1.0):
    p = Piece(-40, -140, 40, 8, S)
    trunk(p, 0, -40 * size, 7 * size, 60 + seed, 0.7)
    for k in range(5):  # de abajo arriba: cada falda tapa a la anterior
        y, half = (-16 - k * 20) * size, (31 - k * 5.4) * size
        q = Window(p, -half - 6, y - 36 * size, half + 6, y + 10)
        t = (y - q.Y) / (32 * size)
        edge = (noise(q.X + 500 + seed * 9, q.Y + 500, 5, 70 + k) - 0.5) * 9 + np.sin(q.X * 0.9 + seed) * 1.6
        m = (abs(q.X) < half * (1 - np.clip(t, 0, 1)) ** 0.85 + edge * 0.5) & (q.Y < y + 3 + edge * 0.5 - abs(q.X) * -0.10) & (t < 1)
        v = 0.44 - q.X / half * 0.16 + np.clip(t, 0, 1) * 0.10 + (noise(q.X * 1.1 + 500, q.Y * 0.5 + 500, 2.6, 80 + k) - 0.5) * 0.6 - np.where(q.Y > y - 2, 0.14, 0)
        q.put(q.flat(m), PINE, value=v, cast=0.2)
    return p


def oak():
    """El roble viejo: enorme, torcido y con la tierra hundida entre las raíces."""
    p = Piece(-128, -236, 128, 22, S)
    for a, b, c, w in (((-10, -92), (-46, -122), (-78, -140), (17, 10, 5)), ((12, -96), (48, -128), (84, -146), (16, 10, 5)), ((0, -100), (4, -140), (-8, -176), (16, 10, 5)), ((-6, -84), (-52, -92), (-88, -92), (11, 7, 4))):
        q = limb(p, [a, b, c], w, WOOD, lift=-0.06)
    for k, (x, y, q) in enumerate(((-4, -196, 36), (-54, -176, 34), (52, -180, 36), (-92, -140, 30), (94, -148, 30), (20, -160, 30), (-36, -146, 28), (64, -134, 26), (-100, -104, 19), (104, -118, 19), (6, -124, 27), (-64, -116, 20))):
        leaves(p, x, y, q, 500 + k, LEAF, 0.06 if y < -170 else -0.03)
    q = blob(p, [(-17, -104), (16, -108), (21, -66), (25, -34), (34, -14), (60, 2), (76, 12), (48, 9), (30, 3), (18, 12), (4, 6), (-10, 15), (-20, 5), (-40, 13), (-72, 9), (-52, -2), (-34, -14), (-27, -36), (-23, -68)], WOOD, 13, lift=0.0)
    bark = noise(q.X * 0.9 + np.sin(q.Y * 0.05) * 6 + 500, q.Y * 0.12 + 90, 3.0, 90)
    q.mod(bark > 0.60, -0.2); q.mod(bark < 0.33, 0.14); q.mod((noise(q.X + 500, q.Y + 500, 16, 92) > 0.6) & (q.X < 6), 0.05)
    moss = (noise(q.X + 500, q.Y * 0.6 + 500, 9, 93) + (-q.X) * 0.005 + (q.Y + 40) * 0.002 + (noise(q.X + 500, q.Y + 500, 2.5, 95) - 0.5) * 0.3 > 0.74) & q.last
    q.put(q.flat(moss), MOSS, value=q.val + 0.06 + (noise(q.X + 500, q.Y + 500, 3, 94) - 0.5) * 0.25, sep=False, cast=0)
    for x, y, a in ((-3, -66, 6.5),):  # el hueco de una rama que ya no está
        oval(p, x, y, a + 2, a * 1.35 + 2, WOOD, lift=0.1); oval(p, x, y, a, a * 1.35, NIGHT, value=0.1, cast=0)
    for k, (x, y, q) in enumerate(((-16, -112, 20), (12, -114, 22), (-2, -104, 13))):  # la copa tapa el final del tronco
        leaves(p, x, y, q, 560 + k, LEAF, -0.02)
    for k, x in enumerate((-60, -34, 34, 52)):  # algunas ramas bajas por delante
        leaves(p, x * 1.3, -112 - (k % 2) * 8, 17, 540 + k, LEAF, 0.02)
    return p


def bush(seed=0, flowers=False):
    p = Piece(-26, -30, 26, 6, S)
    for k, (x, y, q) in enumerate(((7, -10, 11), (-8, -9, 11.5), (0, -6, 9))):
        leaves(p, x, y, q, 600 + seed * 7 + k, LEAF, 0.05)
    if flowers:
        g = np.random.default_rng(seed)
        for _ in range(9):
            oval(p, float(g.uniform(-14, 14)), float(g.uniform(-17, -4)), 1.5, 1.4, (ROSE, LILAC, BONE)[seed % 3], lift=0.12, sep=False, cast=0.1)
    return p


def rock(seed=0):
    p = Piece(-20, -22, 20, 6, S); g = np.random.default_rng(seed + 7)
    for x, y, a in ((0, 0, 11), (9, 1.5, 6), (-9, 1, 4.5))[:2 + seed % 2]:
        f = [(x - a, y), (x - a * 0.85, y - a * float(g.uniform(0.6, 0.9))), (x - a * 0.2, y - a * float(g.uniform(1.0, 1.3))), (x + a * 0.6, y - a * 0.95), (x + a, y - a * 0.3), (x + a * 0.8, y + 1)]
        q = blob(p, f, STONE, a * 0.5, lift=0.08)
        q.put(q.flat(q.last & (noise(q.X + 500, q.Y + 500, 6, seed + 3) > 0.62) & (q.Y < y - a * 0.3)), LEAF, value=0.5, sep=False, cast=0)
    return p


def well():
    """Pozo de la plaza, con su tejadillo y el cubo."""
    p = Piece(-36, -88, 36, 10, S)
    for s in (-1, 1):
        timber(p, (s * 19, -72), (s * 19.6, -12), 4.6, 20 + s)
    timber(p, (-21, -50), (21, -50), 5, 25); limb(p, [(21, -50), (27, -50), (27, -43)], (1.8,) * 3, IRON, lift=-0.1)
    for x in (-3, 0, 3):
        limb(p, [(x, -53), (x + 1, -47)], (2, 2), SACK, sep=False)
    limb(p, [(0, -48), (0, -28)], (1.2, 1.2), SACK)
    oval(p, 0, -17, 25, 9, STONE, lift=0.1); oval(p, 0, -17, 18.5, 6, NIGHT, value=0.08, cast=0)
    blob(p, [(-5, -30), (5, -30), (4, -20), (-4, -20)], WOOD, 2.5, False); limb(p, [(-5, -27), (5, -27)], (1.5, 1.5), IRON)
    q = Window(p, -28, -24, 28, 8)
    rim = np.sqrt(np.clip(1 - (q.X / 25) ** 2, 0, 1)) * 9
    front = (q.Y > -17 + rim - 1.5) & (q.Y < 0 + rim * 0.55 - 1) & (abs(q.X) < 25)
    q.put(q.flat(front), STONE, value=0.1)
    for row in range(3):
        for k in range(-4, 4):
            x0 = k * 7.2 + (row % 2) * 3.6
            c = math.sqrt(max(0, 1 - min(1, abs((x0 + 3.6) / 25)) ** 2)) * 8
            tile(p, max(-24.5, x0), -15 + row * 5.4 + c - 1, min(24.5, x0 + 7), -9.8 + row * 5.4 + c - 1, STONE, 0.52 - x0 * 0.008 + (k * 7 + row * 3) % 5 * 0.03, k * 3 + row + 30, 1.4)
    inside = lambda X, Y: (Y > -86) & (Y < -64) & (abs(X) < 30 + (Y + 64) * 0.35)
    shingles(p, inside, -32, 32, -86, -66, lambda x: np.asarray(x) * 0.0, 33, tall=7)
    timber(p, (-24, -86), (24, -86), 4, 35, 0.08)
    weeds(p, -25, 26, np.random.default_rng(3), 5)
    return p


def cart():
    """El carro de la buhonera: toldo de paños cosidos, cacharros y cordones."""
    p = Piece(-58, -92, 58, 12, S)
    for x in (-31, 31):
        oval(p, x, -13, 15, 15, WOOD, lift=-0.05); oval(p, x, -13, 11.5, 11.5, NIGHT, value=0.2, cast=0)
        for k in range(4):
            a = k * math.pi / 4 + 0.2
            limb(p, [(x - math.cos(a) * 12, -13 - math.sin(a) * 12), (x + math.cos(a) * 12, -13 + math.sin(a) * 12)], (2.2, 2.2), WOOD, lift=0.02)
        oval(p, x, -13, 3.4, 3.4, IRON)
    boards(p, -46, -40, 46, -20, 41, 0.52); timber(p, (-49, -40), (49, -40), 5, 42, 0.1); timber(p, (-48, -20), (48, -20), 4, 43)
    for x in (-42, 42):
        timber(p, (x, -76), (x, -38), 3.6, 44 + (x > 0))
    for k, c in enumerate((LILAC, OCHRE, ROSE, PLUM, LILAC, OCHRE)):  # toldo
        x0 = -48 + k * 16
        q = blob(p, [(x0, -84 + abs(k - 2.5)), (x0 + 16.5, -84 + abs(k - 1.5)), (x0 + 17, -66), (x0 + 12, -62), (x0 + 4, -62.5), (x0 - 1, -66)], c, 3.5, False, lift=0.04, cast=0.1)
        q.fold([(x0 + 8, -82), (x0 + 8.4, -64)], 1.1, 0.16)
    q = Window(p, -46, -64, 46, -41); q.val[(q.Y < -56) & (q.mat >= 0)] -= 0.16
    for x, c in ((-34, IRON), (-25, IRON), (-15, GOLD)):  # cacharros colgados
        limb(p, [(x, -64), (x, -57)], (0.9, 0.9), SACK, sep=False); oval(p, x, -53, 4, 4.4, c)
    for x, c in ((18, ROSE), (23, BLUE), (28, OCHRE), (33, LILAC)):  # cordones
        limb(p, [(x, -64), (x + 0.6, -48)], (2.2, 1.8), c)
    sack(p, -32, -38, 7); sack(p, 30, -38, 6.5)
    for x, c in ((-13, BLUE), (-4, CRIMSON), (5, MOSS)):
        blob(p, [(x - 4, -48), (x + 4, -48), (x + 4.4, -40), (x - 4.4, -40)], c, 1.6)
    oval(p, 15, -43, 4.4, 3, STONE, lift=0.05)
    lantern(p, 47, -56, -5)
    return p


def fence(cells=2, seed=1, broken=False):
    w = cells * 32
    p = Piece(-w / 2 - 6, -34, w / 2 + 6, 6, S); g = np.random.default_rng(seed)
    for y in (-20, -9):
        ends = (-w / 2 - 3, w / 2 + 3)
        if broken:  # un tramo con el travesaño caído
            x = -w / 2 + 32 * (cells // 2)
            timber(p, (ends[0], y), (x + 2, y + 0.6), 3.6, seed * 3 + int(-y)); ends = (x + 32, w / 2 + 3)
            timber(p, (x + 1, y + 0.6), (x + 27, -1 + (y + 9) * 0.2), 3.4, seed * 5 + int(-y), -0.04)
        if ends[0] < ends[1] - 8:
            timber(p, (ends[0], y + float(g.uniform(-1, 1))), (ends[1], y + float(g.uniform(-1.5, 1.5))), 3.6, seed * 3 + int(-y))
    for k in range(cells + 1):
        x = -w / 2 + k * 32; lean = 5 if broken and k == cells // 2 + 1 else float(g.uniform(-1, 1))
        timber(p, (x + lean, -28 - float(g.uniform(0, 3))), (x, 1), 4.8, seed + k * 5)
    return p


def post(cells=2, seed=2):
    """Valla vertical: se ve de canto."""
    h = cells * 24
    p = Piece(-6, -h - 32, 6, 5, S)
    for k in range(cells + 1):
        timber(p, (0, -h + k * 24 - 27), (0.5, -h + k * 24 + 1), 4.8, seed + k * 3)
        if k < cells:
            for y in (-20, -9):
                timber(p, (0.4, -h + k * 24 + y), (0.4, -h + k * 24 + y + 25), 3.0, seed + k, -0.05)
    return p


def clothes():
    """El tendedero de Jimena."""
    p = Piece(-56, -66, 56, 6, S)
    for x in (-48, 48):
        timber(p, (x, -58), (x, 1), 4.6, int(x) % 9 + 3)
    limb(p, [(-48, -54), (0, -49), (48, -54)], (1.1, 1.1, 1.1), SACK)
    for x, w, h, c in ((-38, 17, 26, LINEN), (-15, 13, 20, BLUE), (3, 20, 29, LINEN), (28, 14, 22, ROSE)):
        q = blob(p, [(x, -51), (x + w, -51), (x + w + 1, -51 + h * 0.6), (x + w, -51 + h), (x + w * 0.5, -51 + h - 1.5), (x, -51 + h + 1), (x - 1, -51 + h * 0.5)], c, 2.6, False, lift=0.04)
        for k in (0.3, 0.68):
            q.fold([(x + w * k, -50), (x + w * k + 1, -52 + h)], 1.2, 0.18)
    return p


def bench():
    p = Piece(-26, -26, 26, 6, S)
    for x in (-18, 18):
        timber(p, (x, -10), (x, 2), 4.4, int(x) % 7 + 2)
    timber(p, (-23, -12), (23, -11.4), 6.5, 31, 0.08)
    return p


def woodpile():
    p = Piece(-28, -34, 28, 6, S)
    for row in range(4):
        for k in range(5 - row):
            x, y = -20 + k * 10 + row * 5, -5 - row * 7.6
            oval(p, x, y, 5.2, 4.8, WOOD, lift=-0.12); q = oval(p, x, y, 4.0, 3.6, TABLE, lift=0.02, sep=False, cast=0)
            q.mod(abs(np.hypot(q.X - x, q.Y - y) - 2.2) < 0.5, -0.16)
    return p


def crate():
    p = Piece(-16, -30, 16, 6, S)
    boards(p, -12, -20, 12, 0, 21, 0.56); blob(p, [(-12, -27), (12, -27), (13, -19.5), (-13, -19.5)], WOOD, 1, False, lift=0.2)
    timber(p, (-12, -18), (12, -18), 3, 5, 0.08); timber(p, (-12, -2), (12, -2), 3, 6, 0.04)
    return p


def hay():
    p = Piece(-26, -34, 26, 6, S)
    q = blob(p, [(-20, 0), (-19, -12), (-11, -24), (2, -29), (13, -22), (20, -10), (21, 0), (0, 3)], STRAW, 9, lift=0.06)
    v = noise(q.X * 1.3 + q.Y * 0.5 + 500, q.Y * 0.4 + 90, 1.8, 12); q.mod(v > 0.6, 0.18); q.mod(v < 0.36, -0.2)
    return p


def signpost():
    p = Piece(-26, -56, 26, 6, S)
    timber(p, (0, -50), (0.6, 2), 5, 14)
    for y, s in ((-44, 1), (-32, -1)):
        blob(p, [(-16 * s, y - 4.5), (13 * s, y - 4.5), (20 * s, y), (13 * s, y + 4.5), (-16 * s, y + 4.5)], TABLE, 1.2, False, lift=-0.04)
        for k in range(4):
            limb(p, [(s * (-10 + k * 5.5), y), (s * (-7.5 + k * 5.5), y)], (1.5, 1.5), WOOD, value=0.1, sep=False, cast=0)
    return p


def stump():
    p = Piece(-20, -22, 20, 8, S)
    trunk(p, 0, -12, 15, 30, 0.75)
    q = oval(p, 0, -13, 9.5, 4.2, TABLE, lift=0.05); q.mod(abs(np.hypot(q.X, (q.Y + 13) * 2.2) - 5) < 0.6, -0.18)
    return p


def garden(seed=1):
    """Dos caballones con coles; va pintado en el suelo."""
    p = Piece(-50, -18, 50, 18, S); g = np.random.default_rng(seed)
    for k, y in enumerate((-8, 1, 10)):
        q = Window(p, -50, y - 8, 50, y + 8)
        bed = ((q.X / 45) ** 4 + ((q.Y - y) / 3.9) ** 2 + (noise(q.X + 500, q.Y + 500, 5, 71 + k) - 0.5) * 0.7) < 1
        q.put(q.flat(bed), DIRT, value=0.42 - (q.Y - y) * 0.06 + (noise(q.X + 500, q.Y + 500, 3, 72) - 0.5) * 0.2, sep=False, cast=0)
        for x in np.arange(-38 + k * 4, 42, 11.5):
            if g.random() < 0.88:
                a = float(g.uniform(3.0, 4.3)); x = float(x)
                for s, o in ((-1, 0), (1, 0), (0, 0.5)):
                    oval(p, x + s * a * 0.62, y - 1.6 + o, a * 0.72, a * 0.6, LEAF, lift=0.06 - 0.1 * (s > 0), cast=0.1)
                oval(p, x, y - 2.2, a * 0.5, a * 0.45, LEAF, lift=0.26, sep=False, cast=0)
    return p


def reeds(seed=0):
    p = Piece(-16, -34, 16, 5, S); g = np.random.default_rng(seed + 50)
    for k in range(9):
        x = float(g.uniform(-10, 10)); h = float(g.uniform(14, 27)); a = float(g.normal(0, 3))
        limb(p, [(x, 1), (x + a * 0.3, -h * 0.6), (x + a, -h)], (1.7, 1.3, 0.8), LEAF, lift=float(g.uniform(-0.1, 0.12)), sep=False, cast=0.1)
        if k % 3 == 0:
            limb(p, [(x + a * 0.8, -h - 1), (x + a, -h - 6)], (2.6, 2.4), LEATHER, sep=True)
    return p


def hen(pose=0, white=False):
    """Gallina de perfil: 0 y 1, mira; 2, picotea."""
    p = Piece(-13, -20, 13, 4, S); c = LINEN if white else LEATHER
    for x in (-1.5, 2):
        limb(p, [(x, -4), (x + 0.4, 0), (x + 2, 0.3)], (1.1, 1.0, 0.9), GOLD, sep=False)
    blob(p, [(-9, -12.5), (-5, -9.5), (1, -10.6), (5.5, -9), (5, -4.6), (0, -2.8), (-5, -4.4), (-8, -8)], c, 3, lift=0.08)
    limb(p, [(-7, -9), (-10, -13.5)], (4, 2), c, lift=0.0 if white else -0.14)
    blob(p, [(-4, -8.4), (2, -8.2), (1, -5), (-3, -4.8)], c, 1.6, lift=-0.06)
    hx, hy = ((6.0, -14.4), (6.0, -13.8), (9.0, -3.6))[pose]
    limb(p, [(4, -8.5), (hx, hy)], (5, 3.6), c, lift=0.08)
    oval(p, hx + 0.3, hy - 0.4, 2.3, 2.2, c, lift=0.12, sep=False)
    oval(p, hx - 0.2, hy - 2.9, 1.6, 1.1, CRIMSON, lift=0.05, sep=False); oval(p, hx + 1.9, hy + 2.0, 0.9, 1.2, CRIMSON, sep=False, cast=0)
    limb(p, [(hx + 2, hy), (hx + 4, hy + 0.5)], (1.5, 0.8), GOLD, sep=False, cast=0); oval(p, hx + 0.9, hy - 0.6, 0.5, 0.5, NIGHT, value=0.05, sep=False, cast=0)
    return p
