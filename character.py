"""Персонаж: характеристики, досвід і рівні, навички, спорядження, Віра та Сумнів."""
from dataclasses import dataclass, field

from items import GEAR, RELICS, START_GEAR

STAT_LABELS = {
    "strength": "Сила",
    "agility": "Спритність",
    "intuition": "Інтуїція",
    "endurance": "Витривалість",
    "skill": "Вміння зі зброєю",
    "faith": "Віра",
}
STAT_HINTS = {
    "strength": "шкода ланцюгового меча, вимоги до зброї",
    "agility": "уворот: ворогам важче влучити (+1 за кожні 2 очки)",
    "intuition": "криті удари: з 6 — 19-20, з 9 — 18-20",
    "endurance": "здоров'я (+4 за очко), вимоги до броні",
    "skill": "влучання болтером і мечем, вимоги до зброї",
    "faith": "запас і сила молитов, опір страху та спокусам",
}
STAT_CAP = 15
STAT_POINTS_PER_LEVEL = 3
SKILL_POINTS_PER_LEVEL = 1

# Навички-майстерність (ранг 0–5; ранг не може перевищувати рівень героя)
SKILLS = {
    "bolter": ("Болтерна стрільба", "+1 влучання за кожні 2 ранги, +1 шкоди за ранг"),
    "melee": ("Ближній бій", "+1 влучання за кожні 2 ранги, +1 шкоди за ранг"),
    "grenade": ("Підривна справа", "+2 шкоди гранат за ранг"),
    "prayer": ("Молитовна практика", "+1 до кидка молитви за ранг; з 4-го рангу Благословення +1 хід"),
    "medic": ("Польова медицина", "+2 до лікування ін'єкціями за ранг"),
}
SKILL_CAP = 5

MAX_LEVEL = 10
# Сумарний досвід, потрібний для рівня (індекс 0 = рівень 1)
XP_TABLE = [0, 80, 200, 360, 560, 800, 1100, 1450, 1850, 2300]


class PlayerDied(Exception):
    """Герой загинув у бою."""


class PlayerFell(Exception):
    """Сумнів поглинув героя — Падіння до Хаосу."""


def default_inventory() -> dict:
    return {"bolt_ammo": 24, "grenade": 3, "medkit": 3}


def default_mastery() -> dict:
    return {k: 0 for k in SKILLS}


