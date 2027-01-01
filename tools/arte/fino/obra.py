"""Materiales y edificios de la aldea. Unidades del mundo (1,5 píxeles); el (0, 0) de cada pieza es el centro de su base."""
import math
import numpy as np
from pieza import *

S = 1.5


def tile(p, x0, y0, x1, y1, colors, tone, seed, soft=0.9, rough=0.5, bevel=0.2, grain=0.10):
    q = Window(p, x0, y0, x1, y1)
    if q.empty:
        return
    X, Y = q.X, q.Y
    wob = (noise(X + seed * 7.3, Y + seed * 3.1, 3.0, 11, 1) - 0.5) * rough * 2
    l, r, t, u = X - x0 + wob, x1 - X + wob, Y - y0 + wob, y1 - Y + wob
    edge = np.minimum(np.minimum(l, r), np.minimum(t, u))
    corner = np.minimum(np.minimum(l + t, l + u), np.minimum(r + t, r + u))
    v = tone + np.where((t < 1.1) | (l < 0.9), bevel, 0) - np.where((u < 1.2) | (r < 1.0), bevel, 0) + (noise(X + seed * 5.7, Y * 1.6 + seed, 3.4, 23) - 0.5) * grain * 3
    q.put(q.flat((edge > 0.15) & (corner > soft) & (q.mat >= 0)), colors, value=v, sep=False, cast=0)


def stones(p, x0, y0, x1, y1, seed, colors=STONE, tone=0.48, big=9.0):
    r = np.random.default_rng(seed)
    box(p, x0, y0, x1, y1, colors, 0.04, sep=False, cast=0)
    y, k = y0, seed * 100
    while y < y1 - 1:
        tall = min(float(r.uniform(big * 0.62, big)), y1 - y)
        if y1 - y - tall < big * 0.4:
            tall = y1 - y
        x = x0 - float(r.uniform(0, 7))
        while x < x1:
            wide = float(r.choice([0.9, 1.3, 1.7, 2.1], p=[0.25, 0.35, 0.27, 0.13])) * big * 0.85
            t = tone + float(r.choice([-0.16, 0, 0, 0.04, 0.16])) + (noise(np.array([x + 900]), np.array([y + 900]), 40, 5)[0] - 0.5) * 0.3
            lo, hi = max(x, x0), min(x + wide, x1)
            k += 1
            if hi - lo > 1.5:
                if wide < big and tall > big * 0.7 and r.random() < 0.6:
                    cut = y + tall * float(r.uniform(0.4, 0.6))
                    tile(p, lo, y, hi - 0.25, cut, colors, t, k, 1.5); tile(p, lo, cut, hi - 0.25, y + tall, colors, t - 0.06, k + 0.5, 1.5)
                else:
                    tile(p, lo, y, hi - 0.25, y + tall - 0.1, colors, t, k, 2.1)
            x += wide
        y += tall


def timber(p, a, b, wide, seed=1, lift=0.0, cast=0.2, colors=WOOD):
    q = around(p, [a, b], wide / 2 + 3)
    if q.empty:
        return
    dx, dy = b[0] - a[0], b[1] - a[1]
    long = math.hypot(dx, dy); ux, uy = dx / long, dy / long
    along, across = (q.X - a[0]) * ux + (q.Y - a[1]) * uy, -(q.X - a[0]) * uy + (q.Y - a[1]) * ux
    c = across - np.sin(along / long * 3.0) * 0.6 - (noise(along + 50, along * 0, 9, seed, 1) - 0.5) * 0.9
    m = (along >= 0) & (along <= long) & (abs(c) <= wide / 2)
    lit = (c if abs(dx) > abs(dy) else -c * (1 if dy > 0 else -1)) * 2 / wide
    v = 0.50 - lit * 0.22 + np.where(lit < -0.62, 0.15, 0) - np.where(lit > 0.62, 0.14, 0)
    vein = noise(along * 0.22 + seed * 9 + 50, c * 1.5 + 50, 1.7, seed % 50 + 40)
    v = v - np.where(vein > 0.66, 0.2, 0) + np.where(vein < 0.30, 0.1, 0)
    q.put(q.flat(m), colors, value=v + lift, cast=cast)


def boards(p, x0, y0, x1, y1, seed, tone=0.44, colors=WOOD):
    r = np.random.default_rng(seed)
    box(p, x0, y0, x1, y1, colors, 0.04, sep=False, cast=0)
    x, k = x0, 0
    while x < x1:
        wide = float(r.uniform(8, 13)); hi = min(x + wide, x1); k += 1
        t, end = tone + float(r.choice([-0.10, 0, 0.03, 0.10])), float(r.choice([0, 0, 0, 1.5]))

        def value(q, x=x, hi=hi, t=t, k=k):
            vein = noise((q.X + k * 13 + 500) * 1.1, q.Y * 0.13 + 50, 1.8, seed + k % 5)
            return t - np.where(vein > 0.66, 0.16, 0) + np.where(vein < 0.28, 0.10, 0) + np.where(q.X < x + 1.0, 0.16, 0) - np.where(q.X > hi - 1.9, 0.10, 0)
        box(p, x, y0, hi - 0.9, y1 - end, colors, value, sep=False, cast=0)
        for y in (y0 + 5, y1 - 4):
            oval(p, (x + hi) / 2, y, 0.7, 0.7, IRON, value=0.3, sep=False, cast=0)
        x = hi


