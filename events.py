"""Випадкові події між сценами."""
import random

import ui
from combat import d


def _shrine(g):
    ui.rule("ПОДІЯ: Руїни святині", "yellow")
    ui.narrate("Серед уламків стоїть напівзруйнований вівтар Безсмертного Владики. Свічка в нішi "
               "дивом ще тліє, кидаючи тремтливе світло на обпалені письмена.")
    c = ui.choose(["Помолитися перед вівтарем", "Пройти мимо — часу немає"])
    if c == 0:
        g.player.change_faith(2)
        g.player.add_doubt(-1)
        ui.good("Тиха літанія повертає спокій. Віра +2, Сумнів −1.")
    else:
        g.flags["duty"] += 1
        ui.info("Ви відвертаєтесь. Місія важливіша за пам'ять.")


def _ammo_crate(g):
    ui.rule("ПОДІЯ: Скриня з набоями", "yellow")
    ui.narrate("Під завалом виблискує скриня зі знаком Імперії. Замок обліплений дротами — "
               "схоже, її мінували.")
    c = ui.choose(["Обережно обеззброїти пастку (Вміння)", "Висадити замок силою (Сила)"])
    stat = "skill" if c == 0 else "strength"
    roll = d(20)
    total = roll + g.player.stat(stat)
    ui.info(f"d20={roll} + {g.player.stat(stat)} = {total} проти 13")
    if total >= 13 or roll == 20:
        n = random.randint(6, 10)
        g.player.add_item("bolt_ammo", n)
        ui.good(f"Скриня відкрита: +{n} болтерних набоїв.")
        if random.random() < 0.3:
            g.player.add_item("grenade", 1)
            ui.good("Знайдено також гранату.")
    else:
        dmg = g.player.take_damage(random.randint(4, 8))
        ui.bad(f"Вибух! −{dmg} здоров'я. Набої знищено.")
        if g.player.hp <= 0:
            g.player.hp = 1
            ui.warn("Броня ледь стримала вибух — ви на межі життя.")


def _wounded_servitor(g):
    ui.rule("ПОДІЯ: Покалічений слуга-механ", "yellow")
    ui.narrate("Напівспалений слуга-механ повзе до вас, скрипучи: «Дух… машини… вмирає…». "
               "З його грудей стирчать обірвані кабелі.")
    c = ui.choose(["Витратити ін'єкцію-мастило, щоб полагодити його",
                   "Здійснити обряд милосердя — і вшанувати його службу",
                   "Залишити як є"])
    if c == 0 and g.player.use_item("medkit"):
        g.flags["mercy"] += 1
        g.player.change_faith(1)
        g.player.add_item("bolt_ammo", 6)
        ui.good("Слуга оживає й віддає вам запасні набої. Віра +1.")
    elif c == 0:
        ui.bad("У вас немає зайвих ін'єкцій.")
    elif c == 1:
        g.player.change_faith(1)
        ui.good("Тихий обряд. Дух машини відходить із миром. Віра +1.")
    else:
        g.flags["duty"] += 1


def _whisper(g):
    ui.rule("ПОДІЯ: Шепіт у вокс-ефірі", "red")
    ui.narrate("Вокс-приймач у шоломі раптом оживає: крізь тріск лунає знайомий голос загиблого "
               "побратима. «Приєднуйся, брате… тут немає болю…»")
    ok, roll = (lambda r: (r + g.player.stat("faith") >= 12, r))(d(20))
    ui.info(f"Випробування Віри: d20={roll} + {g.player.stat('faith')} проти 12")
    if ok:
        g.player.change_faith(1)
        ui.good("«Ти не він. Він мертвий і спочиває.» Ви вимикаєте вокс. Віра +1.")
    else:
        g.player.add_doubt(1)
        ui.bad("Ви слухаєте на мить довше, ніж варто. Сумнів +1.")


def _survivor(g):
    ui.rule("ПОДІЯ: Вцілілий", "yellow")
    ui.narrate("З-під плит виповзає виснажений цивільний. Він тремтить, побачивши синю броню — "
               "і вперше за дні шепоче: «Ви… справжні?»")
    c = ui.choose(["Поділитися пайком і вказати безпечний шлях",
                   "Наказати йому мовчки йти до сховища",
                   "Обшукати його речі: кожен ресурс важливий"])
    if c == 0:
        g.flags["mercy"] += 1
        g.player.heal(8)
        g.player.change_faith(1)
        ui.good("Він зі сльозами дякує й розповідає про безпечний прохід. +8 здоров'я, Віра +1.")
    elif c == 1:
        g.flags["duty"] += 1
        ui.info("Він киває і зникає в тінях.")
    else:
        g.flags["duty"] += 1
        g.player.add_doubt(1)
        g.player.add_item("medkit", 1)
        ui.warn("У торбі знаходиться ін'єкція. Погляд цивільного позбавляє вас спокою. Сумнів +1.")


def _relic_find(g):
    ui.rule("ПОДІЯ: Давній схрон", "yellow")
    ui.narrate("Звалена колона відкриває прихований схрон — ряд залізних скринь зі знаками "
               "давніх лицарів.")
    options = [r for r in ("litany_scroll", "prophet_eye", "saint_plate", "iron_gauntlet")
               if r not in g.player.relics]
    if options:
        g.gain_relic(random.choice(options))
    else:
        g.player.add_item("medkit", 1)
        ui.good("Усередині — лише медичні запаси. +1 ін'єкція.")


def _rest(g):
    ui.rule("ПОДІЯ: Тиха мить", "yellow")
    ui.narrate("Бій на хвилину стихає. Ви чистите зброю й проказуєте Літанію Очищення — "
               "освячене масло лягає на розбиту броню.")
    g.player.heal(10)
    g.player.change_faith(1)
    ui.good("+10 здоров'я, Віра +1.")


def _ambush(g, faction):
    ui.rule("ПОДІЯ: ЗАСІДКА!", "red")
    ui.narrate("Тиша виявляється оманливою — з руїн виринають тіні!")
    pool = {"ork": ["ork_grunt", "ork_grunt"], "cult": ["cultist", "cultist"],
            "mech": ["mech_scarab", "mech_scarab", "mech_scarab"]}
    g.fight(*pool.get(faction, ["cultist"]))


EVENTS = [_shrine, _ammo_crate, _wounded_servitor, _whisper, _survivor, _relic_find, _rest]


def random_event(g, faction: str) -> None:
    if random.random() < 0.3:
        _ambush(g, faction)
    else:
        random.choice(EVENTS)(g)
    ui.pause()
