"""El humano y la jefa de la muestra, de frente y quietos. El punto (0, 0) es donde pisan."""
import math
import numpy as np
from pieza import *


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


def human(S, lean=0.0):
    p = Piece(-24, -46, 20, 6, S)
    # piernas: el peso en la de la derecha, la otra adelantada
    for hip, kn, foot, turn in (((2.4, -17), (3.6, -10.2), (3.7, -1.6), 1), ((-2.2, -17), (-4.6, -9.6), (-5.6, 0.6), -1)):
        p.put(p.limb([hip, kn, (foot[0], foot[1] - 4)], (5.2, 4.7, 3.4)), EARTH, lift=-0.1 if turn > 0 else 0.04)
        p.mod(np.hypot(p.X - kn[0] + 0.5, p.Y - kn[1] + 0.2) < 1.3, 0.14)
        p.fold([(kn[0] - 1.9, kn[1] + 1.5), (kn[0] + 1.6, kn[1] + 2.2)], 0.8, 0.2)
        boot(p, foot[0], foot[1], turn, 6.0)
    # túnica hasta media pierna, abierta a un lado, rota y con pliegues que nacen del cinto
    hem = [(-5.0, -18), (5.0, -18), (6.2, -14.0), (7.0, -9.4), (5.6, -8.2), (4.2, -9.3), (2.6, -7.9), (1.2, -8.9), (-0.4, -7.6), (-2.2, -8.3), (-3.8, -8.4), (-5.6, -7.0), (-7.4, -8.6), (-6.6, -13.4)]
    p.put(p.blob(hem, 2.4), BLUE, lift=-0.05)
    for a, b, w in (((-2.9, -17), (-4.9, -7.8), 1.2), ((-0.9, -16.6), (-1.9, -8.2), 0.9), ((2.0, -17), (3.0, -8.8), 1.0), ((3.9, -17), (5.6, -8.8), 1.1)):
        p.fold([a, b], w, 0.2)
    p.mod(p.Y > -9.9, -0.12)
    # morral, detrás del brazo
    p.put(p.blob([(5.2, -17.4), (10.0, -17.0), (10.5, -11.4), (5.4, -11.2)], 1.6), OCHRE, lift=-0.06)
    p.put(p.blob([(4.9, -17.8), (10.3, -17.4), (10.2, -14.7), (7.8, -13.5), (5.0, -14.8)], 1.3), OCHRE, lift=0.02)
    p.put(p.oval(7.7, -14.2, 0.7, 0.7), IRON, sep=False, cast=0)
    # tronco
    p.put(p.blob([(-3.3, -28.2), (3.3, -28.8), (6.6, -27.7), (6.9, -24.2), (5.2, -19.8), (5.1, -16.6), (-5.1, -16.6), (-5.2, -19.6), (-6.9, -22.9), (-6.6, -26.2)], 3.4), BLUE)
    p.fold([(-5.6, -23.2), (-2.5, -20.6)], 0.9, 0.16); p.fold([(5.7, -23.0), (3.0, -20.2)], 0.9, 0.16)
    # chaleco de cuero abierto, con costuras
    for s in (-1, 1):
        p.put(p.blob([(s * 2.0, -28.2), (s * 5.3, -27.3), (s * 5.1, -22.8), (s * 4.6, -18.6), (s * 1.7, -18.3), (s * 1.3, -23.0)], 1.9), LEATHER)
        if S > 1.2:
            p.mod((abs(p.X - s * 2.5) < 0.36) & (np.floor(p.Y * 1.0) % 2 == 0), 0.2)
    p.put(p.limb([(-4.9, -27.2), (0.2, -22.4), (5.6, -17.4)], (1.5, 1.5, 1.5)), OCHRE, lift=-0.05)  # correa
    p.put(p.blob([(-5.5, -18.7), (5.5, -18.7), (5.6, -16.5), (-5.6, -16.5)], 1.0, False), LEATHER, lift=-0.10)
    p.put(p.blob([(-1.4, -19.1), (1.4, -19.1), (1.4, -16.1), (-1.4, -16.1)], 0.9, False), GOLD)
    p.mod((abs(p.X) < 0.5) & (abs(p.Y + 17.6) < 0.6), -0.55)
    # brazo libre: el pulgar metido en el cinto
    p.put(p.limb([(6.2, -26.1), (9.9, -21.6), (7.6, -18.4)], (4.9, 4.2, 3.9)), BLUE)
    p.fold([(11.2, -22.2), (7.6, -21.0)], 0.9, 0.2); p.fold([(9.2, -24.4), (6.2, -22.8)], 0.8, 0.14)
    p.put(p.limb([(8.5, -19.7), (6.5, -17.9)], (3.7, 3.3)), LEATHER)
    fist(p, (5.0, -17.0), SKIN, -1, 1.85)
    # brazo de la espada, caído
    hand = (-9.9, -13.6)
    p.put(p.limb([(-6.3, -24.5), (-9.2, -19.2), (-9.7, -16.2)], (5.0, 4.3, 3.9)), BLUE)
    p.fold([(-11.2, -19.6), (-7.9, -18.4)], 0.9, 0.2); p.fold([(-7.0, -24.2), (-9.6, -22.4)], 0.8, 0.14)
    p.put(p.limb([(-9.4, -17.8), (-9.9, -15.4)], (3.9, 3.3)), LEATHER)
    p.mod(abs(p.Y + 16.7) < 0.4, -0.2)
    blade(p, hand, 116, 20.5, 3.0)
    fist(p, hand, SKIN, 1)
    # remiendo en el hombro
    p.put(p.blob([(-8.0, -24.6), (-5.6, -25.2), (-5.4, -22.8), (-7.7, -22.3)], 0.8, False), OCHRE, lift=-0.14, sep=False, cast=0)
    # bufanda, con un cabo suelto
    p.put(p.limb([(0, -31), (0, -26.8)], (4.4, 5.0)), SKIN, lift=-0.22)
    p.put(p.limb([(3.0, -27.2), (4.1, -23.4), (3.3, -20.4)], (2.6, 2.7, 1.8)), OCHRE, lift=-0.04)
    p.mod((p.Y > -21.6) & (np.floor(p.X * S) % 2 == 0), -0.3)
    p.put(p.blob([(-5.0, -28.0), (-2.6, -28.4), (0, -27.4), (2.8, -28.4), (5.0, -28.0), (4.7, -25.9), (1.8, -24.4), (-1.8, -24.4), (-4.7, -25.9)], 1.9), OCHRE)
    p.fold([(-4.4, -27.2), (0, -25.7), (4.3, -27.0)], 0.9, 0.22)
    # cabeza
    hx, hy = 0.3, -34.6
    p.put(p.blob([(hx - 4.9, hy - 1.5), (hx - 4.6, hy + 2.6), (hx + 4.6, hy + 2.6), (hx + 4.9, hy - 1.5), (hx, hy - 6.0)], 2.4), HAIR, lift=-0.18)
    for s in (-1, 1):
        p.put(p.oval(hx + s * 4.5, hy + 1.3, 1.05, 1.6), SKIN, lift=-0.05 if s < 0 else -0.16)
    face = [(hx - 4.1, hy - 3.6), (hx - 4.25, hy + 0.6), (hx - 3.9, hy + 3.9), (hx - 2.1, hy + 6.7), (hx + 1.9, hy + 6.7), (hx + 3.8, hy + 3.8), (hx + 4.15, hy + 0.6), (hx + 4.0, hy - 3.6), (hx, hy - 5.0)]
    p.put(p.blob(face, 2.8), SKIN, lift=0.05)
    p.mod((p.Y > hy + 3.2) & (noise(p.X, p.Y, 1.1, 3) > 0.30), -0.14)  # barba de unos días
    top = [(hx - 4.9, hy + 0.7), (hx - 5.5, hy - 2.9), (hx - 4.2, hy - 6.0), (hx - 1.0, hy - 7.4), (hx + 2.4, hy - 7.0), (hx + 4.8, hy - 5.2), (hx + 5.4, hy - 2.2), (hx + 4.8, hy + 0.9),
           (hx + 4.1, hy - 1.8), (hx + 2.8, hy - 3.4), (hx + 1.7, hy - 2.5), (hx + 0.3, hy - 3.9), (hx - 1.5, hy - 2.3), (hx - 2.8, hy - 3.7), (hx - 4.0, hy - 1.6)]
    p.put(p.blob(top, 2.8), HAIR, lift=0.02, cast=0.12)
    a = np.arctan2(p.Y - hy + 8, p.X - hx + 2)
    wave = np.sin(a * 17 + noise(p.X, p.Y, 3, 8) * 5)
    p.mod(wave > 0.55, 0.17); p.mod(wave < -0.72, -0.17)
    key = {"k": (HAIR, 1), "e": (HAIR, 0), "w": (BONE, 3), "u": (SKIN, 1), "x": (SKIN, 2), "S": (SKIN, 3), "n": (SKIN, 4), "q": (SKIN, 1), "m": (CRIMSON, 0), "b": (SKIN, 1), "c": (CRIMSON, 2)}
    if S > 1.2:
        p.mod((p.Y > hy + 1.8) & (p.Y < hy + 4.2) & (abs(p.X - hx) > 2.5 + (p.Y - hy) * 0.1), -0.13)
        p.dots(["...........", "kkk.....kkk", "..kkk.kkk..", ".eee.x.eee.", ".uwe.n.weu.", "..uu.n..uu.", ".....nq.c..", "....xqq..c.", ".....qq....", "...bbbbb...", "..emmmmme..".replace("e", "b"), "....bbb...."], (hx, hy - 1.9), key)
    else:
        p.dots([".kk..kk.", ".we..we.", ".u.nq.u.", "...nq...", "........", "..bmmb..", "...bb..."], (hx, hy - 0.5), key)
    return p


