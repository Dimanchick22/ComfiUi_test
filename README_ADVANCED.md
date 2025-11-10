# ComfyUI Telegram Bot - Advanced Version

Продвинутая версия Telegram бота для ComfyUI с полным контролем над workflow и пользовательскими настройками.

## Новые возможности

### 🎨 Продвинутый Workflow Manager
- Работа с реальным workflow ComfyUI
- Полная настройка всех параметров генерации
- Поддержка UltimateSDUpscale
- Интеграция с Power Lora Loader
- Wildcard prompts

### ⚙️ Расширенные настройки
- **Разрешение**: 8+ предустановок (от 512x512 до 1920x1080)
- **Шаги генерации**: 10-150 шагов
- **CFG Scale**: 1.0-30.0
- **Апскейл**: 1x-4x с UltimateSDUpscale
- **Sampler**: 13 различных samplers
- **Негативный промпт**: Настраиваемый
- **Checkpoint**: Выбор модели

### 🎯 Готовые пресеты
- ⚡ **Быстрая генерация** (10 шагов, 512x512, без апскейла)
- 📊 **Стандартное качество** (20 шагов, 720x1080, 2x апскейл)
- ⭐ **Высокое качество** (30 шагов, 1024x1024, 2x апскейл)
- 💎 **Максимальное качество** (50 шагов, 1080x1920, 4x апскейл)

### 🔘 Inline кнопки
- Интерактивное меню настроек
- Быстрый доступ ко всем параметрам
- Визуальные индикаторы прогресса
- Подтверждения изменений

## Структура проекта

```
ComfiUi_test/
├── advanced_bot.py              # Продвинутый бот с UI
├── telegram_bot.py              # Базовый бот
├── comfyui_client.py           # API клиент
├── workflow_manager.py         # Менеджер workflow
├── config.py                   # Конфигурация
├── requirements.txt            # Зависимости
├── .env.example               # Пример настроек
└── workflows/
    ├── advanced_workflow.json  # Продвинутый workflow
    └── example_workflow.json   # Базовый workflow
```

## Установка

### 1. Клонирование и установка зависимостей

```bash
git clone <repository>
cd ComfiUi_test
pip install -r requirements.txt
```

### 2. Настройка окружения

Создайте файл `.env`:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
COMFYUI_HOST=127.0.0.1
COMFYUI_PORT=8188
```

### 3. Запуск ComfyUI

Убедитесь, что у вас установлены необходимые кастомные ноды:
- ComfyUI_Comfyroll_CustomNodes
- rgthree-comfy
- ComfyUI-Impact-Pack
- ComfyUI_UltimateSDUpscale

```bash
# В директории ComfyUI
python main.py --listen 0.0.0.0 --port 8188
```

### 4. Запуск бота

**Базовая версия:**
```bash
python telegram_bot.py
```

**Продвинутая версия:**
```bash
python advanced_bot.py
```

## Команды бота

### Основные команды

```
/start      - Запуск бота и главное меню
/help       - Подробная справка
/generate   - Генерация изображения
/settings   - Меню настроек
/status     - Текущие настройки
```

### Команды настроек

```
/resolution - Выбор разрешения
/steps      - Количество шагов (10-150)
/cfg        - CFG Scale (1.0-30.0)
/upscale    - Коэффициент апскейла (1.0-4.0)
/sampler    - Выбор sampler
/presets    - Готовые пресеты
```

## Примеры использования

### 1. Быстрая генерация

```
/generate beautiful anime girl with blue hair
```

### 2. Генерация с настройками

```
/steps 30
/cfg 7.0
/upscale 2
/generate cyberpunk city at night, neon lights, rain
```

### 3. Использование пресета

```
/presets
[Выбираете "Максимальное качество"]
/generate detailed portrait of a warrior
```

### 4. Интерактивное меню

1. Нажмите кнопку "⚙️ Настройки"
2. Выберите нужный параметр
3. Установите значение
4. Используйте `/generate <prompt>`

## Workflow Manager API

### Создание кастомного workflow

```python
from workflow_manager import AdvancedWorkflowManager

manager = AdvancedWorkflowManager()

# Создание workflow с кастомными параметрами
workflow = manager.create_custom_workflow(
    prompt="beautiful landscape",
    negative_prompt="bad quality, blurry",
    width=1024,
    height=1024,
    steps=30,
    cfg=7.0,
    upscale_factor=2.0,
    seed=-1,  # Случайный seed
    user_id="12345"
)
```

### Настройка параметров

```python
# Изменение промпта
manager.set_positive_prompt("your amazing prompt here")

# Изменение негативного промпта
manager.set_negative_prompt("bad quality, blurry")

# Установка разрешения
manager.set_resolution(1920, 1080)

# Установка шагов
manager.set_steps(50)

# Установка CFG
manager.set_cfg_scale(8.0)

# Установка апскейла
manager.set_upscale_factor(4.0)

# Установка seed
manager.set_seed(123456)

# Случайный seed
manager.set_random_seed()

