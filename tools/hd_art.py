"""Детальные спрайты кораблей, пришельцев и оружия.

Запуск: python tools/hd_art.py (вызывается и из make_sprites.py).
Все координаты — доли ширины и высоты; рисуется в 6-кратном разрешении.
"""
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from settings import SHIPS, ALIEN_TYPES, SHIP_VIS, ALIEN_VIS  # noqa: E402

K = 6
OUT = os.path.join(ROOT, "images")
EDGE = (12, 14, 28)


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def light(c, t=0.5):
    return mix(c, (255, 255, 255), t)


def dark(c, t=0.5):
    return mix(c, (0, 0, 0), t)


class Art:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.size = (w * K, h * K)
        self.s = pygame.Surface(self.size, pygame.SRCALPHA)

    def p(self, x, y):
        # небольшое поле, чтобы обводка не обрезалась
        return ((0.03 + 0.94 * x) * self.size[0], (0.03 + 0.94 * y) * self.size[1])

    def plate(self, color, pts, mirror=False, edge=1.1, bevel=True):
        """Бронеплита: градиент сверху вниз, темная обводка и блик по кромке."""
        for shape in [pts] + ([[(1 - x, y) for x, y in pts]] if mirror else []):
            pix = [self.p(*q) for q in shape]
            ys = [q[1] for q in pix]
            top, bottom = min(ys), max(ys)
            grad = pygame.Surface(self.size, pygame.SRCALPHA)
            for y in range(int(top), int(bottom) + 2):
                t = (y - top) / max(1.0, bottom - top)
                c = mix(light(color, 0.45), color, t * 2) if t < 0.5 else mix(color, dark(color, 0.45), t * 2 - 1)
                pygame.draw.line(grad, c, (0, y), (self.size[0], y))
            mask = pygame.Surface(self.size, pygame.SRCALPHA)
            pygame.draw.polygon(mask, (255, 255, 255, 255), pix)
            grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            self.s.blit(grad, (0, 0))
            pygame.draw.polygon(self.s, EDGE, pix, int(edge * K))
            if bevel:
                for a, b in zip(pix, pix[1:] + pix[:1]):
                    if (a[1] + b[1]) / 2 < (top + bottom) / 2:
                        pygame.draw.line(self.s, light(color, 0.7), (a[0], a[1] + K), (b[0], b[1] + K), K // 2 + 1)

    def line(self, color, a, b, width=0.8, mirror=False):
        for p, q in [(a, b)] + ([((1 - a[0], a[1]), (1 - b[0], b[1]))] if mirror else []):
            pygame.draw.line(self.s, color, self.p(*p), self.p(*q), max(1, int(width * K)))

    def glass(self, cx, cy, rx, ry, color=(70, 190, 255), mirror=False):
        """Стеклянный купол / глаз / огонь с бликом."""
        for x in ([cx, 1 - cx] if mirror else [cx]):
            px, py = self.p(x, cy)
            ax, ay = rx * self.size[0], ry * self.size[1]
            pygame.draw.ellipse(self.s, EDGE, (px - ax - K, py - ay - K, 2 * ax + 2 * K, 2 * ay + 2 * K))
            for i in range(8):
                t = i / 7
                k = 1 - t * 0.75
                pygame.draw.ellipse(self.s, mix(dark(color, 0.4), light(color, 0.6), t),
                                    (px - ax * k - ax * t * 0.2, py - ay * k - ay * t * 0.2,
                                     2 * ax * k, 2 * ay * k))
            pygame.draw.ellipse(self.s, (255, 255, 255), (px - ax * 0.55, py - ay * 0.6, ax * 0.45, ay * 0.4))

    def save(self, name):
        pygame.image.save(pygame.transform.smoothscale(self.s, (self.w, self.h)), os.path.join(OUT, name))


def ship_art(ship_id):
    w, h = SHIPS[ship_id]["size"]
    return Art(round(w * SHIP_VIS), round(h * SHIP_VIS))


def alien_art(kind):
    w, h = ALIEN_TYPES[kind]["size"]
    return Art(round(w * ALIEN_VIS), round(h * ALIEN_VIS))


# ------------------------------------------------------------ корабли игрока
STEEL = (185, 195, 215)


def nozzles(a, xs, y):
    for x in xs:
        a.plate((90, 95, 115), [(x - 0.08, y), (x + 0.08, y), (x + 0.06, 1.0), (x - 0.06, 1.0)])
        a.line((255, 170, 60), (x - 0.04, 0.985), (x + 0.04, 0.985), 1.4)


def wanderer():
    a, c = ship_art("wanderer"), (40, 180, 190)
    nozzles(a, (0.40, 0.60), 0.82)
    a.plate(c, [(0.38, 0.40), (0.0, 0.76), (0.02, 0.90), (0.38, 0.80)], mirror=True)
    a.plate((255, 190, 60), [(0.0, 0.74), (0.07, 0.62), (0.10, 0.88), (0.02, 0.91)], mirror=True)
    a.plate(STEEL, [(0.5, 0.0), (0.62, 0.22), (0.68, 0.62), (0.63, 0.90), (0.37, 0.90), (0.32, 0.62), (0.38, 0.22)])
    a.plate(c, [(0.5, 0.56), (0.60, 0.66), (0.57, 0.88), (0.43, 0.88), (0.40, 0.66)])
    a.line(dark(STEEL), (0.34, 0.60), (0.20, 0.72), mirror=True)
    a.glass(0.5, 0.36, 0.09, 0.14)
    a.glass(0.06, 0.66, 0.025, 0.022, (255, 80, 80), mirror=True)
    a.save("ship_wanderer.png")


def interceptor():
    a, c = ship_art("interceptor"), (235, 75, 70)
    nozzles(a, (0.42, 0.58), 0.84)
    a.plate(c, [(0.40, 0.46), (0.02, 0.92), (0.06, 0.98), (0.42, 0.80)], mirror=True)
    a.plate(c, [(0.40, 0.22), (0.20, 0.44), (0.40, 0.42)], mirror=True)
    a.plate(STEEL, [(0.5, 0.0), (0.59, 0.30), (0.64, 0.75), (0.58, 0.92), (0.42, 0.92), (0.36, 0.75), (0.41, 0.30)])
    a.plate(c, [(0.5, 0.0), (0.545, 0.16), (0.455, 0.16)], bevel=False)
    a.line(c, (0.5, 0.60), (0.5, 0.88), 2.2)
    a.glass(0.5, 0.40, 0.07, 0.15, (255, 200, 80))
    a.save("ship_interceptor.png")


def assault():
    a, c = ship_art("assault"), (95, 165, 70)
    nozzles(a, (0.30, 0.5, 0.70), 0.82)
    a.plate(c, [(0.34, 0.34), (0.02, 0.60), (0.02, 0.84), (0.34, 0.80)], mirror=True)
    a.plate((80, 90, 105), [(0.10, 0.28), (0.20, 0.28), (0.21, 0.72), (0.09, 0.72)], mirror=True)
    a.plate((255, 200, 60), [(0.105, 0.20), (0.195, 0.20), (0.20, 0.30), (0.10, 0.30)], mirror=True)
    a.plate(STEEL, [(0.5, 0.02), (0.66, 0.24), (0.72, 0.70), (0.64, 0.90), (0.36, 0.90), (0.28, 0.70), (0.34, 0.24)])
    a.plate(c, [(0.36, 0.56), (0.64, 0.56), (0.68, 0.72), (0.60, 0.86), (0.40, 0.86), (0.32, 0.72)])
    a.line(EDGE, (0.42, 0.66), (0.58, 0.66))
    a.line(EDGE, (0.42, 0.74), (0.58, 0.74))
    a.glass(0.5, 0.34, 0.10, 0.12)
    a.save("ship_assault.png")


def fortress():
    a, c = ship_art("fortress"), (205, 150, 55)
    nozzles(a, (0.22, 0.42, 0.58, 0.78), 0.84)
    a.plate(c, [(0.30, 0.22), (0.02, 0.42), (0.0, 0.80), (0.14, 0.90), (0.34, 0.82)], mirror=True)
    a.plate((110, 120, 140), [(0.06, 0.46), (0.22, 0.38), (0.24, 0.74), (0.06, 0.76)], mirror=True)
    a.plate(STEEL, [(0.36, 0.06), (0.64, 0.06), (0.76, 0.34), (0.76, 0.76), (0.62, 0.92), (0.38, 0.92),
                    (0.24, 0.76), (0.24, 0.34)])
    a.plate(c, [(0.40, 0.0), (0.60, 0.0), (0.66, 0.20), (0.34, 0.20)])
    a.plate(c, [(0.36, 0.60), (0.64, 0.60), (0.60, 0.84), (0.40, 0.84)])
    a.glass(0.5, 0.40, 0.14, 0.11)
    a.glass(0.14, 0.58, 0.04, 0.035, (90, 255, 160), mirror=True)
    a.save("ship_fortress.png")


def phantom():
    a, c = ship_art("phantom"), (125, 85, 215)
    nozzles(a, (0.40, 0.60), 0.80)
    a.plate(c, [(0.44, 0.24), (0.0, 0.90), (0.20, 0.82), (0.28, 0.98), (0.42, 0.76)], mirror=True)
    a.plate((60, 62, 90), [(0.5, 0.0), (0.64, 0.46), (0.68, 0.74), (0.5, 0.90), (0.32, 0.74), (0.36, 0.46)])
    a.plate(c, [(0.5, 0.52), (0.60, 0.72), (0.5, 0.84), (0.40, 0.72)])
    a.line((120, 240, 255), (0.40, 0.50), (0.10, 0.82), 0.9, mirror=True)
    a.glass(0.5, 0.36, 0.065, 0.14, (100, 255, 230))
    a.save("ship_phantom.png")


# ------------------------------------------------------------ пришельцы (летят носом вниз)
def scout():
    a, c = alien_art("scout"), (80, 205, 100)
    a.plate(c, [(0.34, 0.30), (0.0, 0.02), (0.06, 0.52), (0.30, 0.62)], mirror=True)
    a.plate(c, [(0.5, 0.06), (0.76, 0.30), (0.70, 0.72), (0.5, 0.98), (0.30, 0.72), (0.24, 0.30)])
    a.glass(0.5, 0.46, 0.14, 0.17, (255, 230, 90))
    a.line(EDGE, (0.40, 0.74), (0.46, 0.90), mirror=True)
    a.save("alien_scout.png")


def soldier():
    a, c = alien_art("soldier"), (230, 180, 45)
    a.plate((120, 100, 80), [(0.14, 0.40), (0.24, 0.40), (0.22, 1.0), (0.16, 1.0)], mirror=True)
    a.plate(c, [(0.30, 0.14), (0.0, 0.04), (0.08, 0.60), (0.34, 0.68)], mirror=True)
    a.plate(c, [(0.30, 0.06), (0.70, 0.06), (0.80, 0.40), (0.62, 0.86), (0.38, 0.86), (0.20, 0.40)])
    a.plate((150, 70, 40), [(0.34, 0.14), (0.66, 0.14), (0.60, 0.32), (0.40, 0.32)])
    a.glass(0.5, 0.52, 0.12, 0.15, (255, 70, 60))
    a.save("alien_soldier.png")


def kamikaze():
    a, c = alien_art("kamikaze"), (45, 170, 225)
    a.plate((255, 120, 50), [(0.42, 0.20), (0.36, 0.0), (0.50, 0.12), (0.64, 0.0), (0.58, 0.20)], bevel=False)
    a.plate(c, [(0.36, 0.18), (0.0, 0.10), (0.20, 0.50), (0.38, 0.58)], mirror=True)
    a.plate(c, [(0.36, 0.14), (0.64, 0.14), (0.70, 0.50), (0.5, 1.0), (0.30, 0.50)])
    a.plate((235, 240, 250), [(0.44, 0.74), (0.56, 0.74), (0.5, 0.98)])
    a.glass(0.5, 0.40, 0.11, 0.12, (255, 90, 60))
    a.save("alien_kamikaze.png")


def tank():
    a, c = alien_art("tank"), (145, 95, 210)
    a.plate((75, 70, 100), [(0.0, 0.08), (0.20, 0.08), (0.20, 0.88), (0.0, 0.88)], mirror=True)
    for y in (0.22, 0.40, 0.58, 0.74):
        a.line((140, 135, 170), (0.02, y), (0.18, y), 1.0, mirror=True)
    a.plate(c, [(0.20, 0.16), (0.34, 0.02), (0.66, 0.02), (0.80, 0.16), (0.82, 0.66), (0.66, 0.84),
                (0.34, 0.84), (0.18, 0.66)])
    a.plate((105, 70, 160), [(0.44, 0.50), (0.56, 0.50), (0.555, 1.0), (0.445, 1.0)])
    a.glass(0.5, 0.42, 0.15, 0.22, (255, 130, 220))
    a.glass(0.29, 0.22, 0.03, 0.045, (255, 220, 80), mirror=True)
    a.save("alien_tank.png")


def bomber():
    a, c = alien_art("bomber"), (215, 115, 50)
    a.plate(c, [(0.40, 0.04), (0.0, 0.30), (0.04, 0.68), (0.40, 0.66)], mirror=True)
    a.glass(0.17, 0.60, 0.065, 0.14, (255, 150, 40), mirror=True)
    a.plate((160, 90, 55), [(0.36, 0.0), (0.64, 0.0), (0.68, 0.60), (0.5, 0.96), (0.32, 0.60)])
    a.glass(0.5, 0.52, 0.09, 0.17, (90, 255, 170))
    a.line(EDGE, (0.10, 0.36), (0.34, 0.24), mirror=True)
    a.save("alien_bomber.png")


def sniper():
    a, c = alien_art("sniper"), (50, 190, 175)
    a.plate(c, [(0.36, 0.14), (0.0, 0.02), (0.14, 0.46), (0.38, 0.46)], mirror=True)
    a.plate((85, 95, 120), [(0.43, 0.50), (0.57, 0.50), (0.55, 1.0), (0.45, 1.0)])
    a.plate(c, [(0.5, 0.02), (0.72, 0.22), (0.66, 0.56), (0.5, 0.68), (0.34, 0.56), (0.28, 0.22)])
    a.glass(0.5, 0.34, 0.14, 0.12, (255, 60, 80))
    a.line((255, 80, 90), (0.46, 0.94), (0.54, 0.94), 1.4)
    a.save("alien_sniper.png")


def splitter():
    a = alien_art("splitter")
    c = (230, 90, 180)
    a.plate(c, [(0.20, 0.08), (0.42, 0.14), (0.48, 0.55), (0.36, 0.90), (0.10, 0.82), (0.0, 0.44)], mirror=True)
    a.plate((255, 200, 235), [(0.42, 0.34), (0.58, 0.34), (0.58, 0.58), (0.42, 0.58)])
    a.glass(0.22, 0.46, 0.11, 0.17, (110, 230, 255), mirror=True)
    a.line(EDGE, (0.20, 0.86), (0.14, 1.0), 1.4, mirror=True)
    a.save("alien_splitter.png")


def mini():
    a, c = alien_art("mini"), (245, 130, 205)
    a.plate(c, [(0.30, 0.28), (0.0, 0.04), (0.08, 0.64), (0.30, 0.66)], mirror=True)
    a.plate(c, [(0.5, 0.06), (0.80, 0.34), (0.70, 0.80), (0.5, 0.98), (0.30, 0.80), (0.20, 0.34)])
    a.glass(0.5, 0.48, 0.17, 0.20, (110, 230, 255))
    a.save("alien_mini.png")


def tie():
    a = alien_art("tie")
    panel = (75, 85, 115)
    a.plate(panel, [(0.08, 0.0), (0.22, 0.12), (0.22, 0.88), (0.08, 1.0), (0.0, 0.70), (0.0, 0.30)], mirror=True)
    for y in (0.20, 0.50, 0.80):
        a.line((130, 145, 185), (0.03, y), (0.20, y), 0.7, mirror=True)
    a.plate((160, 170, 190), [(0.20, 0.42), (0.36, 0.42), (0.36, 0.58), (0.20, 0.58)], mirror=True)
    a.plate((185, 195, 215), [(0.40, 0.22), (0.60, 0.22), (0.70, 0.40), (0.70, 0.62), (0.60, 0.80),
                              (0.40, 0.80), (0.30, 0.62), (0.30, 0.40)])
    a.glass(0.5, 0.52, 0.11, 0.14, (90, 255, 120))
    a.save("alien_tie.png")


def dagger():
    a, c = alien_art("dagger"), (200, 60, 65)
    a.plate((150, 160, 180), [(0.36, 0.02), (0.0, 0.14), (0.30, 0.34), (0.40, 0.44)], mirror=True)
    a.plate(c, [(0.20, 0.02), (0.80, 0.02), (0.5, 1.0)])
    a.plate((145, 150, 170), [(0.38, 0.14), (0.62, 0.14), (0.5, 0.56)])
    a.glass(0.5, 0.24, 0.08, 0.09, (255, 220, 90))
    a.line((255, 140, 120), (0.5, 0.60), (0.5, 0.90), 1.0)
    a.save("alien_dagger.png")


def twin():
    a = alien_art("twin")
    c = (130, 160, 185)
    a.plate(c, [(0.08, 0.06), (0.28, 0.0), (0.34, 0.70), (0.22, 1.0), (0.06, 0.72)], mirror=True)
    a.plate((90, 100, 130), [(0.30, 0.30), (0.70, 0.30), (0.70, 0.56), (0.30, 0.56)])
    a.glass(0.5, 0.43, 0.10, 0.14, (255, 80, 70))
    a.glass(0.20, 0.32, 0.05, 0.08, (90, 200, 255), mirror=True)
    a.line((255, 190, 60), (0.17, 0.80), (0.23, 0.80), 2.0, mirror=True)
    a.save("alien_twin.png")


def ufo():
    a, c = alien_art("ufo"), (235, 190, 50)
    a.glass(0.5, 0.32, 0.18, 0.28, (110, 225, 255))
    a.plate(c, [(0.28, 0.40), (0.72, 0.40), (1.0, 0.66), (0.74, 0.90), (0.26, 0.90), (0.0, 0.66)])
    for x in (0.18, 0.34, 0.50, 0.66, 0.82):
        a.glass(x, 0.67, 0.035, 0.07, (255, 250, 190))
    a.save("alien_ufo.png")


# ------------------------------------------------------------ оружие
def barrel(a, weapon, x=0.5, half=0.5):
    """Ствол оружия: используется и на корабле, и на карточке магазина."""
    def box(color, x1, y1, x2, y2):
        a.plate(color, [(x + x1 * half, y1), (x + x2 * half, y1), (x + x2 * half, y2), (x + x1 * half, y2)])

    if weapon == "blaster":
        box((150, 160, 185), -0.55, 0.20, 0.55, 0.95)
        box((60, 240, 190), -0.35, 0.02, 0.35, 0.24)
        box((60, 240, 190), -0.8, 0.62, 0.8, 0.78)
    elif weapon == "laser":
        box((185, 60, 70), -0.5, 0.45, 0.5, 0.96)
        box((200, 205, 220), -0.2, 0.02, 0.2, 0.48)
        for y in (0.14, 0.28):
            box((255, 80, 80), -0.55, y, 0.55, y + 0.06)
    elif weapon == "plasma":
        box((110, 115, 150), -0.7, 0.40, 0.7, 0.96)
        box((80, 140, 255), -0.9, 0.22, -0.4, 0.62)
        box((80, 140, 255), 0.4, 0.22, 0.9, 0.62)
        a.glass(x, 0.20, half * 0.55, 0.14, (80, 180, 255))
    else:
        box((95, 120, 85), -0.95, 0.30, 0.95, 0.94)
        for dx in (-0.45, 0.45):
            a.plate((230, 80, 60), [(x + (dx - 0.35) * half, 0.32), (x + dx * half, 0.02),
                                    (x + (dx + 0.35) * half, 0.32)])


def weapons():
    for weapon in ("blaster", "laser", "plasma", "rockets"):
        a = Art(round(10 * SHIP_VIS) + 1, round(20 * SHIP_VIS))
        barrel(a, weapon)
        a.save(f"mount_{weapon}.png")
        icon = Art(128, 72)
        icon.plate((70, 80, 110), [(0.08, 0.80), (0.92, 0.80), (0.84, 0.98), (0.16, 0.98)])
        for x in (0.30, 0.70):
            barrel(icon, weapon, x, 0.14)
        icon.save(f"weapon_{weapon}.png")


ALL = [wanderer, interceptor, assault, fortress, phantom, scout, soldier, kamikaze, tank, bomber,
       sniper, splitter, mini, tie, dagger, twin, ufo, weapons]


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    for make in ALL:
        make()


if __name__ == "__main__":
    main()
