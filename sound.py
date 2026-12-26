"""Процедурный генератор звуковых эффектов и фоновой космической музыки.

Не требует внешних аудиофайлов и сторонних библиотек (только стандартный
модуль array + pygame.mixer). Безопасно отключается, если аудиоустройство
недоступно (например, в headless-тестах).
"""
from array import array
import math
import random
import threading

import pygame

SAMPLE_RATE = 22050
TWO_PI = 2.0 * math.pi


def _clamp16(value):
    v = int(value * 32767)
    return -32768 if v < -32768 else (32767 if v > 32767 else v)


def _make_sound(samples):
    buf = array("h", (_clamp16(s) for s in samples))
    return pygame.mixer.Sound(buffer=buf)


def _sweep(duration, f0, f1, wave="sine", vol=0.35, decay=1.0, noise=0.0):
    """Частотный свип с огибающей затухания и примесью шума."""
    n = int(SAMPLE_RATE * duration)
    rng = random.Random(int(f0 * 100 + f1))
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        freq = f0 + (f1 - f0) * (t ** 0.7)
        phase += TWO_PI * freq / SAMPLE_RATE
        if wave == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave == "saw":
            s = 2.0 * ((phase / TWO_PI) % 1.0) - 1.0
        elif wave == "tri":
            p = (phase / TWO_PI) % 1.0
            s = 4.0 * abs(p - 0.5) - 1.0
        else:
            s = math.sin(phase)
        if noise:
            s = s * (1.0 - noise) + rng.uniform(-1.0, 1.0) * noise
        attack = min(1.0, i / max(1, int(SAMPLE_RATE * 0.004)))
        env = ((1.0 - t) ** decay) * attack
        out.append(s * env * vol)
    return _make_sound(out)


def _noise_burst(duration, vol=0.45, decay=1.8, lp=0.25, tone=0.0):
    """Отфильтрованный шум (взрывы, пуск ракет, ударные волны)."""
    n = int(SAMPLE_RATE * duration)
    rng = random.Random(int(duration * 10000 + lp * 100))
    out = []
    prev = 0.0
    phase = 0.0
    for i in range(n):
        t = i / n
        raw = rng.uniform(-1.0, 1.0)
        prev = prev + lp * (raw - prev)
        s = prev
        if tone > 0:
            freq = tone * (1.0 - 0.65 * t)
            phase += TWO_PI * freq / SAMPLE_RATE
            s = s * 0.65 + math.sin(phase) * 0.35
        attack = min(1.0, i / max(1, int(SAMPLE_RATE * 0.005)))
        env = ((1.0 - t) ** decay) * attack
        out.append(s * env * vol)
    return _make_sound(out)


def _arpeggio(notes, note_dur=0.065, wave="tri", vol=0.32):
    """Последовательность нот (монеты, бонусы, комбо, победа)."""
    n_note = int(SAMPLE_RATE * note_dur)
    out = []
    for freq in notes:
        phase = 0.0
        for i in range(n_note):
            t = i / n_note
            phase += TWO_PI * freq / SAMPLE_RATE
            if wave == "square":
                s = 0.6 if math.sin(phase) >= 0 else -0.6
            elif wave == "tri":
                p = (phase / TWO_PI) % 1.0
                s = 4.0 * abs(p - 0.5) - 1.0
            else:
                s = math.sin(phase)
            attack = min(1.0, i / max(1, int(SAMPLE_RATE * 0.005)))
            env = ((1.0 - t) ** 1.1) * attack
            out.append(s * env * vol)
    return _make_sound(out)


