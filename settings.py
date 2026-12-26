"""Константы и таблицы баланса игры Alien Invasion."""

# Логическое разрешение. Вся игра считается в нем, а на реальный экран
# картинка масштабируется (pygame.SCALED) — поэтому у обоих игроков
# в сетевой игре одинаковое поле, независимо от их мониторов.
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
BG_COLOR = (0, 0, 0)

# Сеть
NET_PORT = 50555          # TCP: игровой обмен
DISCOVERY_PORT = 50556    # UDP: поиск игр в локальной сети
PROTOCOL_VERSION = 5

# Игроки
PLAYER_COLORS = [(90, 200, 255), (255, 170, 60)]
PLAYER_NAMES = ["Игрок 1", "Игрок 2"]
# Корабль может летать только в нижней части экрана
SHIP_MIN_Y = int(SCREEN_HEIGHT * 0.45)

# Комбо-система (серия убийств)
COMBO_WINDOW = 220        # кадров (3.6 с) до сброса серии
# (минимум убийств в серии, множитель очков/монет, цвет)
COMBO_TIERS = [
    (0, 1, (180, 200, 220)),
    (5, 2, (90, 230, 255)),
    (12, 3, (120, 255, 140)),
    (22, 4, (255, 215, 60)),
    (35, 5, (255, 95, 70)),
]

# Спрайты крупнее игрового прямоугольника (только картинка, хитбоксы те же)
SHIP_VIS = 1.25
ALIEN_VIS = 1.15

# Расположение стволов: (смещение по x, угол отклонения в градусах)
GUN_LAYOUTS = {
    1: [(0, 0)],
    2: [(-12, 0), (12, 0)],
    3: [(-15, -6), (0, 0), (15, 6)],
    4: [(-19, -9), (-7, -2), (7, 2), (19, 9)],
    5: [(-21, -13), (-11, -6), (0, 0), (11, 6), (21, 13)],
    6: [(-24, -16), (-15, -9), (-6, -2), (6, 2), (15, 9), (24, 16)],
}
MAX_GUNS = 6

# Формация пришельцев
FORMATION_TOP = 95
SLOT_W, SLOT_H = 76, 50
FLEET_DROP = 14

# ------------------------------------------------------------------ баланс
COIN_FALLOFF = 0.015      # на сколько с каждым уровнем дешевеет награда
COIN_MIN_RATE = 0.55      # но не ниже этой доли
HP_GROWTH = 0.1           # прирост здоровья врагов за уровень
HP_GROWTH_SQ = 0.0025      # ускорение роста (ощущается с середины игры)
DAMAGE_GROWTH = 0.055      # прирост урона врагов за уровень
COOP_HP = 0.8             # добавка к здоровью врагов за второго игрока
ARMOR_STEP, ARMOR_MAX = 0.04, 0.6   # броня за уровень улучшения и потолок
HULL_STEP = 15            # прочность за уровень улучшения
REGEN_STEP = 0.4          # здоровья в секунду за уровень ремонтных дронов
PET_REPAIR = 0.3          # здоровья в секунду чинит питомец
DAMAGE_STEP = 0.15        # урон за уровень улучшения оружия