def plaster(p, x0, y0, x1, y1, seed, holes=()):
    n = lambda q: 0.68 + (noise(q.X + 500, q.Y + 500, 24, seed) - 0.5) * 0.42 + (noise(q.X + 500, q.Y + 500, 5, seed + 1) - 0.5) * 0.14 - np.clip((q.Y - y1 + 30) / 40, 0, 1) * 0.16
    box(p, x0, y0, x1, y1, PLASTER, n, sep=False, cast=0)
    for ox, oy, rx, ry in holes:  # desconchones: se ven el barro y la caña
        q = Window(p, ox - rx * 1.6, oy - ry * 1.6, ox + rx * 1.6, oy + ry * 1.6)
        hole = ((q.X - ox) / rx) ** 2 + ((q.Y - oy) / ry) ** 2 + (noise(q.X + 500, q.Y + 500, 6, seed + 9) - 0.5) * 1.7 < 0.8
        hole &= (q.X > x0) & (q.X < x1) & (q.Y > y0) & (q.Y < y1)
        q.put(q.flat(shift(hole, 0, 1)), PLASTER, value=0.95, sep=False, cast=0)
        q.put(q.flat(hole), DIRT, value=0.40 + np.where((q.X + q.Y * 0.25) % 4.2 < 1.2, -0.25, 0.04) + np.where(q.Y % 6 < 1.0, 0.14, 0), cast=0)


# --- Tejados: 'inside' dice qué puntos son tejado; 'sag', cuánto cede la hilada en cada x ---

def shingles(p, inside, x0, x1, y0, y1, sag, seed, colors=ROOF, tall=8.0, moss=0.66, tone=0.50):
    r = np.random.default_rng(seed)
    q = Window(p, x0 - 3, y0 - 8, x1 + 3, y1 + 14)
    q.put(q.flat(inside(q.X, q.Y)), colors, value=0.05, sep=False, cast=0)
    rows = int((y1 - y0) / tall) + 1
    for k in reversed(range(rows)):
        x, y = x0 - float(r.uniform(0, 8)), y0 + k * tall
        while x < x1:
            wide = float(r.uniform(6.5, 11)); drop = float(r.choice([0, 0, 0, 0.8, 1.6])); base = y + sag(x + wide / 2)
            zone = noise(np.array([x + 500]), np.array([y + 500]), 38, seed + 2)[0]
            t = tone + (zone - 0.5) * 0.5 + float(r.normal(0, 0.03)) - 0.10 * k / rows
            w = Window(p, x, base, x + wide, base + tall + drop + 1.5)
            if not w.empty and r.random() > 0.02:
                X, Y = w.X, w.Y
                real = inside(X, Y)
                u = (X - x) / wide * 2 - 1
                low = base + tall + drop - np.maximum(0, abs(u) - 0.55) ** 2 * 7
                m = (X >= x + 0.1) & (X < x + wide - 0.55) & (Y < low) & real
                vein = noise((X + x * 3 + 2000) * 1.2, Y * 0.2 + 90, 1.8, seed + 6)
                v = t - u * 0.10 - np.where(Y < base + 2.2, 0.20, 0) + np.where(Y > low - 1.15, 0.12, 0) - np.where(vein > 0.68, 0.14, 0)
                green = noise(X + 500, Y + 500, 44, seed + 9) + (noise(X + 500, Y + 500, 4, seed + 10) - 0.5) * 0.22
                w.put(w.flat(m), colors, value=v, sep=False, cast=0)
                w.put(w.flat(m & (green > moss) & (Y > base + 2.2)), LEAF, value=v - 0.02, sep=False, cast=0)
                w.val[(Y >= low) & (Y < low + 1.2) & real] -= 0.3
            x += wide


def thatch(p, inside, x0, x1, y0, y1, sag, seed, colors=STRAW):
    """Paja por capas con el borde cortado a mano."""
    r = np.random.default_rng(seed)
    q = Window(p, x0 - 3, y0 - 8, x1 + 3, y1 + 16)
    real = inside(q.X, q.Y)
    q.put(q.flat(real), colors, value=0.2, sep=False, cast=0)
    bend = sag(q.X)
    layers = max(2, round((y1 - y0) / 21))
    step = (y1 - y0) / layers
    for k in reversed(range(layers)):
        top = y0 + k * step + bend
        low = top + step + 3.4 + (noise(q.X + 500, q.X * 0 + k * 9, 2.2, seed, 1) - 0.5) * 4.5 + (noise(q.X + 500, q.X * 0 + k * 5, 17, seed + 1, 1) - 0.5) * 5
        m = real & (q.Y >= top - 4) & (q.Y < low)
        straw = noise(q.X * 1.3 + 500 + k * 31, q.Y * 0.10 + 40, 1.7, seed + 3)
        t = (q.Y - top) / step
        v = 0.56 + (straw - 0.5) * 0.75 - t * 0.10 + np.where(q.Y > low - 2.0, 0.10, 0) + (noise(q.X + 500, q.Y + 500, 34, seed + 4) - 0.5) * 0.3
        under = real & (q.Y >= low) & (q.Y < low + 3.0)
        q.val[under] -= 0.28
        q.put(q.flat(m), colors, value=v, sep=False, cast=0)


