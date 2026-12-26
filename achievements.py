"""Достижения: проверяются по снимку мира, поэтому работают и у клиента сетевой игры."""
from settings import ACHIEVEMENTS


class AchievementTracker:
    """Следит за одним забегом локального игрока."""

    def __init__(self, profile, index=0):
        self.profile = profile
        self.index = index
        self.grazes = 0

    def update(self, snap):
        """Возвращает названия только что открытых достижений."""
        if self.index >= len(snap["p"]):
            return []
        player = snap["p"][self.index]
        got = set()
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

        titles = []
        for key in ACHIEVEMENTS:
            if key in got and key not in self.profile.achievements:
                title, _, reward = ACHIEVEMENTS[key]
                self.profile.achievements.append(key)
                self.profile.coins += reward
                titles.append(f"Достижение: {title} (+{reward})")
        if titles:
            self.profile.save()
        return titles
