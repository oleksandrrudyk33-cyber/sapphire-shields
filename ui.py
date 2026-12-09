"""Інтерфейс терміналу: кольоровий вивід (rich), заставка, меню."""
import os
import time

from rich.align import Align
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table

console = Console(highlight=False)
FAST = os.environ.get("SHIELDS_FAST") == "1"  # без пауз (для тестів)


class QuitToMenu(Exception):
    """Гравець хоче вийти до головного меню (або закінчився ввід)."""


BANNER = r"""
            ╔═══════════════════════════╗
        ╔═══╝   ◆         ┃         ◆   ╚═══╗
        ║                ┏┻┓                ║
        ║       ═════════╋╋╋═════════       ║
        ║                ┃┃┃                ║
        ║       ◆        ┃┃┃        ◆       ║
        ╚╗               ┃┃┃               ╔╝
         ╚╗              ┃┃┃              ╔╝
          ╚╗             ╋╋╋             ╔╝
           ╚╗            ▼▼▼            ╔╝
            ╚╗                         ╔╝
             ╚═╗                     ╔═╝
               ╚═══╗             ╔═══╝
                   ╚═════╦═════╝
                         ▼
"""

def show_banner() -> None:
    console.clear()
    console.print(Align.center(f"[bold blue]{BANNER}[/]"))
    console.print(Align.center("[bold bright_blue]С А П Ф І Р О В І   Щ И Т И[/]"))
    console.print(Align.center("[dim blue]— Орден Безсмертного Владики —[/]"))
    console.print()
    console.print(Align.center(
        "[italic yellow]«У 41-му тисячолітті є лише війна. І лише вірні витримають її.»[/]"))
    console.print()


def pause(text: str = "Натисніть Enter, щоб продовжити…") -> None:
    if FAST:
        return
    try:
        console.input(f"[dim]{text}[/]")
    except EOFError:
        raise QuitToMenu()


def sleep(sec: float) -> None:
    if not FAST:
        time.sleep(sec)


def rule(title: str, style: str = "blue") -> None:
    console.print()
    console.print(Rule(f"[bold]{title}[/]", style=style))


def narrate(text: str, title: str | None = None) -> None:
    """Опис сцени."""
    console.print()
    console.print(Panel(text, title=title, title_align="left",
                        border_style="blue", padding=(1, 2)))


def litany(text: str) -> None:
    console.print()
    console.print(Align.center(f"[italic bold yellow]✠ {text} ✠[/]"))


def say(speaker: str, text: str, color: str = "cyan") -> None:
    console.print(f"\n[bold {color}]{escape(speaker)}:[/] [italic]«{text}»[/]")


def info(text: str, style: str = "white") -> None:
    console.print(f"[{style}]{text}[/]")


def good(text: str) -> None:
    console.print(f"[bold green]{text}[/]")


def bad(text: str) -> None:
    console.print(f"[bold red]{text}[/]")


def warn(text: str) -> None:
    console.print(f"[bold yellow]{text}[/]")


def choose(options: list[str], prompt: str = "Ваш вибір") -> int:
    """Показує нумероване меню, повертає індекс (0-based)."""
    console.print()
    for i, opt in enumerate(options, 1):
        console.print(f"  [bold bright_blue]{i}[/]) {opt}")
    while True:
        try:
            raw = console.input(f"[bold cyan]{prompt} ▸ [/]").strip()
        except EOFError:
            raise QuitToMenu()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return int(raw) - 1
        console.print("[red]Оберіть номер зі списку.[/]")


def ask_text(prompt: str, default: str = "") -> str:
    try:
        raw = console.input(f"[bold cyan]{prompt} ▸ [/]").strip()
    except EOFError:
        raise QuitToMenu()
    return raw or default


def confirm(question: str) -> bool:
    return choose(["Так", "Ні"], question) == 0


def bar(cur: int, mx: int, width: int = 20, color: str = "green") -> str:
    mx = max(mx, 1)
    filled = max(0, min(width, round(width * cur / mx)))
    return f"[{color}]{'█' * filled}[/][dim]{'░' * (width - filled)}[/] {cur}/{mx}"


def show_status(p) -> None:
    hp_color = "green" if p.hp > p.max_hp * 0.6 else "yellow" if p.hp > p.max_hp * 0.33 else "red"
    doubt_color = "green" if p.doubt < 4 else "yellow" if p.doubt < 7 else "red"
    console.print(
        f"[bold]{escape(p.name)}[/]  "
        f"Здоров'я {bar(p.hp, p.max_hp, 16, hp_color)}  "
        f"Віра {bar(p.faith_pool, p.max_faith, 10, 'bright_blue')}  "
        f"Сумнів {bar(p.doubt, 10, 10, doubt_color)}")


def show_sheet(p) -> None:
    from items import ITEM_NAMES, RELICS
    t = Table(title=f"Брат-лицар {escape(p.name)}", border_style="blue")
    t.add_column("Характеристика")
    t.add_column("Значення", justify="right")
    t.add_row("Сила", str(p.stat("strength")))
    t.add_row("Витривалість", str(p.stat("endurance")))
    t.add_row("Вміння зі зброєю", str(p.stat("skill")))
    t.add_row("Віра", str(p.stat("faith")))
    t.add_row("Броня (силова)", str(p.armor))
    t.add_row("Рівень / вбито ворогів", f"{p.level} / {p.kills}")
    console.print(t)
    show_status(p)
    inv = ", ".join(f"{ITEM_NAMES[k]}: {v}" for k, v in p.inventory.items())
    console.print(f"[bold]Спорядження:[/] Болтер, ланцюговий меч · {inv}")
    if p.relics:
        console.print("[bold]Реліквії:[/] " + "; ".join(
            f"{RELICS[r]['name']} ({RELICS[r]['desc']})" for r in p.relics))
