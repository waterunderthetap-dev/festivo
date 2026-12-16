"""Запись файлов в репозиторий через GitHub Contents API.

Токен — штатный GITHUB_TOKEN из Actions, права contents: write.
Пуш в main сам пересобирает GitHub Pages, поэтому приложение сразу видит правку.
"""
from __future__ import annotations

import base64
import json

import httpx

API = "https://api.github.com"


class GithubError(Exception):
    """Не удалось сохранить файл в репозиторий."""


class Repo:
    def __init__(self, token: str, slug: str, branch: str = "main") -> None:
        self.token = token
        self.slug = slug
        self.branch = branch
        self.client = httpx.Client(timeout=30, headers=self._headers())

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def ensure_branch(self, name: str, source: str = "main") -> None:
        """Создаёт ветку для приватных данных, если её ещё нет."""
        have = self.client.get(f"{API}/repos/{self.slug}/git/ref/heads/{name}")
        if have.status_code == 200:
            return
        base = self.client.get(f"{API}/repos/{self.slug}/git/ref/heads/{source}")
        if base.status_code >= 400:
            raise GithubError(f"ветка {source}: {base.status_code}")
        sha = base.json()["object"]["sha"]
        made = self.client.post(f"{API}/repos/{self.slug}/git/refs", json={"ref": f"refs/heads/{name}", "sha": sha})
        if made.status_code >= 400 and made.status_code != 422:
            raise GithubError(f"создание ветки {name}: {made.status_code}")

    @property
    def ready(self) -> bool:
        return bool(self.token and self.slug)

    def read_json(self, path: str) -> tuple[object, str | None]:
        """Прочитать JSON и вернуть (данные, sha файла)."""
        response = self.client.get(f"{API}/repos/{self.slug}/contents/{path}", params={"ref": self.branch})
        if response.status_code == 404:
            return None, None
        if response.status_code >= 400:
            raise GithubError(f"чтение {path}: {response.status_code}")
        body = response.json()
        raw = base64.b64decode(body.get("content", "")).decode("utf-8")
        return json.loads(raw or "null"), body.get("sha")

    def write_bytes(self, path: str, blob: bytes, message: str) -> None:
        """Положить картинку или другой бинарный файл (QR-билет) в репозиторий."""
        _, sha = self.read_json(path)
        payload: dict[str, object] = {
            "message": message,
            "content": base64.b64encode(blob).decode("ascii"),
            "branch": self.branch,
        }
        if sha:
            payload["sha"] = sha
        response = self.client.put(f"{API}/repos/{self.slug}/contents/{path}", json=payload)
        if response.status_code >= 400:
            detail = response.json().get("message", "") if response.text else ""
            raise GithubError(f"запись {path}: {response.status_code} {detail}".strip())

    def write_json(self, path: str, data: object, message: str) -> None:
        _, sha = self.read_json(path)
        payload: dict[str, object] = {
            "message": message,
            "content": base64.b64encode(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")).decode("ascii"),
            "branch": self.branch,
        }
        if sha:
            payload["sha"] = sha
        response = self.client.put(f"{API}/repos/{self.slug}/contents/{path}", json=payload)
        if response.status_code >= 400:
            detail = response.json().get("message", "") if response.text else ""
            raise GithubError(f"запись {path}: {response.status_code} {detail}".strip())