# ------------------------------------------------------------------ миры
# Каждый мир — LEVELS_PER_WORLD уровней, последний из них — босс мира.
# hazard — уникальная механика среды; planet — декор фона (pos, radius, color, ring).
LEVELS_PER_WORLD = 10
WORLDS = [
    dict(name="Орбита Земли", bg=(3, 6, 20), nebula=[(40, 85, 195), (25, 60, 140), (70, 130, 210)],
         enemies={"scout": 10, "soldier": 5, "kamikaze": 3, "tank": 2},
         boss="mothership", meteors=0.5,
         hazard=None, hazard_desc="Чистый космос — идеальные условия для боя",
         planet=dict(pos=(1040, 210), r=110, color=(45, 120, 210), accent=(90, 195, 130), ring=False)),
    dict(name="Пояс астероидов", bg=(14, 8, 5), nebula=[(165, 95, 45), (105, 60, 32), (190, 130, 60)],
         enemies={"scout": 6, "bomber": 4, "soldier": 5, "tank": 3},
         boss="cruiser", meteors=2.5,
         hazard="meteor_storm", hazard_desc="Метеоритные дожди — сносят и врагов, и игроков",
         planet=dict(pos=(210, 190), r=85, color=(150, 95, 60), accent=(210, 145, 90), ring=True)),
    dict(name="Туманность Ориона", bg=(14, 3, 22), nebula=[(185, 50, 205), (85, 35, 175), (220, 80, 160)],
         enemies={"soldier": 4, "splitter": 4, "sniper": 4, "kamikaze": 4},
         boss="guardian", meteors=0.8,
         hazard="ion_storm", hazard_desc="Ионные бури — заряд ульты копится на 35% быстрее",
         planet=dict(pos=(980, 520), r=130, color=(150, 50, 190), accent=(255, 120, 220), ring=True)),
    dict(name="Имперский рубеж", bg=(5, 5, 12), nebula=[(80, 95, 135), (140, 45, 50), (50, 70, 110)],
         enemies={"tie": 10, "dagger": 5, "twin": 4, "soldier": 3},
         boss="dreadnought", meteors=0.6,
         hazard="reinforcements", hazard_desc="Элитные патрули — чаще пролетают золотые конвои",
         planet=dict(pos=(250, 230), r=95, color=(95, 105, 125), accent=(180, 70, 70), ring=False)),
    dict(name="Болота Ксеноса", bg=(4, 15, 6), nebula=[(75, 165, 45), (145, 175, 35), (30, 120, 70)],
         enemies={"scout": 6, "splitter": 5, "kamikaze": 5, "bomber": 3},
         boss="hive", meteors=0.8,
         hazard="spores", hazard_desc="Биосфера Ксеноса — +15% монет с врагов",
         planet=dict(pos=(1060, 240), r=105, color=(65, 145, 60), accent=(165, 220, 70), ring=False)),
    dict(name="Мертвая зона", bg=(7, 7, 10), nebula=[(100, 100, 115), (65, 135, 85), (70, 70, 95)],
         enemies={"tie": 8, "dagger": 6, "twin": 5, "sniper": 4},
         boss="battle_station", meteors=1.0,
         hazard="wreckage", hazard_desc="Кладбище кораблей — вдвое больше обломков и контейнеров",
         planet=dict(pos=(220, 510), r=90, color=(80, 90, 95), accent=(120, 180, 130), ring=False)),
    dict(name="Ледяные кольца", bg=(3, 10, 22), nebula=[(120, 200, 250), (65, 125, 200), (170, 230, 255)],
         enemies={"sniper": 5, "soldier": 5, "tank": 4, "splitter": 3},
         boss="frost", meteors=2.0,
         hazard="ice_drift", hazard_desc="Ледяная инерция — корабль слегка скользит при манёврах",
         planet=dict(pos=(1010, 200), r=115, color=(130, 205, 245), accent=(220, 245, 255), ring=True)),
    dict(name="Флот вторжения", bg=(12, 4, 5), nebula=[(175, 55, 45), (90, 85, 135), (210, 100, 50)],
         enemies={"tie": 6, "dagger": 6, "twin": 6, "bomber": 4, "tank": 3},
         boss="flagship", meteors=1.0,
         hazard="barrage", hazard_desc="Плотный огонь — враги агрессивнее, но дают +20% монет",
         planet=dict(pos=(230, 200), r=100, color=(165, 55, 45), accent=(245, 135, 70), ring=True)),
    dict(name="Горизонт событий", bg=(8, 0, 14), nebula=[(130, 35, 165), (225, 105, 45), (90, 20, 140)],
         enemies={"kamikaze": 5, "sniper": 5, "splitter": 5, "dagger": 4, "tank": 4},
         boss="overlord", meteors=1.5,
         hazard="gravity", hazard_desc="Гравитационные импульсы — периодически тянет к центру",
         planet=dict(pos=(640, 280), r=78, color=(12, 4, 20), accent=(255, 130, 55), ring=True, blackhole=True)),
    dict(name="Родина пришельцев", bg=(3, 15, 8), nebula=[(35, 175, 85), (145, 165, 35), (60, 210, 130)],
         enemies={"soldier": 3, "sniper": 3, "bomber": 3, "splitter": 3, "tank": 3,
                  "kamikaze": 3, "tie": 3, "dagger": 3, "twin": 3},
         boss="emperor", meteors=1.2,
         hazard="overcharge", hazard_desc="Энергетическое ядро — +25% монет и ускоренный заряд ульты",
         planet=dict(pos=(640, 210), r=140, color=(40, 145, 75), accent=(180, 255, 110), ring=True)),
]

