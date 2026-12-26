import itertools
import math
import random

import pygame

from settings import SCREEN_WIDTH, SCREEN_HEIGHT, ALIEN_TYPES

# Общий счетчик id для пришельцев и метеоритов (снаряд помнит, кого уже пробил)
entity_ids = itertools.count(1)


class Alien:
    """Один пришелец (только логика, без отрисовки).

    state: 'entry'     — эффектный влёт по дуге на позицию строя,
           'formation' — летит в строю флота,
           'dive'      — пикирует на игрока (камикадзе, осколки),
           'ufo'       — золотой конвой, пролетающий по верху экрана,
           'boss'      — босс, двигается и атакует по фазам.
    """

    def __init__(self, kind, x, y, level, hp_scale, coin_mult=1.0, fire_mult=1.0,
                 entry_from=None):
        info = ALIEN_TYPES[kind]
        self.id = next(entity_ids)
        self.kind = kind
        self.target_x, self.target_y = float(x), float(y)
        if entry_from is not None:
            self.start_x, self.start_y = float(entry_from[0]), float(entry_from[1])
            self.x, self.y = self.start_x, self.start_y
            self.entry_t = 0.0
        else:
            self.start_x, self.start_y = float(x), float(y)
            self.x, self.y = float(x), float(y)
            self.entry_t = 1.0
        self.rect = pygame.Rect(0, 0, *info["size"])
        self.rect.center = (round(self.x), round(self.y))

        self.is_boss = info.get("boss", False)
        if self.is_boss:
            self.state = "boss"
        elif kind == "ufo":
            self.state = "ufo"
        elif entry_from is not None:
            self.state = "entry"
        else:
            self.state = "formation"

        base_coins = info["coins"] + (10 * level if self.is_boss else (level - 1) // 5)
        self.coins = max(1, round(base_coins * coin_mult))
        self.max_hp = self.hp = info["hp"] * hp_scale
        self.points = int(info["points"] * (1 + 0.1 * (level - 1)))
        self.shoot_chance = info["shoot"] * (1 + 0.08 * (level - 1)) * fire_mult
        self.ram_damage = info["ram"]
        self.dives = info.get("dive", False)

        self.dead = False
        self.flash = 0                    # кадры белой вспышки после попадания
        self.slowed = 0                   # кадры замедления ледяными снарядами
        self.vx = 0.0
        self.dive_speed = min(3.0 + 0.15 * level, 6.0)
        self.dive_timer = random.randint(150, 680)
        self.dive_warn = 0                # телеграфия перед пикированием
        self.aim_timer = 0                # телеграфия прицела снайпера
        self.aim_target = None            # (tx, ty) цели снайпера
        self.timer = 0
        self.move_phase = 0.0             # накопленная фаза босса (без телепортов при заморозке!)
        self.boss_phase = 1               # 1 -> 2 (<=60% HP) -> 3 (<=25% HP)
        self.elite = None                 # "shield" / "healer" / "bomb"
        self.shield = 0.0                 # запас щита элитного врага
        self.path = None                  # траектория эскадрильи (3 точки Безье)
        self.path_t = 0.0
        self.hover_y = 60 + self.rect.height / 2 + 20

    @property
    def speed_factor(self):
        return 0.5 if self.slowed else 1.0

    def update(self, world):
        if self.flash:
            self.flash -= 1
        if self.slowed:
            self.slowed -= 1
        self.timer += 1
        k = self.speed_factor

        if self.state == "entry":
            self.entry_t = min(1.0, self.entry_t + 0.024)
            # Плавная дуга влёта (ease-out cubic + боковой изгиб)
            e = 1.0 - (1.0 - self.entry_t) ** 3
            arc = math.sin(self.entry_t * math.pi) * (90 if self.start_x < SCREEN_WIDTH / 2 else -90)
            self.x = self.start_x + (self.target_x - self.start_x) * e + arc * 0.45
            self.y = self.start_y + (self.target_y - self.start_y) * e
            if self.entry_t >= 1.0:
                self.x, self.y = self.target_x, self.target_y
                self.state = "formation"

        elif self.state == "formation":
            if self.dives or world.rush:
                if world.rush:
                    # Последние враги уровня идут на таран
                    self.dive_timer = min(self.dive_timer, 20 + self.id % 70)
                if self.dive_warn > 0:
                    self.dive_warn -= 1
                    if self.dive_warn == 0:
                        self.state = "dive"
                else:
                    self.dive_timer -= 1
                    if self.dive_timer <= 0:
                        self.dive_warn = 32   # 0.5с предупреждение перед пикированием
            # Снайпер сначала наводит лазерный прицел (телеграфия 30 кадров)
            if self.aim_timer > 0:
                self.aim_timer -= 1
                if self.aim_timer == 0:
                    world.alien_fire(self, self.aim_target)
                    self.aim_target = None
            elif self.shoot_chance and random.random() < self.shoot_chance * k:
                if self.kind == "sniper":
                    target = world.nearest_player(self.x, self.y)
                    if target is not None:
                        self.aim_timer = 32
                        self.aim_target = (target.x, target.y)
                else:
                    world.alien_fire(self)

        elif self.state == "dive":
            target = world.nearest_player(self.x, self.y)
            if target is not None:
                pull = (target.x - self.x) * 0.02
                self.vx += max(-0.25, min(0.25, pull))
                self.vx = max(-3.2, min(3.2, self.vx))
            self.x += self.vx * k
            self.y += self.dive_speed * k
            if self.y > SCREEN_HEIGHT + 40:
                # Пролетел мимо — заходит на новый круг сверху
                self.y = -40
                self.x = random.uniform(40, SCREEN_WIDTH - 40)
                self.vx = 0.0

        elif self.state == "swoop":
            self.path_t += 0.0042 * k
            t = max(0.0, self.path_t)
            (ax, ay), (bx, by), (cx, cy) = self.path
            u = 1.0 - t
            self.x = u * u * ax + 2 * u * t * bx + t * t * cx
            self.y = u * u * ay + 2 * u * t * by + t * t * cy
            if self.shoot_chance and 0 < t < 0.8 and random.random() < self.shoot_chance * 1.5 * k:
                world.alien_fire(self)
            if self.path_t >= 1.0:
                self.dead = True          # улетела за экран, награды нет

        elif self.state == "carrier":
            self.x = SCREEN_WIDTH / 2 + 430 * math.sin(self.timer * 0.007 * k)
            self.y += (150 - self.y) * 0.03
            if self.timer % 100 == 0 and sum(a.kind == "mini" for a in world.aliens) < 8:
                world.spawn_divers(self, "mini", 2)

        elif self.state == "ufo":
            self.x += self.vx * k
            self.y = 82 + 16 * math.sin(self.timer * 0.08)
            if self.x < -80 or self.x > SCREEN_WIDTH + 80:
                self.dead = True

        elif self.state == "boss":
            self._check_boss_phase(world)
            # Босс фиксируется на месте, когда заряжает/стреляет лазерным лучом
            locked = any(bm["boss_id"] == self.id and bm["warn"] <= 18 for bm in world.beams)
            if not locked:
                self._boss_move(k)
            world.boss_attack(self)

        self.rect.center = (round(self.x), round(self.y))

    def _check_boss_phase(self, world):
        frac = self.hp / self.max_hp
        new_phase = 3 if frac <= 0.25 else (2 if frac <= 0.60 else 1)
        if new_phase > self.boss_phase:
            self.boss_phase = new_phase
            world.on_boss_phase(self, new_phase)

    def _boss_move(self, k):
        # Плавное накопление фазы — при заморозке босс замедляется без телепортов!
        phase_mult = 1.0 + 0.28 * (self.boss_phase - 1)
        self.move_phase += 0.008 * k * phase_mult
        t = self.move_phase
        swing = SCREEN_WIDTH / 2 - self.rect.width / 2 - 20
        target_y = self.hover_y
        if self.kind in ("guardian", "overlord"):
            # Страж и Повелитель летают «восьмеркой»
            target_y += 45 * math.sin(2 * t)
        self.y += (target_y - self.y) * 0.035
        self.x = SCREEN_WIDTH / 2 + swing * math.sin(t)
