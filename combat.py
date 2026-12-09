"""Покроковий бій в дусі «Бойцовського клубу»: кожен раунд — удар у зону тіла й блок зон.
Кидки d20 на влучання, d6/d8 на шкоду, криті удари (діапазон росте з Інтуїцією), рани, Віра."""
import random
from dataclasses import dataclass

import ui
from character import Character, PlayerDied, PlayerFell


def d(sides: int) -> int:
    return random.randint(1, sides)


def roll_dice(n: int, sides: int) -> int:
    return sum(d(sides) for _ in range(n))


# ---------------------------------------------------------------- зони
ZONES = ["Голова", "Корпус", "Живіт", "Ноги"]
ZONE_WEIGHTS = [20, 35, 25, 20]          # куди ворог цілить і що прикриває найчастіше
ZONE_HIT = [-2, 1, 0, -1]                # поправка до влучання
ZONE_MULT = [1.5, 1.0, 1.2, 0.8]         # множник шкоди
ZONE_HINT = ["шкода ×1.5, влучати важче (−2)", "найбільша ціль (+1 до влучання)",
             "шкода ×1.2", "шкода ×0.8, підкошує ворога (−2 до його влучання)"]
MAX_BLOCKS = 3


def pick_zones(n: int) -> list[int]:
    pool = list(range(4))
    weights = list(ZONE_WEIGHTS)
    out = []
    for _ in range(min(n, 4)):
        i = random.choices(range(len(pool)), weights=weights)[0]
        out.append(pool.pop(i))
        weights.pop(i)
    return out


def zone_names(zs) -> str:
    return ", ".join(ZONES[z] for z in sorted(zs))


@dataclass
class Enemy:
    name: str
    hp: int
    skill: int
    armor: int
    dmg: tuple          # (кубиків, граней, бонус)
    verbs: list
    fear: bool = False  # викликає страх на початку бою
    regen: int = 0      # самовідновлення за хід
    blocks: int = 1     # скільки зон ворог прикриває щораунду
    xp: int = 0
    credits: int = 0
    max_hp: int = 0
    slowed: int = 0
    block_zones: tuple = ()

    def __post_init__(self):
        self.max_hp = self.max_hp or self.hp

    @property
    def alive(self) -> bool:
        return self.hp > 0


ENEMY_TYPES = {
    "ork_grunt": dict(name="Зеленошкірий дикун", hp=17, skill=3, armor=3, dmg=(1, 6, 2), xp=12, credits=8,
                      verbs=["рубає іржавим тесаком", "лупить саморобною кувалдою", "в'їдається ікластою пащею"]),
    "ork_brute": dict(name="Зеленошкірий громило", hp=24, skill=3, armor=4, dmg=(1, 6, 3), xp=20, credits=14,
                      verbs=["трощить броню важким молотом", "таранить вас плечем", "вимахує розпеченою сокирою"]),
    "ork_boss": dict(name="Воєвода Горлаш Кістоламач", hp=38, skill=4, armor=4, dmg=(2, 6, 0), fear=True,
                     blocks=2, xp=60, credits=50,
                     verbs=["обрушує подвійний удар кігтя-різака", "б'є кулаком, що важить як танк",
                            "рве повітря гуркотом дробовика"]),
    "cultist": dict(name="Культист Хаосу", hp=12, skill=2, armor=1, dmg=(1, 6, 2), xp=8, credits=6,
                    verbs=["встромляє ритуальний кинджал", "стріляє з обріза", "б'є ланцюгом з шипами"]),
    "cult_champion": dict(name="Спотворений відступник", hp=24, skill=3, armor=3, dmg=(1, 8, 2), fear=True,
                          xp=24, credits=18,
                          verbs=["розриває вас мутованими пазурами", "б'є кістяним клинком",
                                 "ревучи, кидається в обійми"]),
    "cult_priest": dict(name="Жрець Багряного Шепоту", hp=34, skill=3, armor=3, dmg=(1, 8, 1), fear=True,
                        regen=1, blocks=2, xp=55, credits=45,
                        verbs=["випускає хвилю багряного вогню", "вражає посохом, що шепоче",
                               "торкається вас крижаною рукою"]),
    "mech_dead": dict(name="Механічний мрець", hp=24, skill=3, armor=4, dmg=(1, 8, 2), fear=True,
                      xp=22, credits=16,
                      verbs=["б'є сталевою кінцівкою", "спалює вас променем із ока", "стискає клешнею"]),
    "mech_scarab": dict(name="Скарабей-жнець", hp=10, skill=3, armor=2, dmg=(1, 6, 1), xp=7, credits=5,
                        verbs=["вгризається лезами в зчленування", "розрізає сухожилля", "виплюває кислоту"]),
    "mech_guardian": dict(name="Давній Страж Некрополя", hp=46, skill=4, armor=4, dmg=(2, 6, 1), fear=True,
                          regen=2, blocks=2, xp=110, credits=80,
                          verbs=["опускає гігантський серп", "випускає розряд мертвої енергії",
                                 "топче вас золотою ступнею"]),
}

