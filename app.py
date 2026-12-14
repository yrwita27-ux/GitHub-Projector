import os
import gradio as gr
from pathlib import Path
from file_processor import LargeFileProcessor
from code_generator import UnlimitedCodeGenerator
from github_builder import GitHubAPKBuilder

processor = LargeFileProcessor()
generator = UnlimitedCodeGenerator()
builder = GitHubAPKBuilder()

THEMES = {
    "Чёрный (По умолчанию)": {"bg": "#000000", "panel": "#111111", "border": "#333333"},
    "Глубокий синий": {"bg": "#060b19", "panel": "#0f172a", "border": "#1e293b"},
    "Тёмный графит": {"bg": "#18181b", "panel": "#27272a", "border": "#3f3f46"},
    "Светлый (Белый)": {"bg": "#ffffff", "panel": "#f4f4f5", "border": "#d4d4d8"}
}

def build_dynamic_css(theme_name: str, text_color: str, font_size: int) -> str:
    t = THEMES.get(theme_name, THEMES["Чёрный (По умолчанию)"])
    return f"""
    <style>
        body, .gradio-container {{
            background-color: {t['bg']} !important;
            color: {text_color} !important;
            font-size: {font_size}px !important;
        }}
        .gr-box, .gr-panel, .gr-form, .gr-block {{
            background-color: {t['panel']} !important;
            border-color: {t['border']} !important;
            color: {text_color} !important;
        }}
        textarea, input, select, .gr-input {{
            background-color: {t['bg']} !important;
            color: {text_color} !important;
            border: 1px solid {t['border']} !important;
            font-size: {font_size}px !important;
        }}
        label, span, p, h1, h2, h3, .markdown-text {{
            color: {text_color} !important;
            font-size: {font_size}px !important;
        }}
        h1 {{
            font-size: {font_size + 10}px !important;
            font-weight: bold !important;
        }}
        button.primary {{
            background: #2563eb !important;
            color: #ffffff !important;
            border: none !important;
        }}
    </style>
    """

def update_settings(api_key, model_name, gh_token, gh_owner, gh_repo):
    if api_key:
        generator.api_key = api_key.strip()
    if model_name:
        generator.model = model_name.strip()
    if gh_token:
        builder.token = gh_token.strip()
    if gh_owner:
        builder.owner = gh_owner.strip()
    if gh_repo:
        builder.repo = gh_repo.strip()
    builder.api_base = "https://github.com" + builder.owner + "/" + builder.repo
    return "Настройки API и GitHub успешно применены."

def chat_direct(message, history):
    if not message.strip():
        return history, ""
    messages = [{"role": "system", "content": generator.system_prompt}]
    for user_msg, bot_msg in history:
        messages.append({"role": "user", "content": user_msg})
        if bot_msg:
            messages.append({"role": "assistant", "content": bot_msg})
    messages.append({"role": "user", "content": message})
    reply = generator._call_llm(messages, max_tokens=4096)
    history.append((message, reply))
    return history, ""

def ask_code_estimate(task_desc):
    if not task_desc.strip():
        return "Опишите задачу, чтобы рассчитать объем кода."
    return generator.estimate_lines(task_desc)

def run_unlimited_code(task_desc, lines_count, save_name):
    if not task_desc.strip():
        return "Введите описание кода.", ""
    code = generator.generate_long_code(task_desc, target_lines=int(lines_count))
    status = ""
    if save_name.strip():
        status = generator.save_generated_code(code, save_name.strip())
    return code, status

def inspect_uploaded_file(file_obj):
    if file_obj is None:
        return "Файл не загружен.", ""
    info = processor.get_file_info(file_obj.name)
    if "error" in info:
        return info["error"], ""
    summary = (
        f"Имя: {info['name']} | Формат: {info['extension']} | "
        f"Размер: {info['size_mb']} МБ ({info['size_gb']} ГБ) | "
        f"Поддержка: {'Да' if info['supported'] else 'Нет'} | "
        f"Лимит 5 ГБ: {'ОК' if info['within_limit'] else 'Превышен'}"
    )
    preview = processor.read_preview(file_obj.name)
    return summary, preview

def process_file_edit(file_obj, mode, target_text, replacement_text):
    if file_obj is None:
        return "Сначала загрузите файл.", None
    if not target_text:
        return "Укажите текст или шаблон для поиска/удаления.", file_obj.name
    if mode == "Заменить / Удалить фрагмент":
        res = processor.replace_in_large_text_file(file_obj.name, target_text, replacement_text or "")
    else:
        res = processor.delete_lines_matching(file_obj.name, target_text)
    return res, file_obj.name

