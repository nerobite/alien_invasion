"""Достижения: проверяются по снимку мира, поэтому работают и у клиента сетевой игры."""
from extras import quest_progress
from settings import ACHIEVEMENTS


class AchievementTracker:
    """Следит за одним забегом локального игрока."""

    def __init__(self, profile, index=0):
        self.profile = profile
        self.index = index
        self.grazes = 0
        self.coins = 0
        self.chests = 0          # сундуки боссов, ждущие открытия

    def _progress(self, snap, player):
        """Задания, опыт питомца и сундуки."""
        profile, titles = self.profile, []
        for ev in snap["ev"]:
            if ev[0] == "k" and ev[1] == self.index:
                profile.pet_xp += 1
                titles += quest_progress(profile, "kill") + quest_progress(profile, "kill_" + ev[2])
            elif ev[0] == "gz" and ev[3] == self.index:
                titles += quest_progress(profile, "graze")
            elif ev[0] == "pk" and ev[5] == self.index:
                titles += quest_progress(profile, "box")
            elif ev[0] == "wc":
                titles += quest_progress(profile, "level")
            elif ev[0] == "bd":
                self.chests += 1
        if player[8] > self.coins:
            titles += quest_progress(profile, "coins", player[8] - self.coins)
        self.coins = player[8]
        return titles

    def update(self, snap):
        """Возвращает названия только что открытых достижений."""
        if self.index >= len(snap["p"]):
            return []
        player = snap["p"][self.index]
        got = set()
        quests = self._progress(snap, player)
        for ev in snap["ev"]:
            if ev[0] == "gz" and ev[3] == self.index:
                self.grazes += 1
            elif ev[0] == "el" and ev[1] == self.index:
                got.add("elite")
            elif ev[0] == "bd":
                got.add("boss")
            elif ev[0] == "es":
                got.add("escort")
        kills, effects = player[10], player[14]
        if kills >= 1:
            got.add("first_blood")
        if kills >= 300:
            got.add("ace")
        if "frenzy" in effects:
            got.add("frenzy")
        if self.grazes >= 25:
            got.add("graze")
        ranks = snap.get("rk") or []
        if self.index < len(ranks) and ranks[self.index] == "S":
            got.add("rank_s")

        titles = quests
        for key in ACHIEVEMENTS:
            if key in got and key not in self.profile.achievements:
                title, _, reward = ACHIEVEMENTS[key]
                self.profile.achievements.append(key)
                self.profile.coins += reward
                titles.append(f"Достижение: {title} (+{reward})")
        if titles:
            self.profile.save()
        return titles