# Складність росте з місіями: ворог міцнішає разом із героєм, що прокачується.
TIER_HP = (1.0, 1.15, 1.3)


def make_enemy(key: str, tier: int = 0, **overrides) -> Enemy:
    data = dict(ENEMY_TYPES[key])
    data["hp"] = round(data["hp"] * TIER_HP[tier])
    data["skill"] += tier
    n, s, b = data["dmg"]
    data["dmg"] = (n, s, b + tier)
    data.update(overrides)
    return Enemy(**data)


def make_trainer(level: int, difficulty: int) -> Enemy:
    """Тренувальний сервітор для полігону. difficulty: 0 легкий, 1 рівний, 2 важкий."""
    names = ["Сервітор-манекен", "Бойовий сервітор «Скрип»", "Вартовий-інструктор «Залізний Ерік»"]
    hp = round((14 + 5 * level) * (0.8, 1.0, 1.25)[difficulty])
    return Enemy(name=names[difficulty], hp=hp, skill=2 + level // 2 + (difficulty == 2),
                 armor=1 + level // 2, dmg=(1, 6, 1 + level // 2),
                 blocks=2 if difficulty == 2 and level >= 4 else 1,
                 xp=round((10 + 4 * level) * (0.7, 1.0, 1.5)[difficulty]),
                 credits=round((6 + 3 * level) * (0.7, 1.0, 1.5)[difficulty]),
                 verbs=["б'є манипулятором", "завдає калібрувального удару", "рубить тренувальним клинком"])


# ---------------------------------------------------------------- допоміжне
def _show_enemies(enemies) -> None:
    for enemy in enemies:
        if enemy.alive:
            meter = ui.bar(enemy.hp, enemy.max_hp, 8, "ember")
            guard = f"  [muted]прикриває зон: {enemy.blocks}[/]"
            ui.console.print(f"  [ember]◆[/] {enemy.name}  {meter}{guard}")


def _wound_level(p: Character) -> int:
    return 2 if p.hp <= p.max_hp * 0.33 else 1 if p.hp <= p.max_hp * 0.6 else 0


def _faith_test(p: Character, dc: int = 12, bonus: int = 0) -> tuple[bool, int]:
    roll = d(20)
    return roll + p.stat("faith") + bonus >= dc, roll


def _fear_check(p: Character, enemies) -> None:
    scary = [e for e in enemies if e.fear]
    if not scary:
        return
    ui.warn(f"Видовище {scary[0].name} змушує серце здригнутися…")
    ok, roll = _faith_test(p)
    ui.info(f"Випробування Віри: d20={roll} + Віра {p.stat('faith')} проти 12")
    if ok:
        ui.good("Ви стискаєте руків'я: «Страх — це молитва, що чекає слів.»")
    else:
        ui.bad("Страх бере верх. Холодний шепіт пролізає в думки…")
        p.change_faith(-1)
        p.add_doubt(1)


def _temptation(p: Character, buffs: dict) -> None:
    ui.rule("ШЕПІТ ХАОСУ", "red")
    ui.say("Голос у голові", "Ти втомився, брате. Склади присягу — і сила ринеться в жили. "
           "Твій Владика не почує. Ніхто не почує…", "red")
    c = ui.choose(["Прийняти дар Багряної люті (+2 влучання, +3 шкоди на 3 ходи, Сумнів +2)",
                   "Відкинути спокусу молитвою"], "Рішення")
    if c == 0:
        buffs["rage"] = 3
        p.add_doubt(2)
        ui.bad("Очі застилає багрянець. Сила прийшла… і вона не твоя.")
    else:
        ok, roll = _faith_test(p, 12)
        ui.info(f"Випробування Віри: d20={roll} + {p.stat('faith')} проти 12")
        if ok:
            ui.good("«Я — щит. Я — сапфір. Геть!» Шепіт тане. Віра зміцніла.")
            p.change_faith(1)
            p.add_doubt(-1)
        else:
            ui.bad("Ви відбиваєте голос, та його сліди лишаються в думках.")
            p.add_doubt(1)


