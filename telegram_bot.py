import asyncio
import logging
import json
from io import BytesIO
from telegram import Update, InputFile
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from comfyui_client import ComfyUIClient
import config

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class TelegramComfyUIBot:
    """Telegram бот для интеграции с ComfyUI"""

    def __init__(self):
        self.comfy_client = ComfyUIClient(f"{config.COMFYUI_HOST}:{config.COMFYUI_PORT}")
        self.application = None

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        welcome_message = (
            "Привет! Я бот для работы с ComfyUI.\n\n"
            "Доступные команды:\n"
            "/start - Показать это сообщение\n"
            "/generate <prompt> - Генерация изображения по текстовому описанию\n"
            "/help - Помощь\n\n"
            "Вы также можете отправить мне изображение для обработки."
        )
        await update.message.reply_text(welcome_message)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_message = (
            "Как использовать бота:\n\n"
            "1. Для генерации изображения используйте:\n"
            "   /generate описание изображения\n\n"
            "2. Отправьте изображение для обработки\n\n"
            "Примеры:\n"
            "/generate beautiful landscape with mountains\n"
            "/generate anime girl portrait\n\n"
            "Для работы необходим запущенный сервер ComfyUI."
        )
        await update.message.reply_text(help_message)

    async def generate_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /generate"""
        if not context.args:
            await update.message.reply_text(
                "Пожалуйста, укажите описание для генерации.\n"
                "Пример: /generate beautiful sunset"
            )
            return

        prompt_text = " ".join(context.args)
        await self.process_text_to_image(update, prompt_text)

    async def process_text_to_image(self, update: Update, prompt_text: str):
        """Обработка текстового запроса для генерации изображения"""
        status_message = await update.message.reply_text("Начинаю генерацию...")

        try:
            # Создаем простой workflow для генерации изображения
            workflow = self.create_text_to_image_workflow(prompt_text)

            # Callback для обновления прогресса
            last_progress = [0]

            async def on_progress(current, total):
                progress_percent = int((current / total) * 100) if total > 0 else 0
                # Обновляем только каждые 10%
                if progress_percent - last_progress[0] >= 10:
                    last_progress[0] = progress_percent
                    try:
                        await status_message.edit_text(
                            f"Генерация: {progress_percent}%"
                        )
                    except Exception:
                        pass

            # Выполняем workflow
            await status_message.edit_text("Отправка запроса в ComfyUI...")
            result = await self.comfy_client.execute_workflow(workflow, on_progress)

            # Получаем выходные изображения
            await status_message.edit_text("Получение результатов...")
            images = await self.comfy_client.get_output_images(result)

            if images:
                await status_message.edit_text("Отправка изображений...")

                # Отправляем все полученные изображения
                for idx, image_data in enumerate(images):
                    await update.message.reply_photo(
                        photo=BytesIO(image_data),
                        caption=f"Результат: {prompt_text}" if idx == 0 else None
                    )

                await status_message.delete()
            else:
                await status_message.edit_text(
                    "Не удалось получить изображения. Проверьте workflow."
                )

        except Exception as e:
            logger.error(f"Ошибка при генерации: {e}", exc_info=True)
            await status_message.edit_text(
                f"Произошла ошибка: {str(e)}\n"
                "Убедитесь, что ComfyUI запущен и доступен."
            )

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик получения изображения"""
        status_message = await update.message.reply_text("Обрабатываю изображение...")

        try:
            # Получаем файл изображения
            photo = update.message.photo[-1]  # Берем самое большое изображение
            photo_file = await photo.get_file()

            # Скачиваем изображение
            image_bytes = BytesIO()
            await photo_file.download_to_memory(image_bytes)
            image_data = image_bytes.getvalue()

            # Загружаем изображение на сервер ComfyUI
            await status_message.edit_text("Загрузка изображения на сервер...")
            uploaded_filename = await self.comfy_client.upload_image(image_data, "input.png")

            # Создаем workflow для обработки изображения
            # Здесь можно использовать различные workflow в зависимости от задачи
            workflow = self.create_image_processing_workflow(uploaded_filename)

            # Callback для обновления прогресса
            last_progress = [0]

            async def on_progress(current, total):
                progress_percent = int((current / total) * 100) if total > 0 else 0
                if progress_percent - last_progress[0] >= 10:
                    last_progress[0] = progress_percent
                    try:
                        await status_message.edit_text(
                            f"Обработка: {progress_percent}%"
                        )
                    except Exception:
                        pass

            # Выполняем workflow
            await status_message.edit_text("Обработка изображения...")
            result = await self.comfy_client.execute_workflow(workflow, on_progress)

            # Получаем выходные изображения
            await status_message.edit_text("Получение результатов...")
            images = await self.comfy_client.get_output_images(result)

            if images:
                await status_message.edit_text("Отправка результатов...")

                for image_data in images:
                    await update.message.reply_photo(photo=BytesIO(image_data))

                await status_message.delete()
            else:
                await status_message.edit_text(
                    "Не удалось получить результаты обработки."
                )

        except Exception as e:
            logger.error(f"Ошибка при обработке изображения: {e}", exc_info=True)
            await status_message.edit_text(
                f"Произошла ошибка: {str(e)}\n"
                "Убедитесь, что ComfyUI запущен и доступен."
            )

    def create_text_to_image_workflow(self, prompt: str) -> dict:
        """
        Создание workflow для генерации изображения из текста

        Это базовый пример workflow. Вы можете настроить его под свои нужды
        или загрузить workflow из файла.
        """
        workflow = {
            "3": {
                "inputs": {
                    "seed": 42,
                    "steps": 20,
                    "cfg": 7.0,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1.0,
                    "model": ["4", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["5", 0]
                },
                "class_type": "KSampler"
            },
            "4": {
                "inputs": {
                    "ckpt_name": "sd_xl_base_1.0.safetensors"
                },
                "class_type": "CheckpointLoaderSimple"
            },
            "5": {
                "inputs": {
                    "width": 512,
                    "height": 512,
                    "batch_size": 1
                },
                "class_type": "EmptyLatentImage"
            },
            "6": {
                "inputs": {
                    "text": prompt,
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "7": {
                "inputs": {
                    "text": "bad quality, blurry, low resolution",
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "8": {
                "inputs": {
                    "samples": ["3", 0],
                    "vae": ["4", 2]
                },
                "class_type": "VAEDecode"
            },
            "9": {
                "inputs": {
                    "filename_prefix": "ComfyUI",
                    "images": ["8", 0]
                },
                "class_type": "SaveImage"
            }
        }
        return workflow

    def create_image_processing_workflow(self, input_image: str) -> dict:
        """
        Создание workflow для обработки загруженного изображения

        Это пример workflow для img2img. Настройте под свои нужды.
        """
        workflow = {
            "1": {
                "inputs": {
                    "image": input_image,
                    "upload": "image"
                },
                "class_type": "LoadImage"
            },
            "3": {
                "inputs": {
                    "seed": 42,
                    "steps": 20,
                    "cfg": 7.0,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 0.75,
                    "model": ["4", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["10", 0]
                },
                "class_type": "KSampler"
            },
            "4": {
                "inputs": {
                    "ckpt_name": "sd_xl_base_1.0.safetensors"
                },
                "class_type": "CheckpointLoaderSimple"
            },
            "6": {
                "inputs": {
                    "text": "enhanced, high quality, detailed",
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "7": {
                "inputs": {
                    "text": "bad quality, blurry, low resolution",
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "8": {
                "inputs": {
                    "samples": ["3", 0],
                    "vae": ["4", 2]
                },
                "class_type": "VAEDecode"
            },
            "9": {
                "inputs": {
                    "filename_prefix": "ComfyUI",
                    "images": ["8", 0]
                },
                "class_type": "SaveImage"
            },
            "10": {
                "inputs": {
                    "pixels": ["1", 0],
                    "vae": ["4", 2]
                },
                "class_type": "VAEEncode"
            }
        }
        return workflow

    def run(self):
        """Запуск бота"""
        # Создаем приложение
        self.application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

        # Регистрируем обработчики команд
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("generate", self.generate_command))

        # Регистрируем обработчик фото
        self.application.add_handler(MessageHandler(filters.PHOTO, self.handle_photo))

        # Запускаем бота
        logger.info("Запуск бота...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


def main():
    """Точка входа"""
    try:
        bot = TelegramComfyUIBot()
        bot.run()
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)


if __name__ == "__main__":
    main()
