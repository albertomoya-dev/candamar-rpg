"""Toda la gente a la escala nueva: fichas de aspecto sobre el cuerpo articulado. Uso: python gente.py [nombre ...]
Deja cada hoja y su libro de fotogramas en assets/img/gente2."""
import json, math, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import campo, cuerpo
from cuerpo import *
from pieza import *

OUT = Path(__file__).resolve().parents[3] / "assets/img/gente2"
ORC = ramp("26332c 3f5640 62794b 89995f b3bb7e")
GREY = ramp("4b4852 77747a a5a29f cdc9c0 efeade")
GINGER = ramp("3d1a1c 752f24 ac5529 d3843f edb468")
BLOND = ramp("4a3222 7d5a30 b48b43 dab866 f2de9a")
MAIL = ramp("1c1e28 363b48 565d69 808990 b3b9b8")
WINE = ramp("2a141c 4c222b 74353a 9a5148 bd7a5f")
TEAL = ramp("18272d 284048 42626a 668a8c 97b3ac")
SAGE = ramp("232823 3a4337 59644e 7f8a69 a9b08b")


class Person(Body):
    def g(self, key, default=None):
        return self.w.get(key, default)

    # --- ropa ---
    def torso(self):
        p, view, cloth = self.p, self.view, self.w["cloth"]
        vest, strap, belt = self.g("vest"), self.g("strap"), self.g("belt", LEATHER)
        f = self.g("bust", 0)
        if view == SIDE:
            p.put(p.blob(self.pts([(-2.4, -28.4), (2.6, -28.6), (4.9, -26.0), (5.2 + f, -22.8), (4.3, -19.6), (4.1, -16.6), (-4.1, -16.6), (-4.2, -19.8), (-5.0, -23.6), (-4.6, -26.8)]), 3.2), cloth)
            if vest:
                p.put(p.blob(self.pts([(-2.6, -28.2), (1.0, -28.4), (2.4, -25), (2.5, -21), (2.0, -18.2), (-3.9, -18.2), (-4.6, -23.4), (-4.3, -26.6)]), 2.4), vest)
                p.mod((abs(self.LX - 1.5) < 0.36) & (np.floor(self.LY) % 2 == 0), 0.2)
            if strap:
                p.put(p.limb(self.pts([(3.4, -27.0), (0.4, -22.4), (-3.4, -17.6)]), (1.5,) * 3), strap, lift=-0.05)
            w = 4.5
        else:
            narrow = self.g("narrow", 0)
            n = lambda pts: [(x - math.copysign(narrow, x) if abs(x) > 3.5 else x, y) for x, y in pts]
            p.put(p.blob(self.pts(n([(-3.3, -28.2), (3.3, -28.8), (6.6, -27.7), (6.9, -24.2), (5.2, -19.8), (5.1, -16.6), (-5.1, -16.6), (-5.2, -19.6), (-6.9, -22.9), (-6.6, -26.2)])), 3.4), cloth)
            p.fold(self.pts([(-5.6, -23.2), (-2.5, -20.6)]), 0.9, 0.16); p.fold(self.pts([(5.7, -23.0), (3.0, -20.2)]), 0.9, 0.16)
            if vest and view == BACK:
                p.put(p.blob(self.pts([(-5.2, -27.4), (0, -28.4), (5.2, -27.6), (5.1, -22.8), (4.6, -18.4), (-4.6, -18.4), (-5.1, -22.8)]), 2.6), vest)
                p.mod((abs(self.LX) < 0.4) & (np.floor(self.LY) % 2 == 0), 0.2)
                p.fold(self.pts([(-3.6, -24), (-1.4, -20)]), 0.9, 0.14); p.fold(self.pts([(3.6, -24), (1.4, -20)]), 0.9, 0.14)
            elif vest:
                for s in (-1, 1):
                    p.put(p.blob(self.pts([(s * 2.0, -28.2), (s * 5.3, -27.3), (s * 5.1, -22.8), (s * 4.6, -18.6), (s * 1.7, -18.3), (s * 1.3, -23.0)]), 1.9), vest)
                    p.mod((abs(self.LX - s * 2.5) < 0.36) & (np.floor(self.LY) % 2 == 0), 0.2)
            if strap:
                p.put(p.limb(self.pts([(-4.9, -27.2), (0.2, -22.4), (5.6, -17.4)]), (1.5,) * 3), strap, lift=-0.05)
            w = 5.6 - narrow
        if self.g("mail"):
            hit = (self.LY < -18.5) & p.last
            p.mod(hit & ((np.floor(self.LX * 1.1) + np.floor(self.LY * 1.25)) % 2 == 0), 0.15); p.mod(hit & (self.LY > -28) & (np.floor(self.LY * 1.25) % 2 == 0), -0.07)
        if belt:
            p.put(p.blob(self.pts([(-w, -18.7), (w, -18.7), (w, -16.5), (-w, -16.5)]), 1.0, False), belt, lift=-0.10)
            if view != BACK and self.g("buckle", True):
                x = 0 if view == FRONT else 4.0
                p.put(p.blob(self.pts([(x - 1.4, -19.1), (x + 1.2, -19.1), (x + 1.2, -16.1), (x - 1.4, -16.1)]), 0.9, False), GOLD)
                if view == FRONT:
                    p.mod((abs(self.LX) < 0.5) & (abs(self.LY + 17.6) < 0.6), -0.55)
        if "detail" in self.w:
            self.w["detail"](self)

    def gown(self):
        """Falda o túnica larga, hasta el tobillo."""
        p, m, cloth = self.p, self.m, self.g("skirt", self.w["cloth"])
        low, wide = self.g("hem", -2.6), self.g("flare", 8.2)
        c = self.dx
        if self.view == SIDE:
            pts = [self.at(-4.0, -18), self.at(4.0, -18), (c + wide * 0.62, -11), (c + wide * 0.78, low - 0.6), (c + wide * 0.4, low + 0.7), (c, low), (c - wide * 0.5, low + 0.9), (c - wide * 0.86, low - 0.4), (c - wide * 0.66, -11)]
            folds = [((-1.8, -17), (-wide * 0.5, low)), ((0.6, -17), (0.8, low)), ((2.6, -17), (wide * 0.5, low))]
        else:
            pts = [self.at(-5.0, -18), self.at(5.0, -18), (c + wide * 0.84, -11), (c + wide, low - 0.6), (c + wide * 0.6, low + 0.6), (c + wide * 0.2, low - 0.1), (c - wide * 0.25, low + 0.8), (c - wide * 0.65, low + 0.2), (c - wide, low - 0.3), (c - wide * 0.86, -11)]
            folds = [((-3.2, -17), (-wide * 0.65, low)), ((-1.0, -17), (-wide * 0.22, low)), ((1.6, -17), (wide * 0.3, low)), ((3.6, -17), (wide * 0.7, low))]
        p.put(p.blob(pts, 3.0), cloth, lift=-0.03)
        for a, b in folds:
            p.fold([self.at(*a), (c + b[0] * m, b[1])], 1.4, 0.2)
        p.mod(p.Y > low - 1.6, -0.14)
        if "over" in self.w:
            self.w["over"](self, low, wide)

    def skirt(self):
        if self.g("gown"):
            self.gown()
        else:
            keep = self.w
            self.w = keep | dict(cloth=self.g("skirt", keep["cloth"]))
            super().skirt()
            self.w = keep

    def pouch(self):
        if self.g("pouch"):
            super().pouch()

    def scabbard(self):
        if self.g("sword"):
            super().scabbard()

    def arm(self, which):
        p, view = self.p, self.view
        up, fore = self.q[which][:2]
        sleeve, bracer = self.g("sleeve", self.w["cloth"]), self.g("bracer", LEATHER)
        far = view == SIDE and which == "O"
        if view == SIDE:
            start = self.at(*((-0.6, -25.2) if which == "W" else (2.0, -25.4)))
        else:
            n = self.g("narrow", 0)
            start = self.at(-6.2 + n if which == "W" else 6.2 - n, -25.0)
            if view == BACK:
                up, fore = 180 - up, 180 - fore
        k, t = self.g("arm", 1.0), self.g("thick", 1.0)
        elbow = polar(start, up, 5.9 * k); hand = polar(elbow, fore, 5.7 * k)
        dark = -0.18 if far else 0.0
        p.put(p.limb([start, elbow, polar(elbow, fore, 2.6)], (5.1 * t, 4.4 * t, 4.0 * t)), sleeve or self.w["skin"], lift=dark)
        if sleeve:
            a = math.radians(fore + 90); e = polar(elbow, fore, 0.4)
            p.fold([(e[0] + math.cos(a) * 1.9, e[1] + math.sin(a) * 1.9), (e[0] - math.cos(a) * 1.9, e[1] - math.sin(a) * 1.9)], 0.9, 0.18)
        if which == "W" and self.g("patch"):
            q = polar(start, up, 1.8)
            p.put(p.blob([(q[0] - 1.5, q[1] - 1.0), (q[0] + 0.9, q[1] - 1.5), (q[0] + 1.1, q[1] + 1.0), (q[0] - 1.1, q[1] + 1.5)], 0.8, False), self.g("patch"), lift=-0.14, sep=False, cast=0)
        if which == "W" and self.g("pauldron"):
            q = polar(start, up, 0.6)
            p.put(p.oval(q[0], q[1] - 0.6, 3.9, 3.3), self.g("pauldron"), lift=0.02 + dark)
            p.put(p.oval(q[0] - 0.4, q[1] - 1.0, 0.8, 0.8), IRON, lift=0.1, sep=False, cast=0.1)
        p.put(p.limb([polar(elbow, fore, 1.9), polar(elbow, fore, 4.3)], (4.0 * t, 3.4 * t)), bracer or sleeve or self.w["skin"], lift=dark)
        fist(p, hand, self.w["skin"], 1 if (which == "W") == (view != BACK) else -1, 1.95 * self.g("fist", 1.0))
        if far:
            p.mod(p.last, dark)
        self.hands[which] = hand
        if which == "W" and "held" in self.w:
            self.w["held"](self, hand)
            fist(p, hand, self.w["skin"], 1 if view != BACK else -1, 1.95)
        return start

    def scarf(self):
        if self.g("scarf", True):
            super().scarf()
        else:
            p = self.p
            if self.view != BACK:
                p.put(p.limb(self.pts([(0.2, -31), (0, -27)]), (4.4, 5.0)), self.w["skin"], lift=-0.2)
            if "collar" in self.w:
                self.w["collar"](self)

    # --- cabeza ---
    def face(self, rows, extra={}):
        p, hx, hy, skin = self.p, self.hx, self.hy, self.w["skin"]
        brow = self.g("brow", self.w["hair"])
        key = {"k": (brow, 1), "e": (HAIR, 0), "w": (BONE, 3), "u": (skin, 1), "x": (skin, 2), "n": (skin, 4), "q": (skin, 1), "b": (skin, 1), "m": (CRIMSON, 0), "r": (ROSE, 2), "t": (BONE, 4), "B": (self.g("beard", brow), 2)} | extra
        if self.q["blink"]:
            key["w"] = key["e"] = (skin, 1)
        p.dots(rows, (hx, hy - 1.9) if self.view == FRONT else (hx + 2.9, hy - 1.2), key)

    def skull(self, jaw=0.0):
        """Cara y orejas sin pelo."""
        p, hx, hy, skin = self.p, self.hx, self.hy, self.w["skin"]
        h = lambda pts: [(hx + x, hy + y) for x, y in pts]
        ear = self.g("ear", 0)
        if self.view == SIDE:
            p.put(p.blob(h([(-4.6, -3.0), (-1.6, -6.0), (2.6, -5.8), (4.2, -3.4), (4.2, -1.0), (4.5, 0.6), (5.2, 2.3), (4.5, 3.0), (4.4 + jaw, 4.6), (3.9 + jaw, 6.2), (1.8, 6.9), (-1.2, 5.2), (-3.9, 3.2)]), 2.6), skin, lift=0.05)
            p.put(p.blob(h([(-1.9, 2.8), (-2.6, 0.6), (-2.4 - ear, -1.2 - ear * 0.6), (-0.7, 0.0), (-0.6, 2.2)]), 1.0), skin, lift=-0.02)
        else:
            for s in (-1, 1):
                p.put(p.blob(h([(s * 4.0, 2.6), (s * 4.2, 0.0), (s * (5.4 + ear), -0.6 - ear * 0.7), (s * 5.4, 1.8)]), 1.0), skin, lift=-0.05 if s < 0 else -0.16)
            p.put(p.blob(h([(-4.2, -3.6), (-4.35, 0.6), (-3.9 - jaw, 3.9), (-2.1 - jaw, 6.7), (2.1 + jaw, 6.7), (3.9 + jaw, 3.8), (4.35, 0.6), (4.2, -3.6), (2.4, -6.2), (-2.4, -6.2)]), 2.8), skin, lift=0.05)

    def mane(self, pts, amount=0.17, at=(-2, -8), n=17, lift=0.02, colors=None):
        p, hx, hy = self.p, self.hx, self.hy
        p.put(p.blob([(hx + x, hy + y) for x, y in pts], 2.8), colors or self.w["hair"], lift=lift, cast=0.12)
        U, V = p.X - hx, p.Y - hy
        wave = np.sin(np.arctan2(V - at[1], U - at[0]) * n + noise(U + 50, V + 50, 3, 8) * 5)
        p.mod(wave > 0.55, amount); p.mod(wave < -0.72, -amount)

    def head(self):
        p = self.p
        keep = p.X, p.Y, p.place
        p.focus(self.hx, self.hy)
        self.w["head"](self) if "head" in self.w else super().head()
        p.X, p.Y, p.place = keep

    def draw(self):
        self.hands = {}
        view, behind = self.view, self.q["behind"]
        back = self.g("back")
        if back and view != BACK:
            back(self)
        self.scabbard(); self.legs()
        if view == SIDE:
            self.arm("O"); self.pouch(); self.skirt(); self.torso()
            if "W" in behind:
                self.arm("W")
            self.scarf(); self.head()
            if "W" not in behind:
                self.arm("W")
        else:
            for w in behind:
                self.arm(w)
            self.skirt(); self.pouch(); self.torso()
            if back and view == BACK:
                back(self)
            for w in ("O", "W"):
                if w not in behind:
                    self.arm(w)
            for part in (self.head, self.scarf) if view == BACK else (self.scarf, self.head):
                part()
        if "last" in self.w:
            self.w["last"](self)
        out = self.p.image()
        assert not out[:, [0, -1], 3].any() and not out[[0, -1], :, 3].any(), "se sale del cuadro"
        return out


