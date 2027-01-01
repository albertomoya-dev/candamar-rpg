"""El cuerpo articulado de toda la gente: una postura por fotograma y tres vistas (frente, espaldas, perfil derecho).

Las medidas van en unidades del cuerpo (42 de alto) y los ángulos en grados de pantalla: 0 derecha, 90 abajo, -90 arriba.
W es el brazo del arma y O el otro. Las posturas se escriben de frente; de espaldas salen en espejo.
"""
import math
import numpy as np
from pieza import *

FRONT, BACK, SIDE = 0, 1, 2
S = 1.5 * 0.92
CX, CY = 64, 92  # dónde pisa dentro del cuadro, en píxeles
HIP, CHEST = -17.0, 11.0  # altura de la cadera y largo del tronco


class Figure(Piece):
    """Lienzo que estira el cuerpo según la raza: ancho, piernas y tronco por separado. La cabeza no se deforma."""
    def __init__(self, wide, leg, trunk, head):
        super().__init__(-CX / S, -CY / S, CX / S, 20 / S, S)
        self.IX, self.IY, self.k = self.X, self.Y, (wide, leg, trunk, head)
        cut = HIP * leg
        self.X = self.IX / wide
        self.Y = np.where(self.IY > cut, self.IY / leg, HIP + (self.IY - cut) / trunk)
        self.place = lambda x, y: self.spot(x, y)

    def spot(self, x, y):
        wide, leg, trunk, _ = self.k
        return x * wide, y * leg if y > HIP else HIP * leg + (y - HIP) * trunk

    def focus(self, x, y):
        """Desde aquí se dibuja la cabeza, a su tamaño, alrededor de (x, y)."""
        k = self.k[3]; ox, oy = self.spot(x, y)
        ox = (math.floor(ox * S) + 0.5) / S; oy = round(oy * S) / S
        self.X, self.Y = x + (self.IX - ox) / k, y + (self.IY - oy) / k
        self.place = lambda a, b: (ox + (a - x) * k, oy + (b - y) * k)

    def dots(self, rows, at, key):
        super().dots(rows, self.place(*at), key)


def blade(p, hand, degrees, length, width, worn=True):
    a = math.radians(degrees)
    along = (p.X - hand[0]) * math.cos(a) + (p.Y - hand[1]) * math.sin(a)
    across = -(p.X - hand[0]) * math.sin(a) + (p.Y - hand[1]) * math.cos(a)
    grip = (along >= -3.4) & (along < 2.2) & (abs(across) <= 0.75)
    p.put(p.flat(grip), LEATHER, value=0.5 - across * 0.25 - np.where(np.floor(along * 1.1) % 2 == 0, 0.2, 0))
    p.put(p.oval(hand[0] - math.cos(a) * 4, hand[1] - math.sin(a) * 4, 1.0, 1.0), IRON, lift=-0.1)
    half = width / 2
    body = (along >= 2.4) & (abs(across) <= np.minimum(half, (length - along) * 0.45)) & (along <= length)
    notch = worn & (abs(along - length * 0.62) < 0.7) & (across > half - 0.8)
    tone = np.where(across < -half * 0.45, 0.92, np.where(across < half * 0.15, 0.45, np.where(across < half * 0.6, 0.72, 0.5)))  # bandas de metal
    tone = tone + np.where(abs(along - length * 0.5) < 1.2, 0.14, 0) - np.where(along > length * 0.8, 0.08, 0)
    p.put(p.flat(body & ~notch), IRON, value=tone)
    stain = body & ~notch & (noise(along * 0.8, across, 2.6, 5) > 0.53) & (along > length * 0.40) & (along < length - 1.6) & (across > -half * 0.3)
    p.put(p.flat(stain), CRIMSON, value=np.where(across > half * 0.3, 0.3, 0.1), sep=False, cast=0)
    guard = (along >= 1.5) & (along <= 2.9) & (abs(across) <= half + 1.9)
    p.put(p.flat(guard), IRON, value=0.5 - across * 0.09)


def fist(p, at, skin, turn=1, r=2.0):
    """Mano cerrada: nudillos marcados y pulgar por delante."""
    p.put(p.oval(at[0], at[1], r, r * 0.95, 2.6), skin, lift=0.12)
    for k in (-0.35, 0.3):
        p.mod((abs(p.Y - at[1] - k * r) < 0.34) & ((p.X - at[0]) * turn > -0.1 * r), -0.22)
    p.put(p.limb([(at[0] - turn * r * 0.55, at[1] - r * 0.45), (at[0] + turn * r * 0.25, at[1] - r * 0.1)], (1.25, 1.1)), skin, lift=0.08, sep=p.S > 1.2, cast=0)


