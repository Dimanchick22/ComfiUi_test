import asyncio
import logging
from io import BytesIO
from typing import Dict, Any
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    filters
)
from comfyui_client import ComfyUIClient
from workflow_manager import AdvancedWorkflowManager
import config

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
WAITING_PROMPT, WAITING_NEGATIVE, WAITING_STEPS, WAITING_CFG = range(4)


class AdvancedComfyUIBot:
    """Продвинутый Telegram бот с настройками для ComfyUI"""

    def __init__(self):
        self.comfy_client = ComfyUIClient(f"{config.COMFYUI_HOST}:{config.COMFYUI_PORT}")
        self.workflow_manager = AdvancedWorkflowManager()
        self.application = None

        # Хранилище настроек пользователей
        self.user_settings: Dict[int, Dict[str, Any]] = {}

    def get_user_settings(self, user_id: int) -> Dict[str, Any]:
        """Получение настроек пользователя"""
        if user_id not in self.user_settings:
            self.user_settings[user_id] = {
                'negative_prompt': 'lazyneg',
                'width': 720,
                'height': 1080,
                'steps': 20,
                'cfg': 5.0,
                'upscale_factor': 2.0,
                'sampler': 'dpmpp_sde',
            }
        return self.user_settings[user_id]

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        keyboard = [
            [
                InlineKeyboardButton("⚙️ Настройки", callback_data="settings"),
                InlineKeyboardButton("ℹ️ Помощь", callback_data="help")
            ],
            [
                InlineKeyboardButton("🎨 Быстрая генерация", callback_data="quick_gen")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        welcome_message = (
            "🎨 <b>Добро пожаловать в ComfyUI Bot!</b>\n\n"
            "Я помогу вам генерировать изображения с помощью ComfyUI.\n\n"
            "<b>Основные команды:</b>\n"
            "/generate &lt;промпт&gt; - Генерация изображения\n"
            "/settings - Настройки генерации\n"
            "/resolution - Выбор разрешения\n"
            "/upscale - Настройка апскейла\n"
            "/status - Текущие настройки\n"
            "/help - Подробная справка\n\n"
            "Используйте кнопки ниже для быстрого доступа!"
        )
        await update.message.reply_text(
            welcome_message,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_text = (
            "📖 <b>Подробная справка</b>\n\n"
            "<b>Генерация изображений:</b>\n"
            "/generate &lt;промпт&gt; - Создать изображение\n"
            "Пример: <code>/generate beautiful anime girl</code>\n\n"
            "<b>Настройки:</b>\n"
            "/settings - Главное меню настроек\n"
            "/resolution - Изменить разрешение (720x1080, 1080x720 и т.д.)\n"
            "/steps &lt;число&gt; - Количество шагов (20-50)\n"
            "/cfg &lt;число&gt; - CFG scale (5-8)\n"
            "/upscale &lt;число&gt; - Коэффициент апскейла (1-4)\n"
            "/sampler - Выбор sampler\n"
            "/negative &lt;промпт&gt; - Негативный промпт\n\n"
            "<b>Информация:</b>\n"
            "/status - Показать текущие настройки\n"
            "/presets - Готовые пресеты настроек\n\n"
            "<b>Пресеты качества:</b>\n"
            "• Быстрая (10 шагов, без апскейла)\n"
            "• Стандарт (20 шагов, 2x апскейл)\n"
            "• Высокое (30 шагов, 2x апскейл)\n"
            "• Максимум (50 шагов, 4x апскейл)\n\n"
            "💡 <b>Совет:</b> Используйте inline кнопки для быстрого доступа!"
        )
        await update.message.reply_text(help_text, parse_mode='HTML')

    async def generate_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /generate"""
        if not context.args:
            await update.message.reply_text(
                "❌ Пожалуйста, укажите описание для генерации.\n"
                "Пример: <code>/generate beautiful sunset over mountains</code>",
                parse_mode='HTML'
            )
            return

        prompt = " ".join(context.args)
        user_id = update.effective_user.id
        await self.process_generation(update, prompt, user_id)

    async def process_generation(self, update: Update, prompt: str, user_id: int):
        """Обработка генерации изображения"""
        status_message = await update.message.reply_text("⏳ Подготовка к генерации...")

        try:
            settings = self.get_user_settings(user_id)

            # Создаем workflow с настройками пользователя
            workflow = self.workflow_manager.create_custom_workflow(
                prompt=prompt,
                negative_prompt=settings['negative_prompt'],
                width=settings['width'],
                height=settings['height'],
                steps=settings['steps'],
                cfg=settings['cfg'],
                upscale_factor=settings['upscale_factor'],
                user_id=str(user_id)
            )

            # Callback для обновления прогресса
            last_progress = [0]

            async def on_progress(current, total):
                progress_percent = int((current / total) * 100) if total > 0 else 0
                if progress_percent - last_progress[0] >= 10:
                    last_progress[0] = progress_percent
                    try:
                        await status_message.edit_text(
                            f"🎨 Генерация: {progress_percent}%\n"
                            f"{'█' * (progress_percent // 5)}{'░' * (20 - progress_percent // 5)}"
                        )
                    except Exception:
                        pass

            # Выполняем workflow
            await status_message.edit_text("📤 Отправка в ComfyUI...")
            result = await self.comfy_client.execute_workflow(workflow, on_progress)

            # Получаем изображения
            await status_message.edit_text("📥 Получение результатов...")
            images = await self.comfy_client.get_output_images(result)

            if images:
                await status_message.edit_text("📮 Отправка изображений...")

                # Отправляем изображения
                for idx, image_data in enumerate(images):
                    caption = None
                    if idx == 0:
                        caption = (
                            f"✅ <b>Готово!</b>\n\n"
                            f"<b>Промпт:</b> {prompt[:100]}...\n"
                            f"<b>Разрешение:</b> {settings['width']}x{settings['height']}\n"
                            f"<b>Шаги:</b> {settings['steps']}\n"
                            f"<b>Апскейл:</b> x{settings['upscale_factor']}"
                        )

                    await update.message.reply_photo(
                        photo=BytesIO(image_data),
                        caption=caption,
                        parse_mode='HTML' if caption else None
                    )

                await status_message.delete()

                # Показываем кнопки для дальнейших действий
                keyboard = [
                    [InlineKeyboardButton("🔄 Регенерировать", callback_data=f"regen:{prompt}")],
                    [InlineKeyboardButton("⚙️ Изменить настройки", callback_data="settings")]
                ]
                await update.message.reply_text(
                    "Что дальше?",
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
            else:
                await status_message.edit_text(
                    "❌ Не удалось получить изображения.\n"
                    "Проверьте настройки workflow."
                )

        except Exception as e:
            logger.error(f"Ошибка при генерации: {e}", exc_info=True)
            await status_message.edit_text(
                f"❌ Произошла ошибка: {str(e)}\n\n"
                "Убедитесь, что:\n"
                "• ComfyUI запущен и доступен\n"
                "• Все необходимые модели загружены\n"
                "• Настройки корректны"
            )

    async def settings_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню настроек"""
        keyboard = [
            [
                InlineKeyboardButton("📐 Разрешение", callback_data="setting_resolution"),
                InlineKeyboardButton("📊 Шаги", callback_data="setting_steps")
            ],
            [
                InlineKeyboardButton("🎚️ CFG", callback_data="setting_cfg"),
                InlineKeyboardButton("🔍 Апскейл", callback_data="setting_upscale")
            ],
            [
                InlineKeyboardButton("🎨 Sampler", callback_data="setting_sampler"),
                InlineKeyboardButton("🚫 Негатив", callback_data="setting_negative")
            ],
            [
                InlineKeyboardButton("📋 Пресеты", callback_data="presets"),
                InlineKeyboardButton("ℹ️ Статус", callback_data="status")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "⚙️ <b>Настройки генерации</b>\n\n"
            "Выберите параметр для изменения:",
            reply_markup=reply_markup,
            parse_mode='HTML'
        )

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать текущие настройки"""
        user_id = update.effective_user.id
        settings = self.get_user_settings(user_id)

        status_text = (
            "📊 <b>Текущие настройки:</b>\n\n"
            f"📐 <b>Разрешение:</b> {settings['width']}x{settings['height']}\n"
            f"📊 <b>Шаги:</b> {settings['steps']}\n"
            f"🎚️ <b>CFG Scale:</b> {settings['cfg']}\n"
            f"🔍 <b>Апскейл:</b> x{settings['upscale_factor']}\n"
            f"🎨 <b>Sampler:</b> {settings['sampler']}\n"
            f"🚫 <b>Негативный промпт:</b> {settings['negative_prompt'][:50]}...\n"
        )

        keyboard = [[InlineKeyboardButton("⚙️ Изменить настройки", callback_data="settings")]]
        await update.message.reply_text(
            status_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    async def resolution_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Выбор разрешения"""
        resolutions = self.workflow_manager.get_available_resolutions()

        keyboard = []
        for width, height, name in resolutions:
            keyboard.append([
                InlineKeyboardButton(
                    f"{name} ({width}x{height})",
                    callback_data=f"res:{width}:{height}"
                )
            ])

        await update.message.reply_text(
            "📐 <b>Выберите разрешение:</b>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    async def steps_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Изменение количества шагов"""
        if not context.args:
            keyboard = [
                [
                    InlineKeyboardButton("10 (Быстро)", callback_data="steps:10"),
                    InlineKeyboardButton("20 (Стандарт)", callback_data="steps:20")
                ],
                [
                    InlineKeyboardButton("30 (Качество)", callback_data="steps:30"),
                    InlineKeyboardButton("50 (Максимум)", callback_data="steps:50")
                ]
            ]
            await update.message.reply_text(
                "📊 <b>Выберите количество шагов:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
        else:
            try:
                steps = int(context.args[0])
                if 1 <= steps <= 150:
                    user_id = update.effective_user.id
                    self.get_user_settings(user_id)['steps'] = steps
                    await update.message.reply_text(f"✅ Количество шагов установлено: {steps}")
                else:
                    await update.message.reply_text("❌ Укажите число от 1 до 150")
            except ValueError:
                await update.message.reply_text("❌ Укажите корректное число")

    async def cfg_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Изменение CFG scale"""
        if not context.args:
            keyboard = [
                [
                    InlineKeyboardButton("3.0", callback_data="cfg:3.0"),
                    InlineKeyboardButton("5.0", callback_data="cfg:5.0"),
                    InlineKeyboardButton("7.0", callback_data="cfg:7.0")
                ],
                [
                    InlineKeyboardButton("8.0", callback_data="cfg:8.0"),
                    InlineKeyboardButton("10.0", callback_data="cfg:10.0")
                ]
            ]
            await update.message.reply_text(
                "🎚️ <b>Выберите CFG Scale:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
        else:
            try:
                cfg = float(context.args[0])
                if 1.0 <= cfg <= 30.0:
                    user_id = update.effective_user.id
                    self.get_user_settings(user_id)['cfg'] = cfg
                    await update.message.reply_text(f"✅ CFG установлен: {cfg}")
                else:
                    await update.message.reply_text("❌ Укажите число от 1.0 до 30.0")
            except ValueError:
                await update.message.reply_text("❌ Укажите корректное число")

    async def upscale_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Изменение коэффициента апскейла"""
        if not context.args:
            keyboard = [
                [
                    InlineKeyboardButton("1x (без апскейла)", callback_data="upscale:1.0"),
                    InlineKeyboardButton("2x", callback_data="upscale:2.0")
                ],
                [
                    InlineKeyboardButton("3x", callback_data="upscale:3.0"),
                    InlineKeyboardButton("4x", callback_data="upscale:4.0")
                ]
            ]
            await update.message.reply_text(
                "🔍 <b>Выберите коэффициент апскейла:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
        else:
            try:
                upscale = float(context.args[0])
                if 1.0 <= upscale <= 4.0:
                    user_id = update.effective_user.id
                    self.get_user_settings(user_id)['upscale_factor'] = upscale
                    await update.message.reply_text(f"✅ Апскейл установлен: x{upscale}")
                else:
                    await update.message.reply_text("❌ Укажите число от 1.0 до 4.0")
            except ValueError:
                await update.message.reply_text("❌ Укажите корректное число")

    async def sampler_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Выбор sampler"""
        samplers = self.workflow_manager.get_available_samplers()

        keyboard = []
        for i in range(0, len(samplers), 2):
            row = []
            for sampler in samplers[i:i+2]:
                row.append(InlineKeyboardButton(
                    sampler, callback_data=f"sampler:{sampler}"
                ))
            keyboard.append(row)

        await update.message.reply_text(
            "🎨 <b>Выберите sampler:</b>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    async def presets_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Выбор пресета настроек"""
        keyboard = [
            [InlineKeyboardButton("⚡ Быстрая генерация", callback_data="preset:fast")],
            [InlineKeyboardButton("📊 Стандартное качество", callback_data="preset:standard")],
            [InlineKeyboardButton("⭐ Высокое качество", callback_data="preset:high")],
            [InlineKeyboardButton("💎 Максимальное качество", callback_data="preset:ultra")]
        ]

        await update.message.reply_text(
            "📋 <b>Выберите пресет:</b>\n\n"
            "⚡ Быстрая: 10 шагов, 512x512, без апскейла\n"
            "📊 Стандарт: 20 шагов, 720x1080, 2x апскейл\n"
            "⭐ Высокое: 30 шагов, 1024x1024, 2x апскейл\n"
            "💎 Максимум: 50 шагов, 1080x1920, 4x апскейл",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик inline кнопок"""
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        data = query.data

        if data == "settings":
            keyboard = [
                [
                    InlineKeyboardButton("📐 Разрешение", callback_data="setting_resolution"),
                    InlineKeyboardButton("📊 Шаги", callback_data="setting_steps")
                ],
                [
                    InlineKeyboardButton("🎚️ CFG", callback_data="setting_cfg"),
                    InlineKeyboardButton("🔍 Апскейл", callback_data="setting_upscale")
                ],
                [
                    InlineKeyboardButton("🎨 Sampler", callback_data="setting_sampler")
                ],
                [
                    InlineKeyboardButton("📋 Пресеты", callback_data="presets"),
                    InlineKeyboardButton("ℹ️ Статус", callback_data="status")
                ]
            ]
            await query.edit_message_text(
                "⚙️ <b>Настройки генерации</b>\n\nВыберите параметр:",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data == "status":
            settings = self.get_user_settings(user_id)
            status_text = (
                "📊 <b>Текущие настройки:</b>\n\n"
                f"📐 Разрешение: {settings['width']}x{settings['height']}\n"
                f"📊 Шаги: {settings['steps']}\n"
                f"🎚️ CFG: {settings['cfg']}\n"
                f"🔍 Апскейл: x{settings['upscale_factor']}\n"
                f"🎨 Sampler: {settings['sampler']}"
            )
            keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data="settings")]]
            await query.edit_message_text(
                status_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data == "help":
            help_text = (
                "📖 <b>Краткая справка</b>\n\n"
                "/generate &lt;промпт&gt; - Генерация\n"
                "/settings - Настройки\n"
                "/status - Текущие параметры\n"
                "/presets - Готовые пресеты"
            )
            keyboard = [[InlineKeyboardButton("◀️ Главное меню", callback_data="main_menu")]]
            await query.edit_message_text(
                help_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data.startswith("res:"):
            _, width, height = data.split(":")
            settings = self.get_user_settings(user_id)
            settings['width'] = int(width)
            settings['height'] = int(height)
            await query.edit_message_text(
                f"✅ Разрешение установлено: {width}x{height}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ Назад к настройкам", callback_data="settings")
                ]])
            )

        elif data.startswith("steps:"):
            steps = int(data.split(":")[1])
            self.get_user_settings(user_id)['steps'] = steps
            await query.edit_message_text(
                f"✅ Количество шагов: {steps}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ Назад", callback_data="settings")
                ]])
            )

        elif data.startswith("cfg:"):
            cfg = float(data.split(":")[1])
            self.get_user_settings(user_id)['cfg'] = cfg
            await query.edit_message_text(
                f"✅ CFG установлен: {cfg}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ Назад", callback_data="settings")
                ]])
            )

        elif data.startswith("upscale:"):
            upscale = float(data.split(":")[1])
            self.get_user_settings(user_id)['upscale_factor'] = upscale
            await query.edit_message_text(
                f"✅ Апскейл: x{upscale}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ Назад", callback_data="settings")
                ]])
            )

        elif data.startswith("sampler:"):
            sampler = data.split(":", 1)[1]
            self.get_user_settings(user_id)['sampler'] = sampler
            await query.edit_message_text(
                f"✅ Sampler: {sampler}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ Назад", callback_data="settings")
                ]])
            )

        elif data.startswith("preset:"):
            preset = data.split(":")[1]
            settings = self.get_user_settings(user_id)

            if preset == "fast":
                settings.update({
                    'width': 512, 'height': 512,
                    'steps': 10, 'cfg': 5.0, 'upscale_factor': 1.0
                })
                preset_name = "⚡ Быстрая генерация"
            elif preset == "standard":
                settings.update({
                    'width': 720, 'height': 1080,
                    'steps': 20, 'cfg': 5.0, 'upscale_factor': 2.0
                })
                preset_name = "📊 Стандартное качество"
            elif preset == "high":
                settings.update({
                    'width': 1024, 'height': 1024,
                    'steps': 30, 'cfg': 7.0, 'upscale_factor': 2.0
                })
                preset_name = "⭐ Высокое качество"
            elif preset == "ultra":
                settings.update({
                    'width': 1080, 'height': 1920,
                    'steps': 50, 'cfg': 8.0, 'upscale_factor': 4.0
                })
                preset_name = "💎 Максимальное качество"

            await query.edit_message_text(
                f"✅ Применен пресет: {preset_name}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("ℹ️ Показать настройки", callback_data="status"),
                    InlineKeyboardButton("◀️ Назад", callback_data="settings")
                ]])
            )

        elif data == "setting_resolution":
            resolutions = self.workflow_manager.get_available_resolutions()
            keyboard = []
            for width, height, name in resolutions:
                keyboard.append([InlineKeyboardButton(
                    f"{name} ({width}x{height})",
                    callback_data=f"res:{width}:{height}"
                )])
            keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="settings")])

            await query.edit_message_text(
                "📐 <b>Выберите разрешение:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data == "setting_steps":
            keyboard = [
                [
                    InlineKeyboardButton("10", callback_data="steps:10"),
                    InlineKeyboardButton("20", callback_data="steps:20"),
                    InlineKeyboardButton("30", callback_data="steps:30")
                ],
                [
                    InlineKeyboardButton("40", callback_data="steps:40"),
                    InlineKeyboardButton("50", callback_data="steps:50")
                ],
                [InlineKeyboardButton("◀️ Назад", callback_data="settings")]
            ]
            await query.edit_message_text(
                "📊 <b>Количество шагов:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data == "setting_cfg":
            keyboard = [
                [
                    InlineKeyboardButton("3.0", callback_data="cfg:3.0"),
                    InlineKeyboardButton("5.0", callback_data="cfg:5.0"),
                    InlineKeyboardButton("7.0", callback_data="cfg:7.0")
                ],
                [
                    InlineKeyboardButton("8.0", callback_data="cfg:8.0"),
                    InlineKeyboardButton("10.0", callback_data="cfg:10.0")
                ],
                [InlineKeyboardButton("◀️ Назад", callback_data="settings")]
            ]
            await query.edit_message_text(
                "🎚️ <b>CFG Scale:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data == "setting_upscale":
            keyboard = [
                [
                    InlineKeyboardButton("1x", callback_data="upscale:1.0"),
                    InlineKeyboardButton("2x", callback_data="upscale:2.0")
                ],
                [
                    InlineKeyboardButton("3x", callback_data="upscale:3.0"),
                    InlineKeyboardButton("4x", callback_data="upscale:4.0")
                ],
                [InlineKeyboardButton("◀️ Назад", callback_data="settings")]
            ]
            await query.edit_message_text(
                "🔍 <b>Коэффициент апскейла:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data == "setting_sampler":
            samplers = self.workflow_manager.get_available_samplers()
            keyboard = []
            for i in range(0, len(samplers), 2):
                row = []
                for sampler in samplers[i:i+2]:
                    row.append(InlineKeyboardButton(
                        sampler, callback_data=f"sampler:{sampler}"
                    ))
                keyboard.append(row)
            keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="settings")])

            await query.edit_message_text(
                "🎨 <b>Выберите sampler:</b>",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

        elif data == "presets":
            keyboard = [
                [InlineKeyboardButton("⚡ Быстрая", callback_data="preset:fast")],
                [InlineKeyboardButton("📊 Стандарт", callback_data="preset:standard")],
                [InlineKeyboardButton("⭐ Высокое", callback_data="preset:high")],
                [InlineKeyboardButton("💎 Максимум", callback_data="preset:ultra")],
                [InlineKeyboardButton("◀️ Назад", callback_data="settings")]
            ]
            await query.edit_message_text(
                "📋 <b>Пресеты:</b>\n\n"
                "⚡ Быстрая: 10 шагов\n"
                "📊 Стандарт: 20 шагов\n"
                "⭐ Высокое: 30 шагов\n"
                "💎 Максимум: 50 шагов",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

    def run(self):
        """Запуск бота"""
        self.application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

        # Регистрируем обработчики
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("generate", self.generate_command))
        self.application.add_handler(CommandHandler("settings", self.settings_command))
        self.application.add_handler(CommandHandler("status", self.status_command))
        self.application.add_handler(CommandHandler("resolution", self.resolution_command))
        self.application.add_handler(CommandHandler("steps", self.steps_command))
        self.application.add_handler(CommandHandler("cfg", self.cfg_command))
        self.application.add_handler(CommandHandler("upscale", self.upscale_command))
        self.application.add_handler(CommandHandler("sampler", self.sampler_command))
        self.application.add_handler(CommandHandler("presets", self.presets_command))

        # Обработчик inline кнопок
        self.application.add_handler(CallbackQueryHandler(self.button_callback))

        # Запускаем бота
        logger.info("Запуск бота...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


def main():
    """Точка входа"""
    try:
        bot = AdvancedComfyUIBot()
        bot.run()
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)


if __name__ == "__main__":
    main()