# --- Fichas ---------------------------------------------------------------

def orc_head(b):
    b.skull(1.1)
    p, hx, hy, v = b.p, b.hx, b.hy, b.view
    h = lambda pts: [(hx + x, hy + y) for x, y in pts]
    if v == BACK:
        p.fold(h([(-2.5, 3.5), (2.5, 3.2)]), 0.9, 0.16)
        b.mane([(-1.9, -5.6), (-1.0, -9.6), (0.8, -11.2), (2.0, -9.4), (2.0, -5.0), (1.8, 0.8), (1.0, 4.8), (-0.2, 6.4), (-1.2, 4.4), (-1.8, 0.2)], n=9, at=(0, -14))
    elif v == SIDE:
        b.mane([(2.8, -5.6), (1.4, -9.0), (-1.0, -11.0), (-4.0, -10.2), (-6.0, -6.6), (-6.6, -2.0), (-7.4, 2.4), (-5.6, 1.0), (-4.6, -2.6), (-2.0, -5.2)], n=13)
        b.face(["kkkk..", ".kkkkk", "..we..", "..uu..", "......", "...qq.", "..t...", "..tmmm", "...bb."])
    else:
        b.mane([(-1.9, -4.6), (-2.3, -8.4), (-0.6, -11.4), (1.6, -10.6), (2.4, -7.4), (1.8, -4.4), (0.2, -3.2)], n=9, at=(0, -15))
        b.face(["...........", "kkk.....kkk", ".kkkk.kkkk.", ".eee.x.eee.", ".uwe.n.weu.", "..uu.n.uuu.", "....nnqq...", "....qqqq...", "..t.....t..", "..tmmmmmt..", "...bbbbb...", "...........", "....bbb...."])