def chimney(p, x, base, tall, seed):
    stones(p, x - 9, base - tall, x + 9, base, seed, big=7.5)
    q = Window(p, x - 10, base - tall, x + 10, base); q.val[(q.X > x + 4) & (q.X < x + 9)] -= 0.14
    blob(p, [(x - 11, base - tall - 4), (x + 11, base - tall - 4), (x + 11, base - tall + 1), (x - 11, base - tall + 1)], STONE, 1.2, False, lift=0.06)
    blob(p, [(x - 6, base - tall - 7.5), (x + 6, base - tall - 7.5), (x + 6.5, base - tall - 3.5), (x - 6.5, base - tall - 3.5)], ROOF, 1.5, False, lift=0.1)
    oval(p, x, base - tall - 7.2, 4.6, 1.2, NIGHT, value=0.1, sep=False, cast=0)
    blob(p, [(x - 11, base - 2.5), (x + 11, base - 2.5), (x + 12.5, base + 2.5), (x - 12.5, base + 2.5)], IRON, 1.2, False, lift=-0.26)


def roof(p, x0, x1, eave, height, seed, kind, over=14, slant=0.20, dip=5.0, colors=None, hole=None):
    """Faldón delantero del tejado: más ancho abajo, con alero en sombra, cabezas de viga y cumbrera."""
    top, l, r = eave - height, x0 - over, x1 + over
    wave = lambda X: dip * np.sin(np.pi * np.clip((X - l) / (r - l), 0, 1))
    edge = lambda X: eave + wave(X) + (noise(X + 500, X * 0, 7, seed, 1) - 0.5) * 2.0
    inside = lambda X, Y: (Y < edge(X)) & (Y > top + wave(X) * 0.5) & (X > l + (eave - Y) * slant) & (X < r - (eave - Y) * slant)
    q = Window(p, x0, eave - 4, x1, eave + 20)
    low = eave + wave(q.X)
    q.val[(q.Y >= low) & (q.Y < low + 10) & (q.mat >= 0)] -= 0.32; q.val[(q.Y >= low + 10) & (q.Y < low + 13) & (q.mat >= 0)] -= 0.14
    box(p, x0, eave - 8, x1, eave + 2, WOOD, 0.08, sep=False, cast=0)
    for x in np.arange(x0 + 7, x1, 17):
        y = eave + float(wave(np.array(float(x))))
        timber(p, (x, y - 3), (x, y + 4.5), 4.4, int(x) % 90 + 5, -0.1, 0)
    args = (p, inside, l, r, top, eave - 1, lambda x: dip * np.sin(np.pi * np.clip((np.asarray(x) - l) / (r - l), 0, 1)), seed)
    thatch(*args, colors=colors or STRAW) if kind == "paja" else shingles(*args, colors=colors or ROOF)
    if hole:  # hundido: se ve lo negro de dentro y las vigas partidas
        x, y, a, b = hole
        q = Window(p, x - a * 1.4, y - b * 1.4, x + a * 1.4, y + b * 1.4)
        e = np.hypot((q.X - x) / a, (q.Y - y) / b) + (noise(q.X + 500, q.Y + 500, 9, seed + 20) - 0.5) * 0.9
        q.val[(e < 1.12) & (q.mat >= 0)] -= 0.2
        q.put(q.flat((e < 1) & inside(q.X, q.Y)), NIGHT, value=0.08 + np.clip((q.Y - y) / b, 0, 1) * 0.16, sep=False, cast=0)
        for k, (u, v) in enumerate(((-0.5, 0.5), (0.05, -0.1), (0.55, 0.35))):
            timber(p, (x + u * a, y + b * 0.95), (x + u * a + 2, y - b * v), 4.2, seed + 30 + k, -0.04)
        timber(p, (x - a * 0.95, y + b * 0.15), (x + a * 0.5, y + b * 0.42), 3.6, seed + 35, 0.02)
    for s in (-1, 1):  # tablas de los lados
        a, b = ((l, eave + 1), (l + height * slant, top)) if s < 0 else ((r, eave + 1), (r - height * slant, top))
        timber(p, b, a, 5.0, seed + 3 + s, 0.05 if s < 0 else -0.06)
    timber(p, (l + height * slant - 3, top + 1), (r - height * slant + 3, top + 1), 6.5, seed + 9, 0.08)


# --- Huecos y adornos ---

