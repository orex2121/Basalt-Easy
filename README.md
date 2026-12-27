![Basalt dashboard: generation speed and resource usage](assets/basalt-dashboard.png)

![Basalt model settings](assets/basalt-settings.png)

# Basalt Portable for Windows

A portable Windows setup for [Basalt](https://github.com/jesdga95/basalt): run supported local AI models, configure them in a graphical interface, and connect them to applications such as ZCode.

🇬🇧 [English](#-english) | 🇷🇺 [Русский](#-русский)

---

## 🇬🇧 English

### ✨ Features

- **Local model server:** OpenAI-compatible and Anthropic-compatible APIs, plus a browser dashboard and chat.
- **Portable setup:** Python, CUDA libraries, FFmpeg and other required components are installed inside the chosen folder. The NVIDIA driver is installed separately.
- **Model launchers:** Start a model with its named BAT file. If multiple downloads are available, choose a variant; missing weights can be downloaded after confirmation.
- **Model settings:** Select a model in `_Settings-Basalt.bat` to adjust its context, memory reservations and other supported options. Settings are saved separately for each model family.
- **Updates:** `_Update.bat` compares the installed and available Basalt versions and asks before updating. Missing launchers from the updated model catalog are created without replacing existing launchers.
- **Client configuration:** After the model is loaded, the console shows the address, model ID and suggested settings for ZCode and similar clients.

### 💻 Requirements

- Windows x64, a supported NVIDIA Blackwell GPU and a compatible NVIDIA driver.
- Internet access for installation, updates and model downloads.
- Sufficient disk space, GPU memory and RAM for the chosen model and context. A 12 GB GPU is a starting point for the configuration, not a guarantee that every model will fit.

### 📦 Getting Started

1. Download or clone all repository files into a writable folder and run `_Install.bat`. The installer downloads Basalt and its dependencies; it does not download model weights.
2. Run the BAT file named after your model. Select the desired variant and confirm the download if prompted.
3. Keep the server console open. Once the model is loaded, open `http://127.0.0.1:8080/` for the dashboard and chat, or `http://127.0.0.1:8080/api-monitor` for the API monitor. These addresses assume the default port.
4. To change model settings, run `_Settings-Basalt.bat`, choose a model, select options and click **Добавить**. Restart the model for changes to take effect.

### 📂 Models already in the models folder

1. Place a compatible `.basalt` model file directly in the `models` folder, then run `_Add-Custom-Models.bat`.
2. The tool discovers eligible local files and creates a launcher named `__ModelsFolder--<filename>.bat`. Existing launchers are kept unchanged. Files that match built-in model families are handled by their existing launchers.
3. Run the new launcher to start the model. In `_Settings-Basalt.bat`, it appears with a `Custom--` prefix; common settings are available for it. Click **Добавить** and restart the model to apply changes.

Files directly in `models` without the `.basalt` extension are listed as skipped; a console warning is highlighted in yellow when supported. Renaming a file does not convert it to Basalt. The extension alone does not guarantee that the model architecture or its weights are supported. Subfolders are not scanned. See [Basalt conversion documentation](https://github.com/jesdga95/basalt/blob/main/docs/model-file.md) for supported conversion options.

For local and newly discovered models, **vision** is optional and disabled by default. Enable `dynamic` only when the model and its `.basalt` pack support images; if loading or image processing fails, clear the checkbox and restart. For compatible Muse Glimmer 1.5 packs with a vision module, `dynamic` is recommended. Enable **Image** in ZCode as well.

### 🔌 Connecting ZCode

Use the values printed by the server console for the running model. With the default server address:

| Setting | Value |
| --- | --- |
| Base URL | `http://127.0.0.1:8080/v1` |
| API format | Chat Completions (`/chat/completions`) |
| API key | `local` |
| Model ID | The ID printed in the console or returned by `/v1/models` |
| Context window and max output tokens | Use the values printed in the console for the current model |

### ⚖️ Credits and third-party components

This is a portable setup for [Basalt](https://github.com/jesdga95/basalt), created by Jesús Gulfo and contributors. Basalt and downloaded dependencies have their own licenses. Model weights are downloaded separately and are subject to their respective licenses. The detailed Russian guide is available in [Инструкция.html](Инструкция.html).

[⬆ Back to language selection](#basalt-portable-for-windows)

---

## 🇷🇺 Русский

Портативная сборка [Basalt](https://github.com/jesdga95/basalt) для запуска поддерживаемых моделей на компьютере с Windows, настройки параметров через графическое окно и подключения к ZCode и другим приложениям.

### ✨ Возможности

- **Локальный сервер моделей:** API, совместимый с OpenAI и Anthropic, веб-панель мониторинга и чат.
- **Портативная установка:** Python, библиотеки CUDA, FFmpeg и другие компоненты устанавливаются внутрь выбранной папки. Драйвер NVIDIA устанавливается отдельно.
- **Запуск моделей:** у каждого семейства есть свой BAT-файл. Если доступны несколько вариантов модели, можно выбрать подходящий; при отсутствии файла программа предложит его скачать.
- **Настройки моделей:** в `_Settings-Basalt.bat` можно выбрать модель и изменить контекст, резерв памяти и другие поддерживаемые параметры. Настройки сохраняются отдельно для каждого семейства.
- **Обновление:** `_Update.bat` сравнивает установленную и доступную версии Basalt и запрашивает подтверждение. После обновления недостающие файлы запуска из каталога моделей создаются без замены существующих.
- **Подключение клиентов:** после загрузки модели консоль показывает адрес, Model ID и рекомендуемые параметры для ZCode и других приложений.

### 💻 Системные требования

- Windows x64, поддерживаемая видеокарта NVIDIA Blackwell и совместимый драйвер NVIDIA.
- Интернет для установки, обновления и скачивания моделей.
- Достаточно места на диске, видеопамяти и оперативной памяти для выбранной модели и контекста. Видеокарта с 12 ГБ — ориентир для настроек сборки, а не гарантия запуска каждой модели.

### 📦 Установка и запуск

1. Скачайте или клонируйте все файлы репозитория в папку, доступную для записи, и запустите `_Install.bat`. Установщик скачает Basalt и необходимые компоненты, но не будет скачивать модель.
2. Запустите BAT-файл с названием нужной модели. Выберите вариант и подтвердите скачивание, если программа предложит его загрузить.
3. Не закрывайте консоль сервера. После загрузки модели откройте `http://127.0.0.1:8080/` для панели и чата или `http://127.0.0.1:8080/api-monitor` для мониторинга API. Адреса приведены для порта по умолчанию.
4. Для изменения параметров откройте `_Settings-Basalt.bat`, выберите модель, отметьте настройки и нажмите **«Добавить»**. Перезапустите модель, чтобы применить изменения.

### 📂 Модели в папке models

1. Поместите совместимый файл модели `.basalt` непосредственно в папку `models` и запустите `_Add-Custom-Models.bat`.
2. Программа найдёт подходящие локальные файлы и создаст для каждого файл запуска с именем `__ModelsFolder--<имя файла>.bat`. Существующие BAT-файлы не перезаписываются. Для моделей известных встроенных семейств используются их обычные файлы запуска.
3. Запустите созданный BAT-файл. В `_Settings-Basalt.bat` модель отображается с префиксом `Custom--`: для неё доступны общие настройки. Нажмите **«Добавить»** и перезапустите модель, чтобы применить изменения.

Файлы непосредственно в `models` без расширения `.basalt` перечисляются как пропущенные; при поддержке терминалом предупреждение выделяется жёлтым цветом. Переименование файла не конвертирует модель в Basalt. Само расширение не гарантирует, что архитектура и веса модели поддерживаются. Вложенные папки не проверяются. Поддерживаемые варианты конвертации описаны в [документации Basalt](https://github.com/jesdga95/basalt/blob/main/docs/model-file.md).

Для локальных и новых моделей настройка **vision** необязательна и по умолчанию выключена. Выбирайте `dynamic`, только если модель и её файл `.basalt` поддерживают изображения; при ошибке запуска или обработки снимите флажок и перезапустите модель. Для совместимого пакета Muse Glimmer 1.5 с модулем изображений рекомендуется `dynamic`. В ZCode также включите тип входа **Image**.

### 🔌 Подключение ZCode

Используйте значения, показанные в консоли запущенной модели. При адресе сервера по умолчанию:

| Настройка | Значение |
| --- | --- |
| Base URL | `http://127.0.0.1:8080/v1` |
| API format | Chat Completions (`/chat/completions`) |
| API key | `local` |
| Model ID | Из консоли или ответа `/v1/models` |
| Context window и Max output tokens | Значения, показанные в консоли для текущей модели |

### ⚖️ Авторы и сторонние компоненты

Это портативная сборка для [Basalt](https://github.com/jesdga95/basalt), созданного Jesús Gulfo и участниками проекта. Basalt и скачиваемые компоненты распространяются на условиях своих лицензий. Модели скачиваются отдельно и имеют собственные лицензии. Подробное руководство находится в файле [Инструкция.html](Инструкция.html).

[⬆ Вернуться к выбору языка](#basalt-portable-for-windows)
