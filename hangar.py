"""Ангар: окраска, шлейф, имя пилота и питомец."""
import math

import pygame

from button import Button, TextInput
from extras import pet_level
from settings import PAINTS, TRAILS, PET_LEVELS, SCREEN_HEIGHT, compute_stats
from ui import CENTER_X, draw_panel
from utils import draw_text

LETTERS = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
NAME_CHARS = LETTERS + LETTERS.upper() + "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_"


class HangarScene:
    def __init__(self, app, back):
        self.app = app
        self.back = back          # функция, создающая предыдущий экран
        profile = app.profile
        pygame.mouse.set_visible(True)
        self.name = TextInput((470, 130, 340, 48), profile.pilot_name, NAME_CHARS, 12)
        self.paints = [(k, Button((470 + i * 126, 230, 116, 44), v[0], 16, (60, 70, 120)))
                       for i, (k, v) in enumerate(PAINTS.items())]
        self.trails = [(k, Button((470 + i * 126, 330, 116, 44), v[0], 16, (60, 70, 120)))
                       for i, (k, v) in enumerate(TRAILS.items())]
        self.back_button = Button((CENTER_X - 100, SCREEN_HEIGHT - 80, 200, 50), "Назад", 26, (150, 50, 50))

    def on_resume(self):
        pass

    def on_exit(self):
        self.app.profile.pilot_name = self.name.text.strip() or "Пилот"
        self.app.profile.save()

    def handle_event(self, event):
        profile = self.app.profile
        if self.back_button.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            self.app.sound.play("click")
            self.app.switch(self.back())
            return
        self.name.handle_event(event)
        for attr, table, buttons in (("paint", PAINTS, self.paints), ("trail", TRAILS, self.trails)):
            for key, button in buttons:
                if button.clicked(event) and (not table[key][2] or key in profile.unlocked):
                    setattr(profile, attr, key)
                    self.app.sound.play("click")

    def update(self):
        self.app.starfield.update()

    def draw(self, screen):
        app, profile = self.app, self.app.profile
        app.renderer.draw_background(screen, 0)
        app.starfield.draw(screen)
        draw_panel(screen, pygame.Rect(60, 40, 1160, 580))
        draw_text(screen, "АНГАР", 42, (120, 200, 255), (CENTER_X, 76), "center", True)
        stats = compute_stats(profile.loadout())
        ship = app.renderer.painted(app.renderer.armed_ship(profile.ship, profile.weapon, stats["guns"]),
                                    profile.paint)
        big = pygame.transform.smoothscale_by(ship, 3)
        center = (260, 270)
        t = pygame.time.get_ticks() / 1000
        for i in range(14):
            color = app.renderer.trail_color(profile.trail, i + int(t * 20))
            if color:
                pygame.draw.circle(screen, color, (center[0] + int(8 * math.sin(t * 6 + i)),
                                                   center[1] + big.get_height() // 2 + i * 9),
                                   max(2, 9 - i // 2))
        screen.blit(big, big.get_rect(center=center))
        draw_text(screen, "Имя пилота", 20, (200, 200, 255), (470, 104), bold=True)
        self.name.draw(screen)
        for title, y, attr, table, buttons in (("Окраска", 202, "paint", PAINTS, self.paints),
                                               ("Шлейф", 302, "trail", TRAILS, self.trails)):
            draw_text(screen, title + "  (редкие — из сундуков боссов)", 20, (200, 200, 255),
                      (470, y), bold=True)
            for key, button in buttons:
                button.enabled = not table[key][2] or key in profile.unlocked
                button.text = table[key][0] if button.enabled else "? из сундука"
                button.draw(screen)
                if key == getattr(profile, attr):
                    pygame.draw.rect(screen, (255, 215, 60), button.rect, 3, border_radius=8)
        level = pet_level(profile.pet_xp)
        draw_text(screen, f"Питомец-дрон «Искра» — уровень {level} из {len(PET_LEVELS)}", 24,
                  (110, 255, 200), (470, 412), bold=True)
        for i, (need, text) in enumerate(PET_LEVELS):
            draw_text(screen, f"{i + 1}. {text}" + ("" if i < level else f"  (с {need} опыта)"), 18,
                      (230, 255, 240) if i < level else (130, 140, 170), (470, 446 + i * 26))
        draw_text(screen, f"Опыт: {profile.pet_xp} (1 сбитый враг = 1)", 18, (200, 200, 220), (470, 584))
        app.renderer.draw_pet(screen, 260 + int(90 * math.cos(t)), 470 + int(12 * math.sin(t * 3)), level)
        self.back_button.draw(screen)