def fur_mantle(b):
    p = b.p
    edge = [(-8.2, -24.4), (-6.6, -25.0), (-5.2, -23.0), (-3.4, -24.4), (-1.6, -22.6), (0.2, -24.0), (2.0, -22.6), (3.6, -24.4), (5.4, -23.2), (6.8, -25.0), (8.2, -24.6), (7.6, -28.2), (3.6, -30.2), (-3.6, -30.2), (-7.6, -28.0)]
    if b.view == SIDE:
        edge = [(x * 0.72 - 0.4, y) for x, y in edge]
    p.put(p.blob(b.pts(edge), 1.9, False), FUR, lift=0.04)
    t = np.sin(b.LX * 2.3 + b.LY * 1.4 + noise(b.LX + 50, b.LY + 90, 2, 4) * 5); p.mod(t > 0.4, 0.18); p.mod(t < -0.6, -0.18)


def orc_kit(b):
    p = b.p
    if b.view != BACK:
        x, y = (3.6, -15.6) if b.view == FRONT else (1.0, -15.4)  # cráneo pequeño al cinto
        p.put(p.oval(*b.at(x, y), 1.9, 2.0), BONE, lift=-0.06); p.put(p.oval(*b.at(x, y + 1.9), 1.1, 1.0), BONE, lift=-0.16)
        for s in (-0.7, 0.8):
            p.put(p.oval(*b.at(x + s, y + 0.2), 0.45, 0.6), NIGHT, value=0.1, sep=False, cast=0)


