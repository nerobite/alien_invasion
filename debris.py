import math
import random

import pygame

from alien import entity_ids
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, WRECKS


class Wreck:
    """Обломок разбитого корабля, медленно дрейфующий по полю.
    Если расстрелять — выпадает контейнер с сюрпризом (Pickup)."""

    def __init__(self, variant, hp_scale=1.0):
        info = WRECKS[variant]
        self.id = next(entity_ids)
        self.variant = variant
        self.x = random.uniform(60, SCREEN_WIDTH - 60)
        self.y = -40.0
        self.vx = random.uniform(-0.6, 0.6)
        self.vy = random.uniform(0.7, 1.3)
        self.rect = pygame.Rect(0, 0, *info["size"])
        self.rect.center = (round(self.x), round(self.y))
        self.max_hp = self.hp = info["hp"] * hp_scale
        self.damage = info["damage"]
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-0.8, 0.8)
        self.flash = 0
        self.dead = False

    def update(self):
        if self.flash:
            self.flash -= 1
        self.x += self.vx
        self.y += self.vy
        self.angle = (self.angle + self.spin) % 360
        self.rect.center = (round(self.x), round(self.y))

    def off_screen(self):
        return self.y > SCREEN_HEIGHT + 60 or self.x < -80 or self.x > SCREEN_WIDTH + 80


class Pickup:
    """Контейнер, выпавший из обломка или НЛО.
    risky=False — зеленый (гарантированный бонус),
    risky=True  — фиолетовый «?» (джекпот или проклятие)."""

    def __init__(self, x, y, risky=False):
        self.x, self.y = float(x), float(y)
        self.risky = bool(risky)
        self.rect = pygame.Rect(0, 0, 32, 32)
        self.rect.center = (round(x), round(y))
        self.dead = False

    def update(self, players=()):
        self.y += 1.4
        # Полезные контейнеры притягиваются магнитом (особенно с перком «Гипермагнит»)
        if not self.risky and players:
            for p in players:
                if not p.alive:
                    continue
                radius = 110 * (2.5 if p.perk("magnet") else 1.0)
                dx, dy = p.x - self.x, p.y - self.y
                dist = math.hypot(dx, dy)
                if 1 < dist < radius:
                    pull = 4.5 if p.perk("magnet") else 2.2
                    self.x += dx / dist * pull
                    self.y += dy / dist * pull
                    break
        self.rect.center = (round(self.x), round(self.y))

    def off_screen(self):
        return self.y > SCREEN_HEIGHT + 30


class CoinDrop:
    """Физическая монета, вылетающая из врага и притягивающаяся магнитом к игроку."""

    def __init__(self, x, y, amount, owner):
        self.x, self.y = float(x), float(y)
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.5, 4.0)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 1.2
        self.amount = amount
        self.owner = owner
        self.age = 0
        self.dead = False
        self.rect = pygame.Rect(0, 0, 18, 18)
        self.rect.center = (round(x), round(y))

    def update(self, players):
        self.age += 1
        target = None
        if self.owner is not None and self.owner < len(players) and players[self.owner].alive:
            target = players[self.owner]
        else:
            alive = [p for p in players if p.alive]
            if alive:
                target = min(alive, key=lambda p: (p.x - self.x) ** 2 + (p.y - self.y) ** 2)

        attracted = False
        if target is not None and self.age > 10:
            dx, dy = target.x - self.x, target.y - self.y
            dist = math.hypot(dx, dy)
            magnet_r = 200 * (2.4 if target.perk("magnet") else 1.0) + self.age * 1.4
            if dist < magnet_r and dist > 0.1:
                pull = min(13.0, 4.5 + self.age * 0.12)
                self.vx = self.vx * 0.78 + (dx / dist) * pull * 0.28
                self.vy = self.vy * 0.78 + (dy / dist) * pull * 0.28
                attracted = True

        if not attracted:
            self.vx *= 0.96
            self.vy = min(self.vy + 0.08, 3.2)

        self.x += self.vx
        self.y += self.vy
        self.rect.center = (round(self.x), round(self.y))

    def off_screen(self):
        return self.y > SCREEN_HEIGHT + 40 or self.x < -60 or self.x > SCREEN_WIDTH + 60
