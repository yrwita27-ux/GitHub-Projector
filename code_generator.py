import os
import re
import time
import requests
from pathlib import Path

class UnlimitedCodeGenerator:
    """
    Ядро ИИ для GitHub Projector.
    Позволяет оценивать объем будущего кода и генерировать длинные файлы
    без обрывов за счет автоматической многошаговой склейки.
    """
    def __init__(self, api_key: str = "", model: str = "google/gemini-2.0-flash-001", base_url: str = "https://openrouter.ai"):
        self.api_key = api_key or os.getenv("AI_API_KEY", "")
        self.model = model
        self.base_url = base_url
        self.system_prompt = (
            "Ты — движок GitHub Projector. Отвечай максимально прямо, четко и без лишних вступлений. "
            "Пиши чистый, рабочий код без сокращений и заглушек типа '# остальной код здесь'."
        )

    def _call_llm(self, messages: list, max_tokens: int = 4096) -> str:
        if not self.api_key:
            return "[ОШИБКА]: Не указан API-ключ в настройках GitHub Projector."
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.2
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[ОШИБКА API]: {str(e)}"

    def estimate_lines(self, task_description: str) -> str:
        """Оценивает, сколько строк кода потребуется для задачи."""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": (
                f"Оцени, сколько примерно строк чистого рабочего кода потребуется для следующей задачи:\n"
                f"{task_description}\n"
                f"Ответь коротко: назови точное рекомендуемое число строк и кратко перечисли основные блоки."
            )}
        ]
        return self._call_llm(messages, max_tokens=500)

    def generate_long_code(self, task_description: str, target_lines: int = 800, max_iterations: int = 8) -> str:
        """
        Генерирует большой объем кода по частям и склеивает его в единый файл.
        """
        full_code = []
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": (
                f"Напиши полный рабочий код для задачи:\n{task_description}\n"
                f"Целевой объем: около {target_lines} строк.\n"
                f"Пиши ТОЛЬКО код без пояснений до и после. "
                f"Если код не помещается в один ответ, оборви его на логической строке и напиши в самом конце тег [CONTINUE]. "
                f"Когда весь код будет полностью завершен, напиши в самом конце тег [DONE]."
            )}
        ]

        for step in range(max_iterations):
            chunk = self._call_llm(messages, max_tokens=4096)
            if chunk.startswith("[ОШИБКА"):
                full_code.append(f"\n# {chunk}")
                break

            # Очищаем markdown-обертки ```python и ```
            clean_chunk = re.sub(r"^```[a-zA-Z]*\n", "", chunk.strip())
            clean_chunk = re.sub(r"\n```$", "", clean_chunk.strip())

            is_done = "[DONE]" in clean_chunk
            clean_chunk = clean_chunk.replace("[DONE]", "").replace("[CONTINUE]", "").strip()
            
            full_code.append(clean_chunk)
            current_lines = "\n".join(full_code).count("\n") + 1

            if is_done or current_lines >= target_lines:
                break

            # Добавляем ответ ассистента и просим продолжить строго с места остановки
            messages.append({"role": "assistant", "content": chunk})
            messages.append({
                "role": "user",
                "content": (
                    f"Сейчас написано {current_lines} из {target_lines} строк. "
                    f"Продолжай писать код строго с последней строки, не повторяя уже написанное. "
                    f"В конце поставь [CONTINUE] или [DONE]."
                )
            })
            time.sleep(1)

        return "\n".join(full_code)

    def save_generated_code(self, code: str, filename: str, workspace_dir: str = "./gp_workspace") -> str:
        path = Path(workspace_dir) / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        total_lines = code.count("\n") + 1
        return f"Файл {filename} сохранен ({total_lines} строк)."
