"""Админка без сервера: операции правки data/*.json."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.gh import data_store  # noqa: E402


def event(event_id=1, **extra):
    base = {
        "id": event_id,
        "slug": "f",
        "category": "festival",
        "title": {"ru": "Фест", "uz": "Fest"},
        "starts_at": "2027-01-01T18:00:00+00:00",
        "status": "published",
        "ticket_types": [{"id": 1, "title": {"ru": "Standard"}, "price": 100000}],
    }
    base.update(extra)
    return base


def test_new_event_gets_next_id_and_appears_in_list():
    events = [event(1), event(2)]
    result = data_store.apply_op(
        "event.save",
        {"event": {"title": {"ru": "Новый"}, "starts_at": "2027-03-03T20:00:00+00:00",
                   "ticket_types": [{"price": 50000, "title": {"ru": "Standard"}}]}},
        events, [], {},
    )
    assert len(result["events"]) == 3
    created = [item for item in result["events"] if item["title"]["ru"] == "Новый"][0]
    assert created["id"] == 3
    assert created["status"] == "published"
    assert created["ticket_types"][0]["price"] == 50000
    assert "добавлено" in result["message"]


def test_existing_event_merges_without_losing_fields():
    events = [event(5, description={"ru": "Старое"}, cover_url="https://x/cover.jpg")]
    result = data_store.apply_op(
        "event.save",
        {"event": {"id": 5, "title": {"ru": "Обновлённый"}, "starts_at": "2027-05-05T19:00:00+00:00",
                   "ticket_types": [{"id": 1, "title": {"ru": "Standard"}, "price": 250000}]}},
        events, [], {},
    )
    updated = result["events"][0]
    assert updated["id"] == 5
    assert updated["title"]["ru"] == "Обновлённый"
    assert updated["description"]["ru"] == "Старое"
    assert updated["cover_url"] == "https://x/cover.jpg"
    assert updated["ticket_types"][0]["price"] == 250000
    assert "обновлено" in result["message"]


def test_event_requires_title_and_date():
    with pytest.raises(data_store.PatchError):
        data_store.apply_op("event.save", {"event": {"starts_at": "2027-01-01T10:00:00Z"}}, [], [], {})
    with pytest.raises(data_store.PatchError):
        data_store.apply_op("event.save", {"event": {"title": {"ru": "Без даты"}}}, [], [], {})


def test_event_status_and_delete():
    events = [event(1), event(2)]
    hidden = data_store.apply_op("event.status", {"id": 1, "status": "hidden"}, events, [], {})
    assert hidden["events"][0]["status"] == "hidden"
    deleted = data_store.apply_op("event.delete", {"id": 2}, events, [], {})
    assert [item["id"] for item in deleted["events"]] == [1]
    with pytest.raises(data_store.PatchError):
        data_store.apply_op("event.delete", {"id": 99}, events, [], {})


def test_venue_save_pins_and_deletes():
    venues = [{"id": 1, "name": "Humo Arena", "is_pinned": False}]
    result = data_store.apply_op(
        "venue.save",
        {"venue": {"id": 1, "name": "Humo Arena", "address": "Ташкент", "is_pinned": True}},
        [], venues, {},
    )
    assert result["venues"][0]["is_pinned"] is True
    assert result["venues"][0]["address"] == "Ташкент"
    added = data_store.apply_op("venue.save", {"venue": {"name": "New Venue"}}, [], venues, {})
    assert added["venues"][1]["id"] == 2
    removed = data_store.apply_op("venue.delete", {"id": 1}, [], venues, {})
    assert [item["name"] for item in removed["venues"]] == []


def test_settings_keep_untouched_keys():
    settings = {"brand_name": "Festivo", "card_number": "8600", "creator": {"name": "Dravshan"}}
    result = data_store.apply_op(
        "settings.save",
        {"settings": {"card_number": "9860 1234", "creator": {"role": "Founder"}}},
        [], [], settings,
    )
    assert result["settings"]["card_number"] == "9860 1234"
    assert result["settings"]["brand_name"] == "Festivo"
    assert result["settings"]["creator"] == {"name": "Dravshan", "role": "Founder"}


def test_unknown_op_is_rejected():
    with pytest.raises(data_store.PatchError):
        data_store.apply_op("drop.database", {}, [], [], {})


def test_price_change_keeps_other_ticket_types():
    """Правка цены не должна стирать VIP и остатки мест."""
    events = [event(1, ticket_types=[
        {"id": 1, "title": {"ru": "Standard"}, "price": 99000, "available": 500, "quantity": 500, "max_per_user": 6},
        {"id": 2, "title": {"ru": "VIP"}, "price": 350000, "available": 50, "quantity": 50, "max_per_user": 4},
    ])]
    result = data_store.apply_op(
        "event.save",
        {"event": {"id": 1, "title": {"ru": "Фест"}, "starts_at": "2027-01-01T18:00:00+00:00",
                   "ticket_types": [{"id": 1, "price": 123000}, {"id": 2, "price": 350000}]}},
        events, [], {},
    )
    types = result["events"][0]["ticket_types"]
    assert [t["id"] for t in types] == [1, 2]
    assert types[0]["price"] == 123000
    assert types[0]["available"] == 500
    assert types[1]["title"]["ru"] == "VIP"
    assert types[1]["available"] == 50


def test_admin_edit_keeps_program_tips_and_translated_address():
    """Правка цены не стирает программу, подсказки, переводы адреса и обложку."""
    rich = event(
        1,
        program={"ru": "14:00 Открытие", "uz": "14:00 Ochilish"},
        tips={"ru": "Вход с 13:00"},
        address_i18n={"ru": "Ташкент", "uz": "Toshkent"},
        cover_url="img/navruz.webp",
        gallery=["img/navruz.webp"],
        ends_at="2027-03-21T23:00:00+05:00",
    )
    result = data_store.apply_op(
        "event.save",
        {"event": {"id": 1, "title": {"ru": "Фест"}, "starts_at": "2027-01-01T18:00:00+00:00",
                   "ticket_types": [{"id": 1, "price": 105000}]}},
        [rich], [], {},
    )
    saved = next(e for e in result["events"] if e["id"] == 1)
    for key in ("program", "tips", "address_i18n", "cover_url", "gallery", "ends_at"):
        assert saved[key] == rich[key], key
