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
