import math
import random

import pygame

from bullet import Bullet
from settings import (PET_REPAIR,
                      SCREEN_WIDTH, SCREEN_HEIGHT, SHIP_MIN_Y, FPS, GUN_LAYOUTS,
                      SHIPS, COMBO_WINDOW, combo_tier, compute_stats)

DASH_DURATION = 13


class PlayerShip:
    """Корабль игрока в игровом мире (только логика, без отрисовки)."""

    def __init__(self, index, loadout, n_players=1):
        self.index = index
        self.connected = True
        self.spawn_x = SCREEN_WIDTH * (index + 1) / (n_players + 1)
        self.rect = pygame.Rect(0, 0, 1, 1)
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.tilt = 0.0

        self.hp = self.max_hp = 1
        self.lives = self.max_lives = 0
        self.alive = True
        self.apply_loadout(loadout)
        self.hp = self.max_hp
        self.pet = int(loadout.get("pet", 0))
        self.look = list(loadout.get("look", ["stock", "none", ""]))[:3]
        self.pet_x = self.pet_y = 0.0
        self.pet_cd = 0
        self.pet_block = 0

        self.effects = {}      # временные эффекты: имя -> кадров осталось
        self.perks = {}        # roguelite-перки на текущий забег: id -> стаков
        self.temp_weapon = None
        self.temp_cooldown = 0
        self.invuln = 90       # кадры неуязвимости после появления
        self.grace = 0         # короткая защита от повторного урона
        self.cooldown = 0
        self.dash_timer = 0    # активный рывок (дает i-frames)
        self.dash_cd = 0       # откат рывка
        self.dash_max_cd = SHIPS[self.ship]["dash_cd"]
        self.dash_dir = (0.0, -1.0)
        self.ult_charge = 0.0  # 0..100
        self.ult_lock = 0      # пауза набора заряда от самой ульты
        self.combo = 0
        self.combo_timer = 0
        self.max_combo = 0
        self._vamp_kills = 0
        self.drone_angle = 0.0
        self.drone_cd = 0
        self.wave_damage = 0.0   # для оценки за уровень
        self.wave_deaths = 0
        self.score = 0
        self.coins = 0
        self.kills = 0
        self.respawn()

    def perk(self, name):
        return self.perks.get(name, 0)

    def add_perk(self, name):
        self.perks[name] = self.perks.get(name, 0) + 1

    @property
    def combo_max_timer(self):
        return int(COMBO_WINDOW * (1.5 if self.perk("combo_master") else 1.0))

    @property
    def combo_mult(self):
        return combo_tier(self.combo)[0]

    def register_kill(self, world, amount=1):
        """Обновляет комбо, заряд ульты и вампиризм при убийстве врага."""
        old_mult = self.combo_mult
        step = 2 if (self.perk("combo_master") and self.combo >= 4) else 1
        self.combo += amount * step
        self.max_combo = max(self.max_combo, self.combo)
        self.combo_timer = self.combo_max_timer
        new_mult = self.combo_mult
        if new_mult > old_mult:
            world.events.append(["cu", self.index, new_mult])
        if new_mult >= 5 and old_mult < 5:
            self.effects["frenzy"] = 480
        # Заряд ульты (ускорен в ионной буре и на Родине пришельцев)
        charge_mult = 1.35 if world.world.get("hazard") in ("ion_storm", "overcharge") else 1.0
        self.add_ult(4.5 * amount * charge_mult)
        # Перк «Вампиризм»
        vamp = self.perk("vampirism")
        if vamp:
            self._vamp_kills += amount
            if self._vamp_kills >= 5:
                self._vamp_kills -= 5
                heal = self.max_hp * 0.08 * vamp
                self.hp = min(self.max_hp, self.hp + heal)

    def add_ult(self, amount):
        if self.ult_lock > 0:
            return
        self.ult_charge = min(100.0, self.ult_charge + amount)

    def reset_combo(self):
        self.combo = 0
        self.combo_timer = 0

    def apply_loadout(self, loadout):
        """Применяет корпус, улучшения, оружие и снаряды.
        Можно вызывать посреди игры (покупки между уровнями, смена оружия)."""
        stats = compute_stats(loadout)
        hp_ratio = self.hp / self.max_hp
        self.loadout = loadout
        self.owned_weapons = set(loadout.get("weapons", [])) | {stats["weapon"]}
        self.owned_ammo = set(loadout.get("ammos", [])) | {stats["ammo"]}
        self.ship = stats["ship"]
        self.weapon = stats["weapon"]
        self.ammo = stats["ammo"]
        self.armor = stats["armor"]
        self.guns = stats["guns"]
        self.damage_mult = stats["damage_mult"]
        self.fire_cooldown = stats["cooldown"]
        self.speed = stats["speed"]
        self.regen = stats["regen"] / FPS
        self.max_hp = stats["max_hp"]
        self.hp = max(1.0, hp_ratio * self.max_hp)
        self.dash_max_cd = SHIPS[self.ship]["dash_cd"]
        # Фикс бага: при смене «Крепости» на другой корабль не обнулять последнюю жизнь
        new_lives = self.lives + stats["lives"] - self.max_lives
        self.lives = max(1, new_lives) if self.alive else max(0, new_lives)
        self.max_lives = stats["lives"]
        center = self.rect.center
        self.rect = pygame.Rect(0, 0, *SHIPS[self.ship]["size"])
        self.rect.center = center

    def _switch(self, weapon, ammo):
        """Смена оружия (E) и снарядов (Q) — только на купленные."""
        if weapon == self.weapon and ammo == self.ammo:
            return
        if weapon not in self.owned_weapons:
            weapon = self.weapon
        if ammo not in self.owned_ammo:
            ammo = self.ammo
        if (weapon, ammo) != (self.weapon, self.ammo):
            self.apply_loadout(dict(self.loadout, weapon=weapon, ammo=ammo))

    def grant_weapon(self, weapon, frames):
        """Трофейное оружие из контейнера на время (даже если оно не куплено)."""
        self.temp_weapon = weapon
        self.temp_cooldown = compute_stats(dict(self.loadout, weapon=weapon))["cooldown"]
        self.effects["weapon"] = frames

    @property
    def current_weapon(self):
        return self.temp_weapon or self.weapon

    def drone_positions(self):
        """Текущие координаты орбитальных дронов (перк «Боевой дрон»)."""
        count = self.perk("drone")
        if not count or not self.alive:
            return []
        radius = max(self.rect.width, self.rect.height) * 0.72 + 12
        return [
            (self.x + math.cos(self.drone_angle + i * math.pi) * radius,
             self.y + math.sin(self.drone_angle + i * math.pi) * radius)
            for i in range(count)
        ]

    def _tick_effects(self):
        for name in list(self.effects):
            self.effects[name] -= 1
            if self.effects[name] <= 0:
                del self.effects[name]
                if name == "weapon":
                    self.temp_weapon = None
        if "radiation" in self.effects:
            # Радиация медленно разъедает корпус, но не добивает
            self.hp = max(1.0, self.hp - 5 / FPS)

    def _update_pet(self, world, bullets):
        """Дрон-питомец летит рядом и помогает по мере прокачки."""
        if not self.pet_y:
            self.pet_x, self.pet_y = self.x - 60, self.y
        self.pet_x += (self.x - 62 - self.pet_x) * 0.07
        self.pet_y += (self.y + 8 * math.sin(self.pet_x * 0.05) - self.pet_y) * 0.07
        if self.pet_block:
            self.pet_block -= 1
        if self.pet >= 5:
            self.hp = min(self.max_hp, self.hp + PET_REPAIR / FPS)
        if self.pet_cd:
            self.pet_cd -= 1
        elif self.pet >= 2 and world is not None and world.aliens:
            self.pet_cd = 35 if self.pet >= 4 else 70
            target = min(world.aliens, key=lambda a: (a.x - self.pet_x) ** 2 + (a.y - self.pet_y) ** 2)
            angle = math.degrees(math.atan2(target.x - self.pet_x, -(target.y - self.pet_y)))
            bullets.append(Bullet(self.index, "laser", "standard", self.pet_x, self.pet_y, angle,
                                  self.damage_mult * 0.8))

    def respawn(self):
        """Ставит корабль в стартовую точку у нижнего края экрана."""
        self.x = float(self.spawn_x)
        self.y = float(SCREEN_HEIGHT - self.rect.height / 2 - 10)
        self.vx = self.vy = 0.0
        self.tilt = 0.0
        self.rect.center = (round(self.x), round(self.y))

    @property
    def hitbox(self):
        return self.rect.inflate(-self.rect.width // 3, -self.rect.height // 3)

    def update(self, inp, world=None):
        """Движение, рывок, ульта, дроны и стрельба. Возвращает список новых снарядов."""
        if self.invuln > 0:
            self.invuln -= 1
        if self.grace > 0:
            self.grace -= 1
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.dash_cd > 0:
            self.dash_cd -= 1
        if self.ult_lock > 0:
            self.ult_lock -= 1
        if self.combo_timer > 0:
            self.combo_timer -= 1
            if self.combo_timer == 0:
                self.combo = 0
        self.hp = min(self.max_hp, self.hp + self.regen)
        self._tick_effects()
        self._switch(inp.get("w", self.weapon), inp.get("a", self.ammo))

        dx = inp.get("r", 0) - inp.get("l", 0)
        dy = inp.get("d", 0) - inp.get("u", 0)
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071
        if "virus" in self.effects:
            dx, dy = -dx, -dy          # «вирус» путает управление

        # Активация рывка (Shift / ПКМ)
        if inp.get("sh") and self.dash_cd <= 0 and self.dash_timer <= 0:
            self.dash_timer = DASH_DURATION
            self.dash_cd = self.dash_max_cd
            self.invuln = max(self.invuln, DASH_DURATION + 4)
            self.dash_dir = (dx, dy) if (dx or dy) else (0.0, -1.0)
            if world is not None:
                world.on_player_dash(self)

        # Активация ульты (F / Tab)
        if inp.get("ul") and self.ult_charge >= 100.0 and world is not None:
            self.ult_charge = 0.0
            self.ult_lock = 45
            world.trigger_ult(self)

        speed = self.speed
        if "corrosion" in self.effects:
            speed *= 0.5
        if "overdrive" in self.effects or "jackpot" in self.effects:
            speed *= 1.18
        if self.ship == "interceptor" and "overdrive" in self.effects:
            speed *= 1.20

        ice = world is not None and world.world.get("hazard") == "ice_drift"
        if self.dash_timer > 0:
            self.dash_timer -= 1
            vx = self.dash_dir[0] * self.speed * 3.1
            vy = self.dash_dir[1] * self.speed * 3.1
            self.vx, self.vy = vx, vy
        elif ice:
            # Ледяные кольца: плавная инерция
            self.vx = self.vx * 0.84 + dx * speed * 0.22
            self.vy = self.vy * 0.84 + dy * speed * 0.22
        else:
            self.vx = dx * speed
            self.vy = dy * speed

        # Гравитационный импульс мира / босса
        if world is not None and world.gravity_timer > 0 and self.dash_timer <= 0:
            gx, gy = world.gravity_pos
            gdx, gdy = gx - self.x, gy - self.y
            gdist = math.hypot(gdx, gdy) or 1.0
            self.vx += (gdx / gdist) * world.gravity_force
            self.vy += (gdy / gdist) * world.gravity_force

        # Крен корпуса при движении влево-вправо
        target_tilt = -dx * 10.0
        self.tilt += (target_tilt - self.tilt) * 0.25

        half_w, half_h = self.rect.width / 2, self.rect.height / 2
        self.x = min(max(self.x + self.vx, half_w), SCREEN_WIDTH - half_w)
        self.y = min(max(self.y + self.vy, SHIP_MIN_Y + half_h),
                     SCREEN_HEIGHT - half_h - 4)
        self.rect.center = (round(self.x), round(self.y))

        new_bullets = []
        if self.pet:
            self._update_pet(world, new_bullets)
        # Основная стрельба
        if inp.get("f") and self.cooldown <= 0 and "jam" not in self.effects:
            cooldown = self.temp_cooldown if self.temp_weapon else self.fire_cooldown
            if {"overdrive", "jackpot", "frenzy"} & self.effects.keys():
                cooldown = max(2, cooldown // 2)
            self.cooldown = cooldown
            damage = self.damage_mult
            if "power" in self.effects or "jackpot" in self.effects:
                damage *= 1.5
            if self.perk("berserk"):
                missing = max(0.0, 1.0 - self.hp / self.max_hp)
                damage *= 1.0 + 0.6 * missing
            bounces = self.perk("ricochet")
            crit_chance = 0.20 * self.perk("crit")
            weapon = self.current_weapon
            for offset, angle in GUN_LAYOUTS[self.guns]:
                is_crit = bool(crit_chance and random.random() < crit_chance)
                new_bullets.append(Bullet(self.index, weapon, self.ammo, self.x + offset,
                                          self.rect.top + 8, angle, damage,
                                          bounces=bounces, crit=is_crit))
            if world is not None:
                world.events.append(["sh", weapon, self.index, round(self.x), round(self.rect.top + 6)])

        # Орбитальные боевые дроны (перк «Боевой дрон»)
        if self.perk("drone") and world is not None:
            self.drone_angle = (self.drone_angle + 0.05) % (2 * math.pi)
            if self.drone_cd > 0:
                self.drone_cd -= 1
            elif world.aliens:
                self.drone_cd = 26
                for dx_pos, dy_pos in self.drone_positions():
                    target = min(world.aliens,
                                 key=lambda a: (a.x - dx_pos) ** 2 + (a.y - dy_pos) ** 2)
                    ang = math.degrees(math.atan2(target.x - dx_pos, -(target.y - dy_pos)))
                    new_bullets.append(Bullet(self.index, "laser", "standard",
                                              dx_pos, dy_pos, ang, self.damage_mult * 0.9,
                                              bounces=self.perk("ricochet")))
        return new_bullets
