import math
import random

import pygame

from settings import (SCREEN_WIDTH, SCREEN_HEIGHT, ALIEN_TYPES, SHIPS, WEAPONS, AMMO,
                      AMMO_ORDER, METEORS, WRECKS, PICKUPS, WORLDS, DIFFICULTIES,
                      LEVELS_PER_WORLD, FPS, GUN_LAYOUTS, PLAYER_COLORS, PLAYER_NAMES,
                      RUN_PERKS, combo_tier, SHIP_VIS, ALIEN_VIS, PAINTS, TRAILS)
from utils import resource_path, draw_text, draw_coin, silhouette, get_font
from fx import Effects, boss_name

HUD_HEIGHT = 58


def load_image(name, size):
    """Загружает спрайт: у BMP черный фон становится прозрачным, PNG уже прозрачные."""
    image = pygame.image.load(resource_path("images/" + name))
    if name.endswith(".bmp"):
        image = image.convert()
        image.set_colorkey((0, 0, 0))
    image = image.convert_alpha()
    if image.get_size() != tuple(size):
        image = pygame.transform.smoothscale(image, size)
    return image


def _vis(size, k):
    return (round(size[0] * k), round(size[1] * k))


def _shade(image):
    """Объем для крупных спрайтов: светлый верх, темный низ и обводка."""
    w, h = image.get_size()
    grad = pygame.Surface((1, 3), pygame.SRCALPHA)
    for y, v in enumerate((255, 215, 150)):
        grad.set_at((0, y), (v, v, v, 255))
    body = image.copy()
    body.blit(pygame.transform.smoothscale(grad, (w, h)), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    edge = silhouette(image, (10, 12, 26))
    for d in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        out.blit(edge, d)
    out.blit(body, (0, 0))
    return out


def _draw_planet(surface, planet):
    """Процедурная планета / газовый гигант с кольцами / черная дыра на фоне мира."""
    px, py = planet["pos"]
    r = planet["r"]
    col = planet["color"]
    acc = planet["accent"]
    blackhole = planet.get("blackhole", False)

    # Атмосферное гало
    halo_r = int(r * 1.55)
    halo = pygame.Surface((halo_r * 2, halo_r * 2), pygame.SRCALPHA)
    glow_col = acc if blackhole else col
    for i in range(14, 0, -1):
        alpha = int((28 if blackhole else 16) * (1 - i / 14) ** 1.6) + 2
        pygame.draw.circle(halo, glow_col + (alpha,), (halo_r, halo_r), int(halo_r * i / 14))
    surface.blit(halo, (px - halo_r, py - halo_r))

    # Задняя дуга кольца (если есть)
    if planet.get("ring"):
        ring_surf = pygame.Surface((r * 5, r * 2), pygame.SRCALPHA)
        ring_rect = pygame.Rect(r * 0.4, r * 0.55, r * 4.2, r * 0.9)
        pygame.draw.ellipse(ring_surf, acc + (75,), ring_rect, max(4, r // 10))
        pygame.draw.ellipse(ring_surf, (255, 240, 210, 45), ring_rect.inflate(-14, -6), max(2, r // 20))
        ring_rot = pygame.transform.rotate(ring_surf, -16)
        surface.blit(ring_rot, ring_rot.get_rect(center=(px, py)))

    # Тело планеты (или горизонт событий черной дыры)
    body = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
    c = (r + 2, r + 2)
    pygame.draw.circle(body, col + (230 if not blackhole else 255,), c, r)
    if blackhole:
        pygame.draw.circle(body, acc + (210,), c, r, 4)
        pygame.draw.circle(body, (255, 220, 140, 180), c, r - 3, 2)
    else:
        # Мягкие полосы атмосферы и тень с правой стороны
        stripes = pygame.Surface(body.get_size(), pygame.SRCALPHA)
        for band in (-0.45, -0.1, 0.25, 0.52):
            by = int(c[1] + band * r)
            bw = int(math.sqrt(max(0, 1 - band * band)) * r * 1.9)
            if bw > 8:
                pygame.draw.ellipse(stripes, acc + (45,), (c[0] - bw // 2, by - 6, bw, 12))
        clip = pygame.Surface(body.get_size(), pygame.SRCALPHA)
        pygame.draw.circle(clip, (255, 255, 255, 255), c, r)
        stripes.blit(clip, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        body.blit(stripes, (0, 0))
        # Тень полусферы
        shadow = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(shadow, (0, 0, 10, 125), (c[0] + int(r * 0.45), c[1] + int(r * 0.2)), r)
        # Обрезаем тень по кругу планеты
        mask = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), c, r)
        shadow.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        body.blit(shadow, (0, 0))
    surface.blit(body, (px - r - 2, py - r - 2))


def make_nebula(world):
    """Богатый фон мира: глубокие туманности, звездная пыль и уникальная планета."""
    rng = random.Random(world["name"])
    small = pygame.Surface((220, 124), pygame.SRCALPHA)
    small.fill(world["bg"] + (255,))
    for _ in range(22):
        color = rng.choice(world["nebula"])
        r = rng.randint(14, 48)
        blob = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        for i in range(r, 0, -2):
            pygame.draw.circle(blob, color + (int(13 * (1 - i / r)) + 2,), (r, r), i)
        small.blit(blob, (rng.randint(-r, 220 - r), rng.randint(-r, 124 - r)))
    bg = pygame.transform.smoothscale(small, (SCREEN_WIDTH, SCREEN_HEIGHT)).convert()
    if world.get("planet"):
        layer = pygame.Surface(bg.get_size(), pygame.SRCALPHA)
        _draw_planet(layer, world["planet"])
        layer.set_alpha(150)      # планета не должна спорить с врагами и пулями
        bg.blit(layer, (0, 0))
    # Тонкая фоновая звездная пыль
    for _ in range(90):
        sx = rng.randint(0, SCREEN_WIDTH - 1)
        sy = rng.randint(0, SCREEN_HEIGHT - 1)
        br = rng.randint(30, 75)
        bg.set_at((sx, sy), (br, br, min(255, br + 25)))
    return bg


def make_drift_layer(world):
    """Мягкий дрейфующий слой тумана (RGB-затухание для честного BLEND_ADD)."""
    rng = random.Random(world["name"] + "_drift")
    small = pygame.Surface((200, 112))
    small.fill((0, 0, 0))
    for _ in range(9):
        color = rng.choice(world["nebula"])
        r = rng.randint(18, 42)
        cx = rng.randint(0, 200)
        cy = rng.randint(0, 112)
        blob = pygame.Surface((2 * r, 2 * r))
        blob.fill((0, 0, 0))
        for i in range(r, 0, -2):
            k = ((1.0 - i / r) ** 2.2) * 0.22
            c = (int(color[0] * k), int(color[1] * k), int(color[2] * k))
            pygame.draw.circle(blob, c, (r, r), i)
        for dy in (-112, 0, 112):
            small.blit(blob, (cx - r, cy - r + dy), special_flags=pygame.BLEND_ADD)
    return pygame.transform.smoothscale(small, (SCREEN_WIDTH, SCREEN_HEIGHT)).convert()


class Renderer:
    """Рисует игровой мир по снимку состояния (GameWorld.snapshot()).

    Снимок одинаков для одиночной игры, хоста и клиента, поэтому
    все видят одну и ту же картинку и слышат одинаковые звуки.
    """

    def __init__(self, sound=None):
        self.sound = sound
        self.ship_images = {sid: load_image(info["image"], _vis(info["size"], SHIP_VIS))
                            for sid, info in SHIPS.items()}
        self.life_icons = {sid: pygame.transform.smoothscale(img, (14, 18))
                           for sid, img in self.ship_images.items()}
        self._outlines = {}
        self._armed_ships = {}
        self._painted = {}
        self._tilted_ships = {}
        self._glows = {}

        # Стволы на корабле, картинки оружия и снарядов для магазина
        self.mounts = {w: load_image(f"mount_{w}.png", (round(10 * SHIP_VIS) + 1, round(20 * SHIP_VIS))) for w in WEAPONS}
        self.weapon_icons = {w: load_image(f"weapon_{w}.png", (128, 72)) for w in WEAPONS}
        self.ammo_icons = {a: load_image(f"ammo_{a}.png", (66, 66)) for a in AMMO}

        self.alien_images = {}
        self.alien_flash = {}
        self.alien_ice = {}
        self.alien_rage = {}
        self.alien_rim = {}
        self.fx = Effects()
        self._toasts = []
        for kind, info in ALIEN_TYPES.items():
            if info.get("boss") or kind == "carrier":
                image = _shade(load_image(info["image"], info["size"]))
            else:
                image = load_image(info["image"], _vis(info["size"], ALIEN_VIS))
            self.alien_images[kind] = image
            self.alien_flash[kind] = silhouette(image)
            rim = silhouette(image, (235, 240, 255))
            rim.set_alpha(110)
            self.alien_rim[kind] = rim
            ice = silhouette(image, (120, 210, 255))
            ice.set_alpha(135)
            self.alien_ice[kind] = ice
            if info.get("boss"):
                rage = silhouette(image, (255, 50, 40))
                rage.set_alpha(95)
                self.alien_rage[kind] = rage

        # Повернутые кадры метеоритов и обломков + их точные силуэты вспышек (фикс бага!)
        self.meteor_frames = {}
        self.meteor_flash = {}
        for big, info in METEORS.items():
            base = load_image(info["image"], (info["size"], info["size"]))
            frames = [pygame.transform.rotate(base, a) for a in range(0, 360, 10)]
            self.meteor_frames[big] = frames
            self.meteor_flash[big] = [silhouette(f) for f in frames]

        self.wreck_frames = {}
        self.wreck_flash = {}
        for variant, info in WRECKS.items():
            base = load_image(info["image"], info["size"])
            frames = [pygame.transform.rotate(base, a) for a in range(0, 360, 10)]
            self.wreck_frames[variant] = frames
            self.wreck_flash[variant] = [silhouette(f) for f in frames]

        # Два типа контейнеров: зеленый (бонус) и фиолетовый (риск)
        self.crate_good = load_image("crate_good.png", (32, 32))
        draw_text(self.crate_good, "+", 22, (20, 65, 30), (16, 15), "center", True)
        self.crate_risk = load_image("crate_risk.png", (32, 32))
        draw_text(self.crate_risk, "?", 20, (55, 10, 70), (16, 16), "center", True)

        self.backgrounds = [make_nebula(world) for world in WORLDS]
        self.drift_layers = [make_drift_layer(world) for world in WORLDS]

        self.particles = []     # [x, y, vx, vy, life, max_life, color, size]
        self.floaters = []      # [x, y, text, color, life, size]
        self.rings = []         # [x, y, radius, life, max_life, color]
        self.lightnings = []    # [pts, life, max_life]
        self.afterimages = []   # [image, x, y, life, max_life]
        self.muzzles = []       # [x, y, color, life]
        self.damage_flash = 0
        self.shake = 0.0
        self.frame = 0

    def _glow(self, color, radius):
        """Кэшированное мягкое свечение для BLEND_ADD."""
        key = (color, radius)
        surf = self._glows.get(key)
        if surf is None:
            r = max(4, int(radius))
            surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            for i in range(6, 0, -1):
                k = i / 6.0
                c = (int(color[0] * (1 - k * 0.7)),
                     int(color[1] * (1 - k * 0.7)),
                     int(color[2] * (1 - k * 0.7)))
                pygame.draw.circle(surf, c, (r, r), max(1, int(r * k)))
            self._glows[key] = surf
        return surf

    def draw_background(self, screen, world_index=0):
        idx = world_index % len(self.backgrounds)
        screen.blit(self.backgrounds[idx], (0, 0))
        # Медленный параллакс-дрейф туманности
        drift = self.drift_layers[idx]
        dy = (self.frame // 3) % SCREEN_HEIGHT
        screen.blit(drift, (0, dy - SCREEN_HEIGHT), special_flags=pygame.BLEND_ADD)
        screen.blit(drift, (0, dy), special_flags=pygame.BLEND_ADD)

    def painted(self, image, paint):
        """Перекрашивает корабль, сохраняя тени и блики."""
        color = PAINTS.get(paint, PAINTS["stock"])[1]
        if color is None:
            return image
        key = (id(image), paint)
        out = self._painted.get(key)
        if out is None:
            gray = pygame.transform.grayscale(image)
            gray.fill((45, 45, 45), special_flags=pygame.BLEND_RGB_ADD)
            gray.fill(color, special_flags=pygame.BLEND_RGB_MULT)
            out = self._painted[key] = gray
        return out

    def trail_color(self, trail, step):
        color = TRAILS.get(trail, TRAILS["none"])[1]
        if color == "rainbow":
            hue = pygame.Color(0)
            hue.hsva = ((step * 23) % 360, 90, 100, 100)
            return (hue.r, hue.g, hue.b)
        return color

    def draw_pet(self, screen, x, y, level):
        gl = self._glow((60, 200, 150), 18)
        screen.blit(gl, gl.get_rect(center=(x, y)), special_flags=pygame.BLEND_ADD)
        wing = int(3 * math.sin(self.frame * 0.4))
        for side in (-1, 1):
            pygame.draw.polygon(screen, (90, 200, 170), [(x + side * 8, y - 2), (x + side * (17 + level), y - 9 + wing),
                                                         (x + side * 14, y + 5)])
        pygame.draw.circle(screen, (12, 40, 40), (x, y), 11)
        pygame.draw.circle(screen, (185, 245, 225), (x, y), 10)
        for side in (-4, 4):
            pygame.draw.circle(screen, (20, 60, 90), (x + side, y - 1), 3)
            pygame.draw.circle(screen, (255, 255, 255), (x + side + 1, y - 2), 1)
        pygame.draw.arc(screen, (20, 60, 90), (x - 4, y, 8, 6), math.pi, 2 * math.pi, 1)
        if level >= 5:       # корона на последнем уровне
            pygame.draw.polygon(screen, (255, 215, 60), [(x - 6, y - 9), (x - 6, y - 17), (x - 2, y - 13),
                                                         (x, y - 18), (x + 2, y - 13), (x + 6, y - 17), (x + 6, y - 9)])

    def armed_ship(self, ship, weapon, guns):
        """Корабль с установленным оружием: по стволу на каждую пушку."""
        key = (ship, weapon, guns)
        if key not in self._armed_ships:
            base = self.ship_images[ship]
            w, h = base.get_size()
            pad = 8
            surface = pygame.Surface((w + 2 * pad, h + pad), pygame.SRCALPHA)
            surface.blit(base, (pad, pad))
            for offset, angle in GUN_LAYOUTS[guns]:
                x = pad + w / 2 + max(-(w / 2 - 2), min(w / 2 - 2, offset * SHIP_VIS))
                mount = pygame.transform.rotate(self.mounts[weapon], -angle)
                surface.blit(mount, mount.get_rect(center=(x, pad + h * 0.24)))
            self._armed_ships[key] = surface
        return self._armed_ships[key]

    def tilted_ship(self, ship, weapon, guns, tilt_deg):
        """Кэшированный повернутый (с креном) спрайт корабля (шаг 2°)."""
        step = int(round(tilt_deg / 2.0)) * 2
        if step == 0:
            return self.armed_ship(ship, weapon, guns)
        key = (ship, weapon, guns, step)
        img = self._tilted_ships.get(key)
        if img is None:
            img = pygame.transform.rotate(self.armed_ship(ship, weapon, guns), step)
            self._tilted_ships[key] = img
        return img

    def ship_outline(self, ship, player_index):
        """Цветной контур корабля — чтобы в кооперативе различать игроков."""
        key = (ship, player_index)
        if key not in self._outlines:
            image = self.ship_images[ship]
            glow = silhouette(image, PLAYER_COLORS[player_index])
            w, h = image.get_size()
            self._outlines[key] = pygame.transform.smoothscale(glow, (w + 8, h + 8))
        return self._outlines[key]

    # ------------------------------------------------------------ эффекты
    def reset_effects(self):
        self.particles.clear()
        self.floaters.clear()
        self.rings.clear()
        self.lightnings.clear()
        self.afterimages.clear()
        self.muzzles.clear()
        self.damage_flash = 0
        self.shake = 0.0
        self.fx.clear()
        self._toasts.clear()

    def toast(self, text):
        """Всплывающая плашка (достижения)."""
        self._toasts.append([text, 240])
        self._play("pickup_good")

    def _play(self, name, vol=1.0):
        if self.sound is not None:
            self.sound.play(name, vol)

    def _add_shake(self, amount):
        self.shake = min(18.0, max(self.shake, amount))

    def process_events(self, events, local_index):
        """Создает визуальные и звуковые эффекты по событиям мира."""
        for ev in events:
            kind = ev[0]
            if kind == "x":
                _, x, y, r, g, b, size = ev
                self.fx.explosion(x, y, (r, g, b), size)
                self._burst(x, y, (r, g, b), 16 * size, 2.0 + size * 1.1)
                self._burst(x, y, (255, 250, 220), 5 * size, 1.2 + size * 0.5)
                if size >= 3:
                    self.rings.append([x, y, 210, 34, 34, (255, 160, 70)])
                    self.rings.append([x, y, 130, 22, 22, (255, 255, 200)])
                    self._add_shake(14.0)
                    self._play("explosion_boss")
                elif size == 2:
                    self.rings.append([x, y, 70, 16, 16, (r, g, b)])
                    self._add_shake(4.5)
                    self._play("explosion_big")
                else:
                    self._play("explosion_small")
            elif kind == "X":
                _, x, y, r, g, b = ev
                self._burst(x, y, (r, g, b), 55, 5.5)
                self._burst(x, y, (255, 255, 255), 25, 3.5)
                self.rings.append([x, y, 130, 24, 24, (r, g, b)])
                self._add_shake(12.0)
                self._play("explosion_boss", 0.85)
            elif kind == "ht":
                _, x, y, shielded = ev
                self.fx.spark(x, y, (120, 220, 255) if shielded else (255, 235, 150))
                self._play("hit")
            elif kind == "hl":
                self.rings.append([ev[1], ev[2], 34, 20, 20, (90, 255, 130)])
            elif kind == "gz":
                if ev[3] == local_index:
                    self.floaters.append([ev[1], ev[2], "грейз", (170, 230, 255), 26, 14])
            elif kind == "c":
                _, x, y, amount, owner = ev
                color = (255, 225, 75) if owner == local_index else (170, 150, 90)
                self.floaters.append([x, y, f"+{amount}", color, 48, 19])
            elif kind == "cn":
                if ev[1] == local_index:
                    self._play("coin", 0.7)
            elif kind == "s":
                _, x, y, radius = ev
                dur = 26 if radius > 160 else 15
                color = (120, 220, 255) if radius > 160 else (255, 175, 65)
                self.rings.append([x, y, radius, dur, dur, color])
                self._burst(x, y, color, 10, 3.2)
                self._add_shake(min(9.0, radius / 35.0))
                self._play("splash", 0.75)
            elif kind == "pk":
                _, x, y, text, good, owner = ev
                color = (120, 255, 145) if good else (255, 105, 105)
                self.floaters.append([x, y - 20, text, color, 95, 22])
                self._burst(x, y, color, 20, 3.5)
                self.rings.append([x, y, 65, 18, 18, color])
                self._play("pickup_good" if good else "pickup_bad")
            elif kind == "h":
                if ev[1] == local_index:
                    self.damage_flash = 14
                    self._add_shake(9.0)
                    self._play("hurt")
            elif kind == "sh":
                _, weapon, owner, x, y = ev
                col = WEAPONS[weapon]["color"]
                self.muzzles.append([x, y, col, 4])
                self._play(f"shoot_{weapon}", 0.85 if owner == local_index else 0.35)
            elif kind == "ds":
                _, x, y, ship, owner = ev
                self._burst(x, y, PLAYER_COLORS[owner], 14, 3.0)
                self._play("dash", 0.9 if owner == local_index else 0.45)
            elif kind == "ul":
                _, x, y, ship, owner, text = ev
                col = PLAYER_COLORS[owner]
                self.rings.append([x, y, 220, 28, 28, col])
                self._burst(x, y, (255, 240, 140), 36, 5.2)
                self.floaters.append([x, y - 34, f"УЛЬТА: {text}!", (255, 235, 90), 90, 25])
                self._add_shake(10.0)
                self._play("ult")
            elif kind == "ln":
                _, x1, y1, x2, y2 = ev
                pts = self._jitter_line(x1, y1, x2, y2, segments=5)
                self.lightnings.append([pts, 11, 11])
                self._play("lightning", 0.6)
            elif kind == "cr":
                _, x, y = ev
                self._burst(x, y, (255, 230, 80), 8, 2.8)
                self.floaters.append([x, y - 14, "КРИТ!", (255, 230, 70), 32, 18])
                self._play("crit", 0.65)
            elif kind == "bp":
                _, x, y, phase, name = ev
                self._burst(x, y, (255, 80, 60), 45, 5.5)
                self._add_shake(12.0)
                self._play("boss_phase")
            elif kind == "bw":
                self._play("laser_warn")
            elif kind == "bf":
                self._add_shake(8.0)
                self._play("laser_fire")
            elif kind == "bs":
                self._play("boss_siren")
                self._intro_pending = True
            elif kind == "wc":
                self._play("wave_clear")
            elif kind == "cu":
                _, owner, mult = ev
                if owner == local_index:
                    self._play("combo_up")

    @staticmethod
    def _jitter_line(x1, y1, x2, y2, segments=5):
        pts = [(x1, y1)]
        for i in range(1, segments):
            t = i / segments
            px = x1 + (x2 - x1) * t + random.uniform(-14, 14)
            py = y1 + (y2 - y1) * t + random.uniform(-14, 14)
            pts.append((px, py))
        pts.append((x2, y2))
        return pts

    def _burst(self, x, y, color, count, power):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(0.6, power)
            life = random.randint(18, 42)
            self.particles.append([x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                                   life, life, color, random.randint(2, 4)])

    def _update_effects(self):
        for p in self.particles:
            p[0] += p[2]
            p[1] += p[3]
            p[2] *= 0.95
            p[3] *= 0.95
            p[4] -= 1
        self.particles = [p for p in self.particles if p[4] > 0]
        if len(self.particles) > 650:
            self.particles = self.particles[-650:]
        for f in self.floaters:
            f[1] -= 0.9
            f[4] -= 1
        self.floaters = [f for f in self.floaters if f[4] > 0]
        for r in self.rings:
            r[3] -= 1
        self.rings = [r for r in self.rings if r[3] > 0]
        for ln in self.lightnings:
            ln[1] -= 1
        self.lightnings = [ln for ln in self.lightnings if ln[1] > 0]
        for a in self.afterimages:
            a[3] -= 1
        self.afterimages = [a for a in self.afterimages if a[3] > 0]
        for m in self.muzzles:
            m[3] -= 1
        self.muzzles = [m for m in self.muzzles if m[3] > 0]
        if self.damage_flash:
            self.damage_flash -= 1
        if self.shake > 0.2:
            self.shake *= 0.85
        else:
            self.shake = 0.0

    # ------------------------------------------------------------ отрисовка
    def draw_world(self, screen, snap, local_index, high_score=None, hint=""):
        self.frame += 1
        self._update_effects()
        self._pick_music(snap, local_index)
        if getattr(self, "_intro_pending", False):
            self._intro_pending = False
            self.fx.boss_intro(boss_name(snap))

        ox = int(random.uniform(-self.shake, self.shake)) if self.shake > 0.4 else 0
        oy = int(random.uniform(-self.shake, self.shake)) if self.shake > 0.4 else 0

        self.fx.draw_ambient(screen, snap["w"])
        self.fx.draw_objective(screen, snap.get("obj"), ox, oy)

        # Гравитационный вихрь (если активен)
        gv = snap.get("gv")
        if gv:
            gx, gy, _ = gv
            for i in range(3):
                rad = 190 - ((self.frame * 4 + i * 62) % 180)
                col = (200, 90, 255) if i % 2 == 0 else (255, 130, 60)
                pygame.draw.circle(screen, col, (gx + ox, gy + oy), max(8, rad), 2)

        # Метеориты + огненный шлейф
        for big, x, y, angle, flash in snap["m"]:
            sx, sy = x + ox, y + oy
            idx = (angle // 10) % len(self.meteor_frames[big])
            if self.frame % 3 == 0:
                self.particles.append([x + random.uniform(-8, 8), y - 6,
                                       random.uniform(-0.4, 0.4), random.uniform(-1.4, -0.3),
                                       16, 16, (255, 140, 50), 3 if big else 2])
            image = self.meteor_frames[big][idx]
            screen.blit(image, image.get_rect(center=(sx, sy)))
            if flash:
                fl = self.meteor_flash[big][idx]
                screen.blit(fl, fl.get_rect(center=(sx, sy)))

        # Обломки с точным силуэтом вспышки
        for variant, x, y, angle, flash in snap["wr"]:
            sx, sy = x + ox, y + oy
            idx = (angle // 10) % len(self.wreck_frames[variant])
            image = self.wreck_frames[variant][idx]
            screen.blit(image, image.get_rect(center=(sx, sy)))
            if flash:
                fl = self.wreck_flash[variant][idx]
                screen.blit(fl, fl.get_rect(center=(sx, sy)))

        # Контейнеры: зеленые (+) и фиолетовые (?)
        bob = 3 * math.sin(self.frame * 0.15)
        for item in snap["pu"]:
            x, y = item[0] + ox, item[1] + oy + bob
            risky = item[2] if len(item) > 2 else 0
            glow_col = (220, 80, 255) if risky else (90, 255, 140)
            gl = self._glow(glow_col, 24)
            screen.blit(gl, gl.get_rect(center=(int(x), int(y))), special_flags=pygame.BLEND_ADD)
            crate = self.crate_risk if risky else self.crate_good
            screen.blit(crate, crate.get_rect(center=(int(x), int(y))))

        # Монеты: золотой вращающийся диск со звездой
        for x, y, amt in snap.get("cd", ()):
            self._draw_coin_drop(screen, x + ox, y + oy, x)

        # Прицельные лучи снайперов (телеграфия)
        for x1, y1, x2, y2, frac in snap.get("sn", ()):
            if (self.frame // 3) % 2 == 0 or frac < 0.35:
                col = (255, 60, 80) if frac < 0.35 else (255, 110, 110)
                pygame.draw.line(screen, col, (x1 + ox, y1 + oy), (x2 + ox, y2 + oy), 1)
                pygame.draw.circle(screen, col, (x2 + ox, y2 + oy), int(6 + 10 * frac), 1)

        # Лазерные лучи боссов (телеграфия -> выстрел)
        for bx, by, width, warn_frac, firing, r, g, b in snap.get("bm", ()):
            sx, sy = bx + ox, by + oy
            if not firing:
                # Тонкая нарастающая линия предупреждения
                w_line = 2 if warn_frac > 0.25 else 4
                if (self.frame // 3) % 2 == 0 or warn_frac < 0.3:
                    pygame.draw.line(screen, (r, g, b), (sx, sy), (sx, SCREEN_HEIGHT), w_line)
                gl = self._glow((r, g, b), int(18 + 26 * (1 - warn_frac)))
                screen.blit(gl, gl.get_rect(center=(sx, sy)), special_flags=pygame.BLEND_ADD)
            else:
                pulse = 1.0 + 0.14 * math.sin(self.frame * 0.9)
                bw = int(width * pulse)
                # Внешняя аура луча
                outer = pygame.Rect(sx - bw // 2 - 6, sy, bw + 12, SCREEN_HEIGHT - sy)
                pygame.draw.rect(screen, (r // 2, g // 2, b // 2), outer)
                main_r = pygame.Rect(sx - bw // 2, sy, bw, SCREEN_HEIGHT - sy)
                pygame.draw.rect(screen, (r, g, b), main_r)
                core_w = max(4, bw // 3)
                pygame.draw.rect(screen, (255, 250, 240), (sx - core_w // 2, sy, core_w, SCREEN_HEIGHT - sy))
                gl = self._glow((r, g, b), bw)
                screen.blit(gl, gl.get_rect(center=(sx, sy)), special_flags=pygame.BLEND_ADD)
                if self.frame % 2 == 0:
                    self.particles.append([bx + random.uniform(-bw / 2, bw / 2), SCREEN_HEIGHT - 6,
                                           random.uniform(-3, 3), random.uniform(-4, -1),
                                           16, 16, (r, g, b), 3])

        # Пришельцы и боссы
        for kind, x, y, hp_frac, flags in snap["a"]:
            self._draw_alien(screen, kind, x + ox, y + oy, hp_frac, flags)

        self.fx.draw_debris(screen, ox, oy)

        # Вражеские пули
        for x, y, kind in snap["e"]:
            self._draw_enemy_bullet(screen, x + ox, y + oy, kind)

        # Пули игроков
        for bullet in snap["b"]:
            self._draw_bullet(screen, bullet, ox, oy)

        # Призрачные следы рывка
        for img, ax, ay, life, max_life in self.afterimages:
            ghost = img.copy()
            ghost.set_alpha(int(140 * (life / max_life)))
            screen.blit(ghost, ghost.get_rect(center=(ax + ox, ay + oy)))

        # Корабли игроков и их дроны
        for index, player in enumerate(snap["p"]):
            self._draw_ship(screen, index, player, len(snap["p"]) > 1, ox, oy)

        # Дульные вспышки
        for mx, my, col, life in self.muzzles:
            gl = self._glow(col, 14 + life * 3)
            screen.blit(gl, gl.get_rect(center=(mx + ox, my + oy)), special_flags=pygame.BLEND_ADD)

        # Цепные молнии
        for pts, life, max_life in self.lightnings:
            shifted = [(px + ox, py + oy) for px, py in pts]
            if len(shifted) >= 2:
                pygame.draw.lines(screen, (80, 190, 255), False, shifted, 4)
                pygame.draw.lines(screen, (235, 250, 255), False, shifted, 2)

        # Частицы
        for x, y, vx, vy, life, max_life, color, size in self.particles:
            k = life / max_life
            c = (int(color[0] * k), int(color[1] * k), int(color[2] * k))
            pygame.draw.circle(screen, c, (int(x) + ox, int(y) + oy), max(1, int(size * (0.5 + 0.5 * k))))

        # Ударные волны (с затуханием)
        for x, y, radius, life, max_life, color in self.rings:
            k = life / max_life
            r = int(radius * (1.0 - k)) + 6
            c = (int(color[0] * k), int(color[1] * k), int(color[2] * k))
            pygame.draw.circle(screen, c, (x + ox, y + oy), r, max(1, int(3 * k) + 1))

        # Предупреждения боковых метеоритов у краев экрана
        for side, wy, frac in snap.get("mw", ()):
            wx = 26 if side == 0 else SCREEN_WIDTH - 26
            if (self.frame // 4) % 2 == 0:
                pts = [(wx, wy - 16), (wx - 15, wy + 12), (wx + 15, wy + 12)]
                pygame.draw.polygon(screen, (255, 160, 40), pts)
                pygame.draw.polygon(screen, (255, 240, 180), pts, 2)
                draw_text(screen, "!", 20, (30, 15, 0), (wx, wy), "center", True)

        # Всплывающий текст
        for x, y, text, color, life, size in self.floaters:
            draw_text(screen, text, size, (0, 0, 0), (x + ox + 1, int(y) + oy + 1), "center", bold=True)
            draw_text(screen, text, size, color, (x + ox, int(y) + oy), "center", bold=True)

        # Вспышка при получении урона (кэшированная поверхность)
        if self.damage_flash:
            self.fx.vignette(screen, (255, 25, 25), self.damage_flash * 18)
        if local_index < len(snap["p"]) and "frenzy" in snap["p"][local_index][14]:
            self.fx.vignette(screen, (255, 180, 40), 150 + 60 * math.sin(self.frame * 0.2))
            draw_text(screen, "ОВЕРДРАЙВ!", 30, (255, 200, 60), (SCREEN_WIDTH // 2, 118), "center", True)

        self._draw_hud(screen, snap, local_index, high_score)
        if local_index < len(snap["p"]):
            p = snap["p"][local_index]
            self._draw_effects_and_perks(screen, p[14], p[24] if len(p) > 24 else {})
            self._draw_combo(screen, p)
        if hint:
            draw_text(screen, hint, 15, (185, 190, 225), (SCREEN_WIDTH - 12, SCREEN_HEIGHT - 8),
                      "bottomright")
        if snap["bn"]:
            size = 44 if len(snap["bn"]) > 30 else 54
            draw_text(screen, snap["bn"], size, (0, 0, 0), (SCREEN_WIDTH // 2 + 3, 283), "center", True)
            draw_text(screen, snap["bn"], size, (255, 250, 210), (SCREEN_WIDTH // 2, 280), "center", True)

    def _pick_music(self, snap, local_index):
        if self.sound is None:
            return
        if any(ALIEN_TYPES[a[0]].get("boss") for a in snap["a"]):
            track = "boss"
        else:
            track = "battle"
        self.sound.set_track(track)

    def draw_overlay(self, screen):
        """Заставка босса и плашки достижений — поверх всего."""
        self.fx.draw_intro(screen)
        for i, toast in enumerate(self._toasts[:3]):
            toast[1] -= 1
            width = get_font(18, True).size(toast[0])[0] + 30
            box = pygame.Rect(SCREEN_WIDTH // 2 - width // 2, 640 - i * 42, width, 34)
            pygame.draw.rect(screen, (40, 32, 8), box, border_radius=8)
            pygame.draw.rect(screen, (255, 215, 60), box, 2, border_radius=8)
            draw_text(screen, toast[0], 18, (255, 230, 120), box.center, "center", True)
        self._toasts = [t for t in self._toasts if t[1] > 0]

    @staticmethod
    def _draw_effects_and_perks(screen, effects, perks):
        """Плашки активных эффектов и выбранных перков забега внизу слева."""
        x = 12
        for name, frames in sorted(effects.items()):
            info = PICKUPS.get(name)
            if not info:
                continue
            color = (45, 155, 85) if info["good"] else (175, 50, 55)
            label = f"{info['name'].split(':')[0]} {frames // FPS + 1}с"
            width = get_font(15, True).size(label)[0] + 16
            chip = pygame.Rect(x, SCREEN_HEIGHT - 34, width, 26)
            pygame.draw.rect(screen, color, chip, border_radius=6)
            pygame.draw.rect(screen, (255, 255, 255), chip, 1, border_radius=6)
            draw_text(screen, label, 15, (255, 255, 255), chip.center, "center", True)
            x += width + 7
        # Перки чуть выше, если есть
        px = 12
        py = SCREEN_HEIGHT - 64 if effects else SCREEN_HEIGHT - 34
        for pid, stacks in perks.items():
            info = RUN_PERKS.get(pid)
            if not info:
                continue
            lbl = info["name"] + (f" x{stacks}" if stacks > 1 else "")
            w = get_font(13, True).size(lbl)[0] + 14
            chip = pygame.Rect(px, py, w, 22)
            pygame.draw.rect(screen, (22, 24, 46), chip, border_radius=5)
            pygame.draw.rect(screen, info["color"], chip, 1, border_radius=5)
            draw_text(screen, lbl, 13, info["color"], chip.center, "center", True)
            px += w + 6

    def _draw_combo(self, screen, player):
        """Пульсирующий индикатор серии убийств (комбо) в правом верхнем углу под HUD."""
        if len(player) <= 23:
            return
        combo, timer, max_timer = player[21], player[22], player[23]
        if combo < 2 or timer <= 0:
            return
        mult, color = combo_tier(combo)
        pulse = 1 + int(2 * abs(math.sin(self.frame * 0.25))) if mult >= 3 else 0
        box = pygame.Rect(SCREEN_WIDTH - 168, HUD_HEIGHT + 12, 154, 46)
        pygame.draw.rect(screen, (14, 16, 34), box, border_radius=8)
        pygame.draw.rect(screen, color, box, 2, border_radius=8)
        draw_text(screen, f"КОМБО x{mult}", 20 + pulse, color, (box.centerx, box.y + 14), "center", True)
        draw_text(screen, f"серия: {combo}", 13, (210, 215, 235), (box.centerx, box.y + 32), "center")
        frac = max(0.0, min(1.0, timer / max(1, max_timer)))
        pygame.draw.rect(screen, color, (box.x + 8, box.bottom - 5, int((box.width - 16) * frac), 3))

    def _draw_alien(self, screen, kind, x, y, hp_frac, flags):
        image = self.alien_flash[kind] if flags & 1 else self.alien_images[kind]
        phase = x * 0.045
        boss = ALIEN_TYPES[kind].get("boss")
        if not boss:
            y += int(2.5 * math.sin(self.frame * 0.09 + phase))     # покачивание
        rect = image.get_rect(center=(x, y))
        # Пламя двигателей (враги летят носом вниз) и светлая кайма
        flame = 5 + int(3 * math.sin(self.frame * 0.5 + phase))
        for side in (-rect.width // 6, rect.width // 6):
            pygame.draw.polygon(screen, (255, 150, 60), [(x + side - 3, rect.top + 4),
                                                         (x + side + 3, rect.top + 4),
                                                         (x + side, rect.top + 2 - flame)])
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            screen.blit(self.alien_rim[kind], rect.move(dx, dy))
        if kind == "ufo":
            gl = self._glow((255, 220, 70), 34)
            screen.blit(gl, gl.get_rect(center=(x, y)), special_flags=pygame.BLEND_ADD)
        screen.blit(image, rect)
        if (self.frame // 18 + int(phase * 3)) % 4 == 0:       # мигающий огонь
            pygame.draw.circle(screen, (255, 255, 255), (x, rect.centery + rect.height // 5), 2)
        if flags & 256:
            color = (110, 210, 255) if flags & 32 else (90, 255, 130) if flags & 64 \
                else (255, 110, 60) if flags & 128 else (255, 215, 60)
            radius = max(rect.width, rect.height) // 2 + 6 + int(2 * math.sin(self.frame * 0.2))
            pygame.draw.circle(screen, color, (x, y), radius, 3 if flags & 32 else 1)
            mark = "+" if flags & 64 else "!" if flags & 128 else "*"
            draw_text(screen, mark, 16, color, (x + radius - 3, y - radius + 3), "center", True)
        if flags & 2:
            screen.blit(self.alien_ice[kind], rect)
        # Босс в фазе 2/3 пульсирует красной яростью и дымит
        if (flags & 24) and kind in self.alien_rage:
            if (self.frame // (6 if flags & 16 else 12)) % 2 == 0:
                screen.blit(self.alien_rage[kind], rect)
            if (flags & 16) and self.frame % 4 == 0:
                self.particles.append([x + random.randint(-rect.width // 3, rect.width // 3),
                                       y + random.randint(-20, 20),
                                       random.uniform(-1, 1), random.uniform(-1.5, 0.5),
                                       22, 22, (255, 95, 45), 3])
        # Телеграфия пикирования камикадзе/кинжала
        if flags & 4:
            if (self.frame // 3) % 2 == 0:
                draw_text(screen, "!", 22, (255, 230, 60), (x, rect.top - 10), "center", True)

        if ALIEN_TYPES[kind].get("boss"):
            # Полоса здоровья босса с маркерами фаз (60% и 25%)
            bar = pygame.Rect(SCREEN_WIDTH // 2 - 260, HUD_HEIGHT + 10, 520, 16)
            pygame.draw.rect(screen, (50, 0, 10), bar, border_radius=4)
            hp_col = (255, 55, 85) if not (flags & 16) else (255, 110, 40)
            pygame.draw.rect(screen, hp_col, (bar.x, bar.y, int(bar.width * hp_frac), bar.height),
                             border_radius=4)
            for mark in (0.25, 0.60):
                mx = bar.x + int(bar.width * mark)
                pygame.draw.line(screen, (255, 255, 255), (mx, bar.y), (mx, bar.bottom), 2)
            pygame.draw.rect(screen, (255, 255, 255), bar, 1, border_radius=4)
            phase_txt = "  [ЯРОСТЬ]" if (flags & 8) else ("  [КРИТИЧ.]" if (flags & 16) else "")
            draw_text(screen, ALIEN_TYPES[kind]["name"] + phase_txt, 15, (255, 255, 255),
                      bar.center, "center", True)
        elif hp_frac < 1:
            bar = pygame.Rect(rect.x, rect.y - 6, rect.width, 3)
            pygame.draw.rect(screen, (80, 0, 0), bar)
            pygame.draw.rect(screen, (90, 255, 90), (bar.x, bar.y, int(bar.width * hp_frac), 3))

    def _draw_coin_drop(self, screen, x, y, seed):
        turn = abs(math.cos(self.frame * 0.12 + seed * 0.05))
        w = max(3, int(9 * turn))
        pygame.draw.ellipse(screen, (120, 75, 0), (x - w - 1, y - 10, 2 * w + 2, 20))
        pygame.draw.ellipse(screen, (255, 200, 30), (x - w, y - 9, 2 * w, 18))
        if w > 5:
            pygame.draw.ellipse(screen, (255, 235, 120), (x - w + 2, y - 7, 2 * w - 4, 14), 2)
            k = w / 9
            star = [(x + k * r * math.sin(i * math.pi / 5), y - r * math.cos(i * math.pi / 5))
                    for i, r in enumerate((6, 2.5) * 5)]
            pygame.draw.polygon(screen, (170, 110, 0), star)
        if (self.frame + int(seed)) % 40 < 8:      # искорка
            pygame.draw.line(screen, (255, 255, 255), (x + 5, y - 11), (x + 5, y - 5))
            pygame.draw.line(screen, (255, 255, 255), (x + 2, y - 8), (x + 8, y - 8))

    def _draw_enemy_bullet(self, screen, x, y, kind):
        """Все опасное — красное и колючее, чтобы не путать с монетами."""
        if kind == "g":
            gl = self._glow((255, 40, 60), 11)
            screen.blit(gl, gl.get_rect(center=(x, y)), special_flags=pygame.BLEND_ADD)
            pygame.draw.line(screen, (60, 230, 70), (x, y - 9), (x, y + 9), 5)
            pygame.draw.line(screen, (215, 255, 205), (x, y - 8), (x, y + 8), 2)
            return
        radius = {"b": 11, "k": 12, "s": 8}.get(kind, 8)
        color = (255, 40, 130) if kind == "b" else (255, 45, 45)
        gl = self._glow((color[0]//2, color[1]//4, color[2]//4), radius + 5)
        screen.blit(gl, gl.get_rect(center=(x, y)), special_flags=pygame.BLEND_ADD)
        turn = self.frame * 0.18
        spikes = [(x + r * math.cos(turn + i * math.pi / 4), y + r * math.sin(turn + i * math.pi / 4))
                  for i, r in enumerate((radius + 2, radius * 0.45) * 4)]
        pygame.draw.polygon(screen, color, spikes)
        pygame.draw.polygon(screen, (60, 0, 10), spikes, 1)
        pygame.draw.circle(screen, (255, 225, 225), (x, y), max(2, radius // 3))

    def _draw_bullet(self, screen, bullet, ox, oy):
        weapon, x, y, vx, vy, ammo_index = bullet[:6]
        crit = bullet[6] if len(bullet) > 6 else 0
        sx, sy = x + ox, y + oy
        color = (255, 230, 75) if crit else WEAPONS[weapon]["color"]
        speed = math.hypot(vx, vy) or 1
        dx, dy = vx / speed, vy / speed

        if weapon == "plasma":
            gl = self._glow(color, 18)
            screen.blit(gl, gl.get_rect(center=(sx, sy)), special_flags=pygame.BLEND_ADD)
            pygame.draw.ellipse(screen, color, (sx - 6, sy - 12, 12, 24))
            pygame.draw.ellipse(screen, (235, 250, 255), (sx - 3, sy - 7, 6, 14))
            if self.frame % 2 == 0:
                self.particles.append([x, y, -vx * 0.1, -vy * 0.1, 10, 10, color, 2])
        elif weapon == "laser":
            tail = (sx - dx * 26, sy - dy * 26)
            gl = self._glow(color, 11)
            screen.blit(gl, gl.get_rect(center=(sx, sy)), special_flags=pygame.BLEND_ADD)
            pygame.draw.line(screen, color, (sx, sy), tail, 4)
            pygame.draw.line(screen, (255, 235, 235), (sx, sy), tail, 1)
        elif weapon == "rockets":
            tail = (sx - dx * 15, sy - dy * 15)
            pygame.draw.line(screen, (215, 215, 225), (sx, sy), tail, 5)
            pygame.draw.circle(screen, color, (sx, sy), 3)
            flame = (sx - dx * (19 + random.randint(0, 7)), sy - dy * (19 + random.randint(0, 7)))
            pygame.draw.line(screen, (255, 130, 35), tail, flame, 3)
            if self.frame % 2 == 0:
                self.particles.append([x - dx * 15, y - dy * 15,
                                       random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5),
                                       14, 14, (255, 170, 70), 3])
        else:
            tail = (sx - dx * 15, sy - dy * 15)
            gl = self._glow(color, 10)
            screen.blit(gl, gl.get_rect(center=(sx, sy)), special_flags=pygame.BLEND_ADD)
            pygame.draw.line(screen, color, (sx, sy), tail, 5)
            pygame.draw.line(screen, (235, 255, 250), (sx, sy), tail, 2)
        if ammo_index:
            pygame.draw.circle(screen, AMMO[AMMO_ORDER[ammo_index]]["color"], (sx, sy), 3)

    def _draw_ship(self, screen, index, player, coop, ox, oy):
        x, y, hp, max_hp, lives, alive, invuln = player[:7]
        ship, weapon, guns = player[12], player[9], player[15]
        tilt = player[16] if len(player) > 16 else 0.0
        dash_timer = player[17] if len(player) > 17 else 0
        drones = player[25] if len(player) > 25 else ()
        if not alive:
            return
        sx, sy = x + ox, y + oy
        color = PLAYER_COLORS[index]
        base = self.ship_images[ship]
        half_h = base.get_height() // 2
        effects = player[14]

        # Орбитальные боевые дроны (перк)
        for dx_pos, dy_pos in drones:
            dsx, dsy = dx_pos + ox, dy_pos + oy
            gl = self._glow((110, 255, 180), 14)
            screen.blit(gl, gl.get_rect(center=(dsx, dsy)), special_flags=pygame.BLEND_ADD)
            pygame.draw.circle(screen, (80, 220, 150), (dsx, dsy), 6)
            pygame.draw.circle(screen, (230, 255, 240), (dsx, dsy), 3)

        # Во время рывка оставляем призрачный след корабля
        paint, trail, name = player[27] if len(player) > 27 else ("stock", "none", "")
        armed = self.painted(self.tilted_ship(ship, weapon, guns, tilt), paint)
        if len(player) > 26 and player[26]:
            px, py, level = player[26]
            self.draw_pet(screen, px + ox, py + oy, level)
        tone = self.trail_color(trail, self.frame // 3)
        if tone and self.frame % 2 == 0:
            self.particles.append([x + random.uniform(-5, 5), y + half_h, random.uniform(-0.4, 0.4),
                                   random.uniform(1.5, 3.0), 26, 26, tone, 5 if trail == "stars" else 4])
        if coop and name:
            draw_text(screen, name, 13, color, (sx, sy - half_h - 16), "center", True)
        if dash_timer > 0 and self.frame % 2 == 0:
            self.afterimages.append([armed, x, y - 4, 10, 10])

        if invuln and dash_timer <= 0 and (self.frame // 5) % 2:
            return   # мигание во время обычной неуязвимости

        # Динамическое пламя двигателя со свечением
        boost = 1.8 if (dash_timer > 0 or "overdrive" in effects or "jackpot" in effects) else 1.0
        flame_len = int((11 + (self.frame * 7 + index * 3) % 9) * boost)
        gl = self._glow(color, 18 if boost > 1 else 13)
        screen.blit(gl, gl.get_rect(center=(sx, sy + half_h)), special_flags=pygame.BLEND_ADD)
        pygame.draw.polygon(screen, color, [(sx - 6, sy + half_h - 6), (sx + 6, sy + half_h - 6),
                                            (sx, sy + half_h + flame_len)])
        pygame.draw.polygon(screen, (235, 250, 255), [(sx - 3, sy + half_h - 6), (sx + 3, sy + half_h - 6),
                                                      (sx, sy + half_h + flame_len // 2)])
        if coop:
            outline = self.ship_outline(ship, index)
            screen.blit(outline, outline.get_rect(center=(sx, sy)))
        screen.blit(armed, armed.get_rect(center=(sx, sy - 4)))

        # Визуализация щита и отражающей Эгиды
        if "reflect" in effects:
            radius = max(base.get_width(), base.get_height()) // 2 + 12
            pulse = 2.5 * math.sin(self.frame * 0.28)
            pygame.draw.circle(screen, (255, 215, 70), (sx, sy), int(radius + pulse), 3)
            pygame.draw.circle(screen, (255, 245, 180), (sx, sy), int(radius - 4 + pulse), 1)
        elif "shield" in effects:
            radius = max(base.get_width(), base.get_height()) // 2 + 9
            pulse = 2 * math.sin(self.frame * 0.2)
            pygame.draw.circle(screen, (110, 225, 255), (sx, sy), int(radius + pulse), 2)

        if "virus" in effects or "radiation" in effects or "corrosion" in effects:
            if self.frame % 6 == 0:
                self.particles.append([x + random.randint(-15, 15), y, random.uniform(-0.5, 0.5), -1,
                                       25, 25, (120, 255, 80) if "radiation" in effects else (255, 90, 90), 2])
        if coop:
            bar = pygame.Rect(sx - 24, sy + half_h + 4, 48, 4)
            pygame.draw.rect(screen, (60, 0, 0), bar)
            pygame.draw.rect(screen, color, (bar.x, bar.y, int(48 * hp / max_hp), 4))

    def _draw_hud(self, screen, snap, local_index, high_score):
        pygame.draw.rect(screen, (10, 12, 28), (0, 0, SCREEN_WIDTH, HUD_HEIGHT))
        pygame.draw.line(screen, (65, 75, 130), (0, HUD_HEIGHT), (SCREEN_WIDTH, HUD_HEIGHT))

        for index, player in enumerate(snap["p"]):
            (x, y, hp, max_hp, lives, alive, invuln, score, coins, weapon,
             kills, connected, ship, ammo, effects, guns) = player[:16]
            dash_cd = player[18] if len(player) > 18 else 0
            dash_max = player[19] if len(player) > 19 else 200
            ult = player[20] if len(player) > 20 else 0.0

            left = 12 + index * 360
            color = PLAYER_COLORS[index]
            look = player[27] if len(player) > 27 else None
            name = (look and look[2]) or PLAYER_NAMES[index]
            if len(snap["p"]) > 1 and index == local_index and not snap.get("local2"):
                name += " (вы)"
            if not connected:
                name += " — отключился"
            draw_text(screen, name, 15, color, (left, 3), bold=True)
            draw_text(screen, f"{WEAPONS[weapon]['name']} · {AMMO[ammo]['name']}", 13,
                      (175, 180, 205), (left + 112, 5))

            # Полоса HP
            bar = pygame.Rect(left, 22, 148, 13)
            pygame.draw.rect(screen, (55, 10, 15), bar, border_radius=3)
            frac = max(hp, 0) / max_hp
            hp_color = (80, 225, 95) if frac > 0.5 else (245, 200, 45) if frac > 0.25 else (245, 65, 55)
            pygame.draw.rect(screen, hp_color, (bar.x, bar.y, int(bar.width * frac), bar.height),
                             border_radius=3)
            pygame.draw.rect(screen, (190, 195, 215), bar, 1, border_radius=3)
            draw_text(screen, f"{max(hp, 0)}/{max_hp}", 11, (255, 255, 255), bar.center, "center", True)

            # Полоса Ульты + индикатор Рывка под HP
            ult_bar = pygame.Rect(left, 39, 98, 12)
            pygame.draw.rect(screen, (28, 22, 48), ult_bar, border_radius=3)
            ult_ready = ult >= 100.0
            u_col = (255, 220, 60) if (ult_ready and (self.frame // 10) % 2 == 0) else (165, 110, 255)
            pygame.draw.rect(screen, u_col, (ult_bar.x, ult_bar.y, int(ult_bar.width * min(1.0, ult / 100.0)),
                                             ult_bar.height), border_radius=3)
            pygame.draw.rect(screen, (255, 225, 90) if ult_ready else (120, 110, 170), ult_bar, 1, border_radius=3)
            ult_txt = "F: УЛЬТА!" if ult_ready else f"Ульта {int(ult)}%"
            draw_text(screen, ult_txt, 10, (20, 15, 0) if (ult_ready and (self.frame // 10) % 2 == 0) else (240, 240, 255),
                      ult_bar.center, "center", True)

            dash_bar = pygame.Rect(left + 102, 39, 46, 12)
            d_ready = dash_cd <= 0
            d_frac = 1.0 if d_ready else 1.0 - dash_cd / max(1, dash_max)
            pygame.draw.rect(screen, (20, 32, 46), dash_bar, border_radius=3)
            pygame.draw.rect(screen, (90, 220, 255) if d_ready else (60, 120, 160),
                             (dash_bar.x, dash_bar.y, int(dash_bar.width * d_frac), dash_bar.height),
                             border_radius=3)
            draw_text(screen, "РЫВ", 9, (10, 20, 30) if d_ready else (190, 210, 230),
                      dash_bar.center, "center", True)

            for i in range(min(lives, 7)):
                screen.blit(self.life_icons[ship], (left + 156 + i * 15, 22))
            draw_coin(screen, (left + 274, 31), 7)
            draw_text(screen, coins, 17, (255, 215, 60), (left + 286, 22), bold=True)

        center = SCREEN_WIDTH // 2 + 210
        world = WORLDS[snap["w"]]
        level_in_world = (snap["lvl"] - 1) % LEVELS_PER_WORLD + 1
        draw_text(screen, f"{world['name']} · {level_in_world}/{LEVELS_PER_WORLD}", 16,
                  (200, 210, 255), (center, 6), "midtop", True)
        score = sum(p[7] for p in snap["p"])
        draw_text(screen, f"Счёт: {score:,}".replace(",", " "), 18, (255, 255, 255),
                  (center, 29), "midtop", True)
        diff = DIFFICULTIES[snap["df"]]
        draw_text(screen, diff["name"], 16, diff["color"], (SCREEN_WIDTH - 12, 6), "topright", True)
        if high_score is not None:
            draw_text(screen, f"Рекорд: {max(high_score, score):,}".replace(",", " "), 15,
                      (180, 185, 205), (SCREEN_WIDTH - 12, 30), "topright")