def boot(p, x, y, turn, high=6.5, colors=LEATHER):
    """Bota blanda: vuelta arriba, tobillo estrecho con arrugas, empeine redondo y suela. turn: hacia dónde apunta."""
    t = turn * 1.7
    p.put(p.blob([(x - 2.1, y - high), (x + 2.1, y - high), (x + 1.7, y - 3.6), (x + 1.9 + max(0, t) * 0.8, y - 2.0), (x + 1.7 + max(0, t) * 1.2, y - 0.2), (x + t * 0.5, y + 0.1),
                  (x - 1.7 + min(0, t) * 1.2, y - 0.2), (x - 1.9 + min(0, t) * 0.8, y - 2.0), (x - 1.7, y - 3.6)], 2.0), colors, lift=-0.06)
    p.mod(p.Y > y - 0.7, -0.35)
    p.fold([(x - 1.6, y - 3.9), (x + 1.6, y - 3.2)], 0.7, 0.2)
    p.put(p.blob([(x - 2.5, y - high - 0.5), (x + 2.5, y - high - 0.5), (x + 2.3, y - high + 1.5), (x - 2.3, y - high + 1.5)], 1.0), colors, lift=0.06)


REST = [dict(feet=[(-5.6, 0.6), (3.7, -1.4)], W=(118, 98), O=(50, 137), weapon=116),
        dict(feet=[(-3.6, -0.5), (3.6, 0.3)], W=(106, 62), O=(78, 44), weapon=38, lean=0.6)]
REST = [REST[0], REST[0] | dict(feet=[(-3.9, 0.3), (4.9, -0.6)]), REST[1]]
BASE = dict(lean=0.0, crouch=0.0, shift=0.0, head=(0, 0), phase=None, behind=(), slash=None, blink=False, rolls=(0, 0))


def rest(view, **extra):
    return BASE | REST[view] | extra


def mix(a, b, t):
    """Postura intermedia."""
    def one(x, y):
        if isinstance(x, (tuple, list)):
            return type(x)(one(i, j) for i, j in zip(x, y))
        return x + (y - x) * t if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool) else (x if t < 0.5 else y)
    return {k: one(a[k], b[k]) for k in a}


def polar(at, degrees, length):
    a = math.radians(degrees)
    return at[0] + math.cos(a) * length, at[1] + math.sin(a) * length


def knee(hip, foot, length, bend):
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    d = max(0.1, math.hypot(dx, dy))
    out = math.sqrt(max(0.3, (length / 2) ** 2 - (d / 2) ** 2)) * bend
    return (hip[0] + foot[0]) / 2 + dy / d * out, (hip[1] + foot[1]) / 2 - dx / d * out


