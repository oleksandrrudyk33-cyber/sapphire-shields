"""Прокачка героя в дусі «Бойцовського клубу»: досвід і рівні, вільні очки
характеристик, навички-майстерність, спорядження з вимогами та магазин.

Чисті функції (spend_*, buy_*, equip) не друкують нічого — їх використовують меню нижче
і автотести. Меню (develop_menu, shop_menu) — тонка обгортка над ними."""
import ui
from character import (MAX_LEVEL, SKILL_CAP, SKILL_POINTS_PER_LEVEL, SKILLS, STAT_CAP,
                       STAT_HINTS, STAT_LABELS, STAT_POINTS_PER_LEVEL, XP_TABLE, Character)
from items import (GEAR, REQ_LABELS, SHOP_SUPPLIES, SLOT_LABELS, describe_bonus)


# ---------------------------------------------------------------- досвід
def gain_xp(p: Character, amount: int, quiet: bool = False) -> int:
    """Нараховує досвід, піднімає рівні. Повертає кількість отриманих рівнів."""
    if amount <= 0:
        return 0
    p.xp += amount
    gained = 0
    while p.level < MAX_LEVEL and p.xp >= XP_TABLE[p.level]:
        p.level += 1
        p.stat_points += STAT_POINTS_PER_LEVEL
        p.skill_points += SKILL_POINTS_PER_LEVEL
        p.heal(p.max_hp // 4)
        p.change_faith(1)
        gained += 1
        if not quiet:
            ui.rule(f"★ РІВЕНЬ {p.level} ★", "gold")
            ui.good(f"Досвід загартував вас! Отримано {STAT_POINTS_PER_LEVEL} очок характеристик "
                    f"і {SKILL_POINTS_PER_LEVEL} очко навичок. Здоров'я зросло, Віра +1.")
    if not quiet:
        nxt = p.xp_next
        tail = f"до наступного рівня {nxt - p.xp}" if nxt else "максимальний рівень"
        ui.info(f"Досвід +{amount} ({p.xp} · {tail})", "gold")
    return gained


def pending_points(p: Character) -> bool:
    return p.stat_points > 0 or p.skill_points > 0


# ---------------------------------------------------------------- розподіл очок
def spend_stat(p: Character, key: str) -> bool:
    if p.stat_points <= 0 or p.stats[key] >= STAT_CAP:
        return False
    p.stats[key] += 1
    p.stat_points -= 1
    if key == "endurance":
        p.hp += 4  # нова витривалість одразу додає й здоров'я
    if key == "faith":
        p.faith_pool = min(p.max_faith, p.faith_pool + 1)
    return True


def spend_skill(p: Character, key: str) -> bool:
    if p.skill_points <= 0 or p.mastery[key] >= min(SKILL_CAP, p.level):
        return False
    p.mastery[key] += 1
    p.skill_points -= 1
    return True


# ---------------------------------------------------------------- спорядження
def unmet(p: Character, req: dict) -> list[str]:
    out = []
    for k, need in req.items():
        have = p.level if k == "level" else p.stat(k)
        if have < need:
            out.append(f"{REQ_LABELS[k]} {need} (є {have})")
    return out


def buy_gear(p: Character, key: str) -> tuple[bool, str]:
    g = GEAR[key]
    if key in p.owned:
        return False, "Це спорядження вже у вас."
    if p.credits < g["price"]:
        return False, f"Бракує {g['price'] - p.credits} кр."
    p.credits -= g["price"]
    p.owned.append(key)
    return True, f"Придбано: {g['name']} (−{g['price']} кр.)"


def equip(p: Character, key: str) -> tuple[bool, str]:
    g = GEAR[key]
    if key not in p.owned:
        return False, "Спершу придбайте це спорядження."
    lacking = unmet(p, g["req"])
    if lacking:
        return False, "Вимоги не виконано: " + ", ".join(lacking)
    p.gear[g["slot"]] = key
    return True, f"Вдягнено: {g['name']}"


def buy_supply(p: Character, key: str) -> tuple[bool, str]:
    name, qty, price = SHOP_SUPPLIES[key]
    if p.credits < price:
        return False, f"Бракує {price - p.credits} кр."
    p.credits -= price
    p.add_item(key, qty)
    return True, f"Придбано: {name} (−{price} кр.)"


# ---------------------------------------------------------------- меню
def develop_menu(p: Character) -> None:
    """Екран розвитку героя: розподіл очок характеристик і навичок."""
    while True:
        ui.show_sheet(p)
        c = ui.choose([
            f"Характеристики — вільних очок: {p.stat_points}",
            f"Навички-майстерність — вільних очок: {p.skill_points}",
            "Готово",
        ], "Розвиток героя")
        if c == 0:
            _stats_menu(p)
        elif c == 1:
            _skills_menu(p)
        else:
            return


def _stats_menu(p: Character) -> None:
    keys = list(STAT_LABELS)
    while True:
        opts = [f"{STAT_LABELS[k]}: {p.stats[k]} → {p.stats[k] + 1}   [muted]{STAT_HINTS[k]}[/]" for k in keys]
        opts.append("Назад")
        c = ui.choose(opts, f"Характеристики (вільних очок: {p.stat_points})")
        if c == len(keys):
            return
        if spend_stat(p, keys[c]):
            ui.good(f"{STAT_LABELS[keys[c]]} зростає до {p.stats[keys[c]]}.")
        elif p.stat_points <= 0:
            ui.bad("Вільних очок характеристик немає. Їх дає новий рівень.")
        else:
            ui.bad("Характеристика досягла межі.")


def _skills_menu(p: Character) -> None:
    keys = list(SKILLS)
    while True:
        opts = [f"{SKILLS[k][0]}: ранг {p.mastery[k]}/{min(SKILL_CAP, p.level)}   [muted]{SKILLS[k][1]}[/]"
                for k in keys]
        opts.append("Назад")
        c = ui.choose(opts, f"Навички (вільних очок: {p.skill_points})")
        if c == len(keys):
            return
        if spend_skill(p, keys[c]):
            ui.good(f"{SKILLS[keys[c]][0]}: ранг {p.mastery[keys[c]]}.")
        elif p.skill_points <= 0:
            ui.bad("Вільних очок навичок немає. Їх дає новий рівень.")
        else:
            ui.bad("Ранг навички не може перевищувати ваш рівень (максимум 5).")


def _gear_line(p: Character, key: str) -> str:
    g = GEAR[key]
    state = ("[bold mint]вдягнено[/]" if p.gear[g["slot"]] == key
             else "[mint]є в наявності[/]" if key in p.owned else f"[gold]{g['price']} кр.[/]")
    lacking = unmet(p, g["req"])
    req = "[ember]вимоги: " + ", ".join(lacking) + "[/]" if lacking else "[muted]вимоги виконано[/]"
    return f"{g['name']} — {describe_bonus(g['bonus'])} · {state} · {req}"


def shop_menu(p: Character) -> None:
    """Квартирмейстер: витратні матеріали та спорядження."""
    while True:
        ui.info(f"Ваші кошти: {p.credits} кр.", "gold")
        c = ui.choose(["Витратні матеріали", "Зброя та броня", "Вийти від Квартирмейстера"],
                      "Квартирмейстер")
        if c == 0:
            keys = list(SHOP_SUPPLIES)
            opts = [f"{SHOP_SUPPLIES[k][0]} — {SHOP_SUPPLIES[k][2]} кр. (є: {p.inventory.get(k, 0)})"
                    for k in keys] + ["Назад"]
            while True:
                i = ui.choose(opts, f"Припаси · {p.credits} кр.")
                if i == len(keys):
                    break
                ok, msg = buy_supply(p, keys[i])
                (ui.good if ok else ui.bad)(msg)
                opts = [f"{SHOP_SUPPLIES[k][0]} — {SHOP_SUPPLIES[k][2]} кр. (є: {p.inventory.get(k, 0)})"
                        for k in keys] + ["Назад"]
        elif c == 1:
            slots = list(SLOT_LABELS)
            s = ui.choose([SLOT_LABELS[x] for x in slots] + ["Назад"], "Категорія")
            if s == len(slots):
                continue
            keys = [k for k, g in GEAR.items() if g["slot"] == slots[s]]
            while True:
                i = ui.choose([_gear_line(p, k) for k in keys] + ["Назад"],
                              f"{SLOT_LABELS[slots[s]]} · {p.credits} кр.")
                if i == len(keys):
                    break
                key = keys[i]
                ok, msg = buy_gear(p, key) if key not in p.owned else equip(p, key)
                (ui.good if ok else ui.bad)(msg)
                if ok and key in p.owned and p.gear[GEAR[key]["slot"]] != key:
                    ok2, msg2 = equip(p, key)  # щойно куплене одразу вдягаємо, якщо можна
                    (ui.good if ok2 else ui.warn)(msg2)
        else:
            return
