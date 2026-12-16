"""Учёт билетов: проверка кода, погашение, защита от повторного входа."""
import os
import sys
from pathlib import Path

os.environ.setdefault("BOT_TOKEN", "test")
os.environ["TICKET_SECRET"] = "unit-secret"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.gh import runner, ticket_image, tickets  # noqa: E402


def make_orders():
    return tickets.add_order(
        [], order_id="abvsfbjw", event_id=1, event_title="Навруз Фест", qty=2,
        buyer_id=42, buyer_name="Достон @dost", code="X", amount=198000,
    )


def test_user_typed_variants_are_all_understood():
    # из реального видео: код с решёткой и без подписи раньше давал «не найден»
    assert tickets.split_code("#ABVSFBJW") == ("abvsfbjw", None)
    assert tickets.split_code("abvsfbjw-w2x3zc") == ("abvsfbjw", "W2X3ZC")
    assert tickets.split_code(" #ABVSFBJW-W2X3ZC ") == ("abvsfbjw", "W2X3ZC")
    assert tickets.split_code("") == ("", None)


def test_redeem_counts_seats_and_blocks_reuse():
    orders = make_orders()
    first = tickets.redeem(orders, "abvsfbjw", by=1)
    assert first["status"] == "ok" and first["left"] == 1
    second = tickets.redeem(orders, "ABVSFBJW", by=1)
    assert second["status"] == "ok" and second["left"] == 0
    third = tickets.redeem(orders, "abvsfbjw", by=1)
    assert third["status"] == "all_used"
    assert orders[0]["used"] == 2 and len(orders[0]["scans"]) == 2


def test_peek_does_not_consume():
    orders = make_orders()
    assert tickets.peek(orders, "abvsfbjw")["left"] == 2
    assert tickets.peek(orders, "abvsfbjw")["left"] == 2
    assert tickets.peek(orders, "nope")["status"] == "not_found"


def test_add_order_is_idempotent():
    orders = make_orders()
    again = tickets.add_order(
        orders, order_id="ABVSFBJW", event_id=1, event_title="x", qty=9,
        buyer_id=1, buyer_name="y", code="X", amount=1,
    )
    assert len(again) == 1 and again[0]["qty"] == 2


def test_forged_signature_is_rejected_before_lookup():
    good = runner.ticket_code("abvsfbjw")
    assert runner.verify_ticket_code(good) == "abvsfbjw"
    assert runner.verify_ticket_code("ABVSFBJW-AAAAAA") is None


def test_ticket_image_is_a_valid_png():
    png = ticket_image.render(
        title="Очень длинное название фестиваля, которое не помещается в одну строку",
        date_text="21 марта 2027 · 14:00", place="Humo Arena, Ташкент, Чиланзар, 1-й квартал",
        qty=3, buyer="Достон", code="ABVSFBJW-MG544M", cover="img/navruz.webp",
    )
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 20_000


def test_ticket_image_survives_missing_cover():
    png = ticket_image.render(title="T", date_text="d", place="p", qty=1, buyer="b", code="C-1", cover="img/missing.webp")
    assert png[:4] == b"\x89PNG"


def test_ticket_layout_bands_never_overlap():
    """Текст, QR и подписи идут полосами сверху вниз: пересечений быть не может."""
    plan = ticket_image.layout(
        title="Очень длинное название фестиваля, которое не помещается в одну строку целиком",
        date_text="21 марта 2027 · 14:00",
        place="Humo Arena, Ташкент, Чиланзар, 1-й квартал, вход со стороны метро",
        qty=3,
        buyer="Достонхожа @ravshanov_dostonxoja",
        code="ABVSFBJW-MG544M",
        qty_label="шт.",
        scan_hint="Покажите QR на входе",
    )
    bands = plan["bands"]
    assert [name for name, _, _ in bands] == ["title", "date", "place", "perforation", "meta", "qr", "code", "hint"]
    for (_, _, bottom), (next_name, next_top, _) in zip(bands, bands[1:]):
        assert bottom <= next_top, f"полоса {next_name} наезжает на предыдущую"
    assert bands[-1][2] <= plan["height"], "подпись вылезает за карточку"


def test_rendered_ticket_height_matches_layout():
    import io

    from PIL import Image

    plan = ticket_image.layout(
        title="Навруз Фест 2027", date_text="21 марта 2027 · 14:00", place="Humo Arena",
        qty=1, buyer="Достон", code="ABVSFBJW-W2X3ZC", qty_label="шт.", scan_hint="Покажите QR на входе",
    )
    png = ticket_image.render(
        title="Навруз Фест 2027", date_text="21 марта 2027 · 14:00", place="Humo Arena",
        qty=1, buyer="Достон", code="ABVSFBJW-W2X3ZC",
    )
    image = Image.open(io.BytesIO(png))
    assert image.height == plan["height"]