def window(p, x, y, w=26, h=27, shutters=True, flowers=False, seed=4):
    """(x, y) es el centro del alféizar. De día el juego apaga los tonos de fuego y quedan como cristal."""
    t, l, r = y - h, x - w / 2, x + w / 2
    blob(p, [(l - 3, t - 3), (r + 3, t - 3.4), (r + 3.3, y + 2), (l - 2.7, y + 2)], WOOD, 1.2, False, lift=-0.14)
    box(p, l, t, r, y, FIRE, lambda q: 0.64 + (q.Y - y + h / 2) * 0.006 - np.where(abs(q.X - x) > w * 0.30 + np.sin(q.Y * 0.5) * 0.9, 0.22, 0), glow=True, cast=0)
    for a in ((x - 0.9, t, x + 0.9, y), (l, y - h * 0.52 - 0.9, r, y - h * 0.52 + 0.9)):
        box(p, *a, WOOD, 0.16, sep=False, cast=0)
    if shutters:
        for x0, tilt in ((l - 15.5, 0.0), (r + 4, 0.05 if seed % 2 else 0)):
            pts = [(x0, t - 1 + tilt * 10), (x0 + 11.5, t - 1 + tilt * 30), (x0 + 11.5 - tilt * 30, y + tilt * 45), (x0 - tilt * 30, y + tilt * 25)]
            q = around(p, pts, 3); u = (q.X - x0 + (q.Y - t) * tilt)
            q.put(q.blob(pts, 0.9, False), WOOD, value=0.52 + (np.floor(u / 3.9) % 2) * 0.08 - np.where(u % 3.9 > 3.1, 0.32, 0) - np.where(noise(q.X * 1.2 + 500, q.Y * 0.2 + 90, 1.8, seed) > 0.67, 0.12, 0))
            for k in (0.2, 0.78):
                yy = t + h * k
                limb(p, [(x0 + 0.8 - (yy - t) * tilt, yy), (x0 + 10.6 - (yy - t) * tilt, yy + tilt * 12)], (2.0, 2.0), WOOD, lift=-0.14, cast=0.1)
    timber(p, (l - 6, y + 3.4), (r + 6, y + 3.6), 4.2, seed + 41, 0.06)
    if flowers:
        box(p, l - 2, y + 1, r + 2, y + 7, WOOD, lambda q: 0.42 - np.where(q.Y > y + 5.4, 0.16, 0))
        g = np.random.default_rng(seed)
        for k in range(9):
            fx, fy = l + (k + 0.5) * w / 9, y - 0.5 - float(g.uniform(0, 3))
            oval(p, fx, fy + 1, 2.6, 2.2, LEAF, lift=0.02, sep=False)
            oval(p, fx + 0.4, fy - 1.0, 1.35, 1.25, (ROSE, LILAC, BONE)[k % 3], lift=0.12, sep=False, cast=0)


def door(p, x, base=0, w=26, h=54, cloth=True, arch=STONE, broken=False):
    l, r, t = x - w / 2, x + w / 2, base - h
    blob(p, [(l - 5, base), (l - 5, t + 2), (l, t - 4.5), (x, t - 6.5), (r, t - 4.5), (r + 5, t + 2), (r + 5, base)], arch, 1.5, False, lift=-0.03)
    for s in (-1, 1):
        for k in range(7):
            box(p, *((l - 5, t + 3 + k * 7.6, l - 0.4, t + 4.1 + k * 7.6) if s < 0 else (r + 0.4, t + 3 + k * 7.6, r + 5, t + 4.1 + k * 7.6)), arch, 0.12, sep=False, cast=0)
    pts = [(l, base), (l, t + 6), (l + 4, t + 1.5), (x, t), (r - 4, t + 1.5), (r, t + 6), (r, base)]
    if broken:
        blob(p, pts, NIGHT, 1.4, False, value=0.06)
        for a, b, wide in (((l + 2, base), (l + 4, t + 9), 5), ((l + 7, base), (l + 9, t + 30), 5), ((l + 1, base - 14), (r - 3, base - 3), 4.4), ((r - 3, t + 8), (r - 2, t + 24), 4)):
            timber(p, a, b, wide, int(abs(a[0])) % 40 + 7, 0.04)
    else:
        q = around(p, pts, 3); u = (q.X - l) % 5.2
        q.put(q.blob(pts, 1.4, False), WOOD, value=0.46 + (np.floor((q.X - l) / 5.2) % 2) * 0.07 - np.where(u > 4.4, 0.3, 0) - np.where(noise(q.X * 1.1 + 500, q.Y * 0.16 + 90, 1.8, 14) > 0.66, 0.13, 0) + np.where(u < 0.8, 0.1, 0))
        for y in (t + 11, base - 12):
            blob(p, [(l + 0.4, y), (r - 9, y + 0.4), (r - 6, y + 1.4), (r - 9, y + 2.6), (l + 0.4, y + 2.8)], IRON, 1.0, False, lift=-0.14)
        oval(p, r - 3.6, base - 25, 1.6, 2.0, IRON); oval(p, r - 3.6, base - 24.4, 0.7, 1.0, WOOD, value=0.1, sep=False, cast=0)
    if cloth and not broken:  # el luto por el rey
        q = blob(p, [(x - 7, t + 5), (x + 7, t + 5.6), (x + 6.4, t + 15), (x + 5.8, t + 30), (x + 3.6, t + 27), (x + 1.2, t + 34), (x - 1.4, t + 29.4), (x - 3.8, t + 37), (x - 5.8, t + 30)], PLUM, 1.7, False, lift=0.02)
        for a, b in ((-4, -3.4), (0, -0.6), (3.8, 3.4)):
            q.fold([(x + a, t + 7), (x + b, t + 30)], 1.2, 0.22)
        for s in (-6.4, 6.4):
            oval(p, x + s, t + 6, 1.1, 1.1, IRON, lift=0.1)
    blob(p, [(l - 9, base - 2), (r + 9, base - 2), (r + 11, base + 4.5), (l - 11, base + 4.5)], STONE, 1.6, False, lift=0.08)