# ------------------------------------------------------------------ сложность
# hp/damage/fire/speed — множители для пришельцев, coins — для награды.
DIFFICULTIES = {
    "easy": dict(name="Лёгкий", hp=0.7, damage=0.6, fire=0.7, speed=0.85, coins=0.9,
                 color=(90, 220, 120)),
    "normal": dict(name="Нормальный", hp=1.0, damage=1.0, fire=1.0, speed=1.0, coins=1.0,
                   color=(120, 180, 255)),
    "hard": dict(name="Сложный", hp=1.6, damage=1.5, fire=1.5, speed=1.15, coins=1.4,
                 color=(255, 170, 60)),
    "nightmare": dict(name="Кошмар", hp=2.5, damage=2.4, fire=2.0, speed=1.3, coins=1.5,
                      color=(255, 70, 70)),
}
DIFFICULTY_ORDER = ["easy", "normal", "hard", "nightmare"]

# ------------------------------------------------------------------ пришельцы
#   hp      — базовое здоровье (растет с уровнем)
#   points  — очки, coins — монеты за уничтожение
#   shoot   — вероятность выстрела за кадр
#   gun     — (прицел: "down" прямо вниз / "aim" в игрока, вид снаряда, скорость, урон)
#   dive    — время от времени срывается из строя и пикирует на игрока
#   ram     — урон кораблю игрока при таране
ALIEN_TYPES = {
    "scout": dict(name="Разведчик", image="alien_scout.png", size=(40, 30),
                  hp=1, points=10, coins=1, shoot=0.0, ram=30),
    "soldier": dict(name="Солдат", image="alien_soldier.png", size=(44, 34),
                    hp=3, points=25, coins=2, shoot=0.0022, gun=("down", "o", 4.5, 10), ram=30),
    "kamikaze": dict(name="Камикадзе", image="alien_kamikaze.png", size=(36, 34),
                     hp=2, points=30, coins=3, shoot=0.0, dive=True, ram=40),
    "tank": dict(name="Танк", image="alien_tank.png", size=(60, 40),
                 hp=8, points=60, coins=5, shoot=0.0012, gun=("aim", "b", 3.5, 18), ram=45),
    "bomber": dict(name="Бомбардировщик", image="alien_bomber.png", size=(64, 34),
                   hp=5, points=45, coins=4, shoot=0.0018, gun=("down", "k", 2.6, 24), ram=40),
    "sniper": dict(name="Снайпер", image="alien_sniper.png", size=(34, 44),
                   hp=3, points=40, coins=4, shoot=0.0014, gun=("aim", "s", 8.0, 14), ram=30),
    "splitter": dict(name="Делитель", image="alien_splitter.png", size=(46, 32),
                     hp=4, points=35, coins=3, shoot=0.0, ram=35),
    "mini": dict(name="Осколок", image="alien_mini.png", size=(24, 20),
                 hp=1, points=5, coins=1, shoot=0.0, ram=20),
    "ufo": dict(name="Золотой конвой", image="alien_ufo.png", size=(56, 28),
                hp=5, points=250, coins=22, shoot=0.0, ram=15),
    # Корабли в духе «Звездных войн»
    "tie": dict(name="Шестигранник", image="alien_tie.png", size=(46, 40),
                hp=2, points=20, coins=2, shoot=0.0028, gun=("down", "g", 6.5, 9), ram=30),
    "dagger": dict(name="Кинжал", image="alien_dagger.png", size=(50, 42),
                   hp=3, points=35, coins=3, shoot=0.0022, gun=("aim", "g", 6.5, 10),
                   dive=True, ram=35),
    "twin": dict(name="Близнец", image="alien_twin.png", size=(58, 42),
                 hp=6, points=50, coins=4, shoot=0.0018, gun=("down", "k", 2.8, 22), ram=40),
    # Боссы (по одному на мир)
    "mothership": dict(name="МАТКА", image="boss_mothership.png", size=(200, 110),
                       hp=40, points=1000, coins=60, shoot=0.0, ram=35, boss=True),
    "cruiser": dict(name="КРЕЙСЕР", image="boss_cruiser.png", size=(240, 90),
                    hp=42, points=1500, coins=80, shoot=0.0, ram=35, boss=True),
    "guardian": dict(name="СТРАЖ", image="boss_guardian.png", size=(160, 160),
                     hp=45, points=2000, coins=100, shoot=0.0, ram=35, boss=True),
    "dreadnought": dict(name="ДРЕДНОУТ", image="boss_dreadnought.png", size=(260, 130),
                        hp=48, points=2500, coins=120, shoot=0.0, ram=40, boss=True),
    "hive": dict(name="УЛЕЙ", image="boss_hive.png", size=(190, 140),
                 hp=50, points=3000, coins=140, shoot=0.0, ram=35, boss=True),
    "battle_station": dict(name="БОЕВАЯ СТАНЦИЯ", image="boss_battle_station.png", size=(170, 170),
                           hp=55, points=3500, coins=160, shoot=0.0, ram=45, boss=True),
    "frost": dict(name="ЛЕДЯНОЙ ТИТАН", image="boss_frost.png", size=(180, 150),
                  hp=55, points=4000, coins=180, shoot=0.0, ram=40, boss=True),
    "flagship": dict(name="ФЛАГМАН", image="boss_flagship.png", size=(280, 120),
                     hp=58, points=4500, coins=200, shoot=0.0, ram=45, boss=True),
    "overlord": dict(name="ПОВЕЛИТЕЛЬ", image="boss_overlord.png", size=(200, 160),
                     hp=60, points=5000, coins=230, shoot=0.0, ram=45, boss=True),
    "emperor": dict(name="ИМПЕРАТОР", image="boss_emperor.png", size=(230, 140),
                    hp=65, points=6000, coins=260, shoot=0.0, ram=45, boss=True),
}