def dwarf_head(b):
    p, hx, hy, v = b.p, b.hx, b.hy, b.view
    h = lambda pts: [(hx + x, hy + y) for x, y in pts]
    beard = b.w["beard"]
    if v == BACK:
        b.mane([(-5.2, 1.0), (-5.8, -2.9), (-4.4, -6.4), (-1.0, -7.8), (2.6, -7.4), (5.0, -5.4), (5.7, -2.2), (5.4, 2.0), (4.6, 5.2), (2.6, 6.4), (1.6, 9.6), (0.8, 13.0), (-0.9, 12.6), (-1.6, 9.0), (-2.8, 6.4), (-4.6, 4.8)], at=(0, -6))
        p.put(p.blob(h([(-1.5, 7.6), (1.7, 7.8), (1.5, 9.6), (-1.3, 9.4)]), 0.8, False), GOLD)
        return
    b.skull()
    if v == SIDE:
        b.mane([(-1.0, 0.4), (-2.4, 4.6), (-4.9, 4.4), (-6.0, -1.6), (-5.0, -5.6), (-1.6, -7.8), (2.2, -7.2), (4.5, -5.0), (4.9, -2.9), (2.4, -3.2), (0.6, -2.0)], at=(-1.5, -6.5))
        b.mane([(-1.2, 1.6), (0.8, 3.2), (2.6, 2.4), (5.2, 2.9), (6.0, 5.0), (6.2, 8.6), (5.0, 12.4), (3.4, 15.0), (2.0, 12.0), (0.0, 9.6), (-1.6, 6.0)], colors=beard, at=(1, -3), n=15, lift=0.04)
        b.face([".kkkk.", "..kkkk", "..we..", "..uu.."])
        p.put(p.oval(hx + 4.7, hy + 1.5, 1.5, 1.4), b.w["skin"], lift=0.12)
    else:
        b.mane([(-5.0, 2.6), (-5.9, -2.6), (-4.6, -6.3), (-1.0, -7.9), (2.6, -7.4), (5.1, -5.4), (5.9, -2.2), (5.0, 2.8), (4.2, -1.6), (2.6, -3.9), (0, -4.3), (-2.8, -3.8), (-4.2, -1.4)])
        b.mane([(-4.7, 1.4), (-3.2, 3.2), (-1.4, 2.5), (0, 3.0), (1.4, 2.5), (3.2, 3.2), (4.7, 1.4), (5.3, 5.0), (4.7, 9.0), (3.0, 12.4), (1.4, 14.2), (0.9, 17.0), (-0.9, 17.0), (-1.4, 14.2), (-3.2, 12.2), (-4.8, 8.8), (-5.3, 5.0)], colors=beard, at=(0, -5), n=19, lift=0.04)
        p.put(p.blob(h([(-1.5, 12.8), (1.5, 12.8), (1.4, 14.6), (-1.4, 14.6)]), 0.8, False), GOLD)
        b.face(["...........", "kkkk...kkkk", ".kkkk.kkkk.", ".eee.x.eee.", ".uwe.n.weu.", "..uu.n.uu.."])
        p.put(p.oval(hx + 0.1, hy + 1.7, 1.6, 1.35), b.w["skin"], lift=0.12)
        p.put(p.limb(h([(-1.4, 5.2), (1.5, 5.2)]), (0.9, 0.9)), CRIMSON, value=0.1, sep=False, cast=0)


def axe(b):
    """Hacha a la espalda: el mango cruza y la hoja asoma por el hombro."""
    p = b.p
    a, c = (b.at(-6.4, -12), b.at(6.6, -32.0)) if b.view != SIDE else (b.at(-6.6, -13), b.at(-3.8, -33.0))
    p.put(p.limb([a, c], (1.9, 1.9)), WOOD, lift=0.05)
    s = 1 if b.view != BACK else -1
    x, y = c
    blade_ = [(x - 0.8 * s, y - 2.2), (x + 2.4 * s, y - 4.6), (x + 5.4 * s, y - 3.0), (x + 5.8 * s, y + 1.2), (x + 4.0 * s, y + 4.6), (x + 1.8 * s, y + 2.8), (x - 0.6 * s, y + 2.0)]
    if b.view == SIDE:
        blade_ = [(x - (q - x), r) for q, r in blade_]
    p.put(p.blob(blade_, 1.6), IRON, lift=0.05)


def jimena_head(b):
    p, hx, hy, v = b.p, b.hx, b.hy, b.view
    bun = (-4.6, -6.0) if v == SIDE else (0.4, -8.4)
    p.put(p.oval(hx + bun[0], hy + bun[1], 3.1, 2.8), b.w["hair"], lift=0.06)
    p.mod(abs(np.hypot(p.X - hx - bun[0], (p.Y - hy - bun[1]) * 1.1) - 1.6) < 0.4, -0.2)
    if v == BACK:
        b.mane([(-4.9, 1.0), (-5.5, -2.9), (-4.2, -6.0), (-1.0, -7.2), (2.4, -7.0), (4.8, -5.2), (5.4, -2.2), (5.0, 1.0), (3.4, 3.6), (0, 4.6), (-3.4, 3.6)], at=(0.4, -8.4), n=19)
        return
    b.skull(-0.5)
    if v == SIDE:
        b.mane([(-1.0, 0.6), (-2.6, 3.2), (-4.7, 2.6), (-5.9, -1.6), (-4.9, -5.2), (-1.6, -7.2), (2.0, -6.8), (4.4, -4.9), (4.8, -2.6), (3.2, -3.4), (1.2, -1.9), (0.4, 1.8)], at=(-5, -6), n=15)
        b.face(["..kk..", ".....k", "..we..", "...u..", "....x.", "......", "...rr.", "...b.."])
    else:
        b.mane([(-4.8, 2.6), (-5.5, -2.6), (-4.2, -6.0), (-1.0, -7.3), (2.4, -7.0), (4.8, -5.2), (5.4, -2.2), (4.8, 2.4), (4.0, -0.6), (2.4, -3.6), (-0.4, -4.9), (-2.8, -3.2), (-4.0, -0.6)], at=(0.4, -8.4), n=19)
        b.face(["...........", "..kk...kk..", ".k.......k.", ".eee...eee.", "..we.n.we..", ".....n.....", ".c...nq..c.", ".....q.....", "...........", "....rrr....", ".....r....."], {"c": (ROSE, 3)})


def kerchief(b):
    """El pañuelo rojo de Jimena."""
    p = b.p
    if b.view == SIDE:
        p.put(p.blob(b.pts([(-3.6, -28.4), (1.6, -29.2), (4.2, -27.6), (3.4, -25.0), (-0.4, -25.2), (-3.6, -26.2)]), 1.7), CRIMSON); p.put(p.limb(b.pts([(-3.4, -27), (-5.6, -24.2)]), (2.2, 1.2)), CRIMSON, lift=-0.08)
    else:
        low = -24.2 if b.view == FRONT else -23.6
        p.put(p.blob(b.pts([(-4.2, -28.6), (0, -27.6) if b.view == FRONT else (0, -30), (4.2, -28.6), (2.8, -26.0), (0.2, low), (-2.8, -26.0)]), 1.7), CRIMSON); p.fold(b.pts([(-3.4, -27.6), (0, -26.0), (3.4, -27.6)]), 0.8, 0.2)