class Body:
    def __init__(self, view, pose, look):
        self.view, self.q, self.w = view, pose, look
        self.p = Figure(*look.get("build", (1, 1, 1, 1)))
        self.m = -1 if view == BACK else 1
        self.tilt = math.atan2(pose["lean"], CHEST) * self.m
        snap = lambda v: round(v * S) / S  # a píxel entero: el dibujo no tiembla al moverse
        self.dx, self.dy = snap(pose["shift"] * self.m), snap(pose["crouch"])
        x, y = self.p.X - self.dx, self.p.Y - HIP - self.dy
        c, s = math.cos(self.tilt), math.sin(self.tilt)
        self.LX, self.LY = (x * c + y * s) * self.m, -x * s + y * c + HIP
        nx, ny = self.at(0.3 if view != SIDE else 1.2, -34.6)
        self.hx, self.hy = (math.floor((nx + pose["head"][0] * self.m) * S) + 0.5) / S, snap(ny + pose["head"][1])  # la cara, centrada en un píxel

    def at(self, x, y):
        """Del cuerpo en reposo a la postura: gira por la cadera y se desplaza."""
        x *= self.m
        c, s = math.cos(self.tilt), math.sin(self.tilt)
        h = y - HIP
        return x * c - h * s + self.dx, x * s + h * c + HIP + self.dy

    def pts(self, points):
        return [self.at(*a) for a in points]

    # --- piernas ---
    def legs(self):
        p, feet = self.p, self.q["feet"]
        rolls = self.q["rolls"]
        self.knees = []
        for k in sorted((0, 1), key=lambda n: n if self.view == SIDE else feet[n][1]):
            s, far = (-1, 1)[k], self.view == SIDE and k == 0
            fx, fy = feet[k][0] * self.m, feet[k][1]
            hip = (self.dx + (s * 0.5 if self.view == SIDE else s * self.m * 2.3), HIP + self.dy)
            if self.view == SIDE:
                a = math.radians(rolls[k])
                fy -= 4.4 * math.sin(a) if a > 0 else 2.0 * math.sin(-a)
            ankle = (fx, fy - 4.4)
            joint = knee(hip, ankle, 13.6, 1.0 if self.view == SIDE else -0.6 * s * self.m)
            self.knees.append(joint)
            dark = -0.2 if far else (0.04 if feet[k][1] >= feet[1 - k][1] else -0.1)
            p.put(p.limb([hip, joint, ankle], (5.4, 4.8, 3.5)), self.w["legs"], lift=dark)
            p.mod(np.hypot(p.X - joint[0] + 0.5, p.Y - joint[1]) < 1.3, 0.14)
            p.fold([(joint[0] - 1.9, joint[1] + 1.5), (joint[0] + 1.6, joint[1] + 2.2)], 0.8, 0.2)
            if self.view == SIDE:
                self.side_boot(fx, fy, rolls[k], dark)
            else:
                boot(p, fx, fy, s * self.m * (0.5 if self.view == BACK else 1), 6.0)

    def side_boot(self, x, y, roll, dark):
        """Bota de perfil; roll la gira por el tobillo: positivo, punta abajo."""
        p, a = self.p, math.radians(roll)
        c, s = math.cos(a), math.sin(a)
        r = lambda q: (x + q[0] * c - (q[1] + 3.6) * s, y - 3.6 + q[0] * s + (q[1] + 3.6) * c)
        p.put(p.blob([r(q) for q in ((-2.2, -6.2), (2.0, -6.2), (1.8, -3.6), (3.4, -2.7), (5.0, -1.5), (5.0, 0), (1.4, 0.1), (-2.2, 0.1), (-2.5, -1.4), (-1.9, -3.6))], 1.9), LEATHER, lift=dark)
        ly = -(p.X - x) * s + (p.Y - y + 3.6) * c - 3.6
        p.mod(ly > -0.75, -0.35)
        p.fold([r((-1.6, -3.8)), r((1.9, -3.1))], 0.7, 0.2)
        p.put(p.blob([r(q) for q in ((-2.6, -6.8), (2.4, -6.8), (2.3, -4.8), (-2.4, -4.8))], 1.0), LEATHER, lift=dark + 0.1)

    def scabbard(self):
        """Vaina al cinto, en el costado izquierdo; con la espada dentro si no la lleva en la mano."""
        p = self.p
        k = 0 if self.q["phase"] is None else math.sin(self.q["phase"] * 2) * 0.5
        a, b = ((1.6, -18.0), (-11.4, -8.2 + k)) if self.view == SIDE else ((5.0, -18.4), (10.8 + k, -3.6))
        a, b = self.at(*a), (self.dx + self.m * b[0], b[1] + self.dy)
        p.put(p.limb([a, b], (2.7, 1.9)), LEATHER, lift=-0.12)
        u = math.atan2(b[1] - a[1], b[0] - a[0])
        p.put(p.limb([polar(b, math.degrees(u) + 180, 1.6), b], (2.2, 1.8)), IRON, lift=-0.1)
        if self.q["weapon"] is None:
            back = math.degrees(u) + 180
            p.put(p.limb([polar(a, back, 0.6), polar(a, back, 4.2)], (1.5, 1.5)), LEATHER, lift=0.05)
            g = polar(a, back, 0.8)
            p.put(p.limb([polar(g, back + 90, 2.6), polar(g, back - 90, 2.6)], (1.3, 1.3)), IRON)
            p.put(p.oval(*polar(a, back, 4.8), 1.1, 1.1), IRON)

    # --- ropa y tronco ---
    def skirt(self):
        p, d, f = self.p, self.dy, self.q["phase"]
        sway = math.sin(f * 2) * 0.5 if f is not None else 0
        low = min(self.dy * (0.2 if self.view == SIDE else 0.45), 3.5) - 2.3
        if self.view == SIDE:
            a, b = min(k[0] for k in self.knees), max(k[0] for k in self.knees)
            l, r = min(self.dx - 5.0, a - 2.7), max(self.dx + 4.9, b + 2.5)
            w = r - l
            rim = [(r, -9.6), (r - w * 0.14, -8.0), (r - w * 0.30, -9.0), (r - w * 0.46, -7.5), (r - w * 0.62, -8.5), (r - w * 0.80, -7.1), (l, -8.9)]
            edge = [self.at(-4.0, -18), self.at(4.0, -18), (self.dx + 4.7 + max(0, r - self.dx - 5) * 0.5, -13.6 + d * 0.7)] + [(x + sway, y + low) for x, y in rim] + [(self.dx - 4.7 + min(0, l - self.dx + 5) * 0.5, -13.0 + d * 0.7)]
            folds = [((-2.0, -17), rim[5]), ((0.2, -17), rim[3]), ((2.4, -17), rim[1])]
        else:
            m = self.m
            out = [max(0.0, abs(k[0] - self.dx) - 4.4) * 0.55 for k in self.knees]
            order = sorted(self.knees)
            wl, wr = max(0, self.dx - order[0][0] - 4.2) * 0.7, max(0, order[1][0] - self.dx - 4.2) * 0.7
            if m < 0:
                wl, wr = wr, wl
            rim = [(7.0 + wr, -9.4), (5.6 + wr, -8.2), (4.2 + wr * 0.7, -9.3), (2.6, -7.9), (1.2, -8.9), (-0.4, -7.6), (-2.2, -8.3), (-3.8 - wl * 0.7, -8.4), (-5.6 - wl, -7.0), (-7.4 - wl, -8.6)]
            edge = self.pts([(-5.0, -18), (5.0, -18)]) + [(self.dx + m * (6.2 + wr * 0.5), -14 + d * 0.7)] + [(self.dx + m * x + sway, y + low) for x, y in rim] + [(self.dx - m * (6.6 + wl * 0.5), -13.4 + d * 0.7)]
            folds = [((-2.9, -17), rim[7]), ((-0.9, -16.6), rim[6]), ((2.0, -17), rim[3]), ((3.9, -17), rim[1])]
        p.put(p.blob(edge, 2.4), self.w["cloth"], lift=-0.05)
        for a, b in folds:
            end = (b[0], b[1]) if self.view == SIDE else (self.dx + self.m * b[0], b[1])
            p.fold([self.at(*a), (end[0] + sway, end[1] + low)], 1.1, 0.2)
        p.mod(p.Y > -9.5 + low, -0.12)

    def pouch(self):
        p = self.p
        k = [(5.2, -17.4), (10.0, -17.0), (10.5, -11.4), (5.4, -11.2)]
        lid = [(4.9, -17.8), (10.3, -17.4), (10.2, -14.7), (7.8, -13.5), (5.0, -14.8)]
        pin = (7.7, -14.2)
        if self.view == SIDE:
            k, lid, pin = [[(x - 14.2, y + 0.4) for x, y in g] for g in (k, lid, [pin])]
            pin = pin[0]
        p.put(p.blob(self.pts(k), 1.6), OCHRE, lift=-0.06)
        p.put(p.blob(self.pts(lid), 1.3), OCHRE, lift=0.02)
        p.put(p.oval(*self.at(*pin), 0.7, 0.7), IRON, sep=False, cast=0)

    def torso(self):
        p = self.p
        if self.view == SIDE:
            p.put(p.blob(self.pts([(-2.4, -28.4), (2.6, -28.6), (4.9, -26.0), (5.2, -22.8), (4.3, -19.6), (4.1, -16.6), (-4.1, -16.6), (-4.2, -19.8), (-5.0, -23.6), (-4.6, -26.8)]), 3.2), self.w["cloth"])
            p.put(p.blob(self.pts([(-2.6, -28.2), (1.0, -28.4), (2.4, -25), (2.5, -21), (2.0, -18.2), (-3.9, -18.2), (-4.6, -23.4), (-4.3, -26.6)]), 2.4), LEATHER)
            p.mod((abs(self.LX - 1.5) < 0.36) & (np.floor(self.LY) % 2 == 0), 0.2)
            p.put(p.limb(self.pts([(3.4, -27.0), (0.4, -22.4), (-3.4, -17.6)]), (1.5, 1.5, 1.5)), OCHRE, lift=-0.05)
            belt = (4.5, 0)
        else:
            p.put(p.blob(self.pts([(-3.3, -28.2), (3.3, -28.8), (6.6, -27.7), (6.9, -24.2), (5.2, -19.8), (5.1, -16.6), (-5.1, -16.6), (-5.2, -19.6), (-6.9, -22.9), (-6.6, -26.2)]), 3.4), self.w["cloth"])
            p.fold(self.pts([(-5.6, -23.2), (-2.5, -20.6)]), 0.9, 0.16); p.fold(self.pts([(5.7, -23.0), (3.0, -20.2)]), 0.9, 0.16)
            if self.view == BACK:
                p.put(p.blob(self.pts([(-5.2, -27.4), (0, -28.4), (5.2, -27.6), (5.1, -22.8), (4.6, -18.4), (-4.6, -18.4), (-5.1, -22.8)]), 2.6), LEATHER)
                p.mod((abs(self.LX) < 0.4) & (np.floor(self.LY) % 2 == 0), 0.2)
                p.fold(self.pts([(-3.6, -24), (-1.4, -20)]), 0.9, 0.14); p.fold(self.pts([(3.6, -24), (1.4, -20)]), 0.9, 0.14)
            else:
                for s in (-1, 1):
                    p.put(p.blob(self.pts([(s * 2.0, -28.2), (s * 5.3, -27.3), (s * 5.1, -22.8), (s * 4.6, -18.6), (s * 1.7, -18.3), (s * 1.3, -23.0)]), 1.9), LEATHER)
                    p.mod((abs(self.LX - s * 2.5) < 0.36) & (np.floor(self.LY) % 2 == 0), 0.2)
            p.put(p.limb(self.pts([(-4.9, -27.2), (0.2, -22.4), (5.6, -17.4)]), (1.5, 1.5, 1.5)), OCHRE, lift=-0.05)
            belt = (5.6, 1)
        w = belt[0]
        p.put(p.blob(self.pts([(-w, -18.7), (w, -18.7), (w, -16.5), (-w, -16.5)]), 1.0, False), LEATHER, lift=-0.10)
        if self.view == FRONT:
            p.put(p.blob(self.pts([(-1.4, -19.1), (1.4, -19.1), (1.4, -16.1), (-1.4, -16.1)]), 0.9, False), GOLD)
            p.mod((abs(self.LX) < 0.5) & (abs(self.LY + 17.6) < 0.6), -0.55)
        elif self.view == SIDE:
            p.put(p.blob(self.pts([(3.2, -19.0), (4.9, -19.0), (4.9, -16.2), (3.2, -16.2)]), 0.9, False), GOLD)

    # --- brazos ---
    def arm(self, which):
        p, angles = self.p, self.q[which]
        up, fore = angles[:2]
        far = self.view == SIDE and which == "O"
        if self.view == SIDE:
            start = self.at(*((-0.6, -25.2) if which == "W" else (2.0, -25.4)))
        else:
            start = self.at(-6.2 if which == "W" else 6.2, -25.0)
            if self.view == BACK:
                up, fore = 180 - up, 180 - fore
        elbow = polar(start, up, 5.9)
        hand = polar(elbow, fore, 5.7)
        dark = -0.18 if far else 0.0
        p.put(p.limb([start, elbow, polar(elbow, fore, 2.6)], (5.1, 4.4, 4.0)), self.w["cloth"], lift=dark)
        n = (math.cos(math.radians(fore + 90)), math.sin(math.radians(fore + 90)))
        e = polar(elbow, fore, 0.4)
        p.fold([(e[0] + n[0] * 1.9, e[1] + n[1] * 1.9), (e[0] - n[0] * 1.9, e[1] - n[1] * 1.9)], 0.9, 0.18)
        if which == "W":  # remiendo del hombro
            q = polar(start, up, 1.8)
            p.put(p.blob([(q[0] - 1.5, q[1] - 1.0), (q[0] + 0.9, q[1] - 1.5), (q[0] + 1.1, q[1] + 1.0), (q[0] - 1.1, q[1] + 1.5)], 0.8, False), OCHRE, lift=-0.14, sep=False, cast=0)
        p.put(p.limb([polar(elbow, fore, 1.9), polar(elbow, fore, 4.3)], (4.0, 3.4)), LEATHER, lift=dark)
        if which == "W" and self.q["weapon"] is not None:
            a = self.q["weapon"]
            blade(p, hand, 180 - a if self.view == BACK else a, 20.5, 3.0)
            self.tip = polar(hand, 180 - a if self.view == BACK else a, 20.5)
        fist(p, hand, self.w["skin"], 1 if (which == "W") == (self.view != BACK) else -1, 1.95)
        if far:
            p.mod(p.last, dark)
        return start

    # --- cabeza ---
    def scarf(self):
        p = self.p
        f = self.q["phase"]
        flap = math.sin(f * 2) * 0.9 if f is not None else 0
        if self.view == SIDE:
            p.put(p.limb(self.pts([(0.4, -31), (0, -27)]), (4.2, 4.8)), self.w["skin"], lift=-0.22)
            drift = -1.1 if f is not None else -0.3
            p.put(p.limb(self.pts([(-3.2, -26.6), (-5.3 + drift, -24.0 - flap * 0.3), (-5.5 + drift * 1.4, -21.4 + flap * 0.3), (-6.0 + drift * 2.0 - flap * 0.5, -18.8 + flap * 0.5)]), (2.4, 2.5, 2.2, 1.5)), OCHRE, lift=-0.06)
            p.put(p.blob(self.pts([(-3.9, -28.2), (-1.0, -29.0), (2.6, -28.6), (4.4, -27.4), (3.9, -25.4), (0.6, -24.6), (-3.2, -25.4)]), 1.9), OCHRE)
            p.fold(self.pts([(-3.4, -27.0), (0.4, -26.0), (3.8, -26.8)]), 0.9, 0.22)
        elif self.view == BACK:
            p.put(p.blob(self.pts([(-4.7, -28.6), (-2.6, -30.4), (0, -30.8), (2.6, -30.4), (4.7, -28.6), (4.5, -26.2), (0, -25.2), (-4.5, -26.2)]), 1.9), OCHRE)
            p.fold(self.pts([(-4.4, -28.0), (0, -26.9), (4.3, -28.0)]), 0.9, 0.22)
            p.put(p.limb(self.pts([(1.4, -26.6), (2.3, -22.8), (1.7 + flap * 0.6, -19.4)]), (2.6, 2.8, 1.8)), OCHRE, lift=-0.02)
        else:
            p.put(p.limb(self.pts([(0, -31), (0, -26.8)]), (4.4, 5.0)), self.w["skin"], lift=-0.22)
            p.put(p.limb(self.pts([(3.0, -27.2), (4.1, -23.4), (3.3 + flap * 0.5, -20.4)]), (2.6, 2.7, 1.8)), OCHRE, lift=-0.04)
            p.put(p.blob(self.pts([(-5.0, -28.0), (-2.6, -28.4), (0, -27.4), (2.8, -28.4), (5.0, -28.0), (4.7, -25.9), (1.8, -24.4), (-1.8, -24.4), (-4.7, -25.9)]), 1.9), OCHRE)
            p.fold(self.pts([(-4.4, -27.2), (0, -25.7), (4.3, -27.0)]), 0.9, 0.22)

    def head(self):
        p, hx, hy = self.p, self.hx, self.hy
        h = lambda pts: [(hx + x, hy + y) for x, y in pts]
        key = {"k": (self.w["hair"], 1), "e": (self.w["hair"], 0), "w": (BONE, 3), "u": (self.w["skin"], 1), "x": (self.w["skin"], 2), "n": (self.w["skin"], 4), "q": (self.w["skin"], 1), "m": (CRIMSON, 0), "b": (self.w["skin"], 1), "c": (CRIMSON, 2)}
        if self.q["blink"]:
            key["w"] = key["e"] = (self.w["skin"], 1)
        U, V = p.X - hx, p.Y - hy

        def strands(cx, cy, n=17):
            a = np.arctan2(V - cy, U - cx)
            wave = np.sin(a * n + noise(U + 50, V + 50, 3, 8) * 5)
            p.mod(wave > 0.55, 0.17); p.mod(wave < -0.72, -0.17)
        if self.view == BACK:
            for s in (-1, 1):
                p.put(p.oval(hx + s * 4.6, hy + 1.3, 1.0, 1.5), self.w["skin"], lift=-0.05 if s < 0 else -0.16)
            p.put(p.limb([(hx, hy + 2), (hx, hy + 7)], (5.0, 5.0)), self.w["skin"], lift=-0.14)
            p.put(p.blob(h([(-4.9, 1.0), (-5.5, -2.9), (-4.2, -6.0), (-1.0, -7.4), (2.4, -7.0), (4.8, -5.2), (5.4, -2.2), (5.0, 0.6), (4.6, 2.9), (3.4, 2.3), (2.3, 4.3), (1.1, 2.9), (-0.2, 4.9), (-1.5, 3.0), (-2.9, 3.9), (-3.7, 2.2), (-4.9, 2.6)]), 3.0), self.w["hair"], lift=0.02, cast=0.12)
            strands(0, -5.5)
        elif self.view == SIDE:
            p.put(p.blob(h([(-5.2, -2.0), (-5.0, 2.0), (-3.6, 4.4), (0, 4.0), (1.5, -2), (-1, -6)]), 2.4), self.w["hair"], lift=-0.1)
            p.put(p.blob(h([(-1.6, -4.0), (3.9, -4.0), (4.2, -1.0), (4.5, 0.6), (5.3, 2.4), (4.5, 3.0), (4.3, 4.6), (3.9, 6.2), (1.8, 6.8), (-0.6, 5.2), (-1.8, 2.6)]), 2.4), self.w["skin"], lift=0.05)
            p.mod((V > 3.2) & (U < 4.2) & (noise(U + 50, V + 50, 1.1, 3) > 0.30), -0.14)
            p.put(p.oval(hx - 1.3, hy + 1.4, 1.1, 1.6), self.w["skin"], lift=-0.04)
            p.put(p.blob(h([(-2.6, 3.6), (-4.7, 2.6), (-5.9, -1.6), (-4.9, -5.2), (-1.6, -7.4), (2.0, -7.0), (4.4, -5.0), (5.1, -2.4), (3.7, -2.9), (2.3, -1.9), (1.2, -2.9), (0.2, -1.2), (-0.6, -0.6), (-2.4, 0.2)]), 2.8), self.w["hair"], lift=0.02, cast=0.12)
            strands(-1.5, -6.5)
            p.dots(["kkk..", ".kkkk", "..we.", "..uu.", ".....", ".....", "...mm", "...b."], (hx + 2.9, hy - 1.2), key)
        else:
            p.put(p.blob(h([(-4.9, -1.5), (-4.6, 2.6), (4.6, 2.6), (4.9, -1.5), (0, -6.0)]), 2.4), self.w["hair"], lift=-0.18)
            for s in (-1, 1):
                p.put(p.oval(hx + s * 4.5, hy + 1.3, 1.05, 1.6), self.w["skin"], lift=-0.05 if s < 0 else -0.16)
            p.put(p.blob(h([(-4.1, -3.6), (-4.25, 0.6), (-3.9, 3.9), (-2.1, 6.7), (1.9, 6.7), (3.8, 3.8), (4.15, 0.6), (4.0, -3.6), (0, -5.0)]), 2.8), self.w["skin"], lift=0.05)
            p.mod((V > 3.2) & (noise(U + 50, V + 50, 1.1, 3) > 0.30), -0.14)
            p.put(p.blob(h([(-4.9, 0.7), (-5.5, -2.9), (-4.2, -6.0), (-1.0, -7.4), (2.4, -7.0), (4.8, -5.2), (5.4, -2.2), (4.8, 0.9), (4.1, -1.8), (2.8, -3.4), (1.7, -2.5), (0.3, -3.9), (-1.5, -2.3), (-2.8, -3.7), (-4.0, -1.6)]), 2.8), self.w["hair"], lift=0.02, cast=0.12)
            strands(-2, -8)
            p.mod((V > 1.8) & (V < 4.2) & (abs(U) > 2.5 + V * 0.1), -0.13)
            p.dots(["...........", "kkk.....kkk", "..kkk.kkk..", ".eee.x.eee.", ".uwe.n.weu.", "..uu.n..uu.", ".....nq.c..", "....xqq..c.", ".....qq....", "...bbbbb...", "..bmmmmmb..", "....bbb...."], (hx, hy - 1.9), key)

    def draw(self):
        view, behind = self.view, self.q["behind"]
        self.scabbard(); self.legs()
        if view == SIDE:
            self.arm("O"); self.pouch(); self.skirt(); self.torso()
            start = self.arm("W") if "W" in behind else None  # alzado, pasa por detrás de la cabeza
            self.scarf(); self.head()
            start = start or self.arm("W")
        else:
            starts = {w: self.arm(w) for w in behind}
            self.skirt(); self.pouch(); self.torso()
            starts |= {w: self.arm(w) for w in ("O", "W") if w not in behind}
            start = starts["W"]
            for part in (self.head, self.scarf) if view == BACK else (self.scarf, self.head):
                part()
        out = self.p.image()
        assert not out[:, [0, -1], 3].any() and not out[[0, -1], :, 3].any(), "se sale del cuadro"
        if self.q["slash"]:
            self.trail(out, start, *self.q["slash"])
        return out

    def trail(self, out, at, a0, a1, strength):
        """Estela del filo: nace fina y se ensancha hacia donde va la espada; se dibuja por detrás de lo que tapa."""
        p = self.p
        if self.view == BACK:
            a0, a1 = 180 - a0, 180 - a1
        r, ang = np.hypot(p.X - at[0], p.Y - at[1]), np.degrees(np.arctan2(p.Y - at[1], p.X - at[0]))
        tx, ty = self.tip[0] - at[0], self.tip[1] - at[1]
        end = math.degrees(math.atan2(ty, tx))
        a1 = end + 360 * round((a1 - end) / 360)
        span, far = a1 - a0, math.hypot(tx, ty)
        f = ((ang - a0) * np.sign(span)) % 360 / abs(span)
        thick = 11.0 * np.clip(f, 0, 1) ** 0.9 * strength
        mask = (f <= 1) & (r <= far) & (r >= far - thick)
        edge = (r > far - 0.9 - 0.9 * f) & (f > 0.15)
        streak = np.sin(r * 2.3) > 0.2
        for part, color in ((mask & (streak | (f > 0.5)), (122, 132, 152, 120)), (mask & (f > 0.35) & (r > far - thick * 0.6), (176, 182, 186, 190)), (mask & edge, (246, 238, 214, 255))):
            part = part & (out[:, :, 3] < 255)
            out[part] = color