# Атаки боссов: (вид, период в кадрах, сдвиг, параметры). Виды:
#   spread — веер в игрока (n снарядов, step — радиан между ними)
#   ring   — кольцо во все стороны, поворачивается со временем (n, spin)
#   burst  — очередь прицельных выстрелов (n, gap — кадров между ними)
#   bombs  — бомбы прямо вниз из точек корпуса (points — доли ширины)
#   spawn  — выпускает пикирующих пришельцев (kind, n)
#   beam   — лазерный луч с телеграфией (warn, dur, width, dmg, color)
#   gravity_pull — гравитационный импульс к боссу (dur, force)
BOSS_ATTACKS = {
    "mothership": [("spread", 90, 0, dict(n=5, step=0.25, kind="b", speed=4, dmg=14)),
                   ("spawn", 300, 0, dict(kind="kamikaze", n=2))],
    "cruiser": [("burst", 80, 0, dict(n=3, gap=8, kind="s", speed=7.5, dmg=12)),
                ("bombs", 150, 75, dict(points=(0.18, 0.32, 0.68, 0.82), dmg=22)),
                ("beam", 280, 140, dict(warn=75, dur=50, width=42, dmg=18, color=(255, 80, 80)))],
    "guardian": [("ring", 40, 0, dict(n=10, spin=0.07, kind="o", speed=3, dmg=12)),
                 ("spawn", 360, 180, dict(kind="mini", n=3))],
    "dreadnought": [("burst", 60, 0, dict(n=4, gap=6, kind="g", speed=8, dmg=12)),
                    ("bombs", 120, 60, dict(points=(0.3, 0.5, 0.7), dmg=22)),
                    ("beam", 260, 130, dict(warn=75, dur=50, width=48, dmg=20, color=(90, 255, 110))),
                    ("spawn", 280, 140, dict(kind="tie", n=3))],
    "hive": [("spawn", 150, 0, dict(kind="mini", n=4)),
             ("spread", 70, 35, dict(n=3, step=0.3, kind="o", speed=3.5, dmg=12)),
             ("spawn", 400, 200, dict(kind="splitter", n=2))],
    "battle_station": [("ring", 55, 0, dict(n=14, spin=0.05, kind="g", speed=3.2, dmg=12)),
                       ("beam", 240, 110, dict(warn=80, dur=60, width=66, dmg=24, color=(110, 255, 120))),
                       ("spawn", 300, 150, dict(kind="dagger", n=2))],
    "frost": [("spread", 75, 0, dict(n=7, step=0.16, kind="s", speed=5, dmg=12)),
              ("ring", 120, 60, dict(n=12, spin=0.1, kind="o", speed=2.6, dmg=12)),
              ("beam", 270, 135, dict(warn=75, dur=50, width=46, dmg=18, color=(130, 230, 255)))],
    "flagship": [("burst", 70, 0, dict(n=5, gap=5, kind="g", speed=8, dmg=12)),
                 ("spread", 110, 55, dict(n=5, step=0.22, kind="b", speed=4.2, dmg=15)),
                 ("beam", 250, 125, dict(warn=70, dur=55, width=54, dmg=22, color=(255, 90, 70))),
                 ("spawn", 300, 150, dict(kind="twin", n=2))],
    "overlord": [("ring", 45, 0, dict(n=12, spin=0.13, kind="b", speed=3, dmg=14)),
                 ("spread", 90, 45, dict(n=9, step=0.12, kind="o", speed=4.5, dmg=12)),
                 ("gravity_pull", 260, 130, dict(dur=110, force=1.6)),
                 ("spawn", 330, 165, dict(kind="splitter", n=2))],
    "emperor": [("spread", 70, 0, dict(n=7, step=0.18, kind="b", speed=4.5, dmg=15)),
                ("ring", 110, 55, dict(n=12, spin=0.05, kind="o", speed=3.2, dmg=12)),
                ("beam", 230, 100, dict(warn=70, dur=55, width=60, dmg=24, color=(220, 90, 255))),
                ("gravity_pull", 340, 170, dict(dur=100, force=1.5)),
                ("spawn", 320, 160, dict(kind="kamikaze", n=2))],
}

