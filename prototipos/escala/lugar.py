"""El molino y la esquina de casa de la muestra, de 284×240 unidades cada uno."""
import math
import numpy as np
from pieza import *

W, H = 284, 240


def tile(p, x0, y0, x1, y1, colors, tone, seed, soft=0.9, rough=0.5, bevel=0.2, grain=0.10):
    """Pieza suelta (piedra, tabla, teja) con esquinas gastadas; pinta solo su trozo para ir deprisa."""
    a, b = max(0, int((x0 - p.left) * p.S)), min(p.X.shape[1], math.ceil((x1 - p.left) * p.S))
    c, d = max(0, int((y0 - p.top) * p.S)), min(p.X.shape[0], math.ceil((y1 - p.top) * p.S))
    if a >= b or c >= d:
        return
    X, Y = p.X[c:d, a:b], p.Y[c:d, a:b]
    wob = (noise(X + seed * 7.3, Y + seed * 3.1, 3.0, 11, 1) - 0.5) * rough * 2
    l, r, t, u = X - x0 + wob, x1 - X + wob, Y - y0 + wob, y1 - Y + wob
    edge = np.minimum(np.minimum(l, r), np.minimum(t, u))
    corner = np.minimum(np.minimum(l + t, l + u), np.minimum(r + t, r + u))
    m = (edge > 0.15) & (corner > soft)
    v = tone + np.where((t < 1.1) | (l < 0.9), bevel, 0) - np.where((u < 1.2) | (r < 1.0), bevel, 0) + (noise(X + seed * 5.7, Y * 1.6 + seed, 3.4, 23) - 0.5) * grain * 3
    if colors not in p.ramps:
        p.ramps.append(colors)
    p.mat[c:d, a:b][m] = p.ramps.index(colors); p.val[c:d, a:b][m] = v[m]


def back(p, x0, y0, x1, y1, colors, tone=0.05):
    m = (p.X >= x0) & (p.X < x1) & (p.Y >= y0) & (p.Y < y1)
    p.put(p.flat(m), colors, value=tone, sep=False, cast=0)
    return m


def stones(p, x0, y0, x1, y1, seed, colors=STONE, tone=0.48, big=8.0):
    """Muro de piedras de tamaños distintos: pocas grandes y cuñas pequeñas entre ellas."""
    r = np.random.default_rng(seed)
    back(p, x0, y0, x1, y1, colors, 0.04)
    y, k = y0, seed * 100
    while y < y1 - 1:
        tall = min(float(r.uniform(big * 0.62, big * 1.0)), y1 - y)
        if y1 - y - tall < big * 0.4:
            tall = y1 - y
        x = x0 - float(r.uniform(0, 7))
        while x < x1:
            wide = float(r.choice([0.9, 1.3, 1.7, 2.1], p=[0.25, 0.35, 0.27, 0.13])) * big * 0.85
            t = tone + float(r.choice([-0.18, 0, 0, 0.04, 0.17])) + (noise(np.array([x]), np.array([y]), 40, 5)[0] - 0.5) * 0.3
            lo, hi = max(x, x0), min(x + wide, x1)
            k += 1
            if hi - lo > 1.5:
                if wide < big and tall > big * 0.7 and r.random() < 0.6:  # dos pequeñas, una sobre otra
                    cut = y + tall * float(r.uniform(0.4, 0.6))
                    tile(p, lo, y, hi - 0.25, cut, colors, t, k, 1.5); tile(p, lo, cut, hi - 0.25, y + tall, colors, t - 0.06, k + 0.5, 1.5)
                else:
                    tile(p, lo, y, hi - 0.25, y + tall - 0.1, colors, t, k, 2.1)
            x += wide
        y += tall