# --- Gestos ----------------------------------------------------------------

def walk(view, n=8):
    """El pie que apoya va hacia atrás a velocidad constante, así no patina; el otro pasa por el aire."""
    frames = []
    for i in range(n):
        u, feet, rolls = i / n, [], []
        for k in (0, 1):
            v = (u + 0.5 * k) % 1.0
            if v < 0.6:
                x, y, roll = 1 - 2 * v / 0.6, 0.0, -14 if v < 0.07 else 26 * max(0.0, (v - 0.42) / 0.18)
            else:
                t = (v - 0.6) / 0.4
                x, y, roll = -1 + 2 * (t * t * (3 - 2 * t)), -3.4 * math.sin(math.pi * min(1, t * 1.05)), 34 * (1 - t) ** 1.5 - 14 * t ** 2
            feet.append((x, y)); rolls.append(roll)
        phase = math.tau * u
        swing = math.cos(phase)  # +1: el pie 0 delante
        bob = -0.75 * math.cos(2 * phase + math.pi * 0.75) + 0.4
        if view == SIDE:
            q = rest(view, feet=[(x * 6.2, y + (-0.5 if k == 0 else 0.3)) for k, (x, y) in enumerate(feet)], rolls=rolls, lean=1.2,
                     W=(104 - 12 * swing, 64 - 12 * swing), O=(88 + 28 * swing, 58 + 30 * swing), weapon=32 - 6 * swing)
        else:
            d = 1 if view == FRONT else -1
            q = rest(view, feet=[(s * 3.7, x * 1.9 * d + y) for s, (x, y) in zip((-1, 1), feet)], shift=0.7 * math.sin(phase),
                     W=(114 - 7 * swing, 96 - 16 * swing), O=(64 - 7 * swing, 92 - 14 * swing), weapon=112 - 6 * swing)
        frames.append((q | dict(phase=phase, crouch=bob), 0.095))
    return frames


