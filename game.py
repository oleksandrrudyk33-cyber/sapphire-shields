"""Стан кампанії та головний ігровий цикл."""
import random

import saves
import ui
from ai import AIDirector
from character import Character, PlayerDied
from combat import fight, make_enemy, make_trainer
from items import ITEM_NAMES
from progression import develop_menu, gain_xp, pending_points, shop_menu

DEFAULT_FLAGS = {
    "mercy": 0,             # милосердя (врятовані, пощада)
    "duty": 0,              # обов'язок (виконані накази, суворість)
    "civilians_saved": False,
    "commander_pleased": False,
    "commander_displeased": False,
    "lira_ally": False,
    "prophet_betrayed": False,
    "chaos_gifts": 0,       # прийняті дари Хаосу
    "artifact_used": False,
    "weak_point_known": False,
}


class Game:
    def __init__(self, player: Character, ai: AIDirector | None = None,
                 mission: int = 0, step: int = 0, flags: dict | None = None):
        self.player = player
        self.ai = ai or AIDirector()
        self.mission = mission
        self.step = step
        self.flags = dict(DEFAULT_FLAGS)
        if flags:
            self.flags.update(flags)
        self.finished = False
        self.spars_left = 2

    # ---------- текст (ШІ або заготовка) ----------
    def context(self) -> str:
        p, f = self.player, self.flags
        return (f"Герой: брат-лицар {p.name}; здоров'я {p.hp}/{p.max_hp}; сумнів {p.doubt}/10; "
                f"врятував цивільних: {f['civilians_saved']}; виконував накази суворо: {f['duty'] > f['mercy']}.")

    def narrate(self, task: str, fallback: str, title: str | None = None) -> None:
        ui.narrate(self.ai.scene(task, self.context(), fallback), title)

    def talk(self, speaker: str, situation: str, fallback: str, color: str = "cyan") -> None:
        ui.say(speaker, self.ai.dialogue(speaker, situation, self.context(), fallback), color)

    # ---------- бій і події ----------
    def enemy(self, key: str, **overrides):
        """Ворог із поправкою на складність поточної місії."""
        return make_enemy(key, tier=min(self.mission, 2), **overrides)

    def reward(self, defeated) -> None:
        """Здобич і досвід за переможених ворогів."""
        p = self.player
        credits = sum(e.credits for e in defeated)
        if credits:
            p.credits += credits
            ui.info(f"Здобич: +{credits} кр. (разом {p.credits})", "gold")
        gain_xp(p, sum(e.xp for e in defeated))

    def fight(self, *enemies) -> None:
        group = [self.enemy(e) if isinstance(e, str) else e for e in enemies]
        defeated = fight(self.player, group)
        p = self.player
        got = p.heal(max(4, p.max_hp // 3))
        ui.info(f"Генетичні імпланти зшивають рани: +{got} здоров'я.", "green")
        self.reward(defeated)
        if pending_points(p):
            ui.warn("★ Є нерозподілені очки! Відкрийте «Розвиток героя» на привалі.")
        ui.pause()

    def spar(self) -> None:
        """Тренувальний бій на полігоні: безпечний спосіб заробити досвід і кредити."""
        p = self.player
        if self.spars_left <= 0:
            ui.warn("Полігон закрито до наступного етапу походу — сервітори на перезарядці.")
            return
        c = ui.choose([
            "Сервітор-манекен — легкий (менше досвіду)",
            "Бойовий сервітор — рівний бій",
            "Вартовий-інструктор — важкий (більше досвіду та кредитів)",
            "Назад",
        ], f"Полігон (спроб до наступного етапу: {self.spars_left})")
        if c == 3:
            return
        self.spars_left -= 1
        trainer = make_trainer(p.level, c)
        try:
            defeated = fight(p, [trainer])
        except PlayerDied:
            p.hp = max(1, p.max_hp // 4)
            ui.warn("Вас «вбили» на тренуванні. Апотекарій заклеює вам ребра, нічого серйозного.")
            return
        self.reward(defeated)

    def gain_relic(self, key: str) -> None:
        from items import RELICS
        self.player.add_relic(key)
        ui.good(f"Здобуто реліквію: {RELICS[key]['name']} ({RELICS[key]['desc']}).")

    # ---------- меню між сценами ----------
    def pause_menu(self) -> None:
        """Показується перед кожною сценою. Тут же — автозбереження."""
        saves.save_game("autosave", self.to_dict())
        while True:
            ui.console.print()
            ui.show_status(self.player)
            mark = " ★" if pending_points(self.player) else ""
            c = ui.choose(["Рушити далі", "Лист персонажа та спорядження",
                           f"Розвиток героя (очки: {self.player.stat_points}/{self.player.skill_points}){mark}",
                           "Квартирмейстер (магазин)", "Полігон (тренувальний бій)",
                           "Ін'єкція (лікування)", "Зберегти гру", "Вийти до головного меню"],
                          "Привал")
            if c == 0:
                return
            if c == 1:
                ui.show_sheet(self.player)
            elif c == 2:
                develop_menu(self.player)
            elif c == 3:
                shop_menu(self.player)
            elif c == 4:
                self.spar()
            elif c == 5:
                p = self.player
                if p.hp >= p.max_hp:
                    ui.info("Ви цілком здорові.")
                elif p.use_item("medkit"):
                    ui.good(f"Ін'єкція: +{p.heal(12 + p.stat('endurance') // 2 + 2 * p.mastery['medic'])} здоров'я.")
                else:
                    ui.bad("Ін'єкцій не лишилось.")
            elif c == 6:
                slot = ui.ask_text("Назва слоту", "slot1")
                path = saves.save_game(slot, self.to_dict())
                ui.good(f"Збережено: {path.name}")
            else:
                if ui.confirm("Вийти? Незбережений прогрес (окрім автозбереження) буде втрачено"):
                    raise ui.QuitToMenu()

    # ---------- головний цикл ----------
    def run(self) -> None:
        from events import random_event
        from story import MISSIONS
        while self.mission < len(MISSIONS) and not self.finished:
            m = MISSIONS[self.mission]
            while self.step < len(m.steps) and not self.finished:
                self.spars_left = 2
                self.pause_menu()
                m.steps[self.step](self)
                self.step += 1
                if 0 < self.step < len(m.steps) - 1 and random.random() < 0.4 and not self.finished:
                    random_event(self, m.faction)
            if self.finished:
                break
            self.mission += 1
            self.step = 0

    # ---------- збереження ----------
    def to_dict(self) -> dict:
        return {"player": self.player.to_dict(), "mission": self.mission,
                "step": self.step, "flags": self.flags}

    @classmethod
    def from_dict(cls, data: dict, ai: AIDirector | None = None) -> "Game":
        try:
            return cls(Character.from_dict(data["player"]), ai, int(data["mission"]),
                       int(data["step"]), dict(data["flags"]))
        except (KeyError, TypeError, ValueError) as e:
            raise saves.SaveError(f"Некоректні дані збереження: {e}")
