import math
import random

import pygame

from alien import Alien
from bullet import Bullet, EnemyBullet
from debris import Wreck, Pickup, CoinDrop
from meteor import Meteor
from settings import (HP_GROWTH, HP_GROWTH_SQ, DAMAGE_GROWTH, COOP_HP, COIN_FALLOFF, COIN_MIN_RATE,
                      SCREEN_WIDTH, SCREEN_HEIGHT, FORMATION_TOP, SLOT_W, SLOT_H,
                      FLEET_DROP, PLAYER_COLORS, WORLDS, LEVELS_PER_WORLD,
                      DIFFICULTIES, AMMO_ORDER, ALIEN_TYPES, BOSS_ATTACKS, WRECKS,
                      WRECKS_PER_10S, PICKUPS, WEAPON_ORDER, WEAPONS, SHIPS,
                      RUN_PERKS, PERK_ORDER, world_of_level, FPS, ALIEN_COLORS, ELITES,
                      ELITE_FIRST_LEVEL, ELITE_CHANCE, ELITE_MAX, OBJECTIVES, OBJECTIVE_NAMES,
                      SURVIVE_FRAMES, ASTEROID_FRAMES, RANK_BONUS)
from ship import PlayerShip

WAVE_CLEAR_DELAY = 95     # кадров между последним сбитым врагом и перерывом
GAME_OVER_DELAY = 120     # кадров между гибелью последнего корабля и концом игры
FORMATIONS = ("grid", "wedge", "diamond", "columns", "arc")


