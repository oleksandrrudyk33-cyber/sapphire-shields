"""Персонаж: характеристики, здоров'я, броня, Віра та Сумнів."""
from dataclasses import dataclass, field

from items import RELICS

STAT_LABELS = {
    "strength": "Сила",
    "endurance": "Витривалість",
    "skill": "Вміння зі зброєю",
    "faith": "Віра",
}
STAT_CAP = 10


class PlayerDied(Exception):
    """Герой загинув у бою."""


class PlayerFell(Exception):
    """Сумнів поглинув героя — Падіння до Хаосу."""


def default_inventory() -> dict:
    return {"bolt_ammo": 24, "grenade": 3, "medkit": 3}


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

    def __post_init__(self):
        if self.hp is None:
            self.hp = self.max_hp
        if self.faith_pool is None:
            self.faith_pool = self.max_faith

    # --- похідні величини ---
    def bonus(self, key: str) -> int:
        return sum(RELICS[r]["bonus"].get(key, 0) for r in self.relics)

    def stat(self, key: str) -> int:
        return self.stats[key] + self.bonus(key)

    @property
    def max_hp(self) -> int:
        return 24 + 4 * self.stats["endurance"] + 3 * (self.level - 1)

    @property
    def armor(self) -> int:
        return 6 + self.bonus("armor")

    @property
    def max_faith(self) -> int:
        return self.stats["faith"] + self.bonus("faith")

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
            self.hp = min(self.max_hp, self.hp)

    # --- збереження ---
    def to_dict(self) -> dict:
        return {
            "name": self.name, "stats": self.stats, "hp": self.hp,
            "faith_pool": self.faith_pool, "doubt": self.doubt,
            "inventory": self.inventory, "relics": self.relics,
            "kills": self.kills, "level": self.level,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Character":
        c = cls(name=d["name"], stats=dict(d["stats"]), hp=d["hp"],
                faith_pool=d["faith_pool"], doubt=d["doubt"],
                inventory=dict(d["inventory"]), relics=list(d["relics"]),
                kills=d["kills"], level=d["level"])
        for key in STAT_LABELS:
            if key not in c.stats:
                raise ValueError(f"Відсутня характеристика {key}")
        for r in c.relics:
            if r not in RELICS:
                raise ValueError(f"Невідома реліквія {r}")
        return c
