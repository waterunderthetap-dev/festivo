"""Одна команда: настроить бота под Festivo.

Делает то, чего не видно в коде:
  • проверяет токен (getMe);
  • ставит синюю кнопку Mini App в меню чата (setChatMenuButton);
  • ставит команды бота на ru / uz / en (setMyCommands);
  • при --mode webhook — включает webhook, при --mode polling — снимает его.

Запуск (из корня репозитория, с боевым .env):
    python -m scripts.setup_bot                # webhook, PUBLIC_URL из .env
    python -m scripts.setup_bot --mode polling  # если бот работает опросом
"""
from __future__ import annotations

import argparse
import sys

import httpx

from app.config import settings

API = "https://api.telegram.org/bot{token}/{method}"

COMMANDS = {
    "ru": [
        {"command": "start", "description": "Открыть Festivo"},
        {"command": "group", "description": "Наша группа"},
        {"command": "myid", "description": "Мой Telegram ID"},
        {"command": "help", "description": "Помощь"},
    ],
    "uz": [
        {"command": "start", "description": "Festivo'ni ochish"},
        {"command": "group", "description": "Bizning guruh"},
        {"command": "myid", "description": "Telegram ID"},
        {"command": "help", "description": "Yordam"},
    ],
    "en": [
        {"command": "start", "description": "Open Festivo"},
        {"command": "group", "description": "Our group"},
        {"command": "myid", "description": "My Telegram ID"},
        {"command": "help", "description": "Help"},
    ],
}


def call(method: str, payload: dict | None = None) -> dict:
    with httpx.Client(timeout=20) as client:
        response = client.post(API.format(token=settings.bot_token, method=method), json=payload or {})
    try:
        return response.json()
    except Exception:
        return {"ok": False, "description": response.text[:200]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["webhook", "polling"], default="webhook")
    args = parser.parse_args()

    if not settings.bot_token:
        print("BOT_TOKEN пустой: заполните .env")
        return 1

    me = call("getMe")
    if not me.get("ok"):
        print("Токен не принят Telegram:", me.get("description"))
        return 1
    bot = me["result"]
    print(f"бот: @{bot['username']} ({bot['id']}) — {bot.get('first_name')}")

    public = settings.public_url.rstrip("/")
    is_https = public.startswith("https://")

    # 1. синяя кнопка Mini App в меню чата
    if is_https:
        res = call(
            "setChatMenuButton",
            {
                "menu_button": {
                    "type": "web_app",
                    "text": "Festivo",
                    "web_app": {"url": public},
                }
            },
        )
        print("кнопка Mini App:", "ок" if res.get("ok") else res.get("description"))
    else:
        print("кнопка Mini App: пропущено, PUBLIC_URL должен быть https")

    # 2. команды бота
    for lang, commands in COMMANDS.items():
        res = call("setMyCommands", {"commands": commands, "language_code": lang})
        print(f"команды {lang}:", "ок" if res.get("ok") else res.get("description"))

    # 3. webhook или опрос
    if args.mode == "polling":
        res = call("deleteWebhook", {"drop_pending_updates": False})
        print("webhook снят:", "ок" if res.get("ok") else res.get("description"))
    else:
        if not is_https:
            print("webhook: пропущено, нужен https PUBLIC_URL")
        else:
            res = call(
                "setWebhook",
                {
                    "url": public + settings.webhook_path,
                    "secret_token": settings.webhook_secret,
                    "allowed_updates": ["message", "callback_query", "pre_checkout_query"],
                    "drop_pending_updates": False,
                },
            )
            print("webhook:", "ок" if res.get("ok") else res.get("description"))

    info = call("getWebhookInfo").get("result", {})
    print("статус:", {"url": info.get("url") or "—", "очередь": info.get("pending_update_count", 0)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
