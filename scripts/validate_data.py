"""Проверка data/*.json: ловит ошибки до публикации (CI и ручной запуск)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("ru", "uz")
errors: list[str] = []


def load(name: str):
    try:
        return json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{name}.json не читается: {exc}")
        return None


def has_file(path: str | None) -> bool:
    return not path or path.startswith(("http://", "https://")) or (ROOT / "miniapp" / "public" / path).exists()


events = load("events") or []
venues = load("venues") or []
settings = load("settings") or {}

seen = set()
for event in events:
    eid = event.get("id")
    label = f"событие {eid}"
    if eid in seen:
        errors.append(f"{label}: повторяющийся id")
    seen.add(eid)
    for lang in LANGS:
        if not (event.get("title") or {}).get(lang):
            errors.append(f"{label}: нет title.{lang}")
        if not (event.get("description") or {}).get(lang):
            errors.append(f"{label}: нет description.{lang}")
    if not event.get("starts_at"):
        errors.append(f"{label}: нет даты")
    types = event.get("ticket_types") or []
    if not types:
        errors.append(f"{label}: нет типов билетов")
    for ticket in types:
        if int(ticket.get("price", -1)) < 0:
            errors.append(f"{label}: отрицательная цена")
        if int(ticket.get("available", 0)) > int(ticket.get("quantity", 0)):
            errors.append(f"{label}: available больше quantity")
    for path in [event.get("cover_url"), *(event.get("gallery") or [])]:
        if not has_file(path):
            errors.append(f"{label}: нет файла картинки {path}")

for venue in venues:
    if not venue.get("name"):
        errors.append(f"локация {venue.get('id')}: нет названия")
    if not has_file(venue.get("cover_url")):
        errors.append(f"локация {venue.get('id')}: нет файла {venue.get('cover_url')}")

if not settings.get("admin_ids"):
    errors.append("settings: пустой admin_ids, админка никому не откроется")

if errors:
    print("Ошибки в данных:")
    for line in errors:
        print(" •", line)
    sys.exit(1)
print(f"Данные в порядке: событий {len(events)}, локаций {len(venues)}")