def lantern(p, x, y, arm=9):
    limb(p, [(x + arm, y - 12), (x - 0.6, y - 12), (x, y - 10.5)], (1.9, 1.6, 1.4), IRON, lift=-0.1)
    limb(p, [(x + arm, y - 6.5), (x + arm * 0.35, y - 11.6)], (1.3, 1.1), IRON, lift=-0.15)
    limb(p, [(x, y - 11), (x, y - 5)], (0.9, 0.9), IRON, lift=-0.1, sep=False)
    blob(p, [(x - 3, y - 2.6), (x, y - 5.6), (x + 3, y - 2.6)], IRON, 1.2, False, lift=-0.08)
    q = around(p, [(x - 3, y - 3), (x + 3, y + 4)], 2)
    q.put(q.blob([(x - 2.7, y - 2.6), (x + 2.7, y - 2.6), (x + 2.4, y + 4), (x - 2.4, y + 4)], 0.8, False), FIRE, value=0.55 + np.where(np.hypot((q.X - x) * 1.1, q.Y - y - 0.9) < 2.0, 0.3, 0), glow=True)
    box(p, x - 0.45, y - 2.6, x + 0.45, y + 4, IRON, 0.15, sep=False, cast=0)
    blob(p, [(x - 3.2, y + 3.8), (x + 3.2, y + 3.8), (x + 3, y + 5.6), (x - 3, y + 5.6)], IRON, 0.8, False, lift=-0.08)


def barrel(p, x, y, s=1.0, open_=True):
    f = lambda pts: [(x + a * s, y + b * s) for a, b in pts]
    q = blob(p, f([(-9, -25), (9, -25), (11.5, -14), (9.4, 0), (-9.4, 0), (-11.5, -14)]), WOOD, 7 * s, lift=0.05)
    for k in range(1, 5):
        q.mod(abs(q.X - x + 10 * s - k * 4.0 * s - (q.X - x) * 0.06) < 0.45, -0.28)
    for b in (-20.5, -5.5):
        limb(p, f([(-10.6, b), (0, b + 1.6), (10.6, b)]), (2.0 * s,) * 3, IRON, lift=-0.12, cast=0.08)
    oval(p, x, y - 25 * s, 9.2 * s, 2.9 * s, WOOD, lift=0.06)
    if open_:
        q = oval(p, x, y - 24.8 * s, 7.4 * s, 1.9 * s, WATER, value=0.5, sep=False, cast=0); q.mod(q.X + q.Y < x + y - 25 * s, 0.25)


def sack(p, x, y, r, tied=True):
    f = lambda pts: [(x + a * r, y + b * r) for a, b in pts]
    q = blob(p, f([(-0.35, -1.75), (0.35, -1.75), (0.75, -1.25), (1.02, -0.55), (0.95, -0.05), (0.4, 0), (-0.5, 0), (-1.0, -0.08), (-1.0, -0.6), (-0.7, -1.3)]), SACK, r * 0.75, lift=0.04)
    for a, b in (((-0.25, -1.6), (-0.62, -0.55)), ((0.05, -1.6), (0.12, -0.45)), ((0.3, -1.6), (0.66, -0.7))):
        q.fold(f([a, ((a[0] + b[0]) / 2, -1), b]), 1.3, 0.2)
    if tied:
        blob(p, f([(-0.45, -2.1), (-0.1, -1.95), (0.4, -2.15), (0.28, -1.72), (-0.28, -1.72)]), SACK, 1.2, lift=0.08)
        limb(p, f([(-0.36, -1.72), (0.36, -1.72)]), (1.5, 1.5), LEATHER)


def tuft(p, x, y, r, colors=GRASS, lift=0.1, tall=5.0):
    for k in range(int(r.integers(4, 7))):
        a = float(r.normal(0, 0.5)); h = tall * float(r.uniform(0.6, 1.1)); bx = x + float(r.normal(0, 1.4))
        pts = [(bx, y), (bx + a * h * 0.35, y - h * 0.6), (bx + a * h * 0.9, y - h)]
        q = around(p, pts, 2.5)
        if not q.empty:
            q.put(q.flat(q.limb(pts, (1.35, 1.0, 0.6))[0]), colors, value=0.38 + lift + (y - q.Y) / h * 0.32, sep=False, cast=0.1 if k == 0 else 0)


def leaves(p, x, y, r, seed, colors=LEAF, lift=0.0, flat=0.78):
    """Masa de hojas: borde mordido y racimos con luz arriba."""
    q = Window(p, x - r * 1.5, y - r * 1.3, x + r * 1.5, y + r * 1.3)
    if q.empty:
        return
    X, Y = q.X + 900, q.Y + 900
    edge = noise(X, Y, 4.5, seed) * 0.62 + noise(X, Y, 2.0, seed + 3) * 0.28
    nx, ny = (q.X - x) / r, (q.Y - y) / (r * flat)
    clump = noise(X, Y * 1.2, 3.6, seed + 6) - 0.5; leaf = noise(X + Y * 0.6, Y * 1.5, 1.5, seed + 7, 1) - 0.5
    q.put(q.flat(np.hypot(nx, ny) + (edge - 0.45) * 0.9 < 1), colors, value=0.44 - nx * 0.12 - ny * 0.26 + clump * 0.55 + leaf * 0.34 + lift, cast=0.16)


