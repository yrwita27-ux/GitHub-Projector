import os
import base64
import requests
from pathlib import Path

class GitHubAPKBuilder:
    """
    Модуль интеграции с GitHub API для проекта GitHub Projector.
    Позволяет загружать измененные файлы (код, манифесты, ресурсы) в репозиторий,
    запускать сборку APK через GitHub Actions и скачивать готовый результат.
    """
    def __init__(self, token: str = "", repo_owner: str = "yrwita27-ux", repo_name: str = "GitHub-Projector"):
        self.token = token or os.getenv("GITHUB_TOKEN", "")
        self.owner = repo_owner
        self.repo = repo_name
        self.api_base = f"https://github.com{self.owner}/{self.repo}"

    def _headers(self) -> dict:
        if not self.token:
            return {"Accept": "application/vnd.github.v3+json"}
        return {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }

    def upload_or_update_file(self, local_file_path: str, repo_target_path: str, commit_msg: str = "Update via GitHub Projector") -> str:
        """Загружает новый или обновляет существующий файл в репозитории GitHub."""
        if not self.token:
            return "[ОШИБКА]: Не указан GitHub Token (Personal Access Token)."

        path = Path(local_file_path)
        if not path.exists():
            return f"[ОШИБКА]: Локальный файл {local_file_path} не найден."

        with open(path, "rb") as f:
            content_b64 = base64.b64encode(f.read()).decode("utf-8")

        url = f"{self.api_base}/contents/{repo_target_path}"
        
        # Проверяем, существует ли файл, чтобы получить его SHA для обновления
        sha = None
        get_resp = requests.get(url, headers=self._headers())
        if get_resp.status_code == 200:
            sha = get_resp.json().get("sha")

        payload = {
            "message": commit_msg,
            "content": content_b64,
            "branch": "main"
        }
        if sha:
            payload["sha"] = sha

        put_resp = requests.put(url, headers=self._headers(), json=payload)
        if put_resp.status_code in (200, 201):
            return f"Успешно отправлено в GitHub: {repo_target_path}"
        return f"[ОШИБКА GitHub API {put_resp.status_code}]: {put_resp.text}"

    def trigger_apk_build(self, workflow_filename: str = "build_apk.yml") -> str:
        """Принудительно запускает workflow сборки APK в GitHub Actions."""
        if not self.token:
            return "[ОШИБКА]: Нужен GitHub Token с правами repo и workflow."

        url = f"{self.api_base}/actions/workflows/{workflow_filename}/dispatches"
        payload = {"ref": "main"}

        resp = requests.post(url, headers=self._headers(), json=payload)
        if resp.status_code == 204:
            return f"Сборка APK ({workflow_filename}) запущена на серверах GitHub!"
        return f"[ОШИБКА запуска сборки {resp.status_code}]: {resp.text}"

    def get_latest_build_status(self) -> str:
        """Проверяет статус последней сборки APK в GitHub Actions."""
        url = f"{self.api_base}/actions/runs?per_page=1"
        resp = requests.get(url, headers=self._headers())
        
        if resp.status_code != 200:
            return f"[ОШИБКА проверки статуса]: {resp.status_code}"

        runs = resp.json().get("workflow_runs", [])
        if not runs:
            return "Сборок в GitHub Actions пока не найдено."

        latest = runs[0]
        status = latest.get("status")
        conclusion = latest.get("conclusion") or "в процессе"
        html_url = latest.get("html_url")

        return (
            f"Последняя сборка #{latest.get('run_number')}:\n"
            f"• Статус: {status}\n"
            f"• Результат: {conclusion}\n"
            f"• Ссылка на скачивание артефактов (APK): {html_url}"
        )

    def create_default_apk_workflow(self) -> str:
        """Создает базовый файл конфигурации GitHub Actions для сборки APK."""
        workflow_yaml = """name: Build APK via GitHub Projector
on:
  workflow_dispatch:
  push:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'

      - name: Grant execute permission for gradlew
        run: chmod +x gradlew || true

      - name: Build Debug APK
        run: ./gradlew assembleDebug || echo "Добавьте исходники Android/Flutter проекта для сборки"

      - name: Upload APK Artifact
        uses: actions/upload-artifact@v4
        with:
          name: GitHub-Projector-APK
          path: "**/*.apk"
"""
        temp_file = Path("./gp_workspace/build_apk.yml")
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(workflow_yaml)
        
        return self.upload_or_update_file(
            str(temp_file),
            ".github/workflows/build_apk.yml",
            "Add APK build workflow"
        )