def push_file_to_github(file_obj, target_repo_path, commit_msg):
    if file_obj is None:
        return "Выберите файл для отправки."
    target = target_repo_path.strip() or Path(file_obj.name).name
    return builder.upload_or_update_file(file_obj.name, target, commit_msg or "Update via GitHub Projector")
    with gr.Blocks(title="GitHub Projector") as demo:
    style_injector = gr.HTML(build_dynamic_css("Чёрный (По умолчанию)", "#ffffff", 15))
    
    gr.Markdown("# GitHub Projector")
    
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Оформление меню")
            theme_selector = gr.Dropdown(
                choices=list(THEMES.keys()),
                value="Чёрный (По умолчанию)",
                label="Цвет фона"
            )
            text_color_picker = gr.ColorPicker(value="#ffffff", label="Цвет текста")
            font_size_slider = gr.Slider(minimum=12, maximum=24, value=15, step=1, label="Размер шрифта (px)")
            
            gr.Markdown("### Подключение ИИ и GitHub")
            api_key_input = gr.Textbox(label="API Ключ (OpenRouter / Gemini / OpenAI)", type="password")
            model_input = gr.Textbox(value="google/gemini-2.0-flash-001", label="Модель нейросети")
            gh_token_input = gr.Textbox(label="GitHub Token (ghp_...)", type="password")
            gh_owner_input = gr.Textbox(value="yrwita27-ux", label="Владелец репозитория")
            gh_repo_input = gr.Textbox(value="GitHub-Projector", label="Имя репозитория")
            save_cfg_btn = gr.Button("Сохранить настройки", variant="primary")
            cfg_status = gr.Textbox(label="Статус подключения", interactive=False)

        with gr.Column(scale=3):
            with gr.Tabs():
                with gr.Tab("Чат без ограничений"):
                    chatbot = gr.Chatbot(height=420, label="GitHub Projector AI")
                    with gr.Row():
                        msg_input = gr.Textbox(placeholder="Задайте любой вопрос или команду...", show_label=False, scale=4)
                        send_btn = gr.Button("Отправить", variant="primary", scale=1)
                    clear_btn = gr.Button("Очистить чат")

                with gr.Tab("Генератор длинного кода"):
                    code_task = gr.Textbox(lines=3, label="Что нужно написать (приложение, скрипт, модуль)")
                    with gr.Row():
                        estimate_btn = gr.Button("1. Узнать, сколько нужно строк")
                        target_lines_num = gr.Number(value=800, label="Сколько строк сгенерировать", precision=0)
                        save_filename = gr.Textbox(value="generated_app.py", label="Имя файла для сохранения")
                    estimate_output = gr.Textbox(label="Оценка объема кода", interactive=False)
                    generate_code_btn = gr.Button("2. Написать весь код полностью", variant="primary")
                    code_save_status = gr.Textbox(label="Статус сохранения", interactive=False)
                    generated_code_box = gr.Code(label="Готовый код", language="python", lines=20)

                with gr.Tab("Файлы до 5 ГБ (APK, EXE, PDF, XML, HTML, TXT)"):
                    file_input = gr.File(label="Загрузите файл (до 5 ГБ)")
                    file_info_box = gr.Textbox(label="Информация о файле", interactive=False)
                    file_preview_box = gr.Textbox(lines=10, label="Предпросмотр содержимого", interactive=False)
                    
                    gr.Markdown("#### Редактирование и удаление данных")
                    edit_mode = gr.Radio(
                        choices=["Заменить / Удалить фрагмент", "Удалить все строки с совпадением"],
                        value="Заменить / Удалить фрагмент",
                        label="Режим обработки"
                    )
                    target_str_input = gr.Textbox(label="Что найти (текст или регулярное выражение)")
                    replace_str_input = gr.Textbox(label="На что заменить (оставьте пустым для удаления)")
                    apply_edit_btn = gr.Button("Выполнить обработку файла", variant="primary")
                    edit_status_box = gr.Textbox(label="Результат обработки", interactive=False)
                    download_edited_file = gr.File(label="Скачать обработанный файл")

                with gr.Tab("GitHub & Сборка APK"):
                    gr.Markdown("Отправка файлов в репозиторий и облачная компиляция APK без ПК")
                    with gr.Row():
                        gh_file_input = gr.File(label="Файл для отправки на GitHub")
                        with gr.Column():
                            gh_target_path = gr.Textbox(label="Путь в репозитории (например: app/src/main.py)")
                            gh_commit_msg = gr.Textbox(value="Update via GitHub Projector", label="Комментарий коммита")
                            gh_upload_btn = gr.Button("Отправить файл на GitHub", variant="primary")
                    
                    gh_action_log = gr.Textbox(lines=4, label="Лог GitHub Actions", interactive=False)
                    with gr.Row():
                        init_wf_btn = gr.Button("1. Создать конфиг сборки (build_apk.yml)")
                        run_build_btn = gr.Button("2. Запустить сборку APK", variant="primary")
                        check_build_btn = gr.Button("3. Проверить статус и скачать APK")

    for control in [theme_selector, text_color_picker, font_size_slider]:
        control.change(
            fn=build_dynamic_css,
            inputs=[theme_selector, text_color_picker, font_size_slider],
            outputs=[style_injector]
        )

    save_cfg_btn.click(
        fn=update_settings,
        inputs=[api_key_input, model_input, gh_token_input, gh_owner_input, gh_repo_input],
        outputs=[cfg_status]
    )
    send_btn.click(fn=chat_direct, inputs=[msg_input, chatbot], outputs=[chatbot, msg_input])
    msg_input.submit(fn=chat_direct, inputs=[msg_input, chatbot], outputs=[chatbot, msg_input])
    clear_btn.click(fn=lambda: [], outputs=[chatbot])

    estimate_btn.click(fn=ask_code_estimate, inputs=[code_task], outputs=[estimate_output])
    generate_code_btn.click(
        fn=run_unlimited_code,
        inputs=[code_task, target_lines_num, save_filename],
        outputs=[generated_code_box, code_save_status]
    )

    file_input.change(fn=inspect_uploaded_file, inputs=[file_input], outputs=[file_info_box, file_preview_box])
    apply_edit_btn.click(
        fn=process_file_edit,
        inputs=[file_input, edit_mode, target_str_input, replace_str_input],
        outputs=[edit_status_box, download_edited_file]
    )

    gh_upload_btn.click(
        fn=push_file_to_github,
        inputs=[gh_file_input, gh_target_path, gh_commit_msg],
        outputs=[gh_action_log]
    )
    init_wf_btn.click(fn=builder.create_default_apk_workflow, outputs=[gh_action_log])
    run_build_btn.click(fn=builder.trigger_apk_build, outputs=[gh_action_log])
    check_build_btn.click(fn=builder.get_latest_build_status, outputs=[gh_action_log])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, max_file_size="5gb", share=True)