def timber(p, a, b, wide, seed=1, lift=0.0, cast=0.2):
    """Viga algo torcida: cara clara arriba o a la izquierda, veta larga y grietas."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    long = math.hypot(dx, dy); ux, uy = dx / long, dy / long
    along, across = (p.X - a[0]) * ux + (p.Y - a[1]) * uy, -(p.X - a[0]) * uy + (p.Y - a[1]) * ux
    bow = np.sin(along / long * 3.0) * 0.7 + (noise(along, along * 0, 9, seed, 1) - 0.5) * 0.9
    c = across - bow
    m = (along >= 0) & (along <= long) & (abs(c) <= wide / 2)
    lit = c if abs(dx) > abs(dy) else -c * (1 if dy > 0 else -1)  # la luz viene de arriba a la izquierda
    lit = lit * 2 / wide
    v = 0.50 - lit * 0.22 + np.where(lit < -0.62, 0.15, 0) - np.where(lit > 0.62, 0.14, 0)
    vein = noise(along * 0.22 + seed * 9, c * 1.5, 1.7, seed + 40)
    v = v - np.where(vein > 0.66, 0.2, 0) + np.where(vein < 0.30, 0.1, 0)
    p.put(p.flat(m), WOOD, value=v + lift, cast=cast)


def boards_wall(p, x0, y0, x1, y1, seed):
    r = np.random.default_rng(seed)
    back(p, x0, y0, x1, y1, WOOD, 0.04)
    x, k = x0, 0
    while x < x1:
        wide = float(r.uniform(8, 14)); t = 0.34 + float(r.choice([-0.10, 0, 0.03, 0.10]))
        hi = min(x + wide, x1); k += 1
        m = (p.X >= x) & (p.X < hi - 0.9) & (p.Y >= y0) & (p.Y < y1 - float(r.choice([0, 0, 0, 1.5])))
        vein = noise((p.X + k * 13) * 1.1, p.Y * 0.13, 1.8, seed + k % 5)
        knot = np.hypot((p.X - x - wide * 0.45) * 1.3, p.Y - float(r.uniform(y0 + 8, y1 - 8)))
        v = t - np.where(vein > 0.66, 0.16, 0) + np.where(vein < 0.28, 0.10, 0) + np.where(p.X < x + 1.0, 0.16, 0) - np.where(p.X > hi - 1.9, 0.10, 0)
        if r.random() < 0.45:
            v = v - np.where(knot < 1.3, 0.35, np.where(knot < 2.4, 0.14, 0))
        v = v - np.clip((y0 + 12 - p.Y) / 12, 0, 1) * 0.22
        p.put(p.flat(m), WOOD, value=v, sep=False, cast=0)
        for y in (y0 + 7, y1 - 4):
            p.put(p.flat((abs(p.X - (x + hi) / 2) < 0.55) & (abs(p.Y - y) < 0.55)), IRON, value=0.3, sep=False, cast=0)
        x = hi


def floor_boards(p, x0, y0, x1, y1, seed):
    """Tablas largas y tranquilas: el detalle, en las juntas."""
    r = np.random.default_rng(seed)
    back(p, x0, y0, x1, y1, WOOD, 0.08)
    y, k = y0, 0
    while y < y1:
        tall, x = 11.5, x0 - float(r.uniform(0, 90))
        while x < x1:
            long = float(r.uniform(85, 130)); k += 1
            t = 0.46 + float(r.choice([-0.05, 0, 0, 0.05]))
            a, b = max(x, x0), min(x + long, x1)
            if b > a:
                m = (p.X >= a) & (p.X < b - 0.8) & (p.Y >= y) & (p.Y < y + tall - 0.9)
                vein = noise(p.X * 0.10 + k * 17, (p.Y + k * 5) * 1.0, 1.9, seed + k % 4)
                v = t - np.where(vein > 0.72, 0.10, 0) + np.where(vein < 0.22, 0.07, 0) + np.where(p.Y < y + 0.95, 0.12, 0) - np.where(p.Y > y + tall - 1.8, 0.07, 0)
                p.put(p.flat(m), WOOD, value=v, sep=False, cast=0)
                for px in (a + 2.5, b - 3.5):
                    for py in (y + 3, y + 7.5):
                        p.put(p.flat((abs(p.X - px) < 0.55) & (abs(p.Y - py) < 0.55)), WOOD, value=0.05, sep=False, cast=0)
            x += long
        y += tall


def ground_shadow(p, x, y, rx, ry, amount=0.2):
    p.val[((p.X - x) / rx) ** 2 + ((p.Y - y) / ry) ** 2 <= 1] -= amount


def sack(p, x, y, r, seed, tied=True):
    pts = [(x - r * 0.35, y - r * 1.75), (x + r * 0.35, y - r * 1.75), (x + r * 0.75, y - r * 1.25), (x + r * 1.02, y - r * 0.55), (x + r * 0.95, y - 0.6), (x + r * 0.4, y), (x - r * 0.5, y), (x - r * 1.0, y - 0.9), (x - r * 1.0, y - r * 0.6), (x - r * 0.7, y - r * 1.3)]
    p.put(p.blob(pts, r * 0.75), SACK)
    for k, (a, b) in enumerate((((-0.25, -1.6), (-0.62, -0.55)), ((0.05, -1.6), (0.12, -0.45)), ((0.3, -1.6), (0.66, -0.7)))):
        p.fold([(x + a[0] * r, y + a[1] * r), (x + (a[0] + b[0]) / 2 * r - 0.4, y - r), (x + b[0] * r, y + b[1] * r)], 1.3, 0.2)
    p.fold([(x - r * 0.9, y - r * 0.42), (x - r * 0.1, y - r * 0.22), (x + r * 0.7, y - r * 0.34)], 1.0, 0.16)
    if tied:
        p.put(p.blob([(x - r * 0.45, y - r * 2.1), (x - r * 0.1, y - r * 1.95), (x + r * 0.4, y - r * 2.15), (x + r * 0.28, y - r * 1.72), (x - r * 0.28, y - r * 1.72)], 1.2), SACK, lift=0.05)
        p.put(p.limb([(x - r * 0.36, y - r * 1.72), (x + r * 0.36, y - r * 1.72)], (1.5, 1.5)), LEATHER)


def table(p, x, y, w=46, d=18):
    """Mesa vista desde arriba: tablero con canto grueso, patas, y lo que dejaron encima."""
    ground_shadow(p, x + w / 2 + 2, y + d + 14, w * 0.56, 6, 0.26)
    for px in (x + 3.5, x + w - 7.5):
        p.put(p.blob([(px, y + d), (px + 4.2, y + d), (px + 3.7, y + d + 14), (px + 0.4, y + d + 14)], 1.5, False), TABLE, lift=-0.05)
    p.put(p.limb([(x + 6, y + d + 9), (x + w - 6, y + d + 9)], (2.2, 2.2)), TABLE, lift=-0.18)
    shape = p.blob([(x + 1.5, y), (x + w - 1.5, y), (x + w, y + d), (x, y + d)], 0.9, False)
    n = noise(p.X * 0.16, p.Y * 1.1, 1.8, 77)
    plank = np.floor((p.Y - y) / (d / 3.0))
    v = 0.66 + (plank % 2) * 0.05 - np.where(n > 0.68, 0.14, 0) + np.where(n < 0.26, 0.08, 0) - np.where(((p.Y - y) % (d / 3.0)) > d / 3.0 - 0.9, 0.38, 0) + np.where(p.Y < y + 1, 0.15, 0)
    p.put(shape, TABLE, value=v)
    for a, b, c in ((9, 12, 3), (30, 5, 4), (33, 13, 3)):  # cortes de cuchillo
        p.fold([(x + a, y + b), (x + a + c, y + b + 1.2)], 0.5, 0.3)
    edge = p.blob([(x - 0.4, y + d), (x + w + 0.4, y + d), (x + w + 0.2, y + d + 5.0), (x - 0.2, y + d + 5.0)], 0.9, False)
    p.put(edge, TABLE, value=0.42 - (p.Y - y - d) * 0.05 + np.where(p.Y < y + d + 1, 0.3, 0) - np.where(noise(p.X * 0.3, p.Y, 2, 8) > 0.66, 0.14, 0))

    def jug(jx, jy):
        p.put(p.limb([(jx + 2.0, jy - 4.2), (jx + 4.0, jy - 3.1), (jx + 2.2, jy - 1.6)], (1.1, 1.1, 1.1)), IRON, lift=-0.1)
        p.put(p.blob([(jx - 2.0, jy - 5.6), (jx + 2.0, jy - 5.6), (jx + 2.5, jy - 2.4), (jx + 2.0, jy), (jx - 2.0, jy), (jx - 2.5, jy - 2.4)], 1.8), IRON)
        p.put(p.oval(jx, jy - 5.5, 1.9, 0.85), CRIMSON, value=0.15, sep=False, cast=0)
    jug(x + 9, y + 8); jug(x + 37, y + 15)
    p.put(p.oval(x + 20, y + 11.5, 4.7, 2.7), BONE, lift=-0.16); p.put(p.oval(x + 20, y + 11.1, 3.1, 1.6), BONE, value=0.34, sep=False, cast=0)
    p.put(p.blob([(x + 18, y + 10.6), (x + 21, y + 9.4), (x + 22, y + 11), (x + 20, y + 12)], 1.0), LEATHER, sep=False)
    p.put(p.oval(x + 29, y + 7.6, 2.5, 1.3), IRON, lift=-0.1)  # vela
    p.put(p.blob([(x + 27.8, y + 1.2), (x + 30.2, y + 1.2), (x + 30.4, y + 7.2), (x + 27.6, y + 7.2)], 1.1, False), BONE)
    p.put(p.blob([(x + 29, y - 3.4), (x + 30.1, y - 0.6), (x + 29, y + 0.9), (x + 27.9, y - 0.6)], 0.9), FIRE, value=0.75, glow=True, sep=False, cast=0)
    for cx, cy in ((13, 14.5), (15.6, 15.2), (14.4, 13.2)):
        p.put(p.oval(x + cx, y + cy, 1.1, 0.8), GOLD, lift=0.05, cast=0.1, sep=p.S > 1.2)


def lantern(p, x, y, arm=9):
    p.put(p.limb([(x + arm, y - 12), (x - 0.6, y - 12), (x, y - 10.5)], (1.9, 1.6, 1.4)), IRON, lift=-0.1)
    p.put(p.limb([(x + arm, y - 6.5), (x + arm * 0.35, y - 11.6)], (1.3, 1.1)), IRON, lift=-0.15)
    p.put(p.limb([(x, y - 11), (x, y - 5)], (0.9, 0.9)), IRON, lift=-0.1, sep=False)
    p.put(p.blob([(x - 3, y - 2.6), (x, y - 5.6), (x + 3, y - 2.6)], 1.2, False), IRON, lift=-0.08)
    p.put(p.blob([(x - 2.7, y - 2.6), (x + 2.7, y - 2.6), (x + 2.4, y + 4), (x - 2.4, y + 4)], 0.8, False), FIRE, value=0.55 + np.where(np.hypot((p.X - x) * 1.1, p.Y - y - 0.9) < 2.0, 0.3, 0), glow=True)
    p.put(p.flat((abs(p.X - x) < 0.45) & (p.Y > y - 2.6) & (p.Y < y + 4)), IRON, value=0.15, sep=False, cast=0)
    p.put(p.blob([(x - 3.2, y + 3.8), (x + 3.2, y + 3.8), (x + 3, y + 5.6), (x - 3, y + 5.6)], 0.8, False), IRON, lift=-0.08)


def mill(S):
    p = Piece(0, 0, W, H, S)
    floor_boards(p, 0, 88, W, H, 3)
    # harina en manchas grandes, no salpicada
    flour = noise(p.X, p.Y * 1.5, 46, 14) + (noise(p.X, p.Y, 5, 15) - 0.5) * 0.16
    p.last = p.Y > 92
    p.put(p.flat((p.Y > 94) & (flour > 0.66)), SACK, value=p.val * 0.62 + 0.08, sep=False, cast=0); p.mod(flour > 0.74, 0.14)
    boards_wall(p, 0, 4, W, 58, 6)
    stones(p, 0, 60, W, 88, 2, big=9.0)
    p.val[(p.Y >= 88) & (p.Y < 92.5)] -= 0.24  # sombra al pie del muro
    timber(p, (0, 59), (W, 58.4), 5.5, 4); timber(p, (0, 3.2), (W, 3.0), 7, 7, -0.06)
    for x in (22, 206):
        timber(p, (x, 2), (x + 1.2, 88), 8.5, int(x)); timber(p, (x + 5, 24), (x + 20, 6), 4, int(x) + 1, -0.03)
    # ventana con dos tablas clavadas
    p.put(p.blob([(98, 16), (134, 16), (134, 47), (98, 47)], 1, False), WOOD, lift=-0.1)
    p.put(p.blob([(101, 19), (131, 19), (131, 44), (101, 44)], 1, False), GLASS, value=0.84 - (p.Y - 19) * 0.016 + np.where(noise(p.X + p.Y, p.Y * 0.3, 5, 3) > 0.62, 0.14, 0), cast=0)
    timber(p, (116, 17), (116, 46), 2.4, 3); timber(p, (100, 31.5), (132, 31.5), 2.2, 5)
    timber(p, (94, 49), (138, 49), 3.8, 9, 0.06); timber(p, (93, 23), (139, 27.5), 5.2, 12, 0.02); timber(p, (95, 41), (137, 37), 5.0, 13)
    for x, y in ((96.5, 23.5), (135.5, 27.2), (98, 40.8), (134, 37.3)):
        p.put(p.oval(x, y, 0.9, 0.9), IRON, lift=0.1, sep=False, cast=0)
    # estante con cedazos y una ristra
    timber(p, (150, 36), (196, 36.4), 3.2, 21, 0.04)
    for x, r, h in ((158, 6, 8), (171, 5, 5.5), (186, 6.5, 10)):
        p.put(p.blob([(x - r, 34.2 - h), (x + r, 34.2 - h), (x + r, 34.4), (x - r, 34.4)], 2.4, False), SACK, lift=-0.05); p.put(p.oval(x, 34.2 - h, r, 1.9), SACK, lift=0.12, cast=0); p.put(p.oval(x, 34.2 - h, r - 1.3, 1.0), NIGHT, value=0.15, sep=False, cast=0)
    lantern(p, 222, 32, -12)
    # sacos
    ground_shadow(p, 62, 110, 34, 7, 0.24)
    sack(p, 62, 100, 10.5, 1); sack(p, 46, 110, 12, 2); sack(p, 76, 111, 12, 3)
    p.put(p.blob([(83, 104), (86, 107), (88, 112.5), (96, 114), (88, 116), (78, 115), (82, 110)], 2.2), BONE, lift=-0.1)
    table(p, 150, 128)
    return p


def shingles(p, inside, x0, x1, y0, y1, sag, seed, tall=8.0):
    """Tejas de madera en hiladas que se tapan; de abajo arriba para que cada una pise a la siguiente."""
    r = np.random.default_rng(seed)
    back_m = inside(p.X, p.Y)
    p.put(p.flat(back_m), ROOF, value=0.05, sep=False, cast=0)
    rows = int((y1 - y0) / tall) + 1
    for k in reversed(range(rows)):
        x = x0 - float(r.uniform(0, 8)); y = y0 + k * tall
        while x < x1:
            wide = float(r.uniform(6.5, 11)); drop = float(r.choice([0, 0, 0, 0.8, 1.6])); base = y + sag(x + wide / 2)
            zone = noise(np.array([x]), np.array([y]), 38, seed + 2)[0]
            t = 0.45 + (zone - 0.5) * 0.45 + float(r.normal(0, 0.022)) - 0.10 * k / rows
            a, b = max(0, int((x - p.left) * p.S)), min(p.X.shape[1], math.ceil((x + wide - p.left) * p.S))
            c, d = max(0, int((base - p.top) * p.S)), min(p.X.shape[0], math.ceil((base + tall + drop + 1.5 - p.top) * p.S))
            gone = r.random() < 0.025
            if a < b and c < d and not gone:
                X, Y = p.X[c:d, a:b], p.Y[c:d, a:b]
                u = (X - x) / wide * 2 - 1
                low = base + tall + drop - np.maximum(0, abs(u) - 0.55) ** 2 * 7
                m = (X >= x + 0.1) & (X < x + wide - 0.55) & (Y < low) & back_m[c:d, a:b]
                vein = noise((X + x * 3) * 1.2, Y * 0.2, 1.8, seed + 6)
                v = t - u * 0.10 - np.where(Y < base + 2.2, 0.20, 0) + np.where(Y > low - 1.15, 0.10, 0) - np.where(vein > 0.68, 0.14, 0)
                moss = noise(X, Y, 44, seed + 9) + (noise(X, Y, 4, seed + 10) - 0.5) * 0.22 + (Y - 40) * 0.0016
                g = m & (moss > 0.66) & (Y > base + 2.2)
                for hit, colors, vv in ((m, ROOF, v), (g, MOSS, v + 0.05)):
                    if colors not in p.ramps:
                        p.ramps.append(colors)
                    p.mat[c:d, a:b][hit] = p.ramps.index(colors); p.val[c:d, a:b][hit] = vv[hit]
                under = (X >= x) & (X < x + wide) & (Y >= low) & (Y < low + 1.2) & back_m[c:d, a:b]
                p.val[c:d, a:b][under] -= 0.3
            x += wide


def tuft(p, x, y, r, colors=GRASS, lift=0.1, tall=5.0):
    for k in range(int(r.integers(4, 7))):
        a = float(r.normal(0, 0.5)); h = tall * float(r.uniform(0.6, 1.1)); bx = x + float(r.normal(0, 1.4))
        m, _, _ = p.limb([(bx, y), (bx + a * h * 0.35, y - h * 0.6), (bx + a * h * 0.9, y - h)], (1.35, 1.0, 0.6))
        p.put(p.flat(m), colors, value=0.38 + lift + (y - p.Y) / h * 0.32, sep=False, cast=0.1 if k == 0 else 0)


def leaves(p, x, y, q, seed, colors=MOSS, lift=0.0):
    """Masa de hojas: borde mordido y racimos con luz arriba."""
    edge = noise(p.X, p.Y, 4.5, seed) * 0.62 + noise(p.X, p.Y, 2.0, seed + 3) * 0.28
    nx, ny = (p.X - x) / q, (p.Y - y) / (q * 0.78)
    m = np.hypot(nx, ny) + (edge - 0.45) * 0.9 < 1
    clump = noise(p.X, p.Y * 1.2, 3.6, seed + 6) - 0.5; leaf = noise(p.X + p.Y * 0.6, p.Y * 1.5, 1.5, seed + 7, 1) - 0.5
    p.put(p.flat(m), colors, value=0.40 - nx * 0.10 - ny * 0.24 + clump * 0.55 + leaf * 0.34 + lift, cast=0.16)


def tree(p, x, y):
    ground_shadow(p, x + 4, y + 1, 26, 6, 0.16)
    for a, b, w in (((x - 2, y - 44), (x - 22, y - 74), (5, 2)), ((x + 1, y - 40), (x + 20, y - 70), (5, 2))):
        p.put(p.limb([a, b], w), WOOD, lift=-0.1)
    p.put(p.blob([(x - 4.5, y - 62), (x + 3.5, y - 62), (x + 4.5, y - 24), (x + 6, y - 8), (x + 13, y + 1), (x + 4, y - 0.5), (x - 1, y + 2), (x - 6, y - 0.5), (x - 13, y + 1.5), (x - 7.5, y - 8), (x - 5.5, y - 26)], 5), WOOD, lift=-0.06)
    bark = noise(p.X * 1.2, p.Y * 0.16, 2.4, 44)
    p.mod(bark > 0.64, -0.2); p.mod(bark < 0.30, 0.14)
    for dx, dy, q in ((16, -86, 22), (-24, -84, 22), (-4, -102, 26), (30, -68, 14), (-34, -66, 14), (4, -74, 17)):
        leaves(p, x + dx, y + dy, q, int(100 + dx), GRASS if dy < -90 else MOSS, -0.06)


def house(S):
    p, r = Piece(0, 0, W, H, S), np.random.default_rng(12)
    # suelo: hierba por masas, camino hundido hacia la puerta
    n, f = noise(p.X, p.Y * 1.4, 44, 3), noise(p.X, p.Y * 1.3, 7, 4)
    p.put(p.flat(p.X > -1), GRASS, value=0.36 + (n - 0.5) * 0.55 + (f - 0.5) * 0.22, sep=False, cast=0)
    way = np.array(spline([(216, 160), (214, 182), (196, 200), (150, 212), (80, 216), (-10, 210)], False))
    d = np.min([np.hypot(p.X - a, (p.Y - b) * 1.5) for a, b in way], axis=0) + (noise(p.X, p.Y, 8, 6) - 0.5) * 9
    p.put(p.flat(d < 15), DIRT, value=0.56 + (n - 0.5) * 0.24 + (noise(p.X * 0.5, p.Y, 5, 8) - 0.5) * 0.24 - np.where(d > 13, 0.2, 0), sep=False, cast=0)
    for s in (-4.5, 4.5):  # rodadas
        rut = np.min([np.hypot(p.X - a, (p.Y - b - s * 0.75) * 1.6) for a, b in way], axis=0) + (noise(p.X, p.Y, 6, 9) - 0.5) * 3
        p.last = d < 12; p.mod(rut < 1.7, -0.15)
    for _ in range(26):
        x, y = float(r.uniform(0, W)), float(r.uniform(196, 222))
        if d[min(len(d) - 1, int(y * S)), min(d.shape[1] - 1, int(x * S))] < 12:
            p.put(p.oval(x, y, float(r.uniform(0.9, 2.2)), float(r.uniform(0.7, 1.3))), STONE, lift=-0.1, sep=S > 1.2)
    tree(p, 30, 158)
    for k, y in enumerate((184, 192)):  # huerto pobre: dos caballones y coles mustias
        bed = (((p.X - 40) / 36) ** 4 + ((p.Y - y) / 3.4) ** 2 + (noise(p.X, p.Y, 5, 71) - 0.5) * 0.7) < 1
        p.put(p.flat(bed), DIRT, value=0.34 - (p.Y - y) * 0.06 + (noise(p.X, p.Y, 3, 72) - 0.5) * 0.2, sep=False, cast=0.14)
        for x in np.arange(12 + k * 6, 72, 12.5):
            if r.random() < 0.8:
                q = float(r.uniform(2.6, 3.8)); x = float(x)
                for s, o in ((-1, 0), (1, 0), (0, 0.5)):
                    p.put(p.oval(x + s * q * 0.62, y - 1.6 + o, q * 0.72, q * 0.6), MOSS, lift=0.04 - 0.1 * (s > 0), sep=S > 1.2, cast=0.1)
                p.put(p.oval(x, y - 2.2, q * 0.5, q * 0.45), MOSS, lift=0.2, sep=False, cast=0)
    # muro
    left, top, base = 86, 78, 164
    wall = (p.X >= left) & (p.Y >= top) & (p.Y < base)
    n, f = noise(p.X, p.Y, 24, 21), noise(p.X, p.Y, 5, 22)
    v = 0.62 + (n - 0.5) * 0.5 + (f - 0.5) * 0.16 - np.clip((p.Y - 130) / 40, 0, 1) * 0.2
    p.put(p.flat(wall), PLASTER, value=v, cast=0)
    crack = lambda pts: p.fold(pts, 0.55, 0.3)
    crack([(122, 92), (126, 101), (123, 108), (129, 118)]); crack([(262, 96), (258, 106), (263, 114)])
    # desconchones: se ve el barro y la caña
    for ox, oy, rx, ry in ((104, 138, 10, 9), (262, 132, 12, 7)):
        hole = ((p.X - ox) / rx) ** 2 + ((p.Y - oy) / ry) ** 2 + (noise(p.X, p.Y, 6, 31) - 0.5) * 1.7 < 0.8
        p.put(p.flat(shift(hole, 0, -1) & wall & ~hole), PLASTER, value=0.28, sep=False, cast=0); p.put(p.flat(shift(hole, 0, 1) & wall), PLASTER, value=0.9, sep=False, cast=0)
        p.put(p.flat(hole & wall), DIRT, value=0.40 + np.where((p.X + p.Y * 0.25) % 4.2 < 1.2, -0.25, 0.04) + np.where(p.Y % 6 < 1.0, 0.14, 0), cast=0)
    stones(p, left, 149, W, 166, 9, big=9.5)
    p.last = p.Y < 149
    # entramado, ninguna viga a escuadra
    timber(p, (left + 3.5, 76), (left + 2.6, 150), 8, 31); timber(p, (left, 147.5), (W, 148.6), 5.5, 32); timber(p, (left, 91), (W, 89.6), 4.6, 33)
    timber(p, (186, 76), (187.4, 148), 6.5, 34); timber(p, (248, 76), (246.8, 148), 6.5, 35); timber(p, (left + 8, 143), (left + 30, 95), 4.6, 36)
    # ventana con luz y contraventanas descolgadas
    p.put(p.blob([(139, 103), (169, 102.4), (169.4, 134), (139.4, 134)], 1.2, False), WOOD, lift=-0.14)
    p.put(p.blob([(142, 106), (166, 105.6), (166.3, 131), (142.3, 131)], 1, False), FIRE, value=0.66 + (p.Y - 118) * 0.006 - np.where(abs(p.X - 154) > 7.6 + np.sin(p.Y * 0.5) * 0.9, 0.24, 0) - np.where((abs(p.X - 158) < 2.2) & (p.Y > 122) | (np.hypot(p.X - 158, p.Y - 120.5) < 1.9), 0.42, 0), glow=True, cast=0)
    m = (abs(p.X - 154) < 0.9) | (abs(p.Y - 118) < 0.9)
    p.put(p.flat(m & (p.X > 142) & (p.X < 166) & (p.Y > 105.8) & (p.Y < 131)), WOOD, value=0.16, sep=False, cast=0)
    for x0, tilt in ((124.5, 0.0), (171.5, 0.07)):
        q = [(x0, 103 + tilt * 10), (x0 + 12.5, 103 + tilt * 30), (x0 + 12.5 - tilt * 30, 133 + tilt * 45), (x0 - tilt * 30, 133 + tilt * 25)]
        plank = np.floor((p.X - x0 + (p.Y - 103) * tilt) / 4.2)
        p.put(p.blob(q, 0.9, False), WOOD, value=0.48 + (plank % 2) * 0.08 - np.where(((p.X - x0 + (p.Y - 103) * tilt) % 4.2) > 3.4, 0.32, 0) - np.where(noise(p.X * 1.2, p.Y * 0.2, 1.8, 4) > 0.67, 0.12, 0))
        for y in (109, 127):
            p.put(p.limb([(x0 + 0.8 - (y - 103) * tilt, y), (x0 + 11.5 - (y - 103) * tilt, y + tilt * 12)], (2.0, 2.0)), WOOD, lift=-0.14, cast=0.1)
    timber(p, (135, 136.4), (173, 136.8), 4.2, 41, 0.06)
    # puerta con paño de luto
    p.put(p.blob([(198, 164), (198, 112), (203, 105.5), (216, 103.5), (229, 105.5), (234, 112), (234, 164)], 1.5, False), STONE, lift=-0.05)
    for k in range(7):
        p.last = (p.X < 202.5) | (p.X > 229.5); p.mod((abs(p.Y - 113 - k * 7.6) < 0.6) & (p.X > 198) & (p.X < 234), -0.3)
    plank = np.floor((p.X - 203) / 5.2)
    p.put(p.blob([(203, 164), (203, 114), (207, 109.5), (216, 108), (225, 109.5), (229, 114), (229, 164)], 1.4, False), WOOD, value=0.40 + (plank % 2) * 0.07 - np.where((p.X - 203) % 5.2 > 4.4, 0.3, 0) - np.where(noise(p.X * 1.1, p.Y * 0.16, 1.8, 14) > 0.66, 0.13, 0) + np.where((p.X - 203) % 5.2 < 0.8, 0.1, 0))
    for y in (119, 152):
        p.put(p.blob([(203.4, y), (219, y + 0.4), (222, y + 1.4), (219, y + 2.6), (203.4, y + 2.8)], 1.0, False), IRON, lift=-0.14)
    p.put(p.oval(225.6, 138, 1.6, 2.0), IRON); p.put(p.oval(225.6, 138.6, 0.7, 1.0), WOOD, value=0.1, sep=False, cast=0)
    p.put(p.blob([(209, 114), (223, 114.6), (222.4, 124), (221.8, 139), (219.6, 136), (217.2, 143), (214.6, 138.4), (212.2, 146), (210.2, 139)], 1.7, False), PLUM, lift=-0.02)
    for a, b in ((212, 212.6), (216, 215.4), (219.8, 219.4)):
        p.fold([(a, 116), (b, 139)], 1.2, 0.22)
    for x in (209.6, 222.4):
        p.put(p.oval(x, 115, 1.1, 1.1), IRON, lift=0.1)
    p.put(p.blob([(194, 162), (238, 162), (240, 168), (192, 168)], 1.6, False), STONE, lift=0.08)
    lantern(p, 241, 121, 7)
    # sombra del alero y tejado vencido
    sag = lambda x: 5.0 * math.sin(math.pi * np.clip((x - 66) / 260, 0, 1))
    eave = lambda X: 83 + 5.0 * np.sin(np.pi * np.clip((X - 66) / 260, 0, 1))
    shade = (p.Y < eave(p.X) + 9) & (p.Y > eave(p.X)) & (p.X >= left)
    p.val[shade] -= 0.34; p.val[(p.Y >= eave(p.X) + 9) & (p.Y < eave(p.X) + 11.5) & (p.X >= left)] -= 0.14
    roof = lambda X, Y: (Y < eave(X) + (noise(X, X * 0, 7, 51, 1) - 0.5) * 2.0) & (X > 84 - Y * 0.20)
    for x in range(78, W, 17):  # cabezas de las vigas bajo el alero
        timber(p, (x, eave(np.array(float(x))) - 2), (x, eave(np.array(float(x))) + 4.5), 4.4, x, -0.1, 0)
    p.put(p.flat((p.X >= left) & (p.Y > 72) & (p.Y < eave(p.X) + 1.5)), WOOD, value=0.08, sep=False, cast=0)
    shingles(p, roof, 60, W, -4, 81, sag, 5)
    edge = (p.Y < eave(p.X)) & (abs(p.X - (85.5 - p.Y * 0.20)) < 2.4)
    p.put(p.flat(edge), WOOD, value=0.5 + np.where(p.X < 84.8 - p.Y * 0.2, 0.2, -0.05) - np.where(noise(p.X, p.Y * 0.3, 2, 6) > 0.66, 0.15, 0))
    hole = ((p.X - 170) / 15) ** 2 + ((p.Y - 42) / 11) ** 2 + (noise(p.X, p.Y, 7, 61) - 0.5) * 1.5 < 0.75  # agujero con tablas
    p.put(p.flat(hole), NIGHT, value=0.08, cast=0)
    timber(p, (158, 30), (157, 54), 3, 62, -0.25, 0); timber(p, (178, 30), (179, 54), 3, 63, -0.25, 0)
    timber(p, (150, 35), (193, 41), 5.5, 64, 0.06); timber(p, (152, 49), (190, 45), 5.2, 65)
    # al pie del muro
    for x in np.arange(left + 2, W, 6.0):
        if not 190 < x < 242:
            tuft(p, float(x + r.normal(0, 2)), 168.5 + float(r.normal(0, 1)), r, tall=6)
    ground_shadow(p, 116, 172, 15, 4, 0.2)  # barril
    p.put(p.blob([(104, 146), (122, 146), (124.5, 157), (122.4, 171), (103.6, 171), (101.5, 157)], 7), WOOD)
    for k in range(1, 5):
        p.mod(abs(p.X - 103 - k * 4.0 - (p.X - 113) * 0.06) < 0.45, -0.28)
    for y in (150.5, 165.5):
        p.put(p.limb([(102.4, y), (113, y + 1.6), (123.6, y)], (2.0, 2.0, 2.0)), IRON, lift=-0.12, cast=0.08)
    p.put(p.oval(113, 146, 9.2, 2.9), WOOD, lift=0.04); p.put(p.oval(113, 146.2, 7.4, 1.9), GLASS, value=0.3 + np.where(p.X + p.Y < 255, 0.25, 0), sep=False, cast=0)
    # valla y arbusto a la izquierda
    for x, t in ((10, 0.5), (34, -0.8), (58, 0.3)):
        timber(p, (x + t, 148), (x, 176), 4.6, int(x) + 70); ground_shadow(p, x + 3, 176.5, 5, 1.6, 0.16)
    timber(p, (-4, 156), (64, 158.5), 3.6, 81); timber(p, (-4, 167), (60, 165), 3.6, 82)
    ground_shadow(p, 76, 177, 15, 3.5, 0.2)
    for x, y, q in ((80, 168, 9), (68, 170, 9.5), (75, 172, 8)):
        leaves(p, x, y, q, int(x), MOSS, 0.06)
    for _ in range(58):
        x, y = float(r.uniform(2, W)), float(r.uniform(172, 238))
        if d[min(len(d) - 1, int(y * S)), min(d.shape[1] - 1, int(x * S))] > 16:
            tuft(p, x, y, r, lift=float(r.uniform(-0.05, 0.14)), tall=float(r.uniform(3.5, 6)))
    return p