def run(view, n=8, armed=False):
    """Carrera: zancada larga y los dos pies en el aire entre apoyos. Para explorar, espada envainada; en combate, en la mano."""
    frames = []
    for i in range(n):
        u, feet, rolls = i / n, [], []
        for k in (0, 1):
            v = (u + 0.5 * k) % 1.0
            if v < 0.36:
                t = v / 0.36
                x, y, roll = 1 - 2 * t, 0.0, -10 * (1 - t) + 34 * max(0, t - 0.5) * 2
            else:
                t = (v - 0.36) / 0.64
                x, y, roll = -1 + 2 * (t * t * (3 - 2 * t)), (-6.2 if view == SIDE else -7.6) * math.sin(math.pi * min(1, t ** 0.75)), 62 * (1 - t) ** 1.2 - 10 * t
            feet.append((x, y)); rolls.append(roll)
        phase = math.tau * u
        swing = math.cos(phase)
        bob = (1.1 if view == SIDE else 1.8) * math.cos(2 * phase - math.tau * 0.36) - 0.2
        if view == SIDE:
            q = rest(view, feet=[(x * 9.0 - 0.6, y + (-0.5 if k == 0 else 0.3)) for k, (x, y) in enumerate(feet)], rolls=rolls, lean=2.8, shift=0.6,
                     W=(96 - 50 * swing, 14 - 44 * swing), O=(92 + 50 * swing, 8 + 44 * swing))
        else:
            d = 1 if view == FRONT else -1
            q = rest(view, feet=[(s * 2.9, x * 2.6 * d + y) for s, (x, y) in zip((-1, 1), feet)], shift=0.8 * math.sin(phase), lean=0.0,
                     W=(122 - 8 * swing, 62 + (-150 if swing > 0 else 40) * abs(swing) * 0.55), O=(58 - 8 * swing, 118 - (-150 if swing < 0 else 40) * abs(swing) * 0.55))
        hands = dict(weapon=None, behind=() if view != BACK else ("W",) if swing > 0.1 else ("O",) if swing < -0.1 else ("W", "O"))
        if armed:  # la espada va baja: hacia atrás de perfil, abierta de frente
            hands = dict(W=(134 - 12 * swing, 110 - 14 * swing), weapon=158 - 8 * swing) if view == SIDE else dict(W=(128 - 6 * swing, 108 - 10 * swing), weapon=130 - 8 * swing)
        frames.append((q | dict(phase=phase, crouch=bob) | hands, 0.036 if armed else 0.045))
    return frames