def _make_music_loop(beat=0.0, pulse=0.0, pitch=1.0):
    """Спокойная мелодия на 32 секунды: мягкие аккорды и редкие ноты.
    beat — громкость глухого удара, pulse — громкость баса (для боя и боссов)."""
    # До мажор — ля минор — фа — соль, по два раза с разными мелодиями
    chords = [(130.8, 164.8, 196.0), (110.0, 130.8, 164.8), (87.3, 110.0, 130.8), (98.0, 123.5, 146.8)]
    melody = [(523, 0, 659, 0), (440, 0, 523, 0), (349, 0, 440, 523), (392, 0, 494, 0),
              (659, 0, 784, 659), (523, 0, 440, 0), (440, 0, 523, 0), (587, 0, 494, 0)]
    bar = int(SAMPLE_RATE * 4.0)
    note = bar // 4
    buf = array("h", [0]) * (bar * len(melody))
    sin = math.sin
    for n, notes in enumerate(melody):
        chord = [TWO_PI * f * pitch / SAMPLE_RATE for f in chords[n % 4]]
        a1, a2, a3 = chord
        for i in range(bar):
            swell = min(1.0, i / (bar * 0.2), (bar - i) / (bar * 0.2))
            s = (sin(a1 * i) + sin(a2 * i) + sin(a3 * i)) * 0.035 * swell
            f = notes[i // note]
            if f:
                j = i % note
                env = min(1.0, j / 500.0) * (1.0 - j / note) ** 2
                s += sin(TWO_PI * f * pitch * j / SAMPLE_RATE) * env * 0.07
            if beat or pulse:
                j = i % (note // 2)
                if pulse:
                    s += sin(a1 * 0.5 * j) * (1.0 - j / (note // 2)) ** 2 * min(1.0, j / 200.0) * pulse
                if beat and (i // (note // 2)) % 2 == 0 and j < 2500:
                    s += sin(TWO_PI * 70.0 * j / SAMPLE_RATE) * (1.0 - j / 2500.0) ** 2 * beat
            buf[n * bar + i] = _clamp16(s)
    return pygame.mixer.Sound(buffer=buf)


class SoundManager:
    """Хранит и воспроизводит процедурные звуки и фоновую музыку."""

    # Минимальный интервал (мс) между повторными проигрываниями одного звука
    COOLDOWNS = {
        "shoot_blaster": 55,
        "shoot_laser": 45,
        "shoot_plasma": 90,
        "shoot_rockets": 90,
        "hit": 35,
        "coin": 40,
        "explosion_small": 45,
        "splash": 60,
    }

    def __init__(self, sfx_enabled=True, music_enabled=True):
        self.available = False
        self.sfx_enabled = sfx_enabled
        self.music_enabled = music_enabled
        self.sounds = {}
        self.music = None
        self.music_channel = None
        self._last_play = {}

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(1)
            self.music_channel = pygame.mixer.Channel(0)
            self._build_sounds()
            self.available = True
            if self.music_enabled:
                self.start_music()
        except pygame.error:
            self.available = False

    def _build_sounds(self):
        self.sounds = {
            "shoot_blaster": _sweep(0.09, 780, 240, "square", vol=0.20, decay=1.4),
            "shoot_laser": _sweep(0.06, 1550, 620, "saw", vol=0.14, decay=1.6),
            "shoot_plasma": _sweep(0.16, 420, 110, "sine", vol=0.30, decay=1.2, noise=0.12),
            "shoot_rockets": _noise_burst(0.18, vol=0.26, decay=1.4, lp=0.35, tone=220),
            "hit": _sweep(0.04, 340, 170, "tri", vol=0.16, decay=2.0),
            "crit": _arpeggio([880, 1320], 0.04, "tri", vol=0.24),
            "explosion_small": _noise_burst(0.18, vol=0.30, decay=1.7, lp=0.30, tone=130),
            "explosion_big": _noise_burst(0.32, vol=0.40, decay=1.5, lp=0.20, tone=90),
            "explosion_boss": _noise_burst(0.75, vol=0.55, decay=1.3, lp=0.14, tone=65),
            "splash": _noise_burst(0.16, vol=0.26, decay=1.6, lp=0.26, tone=150),
            "coin": _arpeggio([987, 1318], 0.045, "sine", vol=0.22),
            "pickup_good": _arpeggio([523, 659, 784, 1046], 0.055, "tri", vol=0.28),
            "pickup_bad": _arpeggio([340, 290, 220, 160], 0.075, "saw", vol=0.25),
            "hurt": _noise_burst(0.22, vol=0.42, decay=1.5, lp=0.25, tone=120),
            "dash": _sweep(0.14, 240, 920, "sine", vol=0.26, decay=1.5, noise=0.30),
            "ult": _arpeggio([261, 392, 523, 784, 1046], 0.06, "saw", vol=0.32),
            "laser_warn": _sweep(0.28, 420, 880, "sine", vol=0.20, decay=0.6),
            "laser_fire": _noise_burst(0.45, vol=0.38, decay=1.0, lp=0.45, tone=300),
            "boss_siren": _arpeggio([320, 480, 320, 480], 0.14, "saw", vol=0.26),
            "boss_phase": _sweep(0.42, 160, 620, "saw", vol=0.34, decay=0.9, noise=0.2),
            "wave_clear": _arpeggio([523, 659, 784, 1046], 0.09, "tri", vol=0.30),
            "combo_up": _arpeggio([660, 880, 1100], 0.04, "sine", vol=0.22),
            "lightning": _noise_burst(0.10, vol=0.22, decay=2.0, lp=0.7, tone=900),
            "click": _sweep(0.04, 620, 420, "tri", vol=0.18, decay=2.0),
            "buy": _arpeggio([587, 880, 1174], 0.055, "tri", vol=0.26),
        }
        self.tracks = {
            "main": _make_music_loop(),
        }
        # Боевые треки досчитываются в фоне, чтобы игра запускалась быстрее
        threading.Thread(target=self._build_battle_music, daemon=True).start()
        self.track = "main"
        self.music = self.tracks[self.track]

    def _build_battle_music(self):
        try:
            self.tracks["battle"] = _make_music_loop(beat=0.09, pulse=0.07)
            self.tracks["boss"] = _make_music_loop(beat=0.16, pulse=0.10, pitch=0.75)
        except pygame.error:
            pass      # игру закрыли раньше, чем досчиталась музыка

    def start_music(self):
        if self.available and self.music_enabled and self.music and self.music_channel:
            if not self.music_channel.get_busy():
                self.music_channel.set_volume(0.45)
                self.music_channel.play(self.music, loops=-1)

    def set_track(self, name):
        """Переключает музыку: меню/бой/босс/овердрайв."""
        if not self.available or name == self.track or name not in self.tracks:
            return
        self.track = name
        self.music = self.tracks[name]
        if self.music_enabled and self.music_channel:
            self.music_channel.play(self.music, loops=-1, fade_ms=1500)
            self.music_channel.set_volume(0.45)

    def stop_music(self):
        if self.available and self.music_channel:
            self.music_channel.stop()

    def set_sfx(self, enabled):
        self.sfx_enabled = bool(enabled)

    def set_music(self, enabled):
        self.music_enabled = bool(enabled)
        if self.music_enabled:
            self.start_music()
        else:
            self.stop_music()

    def play(self, name, volume=1.0):
        if not (self.available and self.sfx_enabled):
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        now = pygame.time.get_ticks()
        cd = self.COOLDOWNS.get(name, 0)
        if cd and now - self._last_play.get(name, -9999) < cd:
            return
        self._last_play[name] = now
        snd.set_volume(max(0.0, min(1.0, volume)))
        snd.play()
