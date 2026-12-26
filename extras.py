"""Задания, опыт питомца, сундуки после боссов и комиксы перед мирами."""
import math
import random

import pygame

from settings import (SCREEN_WIDTH, SCREEN_HEIGHT, WORLDS, ALIEN_TYPES, PAINTS, TRAILS,
                      PET_LEVELS, QUESTS)
from ui import CENTER_X, dim_screen, draw_panel, draw_wrapped
from utils import draw_text


def pet_level(xp):
    return sum(xp >= need for need, _ in PET_LEVELS)


def new_quest(exclude=()):
    key = random.choice([k for k in QUESTS if k not in exclude])
    return {"id": key, "done": 0}


def quest_progress(profile, event, amount=1):
    """Двигает задания с этим событием; возвращает сообщения о выполненных."""
    titles = []
    for i, quest in enumerate(profile.quests):
        title, need, reward, kind = QUESTS[quest["id"]]
        if kind != event:
            continue
        quest["done"] += amount
        if quest["done"] >= need:
            profile.coins += reward
            titles.append(f"Задание выполнено: {title} (+{reward})")
            profile.quests[i] = new_quest([q["id"] for q in profile.quests])
    return titles


def open_chest(profile):
    """Выдает награду из сундука и возвращает ее описание."""
    locked = [("paint", k, v) for k, v in PAINTS.items() if v[2] and k not in profile.unlocked]
    locked += [("trail", k, v) for k, v in TRAILS.items() if v[2] and k not in profile.unlocked]
    roll = random.random()
    if locked and roll < 0.55:
        kind, key, info = random.choice(locked)
        profile.unlocked.append(key)
        text = f"Новая {'окраска' if kind == 'paint' else 'искра шлейфа'}: {info[0]}!"
    elif roll < 0.75:
        profile.pet_xp += 150
        text = "Лакомство для питомца: +150 опыта"
    else:
        coins = random.randint(200, 500)
        profile.coins += coins
        text = f"Горсть сокровищ: +{coins} монет"
    profile.save()
    return text


def _confirm(event):
    return ((event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)
            or (event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)))


class Chest:
    """Окно сундука в перерыве: щелчок открывает, второй щелчок закрывает."""

    def __init__(self, profile):
        self.profile = profile
        self.reward = None
        self.frame = 0
        self.closed = False

    def handle_event(self, event):
        if self.frame < 40 or not _confirm(event):
            return
        if self.reward is None:
            self.reward, self.frame = open_chest(self.profile), 10
        else:
            self.closed = True

    def draw(self, screen):
        self.frame += 1
        dim_screen(screen, 238)
        x, y = CENTER_X, 370
        if self.reward:
            for i in range(14):
                a = self.frame * 0.02 + i * math.tau / 14
                pygame.draw.line(screen, (255, 215, 90), (x + 40 * math.cos(a), y - 30 + 40 * math.sin(a)),
                                 (x + 190 * math.cos(a), y - 30 + 190 * math.sin(a)), 3)
        else:
            y += int(4 * math.sin(self.frame * 0.2))
        lid = -50 if self.reward else 0
        pygame.draw.rect(screen, (140, 85, 35), (x - 80, y - 20, 160, 90), border_radius=8)
        pygame.draw.rect(screen, (175, 110, 45), (x - 86, y - 60 + lid, 172, 46), border_radius=18)
        for dx in (-55, 45):
            pygame.draw.rect(screen, (255, 205, 60), (x + dx, y - 20, 10, 90))
            pygame.draw.rect(screen, (255, 205, 60), (x + dx, y - 60 + lid, 10, 46))
        pygame.draw.rect(screen, (255, 225, 90), (x - 14, y - 20, 28, 32), border_radius=5)
        draw_text(screen, "СУНДУК БОССА", 46, (255, 225, 90), (CENTER_X, 170), "center", True)
        draw_text(screen, self.reward or "Нажмите, чтобы открыть", 28, (255, 255, 255),
                  (CENTER_X, 500), "center", True)


STORY = [
    ("Тревога! Пришельцы у самой Земли.", "Матка уже шлет свои отряды.", "Пилот, ты наша первая линия обороны!"),
    ("Враг отступил в пояс астероидов.", "Здесь его ждет тяжелый Крейсер.", "Берегись каменных дождей!"),
    ("Туманность Ориона прячет секрет.", "Древний Страж охраняет проход.", "Ионные бури заряжают твою ульту."),
    ("Мы на рубеже Империи.", "Дредноут поднял свои флаги.", "Покажи им, кто здесь главный!"),
    ("Болота Ксеноса кишат жизнью.", "Где-то в спорах растет Улей.", "Выжги гнездо, пока не поздно!"),
    ("Мертвая зона. Тишина и обломки.", "Боевая станция еще жива.", "Ищи контейнеры среди кораблей."),
    ("Ледяные кольца. Корабль скользит.", "Ледяной Титан проснулся.", "Маневрируй заранее!"),
    ("Весь флот вторжения перед тобой.", "Флагман ведет армаду.", "Отступать некуда!"),
    ("Черная дыра тянет всё к себе.", "Повелитель ждет на краю.", "Держись подальше от центра!"),
    ("Вот она, Родина пришельцев.", "Император лично принял бой.", "Закончи эту войну, пилот!"),
]


class Story:
    """Комикс из трех кадров перед новым миром."""

    def __init__(self, renderer, world, ship):
        self.world = world
        self.frame = 0
        self.closed = False
        info = WORLDS[world]
        boss = renderer.alien_images[info["boss"]]
        scale = min(1.0, 250 / boss.get_width())
        self.images = [None, pygame.transform.smoothscale_by(boss, scale),
                       pygame.transform.smoothscale_by(renderer.ship_images[ship], 2.2)]
        self.boss_name = ALIEN_TYPES[info["boss"]]["name"]

    def handle_event(self, event):
        if self.frame > 45 and _confirm(event):
            self.closed = True

    def draw(self, screen):
        self.frame += 1
        world = WORLDS[self.world]
        dim_screen(screen, 210)
        draw_text(screen, f"МИР {self.world + 1}: {world['name'].upper()}", 44, (255, 225, 110),
                  (CENTER_X, 80), "center", True)
        for i in range(3):
            if self.frame < i * 40:
                break
            rect = pygame.Rect(70 + i * 390, 150, 360, 420)
            draw_panel(screen, rect, (235, 235, 255), tuple(min(255, c + 14) for c in world["bg"]))
            cx, cy = rect.centerx, rect.y + 170
            if i == 0:
                planet = world["planet"]
                pygame.draw.circle(screen, planet["color"], (cx, cy), 100)
                pygame.draw.circle(screen, planet["accent"], (cx - 30, cy - 30), 26)
                pygame.draw.circle(screen, planet["accent"], (cx + 35, cy + 25), 15)
                if planet.get("ring"):
                    pygame.draw.ellipse(screen, planet["accent"], (cx - 150, cy - 30, 300, 60), 4)
            else:
                image = self.images[i]
                screen.blit(image, image.get_rect(center=(cx, cy)))
            if i == 1:
                draw_text(screen, self.boss_name, 26, (255, 100, 90), (cx, rect.y + 36), "center", True)
            draw_wrapped(screen, STORY[self.world][i], 22, (255, 255, 255), (rect.x + 24, rect.y + 320),
                         rect.width - 48)
        if self.frame > 90:
            draw_text(screen, "Enter или щелчок — в бой!", 22, (190, 200, 235),
                      (CENTER_X, SCREEN_HEIGHT - 60), "center")
