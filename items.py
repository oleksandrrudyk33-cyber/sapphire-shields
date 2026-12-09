"""Предмети, реліквії та спорядження (магазин Квартирмейстера)."""

ITEM_NAMES = {
    "bolt_ammo": "Болтерні набої",
    "grenade": "Осколкові гранати",
    "medkit": "Медичні ін'єкції",
}

# bonus-ключі: armor / faith (макс. запас) / skill / strength
RELICS = {
    "commander_seal": {"name": "Печатка Командора", "desc": "+1 броня", "bonus": {"armor": 1}},
    "litany_scroll": {"name": "Сувій Літанії Стійкості", "desc": "+1 макс. Віри", "bonus": {"faith": 1}},
    "prophet_eye": {"name": "Приціл «Око Пророка»", "desc": "+1 Вміння", "bonus": {"skill": 1}},
    "saint_plate": {"name": "Пластина Святого Авгора", "desc": "+1 броня", "bonus": {"armor": 1}},
    "iron_gauntlet": {"name": "Залізна рукавиця Кроаса", "desc": "+1 Сила", "bonus": {"strength": 1}},
}

# Спорядження в стилі «Бойцовського клубу»: купити можна що завгодно, але вдягнути —
# лише коли виконано вимоги (рівень і характеристики).
# bonus: hit (влучання), dmg (шкода), crit (розширення діапазону крита), armor (значення броні).
SLOT_LABELS = {"bolter": "Болтер", "blade": "Ланцюговий меч", "armor": "Силова броня"}

GEAR = {
    "bolter_1": {"slot": "bolter", "name": "Болтер «Вірний» Mk I", "price": 0, "req": {}, "bonus": {}},
    "bolter_2": {"slot": "bolter", "name": "Болтер «Каратель»", "price": 90,
                 "req": {"level": 2, "skill": 4}, "bonus": {"hit": 1, "dmg": 1}},
    "bolter_3": {"slot": "bolter", "name": "Болтер «Праведник»", "price": 220,
                 "req": {"level": 4, "skill": 6}, "bonus": {"hit": 1, "dmg": 3}},
    "bolter_4": {"slot": "bolter", "name": "Болтер «Вердикт»", "price": 450,
                 "req": {"level": 6, "skill": 8}, "bonus": {"hit": 2, "dmg": 5, "crit": 1}},
    "blade_1": {"slot": "blade", "name": "Ланцюговий меч Mk I", "price": 0, "req": {}, "bonus": {}},
    "blade_2": {"slot": "blade", "name": "Меч «Жнець»", "price": 90,
                "req": {"level": 2, "strength": 5}, "bonus": {"hit": 1, "dmg": 1}},
    "blade_3": {"slot": "blade", "name": "Меч «Скорботник»", "price": 220,
                "req": {"level": 4, "strength": 7}, "bonus": {"hit": 1, "dmg": 3}},
    "blade_4": {"slot": "blade", "name": "Святий клинок Кроаса", "price": 450,
                "req": {"level": 6, "strength": 9}, "bonus": {"dmg": 5, "crit": 1}},
    "armor_1": {"slot": "armor", "name": "Броня «Сапфір» Mk I", "price": 0, "req": {}, "bonus": {"armor": 6}},
    "armor_2": {"slot": "armor", "name": "Броня «Бастіон»", "price": 100,
                "req": {"level": 2, "endurance": 4}, "bonus": {"armor": 7}},
    "armor_3": {"slot": "armor", "name": "Броня «Цитадель»", "price": 240,
                "req": {"level": 4, "endurance": 6}, "bonus": {"armor": 8}},
    "armor_4": {"slot": "armor", "name": "Броня «Незламний»", "price": 480,
                "req": {"level": 6, "endurance": 8}, "bonus": {"armor": 9}},
}
START_GEAR = {"bolter": "bolter_1", "blade": "blade_1", "armor": "armor_1"}

# Витратні матеріали: ключ інвентаря → (назва, кількість за покупку, ціна)
SHOP_SUPPLIES = {
    "bolt_ammo": ("Болтерні набої ×10", 10, 15),
    "grenade": ("Осколкова граната", 1, 25),
    "medkit": ("Медична ін'єкція", 1, 30),
}

REQ_LABELS = {"level": "Рівень", "strength": "Сила", "agility": "Спритність",
              "intuition": "Інтуїція", "endurance": "Витривалість",
              "skill": "Вміння", "faith": "Віра"}
BONUS_LABELS = {"hit": "влучання", "dmg": "шкода", "crit": "крит", "armor": "броня"}


def describe_bonus(bonus: dict) -> str:
    parts = []
    for k, v in bonus.items():
        parts.append(f"броня {v}" if k == "armor" else f"+{v} {BONUS_LABELS[k]}")
    return ", ".join(parts) or "базова модель"