@dataclass
class Character:
    name: str
    stats: dict
    hp: int | None = None
    faith_pool: int | None = None
    doubt: int = 0
    inventory: dict = field(default_factory=default_inventory)
    relics: list = field(default_factory=list)
    kills: int = 0
    level: int = 1
    xp: int = 0
    credits: int = 0
    stat_points: int = 0
    skill_points: int = 0
    mastery: dict = field(default_factory=default_mastery)
    gear: dict = field(default_factory=lambda: dict(START_GEAR))
    owned: list = field(default_factory=lambda: list(START_GEAR.values()))

    def __post_init__(self):
        for key in STAT_LABELS:
            self.stats.setdefault(key, 3)
        if self.hp is None:
            self.hp = self.max_hp
        if self.faith_pool is None:
            self.faith_pool = self.max_faith

    # --- похідні величини ---
    def bonus(self, key: str) -> int:
        """Бонус до характеристики від реліквій."""
        return sum(RELICS[r]["bonus"].get(key, 0) for r in self.relics)

    def stat(self, key: str) -> int:
        return self.stats[key] + self.bonus(key)

    def gear_bonus(self, key: str, slot: str | None = None) -> int:
        slots = [slot] if slot else list(self.gear)
        return sum(GEAR[self.gear[s]]["bonus"].get(key, 0) for s in slots)

    @property
    def max_hp(self) -> int:
        return 24 + 4 * self.stats["endurance"] + 3 * (self.level - 1)

    @property
    def armor(self) -> int:
        return self.gear_bonus("armor") + self.bonus("armor")

    @property
    def max_faith(self) -> int:
        return self.stats["faith"] + self.bonus("faith")

    @property
    def dodge(self) -> int:
        return self.stat("agility") // 2

    @property
    def blocks(self) -> int:
        return 2 if self.level >= 5 else 1

    def crit_threshold(self, slot: str) -> int:
        extra = max(0, (self.stat("intuition") - 3) // 3) + self.gear_bonus("crit", slot)
        return max(15, 20 - extra)

    def weapon_hit(self, slot: str) -> int:
        rank = self.mastery["bolter" if slot == "bolter" else "melee"]
        return rank // 2 + self.gear_bonus("hit", slot)

    def weapon_dmg(self, slot: str) -> int:
        rank = self.mastery["bolter" if slot == "bolter" else "melee"]
        return rank + self.gear_bonus("dmg", slot)

    @property
    def wound_penalty(self) -> int:
        if self.hp <= self.max_hp * 0.33:
            return 2
        if self.hp <= self.max_hp * 0.6:
            return 1
        return 0

    @property
    def doubt_penalty(self) -> int:
        return 0 if self.doubt < 4 else 1 if self.doubt < 7 else 2

    @property
    def fallen(self) -> bool:
        return self.doubt >= 10

    @property
    def xp_next(self) -> int | None:
        return XP_TABLE[self.level] if self.level < MAX_LEVEL else None

    # --- зміни стану ---
    def take_damage(self, raw: int, extra_soak: int = 0) -> int:
        taken = max(1, raw - self.armor // 2 - extra_soak)
        self.hp = max(0, self.hp - taken)
        return taken

    def heal(self, amount: int) -> int:
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def change_faith(self, delta: int) -> None:
        self.faith_pool = max(0, min(self.max_faith, self.faith_pool + delta))

    def add_doubt(self, delta: int) -> None:
        self.doubt = max(0, min(10, self.doubt + delta))

    def use_item(self, key: str) -> bool:
        if self.inventory.get(key, 0) > 0:
            self.inventory[key] -= 1
            return True
        return False

    def add_item(self, key: str, n: int) -> None:
        self.inventory[key] = self.inventory.get(key, 0) + n

    def add_relic(self, key: str) -> None:
        if key not in self.relics:
            self.relics.append(key)

    # --- збереження ---
    def to_dict(self) -> dict:
        return {
            "name": self.name, "stats": self.stats, "hp": self.hp,
            "faith_pool": self.faith_pool, "doubt": self.doubt,
            "inventory": self.inventory, "relics": self.relics,
            "kills": self.kills, "level": self.level, "xp": self.xp,
            "credits": self.credits, "stat_points": self.stat_points,
            "skill_points": self.skill_points, "mastery": self.mastery,
            "gear": self.gear, "owned": self.owned,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Character":
        """Читає збереження; старі (версія 1) доповнюються значеннями за замовчуванням."""
        level = int(d["level"])
        c = cls(name=d["name"], stats=dict(d["stats"]), hp=d["hp"],
                faith_pool=d["faith_pool"], doubt=d["doubt"],
                inventory=dict(d["inventory"]), relics=list(d["relics"]),
                kills=d["kills"], level=level,
                xp=int(d.get("xp", XP_TABLE[min(level, MAX_LEVEL) - 1])),
                credits=int(d.get("credits", 0)),
                stat_points=int(d.get("stat_points", 0)),
                skill_points=int(d.get("skill_points", 0)),
                mastery={**default_mastery(), **d.get("mastery", {})},
                gear={**START_GEAR, **d.get("gear", {})},
                owned=list(d.get("owned", START_GEAR.values())))
        for r in c.relics:
            if r not in RELICS:
                raise ValueError(f"Невідома реліквія {r}")
        for g in list(c.gear.values()) + c.owned:
            if g not in GEAR:
                raise ValueError(f"Невідоме спорядження {g}")
        for key in START_GEAR.values():
            if key not in c.owned:
                c.owned.append(key)
        return c
