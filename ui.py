"""Інтерфейс терміналу: кольоровий вивід (rich), заставка, меню."""
import os
import time

from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.markup import escape
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

THEME = Theme({
    "sapphire": "#699cff",
    "steel": "#304969",
    "ice": "#c2d9fa",
    "muted": "#91a7c4",
    "gold": "#ecc477",
    "ember": "#f58b86",
    "mint": "#80d7b1",
    "bold sapphire": "bold #699cff",
    "bold ice": "bold #c2d9fa",
    "italic ice": "italic #c2d9fa",
    "italic muted": "italic #91a7c4",
    "italic bold gold": "italic bold #ecc477",
    "bold gold": "bold #ecc477",
    "bold ember": "bold #f58b86",
    "bold mint": "bold #80d7b1",
})
console = Console(highlight=False, theme=THEME)
RULE_STYLES = {
    "blue": "sapphire",
    "bright_blue": "sapphire",
    "green": "mint",
    "red": "ember",
    "yellow": "gold",
}
FAST = os.environ.get("SHIELDS_FAST") == "1"  # без пауз (для тестів)


class QuitToMenu(Exception):
    """Гравець хоче вийти до головного меню (або закінчився ввід)."""


CREST = (
    ("steel",    "╔══════╦══════╗"),
    ("sapphire", "║╲     ◆     ╱║"),
    ("sapphire", "║ ╲   ╱ ╲   ╱ ║"),
    ("ice",      "║  ◆─╱   ╲─◆  ║"),
    ("ice",      "║   ╲╲   ╱╱   ║"),
    ("sapphire", "╲    ╲╲ ╱╱    ╱"),
    ("sapphire", " ╲     ◆     ╱ "),
    ("steel",    "  ╰────▼────╯  "),
)


def show_banner() -> None:
    console.clear()
    crest = Text("\n").join(Text(line.center(17), style) for style, line in CREST)
    title = Text("САПФІРОВІ ЩИТИ", "bold ice", justify="center")
    subtitle = Text("Орден Безсмертного Владики", "gold", justify="center")
    motto = Text("«У 41-му тисячолітті є лише війна. І лише вірні витримають її.»",
                 "italic muted", justify="center")
    console.print(Align.center(Panel(
        Group(Align.center(crest), Text(), title, subtitle, Text(), motto),
        box=box.DOUBLE, border_style="sapphire", padding=(1, 2),
        width=min(console.width, 68),
    )))


def pause(text: str = "Натисніть Enter, щоб продовжити…") -> None:
    if FAST:
        return
    try:
        console.input(f"[muted]{escape(text)}[/]")
    except EOFError:
        raise QuitToMenu()


def sleep(sec: float) -> None:
    if not FAST:
        time.sleep(sec)


def rule(title: str, style: str = "blue") -> None:
    console.print()
    accent = RULE_STYLES.get(style, style)
    console.print(Rule(Text(title, f"bold {accent}"), style=accent, align="left"))


def narrate(text: str, title: str | None = None) -> None:
    """Опис сцени."""
    console.print()
    heading = Text(title, "bold ice") if title else None
    console.print(Panel(Text(text, "ice"), title=heading, title_align="left",
                        box=box.ROUNDED, border_style="sapphire", padding=(1, 2),
                        width=min(console.width, 96)))


def litany(text: str) -> None:
    console.print()
    console.print(Align.center(f"[italic bold gold]✠ {text} ✠[/]"))


def say(speaker: str, text: str, color: str = "cyan") -> None:
    console.print(f"\n[bold {RULE_STYLES.get(color, color)}]{escape(speaker)}[/]  [italic ice]«{escape(text)}»[/]")


def info(text: str, style: str = "white") -> None:
    console.print(f"[{style}]{text}[/]")


def good(text: str) -> None:
    console.print(f"[bold mint]{escape(text)}[/]")


def bad(text: str) -> None:
    console.print(f"[bold ember]{escape(text)}[/]")


def warn(text: str) -> None:
    console.print(f"[bold gold]{escape(text)}[/]")


def choose(options: list[str], prompt: str = "Ваш вибір") -> int:
    """Показує нумероване меню, повертає індекс (0-based)."""
    console.print()
    menu = Table.grid(padding=(0, 2))
    menu.add_column(style="bold sapphire", justify="right", no_wrap=True)
    menu.add_column()
    for i, opt in enumerate(options, 1):
        menu.add_row(f"{i:02}", Text.from_markup(opt))
    console.print(Panel(menu, title=Text(prompt, "bold ice"), title_align="left",
                        box=box.ROUNDED, border_style="steel", padding=(0, 1),
                        width=min(console.width, 96)))
    while True:
        try:
            raw = console.input("[bold sapphire]› [/]").strip()
        except EOFError:
            raise QuitToMenu()
        try:
            number = int(raw) if raw.isdecimal() else 0
        except ValueError:
            number = 0
        if 1 <= number <= len(options):
            return number - 1
        console.print("[ember]Оберіть номер зі списку.[/]")


