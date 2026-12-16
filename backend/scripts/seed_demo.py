"""Демо-данные для локального просмотра: события, билеты, оплаченный заказ.

Запуск:  python -m scripts.seed_demo   (из папки backend, PYTHONPATH=.)
"""
import asyncio
from datetime import timedelta

from sqlalchemy import select

from app.db import SessionLocal, init_models
from app.models import Event, Setting, TicketType, User, Venue
from app.services.orders import confirm_payment, create_order
from app.schemas import OrderIn, OrderItemIn
from app.utils import now_utc

EVENTS = [
    {
        "slug": "navruz-fest",
        "title": {
            "uz": "Navro'z Fest 2027",
            "uz_cyrl": "Наврўз Фест 2027",
            "ru": "Навруз Фест 2027",
            "en": "Navruz Fest 2027",
        },
        "description": {
            "ru": "Большой весенний фестиваль: музыка, еда и ремёсла со всей страны.",
            "uz": "Bahorgi katta festival: musiqa, taom va hunarmandchilik.",
            "en": "A big spring festival with music, food and crafts.",
        },
        "program": {"ru": "12:00 открытие\n15:00 хедлайнер\n21:00 салют"},
        "venue_name": "Humo Arena",
        "address": "Ташкент, Чиланзар",
        "lat": 41.2995,
        "lng": 69.2401,
        "days": 21,
        "category": "festival",
        "featured": True,
        "types": [("Standard", 150000, 500), ("VIP", 450000, 80)],
        "early": ("Standard", 99000),
    },
    {
        "slug": "silk-road-jazz",
        "title": {
            "uz": "Silk Road Jazz",
            "uz_cyrl": "Силк Роуд Жаз",
            "ru": "Silk Road Jazz",
            "en": "Silk Road Jazz",
        },
        "description": {
            "ru": "Джазовый вечер под открытым небом в Самарканде.",
            "uz": "Samarqandda ochiq osmon ostida jaz kechasi.",
            "en": "An open-air jazz night in Samarkand.",
        },
        "program": {"ru": "19:00 сбор гостей\n20:00 квартет\n22:00 джем-сейшн"},
        "venue_name": "Registon",
        "address": "Самарканд",
        "lat": 39.6542,
        "lng": 66.9597,
        "days": 35,
        "category": "concert",
        "featured": True,
        "types": [("Standard", 220000, 300), ("Group (4)", 700000, 40)],
    },
    {
        "slug": "tech-night",
        "title": {
            "uz": "Tech Night Tashkent",
            "uz_cyrl": "Тех Найт Тошкент",
            "ru": "Tech Night Tashkent",
            "en": "Tech Night Tashkent",
        },
        "description": {"ru": "Ночная конференция про продукт, дизайн и инженерию."},
        "program": {"ru": "18:00 регистрация\n19:00 доклады\n23:00 нетворкинг"},
        "venue_name": "IT Park",
        "address": "Ташкент, Мирзо Улугбек",
        "lat": 41.3385,
        "lng": 69.3345,
        "days": 12,
        "category": "conference",
        "featured": False,
        "types": [("Standard", 90000, 200)],
    },
]


