"""Dibujante de la muestra: formas en unidades del mundo que se pintan a cualquier escala (S píxeles por unidad).

Cada forma da su máscara y hacia dónde mira cada punto; de ahí sale la luz. El tono se guarda sin convertir en color
hasta el final, para que unas piezas puedan dar sombra a otras y los pliegues aclaren u oscurezcan lo ya pintado.
"""
import math
import numpy as np
from PIL import Image

INK = (20, 15, 24)
LIGHT = np.array([-0.46, -0.62, 0.64])


def ramp(text):
    return [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in text.split()]


SKIN = ramp("4a2a33 7d4a48 b07257 d39d75 edc79c")
TAN = ramp("452a30 74463e a56b4d c99366 e4bd8b")
HAIR = ramp("1c1419 33222a 503332 74503f 99714f")
BLUE = ramp("1a1e2e 2b3650 42577a 5f7e9c 8ba7b8")
LEATHER = ramp("21171b 3f2a28 654434 8c6545 b58c5f")
OCHRE = ramp("2e2420 54422f 82683f ab8f58 d0b87e")
EARTH = ramp("251d22 3b3033 564741 73624f 93815f")
IRON = ramp("1f202b 3e4452 69717d 9aa4ab d5dad6")
PLUM = ramp("1f1528 3d2747 623f66 8a5f84 b58ba4")
CRIMSON = ramp("35101f 641a2b 96302f c4512f e5823f")
NIGHT = ramp("14121a 231f2a 36303d 4f4653 6b6070")
FUR = ramp("1b1619 352a2b 564440 7c6656 a68f73")
GOLD = ramp("3a2620 6e4a2a a87a36 d8b053 f6e08c")
WOOD = ramp("1d161c 36262a 553b33 795541 a27b55")
TABLE = ramp("2a1c1b 50382b 7d5a3b a98150 cfa96f")
STONE = ramp("1e1d28 343440 50515b 72747a 9b9990")
PLASTER = ramp("3b3138 635349 8a7665 ae9d80 cfbd99")
ROOF = ramp("21161f 3b2530 5c3a3b 80513f a87250")
MOSS = ramp("18211f 26332b 3b472f 59603a 7f8047")
GRASS = ramp("1b2221 29312a 3b412d 525437 727049")
DIRT = ramp("271f25 3d3032 57463c 756049 967e5e")
SACK = ramp("2f2726 51433a 7a6750 a08a69 c6b189")
BONE = ramp("4c4148 7c6f6c aa9d8d d1c6ab efe6d2")
FIRE = ramp("7a2f24 b8562b eb9c3f ffd879 fff4c4")
GLASS = ramp("141a26 232f3e 3b4d5c 62788a a9b4bb")


def spline(points, closed=True, steps=8):
    """Curva suave que pasa por los puntos."""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        p = [points[(i + k) % n] if closed else points[min(n - 1, max(0, i + k))] for k in (-1, 0, 1, 2)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * t + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t
                                    + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * t ** 3) for a in (0, 1)))
    return out if closed else out + [points[-1]]


def noise(x, y, scale, seed, octaves=2):
    """Ruido suave entre 0 y 1 en cualquier punto: igual a todas las escalas."""
    out, amp, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        s = scale / 2 ** o
        xi, yi = np.floor(x / s).astype(int), np.floor(y / s).astype(int)
        fx, fy = x / s - xi, y / s - yi
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        g = np.random.default_rng(seed + o).random((128, 128))
        at = lambda i, j: g[(yi + j) % 128, (xi + i) % 128]
        out = out + amp * ((at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fy) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fy)
        total += amp; amp *= 0.5
    return out / total


def grow(m):
    out = m.copy()
    out[1:] |= m[:-1]; out[:-1] |= m[1:]; out[:, 1:] |= m[:, :-1]; out[:, :-1] |= m[:, 1:]
    return out