# Авианосец — цель уровня, в обычные волны не входит
ALIEN_TYPES["carrier"] = dict(name="Носитель", image="boss_mothership.png", size=(124, 68),
                              hp=28, points=500, coins=30, shoot=0.0, ram=45)

# Цвет взрыва и осколков каждого типа врагов
ALIEN_COLORS = {
    "scout": (110, 255, 130), "soldier": (255, 215, 60), "kamikaze": (80, 220, 255),
    "tank": (180, 110, 255), "bomber": (255, 150, 60), "sniper": (90, 240, 220),
    "splitter": (255, 110, 200), "mini": (255, 150, 220), "ufo": (255, 225, 70),
    "tie": (170, 190, 215), "dagger": (255, 80, 70), "twin": (140, 170, 200),
    "carrier": (255, 130, 90),
}

# Элитные враги: особое свойство и гарантированный контейнер после гибели
ELITES = ("shield", "healer", "bomb")
ELITE_FIRST_LEVEL = 3
ELITE_CHANCE = 0.07
ELITE_MAX = 4

# Цели уровней по номеру уровня внутри мира (остальные — обычный бой)
OBJECTIVES = {3: "survive", 5: "escort", 7: "carrier", 8: "asteroids"}
OBJECTIVE_NAMES = {
    "survive": "ВЫЖИВИ!", "escort": "ЗАЩИТИ ТРАНСПОРТ",
    "carrier": "УНИЧТОЖЬ НОСИТЕЛЬ", "asteroids": "АСТЕРОИДНЫЙ КОРИДОР",
}
SURVIVE_FRAMES = 35 * FPS
ASTEROID_FRAMES = 25 * FPS

# Оценка за уровень: доля от стандартной награды сверху
RANK_BONUS = {"S": 0.5, "A": 0.2, "B": 0.0}

# Достижения: id -> (название, описание, награда в монетах)
ACHIEVEMENTS = {
    "first_blood": ("Первая кровь", "Сбить первого пришельца", 20),
    "frenzy": ("Овердрайв", "Набрать комбо x5", 150),
    "boss": ("Охотник на боссов", "Победить босса", 200),
    "elite": ("Против элиты", "Сбить элитного врага", 50),
    "rank_s": ("Без царапины", "Получить оценку S", 80),
    "graze": ("На волоске", "25 пуль впритирку за один забег", 120),
    "escort": ("Конвоир", "Сохранить транспорт", 100),
    "ace": ("Ас", "300 сбитых за один забег", 300),
}

# Ангар: id -> (название, цвет, только из сундука)
PAINTS = {
    "stock": ("Заводская", None, False),
    "red": ("Алая", (255, 120, 120), False),
    "green": ("Зеленая", (130, 255, 140), False),
    "violet": ("Лиловая", (210, 140, 255), False),
    "gold": ("Золотая", (255, 210, 60), True),
    "shadow": ("Тень", (110, 115, 150), True),
}
TRAILS = {
    "none": ("Обычный", None, False),
    "fire": ("Огонь", (255, 130, 40), False),
    "ice": ("Лед", (130, 220, 255), False),
    "rainbow": ("Радуга", "rainbow", True),
    "stars": ("Звезды", (255, 240, 140), True),
}

# Питомец: (сколько опыта нужно, что умеет на этом уровне)
PET_LEVELS = [
    (0, "Собирает монеты рядом с собой"),
    (100, "Стреляет по врагам"),
    (300, "Раз в 8 секунд сбивает вражескую пулю"),
    (700, "Стреляет вдвое чаще"),
    (1500, "Чинит корабль"),
]