class GameWorld:
    """Вся игровая логика. Не рисует и не читает клавиатуру:
    получает нажатия игроков в step() и отдает состояние в snapshot().
    Поэтому один и тот же мир работает и в одиночной, и в сетевой игре.

    После каждой отбитой волны мир встает на перерыв (intermission = True):
    в это время можно выбрать перк и зайти в магазин. Следующий уровень начинает next_level().
    """

    def __init__(self, loadouts, difficulty="normal", start_world=0):
        n = len(loadouts)
        self.players = [PlayerShip(i, lo, n) for i, lo in enumerate(loadouts)]
        self.difficulty = difficulty if difficulty in DIFFICULTIES else "normal"
        self.diff = DIFFICULTIES[self.difficulty]
        self.level = start_world * LEVELS_PER_WORLD + 1
        self.aliens = []
        self.bullets = []
        self.enemy_bullets = []
        self.meteors = []
        self.meteor_warnings = []   # [side, y, timer, max_timer, big, hp_scale, speed_mult]
        self.wrecks = []
        self.pickups = []
        self.coin_drops = []
        self.beams = []             # лазерные лучи боссов
        self.events = []            # события для рендера и звука
        self.perk_choices = {}      # player_index -> [perk_id, ...]
        self.fleet_direction = 1
        self.banner = ""
        self.banner_timer = 0
        self.clear_timer = 0
        self.over_timer = 0
        self.wave_timer = 0
        self.freeze = 0             # стоп-кадр после мощного взрыва
        self.slow = 0               # замедление времени после гибели босса
        self.rush = False           # последние враги идут на таран
        self.squads_left = 0
        self.squad_timer = 0
        self.objective = None       # цель уровня: dict(kind=..., ...)
        self.ranks = []
        self.ufo_timer = random.randint(900, 1500)
        self.storm_timer = 0
        self.gravity_timer = 0
        self.gravity_pos = (SCREEN_WIDTH / 2, 260.0)
        self.gravity_force = 0.0
        self.intermission = False
        self.game_over = False
        self._start_wave()

    @property
    def score(self):
        """Общий счет команды."""
        return sum(p.score for p in self.players)

    @property
    def world_index(self):
        return world_of_level(self.level)

    @property
    def world(self):
        return WORLDS[self.world_index]

    @property
    def level_in_world(self):
        return (self.level - 1) % LEVELS_PER_WORLD + 1

    @property
    def is_boss_level(self):
        return self.level_in_world == LEVELS_PER_WORLD

    def _world_coin_mult(self):
        hazard = self.world.get("hazard")
        if hazard == "spores":
            return 1.15
        if hazard == "barrage":
            return 1.20
        if hazard == "overcharge":
            return 1.25
        return 1.0

    # ------------------------------------------------------------ волны и формации
    @property
    def coin_rate(self):
        """Чем дальше забег, тем скромнее награда относительно силы врагов."""
        return max(COIN_MIN_RATE, 1.0 - COIN_FALLOFF * (self.level - 1))

    def _hp_scale(self):
        """Пришельцы крепче с каждым уровнем, в игре вдвоем и на высокой сложности."""
        step = self.level - 1
        return ((1 + HP_GROWTH * step + HP_GROWTH_SQ * step * step)
                * (1 + COOP_HP * (len(self.players) - 1))
                * self.diff["hp"])

    def _new_alien(self, kind, x, y, hp_scale=None, entry_from=None):
        fire_mult = self.diff["fire"] * (1.2 if self.world.get("hazard") == "barrage" else 1.0)
        return Alien(kind, x, y, self.level, hp_scale or self._hp_scale(),
                     self.diff["coins"] * self._world_coin_mult() * self.coin_rate, fire_mult,
                     entry_from=entry_from)

    def _show_banner(self, text, frames=150):
        self.banner = text
        self.banner_timer = frames

    def _formation_slots(self, pattern, rows, cols, top):
        """Генерирует список (row_idx, x, y) для разных фигурных построений."""
        slots = []
        start_x = (SCREEN_WIDTH - cols * SLOT_W) / 2 + SLOT_W / 2
        mid_c = (cols - 1) / 2.0
        mid_r = (rows - 1) / 2.0
        for row in range(rows):
            for col in range(cols):
                x = start_x + col * SLOT_W
                y = top + row * SLOT_H
                if pattern == "wedge":
                    # Боевой V-клин: центр ниже, фланги выше
                    y += int((mid_c - abs(col - mid_c)) * 12)
                    if row == rows - 1 and abs(col - mid_c) > mid_c * 0.65:
                        continue
                elif pattern == "diamond":
                    # Ромб: убираем углы
                    norm = abs(col - mid_c) / max(1.0, mid_c) + abs(row - mid_r) / max(1.0, mid_r)
                    if norm > 1.32:
                        continue
                elif pattern == "columns":
                    # Две фланговые колонны с коридором в центре
                    if abs(col - mid_c) < 0.9:
                        continue
                elif pattern == "arc":
                    # Волна / полукруг
                    y += int(math.sin((col / max(1, cols - 1)) * math.pi) * 48)
                slots.append((row, x, y))
        return slots

    def _start_wave(self):
        self.fleet_direction = 1
        self.enemy_bullets.clear()
        self.beams.clear()
        self.meteor_warnings.clear()
        self.wave_timer = 0
        self.storm_timer = 0
        self.gravity_timer = 0
        self.ufo_timer = random.randint(600, 1100) if self.world.get("hazard") == "reinforcements" \
            else random.randint(1000, 1700)

        # Перк «Энергощит» дает 4 секунды щита в начале каждой волны
        for player in self.players:
            if player.alive and player.perk("nano_shield"):
                player.effects["shield"] = max(player.effects.get("shield", 0), 240)

        self.rush = False
        self.ranks = []
        self.freeze = self.slow = 0
        self.objective = None
        self.squads_left = 0
        for player in self.players:
            player.wave_damage = 0.0
            player.wave_deaths = 0
        kind = None if self.is_boss_level else OBJECTIVES.get(self.level_in_world)
        if kind:
            self.objective = dict(kind=kind)

        top = FORMATION_TOP
        title = f"Мир {self.world_index + 1}: {self.world['name']} — уровень {self.level_in_world}"
        if self.is_boss_level:
            boss_scale = ((3 + 0.5 * self.level) * (1 + COOP_HP * (len(self.players) - 1))
                          * self.diff["hp"])
            self.aliens.append(self._new_alien(self.world["boss"], SCREEN_WIDTH / 2, -100,
                                               boss_scale))
            rows, cols, top = 2, 10, FORMATION_TOP + 205
            pattern = "arc"
            self._show_banner(title + ". БОСС!", 180)
            self.events.append(["bs"])
        else:
            rows = min(3 + (self.level - 1) // 6, 6)
            cols = min(8 + (self.level - 1) // 5, 12)
            pattern = FORMATIONS[(self.level - 1) % len(FORMATIONS)]
            self._show_banner(f"{OBJECTIVE_NAMES[kind]} — уровень {self.level_in_world}"
                              if kind else title)
            # Строй меньше, зато по ходу боя налетают эскадрильи
            rows = max(2, rows - 1)
            self.squads_left = min(1 + (self.level - 1) // 4, 3)
            self.squad_timer = 420

        slots = self._formation_slots(pattern, rows, cols, top)
        if kind in ("survive", "asteroids"):
            frames = SURVIVE_FRAMES if kind == "survive" else ASTEROID_FRAMES
            self.objective.update(left=frames, total=frames)
            slots = []
            self.squads_left = 0
            self.squad_timer = 60
        elif kind == "escort":
            hp = 90.0 + 12 * self.level
            self.objective.update(x=200.0, y=SCREEN_HEIGHT * 0.68, dir=1, hp=hp, max_hp=hp)
        elif kind == "carrier":
            carrier = self._new_alien("carrier", SCREEN_WIDTH / 2, -60)
            carrier.state = "carrier"
            self.aliens.append(carrier)
            self.objective.update(boss_id=carrier.id)
            slots = [s for s in self._formation_slots("grid", 1, cols, FORMATION_TOP + 170)]
            self.squads_left = 0
        for idx, (row, x, y) in enumerate(slots):
            # Плавный влёт сверху-сбоку с небольшим разбросом по высоте
            from_left = x < SCREEN_WIDTH / 2
            entry_x = -60 - (idx % 4) * 35 if from_left else SCREEN_WIDTH + 60 + (idx % 4) * 35
            entry_y = -40 - row * 35
            self.aliens.append(self._new_alien(self._pick_kind(row), x, y,
                                               entry_from=(entry_x, entry_y)))
        self._make_elites()

    def _make_elites(self):
        """Часть пришельцев строя становится элитными."""
        if self.level < ELITE_FIRST_LEVEL:
            return
        count = 0
        for alien in self.aliens:
            if count >= ELITE_MAX:
                break
            if alien.is_boss or alien.kind == "carrier" or random.random() > ELITE_CHANCE:
                continue
            count += 1
            alien.elite = random.choice(ELITES)
            alien.max_hp = alien.hp = alien.hp * 1.6
            if alien.elite == "shield":
                alien.shield = alien.max_hp
            alien.coins *= 4
            alien.points *= 3

    def spawn_squad(self):
        """Эскадрилья пролетает дугой через всё поле."""
        from_left = random.random() < 0.5
        x0, x2 = (-60, SCREEN_WIDTH + 60) if from_left else (SCREEN_WIDTH + 60, -60)
        dip = random.uniform(620, 860)
        y0, y2 = random.uniform(70, 200), random.uniform(70, 200)
        kind = self._pick_kind(1)
        for i in range(5):
            alien = self._new_alien(kind, x0, y0)
            alien.state = "swoop"
            alien.path = ((x0, y0), (SCREEN_WIDTH / 2, dip), (x2, y2))
            alien.path_t = -i * 0.055
            self.aliens.append(alien)

    def _update_waves(self):
        """Эскадрильи, таран последних врагов и таймеры целей уровня."""
        if self.clear_timer or not any(p.alive for p in self.players):
            return
        obj = self.objective or {}
        kind = obj.get("kind")
        if kind in ("survive", "asteroids"):
            obj["left"] = max(0, obj["left"] - 1)
        if kind == "survive":
            self.squad_timer -= 1
            if self.squad_timer <= 0 and obj["left"] > 3 * FPS:
                self.spawn_squad()
                self.squad_timer = 170
        elif kind == "asteroids":
            if self.wave_timer % 22 == 0 and obj["left"] > 2 * FPS and len(self.meteors) < 16:
                self.meteors.append(Meteor.from_top(self.diff["hp"], self.diff["speed"] * 1.3))
        elif self.squads_left:
            self.squad_timer -= 1
            if self.squad_timer <= 0 or not self.aliens:
                self.spawn_squad()
                self.squads_left -= 1
                self.squad_timer = 600
        if kind == "escort" and obj["hp"] > 0:
            obj["x"] += 0.9 * obj["dir"]
            if not 90 < obj["x"] < SCREEN_WIDTH - 90:
                obj["dir"] *= -1
        formation = sum(a.state in ("formation", "entry") for a in self.aliens)
        self.rush = (not self.is_boss_level and not self.squads_left and self.wave_timer > 240
                     and 0 < formation <= 4)
        if self.wave_timer % 150 == 0:
            for healer in [a for a in self.aliens if a.elite == "healer"]:
                for a in self.aliens:
                    if a.hp < a.max_hp and math.hypot(a.x - healer.x, a.y - healer.y) < 170:
                        a.hp = min(a.max_hp, a.hp + 0.25 * a.max_hp)
                        self.events.append(["hl", a.rect.centerx, a.rect.centery])

    def _escort_rect(self):
        obj = self.objective
        if not obj or obj["kind"] != "escort" or obj["hp"] <= 0:
            return None
        return pygame.Rect(obj["x"] - 45, obj["y"] - 20, 90, 40)

    def _hurt_escort(self, amount):
        obj = self.objective
        obj["hp"] -= amount
        self.events.append(["ht", round(obj["x"]), round(obj["y"]), 1])
        if obj["hp"] <= 0:
            obj["hp"] = 0
            self.events.append(["x", round(obj["x"]), round(obj["y"]), 120, 220, 255, 3])
            self._show_banner("ТРАНСПОРТ ПОТЕРЯН", 120)

    def _pick_kind(self, row):
        """Случайный тип пришельца из набора текущего мира.
        На первых уровнях мира доступны только первые типы из списка."""
        enemies = list(self.world["enemies"].items())
        allowed = enemies[:min(len(enemies), 2 + (self.level_in_world - 1) // 2)]
        if self.level > LEVELS_PER_WORLD * len(WORLDS):
            allowed = enemies   # второй круг миров — сразу все враги
        kinds = [k for k, _ in allowed]
        weights = [w * (3 if row == 0 and k in ("tank", "bomber", "twin") else 1) for k, w in allowed]
        return random.choices(kinds, weights)[0]

    def spawn_divers(self, source, kind, count):
        for i in range(count):
            alien = self._new_alien(kind, source.x + (i - (count - 1) / 2) * 50, source.y + 30)
            alien.state = "dive"
            if kind == "mini":
                alien.dive_speed *= 0.7
                alien.vx = (i - (count - 1) / 2) * 2
            self.aliens.append(alien)

    def _spawn_ufo(self):
        """Золотой конвой (бонусное НЛО) — при уничтожении осыпает монетами и роняет бонус."""
        from_left = random.random() < 0.5
        x = -50 if from_left else SCREEN_WIDTH + 50
        ufo = self._new_alien("ufo", x, 82)
        ufo.vx = (3.0 + 0.05 * self.level) * (1 if from_left else -1)
        self.aliens.append(ufo)
        self._show_banner("Золотой конвой! Сбей его!", 110)

    def _roll_perks(self):
        """Формирует по 3 случайных доступных перка для каждого игрока."""
        self.perk_choices = {}
        for player in self.players:
            available = [pid for pid in PERK_ORDER
                         if player.perk(pid) < RUN_PERKS[pid]["max_stacks"]]
            if available:
                self.perk_choices[player.index] = random.sample(available, min(3, len(available)))

    def choose_perk(self, player_index, perk_id):
        """Применяет выбранный в перерыве перк для игрока."""
        choices = self.perk_choices.get(player_index)
        if not choices or perk_id not in choices:
            return False
        self.players[player_index].add_perk(perk_id)
        del self.perk_choices[player_index]
        return True

    def next_level(self):
        """Конец перерыва: следующий уровень."""
        if not self.intermission:
            return
        self.intermission = False
        self.perk_choices.clear()
        self.level += 1
        # Погибший напарник возвращается в бой с одной жизнью
        for player in self.players:
            if not player.alive and player.connected:
                player.alive = True
                player.lives = 1
                player.hp = player.max_hp
                player.invuln = 120
                player.respawn()
            elif player.alive:
                player.invuln = 60
                player.respawn()
        self.over_timer = 0
        self._start_wave()

    # ------------------------------------------------------------ шаг игры
    def step(self, inputs):
        """Один кадр игры. inputs — список нажатий для каждого игрока."""
        if self.game_over or self.intermission:
            return
        if self.freeze:
            self.freeze -= 1
            return
        if self.slow:
            self.slow -= 1
            if self.slow % 3:
                return
        self.wave_timer += 1
        if self.banner_timer:
            self.banner_timer -= 1

        self._update_world_hazards()
        self._update_waves()

        for player, inp in zip(self.players, inputs):
            if player.alive:
                self.bullets.extend(player.update(inp, self))

        self._update_aliens()
        self._update_beams()
        self._update_meteors()
        self._update_debris()
        self._update_coins()
        self._update_bullets()
        self._update_enemy_bullets()
        self._check_rams()
        self._check_wave()

        if not any(p.alive for p in self.players):
            self.over_timer += 1
            if self.over_timer >= GAME_OVER_DELAY:
                self.game_over = True

    def _update_world_hazards(self):
        """Уникальные события и механики миров (НЛО, метеоритный дождь, гравитация)."""
        hazard = self.world.get("hazard")
        # Золотой конвой
        if self.aliens and not self.clear_timer:
            self.ufo_timer -= 1
            if self.ufo_timer <= 0:
                if not any(a.kind == "ufo" for a in self.aliens):
                    self._spawn_ufo()
                self.ufo_timer = random.randint(900, 1500) if hazard == "reinforcements" \
                    else random.randint(1500, 2300)

        # Метеоритный дождь (Пояс астероидов и изредка высокие уровни)
        if self.storm_timer > 0:
            self.storm_timer -= 1
            if self.storm_timer % 14 == 0 and len(self.meteors) < 12:
                self.meteors.append(Meteor.from_top(
                    self.diff["hp"] * (1 + 0.04 * (self.level - 1)),
                    self.diff["speed"] * 1.35))
        elif hazard == "meteor_storm" and self.wave_timer > 300 and self.wave_timer % 960 == 0:
            self.storm_timer = 180
            self._show_banner("МЕТЕОРИТНЫЙ ДОЖДЬ!", 120)

        # Гравитационный импульс в «Горизонте событий»
        if self.gravity_timer > 0:
            self.gravity_timer -= 1
        elif hazard == "gravity" and self.wave_timer > 240 and self.wave_timer % 480 == 0:
            self.gravity_timer = 130
            self.gravity_pos = (SCREEN_WIDTH / 2.0, 280.0)
            self.gravity_force = 1.35

    def _update_aliens(self):
        formation = [a for a in self.aliens if a.state == "formation"]
        speed = min(0.85 + 0.05 * (self.level - 1), 3.3) * self.diff["speed"]
        for alien in formation:
            alien.x += speed * self.fleet_direction * alien.speed_factor
        # Флот достиг края — спускается и разворачивается
        if any(a.x + a.rect.width / 2 >= SCREEN_WIDTH - 8 and self.fleet_direction > 0
               or a.x - a.rect.width / 2 <= 8 and self.fleet_direction < 0
               for a in formation):
            self.fleet_direction *= -1
            for alien in formation:
                alien.y += FLEET_DROP

        for alien in list(self.aliens):
            alien.update(self)
            # Пришелец из строя добрался до низа — урон всем игрокам
            if alien.state == "formation" and alien.rect.bottom >= SCREEN_HEIGHT:
                alien.dead = True
                self._explosion(alien)
                for player in self.players:
                    self._hurt_player(player, 25, ignore_grace=True)
        self.aliens = [a for a in self.aliens if not a.dead]

    def _update_beams(self):
        """Обновление лазерных лучей боссов (телеграфия -> выстрел -> урон)."""
        bosses = {a.id: a for a in self.aliens if a.is_boss and not a.dead}
        active = []
        for bm in self.beams:
            boss = bosses.get(bm["boss_id"])
            if boss is None:
                continue
            # Первую часть телеграфии луч следует за боссом, затем фиксируется (шанс увернуться)
            if bm["warn"] > 18:
                bm["x"] = boss.x + bm["x_off"]
                bm["y"] = boss.rect.bottom - 8
            if bm["warn"] > 0:
                bm["warn"] -= 1
                if bm["warn"] == 0:
                    self.events.append(["bf", round(bm["x"]), round(bm["y"])])
                active.append(bm)
                continue
            bm["fire"] -= 1
            if bm["fire"] >= 0:
                half_w = bm["width"] / 2
                beam_rect = pygame.Rect(bm["x"] - half_w, bm["y"], bm["width"],
                                        SCREEN_HEIGHT - bm["y"])
                for player in self.players:
                    if player.alive and player.invuln <= 0 and player.hitbox.colliderect(beam_rect):
                        self._hurt_player(player, bm["dmg"])
                if bm["fire"] > 0:
                    active.append(bm)
        self.beams = active

    def _update_meteors(self):
        hp_scale = self.diff["hp"] * (1 + 0.05 * (self.level - 1))
        # Новые метеориты: сверху сразу, сбоку — через предупреждение «!»
        if random.random() < self.world["meteors"] / 600 and len(self.meteors) + len(self.meteor_warnings) < 8:
            if random.random() < 0.65:
                self.meteors.append(Meteor.from_top(hp_scale, self.diff["speed"]))
            else:
                side = 0 if random.random() < 0.5 else 1
                y = random.uniform(75, SCREEN_HEIGHT * 0.50)
                big = 1 if random.random() < 0.6 else 0
                self.meteor_warnings.append([side, y, 45, 45, big, hp_scale, self.diff["speed"]])

        # Обработка предупреждений боковых метеоритов
        next_warnings = []
        for w in self.meteor_warnings:
            w[2] -= 1
            if w[2] <= 0:
                self.meteors.append(Meteor.from_side(w[0], w[1], w[4], w[5], w[6]))
            else:
                next_warnings.append(w)
        self.meteor_warnings = next_warnings

        rects = [a.rect for a in self.aliens]
        for meteor in self.meteors:
            meteor.update()
            # Метеорит сносит пришельцев (монеты за это никому не достаются)
            for i in meteor.rect.collidelistall(rects):
                alien = self.aliens[i]
                if alien.dead or alien.id in meteor.hit_ids or not meteor.collides(alien.rect):
                    continue
                meteor.hit_ids.add(alien.id)
                damage = alien.max_hp * 0.08 if alien.is_boss else alien.max_hp
                self._damage_alien(alien, damage, None)
                meteor.hp -= 2 + 2 * meteor.big
                if meteor.hp <= 0:
                    self._break_meteor(meteor, None)
                    break
        self.aliens = [a for a in self.aliens if not a.dead]
        self.meteors = [m for m in self.meteors if not m.dead and not m.off_screen()]

    def _update_debris(self):
        """Обломки дрейфуют, контейнеры падают и подбираются кораблями."""
        rate = WRECKS_PER_10S * (2.0 if self.world.get("hazard") == "wreckage" else 1.0)
        if random.random() < rate / 600 and len(self.wrecks) < 4:
            self.wrecks.append(Wreck(random.choice(list(WRECKS)),
                                     self.diff["hp"] * (1 + 0.05 * (self.level - 1))))
        for wreck in self.wrecks:
            wreck.update()
        for pickup in self.pickups:
            pickup.update(self.players)
            for player in self.players:
                if player.alive and player.rect.colliderect(pickup.rect):
                    pickup.dead = True
                    self._open_pickup(player, pickup)
                    break
        self.wrecks = [w for w in self.wrecks if not w.dead and not w.off_screen()]
        self.pickups = [p for p in self.pickups if not p.dead and not p.off_screen()]

    def _update_coins(self):
        """Физические монеты летят магнитом к игрокам."""
        for coin in self.coin_drops:
            coin.update(self.players)
            for player in self.players:
                if player.alive and (player.rect.inflate(16, 16).colliderect(coin.rect) or (
                        player.pet and math.hypot(coin.x - player.pet_x, coin.y - player.pet_y) < 85)):
                    coin.dead = True
                    player.coins += coin.amount
                    player.add_ult(0.8)
                    self.events.append(["cn", player.index])
                    break
        self.coin_drops = [c for c in self.coin_drops if not c.dead and not c.off_screen()]

    def _damage_wreck(self, wreck, damage):
        wreck.hp -= damage
        wreck.flash = 4
        if wreck.hp <= 0:
            self._break_wreck(wreck)

    def _break_wreck(self, wreck):
        if wreck.dead:
            return
        wreck.dead = True
        self.events.append(["x", wreck.rect.centerx, wreck.rect.centery, 170, 170, 180, 1])
        # 70% — зеленый гарантированный бонус, 30% — фиолетовый контейнер риска
        self.pickups.append(Pickup(wreck.x, wreck.y, risky=random.random() < 0.30))

    def _open_pickup(self, player, pickup):
        """Зеленый контейнер — всегда полезный бонус; фиолетовый — джекпот или проклятие."""
        if pickup.risky:
            if random.random() < 0.42:
                # Джекпот: тройные монеты + щит + форсаж!
                amount = max(5, round(random.randint(35, 65) * self.diff["coins"]))
                player.coins += amount
                player.effects["jackpot"] = PICKUPS["jackpot"]["duration"]
                player.effects["shield"] = max(player.effects.get("shield", 0), 240)
                text = f"ДЖЕКПОТ! +{amount} монет"
                self.events.append(["pk", round(pickup.x), round(pickup.y), text, 1, player.index])
                return
            pool = [k for k, v in PICKUPS.items() if not v["good"] and v["weight"] > 0]
        else:
            pool = [k for k, v in PICKUPS.items() if v["good"] and v["weight"] > 0]

        effect = random.choices(pool, [PICKUPS[n]["weight"] for n in pool])[0]
        info = PICKUPS[effect]
        text = info["name"]
        if effect == "coins":
            amount = max(2, round(random.randint(12, 32) * self.diff["coins"]))
            player.coins += amount
            text = f"+{amount} монет"
        elif effect == "repair":
            player.hp = min(player.max_hp, player.hp + 0.4 * player.max_hp)
        elif effect == "life":
            player.lives += 1
        elif effect == "trap":
            player.effects.pop("shield", None)
            self._hurt_player(player, 28 * self.diff["damage"], ignore_grace=True)
        elif effect == "weapon":
            weapon = random.choice([w for w in WEAPON_ORDER if w != player.weapon])
            player.grant_weapon(weapon, info["duration"])
            text = f"Трофей: {WEAPONS[weapon]['name']}"
        else:
            player.effects[effect] = info["duration"]
        self.events.append(["pk", round(pickup.x), round(pickup.y), text, int(info["good"]),
                            player.index])

    # ------------------------------------------------------------ рывок и ульты
    def on_player_dash(self, player):
        """Событие рывка: звук, след, плюс ударная волна с перком «Взрывной рывок»."""
        self.events.append(["ds", round(player.x), round(player.y), player.ship, player.index])
        if player.perk("dash_nova"):
            radius = 140
            self.events.append(["s", round(player.x), round(player.y), radius])
            # Сжигает вражеские пули вокруг
            self.enemy_bullets = [
                b for b in self.enemy_bullets
                if math.hypot(b.x - player.x, b.y - player.y) > radius
            ]
            # Наносит урон врагам рядом
            dmg = 4.0 * player.damage_mult
            for alien in list(self.aliens):
                if not alien.dead and math.hypot(alien.x - player.x, alien.y - player.y) <= radius:
                    self._damage_alien(alien, dmg, player.index)

    def trigger_ult(self, player):
        """Уникальная суперспособность каждого корабля."""
        ship = player.ship
        ult_name = SHIPS[ship]["ult_name"]
        self.events.append(["ul", round(player.x), round(player.y), ship, player.index, ult_name])

        if ship == "wanderer":
            # ЭМИ-волна: уничтожает все вражеские пули и ранит всех врагов
            self.enemy_bullets.clear()
            self.events.append(["s", round(player.x), round(player.y), 420])
            dmg = 7.0 * player.damage_mult
            for alien in list(self.aliens):
                if not alien.dead:
                    self._damage_alien(alien, dmg, player.index)
        elif ship == "interceptor":
            # Гиперфорсаж
            player.effects["overdrive"] = 300
            player.effects["shield"] = max(player.effects.get("shield", 0), 90)
        elif ship == "assault":
            # Огненный шквал: веер из 18 пробивающих снарядов
            for i in range(18):
                ang = -55 + i * (110 / 17)
                self.bullets.append(Bullet(player.index, "plasma", player.ammo,
                                           player.x, player.rect.top, ang,
                                           player.damage_mult * 1.4, pierce_bonus=2))
        elif ship == "fortress":
            # Эгида: 6 сек отражающего щита + ремонт 30%
            player.effects["reflect"] = 360
            player.hp = min(player.max_hp, player.hp + player.max_hp * 0.30)
        elif ship == "phantom":
            # Рой из 12 самонаводящихся ракет
            for i in range(12):
                ang = -66 + i * 12
                self.bullets.append(Bullet(player.index, "rockets", player.ammo,
                                           player.x, player.rect.top, ang,
                                           player.damage_mult * 1.6, speed_mult=1.15))

    # ------------------------------------------------------------ снаряды и урон
    def _update_bullets(self):
        targets = self.aliens + self.meteors + self.wrecks
        rects = [t.rect for t in targets]
        remaining = []
        for bullet in self.bullets:
            bullet.update(self.aliens)
            if bullet.off_screen():
                continue
            consumed = False
            for i in bullet.rect.collidelistall(rects):
                target = targets[i]
                if target.dead or target.id in bullet.hit_ids:
                    continue
                if isinstance(target, Meteor):
                    self._damage_meteor(target, bullet.damage, bullet.owner)
                elif isinstance(target, Wreck):
                    self._damage_wreck(target, bullet.damage)
                else:
                    if bullet.crit:
                        self.events.append(["cr", round(bullet.x), round(bullet.y)])
                    self._damage_alien(target, bullet.damage, bullet.owner)
                    if bullet.slow:
                        target.slowed = bullet.slow
                    # Перк «Цепная молния»
                    if bullet.owner is not None:
                        stacks = self.players[bullet.owner].perk("chain_lightning")
                        if stacks and random.random() < 0.25 + 0.15 * stacks:
                            self._chain_lightning(target, bullet.damage * (0.45 + 0.15 * stacks),
                                                  bullet.owner, jumps=2)
                if bullet.splash:
                    self._splash(bullet, target)
                if bullet.pierce > 0:
                    bullet.pierce -= 1
                    bullet.hit_ids.add(target.id)
                else:
                    consumed = True
                    break
            if not consumed:
                remaining.append(bullet)
        self.bullets = remaining
        self.aliens = [a for a in self.aliens if not a.dead]
        self.meteors = [m for m in self.meteors if not m.dead]
        self.wrecks = [w for w in self.wrecks if not w.dead]

    def _chain_lightning(self, source, damage, owner, jumps=2):
        """Бьет молнией по ближайшим врагам от цели попадания."""
        hit = {source.id}
        cur = source
        for _ in range(jumps):
            candidates = [a for a in self.aliens if not a.dead and a.id not in hit
                          and math.hypot(a.x - cur.x, a.y - cur.y) <= 185]
            if not candidates:
                break
            nxt = min(candidates, key=lambda a: (a.x - cur.x) ** 2 + (a.y - cur.y) ** 2)
            hit.add(nxt.id)
            self.events.append(["ln", round(cur.x), round(cur.y), round(nxt.x), round(nxt.y)])
            self._damage_alien(nxt, damage, owner)
            cur = nxt

    def _splash(self, bullet, direct_hit):
        self.events.append(["s", round(bullet.x), round(bullet.y), bullet.splash])
        for alien in self.aliens:
            if alien is direct_hit or alien.dead:
                continue
            if math.hypot(alien.x - bullet.x, alien.y - bullet.y) <= bullet.splash:
                self._damage_alien(alien, bullet.damage * 0.6, bullet.owner)
                if bullet.slow:
                    alien.slowed = bullet.slow

    def _spawn_coin_drops(self, x, y, total_coins, owner):
        """Разбивает награду на 1–5 физических сверкающих монет."""
        if total_coins <= 0:
            return
        n_drops = min(5, max(1, (total_coins + 3) // 4))
        per = total_coins // n_drops
        rem = total_coins % n_drops
        for i in range(n_drops):
            amt = per + (1 if i < rem else 0)
            if amt > 0:
                self.coin_drops.append(CoinDrop(x, y, amt, owner))

    def _reward(self, owner, target):
        if owner is None:
            return
        player = self.players[owner]
        mult = player.combo_mult
        magnet_bonus = 1.0 + 0.2 * player.perk("magnet")
        # Комбо дает полный бонус к очкам и мягкий бонус к монетам (до x1.8)
        coin_mult = (1.0 + 0.2 * (mult - 1)) * magnet_bonus
        coins = max(1, round(target.coins * coin_mult))
        player.score += target.points * mult
        self._spawn_coin_drops(target.rect.centerx, target.rect.centery, coins, owner)
        self.events.append(["c", target.rect.centerx, target.rect.centery, coins, owner])

    def _damage_alien(self, alien, damage, owner):
        """owner — индекс игрока, None — пришелец разбит метеоритом."""
        if alien.dead:
            return
        alien.flash = 4
        if sum(e[0] == "ht" for e in self.events) < 6:
            self.events.append(["ht", alien.rect.centerx, alien.rect.bottom - 6,
                                int(alien.shield > 0)])
        if alien.shield > 0:
            alien.shield -= damage
            return
        alien.hp -= damage
        if alien.is_boss and owner is not None:
            self.players[owner].add_ult(0.35)
        if alien.hp > 0:
            return
        alien.dead = True
        self._explosion(alien)
        if owner is not None:
            player = self.players[owner]
            player.kills += 1
            self.events.append(["k", owner, alien.kind])
            player.register_kill(self, 5 if alien.is_boss else 1)
        self._reward(owner, alien)
        if alien.is_boss:
            self.freeze, self.slow = 10, 90
            self.events.append(["bd", owner if owner is not None else -1])
        elif alien.elite or alien.rect.width >= 55:
            self.freeze = max(self.freeze, 3)
        if alien.elite:
            self.events.append(["el", owner if owner is not None else -1])
            self.pickups.append(Pickup(alien.x, alien.y, risky=False))
        if alien.elite == "bomb":
            self.events.append(["s", alien.rect.centerx, alien.rect.centery, 110])
            for other in list(self.aliens):
                if not other.dead and math.hypot(other.x - alien.x, other.y - alien.y) <= 110:
                    self._damage_alien(other, 6 * self._hp_scale(), owner)
            for i in range(6):
                self._shoot(alien.x, alien.y, i * math.pi / 3 + 0.5, 3.2, 10 * self._power(), "o")
        if alien.kind == "splitter":
            self.spawn_divers(alien, "mini", 2)
        elif alien.kind == "ufo":
            # Золотой конвой гарантированно роняет зеленый контейнер с бонусом
            self.pickups.append(Pickup(alien.x, alien.y, risky=False))

    def _damage_meteor(self, meteor, damage, owner):
        meteor.hp -= damage
        meteor.flash = 4
        if meteor.hp <= 0:
            self._break_meteor(meteor, owner)

    def _break_meteor(self, meteor, owner):
        if meteor.dead:
            return
        meteor.dead = True
        self.events.append(["x", meteor.rect.centerx, meteor.rect.centery,
                            180, 130, 95, 2 if meteor.big else 1])
        if owner is not None:
            coins = max(1, round(meteor.coins * self.diff["coins"]))
            player = self.players[owner]
            player.score += meteor.points * player.combo_mult
            self._spawn_coin_drops(meteor.rect.centerx, meteor.rect.centery, coins, owner)
            self.events.append(["c", meteor.rect.centerx, meteor.rect.centery, coins, owner])
        if meteor.big:
            self.meteors.extend(meteor.fragments())

    def _explosion(self, alien):
        size = 3 if alien.is_boss else (2 if alien.rect.width >= 55 or alien.kind == "ufo" else 1)
        if alien.is_boss:
            color = (255, 110, 50)
        elif alien.kind == "ufo":
            color = (255, 225, 70)
        else:
            color = ALIEN_COLORS.get(alien.kind, (255, 200, 90))
        self.events.append(["x", alien.rect.centerx, alien.rect.centery, *color, size])

    def _update_enemy_bullets(self):
        remaining = []
        for bullet in self.enemy_bullets:
            bullet.update()
            if bullet.off_screen():
                continue
            hit = False
            escort = self._escort_rect()
            if escort and escort.colliderect(bullet.rect):
                self._hurt_escort(bullet.damage)
                continue
            for player in self.players:
                if not player.alive:
                    continue
                if (player.pet >= 3 and not player.pet_block
                        and player.hitbox.inflate(60, 60).colliderect(bullet.rect)):
                    player.pet_block = 8 * FPS
                    self.events.append(["s", round(bullet.x), round(bullet.y), 30])
                    hit = True
                    break
                # Отражающий щит «Эгида» (ульта Крепости) отбивает пули обратно во врагов!
                if "reflect" in player.effects and player.rect.inflate(18, 18).colliderect(bullet.rect):
                    ang = math.degrees(math.atan2(-bullet.vx, bullet.vy))
                    self.bullets.append(Bullet(player.index, "laser", "standard",
                                               bullet.x, bullet.y, ang,
                                               max(2.0, player.damage_mult * 1.5)))
                    self.events.append(["s", round(bullet.x), round(bullet.y), 24])
                    hit = True
                    break
                if player.invuln <= 0 and player.hitbox.colliderect(bullet.rect):
                    self._hurt_player(player, bullet.damage, ignore_grace=True)
                    hit = True
                    break
            if not hit:
                self._check_graze(bullet)
                remaining.append(bullet)
        self.enemy_bullets = remaining

    def _check_graze(self, bullet):
        """Пуля прошла впритирку и улетела — заряд ульты и очки."""
        near = getattr(bullet, "near", None)
        if near is None:
            for p in self.players:
                if p.alive and p.invuln <= 0 and p.hitbox.inflate(40, 40).colliderect(bullet.rect):
                    bullet.near = p.index
                    return
        elif near >= 0:
            p = self.players[near]
            if p.alive and not p.hitbox.inflate(40, 40).colliderect(bullet.rect):
                bullet.near = -1
                p.add_ult(2.0)
                p.score += 10
                self.events.append(["gz", round(bullet.x), round(bullet.y), near])

    def _check_rams(self):
        """Столкновения пришельцев и метеоритов с кораблями."""
        escort = self._escort_rect()
        if escort:
            for alien in self.aliens:
                if alien.state in ("dive", "swoop") and not alien.dead and escort.colliderect(alien.rect):
                    alien.dead = True
                    self._explosion(alien)
                    self._hurt_escort(alien.ram_damage * self.diff["damage"])
            for meteor in self.meteors:
                if not meteor.dead and meteor.collides(escort):
                    self._hurt_escort(meteor.damage * self.diff["damage"])
                    meteor.big = 0
                    self._break_meteor(meteor, None)
        for player in self.players:
            if not player.alive or player.invuln > 0:
                continue
            hitbox = player.hitbox
            for alien in self.aliens:
                if alien.dead or not hitbox.colliderect(alien.rect):
                    continue
                self._hurt_player(player, alien.ram_damage * self.diff["damage"])
                if not alien.is_boss:
                    alien.dead = True
                    self._explosion(alien)
            for meteor in self.meteors:
                if not meteor.dead and meteor.collides(hitbox):
                    self._hurt_player(player, meteor.damage * self.diff["damage"],
                                      ignore_grace=True)
                    meteor.big = 0   # осколков от тарана не будет
                    self._break_meteor(meteor, None)
            for wreck in self.wrecks:
                if not wreck.dead and hitbox.colliderect(wreck.rect):
                    self._hurt_player(player, wreck.damage * self.diff["damage"])
                    self._break_wreck(wreck)
        self.aliens = [a for a in self.aliens if not a.dead]
        self.meteors = [m for m in self.meteors if not m.dead]
        self.wrecks = [w for w in self.wrecks if not w.dead]

    def _check_wave(self):
        # Не считаем улетающего НЛО обязательным, если все остальные враги убиты?
        # Нет, если остался только НЛО, пусть игрок добьёт или дождётся ухода — это пара секунд.
        if self.game_over:
            return
        if self.clear_timer == 0:
            obj = self.objective or {}
            kind = obj.get("kind")
            if kind in ("survive", "asteroids"):
                done = obj["left"] <= 0
            elif kind == "carrier":
                done = not any(a.id == obj["boss_id"] for a in self.aliens)
            else:
                done = not self.aliens and not self.squads_left
            if not done:
                return
            for alien in self.aliens:
                self._explosion(alien)
            self.aliens.clear()
            self.meteors.clear()
            self.rush = False
            self.clear_timer = WAVE_CLEAR_DELAY
            bonus = max(1, round((5 + 2 * self.level) * self.diff["coins"] * self._world_coin_mult()
                              * self.coin_rate))
            saved = kind == "escort" and obj["hp"] > 0
            if saved:
                self.events.append(["es"])
            self.ranks = []
            for player in self.players:
                if not player.wave_deaths and player.wave_damage <= 0:
                    rank = "S"
                elif not player.wave_deaths and player.wave_damage <= 0.35 * player.max_hp:
                    rank = "A"
                else:
                    rank = "B"
                self.ranks.append(rank if player.alive else "-")
                if player.alive:
                    amount = round(bonus * (1 + RANK_BONUS[rank] + (1.0 if saved else 0)))
                    player.coins += amount
                    self.events.append(["c", player.rect.centerx, player.rect.top,
                                        amount, player.index])
            self.enemy_bullets.clear()
            self.beams.clear()
            self.meteor_warnings.clear()
            self.events.append(["wc"])
            self._show_banner(f"Уровень {self.level} пройден!", WAVE_CLEAR_DELAY)
            return
        self.clear_timer -= 1
        if self.clear_timer == 0:
            # Дособираем оставшиеся на экране монеты, чтобы ничего не пропало
            for coin in self.coin_drops:
                owner = coin.owner if coin.owner is not None else 0
                if owner < len(self.players):
                    self.players[owner].coins += coin.amount
            self.coin_drops.clear()
            # Перерыв: экран очищается, можно выбрать перк и заглянуть в магазин
            self.intermission = True
            self.bullets.clear()
            self.meteors.clear()
            self.wrecks.clear()
            self.pickups.clear()
            self.banner_timer = 0
            if self.level % 3 == 0 or self.is_boss_level:
                self._roll_perks()

    # ------------------------------------------------------------ игроки
    def nearest_player(self, x, y):
        alive = [p for p in self.players if p.alive]
        return min(alive, default=None, key=lambda p: (p.x - x) ** 2 + (p.y - y) ** 2)

    def _hurt_player(self, player, amount, ignore_grace=False):
        if not player.alive or player.invuln > 0:
            return
        if player.grace > 0 and not ignore_grace:
            return
        if "shield" in player.effects or "reflect" in player.effects:
            return
        damage = amount * (1 - player.armor)
        player.hp -= damage
        player.wave_damage += damage
        player.grace = 15
        player.reset_combo()
        self.events.append(["h", player.index, round(damage)])
        if player.hp > 0:
            return
        player.lives -= 1
        player.wave_deaths += 1
        self.events.append(["X", player.rect.centerx, player.rect.centery,
                            *PLAYER_COLORS[player.index]])
        if player.lives > 0:
            player.hp = player.max_hp
            player.invuln = 150
            player.respawn()
        else:
            player.hp = 0
            player.alive = False

    def disconnect_player(self, index):
        """Игрок покинул сетевую игру: его корабль выбывает."""
        player = self.players[index]
        player.connected = False
        player.alive = False
        player.lives = 0
        player.hp = 0
        self.perk_choices.pop(index, None)

    # ------------------------------------------------------------ огонь пришельцев и боссов
    def _power(self):
        return (1 + DAMAGE_GROWTH * (self.level - 1)) * self.diff["damage"]

    def _shoot(self, x, y, angle, speed, damage, kind):
        self.enemy_bullets.append(EnemyBullet(x, y, speed * math.cos(angle),
                                              speed * math.sin(angle), damage, kind))

    def _aim(self, x, y):
        target = self.nearest_player(x, y)
        escort = self._escort_rect()
        if escort and random.random() < 0.35:
            target = self.objective
            return math.atan2(target["y"] - y, target["x"] - x)
        if target is None:
            return math.pi / 2   # прямо вниз
        return math.atan2(target.y - y, target.x - x)

    def alien_fire(self, alien, target_pos=None):
        """Выстрел обычного пришельца по описанию gun из ALIEN_TYPES."""
        gun = ALIEN_TYPES[alien.kind].get("gun")
        if gun is None or len(self.enemy_bullets) >= 28 + self.level:
            return
        aim, kind, speed, damage = gun
        x, y = alien.rect.centerx, alien.rect.bottom
        if target_pos is not None:
            angle = math.atan2(target_pos[1] - y, target_pos[0] - x)
        elif aim == "aim":
            angle = self._aim(x, y)
        else:
            angle = math.pi / 2
        self._shoot(x, y, angle, speed, damage * self._power(), kind)

    def on_boss_phase(self, boss, phase):
        """Смена фазы босса (60% и 25% HP): ярость, ударная волна и ускорение."""
        name = ALIEN_TYPES[boss.kind]["name"]
        self.events.append(["bp", round(boss.x), round(boss.y), phase, name])
        self.events.append(["s", round(boss.x), round(boss.y), 200])
        label = f"{name}: ФАЗА ЯРОСТИ!" if phase == 2 else f"{name}: КРИТИЧЕСКАЯ ФАЗА!"
        self._show_banner(label, 110)

    def boss_attack(self, boss):
        """Атаки босса по расписанию из BOSS_ATTACKS. Ускоряются с уровнем и фазой."""
        t = boss.timer - 120          # первые 2 секунды босс только влетает
        if t < 0 or len(self.enemy_bullets) > 75:
            return
        if boss.slowed and t % 2:
            return   # замедленный босс атакует реже
        power = self._power()
        phase_speedup = 1.0 - 0.16 * (boss.boss_phase - 1)
        speedup = max(0.45, (1 - 0.005 * (self.level - 1)) * phase_speedup)
        x, y = boss.rect.centerx, boss.rect.bottom - 10
        for attack, period, offset, p in BOSS_ATTACKS[boss.kind]:
            period = max(18, int(period * speedup))
            phase = (t - offset) % period
            if attack == "burst":
                if phase % p["gap"] == 0 and phase // p["gap"] < p["n"]:
                    self._shoot(x, y, self._aim(x, y), p["speed"], p["dmg"] * power, p["kind"])
                continue
            if phase != 0:
                continue
            if attack == "spread":
                aim = self._aim(x, y)
                n = p["n"] + (2 if boss.boss_phase >= 3 else 0)
                for i in range(n):
                    self._shoot(x, y, aim + (i - (n - 1) / 2) * p["step"], p["speed"],
                                p["dmg"] * power, p["kind"])
            elif attack == "ring":
                turn = t * p["spin"]
                n = p["n"] + (2 if boss.boss_phase >= 2 else 0)
                for i in range(n):
                    self._shoot(boss.x, boss.y, turn + i * 2 * math.pi / n, p["speed"],
                                p["dmg"] * power, p["kind"])
            elif attack == "bombs":
                for frac in p["points"]:
                    bx = boss.rect.left + boss.rect.width * frac
                    self._shoot(bx, boss.rect.bottom - 6, math.pi / 2, 2.8, p["dmg"] * power, "k")
            elif attack == "spawn":
                self.spawn_divers(boss, p["kind"], p["n"])
            elif attack == "beam":
                # Один активный луч на босса
                if not any(bm["boss_id"] == boss.id for bm in self.beams):
                    self.beams.append({
                        "boss_id": boss.id,
                        "x_off": 0.0,
                        "x": boss.x,
                        "y": boss.rect.bottom - 8,
                        "warn": p["warn"],
                        "max_warn": p["warn"],
                        "fire": p["dur"],
                        "width": p["width"],
                        "dmg": p["dmg"] * power,
                        "color": p["color"],
                    })
                    self.events.append(["bw", round(boss.x), round(boss.rect.bottom)])
            elif attack == "gravity_pull":
                self.gravity_timer = p["dur"]
                self.gravity_pos = (boss.x, boss.y)
                self.gravity_force = p["force"]

    # ------------------------------------------------------------ состояние
    def snapshot(self):
        """Компактное состояние мира для отрисовки и передачи по сети."""
        events, self.events = self.events, []
        snipers = []
        aliens_snap = []
        for a in self.aliens:
            flags = int(a.flash > 0) | (2 if a.slowed else 0)
            if a.dive_warn > 0:
                flags |= 4
            if a.is_boss and a.boss_phase == 2:
                flags |= 8
            elif a.is_boss and a.boss_phase >= 3:
                flags |= 16
            if a.shield > 0:
                flags |= 32
            if a.elite == "healer":
                flags |= 64
            elif a.elite == "bomb":
                flags |= 128
            if a.elite:
                flags |= 256
            aliens_snap.append([a.kind, a.rect.centerx, a.rect.centery,
                                round(max(a.hp, 0) / a.max_hp, 3), flags])
            if a.aim_timer > 0 and a.aim_target is not None:
                snipers.append([a.rect.centerx, a.rect.bottom,
                                round(a.aim_target[0]), round(a.aim_target[1]),
                                round(a.aim_timer / 32.0, 2)])
        obj, info = self.objective, None
        if obj:
            if obj["kind"] == "escort":
                info = ["escort", round(obj["hp"] / obj["max_hp"], 3), round(obj["x"]), round(obj["y"])]
            elif obj["kind"] == "carrier":
                info = ["carrier", 0, 0, 0]
            else:
                info = [obj["kind"], math.ceil(obj["left"] / FPS), 0, 0]
        return {
            "t": "s",
            "obj": info,
            "rk": self.ranks,
            "lvl": self.level,
            "w": self.world_index,
            "df": self.difficulty,
            "im": int(self.intermission),
            "go": self.game_over,
            "bn": self.banner if self.banner_timer > 0 else "",
            "p": [[p.rect.centerx, p.rect.centery, round(p.hp), p.max_hp, p.lives,
                   int(p.alive), p.invuln, p.score, p.coins, p.current_weapon, p.kills,
                   int(p.connected), p.ship, p.ammo, dict(p.effects), p.guns,
                   round(p.tilt, 1), p.dash_timer, p.dash_cd, p.dash_max_cd,
                   round(p.ult_charge, 1), p.combo, p.combo_timer, p.combo_max_timer,
                   dict(p.perks), [[round(dx), round(dy)] for dx, dy in p.drone_positions()],
                   [round(p.pet_x), round(p.pet_y), p.pet] if p.pet else None, p.look]
                  for p in self.players],
            "a": aliens_snap,
            "m": [[m.big, m.rect.centerx, m.rect.centery, int(m.angle), int(m.flash > 0)]
                  for m in self.meteors],
            "wr": [[w.variant, w.rect.centerx, w.rect.centery, int(w.angle), int(w.flash > 0)]
                   for w in self.wrecks],
            "pu": [[p.rect.centerx, p.rect.centery, int(p.risky)] for p in self.pickups],
            "cd": [[round(c.x), round(c.y), c.amount] for c in self.coin_drops],
            "b": [[b.weapon, round(b.x), round(b.y), round(b.vx, 1), round(b.vy, 1),
                   AMMO_ORDER.index(b.ammo), int(b.crit)]
                  for b in self.bullets],
            "e": [[round(b.x), round(b.y), b.kind] for b in self.enemy_bullets],
            "bm": [[round(bm["x"]), round(bm["y"]), bm["width"],
                    round(bm["warn"] / max(1, bm["max_warn"]), 2),
                    int(bm["warn"] == 0), *bm["color"]]
                   for bm in self.beams],
            "sn": snipers,
            "mw": [[w[0], round(w[1]), round(w[2] / w[3], 2)] for w in self.meteor_warnings],
            "gv": [round(self.gravity_pos[0]), round(self.gravity_pos[1]), 1]
                  if self.gravity_timer > 0 else None,
            "pkc": {str(k): v for k, v in self.perk_choices.items()},
            "ev": events,
        }