def apron(b, low, wide):
    p, m = b.p, b.m
    if b.view == BACK:
        p.put(p.limb([b.at(0, -17.6), b.at(1.6, -13.0), b.at(1.2, -9.4)], (1.4, 1.8, 1.2)), LINEN, lift=-0.05); p.put(p.limb([b.at(0, -17.6), b.at(-1.8, -13.6), b.at(-2.2, -11)], (1.4, 1.8, 1.2)), LINEN)
        return
    x0, x1 = (-4.0, 4.2) if b.view == FRONT else (0.6, 4.4)
    p.put(p.blob([b.at(x0, -18), b.at(x1, -18), (b.dx + x1 * 1.25, -10), (b.dx + x1 * 1.3, low - 2.4), (b.dx + (x0 + x1) / 2, low - 1.6), (b.dx + x0 * 1.3, low - 2.4), (b.dx + x0 * 1.25, -10)], 2.0), LINEN, lift=-0.02)
    p.fold([b.at((x0 + x1) / 2 - 1.2, -16), (b.dx + (x0 + x1) / 2 - 1.8, low - 2.4)], 1.1, 0.16)
    if b.view == FRONT:  # bolsillo remendado y tijeras
        p.put(p.blob([(b.dx + 0.8, -12.4), (b.dx + 4.0, -12.2), (b.dx + 4.0, -8.8), (b.dx + 0.9, -9.0)], 0.9, False), ROSE, lift=-0.06, cast=0.1)
        p.put(p.limb([(b.dx - 3.0, -16.4), (b.dx - 3.4, -11.6)], (1.3, 0.9)), IRON, lift=0.05); p.put(p.oval(b.dx - 3.0, -17, 1.1, 1.0), IRON, lift=-0.2)


def cushion(b):
    """Alfiletero en la muñeca."""
    h = b.hands.get("O")
    if h and b.view != BACK:
        p = b.p; x, y = h[0] + 0.6, h[1] - 2.9
        p.put(p.oval(x, y, 2.0, 1.6), CRIMSON, lift=0.08)
        for dx in (-1.0, 0.1, 1.1):
            p.put(p.oval(x + dx, y - 1.5, 0.42, 0.55), BONE, value=0.95, sep=False, cast=0)


def herald_head(b):
    p, hx, hy, v = b.p, b.hx, b.hy, b.view
    h = lambda pts: [(hx + x, hy + y) for x, y in pts]
    if v == BACK:
        b.mane([(-5.4, 2.6), (-5.7, -2.9), (-4.2, -6.0), (4.6, -5.4), (5.6, -2.2), (5.4, 2.8), (3.4, 4.6), (0, 4.2), (-3.4, 4.8)], at=(0, -9))
    else:
        b.skull()
        if v == SIDE:
            b.mane([(0.6, -1.2), (0.2, 3.6), (-2.4, 4.8), (-5.0, 3.8), (-5.9, -1.6), (-4.9, -5.2), (-1.6, -7.0), (4.4, -4.9), (4.4, -3.0)], at=(-1, -9))
            b.face([".kkk..", "....k.", "..we..", "..uu..", "......", "......", "..BBB.", "...mm."])
        else:
            b.mane([(-5.4, 3.6), (-5.9, -2.6), (-4.2, -6.0), (4.8, -5.2), (5.8, -2.2), (5.4, 3.6), (4.0, 2.4), (3.9, -2.2), (1.6, -3.4), (-2.0, -3.2), (-4.0, -1.8), (-4.1, 2.6)], at=(0, -9))
            b.face(["...........", ".kkk...kkk.", "...........", ".eee.x.eee.", ".uwe.n.weu.", "..uu.n.uu..", ".....nq....", "..BBBqBBB..", ".BBBBBBBBB.", "....mmm....", ".....b....."])
    s = -1 if v == BACK else 1  # boina con pluma
    p.put(p.blob(h([(-6.0 * s, -3.6), (-7.0 * s, -6.2), (-3.8 * s, -8.8), (1.6 * s, -9.2), (5.6 * s, -7.0), (5.6 * s, -4.2), (0, -5.2)]), 2.2), CRIMSON, lift=0.02)
    p.put(p.limb(h([(-5.4, -3.9), (0, -4.9), (5.4, -4.3)]), (1.5, 1.5, 1.5)), GOLD, lift=-0.05)
    p.put(p.blob(h([(-3.4 * s, -6.0), (-6.6 * s, -9.2), (-10.6 * s, -9.8), (-12.4 * s, -7.4), (-9.0 * s, -7.0)]), 1.4), LINEN, lift=0.04); p.fold(h([(-4 * s, -6.6), (-11.4 * s, -8.2)]), 0.6, 0.2)


def tabard(b):
    """Paño de heraldo: el sol sobre rojo y oro."""
    p = b.p
    if b.view == SIDE:
        p.put(p.blob(b.pts([(1.4, -28), (4.6, -26.4), (5.0, -22), (4.8, -11.0), (1.8, -10.2), (1.0, -20)]), 1.4), GOLD, lift=-0.08)
        return
    f = [(-4.0, -28.0), (4.0, -28.0), (4.4, -19), (5.0, -9.4), (0, -7.6), (-5.0, -9.4), (-4.4, -19)]
    p.put(p.blob(b.pts(f), 1.5, False), CRIMSON, lift=0.06)
    edge = p.last & ~shift(p.last, 1, 0) | p.last & ~shift(p.last, -1, 0) | p.last & ~shift(p.last, 0, -1)
    p.put(p.flat(edge), GOLD, value=0.62, sep=False, cast=0)
    c = b.at(0, -21.5)
    p.put(p.oval(*c, 2.1, 2.1), GOLD, lift=0.1)
    for k in range(8):
        a = k * math.pi / 4
        p.put(p.limb([(c[0] + math.cos(a) * 2.6, c[1] + math.sin(a) * 2.6), (c[0] + math.cos(a) * 3.8, c[1] + math.sin(a) * 3.8)], (1.0, 0.6)), GOLD, lift=0.1, sep=False, cast=0)
    p.put(p.limb(b.pts([(-4.6, -17.6), (4.6, -17.6)]), (1.8, 1.8)), LEATHER, lift=-0.06)