# Задания: id -> (название, цель, награда, событие)
QUESTS = {
    "kamikaze": ("Сбей 30 камикадзе", 30, 150, "kill_kamikaze"),
    "scout": ("Сбей 50 разведчиков", 50, 120, "kill_scout"),
    "tank": ("Сбей 10 танков", 10, 150, "kill_tank"),
    "kills": ("Сбей 150 пришельцев", 150, 200, "kill"),
    "coins": ("Собери 400 монет", 400, 150, "coins"),
    "levels": ("Пройди 5 уровней", 5, 200, "level"),
    "graze": ("20 пуль впритирку", 20, 150, "graze"),
    "boxes": ("Подбери 6 контейнеров", 6, 120, "box"),
}

# Метеориты: (радиус, базовое здоровье, урон кораблю, очки, монеты)
METEORS = {
    1: dict(image="meteor_big.png", size=72, radius=30, hp=8, damage=40, points=20, coins=2),
    0: dict(image="meteor_small.png", size=38, radius=16, hp=3, damage=22, points=10, coins=1),
}

# Космический мусор: обломки кораблей. Если расстрелять, выпадает контейнер:
# зеленый — гарантированный бонус, фиолетовый «?» — риск (джекпот или проклятие).
WRECKS = {
    0: dict(image="wreck_hull.png", size=(70, 50), hp=6, damage=15),
    1: dict(image="wreck_wing.png", size=(60, 46), hp=4, damage=12),
}
WRECKS_PER_10S = 0.85

# good — полезный ли эффект, weight — относительная частота,
# duration — длительность в кадрах (для временных эффектов)
PICKUPS = {
    "coins": dict(name="Монеты", good=True, weight=28),
    "repair": dict(name="Ремкомплект", good=True, weight=18),
    "shield": dict(name="Щит", good=True, weight=11, duration=330),
    "overdrive": dict(name="Форсаж оружия", good=True, weight=11, duration=600),
    "power": dict(name="Усилитель урона", good=True, weight=11, duration=600),
    "weapon": dict(name="Трофейное оружие", good=True, weight=9, duration=900),
    "life": dict(name="Запасной корабль", good=True, weight=4),
    "jackpot": dict(name="ДЖЕКПОТ!", good=True, weight=0, duration=360),
    "reflect": dict(name="Эгида", good=True, weight=0, duration=360),
    "frenzy": dict(name="ОВЕРДРАЙВ", good=True, weight=0, duration=480),
    "trap": dict(name="Ловушка!", good=False, weight=8),
    "virus": dict(name="Вирус: управление наоборот", good=False, weight=6, duration=300),
    "jam": dict(name="Помехи: оружие заклинило", good=False, weight=6, duration=210),
    "radiation": dict(name="Радиация", good=False, weight=6, duration=300),
    "corrosion": dict(name="Коррозия двигателей", good=False, weight=6, duration=300),
}

# ------------------------------------------------------------------ перки забега
# Предлагаются на выбор (1 из 3) в перерыве каждые 3 уровня и после боссов.
RUN_PERKS = {
    "chain_lightning": dict(
        name="Цепная молния",
        desc="30% попаданий бьют молнией по 2 ближайшим врагам",
        color=(100, 220, 255), max_stacks=2,
    ),
    "vampirism": dict(
        name="Вампиризм",
        desc="Каждое 5-е убийство восстанавливает 8% прочности",
        color=(255, 85, 110), max_stacks=2,
    ),
    "drone": dict(
        name="Боевой дрон",
        desc="Орбитальный дрон автоматически атакует врагов рядом",
        color=(110, 255, 160), max_stacks=2,
    ),
    "ricochet": dict(
        name="Рикошет",
        desc="Снаряды отскакивают от стен и наносят +15% урона",
        color=(255, 200, 80), max_stacks=2,
    ),
    "magnet": dict(
        name="Гипермагнит",
        desc="Притягивает монеты и контейнеры издалека, +20% монет",
        color=(255, 225, 90), max_stacks=2,
    ),
    "crit": dict(
        name="Критический удар",
        desc="+20% шанс нанести двойной урон с золотой вспышкой",
        color=(255, 155, 60), max_stacks=2,
    ),
    "dash_nova": dict(
        name="Взрывной рывок",
        desc="Рывок создаёт ударную волну, сжигая пули и раня врагов",
        color=(190, 120, 255), max_stacks=1,
    ),
    "berserk": dict(
        name="Ярость",
        desc="Чем меньше здоровья, тем выше урон (до +60%)",
        color=(255, 70, 70), max_stacks=1,
    ),
    "combo_master": dict(
        name="Мастер серии",
        desc="Комбо держится на 50% дольше и быстрее растёт",
        color=(80, 240, 220), max_stacks=1,
    ),
    "nano_shield": dict(
        name="Энергощит",
        desc="В начале каждой волны даёт 4 секунды защитного щита",
        color=(120, 195, 255), max_stacks=1,
    ),
}
PERK_ORDER = list(RUN_PERKS)

