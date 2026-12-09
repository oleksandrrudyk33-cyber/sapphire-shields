#!/usr/bin/env python3
"""Сапфірові Щити — консольна текстова RPG у стилі grimdark sci-fi."""
import sys

import saves
import ui
from ai import AIDirector
from character import STAT_LABELS, Character, PlayerDied, PlayerFell
from game import Game


def create_character() -> Character:
    ui.rule("ПОСВЯТА В ЛИЦАРІ", "blue")
    name = ui.ask_text("Ім'я брата-лицаря", "Аврелій")[:30]
    presets = {
        "Штурмовик (Сила 6, Витрив. 5, решта по 3)":
            dict(strength=6, agility=3, intuition=3, endurance=5, skill=3, faith=3),
        "Стрілець (Вміння 6, Спритн. 4, Інтуїція 4, решта по 3)":
            dict(strength=3, agility=4, intuition=4, endurance=3, skill=6, faith=3),
        "Воїн-ревнитель (Віра 6, Сила 4, Витрив. 4, решта по 3)":
            dict(strength=4, agility=3, intuition=3, endurance=4, skill=3, faith=6),
        "Свій розподіл (по 3 + 5 очок)": None,
    }
    keys = list(presets)
    c = ui.choose(keys, "Обітниця")
    stats = presets[keys[c]]
    if stats is None:
        stats = {k: 3 for k in STAT_LABELS}
        left = 5
        while left > 0:
            opts = [f"{STAT_LABELS[k]}: {stats[k]}" for k in STAT_LABELS]
            i = ui.choose(opts, f"Додати очко (лишилось {left})")
            k = list(STAT_LABELS)[i]
            if stats[k] >= 8:
                ui.bad("Максимум на старті — 8.")
                continue
            stats[k] += 1
            left -= 1
    p = Character(name=name, stats=dict(stats))
    ui.good(f"Брат {name}, у сині лати одягнений, готовий до служби.")
    ui.show_sheet(p)
    ui.pause()
    return p


def play(game: Game) -> None:
    try:
        game.run()
    except PlayerDied:
        ui.rule("ВИ ЗАГИНУЛИ", "red")
        ui.narrate("Ваше серце зупинилося. Над полем бою стелиться дим, а вціліла зброя стоїть "
                   "у попелі, наче надгробок. Орден запише ваше ім'я в Книгу Полеглих. "
                   "Але війна не чекає.", "СМЕРТЬ")
        ui.info("Завантажте збереження (є автозбереження) та спробуйте інший підхід.", "yellow")
    except PlayerFell:
        ui.rule("ПАДІННЯ", "red")
        ui.narrate("Шепіт став гучнішим за літанії. Ви опускаєте болтер — і повертаєте його проти "
                   "побратимів. Сині лати вкриваються багряними письменами. Сапфірового Щита більше немає.",
                   "СУМНІВ ПЕРЕМОГ")
    except ui.QuitToMenu:
        pass
    ui.pause("Enter — до головного меню…")


def load_menu() -> Game | None:
    items = saves.list_saves()
    if not items:
        ui.warn("Збережень немає.")
        ui.pause()
        return None
    labels = []
    for slot, d in items:
        p = d["player"]
        labels.append(f"{slot} — {p['name']}, місія {d['mission'] + 1}, "
                      f"здоров'я {p['hp']}, збережено {d['saved_at']}")
    labels.append("Назад")
    i = ui.choose(labels, "Оберіть збереження")
    if i == len(items):
        return None
    try:
        return Game.from_dict(items[i][1], ai=AIDirector())
    except saves.SaveError as e:
        ui.bad(str(e))
        ui.pause()
        return None


def main() -> None:
    ai = AIDirector()
    while True:
        try:
            ui.show_banner()
            if ai.enabled:
                ui.info(f"ШІ-ведучий активний (Claude, {__import__('ai').MODEL})", "green")
            else:
                ui.info("ШІ-ведучий вимкнено (немає ANTHROPIC_API_KEY) — заготовлені тексти.", "dim")
            c = ui.choose(["Нова гра", "Завантажити гру", "Вихід"], "Головне меню")
            if c == 0:
                game = Game(create_character(), ai)
                play(game)
            elif c == 1:
                game = load_menu()
                if game:
                    play(game)
            else:
                ui.console.print("[italic yellow]Хай береже вас Безсмертний Владика.[/]")
                return
        except ui.QuitToMenu:
            ui.console.print("\n[dim]Ввід закрито. Вихід.[/]")
            return
        except KeyboardInterrupt:
            ui.console.print("\n[dim]Перервано. Вихід.[/]")
            return


if __name__ == "__main__":
    sys.exit(main())