# Получение готового workflow
workflow = manager.get_workflow()
```

## ComfyUI Workflow

### Узлы workflow

Продвинутый workflow включает следующие узлы:

1. **Checkpoint Loader** (узел 270) - Загрузка модели
2. **Power Lora Loader** (узел 209) - Загрузка LoRA
3. **Wildcard Encode** (узел 152) - Positive prompt
4. **CLIP Text Encode** (узел 122) - Negative prompt
5. **Seed Generator** (узел 279) - Генератор seed
6. **Aspect Ratio** (узел 196) - Настройка разрешения
7. **KSampler** (узел 146) - Основная генерация
8. **Upscale Factor** (узел 288) - Коэффициент апскейла
9. **Ultimate SD Upscale** (узел 35) - Апскейл изображения
10. **Save Image** (узел 290) - Сохранение результата

### Настройка своего workflow

1. Создайте workflow в ComfyUI UI
2. Экспортируйте в API формате (кнопка "Save (API Format)")
3. Сохраните в `workflows/your_workflow.json`
4. Адаптируйте `workflow_manager.py` под ваши узлы

## Настройка параметров

### Разрешения

Доступные разрешения:
- 512x512 (Square)
- 512x768 (Portrait)
- 768x512 (Landscape)
- 720x1080 (HD Portrait)
- 1080x720 (HD Landscape)
- 1024x1024 (Square HD)
- 1280x720 (720p)
- 1920x1080 (1080p)

### Samplers

Доступные samplers:
- euler
- euler_ancestral
- heun
- dpm_2
- dpm_2_ancestral
- lms
- dpmpp_sde (рекомендуется)
- dpmpp_2m
- dpmpp_2s_ancestral
- ddim
- uni_pc

### Оптимальные настройки

**Для качества:**
- Steps: 30-50
- CFG: 7-8
- Upscale: 2x-4x
- Sampler: dpmpp_sde

**Для скорости:**
- Steps: 10-20
- CFG: 5-6
- Upscale: 1x-2x
- Sampler: euler

**Универсальные:**
- Steps: 20-30
- CFG: 6-7
- Upscale: 2x
- Sampler: dpmpp_sde

## Расширение функциональности

### Добавление новых команд

```python
async def my_custom_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ваша кастомная команда"""
    await update.message.reply_text("Привет!")

# В методе run():
self.application.add_handler(CommandHandler("mycmd", self.my_custom_command))
```

### Добавление новых пресетов

```python
# В методе button_callback(), секция preset:
elif preset == "my_preset":
    settings.update({
        'width': 1024,
        'height': 1024,
        'steps': 40,
        'cfg': 7.5,
        'upscale_factor': 3.0
    })
    preset_name = "🎯 Мой пресет"
```

### Сохранение настроек пользователя

Настройки пользователей хранятся в памяти. Для постоянного хранения:

```python
import json

def save_user_settings(self):
    with open('user_settings.json', 'w') as f:
        json.dump(self.user_settings, f)

def load_user_settings(self):
    try:
        with open('user_settings.json', 'r') as f:
            self.user_settings = json.load(f)
    except FileNotFoundError:
        self.user_settings = {}
```

## Troubleshooting

### Бот не подключается к ComfyUI

**Проблема:** Ошибка соединения

**Решение:**
```bash
# Проверьте, что ComfyUI запущен
curl http://localhost:8188/system_stats

# Проверьте настройки в .env
cat .env

# Проверьте firewall
sudo ufw status
```

### Workflow не выполняется

**Проблема:** Ошибка при выполнении workflow

**Решение:**
1. Убедитесь, что все кастомные ноды установлены
2. Проверьте, что модели существуют в ComfyUI
3. Проверьте логи ComfyUI на наличие ошибок
4. Проверьте формат workflow в `workflows/advanced_workflow.json`

### Кнопки не работают

**Проблема:** Inline кнопки не отвечают

**Решение:**
```python
# Убедитесь, что CallbackQueryHandler зарегистрирован
self.application.add_handler(CallbackQueryHandler(self.button_callback))

# Проверьте, что callback_data корректен
```

### Медленная генерация

**Проблема:** Генерация занимает слишком много времени

**Решение:**
1. Уменьшите количество шагов
2. Уменьшите разрешение
3. Уменьшите коэффициент апскейла
4. Используйте более быстрый sampler (euler)
5. Используйте пресет "Быстрая генерация"

## Безопасность

### Ограничение доступа

```python
ALLOWED_USERS = [123456789, 987654321]

async def check_access(update: Update) -> bool:
    user_id = update.effective_user.id
    if user_id not in ALLOWED_USERS:
        await update.message.reply_text("❌ У вас нет доступа к этому боту")
        return False
    return True

# В каждой команде:
if not await check_access(update):
    return
```

### Rate Limiting

```python
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self, max_requests=5, time_window=60):
        self.requests = {}
        self.max_requests = max_requests
        self.time_window = timedelta(seconds=time_window)

    def check_limit(self, user_id):
        now = datetime.now()
        if user_id not in self.requests:
            self.requests[user_id] = []

        # Удаляем старые запросы
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if now - req_time < self.time_window
        ]

        if len(self.requests[user_id]) >= self.max_requests:
            return False

        self.requests[user_id].append(now)
        return True
```

## Performance Tips

1. **Используйте кэширование** для часто используемых workflow
2. **Оптимизируйте разрешение** - не всегда нужно максимальное
3. **Используйте очередь** для множественных запросов
4. **Мониторьте ресурсы** сервера ComfyUI

## Roadmap

- [ ] Поддержка img2img через бота
- [ ] Batch генерация
- [ ] История генераций пользователя
- [ ] Сохранение избранных промптов
- [ ] Поддержка ControlNet
- [ ] Интеграция с базой данных
- [ ] Web панель управления
- [ ] Статистика использования

## Contributing

Если вы хотите добавить новые функции:

1. Fork репозитория
2. Создайте feature branch
3. Commit изменения
4. Push в branch
5. Создайте Pull Request

## License

MIT License

---

**Made with ❤️ for ComfyUI community**