# ------------------------------------------------------------------ корабли игрока
# Базовые характеристики корпуса; улучшения из магазина добавляются сверху.
SHIPS = {
    "wanderer": dict(name="Странник", desc="Надежный корабль без слабых мест",
                     ult_name="ЭМИ-волна", ult_desc="Сжигает все вражеские пули и ранит врагов",
                     dash_cd=210, price=0, image="ship_wanderer.png", size=(48, 60),
                     hp=100, speed=5.0, armor=0.0, guns=0, damage=1.0, firerate=1.0, lives=0),
    "interceptor": dict(name="Перехватчик", desc="Быстрый и скорострельный, но хрупкий",
                        ult_name="Гиперфорсаж", ult_desc="5 с огня x2, скорости x1.4 и щит 1.5 с",
                        dash_cd=140, price=600, image="ship_interceptor.png", size=(42, 58),
                        hp=80, speed=6.6, armor=0.0, guns=0, damage=0.95, firerate=1.3, lives=0),
    "assault": dict(name="Штурмовик", desc="Лишний ствол и легкая броня",
                    ult_name="Огненный шквал", ult_desc="Веерный залп из 18 пробивающих зарядов",
                    dash_cd=200, price=1400, image="ship_assault.png", size=(58, 58),
                    hp=120, speed=5.0, armor=0.05, guns=1, damage=1.0, firerate=1.0, lives=0),
    "fortress": dict(name="Крепость", desc="Медленная, но очень живучая",
                     ult_name="Эгида", ult_desc="6 с отражающего щита + ремонт 30% корпуса",
                     dash_cd=240, price=2200, image="ship_fortress.png", size=(62, 64),
                     hp=200, speed=3.9, armor=0.15, guns=0, damage=1.1, firerate=0.9, lives=1),
    "phantom": dict(name="Фантом", desc="Мощные выстрелы и высокая скорость",
                    ult_name="Рой ракет", ult_desc="12 самонаводящихся ракет с повышенным уроном",
                    dash_cd=170, price=3500, image="ship_phantom.png", size=(52, 62),
                    hp=110, speed=6.0, armor=0.05, guns=1, damage=1.35, firerate=1.1, lives=0),
}
SHIP_ORDER = ["wanderer", "interceptor", "assault", "fortress", "phantom"]

# ------------------------------------------------------------------ оружие
# damage — урон одного снаряда, cooldown — кадров между залпами,
# pierce — сколько врагов снаряд пробивает насквозь, splash — радиус взрыва.
WEAPONS = {
    "blaster": dict(name="Бластер", desc="Надежное базовое оружие",
                    price=0, damage=1.0, cooldown=16, speed=10,
                    color=(127, 255, 212), size=(5, 14),
                    pierce=0, splash=0, homing=False),
    "laser": dict(name="Лазер", desc="Слабые, но очень частые выстрелы",
                  price=350, damage=0.55, cooldown=6, speed=18,
                  color=(255, 70, 70), size=(3, 24),
                  pierce=0, splash=0, homing=False),
    "plasma": dict(name="Плазма", desc="Мощные сгустки, пробивают 2 цели",
                   price=800, damage=3.2, cooldown=30, speed=8,
                   color=(90, 170, 255), size=(14, 14),
                   pierce=2, splash=0, homing=False),
    "rockets": dict(name="Ракеты", desc="Самонаведение и урон по площади",
                    price=1500, damage=2.6, cooldown=34, speed=6,
                    color=(255, 200, 80), size=(8, 16),
                    pierce=0, splash=60, homing=True),
}
WEAPON_ORDER = ["blaster", "laser", "plasma", "rockets"]

