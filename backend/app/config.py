"""Настройки приложения. Всё берётся из переменных окружения / .env."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- общее ---
    app_name: str = "Festivo"
    public_url: str = "http://localhost:8080"  # внешний https-адрес (Mini App + API)
    default_language: str = "uz"
    timezone: str = "Asia/Tashkent"
    currency: str = "UZS"
    order_ttl_minutes: int = 15

    # --- безопасность ---
    # DEV_MODE=true разрешает вход без initData через заголовок X-Dev-User.
    # Только для локального предпросмотра в браузере, на проде выключено.
    dev_mode: bool = False
    # локальный предпросмотр в браузере: кого изображаем
    dev_user_name: str = "Dev"
    dev_user_handle: str = "dev"
    bot_token: str = ""
    webhook_secret: str = "change-me-webhook"
    ticket_secret: str = "change-me-ticket"
    # Роли задаются списками ID: владелец видит и может всё,
    # менеджер управляет контентом и заказами, сканер только проверяет билеты.
    owner_ids: str = ""  # "8396883978"
    admin_ids: str = ""  # "7958147563" — менеджеры
    alerts_enabled: bool = True
    rate_limit_per_minute: int = 180

    # --- хранилища ---
    database_url: str = "postgresql+asyncpg://festivo:festivo@db:5432/festivo"
    redis_url: str = "redis://redis:6379/0"
    media_dir: str = "/data/media"
    media_url: str = "/media"

    # --- платежи ---
    payme_merchant_id: str = ""
    payme_key: str = ""
    click_service_id: str = ""
    click_merchant_id: str = ""
    click_merchant_user_id: str = ""
    click_secret_key: str = ""

    @staticmethod
    def _parse_ids(raw: str) -> list[int]:
        out: list[int] = []
        for chunk in (raw or "").replace(";", ",").split(","):
            chunk = chunk.strip()
            if chunk.isdigit():
                out.append(int(chunk))
        return out

    @property
    def owner_id_list(self) -> list[int]:
        return self._parse_ids(self.owner_ids)

    @property
    def manager_id_list(self) -> list[int]:
        return self._parse_ids(self.admin_ids)

    @property
    def admin_id_list(self) -> list[int]:
        """Все, кому бот шлёт уведомления и кто имеет доступ к админке."""
        return list(dict.fromkeys(self.owner_id_list + self.manager_id_list))

    def role_for(self, telegram_id: int) -> str:
        if telegram_id in self.owner_id_list:
            return "owner"
        if telegram_id in self.manager_id_list:
            return "manager"
        return "user"

    @property
    def webhook_path(self) -> str:
        return f"/webhook/{self.webhook_secret}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