def shift(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


class Piece:
    def __init__(self, left, top, right, bottom, scale):
        self.S, self.left, self.top = scale, left, top
        w, h = round((right - left) * scale), round((bottom - top) * scale)
        self.X, self.Y = np.meshgrid((np.arange(w) + 0.5) / scale + left, (np.arange(h) + 0.5) / scale + top)
        self.val = np.zeros((h, w))
        self.mat = np.full((h, w), -1)
        self.ramps = []
        self.last = np.zeros((h, w), bool)
        self.glow = np.zeros((h, w), bool)

    # --- formas: devuelven máscara y normal (nx, ny) ---
    def limb(self, points, widths):
        best = np.full(self.X.shape, 99.0); nx = np.zeros_like(best); ny = np.zeros_like(best)
        for (a, b), (wa, wb) in zip(zip(points, points[1:]), zip(widths, widths[1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = np.clip(((self.X - a[0]) * dx + (self.Y - a[1]) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
            ox, oy = self.X - a[0] - t * dx, self.Y - a[1] - t * dy
            r = np.hypot(ox, oy) / ((wa + (wb - wa) * t) / 2)
            hit = r < best
            half = (wa + (wb - wa) * t) / 2
            best, nx, ny = np.where(hit, r, best), np.where(hit, ox / half, nx), np.where(hit, oy / half, ny)
        return best <= 1, nx, ny

    def oval(self, x, y, rx, ry, power=2.0):
        nx, ny = (self.X - x) / rx, (self.Y - y) / ry
        return abs(nx) ** power + abs(ny) ** power <= 1, nx, ny

    def blob(self, points, soft=3.0, smooth=True):
        """Contorno cerrado; soft es el ancho de la parte que se curva hacia el borde."""
        pts = np.array(spline(points) if smooth else points, float)
        nxt = np.roll(pts, -1, 0)
        inside = np.zeros(self.X.shape, bool)
        dist = []; nxs = []; nys = []
        turn = np.sign(np.sum(pts[:, 0] * nxt[:, 1] - nxt[:, 0] * pts[:, 1])) or 1
        for (ax, ay), (bx, by) in zip(pts, nxt):
            if ay != by:
                inside ^= ((ay > self.Y) != (by > self.Y)) & (self.X < (bx - ax) * (self.Y - ay) / (by - ay) + ax)
            dx, dy = bx - ax, by - ay
            long = max(1e-6, math.hypot(dx, dy))
            t = np.clip(((self.X - ax) * dx + (self.Y - ay) * dy) / long ** 2, 0, 1)
            dist.append(np.hypot(self.X - ax - t * dx, self.Y - ay - t * dy)); nxs.append(dy / long * turn); nys.append(-dx / long * turn)
        dist = np.array(dist)
        near = dist.min(0)
        w = np.exp(-(dist - near) / (soft * 0.35))
        total = w.sum(0)
        nx, ny = (w * np.array(nxs)[:, None, None]).sum(0) / total, (w * np.array(nys)[:, None, None]).sum(0) / total
        curve = np.clip(1 - near / soft, 0, 1)
        return inside, nx * curve, ny * curve

    def flat(self, mask, nx=0.0, ny=0.0):
        return mask, np.full(self.X.shape, nx), np.full(self.X.shape, ny)

    # --- pintura ---
    def shade(self, nx, ny, rim=True):
        k = np.hypot(nx, ny)
        over = np.maximum(1, k / 0.98)
        nx, ny = nx / over, ny / over
        nz = np.sqrt(np.maximum(0, 1 - nx * nx - ny * ny))
        v = 0.12 + 0.80 * np.maximum(0, nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2])
        if rim:  # luz rebotada en el borde oscuro
            v = v + np.where((nx * 0.8 + ny * 0.5 > 0.80), 0.17, 0)
        return v

    def put(self, shape, colors, lift=0.0, sep=True, cast=0.18, value=None, rim=True, glow=False):
        mask, nx, ny = shape
        v = self.shade(nx, ny, rim) if value is None else np.broadcast_to(np.asarray(value, float), mask.shape)
        full = self.mat >= 0
        if cast:
            reach = max(1, round(self.S * 1.0))
            dark = np.zeros_like(mask)
            for k in range(1, reach + 1):
                dark |= shift(mask, k, k)
            self.val[dark & ~mask & full & ~self.glow] -= cast
        if colors not in self.ramps:
            self.ramps.append(colors)
        k = self.ramps.index(colors)
        if sep:
            edge = grow(mask) & ~mask & full
            self.mat[edge], self.val[edge], self.glow[edge] = k, 0.05, False
        self.mat[mask], self.val[mask], self.glow[mask] = k, (v + lift)[mask], glow
        self.last = mask
        return mask

    def mod(self, mask, amount):
        hit = mask & self.last
        self.val[hit] += (np.broadcast_to(amount, mask.shape))[hit]

    def fold(self, points, width=1.0, amount=0.2):
        """Pliegue: sombra a un lado de la línea y luz al otro."""
        pts = spline(points, False)
        best = np.full(self.X.shape, 99.0); side = np.zeros_like(best); along = np.zeros_like(best)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = np.clip(((self.X - a[0]) * dx + (self.Y - a[1]) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
            d = np.hypot(self.X - a[0] - t * dx, self.Y - a[1] - t * dy)
            s = (self.X - a[0]) * dy - (self.Y - a[1]) * dx
            hit = d < best
            best, side, along = np.where(hit, d, best), np.where(hit, s, side), np.where(hit, (i + t) / (len(pts) - 1), along)
        taper = width * (1 - along * 0.6)
        lit = side * (1 if pts[-1][1] >= pts[0][1] else -1)
        self.mod((best < taper) & (lit <= 0), -amount)
        self.mod((best < taper) & (lit > 0), amount * 0.7)

    def dots(self, rows, at, key):
        """Píxeles puestos a mano: rows es una rejilla de letras y at, el centro de su primera fila en unidades."""
        w = max(len(r) for r in rows)
        x0, y0 = round((at[0] - self.left) * self.S - w / 2), round((at[1] - self.top) * self.S)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key and 0 <= y0 + j < self.mat.shape[0] and 0 <= x0 + i < self.mat.shape[1]:
                    colors, tone = key[ch]
                    if colors not in self.ramps:
                        self.ramps.append(colors)
                    self.mat[y0 + j, x0 + i], self.val[y0 + j, x0 + i] = self.ramps.index(colors), tone / 5 + 0.1

    def image(self, outline=True):
        out = np.zeros((*self.mat.shape, 4), np.uint8)
        tone = np.clip(np.floor(self.val * 5), 0, 4).astype(int)
        for k, colors in enumerate(self.ramps):
            hit = self.mat == k
            out[hit, :3] = np.array(colors, np.uint8)[tone[hit]]
        solid = self.mat >= 0
        out[solid, 3] = 255
        if outline:  # tinta; donde da la luz, el tono más oscuro del material
            edge = grow(solid) & ~solid
            out[edge] = (*INK, 255)
            lit = edge & (shift(solid, 0, -1) | shift(solid, -1, 0)) & ~(shift(solid, 0, 1) | shift(solid, 1, 0))
            for dx, dy in ((0, -1), (-1, 0)):
                near = shift(solid, dx, dy) & lit
                ys, xs = np.where(near)
                for y, x in zip(ys, xs):
                    k = self.mat[y - dy, x - dx] if 0 <= y - dy < solid.shape[0] and 0 <= x - dx < solid.shape[1] else -1
                    if k >= 0:
                        out[y, x, :3] = self.ramps[k][0]
        return out


def save(a, path):
    Image.fromarray(a, "RGBA").save(path)


# --- Piezas grandes: se pinta por ventanas, para no recorrer el lienzo entero en cada forma ---

GRASS = ramp("262e2a 394431 525c3d 71774c 9a9762")
LEAF = ramp("1e2726 2e3d30 46583d 677549 92945b")
PINE = ramp("172424 223732 33503d 4e6d48 7b8d55")
SLATE = ramp("1c1f2b 2f3645 4a5364 6b7681 969f9f")
STRAW = ramp("33261f 5d452d 8a6a3c b6934f dcc078")
WATER = ramp("18262f 24404a 376068 5a8886 9dbcaa")
ROSE = ramp("3d1a26 752b36 ad4a4a d47c68 eeb594")
LILAC = ramp("2b2038 4a3a5e 74608a a08cae cfc0cc")
LINEN = ramp("4a4048 7d7274 aea297 d3c7b0 f1e8d3")
CHAR = ramp("0f0d11 1a171b 2a2629 403a3a 645b55")


class Window(Piece):
    """Trozo de una pieza mayor: comparte sus datos, así que lo que se pinta aquí queda allí."""
    def __init__(self, p, x0, y0, x1, y1):
        h, w = p.X.shape
        a, b = (min(w, max(0, int(round((x - p.left) * p.S)))) for x in (x0, x1))
        c, d = (min(h, max(0, int(round((y - p.top) * p.S)))) for y in (y0, y1))
        k = (slice(c, max(c + 1, d)), slice(a, max(a + 1, b)))
        self.S, self.left, self.top, self.ramps = p.S, p.left + a / p.S, p.top + c / p.S, p.ramps
        self.X, self.Y, self.val, self.mat, self.glow = p.X[k], p.Y[k], p.val[k], p.mat[k], p.glow[k]
        self.last = np.zeros(self.X.shape, bool)
        self.empty = self.X.shape[0] < 2 or self.X.shape[1] < 2


def around(p, points, pad):
    xs, ys = [q[0] for q in points], [q[1] for q in points]
    return Window(p, min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def blob(p, points, colors, soft=2.0, smooth=True, pad=3, **more):
    q = around(p, points, pad)
    if not q.empty:
        q.put(q.blob(points, soft, smooth), colors, **more)
    return q


def limb(p, points, widths, colors, **more):
    q = around(p, points, max(widths) + 2)
    if not q.empty:
        q.put(q.limb(points, widths), colors, **more)
    return q


def oval(p, x, y, rx, ry, colors, power=2.0, **more):
    q = around(p, [(x - rx, y - ry), (x + rx, y + ry)], 2.5)
    if not q.empty:
        q.put(q.oval(x, y, rx, ry, power), colors, **more)
    return q


def box(p, x0, y0, x1, y1, colors, value, **more):
    """Rectángulo plano; value puede ser función de la ventana."""
    q = Window(p, x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    if not q.empty:
        m = (q.X >= x0) & (q.X < x1) & (q.Y >= y0) & (q.Y < y1)
        q.put(q.flat(m), colors, value=value(q) if callable(value) else value, **more)
    return q


def finish(p, path=None, outline=True):
    """Imagen recortada y dónde cae el punto (0, 0) dentro de ella."""
    a = p.image(outline)
    ys, xs = np.where(a[:, :, 3] > 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    if path:
        Image.fromarray(a[y0:y1, x0:x1], "RGBA").save(path)
    return a[y0:y1, x0:x1], (round(-p.left * p.S) - int(x0), round(-p.top * p.S) - int(y0))