# Типы снарядов: меняют свойства выстрелов любого оружия (клавиша Q).
#   slow — на сколько кадров ледяной снаряд замедляет врага
AMMO = {
    "standard": dict(name="Обычные", desc="Без особых свойств", price=0,
                     damage=1.0, pierce=0, splash=0, slow=0, color=(255, 255, 255)),
    "piercing": dict(name="Бронебойные", desc="Пробивают еще одну цель, урон -10%", price=400,
                     damage=0.9, pierce=1, splash=0, slow=0, color=(230, 230, 255)),
    "explosive": dict(name="Разрывные", desc="Взрываются по площади, урон -20%", price=700,
                      damage=0.8, pierce=0, splash=40, slow=0, color=(255, 140, 40)),
    "cryo": dict(name="Ледяные", desc="Замедляют врагов на 2 секунды", price=900,
                 damage=0.9, pierce=0, splash=0, slow=120, color=(140, 220, 255)),
}
AMMO_ORDER = ["standard", "piercing", "explosive", "cryo"]

# ------------------------------------------------------------------ улучшения
# Цена уровня n: prices[n], либо base_price * growth ** n.
UPGRADES = {
    "damage": dict(name="Мощность оружия", max=10, base_price=60, growth=1.45),
    "firerate": dict(name="Скорострельность", max=8, base_price=70, growth=1.5),
    "guns": dict(name="Количество пушек", max=4, prices=[200, 500, 1100, 2200]),
    "armor": dict(name="Броня", max=8, base_price=80, growth=1.45),
    "hull": dict(name="Прочность корпуса", max=10, base_price=50, growth=1.4),
    "lives": dict(name="Запасные корабли", max=4, prices=[250, 600, 1200, 2500]),
    "engine": dict(name="Двигатели", max=6, base_price=60, growth=1.5),
    "regen": dict(name="Ремонтные дроны", max=5, base_price=150, growth=1.6),
}
UPGRADE_ORDER = ["damage", "firerate", "guns", "armor",
                 "hull", "lives", "engine", "regen"]


def upgrade_price(key, level):
    """Цена покупки следующего уровня улучшения (None — уровень максимальный)."""
    info = UPGRADES[key]
    if level >= info["max"]:
        return None
    if "prices" in info:
        return info["prices"][level]
    return int(round(info["base_price"] * info["growth"] ** level, -1))


def compute_stats(loadout):
    """Вычисляет характеристики корабля по корпусу, улучшениям, оружию и снарядам."""
    upgrades = loadout.get("upgrades", {})

    def lvl(key):
        return max(0, min(int(upgrades.get(key, 0)), UPGRADES[key]["max"]))

    def pick(value, table):
        return value if value in table else next(iter(table))

    weapon_id = pick(loadout.get("weapon"), WEAPONS)
    ship_id = pick(loadout.get("ship"), SHIPS)
    ammo_id = pick(loadout.get("ammo"), AMMO)
    weapon, ship, ammo = WEAPONS[weapon_id], SHIPS[ship_id], AMMO[ammo_id]
    stats = dict(
        weapon=weapon_id,
        ship=ship_id,
        ammo=ammo_id,
        max_hp=ship["hp"] + HULL_STEP * lvl("hull"),
        armor=min(ARMOR_MAX, ship["armor"] + ARMOR_STEP * lvl("armor")),
        lives=3 + ship["lives"] + lvl("lives"),
        guns=min(MAX_GUNS, 1 + ship["guns"] + lvl("guns")),
        damage_mult=ship["damage"] * (1 + DAMAGE_STEP * lvl("damage")),
        cooldown=max(3, round(weapon["cooldown"] * 0.92 ** lvl("firerate") / ship["firerate"])),
        speed=ship["speed"] * (1 + 0.12 * lvl("engine")),
        regen=REGEN_STEP * lvl("regen"),
    )
    stats["dps"] = (stats["guns"] * weapon["damage"] * ammo["damage"] * stats["damage_mult"]
                    * FPS / stats["cooldown"])
    return stats


def combo_tier(combo):
    """Возвращает (множитель, цвет) для текущего счётчика комбо."""
    mult, color = 1, COMBO_TIERS[0][2]
    for threshold, m, c in COMBO_TIERS:
        if combo >= threshold:
            mult, color = m, c
    return mult, color


def world_of_level(level):
    """Номер мира (0..len(WORLDS)-1) для уровня; после последнего мира — снова первый."""
    return (level - 1) // LEVELS_PER_WORLD % len(WORLDS)