def boss(S):
    p = Piece(-20, -50, 22, 6, S)
    # porra a la espalda: mango, cabeza de madera, un aro y tres clavos
    p.put(p.limb([(3, -22), (11.8, -36.5)], (1.9, 1.9)), WOOD)
    ux, uy = 0.50, -0.866
    for k, side in ((3.2, 1), (3.2, -1), (7.2, 1), (7.2, -1)):
        x, y = 11.2 + ux * k - uy * side * 2.6, -35.4 + uy * k + ux * side * 2.6
        p.put(p.limb([(x, y), (x - uy * side * 2.0, y + ux * side * 2.0)], (1.5, 0.6)), IRON, lift=0.16)
    along, across = (p.X - 11.2) * ux + (p.Y + 35.4) * uy, -(p.X - 11.2) * uy + (p.Y + 35.4) * ux
    half = 2.0 + np.clip(along, 0, 9) * 0.14
    p.put(p.flat((along >= -1) & (along <= 9.2) & (abs(across) <= half)), WOOD, value=0.42 - across * 0.11)
    for k in (1.0, 5.2, 8.6):
        p.put(p.flat((abs(along - k) < 0.62) & (abs(across) <= half + 0.3)), IRON, value=0.55 - across * 0.14)
    p.put(p.blob([(-5, -19), (5, -19), (7.6, -5.2), (4.0, -4.4), (0, -5.6), (-4.0, -4.4), (-7.6, -5.2)], 2.0), PLUM, lift=-0.36)  # la espalda de la casaca
    # piernas
    for hip, kn, foot, turn in (((-2.4, -17), (-4.6, -10), (-5.8, -0.2), -1), ((2.4, -17), (3.4, -10), (4.4, 0), 1)):
        p.put(p.limb([hip, kn, (foot[0], foot[1] - 5)], (5.4, 4.4, 3.6)), NIGHT)
        boot(p, foot[0], foot[1], turn, 8.5)
    # faldones de la casaca, abiertos por delante
    for s in (1, -1):
        flap = [(-s * 1.6, -20), (s * 5.4, -20), (s * 7.2, -14), (s * 9.0, -6.4), (s * 9.2, -3.2), (s * 6.8, -3.9), (s * 4.6, -2.5), (s * 2.0, -3.3), (-s * 0.6, -3.0), (-s * 1.5, -7), (-s * 1.7, -13)]
        p.put(p.blob(flap, 2.6), PLUM, lift=0 if s < 0 else -0.05)
        p.fold([(s * 2.4, -18), (s * 4.6, -3.6)], 1.2, 0.2); p.fold([(s * 4.9, -17), (s * 8.0, -4.4)], 1.1, 0.18)
        p.mod(p.Y > -5.0 + abs(p.X) * 0.06, -0.14)
        if s < 0:
            p.mod(abs(p.X - 1.0) < 0.5, 0.18)  # vuelta del forro
    # tronco
    p.put(p.blob([(-3.4, -30.6), (3.4, -30.6), (7.0, -29.2), (7.2, -25.6), (5.2, -21.6), (5.4, -18.0), (-5.4, -18.0), (-5.2, -21.6), (-7.2, -25.6), (-7.0, -29.2)], 3.4), PLUM)
    p.put(p.blob([(-1.9, -30), (1.9, -30), (1.5, -24), (1.7, -18), (-1.7, -18), (-1.5, -24)], 1.5, False), NIGHT, lift=0.05)
    for y in (-27.4, -24.6, -21.8):
        p.put(p.oval(-2.9, y, 0.62, 0.62), GOLD, lift=0.1, sep=False, cast=0.1); p.put(p.oval(2.9, y, 0.62, 0.62), GOLD, lift=-0.08, sep=False, cast=0.1)
    p.fold([(-6.0, -25.0), (-3.4, -22.0)], 0.9, 0.18); p.fold([(6.2, -25.0), (3.6, -21.8)], 0.9, 0.18)
    p.put(p.blob([(-5.9, -20.6), (5.9, -20.6), (6.1, -17.6), (-6.1, -17.6)], 1.3, False), LEATHER, lift=-0.06)
    p.put(p.blob([(-2.2, -21.3), (2.2, -21.3), (2.2, -16.9), (-2.2, -16.9)], 1.2, False), GOLD)
    p.put(p.blob([(-0.9, -20.1), (0.9, -20.1), (0.9, -18.1), (-0.9, -18.1)], 0.6, False), LEATHER, lift=-0.3, sep=False, cast=0)
    # brazo en jarra
    p.put(p.limb([(6.7, -27.3), (11.6, -22.9), (8.0, -19.6)], (5.4, 4.6, 4.2)), PLUM)
    p.fold([(13.0, -23.6), (9.4, -22.0)], 1.0, 0.22); p.fold([(10.6, -26.6), (7.2, -24.8)], 0.9, 0.16)
    p.put(p.limb([(9.3, -20.8), (7.6, -19.2)], (4.6, 4.5)), FUR)
    fist(p, (6.2, -18.3), TAN, -1, 1.9)
    # brazo del puñal
    hand = (-10.4, -17.2)
    p.put(p.limb([(-6.7, -27.2), (-10.6, -22.4), (-10.5, -19.6)], (5.4, 4.6, 4.2)), PLUM)
    p.fold([(-12.4, -22.8), (-9.0, -21.4)], 1.0, 0.22); p.fold([(-7.6, -25.8), (-10.4, -24.2)], 0.9, 0.16)
    p.put(p.limb([(-10.6, -20.6), (-10.5, -19.2)], (4.6, 4.5)), FUR)
    blade(p, hand, 112, 15.0, 3.0, False)
    fist(p, hand, TAN, 1)
    hx, hy = -0.2, -36.6
    # melena por detrás del cuello
    for s, long in ((-1, 7.5), (1, 9)):
        p.put(p.blob([(hx + s * 2.4, hy - 4), (hx + s * 6.3, hy - 2), (hx + s * 7.0, hy + 3.5), (hx + s * 6.6, hy + long - 2.5), (hx + s * 5.0, hy + long + 1), (hx + s * 4.2, hy + long - 2.6), (hx + s * 2.6, hy + 4)], 2.3), CRIMSON, lift=-0.10)
        p.fold([(hx + s * 5.0, hy), (hx + s * 5.3, hy + long - 1)], 1.0, 0.22)
    p.put(p.limb([(0, -32.4), (0, -28)], (4.4, 5.0)), TAN, lift=-0.16)
    # cuello de piel, abierto sobre los hombros
    for s in (1, -1):
        edge = [(s * 1.6, -23.6), (s * 3.0, -23.2), (s * 4.3, -24.6), (s * 5.6, -23.8), (s * 6.9, -25.4), (s * 8.3, -24.9), (s * 9.0, -26.9), (s * 10.2, -27.4), (s * 9.4, -30.4), (s * 7.0, -32.0), (s * 3.6, -32.0), (s * 2.0, -28.4)]
        p.put(p.blob(edge, 1.9, False), FUR, lift=0.06 if s < 0 else -0.02)
        tuft = np.sin(p.X * 2.3 * s + p.Y * 1.6 + noise(p.X, p.Y, 2, 4) * 5)
        p.mod(tuft > 0.4, 0.18); p.mod(tuft < -0.6, -0.18)
    # mechones por delante
    p.put(p.blob([(hx - 5.9, hy + 2), (hx - 4.2, hy + 3), (hx - 4.3, hy + 6.5), (hx - 5.4, hy + 9.6), (hx - 6.5, hy + 6)], 1.5), CRIMSON)
    p.put(p.blob([(hx + 5.9, hy + 2), (hx + 4.3, hy + 3), (hx + 4.4, hy + 9), (hx + 5.2, hy + 14.5), (hx + 6.9, hy + 9)], 1.5), CRIMSON, lift=-0.08)
    face = [(hx - 4.3, hy - 3.4), (hx - 4.5, hy + 0.8), (hx - 3.6, hy + 3.6), (hx - 1.5, hy + 6.4), (hx + 1.3, hy + 6.4), (hx + 3.5, hy + 3.5), (hx + 4.4, hy + 0.8), (hx + 4.2, hy - 3.4), (hx, hy - 5.0)]
    p.put(p.blob(face, 3.2), TAN, lift=0.03)
    p.mod((abs(p.X - hx + 2.9) < 1.1) & (abs(p.Y - hy - 2.3) < 0.7), -0.10); p.mod((abs(p.X - hx - 2.9) < 1.1) & (abs(p.Y - hy - 2.3) < 0.7), -0.16)
    hair = [(hx - 5.2, hy + 3.4), (hx - 6.5, hy - 1.6), (hx - 5.3, hy - 5.6), (hx - 1.8, hy - 7.9), (hx + 2.4, hy - 7.6), (hx + 5.6, hy - 5.2), (hx + 6.5, hy - 1.2), (hx + 5.3, hy + 3.4),
            (hx + 4.1, hy - 0.4), (hx + 2.6, hy - 3.2), (hx - 0.6, hy - 4.4), (hx - 2.2, hy - 3.0), (hx - 3.9, hy - 0.2)]
    p.put(p.blob(hair, 3.0), CRIMSON, lift=0.03)
    a = np.arctan2(p.Y - hy + 7.5, p.X - hx + 1)
    wave = np.sin(a * 15 + noise(p.X, p.Y, 3, 9) * 5)
    p.mod(wave > 0.5, 0.16); p.mod(wave < -0.7, -0.17)
    key = {"k": (CRIMSON, 0), "K": (CRIMSON, 1), "e": (HAIR, 0), "w": (BONE, 3), "g": (MOSS, 4), "u": (TAN, 1), "x": (TAN, 2), "n": (TAN, 4), "q": (TAN, 1), "m": (CRIMSON, 1), "M": (CRIMSON, 0), "c": (CRIMSON, 3), "C": (CRIMSON, 1)}
    if S > 1.2:
        p.dots(["K........K.", "kKK....KKk.", "..kk..kk...", ".eee..eee..", "..ge...ge..", "..uu.n.cu..", ".....nq.c..", "....xnq.cC.", ".....qq....", "...........", "..MMMMMmm..", "...mmmm....", "....xx....."], (hx, hy - 2.1), key)
    else:
        p.dots([".kk..kk.", ".ge..ge.", "...nq.c.", "...nq.c.", "........", "..MMmm..", "..qq...."], (hx, hy - 1.0), key)
    return p
