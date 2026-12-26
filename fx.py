"""Дополнительные визуальные эффекты: осколки, дым, искры, атмосфера миров,
заставка босса, овердрайв и транспорт. Только отрисовка, на логику не влияет."""
import math
import random

import pygame

from settings import SCREEN_WIDTH, SCREEN_HEIGHT, ALIEN_TYPES, FPS
from utils import draw_text

# Атмосфера по номеру мира: (цвет, vx, vy, размер, сколько, вид)
AMBIENT = {
    1: ((150, 115, 85), 0.3, 1.6, 2, 40, "dot"),       # пыль пояса астероидов
    2: ((190, 130, 255), 0.0, 0.5, 2, 30, "dot"),      # ионная буря (+ молнии)
    4: ((150, 220, 70), 0.0, -0.6, 3, 40, "ring"),     # споры Ксеноса
    5: ((110, 130, 120), -0.4, 0.7, 2, 30, "dot"),     # пепел мертвой зоны
    6: ((210, 240, 255), -0.8, 2.0, 2, 80, "dot"),     # снег ледяных колец
    7: ((255, 130, 60), 0.5, -1.2, 2, 35, "dot"),      # искры сражения
    8: ((190, 110, 255), 0.0, 0.0, 2, 50, "vortex"),   # притяжение черной дыры
    9: ((120, 255, 150), 0.0, -1.0, 2, 45, "ring"),    # энергия ядра
}


