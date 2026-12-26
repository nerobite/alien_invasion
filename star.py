import math
import random

import pygame

from settings import SCREEN_WIDTH, SCREEN_HEIGHT
from utils import resource_path

STAR_TINTS = [
    (255, 255, 255),
    (180, 220, 255),
    (255, 235, 185),
    (210, 195, 255),
    (170, 250, 240),
]


class Starfield:
    """Многослойное звездное небо с цветным мерцанием и эффектом варп-прыжка."""

    def __init__(self, count=140):
        images = []
        for i in range(1, 9):
            image = pygame.image.load(resource_path(f"images/star_{i}.bmp")).convert()
            image.set_colorkey((0, 0, 0))
            images.append(image)

        self.stars = []
        self.warp = 0.0
        self.frame = 0
        for _ in range(count):
            layer = random.choice((1, 1, 2, 2, 3))
            base = random.choice(images)
            size = random.randint(2, 3) * layer + 1
            image = pygame.transform.smoothscale(base, (size, size))
            image.set_colorkey((0, 0, 0))
            image.set_alpha(95 + 50 * layer)
            color = random.choice(STAR_TINTS)
            phase = random.uniform(0, 2 * math.pi)
            self.stars.append([image, random.uniform(0, SCREEN_WIDTH),
                               random.uniform(0, SCREEN_HEIGHT), 0.16 * layer,
                               layer, color, phase])

    def trigger_warp(self, strength=1.0):
        """Запускает кратковременный варп-рывок при переходе между уровнями."""
        self.warp = max(self.warp, float(strength))

    def update(self, speed=1.0):
        self.frame += 1
        warp_mult = 1.0 + 16.0 * self.warp
        for star in self.stars:
            star[2] += star[3] * speed * warp_mult
            if star[2] > SCREEN_HEIGHT:
                star[2] = -star[0].get_height() - 10
                star[1] = random.uniform(0, SCREEN_WIDTH)
        if self.warp > 0:
            self.warp = max(0.0, self.warp * 0.94 - 0.008)

    def draw(self, screen):
        if self.warp > 0.06:
            # Варп-линии: звезды вытягиваются в яркие полосы
            for _, x, y, spd, layer, color, _ in self.stars:
                length = max(4, int(spd * 55 * self.warp))
                c = tuple(min(255, int(ch * (0.5 + 0.5 * layer / 3))) for ch in color)
                pygame.draw.line(screen, c, (int(x), int(y)), (int(x), int(y - length)),
                                 1 if layer < 3 else 2)
            return

        t = self.frame * 0.06
        for image, x, y, _, layer, color, phase in self.stars:
            ix, iy = int(x), int(y)
            if layer == 3 and math.sin(t + phase) > 0.65:
                # Яркие ближние звезды мягко мерцают
                pygame.draw.circle(screen, color, (ix + 3, iy + 3), 2)
            screen.blit(image, (ix, iy))
