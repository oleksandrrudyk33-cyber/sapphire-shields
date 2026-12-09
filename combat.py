"""Покроковий бій: кидки d20 на влучання, d6 на шкоду, криті, рани, Віра."""
import random
from dataclasses import dataclass, field

import ui
from character import Character, PlayerDied, PlayerFell


def d(sides: int) -> int:
    return random.randint(1, sides)


def roll_dice(n: int, sides: int) -> int:
    return sum(d(sides) for _ in range(n))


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
    max_hp: int = 0
    xp_text: str = ""

    def __post_init__(self):
        self.max_hp = self.max_hp or self.hp

    @property
    def alive(self) -> bool:
        return self.hp > 0


ENEMY_TYPES = {
    "ork_grunt": dict(name="Зеленошкірий дикун", hp=17, skill=3, armor=3, dmg=(1, 6, 2),
                      verbs=["рубає іржавим тесаком", "лупить саморобною кувалдою", "в'їдається ікластою пащею"]),
    "ork_brute": dict(name="Зеленошкірий громило", hp=24, skill=3, armor=4, dmg=(1, 6, 3),
                      verbs=["трощить броню важким молотом", "таранить вас плечем", "вимахує розпеченою сокирою"]),
    "ork_boss": dict(name="Воєвода Горлаш Кістоламач", hp=38, skill=4, armor=4, dmg=(2, 6, 0), fear=True,
                     verbs=["обрушує подвійний удар кігтя-різака", "б'є кулаком, що важить як танк",
                            "рве повітря гуркотом дробовика"]),
    "cultist": dict(name="Культист Хаосу", hp=12, skill=2, armor=1, dmg=(1, 6, 2),
                    verbs=["встромляє ритуальний кинджал", "стріляє з обріза", "б'є ланцюгом з шипами"]),
    "cult_champion": dict(name="Спотворений відступник", hp=24, skill=3, armor=3, dmg=(1, 8, 2), fear=True,
                          verbs=["розриває вас мутованими пазурами", "б'є кістяним клинком",
                                 "ревучи, кидається в обійми"]),
    "cult_priest": dict(name="Жрець Багряного Шепоту", hp=34, skill=3, armor=3, dmg=(1, 8, 1), fear=True,
                        regen=1, verbs=["випускає хвилю багряного вогню", "вражає посохом, що шепоче",
                                        "торкається вас крижаною рукою"]),
    "mech_dead": dict(name="Механічний мрець", hp=24, skill=3, armor=4, dmg=(1, 8, 2), fear=True,
                      verbs=["б'є сталевою кінцівкою", "спалює вас променем із ока", "стискає клешнею"]),
    "mech_scarab": dict(name="Скарабей-жнець", hp=10, skill=3, armor=2, dmg=(1, 6, 1),
                        verbs=["вгризається лезами в зчленування", "розрізає сухожилля", "виплюває кислоту"]),
    "mech_guardian": dict(name="Давній Страж Некрополя", hp=46, skill=4, armor=4, dmg=(2, 6, 1), fear=True,
                          regen=2, verbs=["опускає гігантський серп", "випускає розряд мертвої енергії",
                                          "топче вас золотою ступнею"]),
}


def make_enemy(key: str, **overrides) -> Enemy:
    data = dict(ENEMY_TYPES[key])
    data.update(overrides)
    return Enemy(**data)


def _show_enemies(enemies) -> None:
    for enemy in enemies:
        if enemy.alive:
            meter = ui.bar(enemy.hp, enemy.max_hp, 8, "ember")
            ui.console.print(f"  [ember]◆[/] {enemy.name}  {meter}")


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


def _attack(p: Character, buffs: dict, enemy: Enemy, melee: bool) -> None:
    roll = d(20)
    bonus = (1 if melee else 0) + (2 if buffs["bless"] else 0) + (2 if buffs["rage"] else 0)
    total = roll + p.stat("skill") + bonus - p.wound_penalty - p.doubt_penalty
    tn = 6 + enemy.armor
    weapon = "Ланцюговий меч" if melee else "Болтер"
    ui.info(f"{weapon}: d20={roll} + вміння/бонуси = {total} проти {tn}")
    if roll == 1:
        if melee:
            ui.bad("КРИТИЧНА ПОМИЛКА! Зубці меча зісковзують по броні — ви втрачаєте рівновагу.")
        else:
            ui.bad("КРИТИЧНА ПОМИЛКА! Болтер заклинило — дух машини обурений. Хід втрачено.")
        return
    if roll != 20 and total < tn:
        ui.info("Промах. Снаряд розривається в порожнечі." if not melee else "Промах. Клинок розсікає лише повітря.")
        return
    if melee:
        dmg = roll_dice(2, 6) + p.stat("strength") // 2 + 2
    else:
        dmg = roll_dice(2, 6) + 4
    dmg += (2 if buffs["bless"] else 0) + (3 if buffs["rage"] else 0)
    if roll == 20:
        dmg *= 2
        ui.good("★ КРИТИЧНИЙ УДАР! ★ Праведний гнів Владики спрямовує вашу руку!")
    soak = enemy.armor // 2
    final = max(1, dmg - soak)
    enemy.hp = max(0, enemy.hp - final)
    verb = "Ланцюговий меч вгризається в" if melee else "Болт-снаряд вибухує всередині"
    ui.good(f"{verb} {enemy.name}: {final} шкоди (броня поглинула {soak}).")