class Effects:
    def __init__(self):
        self.frame = 0
        self.clear()
        self._vignettes = {}

    def clear(self):
        self.shards = []     # [x, y, vx, vy, life, max, color, size, angle, spin]
        self.smoke = []      # [x, y, vy, life, max, radius]
        self.sparks = []     # [x, y, vx, vy, life, color]
        self.ambient = []
        self.world = None
        self.intro = 0
        self.intro_name = ""
        self.bolt = 0
        self.bolt_points = []

    # ------------------------------------------------------------ события
    def explosion(self, x, y, color, size):
        for _ in range(6 * size):
            a, s = random.uniform(0, 6.283), random.uniform(1.5, 3.0 + size)
            life = random.randint(28, 55)
            self.shards.append([x, y, math.cos(a) * s, math.sin(a) * s, life, life, color,
                                random.randint(3, 4 + size), random.uniform(0, 6.283),
                                random.uniform(-0.3, 0.3)])
        for _ in range(2 * size):
            life = random.randint(30, 50)
            self.smoke.append([x + random.uniform(-10, 10) * size, y + random.uniform(-8, 8) * size,
                               -random.uniform(0.2, 0.7), life, life, random.randint(7, 8 + 4 * size)])
        del self.shards[:-220]
        del self.smoke[:-60]

    def spark(self, x, y, color, count=5):
        for _ in range(count):
            self.sparks.append([x, y, random.uniform(-3.5, 3.5), random.uniform(0.5, 4.0),
                                random.randint(7, 14), color])
        del self.sparks[:-200]

    def boss_intro(self, name):
        self.intro, self.intro_name = 150, name

    # ------------------------------------------------------------ фон
    def draw_ambient(self, screen, world):
        self.frame += 1
        info = AMBIENT.get(world)
        if world != self.world:
            self.world = world
            self.ambient = [] if info is None else [
                [random.uniform(0, SCREEN_WIDTH), random.uniform(0, SCREEN_HEIGHT),
                 random.uniform(0.5, 1.3)] for _ in range(info[4])]
        if info is None:
            return
        color, vx, vy, size, _, kind = info
        dim = tuple(c * 2 // 3 for c in color)
        for p in self.ambient:
            if kind == "vortex":
                dx, dy = SCREEN_WIDTH / 2 - p[0], 280 - p[1]
                d = math.hypot(dx, dy) or 1
                p[0] += (dx - dy * 1.6) / d * p[2]
                p[1] += (dy + dx * 1.6) / d * p[2]
                if d < 90:
                    p[0], p[1] = random.choice((0, SCREEN_WIDTH)), random.uniform(0, SCREEN_HEIGHT)
            else:
                p[0] = (p[0] + vx * p[2] + 0.3 * math.sin((self.frame + p[1]) * 0.02)) % SCREEN_WIDTH
                p[1] = (p[1] + vy * p[2]) % SCREEN_HEIGHT
            pygame.draw.circle(screen, dim, (int(p[0]), int(p[1])), size, 1 if kind == "ring" else 0)
        if world == 2:
            if self.bolt == 0 and random.random() < 1 / 260:
                self.bolt = 10
                x, y = random.uniform(80, SCREEN_WIDTH - 80), 58
                self.bolt_points = [(x, y)]
                while y < 420:
                    x, y = x + random.uniform(-35, 35), y + random.uniform(25, 55)
                    self.bolt_points.append((x, y))
            if self.bolt:
                self.bolt -= 1
                pygame.draw.lines(screen, (120, 80, 190), False, self.bolt_points, 2)

    # ------------------------------------------------------------ передний план
    def draw_debris(self, screen, ox, oy):
        for s in self.smoke:
            s[1] += s[2]
            s[3] -= 1
            k = s[3] / s[4]
            r = int(s[5] * (1.6 - k))
            puff = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(puff, (130, 130, 150, int(70 * k)), (r, r), r)
            screen.blit(puff, (s[0] - r + ox, s[1] - r + oy))
        for p in self.shards:
            p[0] += p[2]
            p[1] += p[3]
            p[2] *= 0.97
            p[3] = p[3] * 0.97 + 0.05
            p[4] -= 1
            p[8] += p[9]
            size = p[7] * (0.4 + 0.6 * p[4] / p[5])
            pts = [(p[0] + ox + math.cos(p[8] + a) * size * m, p[1] + oy + math.sin(p[8] + a) * size * m)
                   for a, m in ((0, 1.4), (2.3, 0.8), (4.1, 1.0))]
            pygame.draw.polygon(screen, p[6], pts)
        for p in self.sparks:
            p[0] += p[2]
            p[1] += p[3]
            p[4] -= 1
            pygame.draw.line(screen, p[5], (p[0] + ox, p[1] + oy),
                             (p[0] - p[2] * 2 + ox, p[1] - p[3] * 2 + oy), 2)
        self.smoke = [s for s in self.smoke if s[3] > 0]
        self.shards = [p for p in self.shards if p[4] > 0]
        self.sparks = [p for p in self.sparks if p[4] > 0]

    def vignette(self, screen, color, strength):
        """Свечение по краям экрана (урон, овердрайв)."""
        surf = self._vignettes.get(color)
        if surf is None:
            surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            for i in range(0, 90, 6):
                alpha = int(200 * (1 - i / 90) ** 2)
                pygame.draw.rect(surf, color + (alpha,), (i, i, SCREEN_WIDTH - 2 * i,
                                                          SCREEN_HEIGHT - 2 * i), 6)
            self._vignettes[color] = surf
        surf.set_alpha(max(0, min(255, int(strength))))
        screen.blit(surf, (0, 0))

    def draw_objective(self, screen, obj, ox, oy):
        if not obj:
            return
        kind, value, x, y = obj
        if kind == "escort":
            if value <= 0:
                return
            x, y = x + ox, y + oy
            pygame.draw.polygon(screen, (70, 95, 140), [(x - 45, y), (x - 25, y - 18), (x + 30, y - 18),
                                                        (x + 45, y), (x + 30, y + 16), (x - 25, y + 16)])
            for wx in (-20, 0, 20):
                pygame.draw.rect(screen, (170, 235, 255), (x + wx - 6, y - 8, 12, 10), border_radius=3)
            pygame.draw.circle(screen, (110, 225, 255), (x, y), 54 + int(2 * math.sin(self.frame * .1)), 1)
            pygame.draw.rect(screen, (60, 0, 0), (x - 40, y + 24, 80, 6))
            pygame.draw.rect(screen, (90, 220, 255), (x - 40, y + 24, int(80 * value), 6))
        elif kind in ("survive", "asteroids"):
            label = "Продержись" if kind == "survive" else "Пролети коридор"
            draw_text(screen, f"{label}: {value} с", 26, (255, 225, 90), (SCREEN_WIDTH // 2, 82),
                      "center", True)

    def draw_intro(self, screen):
        if not self.intro:
            return
        self.intro -= 1
        k = min(1.0, self.intro / 25, (150 - self.intro) / 25)
        h = int(70 * k)
        pygame.draw.rect(screen, (0, 0, 0), (0, 0, SCREEN_WIDTH, h))
        pygame.draw.rect(screen, (0, 0, 0), (0, SCREEN_HEIGHT - h, SCREEN_WIDTH, h))
        if (self.intro // 12) % 2 == 0:
            draw_text(screen, "!!!  ВНИМАНИЕ  !!!", 34, (255, 80, 60), (SCREEN_WIDTH // 2, 390), "center", True)
        slide = int((1 - k) * 500)
        draw_text(screen, self.intro_name, 72, (255, 235, 200),
                  (SCREEN_WIDTH // 2 - slide, 450), "center", True)


def boss_name(snap):
    for alien in snap["a"]:
        if ALIEN_TYPES[alien[0]].get("boss"):
            return ALIEN_TYPES[alien[0]]["name"]
    return "БОСС"
