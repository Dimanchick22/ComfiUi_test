# ComfyUI Telegram Bot Integration

Telegram бот для интеграции с ComfyUI API. Позволяет выполнять workflow через Telegram и получать результаты обратно.

## Возможности

- 🤖 Генерация изображений по текстовому описанию через команду `/generate`
- 🖼️ Обработка загруженных изображений (img2img)
- 📊 Отслеживание прогресса выполнения в реальном времени
- ⚡ Асинхронная обработка через WebSocket
- 📤 Автоматическая отправка результатов в Telegram

## Как это работает

1. **Пользователь отправляет запрос** через Telegram (команду или изображение)
2. **Бот обрабатывает запрос** и создает соответствующий workflow для ComfyUI
3. **Workflow отправляется в ComfyUI** через HTTP API
4. **Прогресс отслеживается** через WebSocket соединение
5. **Результаты возвращаются** пользователю в Telegram

## Установка

### 1. Требования

- Python 3.8+
- Запущенный сервер ComfyUI
- Telegram Bot Token (получить у [@BotFather](https://t.me/botfather))

### 2. Клонирование репозитория

```bash
git clone https://github.com/Dimanchick22/ComfiUi_test.git
cd ComfiUi_test
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка окружения

Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируйте `.env` и укажите ваши настройки:

```env
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_bot_token_here

# ComfyUI Configuration
COMFYUI_HOST=127.0.0.1
COMFYUI_PORT=8188
```

### 5. Настройка ComfyUI

Убедитесь, что ComfyUI запущен и доступен по указанному адресу:

```bash
# В директории ComfyUI
python main.py --listen 0.0.0.0 --port 8188
```

## Использование

### Запуск бота

```bash
python telegram_bot.py
```

### Команды бота

- `/start` - Показать приветственное сообщение
- `/help` - Показать справку
- `/generate <описание>` - Генерация изображения по текстовому описанию

### Примеры использования

**Генерация изображения:**
```
/generate beautiful sunset over ocean
```

**Обработка изображения:**
1. Отправьте изображение боту
2. Бот автоматически обработает его и вернет результат

## Архитектура

### Компоненты

```
ComfiUi_test/
├── telegram_bot.py       # Основной файл Telegram бота
├── comfyui_client.py     # API клиент для работы с ComfyUI
├── config.py             # Конфигурация приложения
├── requirements.txt      # Зависимости Python
├── .env.example          # Пример конфигурации
├── .gitignore           # Git ignore файл
└── workflows/           # Примеры workflow
    └── example_workflow.json
```

### Класс ComfyUIClient

Основной API клиент для взаимодействия с ComfyUI:

**Методы:**
- `upload_image()` - Загрузка изображения на сервер
- `queue_prompt()` - Отправка workflow в очередь
- `track_progress()` - Отслеживание прогресса через WebSocket
- `execute_workflow()` - Выполнение workflow и получение результатов
- `get_output_images()` - Получение выходных изображений
- `get_image()` - Загрузка изображения с сервера
- `get_history()` - Получение истории выполнения

### Класс TelegramComfyUIBot

Telegram бот с обработчиками:

**Обработчики:**
- `start_command()` - Команда /start
- `help_command()` - Команда /help
- `generate_command()` - Команда /generate
- `handle_photo()` - Обработка фото

**Методы:**
- `process_text_to_image()` - Генерация изображения из текста
- `create_text_to_image_workflow()` - Создание workflow для text-to-image
- `create_image_processing_workflow()` - Создание workflow для img2img

## Настройка Workflow

### Использование собственных workflow

1. Экспортируйте workflow из ComfyUI UI (кнопка "Save API Format")
2. Сохраните JSON файл в папку `workflows/`
3. Загрузите workflow в коде:

```python
import json

def load_custom_workflow(workflow_path: str, **params) -> dict:
    with open(workflow_path, 'r') as f:
        workflow = json.load(f)

    # Настройте параметры workflow
    # Например, замените prompt:
    if 'positive_prompt_node_id' in params:
        node_id = params['positive_prompt_node_id']
        workflow[node_id]['inputs']['text'] = params.get('prompt', '')

    return workflow
```

### Пример модификации workflow

```python
def create_text_to_image_workflow(self, prompt: str) -> dict:
    # Загружаем базовый workflow
    with open('workflows/example_workflow.json', 'r') as f:
        workflow = json.load(f)

    # Модифицируем параметры
    workflow['6']['inputs']['text'] = prompt  # Positive prompt
    workflow['3']['inputs']['seed'] = random.randint(0, 2**32)  # Random seed

    return workflow
```

## ComfyUI API Документация

### HTTP Endpoints

- `POST /prompt` - Отправка workflow в очередь
- `GET /history/{prompt_id}` - Получение истории выполнения
- `GET /view` - Получение изображения
- `POST /upload/image` - Загрузка изображения

### WebSocket

- `ws://{host}:{port}/ws?clientId={client_id}` - WebSocket для отслеживания прогресса

**Типы сообщений:**
- `progress` - Обновление прогресса выполнения
- `executing` - Информация о текущем выполняемом узле
- `executed` - Узел выполнен

## Решение проблем

### Бот не подключается к ComfyUI

1. Проверьте, что ComfyUI запущен:
```bash
curl http://localhost:8188/system_stats
```

2. Проверьте настройки в `.env` файле

3. Убедитесь, что нет firewall блокировки

### Workflow не выполняется

1. Проверьте правильность workflow JSON
2. Убедитесь, что все необходимые модели загружены в ComfyUI
3. Проверьте логи ComfyUI на наличие ошибок

### Изображения не отправляются

1. Проверьте, что workflow содержит узел `SaveImage`
2. Убедитесь, что путь к output папке доступен
3. Проверьте права доступа к файлам

## Расширение функциональности

### Добавление новых команд

```python
async def custom_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ваша кастомная команда"""
    # Ваш код здесь
    pass

# В методе run() добавьте:
self.application.add_handler(CommandHandler("custom", self.custom_command))
```

### Добавление различных workflow

```python
def create_upscale_workflow(self, image_name: str) -> dict:
    """Workflow для апскейла изображения"""
    workflow = {
        # Ваш workflow для апскейла
    }
    return workflow
```

### Добавление inline кнопок

```python
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

keyboard = [
    [
        InlineKeyboardButton("Опция 1", callback_data='1'),
        InlineKeyboardButton("Опция 2", callback_data='2'),
    ]
]
reply_markup = InlineKeyboardMarkup(keyboard)
await update.message.reply_text('Выберите опцию:', reply_markup=reply_markup)
```

## Безопасность

⚠️ **Важные замечания:**

1. Никогда не коммитьте `.env` файл с токенами
2. Используйте ограничение по количеству запросов (rate limiting)
3. Добавьте проверку разрешенных пользователей:

```python
ALLOWED_USER_IDS = [123456789, 987654321]  # Список разрешенных user_id

async def check_user(update: Update) -> bool:
    user_id = update.effective_user.id
    if user_id not in ALLOWED_USER_IDS:
        await update.message.reply_text("У вас нет доступа к этому боту.")
        return False
    return True
```

4. Настройте HTTPS для production использования

## Производительность

### Оптимизация

1. **Кэширование workflow** - сохраняйте часто используемые workflow
2. **Пул соединений** - используйте connection pooling для HTTP запросов
3. **Очередь задач** - используйте Redis/Celery для очереди задач при большой нагрузке

### Мониторинг

Добавьте логирование и мониторинг:

```python
import logging

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)
```

## Примеры использования

### 1. Базовая генерация изображений

```bash
/generate a cat sitting on a table
```

### 2. Обработка изображений

Отправьте фото боту, и оно будет обработано с использованием заданного workflow.

## FAQ

**Q: Можно ли использовать несколько workflow?**
A: Да, создайте разные методы для создания workflow и выбирайте нужный в зависимости от команды или контекста.

**Q: Как добавить поддержку video?**
A: ComfyUI поддерживает работу с видео через специальные узлы. Адаптируйте методы для работы с видео файлами.

**Q: Можно ли использовать бота для нескольких пользователей одновременно?**
A: Да, бот асинхронный и может обрабатывать множество запросов параллельно. Для большой нагрузки рекомендуется использовать очередь задач.

## Лицензия

MIT License - используйте свободно для личных и коммерческих проектов.

## Поддержка

Если у вас возникли вопросы или проблемы:

1. Проверьте раздел "Решение проблем"
2. Изучите логи бота и ComfyUI
3. Создайте Issue в репозитории

## Дополнительные ресурсы

- [ComfyUI GitHub](https://github.com/comfyanonymous/ComfyUI)
- [python-telegram-bot документация](https://docs.python-telegram-bot.org/)
- [ComfyUI API примеры](https://github.com/comfyanonymous/ComfyUI/tree/master/script_examples)

---

**Happy coding!** 🚀