# ---------------------------------------------------------------- удари героя
def _attack(p: Character, buffs: dict, enemy: Enemy, melee: bool, zone: int) -> None:
    slot = "blade" if melee else "bolter"
    weapon = "Ланцюговий меч" if melee else "Болтер"
    roll = d(20)
    crit = roll >= p.crit_threshold(slot)
    if roll == 1:
        if melee:
            ui.bad("КРИТИЧНА ПОМИЛКА! Зубці меча зісковзують по броні — ви втрачаєте рівновагу.")
        else:
            ui.bad("КРИТИЧНА ПОМИЛКА! Болтер заклинило — дух машини обурений. Хід втрачено.")
        return
    blocked = zone in enemy.block_zones
    if blocked and not crit:
        ui.info(f"{weapon} → {ZONES[zone]}: {enemy.name} прикрив цю зону — удар поглинуто блоком.", "muted")
        return
    bonus = ((1 if melee else 0) + p.weapon_hit(slot) + ZONE_HIT[zone]
             + (2 if buffs["bless"] else 0) + (2 if buffs["rage"] else 0))
    total = roll + p.stat("skill") + bonus - p.wound_penalty - p.doubt_penalty
    tn = 6 + enemy.armor
    ui.info(f"{weapon} → {ZONES[zone]}: d20={roll} + вміння/бонуси = {total} проти {tn}")
    if not crit and total < tn:
        ui.info("Промах. Клинок розсікає лише повітря." if melee else "Промах. Снаряд розривається в порожнечі.")
        return
    base = (roll_dice(2, 6) + p.stat("strength") // 2 + 2 if melee else roll_dice(2, 6) + 4) + p.weapon_dmg(slot)
    dmg = round(base * ZONE_MULT[zone]) + (2 if buffs["bless"] else 0) + (3 if buffs["rage"] else 0)
    if crit:
        dmg *= 2
        ui.good("★ КРИТИЧНИЙ УДАР! ★ Праведний гнів Владики спрямовує вашу руку!")
        if blocked:
            dmg //= 2
            ui.info("Крит пробиває блок, але удар ослаблено.", "muted")
    soak = enemy.armor // 2
    final = max(1, dmg - soak)
    enemy.hp = max(0, enemy.hp - final)
    verb = "Ланцюговий меч вгризається в" if melee else "Болт-снаряд вибухує всередині"
    ui.good(f"{verb} {enemy.name} ({ZONES[zone]}): {final} шкоди (броня поглинула {soak}).")
    if zone == 3 and enemy.alive:
        enemy.slowed = 1
        ui.info(f"{enemy.name} шкутильгає — його наступний удар буде менш точним.", "muted")


def _pick_target(enemies) -> Enemy:
    alive = [e for e in enemies if e.alive]
    if len(alive) == 1:
        return alive[0]
    i = ui.choose([f"{e.name} ({e.hp}/{e.max_hp})" for e in alive], "Ціль")
    return alive[i]


def _pick_zone() -> int:
    return ui.choose([f"{ZONES[i]} — {ZONE_HINT[i]}" for i in range(4)], "Куди бити?")


def _choose_blocks(p: Character, buffs: dict) -> list[int]:
    n = min(MAX_BLOCKS, p.blocks + (1 if buffs["defend"] else 0))
    last = buffs.get("last_blocks")
    if last and len(last) == n:
        opts = [f"Як минулого раунду: {zone_names(last)}", "Обрати інакше"]
        if ui.choose(opts, "Блок") == 0:
            return list(last)
    chosen: list[int] = []
    while len(chosen) < n:
        free = [i for i in range(4) if i not in chosen]
        title = "Яку зону прикрити?" if n == 1 else f"Прикрийте зону ({len(chosen) + 1}/{n})"
        chosen.append(free[ui.choose([ZONES[i] for i in free], title)])
    return chosen


def _pray(p: Character, buffs: dict) -> None:
    ui.litany("Літанія Непохитності")
    if p.faith_pool <= 0:
        ui.bad("Слова застрягають у горлі. Запас Віри вичерпано — і порожнеча відгукується шепотом.")
        p.add_doubt(1)
        return
    p.change_faith(-1)
    roll = d(20)
    rank = p.mastery["prayer"]
    total = roll + p.stat("faith") - p.doubt_penalty + rank
    ui.info(f"Молитва: d20={roll} + Віра + ранг − Сумнів = {total} проти 12")
    if roll == 20 or total >= 12:
        buffs["bless"] = 3 + (1 if rank >= 4 else 0)
        healed = p.heal(d(6))
        ui.good("Світло Безсмертного Владики осяває броню! +2 до влучання та шкоди"
                + (f", рани стуляються (+{healed} здоров'я)." if healed else "."))
        if roll == 20:
            p.change_faith(2)
            p.add_doubt(-1)
            ui.good("★ Дивне знамення! Віра повертається до вас з лихвою.")
    else:
        p.add_doubt(1)
        ui.bad("Молитва лунає порожньо. Сумнів підіймає голову.")


# ---------------------------------------------------------------- удари ворогів
def _enemy_turn(p: Character, enemies, buffs: dict) -> None:
    for e in enemies:
        if not e.alive:
            continue
        if e.regen:
            gain = min(e.regen, e.max_hp - e.hp)
            if gain:
                e.hp += gain
                ui.info(f"{e.name} відновлює {gain} здоров'я: зламані механізми/плоть зростаються.", "dim")
        zone = pick_zones(1)[0]
        roll = d(20)
        crit = roll == 20
        tn = 10 + p.armor // 2 + p.dodge + (2 if buffs["defend"] else 0)
        total = roll + e.skill - (2 if e.slowed else 0)
        e.slowed = 0
        verb = random.choice(e.verbs)
        blocked = zone in buffs["blocks"]
        if blocked and not crit:
            ui.info(f"{e.name} {verb} у {ZONES[zone]} — ви прикрили цю зону, удар гасне.", "muted")
            continue
        if roll == 1 or (not crit and total < tn):
            ui.info(f"{e.name} {verb} у {ZONES[zone]}, але ви ухиляєтесь (d20={roll}, {total} проти {tn}).", "dim")
            continue
        raw = roll_dice(e.dmg[0], e.dmg[1]) + e.dmg[2]
        if crit:
            raw *= 2
            if blocked:
                raw //= 2
        taken = p.take_damage(raw, extra_soak=2 if buffs["defend"] else 0)
        ui.bad(("★ КРИТИЧНЕ ПОРАНЕННЯ! " if crit else "") + f"{e.name} {verb} у {ZONES[zone]}: −{taken} здоров'я.")
        if crit and not buffs["bleed"]:
            buffs["bleed"] = 3
            ui.bad("Броня пробита — відкрита рана кровоточить (−2/хід, зупиняє ін'єкція).")
        if p.hp <= 0:
            return


# ---------------------------------------------------------------- бій
def fight(p: Character, enemies: list[Enemy]) -> list[Enemy]:
    """Бій до перемоги. Кидає PlayerDied / PlayerFell. Повертає список переможених ворогів."""
    ui.rule("⚔  БІЙ  ⚔", "red")
    ui.info("Супротивники: " + ", ".join(e.name for e in enemies), "bold red")
    buffs = {"bless": 0, "rage": 0, "defend": 0, "bleed": 0, "blocks": [], "last_blocks": None}
    wound = _wound_level(p)
    _fear_check(p, enemies)
    rnd = 1
    while True:
        if p.fallen:
            raise PlayerFell()
        ui.rule(f"Раунд {rnd}", "red")
        for e in enemies:
            if e.alive:
                e.block_zones = tuple(pick_zones(e.blocks))
        _show_enemies(enemies)
        ui.show_status(p)
        flags = []
        if buffs["bless"]:
            flags.append(f"[bright_blue]Благословення {buffs['bless']}[/]")
        if buffs["rage"]:
            flags.append(f"[red]Багряна лють {buffs['rage']}[/]")
        if buffs["bleed"]:
            flags.append(f"[red]Кровотеча {buffs['bleed']}[/]")
        if p.wound_penalty:
            flags.append(f"[yellow]Рани: −{p.wound_penalty} до влучання[/]")
        if flags:
            ui.console.print("Стан: " + " · ".join(flags))

        if p.doubt >= 5 and random.random() < 0.25:
            _temptation(p, buffs)
            if p.fallen:
                raise PlayerFell()

        buffs["defend"] = 0
        action = None
        while action is None:
            ammo, gren, med = (p.inventory.get(k, 0) for k in ("bolt_ammo", "grenade", "medkit"))
            c = ui.choose([
                f"Болтерна черга (2 набої; є {ammo}) — ціль і зона на вибір",
                "Ланцюговий меч — ціль і зона на вибір",
                f"Осколкова граната (є {gren}) — 3d6 усім ворогам, зони не важливі",
                f"Медична ін'єкція (є {med}) — лікує, зупиняє кровотечу",
                f"Молитва (запас Віри {p.faith_pool}) — d20+Віра проти 12",
                "Бойова стійка — +1 зона блоку, +2 поглинання шкоди",
            ], "Ваша дія")
            if c in (0, 1):
                if c == 0 and ammo < 2:
                    ui.bad("Магазин порожній. Оберіть інше.")
                    continue
                target = _pick_target(enemies)
                action = (c, target, _pick_zone())
            elif c == 2 and gren < 1:
                ui.bad("Гранат немає.")
            elif c == 3 and med < 1:
                ui.bad("Ін'єкцій немає.")
            else:
                action = (c, None, None)

        kind = action[0]
        if kind == 5:
            buffs["defend"] = 1
        blocks = _choose_blocks(p, buffs)
        buffs["blocks"] = blocks
        buffs["last_blocks"] = blocks
        ui.console.print()

        if kind == 0:
            p.inventory["bolt_ammo"] -= 2
            _attack(p, buffs, action[1], False, action[2])
        elif kind == 1:
            _attack(p, buffs, action[1], True, action[2])
        elif kind == 2:
            p.use_item("grenade")
            ui.info("Ви вириваєте чеку й жбурляєте гранату у натовп!", "bold")
            for e in [x for x in enemies if x.alive]:
                dmg = max(1, roll_dice(3, 6) + 2 * p.mastery["grenade"] - e.armor // 2)
                e.hp = max(0, e.hp - dmg)
                ui.good(f"Вибух шматує {e.name}: {dmg} шкоди.")
        elif kind == 3:
            p.use_item("medkit")
            healed = p.heal(10 + d(6) + p.stat("endurance") // 2 + 2 * p.mastery["medic"])
            buffs["bleed"] = 0
            ui.good(f"Бойові стимулятори вливаються в кров: +{healed} здоров'я, кровотеча зупинена.")
        elif kind == 4:
            _pray(p, buffs)
        else:
            ui.info(f"Ви стаєте за щитом броні, прикриваючи: {zone_names(blocks)}.")
        if kind != 5:
            ui.info(f"Ваш блок: {zone_names(blocks)}", "muted")

        for e in enemies:
            if not e.alive and not getattr(e, "_counted", False):
                e._counted = True
                p.kills += 1
                ui.good(f"✠ {e.name} падає. Хвала Безсмертному Владиці.")
        if not any(e.alive for e in enemies):
            break

        ui.console.print()
        _enemy_turn(p, enemies, buffs)

        if buffs["bleed"] and p.hp > 0:
            p.hp = max(0, p.hp - 2)
            buffs["bleed"] -= 1
            ui.bad("Кров стікає зі зчленувань броні: −2 здоров'я.")
        if p.hp <= 0:
            ui.bad("Темрява накриває вас. Остання літанія застигає на губах…")
            raise PlayerDied()
        new_w = _wound_level(p)
        if new_w > wound:
            ui.warn("Тяжка рана: біль мутить зір, рухи сповільнюються." if new_w == 2
                    else "Ви поранені: броня тріснула, кожен рух віддає болем.")
        wound = new_w
        for k in ("bless", "rage"):
            if buffs[k]:
                buffs[k] -= 1
                if not buffs[k]:
                    ui.info("Дія " + ("благословення" if k == "bless" else "Багряної люті") + " згасає.", "dim")
        rnd += 1

    ui.rule("ПЕРЕМОГА", "green")
    if p.doubt < 5:
        p.change_faith(1)
        ui.good("Перемога зміцнює Віру (+1).")
    return enemies