def weeds(p, x0, x1, r, y=3.5, skip=()):
    """Hierba que tapa la junta entre el muro y el suelo."""
    for x in np.arange(x0, x1, 5.5):
        if not any(a < x < b for a, b in skip):
            tuft(p, float(x + r.normal(0, 2)), y + float(r.normal(0, 1)), r, tall=6)


# --- Edificios ---

def home():
    """Tu casa: pobre, torcida y de pie."""
    w, r = 92, np.random.default_rng(12)
    p = Piece(-w - 24, -200, w + 24, 12, S)
    plaster(p, -w, -84, w, 0, 21, ((-72, -26, 10, 9), (80, -32, 9, 7)))
    stones(p, -w, -16, w, 1, 9)
    for a, b, wide, k in (((-w + 3.5, -86), (-w + 2.6, -15), 8, 31), ((w - 3.5, -86), (w - 2.8, -15), 8, 37), ((-w, -17.5), (w, -16.4), 5.5, 32), ((-w, -74), (w, -75.4), 4.6, 33), ((8, -88), (9.4, -17), 6.5, 34), ((60, -88), (59, -17), 6.5, 35), ((-w + 8, -22), (-w + 28, -70), 4.6, 36)):
        timber(p, a, b, wide, k)
    window(p, -32, -34); door(p, 34); lantern(p, 53, -44, 7)
    roof(p, -w, w, -84, 84, 5, "teja")
    q = Window(p, 20, -150, 62, -105)  # agujero tapado con tablas
    hole = ((q.X + 46 - 90) / 15) ** 2 + ((q.Y + 126) / 11) ** 2 + (noise(q.X + 500, q.Y + 500, 7, 61) - 0.5) * 1.5 < 0.75
    q.put(q.flat(hole), NIGHT, value=0.08, cast=0)
    timber(p, (24, -133), (66, -127), 5.5, 64, 0.06); timber(p, (26, -119), (63, -123), 5.2, 65)
    chimney(p, -48, -142, 42, 71)
    weeds(p, -w + 2, w, r, skip=((10, 60),)); barrel(p, -76, 5)
    return p


def jimena():
    """La casa de Jimena: paja, flores, hilo y paños. Todo remendado y todo cuidado."""
    w, r = 90, np.random.default_rng(30)
    p = Piece(-w - 26, -186, w + 26, 14, S)
    plaster(p, -w, -78, w, 0, 50, ((-20, -22, 7, 6),))
    stones(p, -w, -14, w, 1, 19, big=8)
    for a, b, wide, k in (((-w + 3.5, -80), (-w + 3, -13), 7.5, 51), ((w - 3.5, -80), (w - 3, -13), 7.5, 52), ((-w, -15), (w, -14.6), 5, 53), ((-10, -80), (-9.4, -15), 6, 54), ((38, -80), (38.6, -15), 6, 55)):
        timber(p, a, b, wide, k)
    window(p, -48, -32, flowers=True, seed=5); window(p, 64, -34, 20, 24, shutters=False, flowers=True, seed=8); door(p, 14, h=52)
    roof(p, -w, w, -78, 76, 15, "paja", over=17, dip=3.5)
    chimney(p, 50, -130, 40, 72)
    # enredadera en la esquina
    for k in range(16):
        y = -8 - k * 4.6
        leaves(p, -w + 1 + 6 * math.sin(k * 0.9) + k * 0.3, y, 7.5 - k * 0.14, 300 + k, LEAF, 0.04)
        if k % 3 == 1:
            oval(p, -w + 3 + 5 * math.sin(k), y - 1, 1.6, 1.5, ROSE, lift=0.14, sep=False, cast=0.1)
    weeds(p, -w + 2, w, r, skip=((-10, 38),))
    for x, c in ((-66, ROSE), (-58, BONE), (-34, LILAC), (-27, ROSE), (54, LILAC), (62, ROSE), (72, BONE)):
        leaves(p, x, -2, 5.5, 330 + int(x), LEAF, 0.05)
        for dx, dy in ((-2, -3), (2, -5), (0.5, -1)):
            oval(p, x + dx, -2 + dy, 1.5, 1.4, c, lift=0.1, sep=False, cast=0.1)
    return p


