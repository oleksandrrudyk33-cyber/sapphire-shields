"""ШІ-ведучий: описи сцен і діалоги від Claude, якщо задано ANTHROPIC_API_KEY.
Без ключа (або при помилці мережі) працюють заготовлені тексти."""
import os

MODEL = os.environ.get("SHIELDS_MODEL", "claude-sonnet-5-5")

SYSTEM = (
    "Ти — Ведучий текстової гри в стилі grimdark sci-fi. 41-ше тисячоліття, вмираюча Імперія "
    "під владою Безсмертного Владики. Гравець — брат-лицар ордену «Сапфірові Щити» у синій силовій броні. "
    "Вороги: зеленошкірі дикуни, культисти Хаосу, древні механічні мерці. "
    "Тон: епічний, похмурий, урочистий, з молитвами й пафосом. "
    "Пиши ЛИШЕ українською, 2–4 речення, без markdown, без списків і без ігрової механіки (цифр, кидків). "
    "Не вирішуй за гравця, що він робить чи відчуває. Використовуй надану інформацію як факти."
)


class AIDirector:
    def __init__(self):
        self.client = None
        self.warned = False
        key = os.environ.get("ANTHROPIC_API_KEY")
        if key:
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=key, timeout=25.0, max_retries=1)
            except Exception:
                self.client = None

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def _ask(self, prompt: str, fallback: str) -> str:
        if not self.client:
            return fallback
        try:
            resp = self.client.messages.create(
                model=MODEL, max_tokens=400, system=SYSTEM,
                messages=[{"role": "user", "content": prompt}])
            text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
            return text or fallback
        except Exception:
            # Мережа/ключ/ліміти — тихо переходимо на заготовлені тексти.
            self.client = None
            self.warned = True
            return fallback

    def scene(self, task: str, context: str, fallback: str) -> str:
        return self._ask(f"Контекст: {context}\nЗавдання: {task}", fallback)

    def dialogue(self, speaker: str, situation: str, context: str, fallback: str) -> str:
        return self._ask(
            f"Контекст: {context}\nСитуація: {situation}\n"
            f"Напиши одну репліку персонажа «{speaker}» (без лапок і без імені на початку).", fallback)
