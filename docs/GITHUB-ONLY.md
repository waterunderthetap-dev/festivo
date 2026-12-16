# Festivo целиком на GitHub

Ни сервера, ни базы, ни платных сервисов: приложение живёт на GitHub Pages, бот — в GitHub Actions, данные — в файлах `data/*.json` этого же репозитория.

## Что где работает

| Часть | Где | Как |
|---|---|---|
| Mini App (каталог, локации, профиль, о проекте) | GitHub Pages | статика, данные из `data/*.json` |
| Бот (`/start`, подписка, заказы, оплата, билеты) | GitHub Actions | long polling внутри job |
| Контент: события, локации, тексты, ссылки | `data/*.json` | правится прямо в GitHub |
| Секреты (токен бота, ID владельца) | GitHub Secrets | в коде и в браузере их нет |

## Установка: 6 шагов

1. Создайте **публичный** репозиторий и залейте этот код:
   ```bash
   git init && git add . && git commit -m "Festivo"
   git branch -M main
   git remote add origin https://github.com/ВАШ_ЛОГИН/festivo.git
   git push -u origin main
   ```
   Публичный — потому что GitHub Pages для приватных репозиториев платный, а минуты Actions в публичном репозитории бесплатны.

2. **Settings → Pages → Build and deployment → Source: GitHub Actions.**

3. **Settings → Secrets and variables → Actions → Secrets:**
   - `BOT_TOKEN` — токен из @BotFather
   - `TICKET_SECRET` — любая длинная строка (подпись билетов)
   - `OWNER_IDS` — ваш Telegram ID (узнать: `/myid` в боте)
   - `ADMIN_IDS` — ID админов через запятую

4. **Settings → Secrets and variables → Actions → Variables:**
   - `WEBAPP_URL` — `https://ВАШ_ЛОГИН.github.io/festivo/` (появится после первого деплоя)
   - `CHANNELS` — `[{"username":"zalatie","title":"Zalatie","url":"https://t.me/zalatie"}]`
   - `GROUP_URL` — `https://t.me/zalatie`

5. **Actions → Pages → Run workflow.** Через минуту приложение откроется по адресу `https://ВАШ_ЛОГИН.github.io/festivo/`.

6. **Actions → Bot → Run workflow.** Бот подхватит токен, поставит синюю кнопку Mini App в меню чата и команды на трёх языках. Дальше он перезапускается сам по расписанию каждые 5 часов и держится до 5ч20м, поэтому перерыв между окнами — минуты.

Бота добавьте администратором в канал `@zalatie`, иначе Telegram не отдаст статус подписки (гейт тогда просто не сработает, но и не заблокирует людей).

## Как добавить событие

Откройте `data/events.json` в GitHub → карандаш → добавьте объект:

```json
{
  "id": 4,
  "slug": "novoe-sobytie",
  "category": "concert",
  "title": { "ru": "Название", "uz": "Nomi", "uz_cyrl": "Номи", "en": "Title" },
  "description": { "ru": "Описание", "uz": "Tavsif" },
  "program": {},
  "venue_name": "IT Park",
  "address": "Ташкент, ул. ...",
  "lat": 41.31, "lng": 69.28,
  "starts_at": "2027-03-08T19:00:00+05:00",
  "ends_at": null,
  "status": "published",
  "cover_url": "https://...",
  "gallery": [],
  "video_url": null,
  "currency": "UZS",
  "is_featured": true,
  "ticket_types": [
    { "id": 10, "title": { "ru": "Стандарт", "uz": "Standart" }, "price": 150000,
      "currency": "UZS", "available": 200, "quantity": 200, "max_per_user": 6, "is_active": true }
  ]
}
```

Сохранили → Pages пересоберётся сам (~1 минута) → событие в приложении. Проверка данных гоняется в CI: если забыли `title.ru`, workflow `ci` покажет ошибку.

Локации — `data/venues.json`, ссылки и тексты — `data/settings.json` (`instagram_url`, `telegram_group_url`, `bot_username`, `card_number`, `creator`).

## Честные ограничения

- **Заказ оформляется в чате бота.** В статическом приложении нет сервера, поэтому кнопка «Оформить» открывает бота с готовым заказом: карта, «Я оплатил», подтверждение админом и QR-билет приходят в чат. В браузере не бывает токена бота — это сделано специально.
- **Ответ бота — пока job запущен.** Он живёт окнами по ~5 часов; в момент перезапуска возможна пауза в пару минут. Telegram держит сообщения и доставит их после.
- **Админка в приложении недоступна** — её роль выполняет GitHub: `data/*.json` плюс подтверждение оплат кнопкой в чате бота.
- **Состояние «билет использован»** не сохраняется между перезапусками: `/check` проверяет подпись кода. Для строгого учёта входа нужен сервер — тогда используйте вариант с VPS (`docker compose`).
- **Публичный репозиторий.** События и настройки видны всем; заказы и билеты в репозиторий не попадают.