def scroll(b, hand):
    p = b.p; x, y = hand; s = -1 if b.view == BACK else 1
    p.put(p.blob([(x - 2.4, y - 5.6), (x + 2.6, y - 6.2), (x + 2.8, y + 6.0), (x - 2.0, y + 6.6)], 1.2, False), LINEN)
    for k in range(5):
        p.put(p.limb([(x - 1.2, y - 3.6 + k * 2), (x + 1.4 - (k % 2), y - 3.8 + k * 2)], (0.6, 0.6)), NIGHT, value=0.3, sep=False, cast=0)
    for yy in (y - 6.2, y + 6.4):
        p.put(p.limb([(x - 3.0, yy + 0.3), (x + 3.2, yy - 0.3)], (1.9, 1.9)), LINEN, lift=-0.1)


def tome_head(b):
    p, hx, hy, v = b.p, b.hx, b.hy, b.view
    h = lambda pts: [(hx + x, hy + y) for x, y in pts]
    if v == BACK:
        b.mane([(-5.0, 1.0), (-5.2, -2.9), (5.2, -2.6), (5.0, 1.0), (3.4, 4.0), (0, 4.6), (-3.4, 4.0)], at=(0, -9))
    else:
        b.skull()
        if v == SIDE:
            b.mane([(-0.8, -0.6), (-1.8, 3.4), (-4.4, 3.2), (-5.4, -1.6), (-3.6, -4), (1, -4)], at=(-1, -9))
            b.mane([(-0.4, 2.2), (2.2, 3.4), (5.0, 3.4), (5.8, 5.6), (5.0, 9.4), (3.4, 11.4), (1.6, 8.6), (0, 6.0)], colors=b.w["beard"], at=(1, -3), n=13, lift=0.04)
            b.face([".tttt.", "....tt", "..we..", ".uuu..", "...x.."])
        else:
            for s in (-1, 1):
                b.mane([(s * 4.0, -3), (s * 5.8, -1.6), (s * 5.6, 2.6), (s * 4.2, 3.2)], at=(0, -9))
            b.mane([(-4.2, 2.6), (-2.6, 3.9), (-1.0, 3.3), (0, 3.7), (1.0, 3.3), (2.6, 3.9), (4.2, 2.6), (4.2, 6.2), (2.8, 9.4), (0.4, 12.0), (-2.4, 9.6), (-4.2, 6.2)], colors=b.w["beard"], at=(0, -5), n=15, lift=0.04)
            b.face(["...........", ".ttt...ttt.", "tttt...tttt", ".eee.x.eee.", ".uwe.n.weu.", ".uuu.n.uuu.", "..x..nq.x..", "....nqq....", "...........", "...........", "....mmm...."])
    brim = h([(-9.6, -3.0), (-5.6, -4.6), (0, -5.0), (5.8, -4.6), (9.8, -2.6), (6.4, -1.9), (0, -2.7), (-6.0, -2.0)])
    p.put(p.blob(h([(-4.8, -4.0), (-4.4, -8.0), (-1.4, -9.8), (2.6, -9.2), (4.6, -7.0), (5.0, -4.0)]), 2.4), STRAW, lift=-0.04)
    p.put(p.blob(brim, 1.3), STRAW, lift=0.04); p.mod(np.sin((p.X - hx) * 2.1) > 0.5, -0.12)
    p.put(p.limb(h([(-4.8, -5.2), (0, -5.9), (5.0, -5.2)]), (1.6, 1.6, 1.6)), SAGE, lift=-0.1)


def cane(b, hand):
    p = b.p; x, y = hand
    p.put(p.limb([(x + 1.6, y - 3.6), (x + 0.4, y - 4.6), (x - 0.8, y - 3.0), (x, y), (x + 0.6, 0.6)], (2.0, 2.2, 2.0, 1.9, 1.6)), WOOD, lift=0.05)


def tome_shawl(b):
    p = b.p
    edge = [(-7.0, -24.0), (-3.6, -21.4), (0, -20.2), (3.6, -21.4), (7.0, -24.0), (6.4, -28.0), (2.8, -29.4), (-2.8, -29.4), (-6.4, -28.0)]
    if b.view == SIDE:
        edge = [(x * 0.74, y) for x, y in edge]
    p.put(p.blob(b.pts(edge), 2.2), SAGE); p.fold(b.pts([(-5, -26), (-1, -22)]), 1.0, 0.18); p.fold(b.pts([(5, -26), (1, -22)]), 1.0, 0.18)
    p.mod(np.floor(b.LX + b.LY) % 4 == 0, 0.08)


def hood(b):
    p, hx, hy, v = b.p, b.hx, b.hy, b.view
    h = lambda pts: [(hx + x, hy + y) for x, y in pts]
    c = PLUM
    if v == BACK:
        p.put(p.blob(h([(-6.0, 5.0), (-6.2, -2.0), (-4.6, -6.6), (-0.6, -9.2), (3.6, -7.6), (6.0, -3.4), (6.2, 5.0), (0, 6.6)]), 3.2), c)
        for a, e in (((-1.0, -8), (-3.4, 4)), ((1.2, -7.4), (2.6, 4.4))):
            p.fold(h([a, e]), 1.2, 0.2)
        return
    if v == SIDE:
        p.put(p.blob(h([(1.0, 6.2), (-4.6, 5.4), (-6.8, 0.6), (-6.6, -4.6), (-7.6, -7.4), (-3.6, -8.6), (1.4, -8.4), (4.2, -5.6), (3.4, -3.4), (1.8, 0.4)]), 3.0), c, lift=-0.1)
        b.skull(-0.3)
        b.mane([(1.0, -3.4), (4.4, -4.4), (3.8, -2.2), (1.8, -1.2), (1.0, 2.0)], at=(0, -8), n=11)
        p.put(p.blob(h([(2.2, 6.6), (-4.6, 6.0), (-6.8, 0.6), (-6.6, -4.6), (-7.6, -7.4), (-3.6, -8.6), (1.4, -8.4), (4.8, -5.8), (2.6, -4.6), (0.8, -1.4), (0.6, 3.0)]), 2.6), c)
        p.fold(h([(-5, -6), (-4.0, 4)]), 1.2, 0.2)
        b.face([".kkk..", "....k.", "..we..", "..uu..", "......", "......", "...mm.", "...b.."])
        return
    p.put(p.blob(h([(-6.4, 6.4), (-6.4, -2.0), (-4.6, -6.6), (-0.6, -9.4), (3.8, -7.8), (6.2, -3.4), (6.4, 6.4)]), 3.0), c, lift=-0.14)
    b.skull(-0.3)
    b.mane([(-4.4, 1.8), (-4.6, -3), (0, -5.2), (4.6, -3), (4.4, 1.8), (3.6, -1.2), (0.8, -3.8), (-2.6, -2.2)], at=(0, -9))
    for s in (-1, 1):
        p.put(p.blob(h([(0, -9.4), (s * 4.0, -7.8), (s * 6.3, -3.4), (s * 6.6, 3.0), (s * 5.0, 7.4), (s * 3.4, 6.6), (s * 4.4, 2.0), (s * 4.4, -2.0), (s * 2.6, -5.2), (0, -6.4)]), 1.9), c, lift=0.03 if s < 0 else -0.04)
    b.face(["...........", ".kkk...kkk.", "...........", ".eee...eee.", ".uwe.n.weu.", "..u..n..u..", ".....nq....", "..x..q..x..", "...........", "...mmmmm...", "....bbb...."])
    for s in (-1, 1):
        p.put(p.oval(hx + s * 4.4, hy + 3.4, 0.8, 1.1), GOLD, lift=0.15, cast=0)