def _pick_target(enemies) -> Enemy:
    alive = [e for e in enemies if e.alive]
    if len(alive) == 1:
        return alive[0]
    i = ui.choose([f"{e.name} ({e.hp}/{e.max_hp})" for e in alive], "Ціль")
    return alive[i]


def _pray(p: Character, buffs: dict) -> None:
    ui.litany("Літанія Непохитності")
    if p.faith_pool <= 0:
        ui.bad("Слова застрягають у горлі. Запас Віри вичерпано — і порожнеча відгукується шепотом.")
        p.add_doubt(1)
        return
    p.change_faith(-1)
    roll = d(20)
    total = roll + p.stat("faith") - p.doubt_penalty
    ui.info(f"Молитва: d20={roll} + Віра − Сумнів = {total} проти 12")
    if roll == 20 or total >= 12:
        buffs["bless"] = 3
        healed = p.heal(d(6))
        ui.good("Світло Безсмертного Владики осяває броню! +2 до влучання та шкоди на 3 ходи"
                + (f", рани стуляються (+{healed} здоров'я)." if healed else "."))
        if roll == 20:
            p.change_faith(2)
            p.add_doubt(-1)
            ui.good("★ Дивне знамення! Віра повертається до вас з лихвою.")
    else:
        p.add_doubt(1)
        ui.bad("Молитва лунає порожньо. Сумнів підіймає голову.")


def _enemy_turn(p: Character, enemies, buffs: dict) -> None:
    for e in enemies:
        if not e.alive:
            continue
        if e.regen:
            gain = min(e.regen, e.max_hp - e.hp)
            if gain:
                e.hp += gain
                ui.info(f"{e.name} відновлює {gain} здоров'я: зламані механізми/плоть зростаються.", "dim")
        roll = d(20)
        tn = 10 + p.armor // 2 + (3 if buffs["defend"] else 0)
        total = roll + e.skill
        verb = random.choice(e.verbs)
        if roll == 1 or (roll != 20 and total < tn):
            ui.info(f"{e.name} {verb}, але ви ухиляєтесь/броня тримає (d20={roll}, {total} проти {tn}).", "dim")
            continue
        raw = roll_dice(e.dmg[0], e.dmg[1]) + e.dmg[2]
        crit = roll == 20
        if crit:
            raw *= 2
        taken = p.take_damage(raw, extra_soak=2 if buffs["defend"] else 0)
        ui.bad(("★ КРИТИЧНЕ ПОРАНЕННЯ! " if crit else "") + f"{e.name} {verb}: −{taken} здоров'я.")
        if crit and not buffs["bleed"]:
            buffs["bleed"] = 3
            ui.bad("Броня пробита — відкрита рана кровоточить (−2/хід, зупиняє ін'єкція).")
        if p.hp <= 0:
            return


def fight(p: Character, enemies: list[Enemy]) -> None:
    """Бій до перемоги. Кидає PlayerDied / PlayerFell."""
    ui.rule("⚔  БІЙ  ⚔", "red")
    ui.info("Супротивники: " + ", ".join(e.name for e in enemies), "bold red")
    buffs = {"bless": 0, "rage": 0, "defend": 0, "bleed": 0}
    wound = _wound_level(p)
    _fear_check(p, enemies)
    rnd = 1
    while True:
        if p.fallen:
            raise PlayerFell()
        ui.rule(f"Раунд {rnd}", "red")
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
        acted = False
        while not acted:
            ammo, gren, med = (p.inventory.get(k, 0) for k in ("bolt_ammo", "grenade", "medkit"))
            c = ui.choose([
                f"Болтерна черга (2 набої; є {ammo}) — d20, шкода 2d6+4",
                "Ланцюговий меч — d20 +1, шкода 2d6+Сила/2+2",
                f"Осколкова граната (є {gren}) — 3d6 усім ворогам",
                f"Медична ін'єкція (є {med}) — лікує, зупиняє кровотечу",
                f"Молитва (запас Віри {p.faith_pool}) — d20+Віра проти 12",
                "Бойова стійка — +3 до захисту, +2 поглинання",
            ], "Ваша дія")
            if c == 0:
                if ammo < 2:
                    ui.bad("Магазин порожній. Оберіть інше.")
                    continue
                p.inventory["bolt_ammo"] -= 2
                _attack(p, buffs, _pick_target(enemies), melee=False)
            elif c == 1:
                _attack(p, buffs, _pick_target(enemies), melee=True)
            elif c == 2:
                if not p.use_item("grenade"):
                    ui.bad("Гранат немає.")
                    continue
                ui.info("Ви вириваєте чеку й жбурляєте гранату у натовп!", "bold")
                for e in [x for x in enemies if x.alive]:
                    dmg = max(1, roll_dice(3, 6) - e.armor // 2)
                    e.hp = max(0, e.hp - dmg)
                    ui.good(f"Вибух шматує {e.name}: {dmg} шкоди.")
            elif c == 3:
                if not p.use_item("medkit"):
                    ui.bad("Ін'єкцій немає.")
                    continue
                healed = p.heal(10 + d(6) + p.stat("endurance") // 2)
                buffs["bleed"] = 0
                ui.good(f"Бойові стимулятори вливаються в кров: +{healed} здоров'я, кровотеча зупинена.")
            elif c == 4:
                _pray(p, buffs)
            else:
                buffs["defend"] = 1
                ui.info("Ви стаєте за щитом броні, зустрічаючи удари на бронеплитах.")
            acted = True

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