def ask_text(prompt: str, default: str = "") -> str:
    try:
        raw = console.input(f"[bold sapphire]{escape(prompt)} › [/]").strip()
    except EOFError:
        raise QuitToMenu()
    return raw or default


def confirm(question: str) -> bool:
    return choose(["Так", "Ні"], question) == 0


def bar(cur: int, mx: int, width: int = 20, color: str = "green") -> str:
    mx = max(mx, 1)
    filled = max(0, min(width, round(width * cur / mx)))
    return f"[{color}]{'━' * filled}[/][steel]{'─' * (width - filled)}[/] {cur}/{mx}"


def show_status(p) -> None:
    hp_color = "mint" if p.wound_penalty == 0 else "gold" if p.wound_penalty == 1 else "ember"
    doubt_color = "muted" if p.doubt < 4 else "gold" if p.doubt < 7 else "ember"
    meters = (
        ("Здоров'я", bar(p.hp, p.max_hp, 12, hp_color)),
        ("Віра", bar(p.faith_pool, p.max_faith, 10, "sapphire")),
        ("Сумнів", bar(p.doubt, 10, 10, doubt_color)),
    )
    status = Table.grid(padding=(0, 2))
    if console.width >= 72:
        for _ in meters:
            status.add_column(no_wrap=True)
        status.add_row(*(Text(label, "muted") for label, _ in meters))
        status.add_row(*(meter for _, meter in meters))
    else:
        status.add_column(style="muted")
        status.add_column()
        for label, meter in meters:
            status.add_row(label, meter)
    console.print(Panel(status, title=Text(f"{p.name} · рівень {p.level}", "bold ice"), title_align="left",
                        box=box.ROUNDED, border_style="steel", padding=(0, 1),
                        width=min(console.width, 96)))


def show_sheet(p) -> None:
    """Лист героя в дусі «Бойцовського клубу»: характеристики, похідні, навички, спорядження."""
    from character import SKILLS, STAT_LABELS
    from items import GEAR, ITEM_NAMES, RELICS, SLOT_LABELS, describe_bonus
    effects = {
        "strength": f"шкода меча +{p.stat('strength') // 2}",
        "agility": f"уворот: ворогам −{p.dodge} до влучання",
        "intuition": f"крит болтера від {p.crit_threshold('bolter')} на d20",
        "endurance": f"макс. здоров'я {p.max_hp}",
        "skill": f"+{p.stat('skill')} до влучання",
        "faith": f"запас Віри {p.max_faith}",
    }
    t = Table(title=Text(f"Брат-лицар {p.name} · рівень {p.level}", "bold ice"), box=box.ROUNDED,
              border_style="steel", header_style="bold sapphire", title_justify="left")
    t.add_column("Характеристика")
    t.add_column("Знач.", justify="right", style="gold")
    t.add_column("Що дає", style="muted")
    for key, label in STAT_LABELS.items():
        extra = p.bonus(key)
        t.add_row(label, f"{p.stats[key]}" + (f" (+{extra})" if extra else ""), effects[key])
    t.add_row("Броня", str(p.armor), f"поглинає {p.armor // 2} шкоди; блок зон: {p.blocks}")
    console.print(t)
    show_status(p)
    nxt = p.xp_next
    xp_line = f"Досвід {p.xp}" + (f" / {nxt}" if nxt else " (максимум)")
    console.print(f"[bold]{xp_line}[/] · кредити [gold]{p.credits} кр.[/] · вбито ворогів {p.kills}")
    if p.stat_points or p.skill_points:
        console.print(f"[bold gold]★ Вільні очки: характеристики {p.stat_points}, навички {p.skill_points}[/]")
    ranks = ", ".join(f"{SKILLS[k][0]} {v}" for k, v in p.mastery.items() if v) or "поки що немає"
    console.print(f"[bold]Майстерність:[/] {ranks}")
    for slot, label in SLOT_LABELS.items():
        g = GEAR[p.gear[slot]]
        console.print(f"[bold]{label}:[/] {g['name']} ({describe_bonus(g['bonus'])})")
    inv = ", ".join(f"{ITEM_NAMES[k]}: {v}" for k, v in p.inventory.items())
    console.print(f"[bold]Припаси:[/] {inv}")
    if p.relics:
        console.print("[bold]Реліквії:[/] " + "; ".join(
            f"{RELICS[r]['name']} ({RELICS[r]['desc']})" for r in p.relics))