def bundle(b):
    """Fardo de la buhonera, con una sartén y rollos de tela."""
    p = b.p
    if b.view == SIDE:
        p.put(p.blob(b.pts([(-3.0, -29), (-8.6, -31), (-12.4, -27), (-12.0, -19), (-8, -16.6), (-3.4, -18)]), 3.0), OCHRE, lift=-0.05); p.put(p.limb(b.pts([(-10.6, -32.4), (-4.4, -31.8)]), (4.0, 4.0)), ROSE)
    else:
        p.put(p.blob(b.pts([(-9.4, -30), (0, -32), (9.4, -30), (10.4, -23), (8.6, -17), (-8.6, -17), (-10.4, -23)]), 3.2), OCHRE, lift=-0.05)
        p.put(p.limb(b.pts([(-10.6, -32.4), (10.6, -32.2)]), (4.4, 4.4)), ROSE); p.put(p.oval(*b.at(-10.8, -32.4), 1.7, 2.2), LINEN)
        if b.view == BACK:
            p.put(p.limb(b.pts([(-4, -31), (-4.4, -17.4)]), (1.4, 1.4)), LEATHER); p.put(p.limb(b.pts([(4, -31), (4.4, -17.4)]), (1.4, 1.4)), LEATHER)
            p.put(p.oval(*b.at(6.8, -20), 3.4, 3.4), IRON, lift=-0.1); p.put(p.oval(*b.at(6.8, -20), 2.3, 2.3), IRON, value=0.3, sep=False, cast=0)


def sash(b):
    p = b.p
    if b.view == BACK:
        return
    for k, c in enumerate((ROSE, OCHRE, BLUE)):  # cordones de colores al cinto
        x = (-3.6 if b.view == FRONT else 0.4) + k * 1.5
        p.put(p.limb([b.at(x, -17), b.at(x - 0.3, -11.4 + (k % 2))], (1.2, 1.0)), c)


def hurt_head(b):
    Body.head(b)
    p, hx, hy, v = b.p, b.hx, b.hy, b.view
    h = lambda pts: [(hx + x, hy + y) for x, y in pts]
    band = h([(-5.2, -2.2), (0, -3.6), (5.2, -2.6)]) if v != SIDE else h([(-5.6, -2.0), (0, -3.6), (4.6, -3.4)])
    p.put(p.limb(band, (2.4, 2.5, 2.4)), LINEN)
    if v != BACK:
        p.put(p.oval(hx + (2.4 if v == FRONT else 1.4), hy - 3.3, 1.5, 1.0), CRIMSON, value=0.5, sep=False, cast=0)


def wound(b):
    p = b.p
    if b.view == BACK:
        return
    x, y = b.at(1.6 if b.view == FRONT else 2.0, -20.4)
    p.put(p.flat(np.hypot(p.X - x, (p.Y - y) * 0.9) + (noise(p.X + 50, p.Y + 50, 2.4, 8) - 0.5) * 3 < 3.0), CRIMSON, value=0.26, sep=False, cast=0)


HUMANO = dict(legs=EARTH, cloth=BLUE, skin=SKIN, hair=HAIR, vest=LEATHER, strap=OCHRE, patch=OCHRE, pouch=True, sword=True)
ORCO = dict(build=(1.24, 1.0, 1.06, 1.06), legs=EARTH, cloth=ORC, skin=ORC, hair=HAIR, sleeve=None, bracer=LEATHER, pauldron=LEATHER, strap=LEATHER, skirt=LEATHER, sword=True, scarf=False, collar=fur_mantle, head=orc_head, detail=orc_kit, ear=2.0, thick=1.06, brow=ORC)
ENANO = dict(build=(1.26, 0.64, 0.90, 1.06), legs=EARTH, cloth=MAIL, skin=TAN, hair=GINGER, beard=GINGER, brow=GINGER, mail=True, sleeve=MAIL, belt=LEATHER, scarf=False, head=dwarf_head, back=axe, skirt=WINE)
JIMENA = dict(build=(0.94, 0.95, 0.95, 1.0), legs=TEAL, cloth=TEAL, skin=SKIN, hair=ramp("2a181a 4c2b25 74472f 9c6a43 c3935f"), narrow=1.0, bust=0.5, gown=True, flare=8.0, over=apron, belt=LINEN, buckle=False, bracer=None, scarf=False, collar=kerchief, head=jimena_head, last=cushion, thick=0.86, fist=0.9)
HERALDO = dict(build=(1.0, 1.02, 1.02, 1.0), legs=NIGHT, cloth=OCHRE, skin=SKIN, hair=BLOND, brow=BLOND, beard=BLOND, scarf=False, head=herald_head, detail=tabard, held=scroll, bracer=None, buckle=False)
TOME = dict(build=(0.96, 0.86, 0.94, 1.0), legs=EARTH, cloth=EARTH, skin=SKIN, hair=GREY, brow=GREY, beard=GREY, gown=True, hem=-5.0, flare=7.2, scarf=False, collar=tome_shawl, head=tome_head, held=cane, bracer=None, buckle=False, thick=0.88, narrow=0.6)
BUHONERA = dict(build=(1.02, 0.94, 0.96, 1.0), legs=NIGHT, cloth=PLUM, skin=TAN, hair=HAIR, gown=True, skirt=LILAC, flare=8.6, vest=LEATHER, scarf=False, head=hood, back=bundle, detail=sash, belt=OCHRE, bracer=LEATHER, buckle=False, narrow=0.4)
MENSAJERO = dict(legs=EARTH, cloth=OCHRE, skin=SKIN, hair=HAIR, vest=LEATHER, strap=LEATHER, pouch=True, head=hurt_head, detail=wound, bracer=LEATHER)