async def main() -> None:
    await init_models()
    async with SessionLocal() as session:
        existing = await session.scalar(select(Event.id).limit(1))
        if existing:
            print("Демо-данные уже есть")
            return

        buyer = User(id=1, first_name="Demo", username="demo", language="ru", role="owner")
        session.add(buyer)
        await session.commit()

        first_type = None
        for item in EVENTS:
            event = Event(
                slug=item["slug"],
                title=item["title"],
                description=item.get("description", {}),
                program=item.get("program", {}),
                category=item["category"],
                venue_name=item["venue_name"],
                address=item["address"],
                lat=item["lat"],
                lng=item["lng"],
                starts_at=now_utc() + timedelta(days=item["days"]),
                status="published",
                is_featured=item["featured"],
                currency="UZS",
            )
            session.add(event)
            await session.flush()
            early = item.get("early")
            for index, (name, price, qty) in enumerate(item["types"]):
                tt = TicketType(
                    event_id=event.id,
                    title={"ru": name, "uz": name, "en": name, "uz_cyrl": name},
                    price=price,
                    early_price=early[1] if early and early[0] == name else None,
                    early_until=(now_utc() + timedelta(days=5)) if early and early[0] == name else None,
                    quantity=qty,
                    max_per_user=8,
                    sort_order=index,
                )
                session.add(tt)
                await session.flush()
                if first_type is None:
                    first_type = (event.id, tt.id)
            await session.commit()

        # Оплаченный заказ, чтобы в «Мои билеты» сразу был QR
        if first_type:
            event_id, type_id = first_type
            order = await create_order(
                session, buyer, OrderIn(event_id=event_id, items=[OrderItemIn(ticket_type_id=type_id, qty=1)])
            )
            await confirm_payment(session, order.id, "manual", None)
            print("демо-заказ:", order.id)


    # --- локации для раздела «Локации» ---
    venues = [
        Venue(
            name="Humo Arena",
            city="Ташкент",
            address="Чиланзар, 1-й квартал",
            lat=41.2995,
            lng=69.2401,
            description={
                "ru": "Главная арена страны: 12 000 мест, свет и звук уровня стадиона.",
                "uz": "Mamlakatning asosiy arenasi: 12 000 o'rin.",
                "uz_cyrl": "Мамлакатнинг асосий аренаси: 12 000 ўрин.",
                "en": "The country's main arena.",
            },
            is_pinned=True,
            sort_order=0,
        ),
        Venue(
            name="Registon",
            city="Самарканд",
            address="Регистан, 5",
            lat=39.6542,
            lng=66.9597,
            description={
                "ru": "Открытая сцена под открытым небом в историческом центре.",
                "uz": "Tarixiy markazda ochiq osmon ostidagi sahna.",
                "uz_cyrl": "Тарихий марказда очик осмон остидаги саҳна.",
                "en": "Open-air stage in the old town.",
            },
            is_pinned=True,
            sort_order=1,
        ),
        Venue(
            name="IT Park",
            city="Ташкент",
            address="Мирзо Улугбек, Буюк Ипак Йули 15",
            lat=41.3234,
            lng=69.3316,
            description={
                "ru": "Индустриальное пространство для конференций и ночных шоу.",
                "uz": "Konferensiya va tungi shoular uchun industriya maydoni.",
                "uz_cyrl": "Конференция ва тунги шоулар учун индустрия майдони.",
                "en": "Industrial space for conferences.",
            },
            is_pinned=False,
            sort_order=2,
        ),
    ]
    for venue in venues:
        session.add(venue)

    # --- настройки бренда: соцсети и создатель ---
    for key, value in {
        "instagram_url": "https://instagram.com/festivo",
        "telegram_group_url": "https://t.me/zalatie",
        "telegram_channel_url": None,
        # демо: подписка выключена, чтобы предпросмотр открывался без Telegram
        "subscription_gate": False,
        "support_contact": "@zalatie_bot",
        "required_channels": [{"username": "zalatie", "title": "Zalatie", "url": "https://t.me/zalatie"}],
        "creator": {
            "name": "Dravshan",
            "role": "Founder & Product",
            "photo_url": None,
            "instagram_url": "https://instagram.com/dravshan",
            "telegram_url": "https://t.me/dravshan",
            "bio": {
                "ru": "Делаю Festivo: билеты на фестивали без посредников и очередей.",
                "uz": "Festivo: vositachilarsiz festival chiptalari.",
                "uz_cyrl": "Festivo: воситачиларсиз фестивал чипталари.",
                "en": "Building Festivo.",
            },
        },
        "about_text": {
            "ru": "Festivo собирает фестивали, концерты и вечеринки Узбекистана в одном приложении: выбор, оплата и QR-билет за минуту.",
            "uz": "Festivo O'zbekiston festivallari, konsertlari va kechalarini bir ilovada jamlaydi.",
            "uz_cyrl": "Festivo Ўзбекистон фестиваллари, концертлари ва кечаларини бир иловада жамлайди.",
            "en": "Festivo brings festivals and concerts together in one app.",
        },
    }.items():
        session.add(Setting(key=key, value=value))

    await session.commit()
    print(f"готово: {len(EVENTS)} события, {len(venues)} локации")



if __name__ == "__main__":
    asyncio.run(main())
