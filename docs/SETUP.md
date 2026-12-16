# Запуск за 15 минут

Нужно: телефон или ноутбук, аккаунт GitHub, дешёвый VPS (1–2 ГБ RAM) и домен.
Если домена нет — можно взять бесплатный поддомен у DuckDNS и указать его в `DOMAIN`.

## 1. Бот в Telegram (2 минуты)

1. Откройте [@BotFather](https://t.me/BotFather) → `/newbot` → имя и username.
2. Сохраните токен вида `123456789:AA...`.
3. Там же: `/setinline` → выберите бота (нужно для инлайн-режима).
4. `/setmenubutton` → выберите бота → вставьте `https://ваш-домен/` → название «Открыть».
   Кнопку бот и сам переставит при старте, но пусть будет.

## 2. Роли в админке

Роли задаются ID в `.env`, без правок кода:

| Переменная | Роль | Что может |
|---|---|---|
| `OWNER_IDS` | владелец | всё: настройки, удаление событий, возвраты, рассылки |
| `ADMIN_IDS` | менеджер | события, медиа, заказы, подтверждение чеков, промокоды |
| роль `scanner` | сканер | только проверка QR на входе |

Свой ID можно узнать у [@userinfobot](https://t.me/userinfobot). Роль `scanner` выдаётся
в админке: «Пользователи» → выбрать человека → «Сканер».

## 3. Сервер (5 минут)

```bash
# на VPS (Ubuntu 22.04+), под root
apt update && apt install -y docker.io docker-compose-plugin git
mkdir -p /opt/festivo && cd /opt/festivo
```

Скопируйте файлы репозитория на сервер (или `git clone`), затем:

```bash
cp .env.example .env
nano .env
```

Заполните минимум:

```
PUBLIC_URL=https://ваш-домен
DOMAIN=ваш-домен
BOT_TOKEN=токен из шага 1
WEBHOOK_SECRET=любая-длинная-строка
TICKET_SECRET=другая-длинная-строка
OWNER_IDS=8396883978        # главный владелец, может всё
ADMIN_IDS=7958147563        # админ панели: контент и заказы
POSTGRES_PASSWORD=пароль-посложнее
DATABASE_URL=postgresql+asyncpg://festivo:пароль-посложнее@db:5432/festivo
```

DNS: A-запись домена → IP сервера. Caddy сам получит сертификат Let's Encrypt.

Первый запуск (сборка на сервере):

```bash
docker compose up -d --build
docker compose ps          # все сервисы healthy/running
```

Откройте `https://ваш-домен` — Mini App должен загрузиться (в браузере покажет предупреждение
о входе, это нормально: без Telegram нет initData).

## 4. Автодеплой из GitHub (3 минуты)

1. Создайте **приватный** репозиторий и запушьте код.
2. На сервере создайте ключ для деплоя:

```bash
ssh-keygen -t ed25519 -C deploy -f ~/.ssh/deploy -N ""
cat ~/.ssh/deploy.pub >> ~/.ssh/authorized_keys
cat ~/.ssh/deploy        # приватный ключ — вставим в GitHub
```

3. В GitHub → Settings → Secrets and variables → Actions добавьте:
   - `SSH_HOST` — IP сервера
   - `SSH_USER` — `root` (или ваш пользователь)
   - `SSH_KEY` — приватный ключ из шага 2
4. Запушьте в `main`. Workflow `deploy` соберёт образы, положит их в GitHub Container Registry
   и обновит контейнеры на сервере по SSH.

После первого деплоя образы уже готовы, и на сервере достаточно:

```bash
cd /opt/festivo
export APP_IMAGE=ghcr.io/ваш-логин/репозиторий-app:latest
export WEB_IMAGE=ghcr.io/ваш-логин/репозиторий-web:latest
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

## 5. Первое событие (2 минуты, с телефона)

1. Откройте бота, нажмите кнопку Mini App.
2. Профиль → «Админ-панель» → «События» → «+».
3. Заполните название (хотя бы на одном языке), дату, локацию, цену и количество.
4. Статус → `published` → «Сохранить».
5. Вернитесь на главную: событие уже в ленте.

Ранние цены: в форме события у типа билета есть поля «Ранняя цена» и «Ранняя цена до».
Пока дата не прошла, пользователь видит перечёркнутую обычную цену и бейдж «Ранняя цена»,
а заказ считается по льготной цене.

Проверка покупки: выберите билет → «Купить» → «Перевод на карту» → загрузите любой скриншот чека.
Заказ попадёт в админку в статус `review`, а вам в чат придёт уведомление. Нажмите «Подтвердить» —
билеты с QR придут в чат, а в Mini App появятся в «Мои билеты».

## 6. Бэкапы

```bash
crontab -e
0 3 * * * /opt/festivo/scripts/backup.sh >> /var/log/festivo-backup.log 2>&1
```

Восстановление:

```bash
gunzip -c backups/db_2026-01-01_03-00.sql.gz | docker compose -f docker-compose.prod.yml exec -T db psql -U festivo -d festivo
docker run --rm -v festivo_media_data:/media -v "$PWD/backups":/backup alpine sh -c "tar xzf /backup/media_2026-01-01_03-00.tar.gz -C /media"
```

## Альтернатива без VPS

Render / Railway / Fly.io умеют запускать контейнеры из репозитория:

- **api**: команда `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, переменные из `.env`.
- **bot**: команда `python -m bot.bot`, тот же образ, порт `8081`.
- **worker**: команда `python -m app.worker`.
- **miniapp**: статический сайт из папки `miniapp`, сборка `npm install && npm run build`, публикация `dist`.
- **PostgreSQL** — managed-инстанс провайдера, `DATABASE_URL` взять оттуда.

Минус: бесплатные тарифы засыпают и не дают постоянный домен для webhook. Для продакшена VPS надёжнее.

## Если что-то не работает

| Симптом | Что проверить |
|---|---|
| Mini App пустой экран | `PUBLIC_URL` совпадает с адресом, по которому открываете; Caddy поднял сертификат |
| Бот молчит | `docker compose logs bot`; вебхук ставится на `PUBLIC_URL + /webhook/<WEBHOOK_SECRET>` |
| «Ошибка запроса» в приложении | `docker compose logs api`; чаще всего неверный `DATABASE_URL` |
| QR не сканируется | камера разрешена только по https |
| Видео не загружается | в образе должен быть ffmpeg (`docker compose exec api ffmpeg -version`) |