MOVES = ("quieto", "parpadeo", "correr")
# nombre: ficha, postura en reposo de frente y de perfil, gestos
CAST = {
    "humano": (HUMANO, {}, {}, MOVES), "orco": (ORCO, dict(feet=[(-5.4, 0.6), (4.6, -1.2)], W=(122, 92), O=(56, 104)), {}, MOVES), "enano": (ENANO, dict(feet=[(-5.0, 0.6), (4.4, -1.0)], W=(120, 78), O=(56, 128)), {}, MOVES),
    "jimena": (JIMENA, dict(feet=[(-3.0, 0.4), (3.2, -0.4)], W=(118, 40), O=(48, 128)), dict(W=(96, 40), O=(74, 24)), MOVES[:2]),
    "heraldo": (HERALDO, dict(W=(112, -28), O=(56, 112)), dict(W=(70, -16), O=(80, 50)), MOVES[:2]),
    "abuelo": (TOME, dict(crouch=1.2, feet=[(-3.4, 0.4), (3.2, -0.3)], W=(112, 46), O=(62, 138), head=(0, 1.2)), dict(lean=3.4, crouch=1.2, W=(66, 24), O=(70, 34), head=(0.8, 1.2)), MOVES[:2]),
    "buhonera": (BUHONERA, dict(feet=[(-3.4, 0.4), (3.6, -0.4)], W=(120, 62), O=(46, -52)), dict(W=(96, 48), O=(60, -10)), MOVES[:2]),
    "mensajero": (MENSAJERO, dict(crouch=3.4, lean=1.4, feet=[(-6.0, 0.6), (4.6, -1.2)], W=(112, 92), O=(66, 158), head=(0.6, 1.8)), dict(crouch=3.0, lean=4.0, W=(70, 20), O=(80, 60), head=(0.6, 1.4)), MOVES[:2]),
}


def poses(name, gesture, view):
    _, front, side, _ = CAST[name]
    still = (side if view == SIDE else front) | dict(weapon=None)
    if view == BACK and "held" in CAST[name][0]:
        still["behind"] = ("W",)
    if gesture == "quieto":
        return [(rest(view, **still), 0.62), (rest(view, **(still | dict(crouch=still.get("crouch", 0) + 0.75))), 0.62)]
    if gesture == "parpadeo":
        return [(rest(view, **(still | dict(blink=True))), 0.13)]
    return [(q | dict(weapon=None), t) for q, t in (walk if gesture == "andar" else run)(view)]


def paint(job):
    name, view, pose = job
    return Person(view, pose, CAST[name][0]).draw()


def pack(name, strips, cycles):
    """Junta los dibujos en una hoja, sin repetir los iguales. Cada fotograma: x, y, ancho, alto, y dónde cae respecto al pie."""
    book, seen, cells, x, y, tall = {}, {}, [], 0, 0, 0
    for gesture, views in strips.items():
        book[gesture] = []
        for frames in views:
            row = []
            for a, foot in frames:
                ys, xs = np.where(a[:, :, 3] > 0); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
                cut = a[y0:y1, x0:x1]; key = cut.tobytes()
                if key not in seen:
                    h, w = cut.shape[:2]
                    if x + w > 1000:
                        x, y, tall = 0, y + tall + 1, 0
                    seen[key] = (x, y); cells.append((x, y, cut)); x += w + 1; tall = max(tall, h)
                row.append([*seen[key], int(x1 - x0), int(y1 - y0), int(x0 - foot[0]), int(y0 - foot[1])])
            book[gesture].append(row)
    sheet = Image.new("RGBA", (1001, y + tall))
    for a, b, cut in cells:
        sheet.paste(Image.fromarray(cut, "RGBA"), (a, b))
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / f"{name}.png")
    (OUT / f"{name}.json").write_text(json.dumps(dict(cycle=cycles, frames=book), separators=(",", ":")), encoding="utf8")


def hens(pool):
    for name, white in (("gallina", False), ("condesa", True)):
        side = [finish(campo.hen(k, white)) for k in (0, 1, 2)]
        pack(name, {"quieto": [[side[0], side[1]]] * 3, "parpadeo": [[side[2]]] * 3}, {})


if __name__ == "__main__":
    names = [n for n in sys.argv[1:] if n in CAST] or list(CAST)
    with ProcessPoolExecutor(12) as pool:
        jobs, where = [], []
        for n in names:
            for g in CAST[n][3]:
                for v in (FRONT, BACK, SIDE):
                    for k, (q, _) in enumerate(poses(n, g, v)):
                        jobs.append((n, v, q)); where.append((n, g, v))
        got = list(pool.map(paint, jobs, chunksize=4))
        for n in names:
            strips = {g: [[(a, (CX, CY)) for a, w in zip(got, where) if w == (n, g, v)] for v in (FRONT, BACK, SIDE)] for g in CAST[n][3]}
            wide = CAST[n][0].get("build", (1,))[0]
            pack(n, strips, dict(correr=round(50 * S * wide, 1)) if "correr" in strips else {})
        hens(pool)
    look = [a for a in sys.argv[1:] if a.endswith(".png")]
    if not look:
        sys.exit()
    # lámina para mirar: los tres reposos y, si corre, su carrera
    big = Image.new("RGB", (max(len(names) * 200, 1500), 6 * 190), (98, 110, 66))
    for i, n in enumerate(names):
        for v in range(3):
            a = Image.fromarray(next(a for a, w in zip(got, where) if w == (n, "quieto", v)), "RGBA"); a = a.crop((20, 15, 108, 105)).resize((176, 180), 0); big.paste(a, (i * 200 + 10, v * 190), a)
    k = 0
    for n in [n for n in names if "correr" in CAST[n][3]][:3]:
        for v in range(3):
            for i, a in enumerate([a for a, w in zip(got, where) if w == (n, "correr", v)][::2]):
                a = Image.fromarray(a, "RGBA").crop((20, 15, 108, 105)); big.paste(a, (i * 90 + v * 380, 575 + k * 100), a)
        k += 1
    big.save(look[0])