def strike(view, heavy=False):
    """Espadazo: recoge, aguanta, suelta con estela y deja el peso caer antes de volver. El normal dura 0,58 s; el fuerte, 0,83."""
    if view == SIDE:
        k = [dict(lean=-2, crouch=1.2, shift=-1, W=(150, -115), O=(62, 25), weapon=-135, feet=[(-6, -0.5), (3, 0.3)]),
             dict(lean=-5.5, crouch=2.4, shift=-2.4, W=(232, -100), O=(18, -12), weapon=-186, feet=[(-7, -0.5), (3.4, -1.6)], head=(0.8, 0)),
             dict(lean=6, crouch=4.4, shift=3.4, W=(4, 6), O=(150, 118), weapon=4, feet=[(-10, -0.5), (10, 0.3)], head=(0.8, 0.8)),
             dict(lean=7.5, crouch=5.4, shift=3.6, W=(60, 48), O=(140, 105), weapon=54, feet=[(-10, -0.5), (10, 0.3)], head=(0.8, 1.6)),
             dict(lean=3.5, crouch=2.4, shift=1.2, W=(88, 45), O=(105, 70), weapon=40, feet=[(-6, -0.5), (6, 0.3)])]
        k[0]["W"] = (160, 250); k[1]["W"] = (232, 262); k[0]["weapon"] = -130 + 360; k[1]["weapon"] = -170 + 360
        k[2]["W"] = (364, 366); k[2]["weapon"] = 364; k[3]["W"] = (414, 408); k[3]["weapon"] = 412
        k[4]['W'] = (448, 405); k[4]['weapon'] = 400
        for q in k[:2]:
            q["behind"] = ("W",)
        for q in k[2:4]:
            q["rolls"] = (30, 0)
        swing = [(-150, -40, 0.7), (-130, 6, 1.0), (-20, 52, 0.5)]
    else:
        k = [dict(shift=0.8, crouch=0.6, W=(195, 265), O=(62, 95), weapon=288),
             dict(shift=1.8, crouch=1.4, lean=1.6, W=(226, 286), O=(44, 66), weapon=322, head=(0.6, 0)),
             dict(shift=-1, crouch=4.4, lean=-1.6, W=(105, 66), O=(34, 10), weapon=80, head=(0, 1.6)),
             dict(shift=0, crouch=4.8, lean=1, W=(74, 46), O=(42, 36), weapon=52, head=(0.8, 2.2)),
             dict(crouch=2.2, W=(102, 82), O=(54, 100), weapon=100, head=(0, 0.8))]
        swing = [(250, 170, 0.7), (236, 92, 1.0), (130, 58, 0.5)]
        if view == BACK:
            k[0].update(W=(138, 128), weapon=140); k[1].update(W=(158, 164), weapon=176, crouch=3.0, lean=-1.5, shift=-1)
            k[2].update(W=(236, 262), weapon=268, crouch=1.6, head=(0, -0.6), lean=1.5, behind=("W",)); k[3].update(W=(262, 288), weapon=300, crouch=1.8, lean=2, behind=("W",))
            k[4].update(W=(160, 130), weapon=160)
            swing = [(165, 215, 0.7), (150, 268, 1.0), (230, 302, 0.5)]
    r = rest(view)
    k = [r | q for q in k]
    if view != SIDE:
        for q in k[2:4]:
            q["feet"] = [(-6.6, 0.8), (5.4, -1.2)]
    r_out = r if view != SIDE else r | dict(W=(466, 422), weapon=398)
    smear = mix(k[1], k[2], 0.55) | dict(slash=swing[0], behind=k[1]["behind"] if view == SIDE else k[2]["behind"])
    if view == SIDE:  # por encima de la cabeza, sin cruzar la cara
        smear |= dict(W=(262, 284), weapon=286)
    shots = [mix(r, k[0], 0.55), k[0], k[1], k[1] | dict(crouch=k[1]["crouch"] + 0.8), smear, k[2] | dict(slash=swing[1]), k[3] | dict(slash=swing[2]), k[3], mix(k[3], k[4], 0.7), mix(k[4], r_out, 0.55)]
    return list(zip(shots, (0.06, 0.08, 0.11, 0.08, 0.04, 0.07, 0.09, 0.11, 0.10, 0.09) if heavy else (0.03, 0.05, 0.08, 0.05, 0.04, 0.06, 0.07, 0.07, 0.07, 0.06)))


def idle(view):
    return [(rest(view), 0.62), (rest(view, crouch=0.75), 0.62)]


def render(job):
    view, pose, look, kind = job
    return kind(view, pose, look).draw()


def charge(view):
    return run(view, armed=True)