def burnt():
    """Lo que queda de ella si robas el sello."""
    w, r = 90, np.random.default_rng(44)
    p = Piece(-w - 26, -112, w + 26, 14, S)
    for x0, x1, top in ((-w, -46, -58), (-46, -14, -34), (32, 62, -26), (62, w, -66)):  # paños de muro a medio caer
        q = Window(p, x0, top - 12, x1, 0)
        jag = top + (noise(q.X + 500, q.X * 0, 9, 45) - 0.5) * 22
        v = 0.50 + (noise(q.X + 500, q.Y + 500, 20, 46) - 0.5) * 0.4
        soot = noise(q.X + 500, q.Y * 0.6 + 500, 16, 47) - (q.Y - top) / 120 > 0.34
        q.put(q.flat(q.Y > jag), PLASTER, value=v, cast=0); q.put(q.flat((q.Y > jag) & soot), CHAR, value=v - 0.1, sep=False, cast=0)
    stones(p, -w, -14, w, 1, 19, big=8, tone=0.34)
    chimney(p, 50, -4, 86, 72)
    for a, b, wide, k in (((-w + 3.5, -78), (-w + 3, -4), 7, 51), ((-10, -62), (-8, -4), 6, 54), ((38, -92), (37, -4), 6, 55), ((w - 3.5, -74), (w - 3, -4), 7, 52), ((-84, -60), (-20, -6), 6, 57), ((66, -72), (8, -22), 6.5, 58), ((-50, -2), (24, -12), 6, 59)):
        timber(p, a, b, wide, k, -0.06, colors=CHAR)
    spots = sorted(((float(np.clip(r.normal((-58, 8, 60)[k % 3], 15), -84, 84)), float(r.uniform(-9, 5)), k) for k in range(44)), key=lambda s: s[1])
    for x, y, k in spots:
        a, t = float(r.uniform(2.5, 7)), float(r.uniform(-0.5, 0.5))
        if k % 4 == 0:
            timber(p, (x - a * 1.9, y - t * 9), (x + a * 1.9, y + t * 9), 3.2, k + 3, 0.0, colors=CHAR)
        else:
            f = [(x - a, y), (x - a * 0.6, y - a * float(r.uniform(0.4, 0.9))), (x + a * 0.4, y - a * float(r.uniform(0.5, 0.9))), (x + a, y - a * 0.1), (x + a * 0.5, y + a * 0.3)]
            blob(p, f, STONE if k % 4 == 1 else CHAR, 1.5, False, lift=-0.12)
    for x, y in ((-58, -5), (4, -3), (20, 1), (70, -6)):
        oval(p, x, y, 2.4, 1.3, FIRE, value=0.3, sep=False, cast=0)
    return p


def tavern():
    """La taberna de Remedios: dos pisos, mucha ventana y el cartel de la jarra."""
    w, r = 152, np.random.default_rng(60)
    p = Piece(-w - 30, -272, w + 30, 14, S)
    plaster(p, -w, -84, w, 0, 61, ((-132, -26, 9, 7), (120, -60, 8, 6)))
    stones(p, -w, -22, w, 1, 62, big=10)
    boards(p, -w - 5, -146, w + 5, -84, 63, 0.50)
    for x in (-w + 3.5, -84, -24, 30, 92, w - 3.5):
        timber(p, (x, -86), (x + 0.6, -20), 7, int(x) % 60 + 3)
    for x in (-w - 1, -76, 0, 76, w + 1):
        timber(p, (x, -148), (x, -86), 7, int(x) % 50 + 9)
    for s in (-1, 1):
        timber(p, (s * (w - 8), -92), (s * (w - 34), -142), 4.6, 66 + s)
    timber(p, (-w, -23), (w, -22), 5.5, 67)
    q = Window(p, -w, -84, w, -72); q.val[(q.Y < -76)] -= 0.25
    timber(p, (-w - 8, -85), (w + 8, -84), 9, 68, 0.02)
    for x in np.arange(-w + 2, w, 23):
        timber(p, (float(x), -83), (float(x), -75), 5, int(abs(x)) % 40 + 2, -0.08, 0.1)
    window(p, -114, -38, 30, 28, seed=5); window(p, -54, -38, 30, 28, shutters=False, seed=4); window(p, 61, -38, 32, 28, shutters=False, seed=6); window(p, 129, -38, 24, 28, shutters=False, seed=7)
    for k, x in enumerate((-114, -38, 38, 114)):
        window(p, x, -102, 22, 24, seed=12 + k)
    door(p, 4, w=30, h=57); lantern(p, -16, -46, -8); lantern(p, 25, -46, 7)
    roof(p, -w - 5, w + 5, -146, 92, 65, "teja", over=16, dip=6, colors=SLATE)
    chimney(p, -96, -208, 46, 73); chimney(p, 92, -206, 44, 74)
    # cartel
    limb(p, [(92, -66), (106, -66)], (2.2, 2.2), IRON, lift=-0.1)
    timber(p, (88, -70), (112, -70), 3.6, 69)
    for x in (93, 107):
        limb(p, [(x, -69), (x, -64)], (1, 1), IRON, sep=False)
    blob(p, [(88, -65), (112, -65), (112, -47), (100, -43), (88, -47)], OCHRE, 1.6, False, lift=0.04)
    blob(p, [(95, -60), (103, -60), (103.6, -50), (94.4, -50)], LINEN, 1.5, False); limb(p, [(103, -58), (106.5, -56), (103.4, -52)], (1.5, 1.5, 1.5), LINEN)
    oval(p, 99, -60.4, 4.4, 1.9, BONE, lift=0.1, sep=False, cast=0)
    weeds(p, -w + 2, w, r, skip=((-18, 28),))
    barrel(p, -134, 5, 1.05, False); barrel(p, -113, 7, 0.95, False); barrel(p, -124, -17, 0.9, False)
    # banco
    for x in (52, 92):
        timber(p, (x, -8), (x, 5), 4, int(x))
    timber(p, (44, -9), (100, -8.6), 5.4, 70, 0.1)
    return p


