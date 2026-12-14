import os
import re
import zipfile
import shutil
from pathlib import Path

class LargeFileProcessor:
    """
    Модуль для потоковой обработки, редактирования и очистки файлов до 5 ГБ.
    Поддерживает: APK, PDF, TXT, EXE, XML, HTM, HTML.
    """
    SUPPORTED_EXTENSIONS = {'.apk', '.pdf', '.txt', '.exe', '.xml', '.htm', '.html'}
    CHUNK_SIZE = 1024 * 1024 * 10  # 10 МБ за один проход (безопасно для ОЗУ планшета)

    def __init__(self, workspace_dir: str = "./gp_workspace"):
        self.workspace = Path(workspace_dir)
        self.workspace.mkdir(parents=True, exist_ok=True)

    def get_file_info(self, file_path: str) -> dict:
        path = Path(file_path)
        if not path.exists():
            return {"error": "Файл не найден."}
        
        size_bytes = path.stat().st_size
        size_mb = round(size_bytes / (1024 * 1024), 2)
        size_gb = round(size_bytes / (1024 * 1024 * 1024), 3)
        ext = path.suffix.lower()

        return {
            "name": path.name,
            "extension": ext,
            "supported": ext in self.SUPPORTED_EXTENSIONS,
            "size_bytes": size_bytes,
            "size_mb": size_mb,
            "size_gb": size_gb,
            "within_limit": size_gb <= 5.0
        }

    def read_preview(self, file_path: str, max_chars: int = 15000) -> str:
        """Безопасно читает начало файла для анализа нейросетью."""
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext in {'.txt', '.xml', '.htm', '.html'}:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read(max_chars)
        
        elif ext == '.apk':
            try:
                with zipfile.ZipFile(path, 'r') as z:
                    files = z.namelist()
                    preview = f"Структура APK ({len(files)} файлов):\n"
                    preview += "\n".join(files[:100])
                    if 'AndroidManifest.xml' in files:
                        preview += "\n\n[Найден AndroidManifest.xml]"
                    return preview
            except Exception as e:
                return f"Ошибка чтения APK: {e}"

        elif ext in {'.exe', '.pdf'}:
            with open(path, 'rb') as f:
                raw_data = f.read(4096)
                hex_preview = raw_data.hex()
                return f"Бинарный заголовок ({ext}):\n{hex_preview[:max_chars]}"
        
        return "Формат не поддерживается для текстового предпросмотра."

    def replace_in_large_text_file(self, file_path: str, target: str, replacement: str) -> str:
        """Потоковая замена или удаление текста в файлах до 5 ГБ."""
        src_path = Path(file_path)
        temp_path = self.workspace / f"temp_{src_path.name}"
        replacements_count = 0

        try:
            with open(src_path, 'r', encoding='utf-8', errors='ignore') as infile, \
                 open(temp_path, 'w', encoding='utf-8') as outfile:
                
                buffer = ""
                while True:
                    chunk = infile.read(self.CHUNK_SIZE)
                    if not chunk:
                        if buffer:
                            count = buffer.count(target)
                            replacements_count += count
                            outfile.write(buffer.replace(target, replacement))
                        break
                    
                    buffer += chunk
                    # Оставляем хвост равный длине искомой строки, чтобы не разрезать слово на стыке чанков
                    if len(buffer) > len(target) * 2:
                        process_part = buffer[:-len(target)]
                        buffer = buffer[-len(target):]
                        
                        count = process_part.count(target)
                        replacements_count += count
                        outfile.write(process_part.replace(target, replacement))

            shutil.move(str(temp_path), str(src_path))
            return f"Готово. Выполнено замен/удалений: {replacements_count}"
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            return f"Ошибка при обработке файла: {e}"

    def delete_lines_matching(self, file_path: str, pattern: str) -> str:
        """Удаляет все строки, содержащие заданный текст или регулярное выражение."""
        src_path = Path(file_path)
        temp_path = self.workspace / f"clean_{src_path.name}"
        deleted_lines = 0
        regex = re.compile(pattern)

        try:
            with open(src_path, 'r', encoding='utf-8', errors='ignore') as infile, \
                 open(temp_path, 'w', encoding='utf-8') as outfile:
                for line in infile:
                    if regex.search(line):
                        deleted_lines += 1
                    else:
                        outfile.write(line)

            shutil.move(str(temp_path), str(src_path))
            return f"Удалено строк: {deleted_lines}"
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            return f"Ошибка удаления строк: {e}"
