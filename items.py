"""Предмети та реліквії."""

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