def mill(broken=False):
    """El molino de agua: piedra abajo, tablas arriba. La noria va aparte porque se mueve."""
    w, r = 104, np.random.default_rng(80)
    p = Piece(-w - 30, -236, w + 30, 14, S)
    box(p, -w, -84, w, 0, STONE, 0.1, sep=False, cast=0); stones(p, -w, -84, w, 1, 81, big=11.5)
    boards(p, -w - 3, -142, w + 3, -84, 82)
    for x in (-w + 1, -34, 34, w - 1):
        timber(p, (x, -144), (x, -84), 7.5, int(x) % 40 + 5)
    for s in (-1, 1):
        timber(p, (s * (w - 6), -90), (s * 42, -138), 4.8, 83 + s)
    timber(p, (-w - 6, -85), (w + 6, -84), 8.5, 85, 0.02)
    window(p, -66, -100, 22, 24, shutters=False, seed=3)
    door(p, -46, w=30, h=57, broken=broken)
    # la ventana mal cerrada por la que se puede entrar
    window(p, 50, -32, 30, 28, shutters=False, seed=9)
    if broken:
        timber(p, (28, -56), (72, -46), 5, 86, 0.05); timber(p, (30, -38), (70, -52), 5, 87)
    else:
        q = blob(p, [(67, -62), (81, -56), (79, -27), (66, -31)], WOOD, 1.0, False, lift=-0.02); q.mod((q.X + q.Y * 0.1) % 4.4 > 3.5, -0.3)
    # portón del grano
    blob(p, [(-17, -132), (17, -132), (17, -89), (-17, -89)], WOOD, 1.2, False, lift=-0.22)
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.8, s * 14)); boards(p, x0, -129, x1, -92, 88 + s, 0.50)
        for y in (-123, -100):
            limb(p, [(s * 13.5, y), (s * 4, y)], (2, 2), IRON, lift=-0.14, cast=0.1)
    timber(p, (-19, -89), (19, -88.6), 4.4, 89, 0.08)
    lantern(p, -23, -46, -8)
    roof(p, -w - 3, w + 3, -142, 78, 84, "teja", over=14, dip=6, hole=(34, -186, 36, 23) if broken else None)
    weeds(p, -w + 2, w, r, skip=((-72, -20),))
    sack(p, 4, 4, 10); sack(p, 22, 6, 11); sack(p, 13, 9, 9)
    oval(p, 88, 1, 13, 15, STONE, lift=0.02); oval(p, 88, 1, 3, 3.4, NIGHT, value=0.1)  # muela gastada
    return p


def wheel(step, steps=6):
    """La noria, un poco de frente: aro de madera, ocho radios y cangilones que chorrean."""
    p = Piece(-54, -112, 54, 20, S)
    cy, R, sx = -44, 47, 0.86
    turn = math.tau / 16 * 2 * step / steps
    at = lambda a, r, o=0.0: (math.cos(a) * r * sx + o, cy + math.sin(a) * r)
    for o, dark in ((7, -0.22), (0, 0.0)):  # la rueda de detrás y la de delante
        for k in range(8):
            a = math.tau * k / 8 + turn
            timber(p, at(a, 4, o), at(a, R - 3, o), 4.2, k + 4, dark, 0.12)
        if o:
            for k in range(16):
                a = math.tau * k / 16 + turn
                (x0, y0), (x1, y1) = at(a, R - 9), at(a, R + 5)
                wet = y0 > cy + 18
                blob(p, [(x0, y0), (x1, y1), (x1 + 8, y1 - 1), (x0 + 8, y0 - 1)], WOOD, 1.2, False, lift=-0.16 if wet else 0.02)
        q = Window(p, -R - 2 + o, cy - R - 2, R + 2 + o, cy + R + 2)
        d, ang = np.hypot((q.X - o) / sx, q.Y - cy), np.arctan2(q.Y - cy, (q.X - o) / sx)
        for r0, r1 in ((R - 5, R), (R - 15, R - 12)):
            m = (d > r0) & (d < r1)
            vein = noise((ang - turn) * 14 + 200, d * 1.1 + 50, 2, 91)
            q.put(q.flat(m), WOOD, value=0.50 + dark - np.sin(ang + 0.7) * 0.20 - np.where(vein > 0.64, 0.14, 0) - np.where(abs(((ang - turn) * 8 / math.pi) % 2 - 1) < 0.06, 0.25, 0), cast=0.14)
    oval(p, 0, cy, 7, 7.5, WOOD, lift=0.04); oval(p, 0, cy, 3.2, 3.4, IRON)
    g = np.random.default_rng(step)
    for _ in range(16):  # agua que cae de los cangilones
        a = float(g.uniform(0.15, 1.2)); x, y = at(a, R + 2, 5)
        limb(p, [(x, y), (x + 0.5, y + float(g.uniform(2, 7)))], (1.3, 0.8), WATER, value=0.85, sep=False, cast=0)
    return p
