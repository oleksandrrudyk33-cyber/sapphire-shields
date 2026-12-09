"""Збереження та завантаження гри у JSON."""
import json
import re
from datetime import datetime
from pathlib import Path

SAVE_DIR = Path(__file__).resolve().parent / "saves"
VERSION = 2
SUPPORTED = (1, 2)  # версія 1 (до системи прокачки) завантажується з доповненням полів


class SaveError(Exception):
    pass


def _path(slot: str) -> Path:
    safe = re.sub(r"[^\w\-]", "_", slot.strip(), flags=re.UNICODE) or "slot"
    return SAVE_DIR / f"{safe}.json"


def save_game(slot: str, state: dict) -> Path:
    SAVE_DIR.mkdir(exist_ok=True)
    data = dict(state, version=VERSION, saved_at=datetime.now().isoformat(timespec="seconds"))
    path = _path(slot)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    return path


def load_game(slot: str) -> dict:
    path = _path(slot)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SaveError("Збереження не знайдено.")
    except (json.JSONDecodeError, OSError) as e:
        raise SaveError(f"Файл пошкоджено: {e}")
    if not isinstance(data, dict) or data.get("version") not in SUPPORTED:
        raise SaveError("Невідома версія збереження.")
    for key in ("player", "mission", "step", "flags"):
        if key not in data:
            raise SaveError(f"У збереженні бракує поля «{key}».")
    return data


def list_saves() -> list[tuple[str, dict]]:
    """[(slot, data)], найновіші першими; пошкоджені файли пропускаються."""
    out = []
    if SAVE_DIR.exists():
        for p in sorted(SAVE_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
            try:
                out.append((p.stem, load_game(p.stem)))
            except SaveError:
                continue
    return out
