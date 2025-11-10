import json
import uuid
import asyncio
import aiohttp
import websockets
from io import BytesIO
from PIL import Image
from typing import Dict, Any, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class ComfyUIClient:
    """Клиент для работы с ComfyUI API"""

    def __init__(self, server_address: str):
        """
        Инициализация клиента

        Args:
            server_address: Адрес сервера ComfyUI (например, "127.0.0.1:8188")
        """
        self.server_address = server_address
        self.client_id = str(uuid.uuid4())
        self.http_url = f"http://{server_address}"
        self.ws_url = f"ws://{server_address}/ws?clientId={self.client_id}"

    async def upload_image(self, image_data: bytes, filename: str = "input.png") -> str:
        """
        Загрузка изображения на сервер ComfyUI

        Args:
            image_data: Данные изображения в байтах
            filename: Имя файла

        Returns:
            Имя загруженного файла на сервере
        """
        try:
            # Создаем FormData для загрузки
            data = aiohttp.FormData()
            data.add_field('image', image_data, filename=filename, content_type='image/png')
            data.add_field('overwrite', 'true')

            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.http_url}/upload/image", data=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        uploaded_name = result.get('name', filename)
                        logger.info(f"Изображение загружено: {uploaded_name}")
                        return uploaded_name
                    else:
                        error_text = await response.text()
                        raise Exception(f"Ошибка загрузки изображения: {response.status} - {error_text}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке изображения: {e}")
            raise

    async def queue_prompt(self, prompt: Dict[str, Any]) -> str:
        """
        Отправка workflow в очередь выполнения

        Args:
            prompt: Workflow в формате JSON

        Returns:
            ID задачи в очереди
        """
        try:
            payload = {
                "prompt": prompt,
                "client_id": self.client_id
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.http_url}/prompt", json=payload) as response:
                    if response.status == 200:
                        result = await response.json()
                        prompt_id = result.get('prompt_id')
                        logger.info(f"Workflow добавлен в очередь: {prompt_id}")
                        return prompt_id
                    else:
                        error_text = await response.text()
                        raise Exception(f"Ошибка отправки workflow: {response.status} - {error_text}")
        except Exception as e:
            logger.error(f"Ошибка при отправке workflow в очередь: {e}")
            raise

    async def get_image(self, filename: str, subfolder: str = "", folder_type: str = "output") -> bytes:
        """
        Получение изображения с сервера

        Args:
            filename: Имя файла
            subfolder: Подпапка
            folder_type: Тип папки (output/input/temp)

        Returns:
            Данные изображения в байтах
        """
        try:
            params = {
                "filename": filename,
                "subfolder": subfolder,
                "type": folder_type
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.http_url}/view", params=params) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        logger.info(f"Изображение получено: {filename}")
                        return image_data
                    else:
                        error_text = await response.text()
                        raise Exception(f"Ошибка получения изображения: {response.status} - {error_text}")
        except Exception as e:
            logger.error(f"Ошибка при получении изображения: {e}")
            raise

    async def get_history(self, prompt_id: str) -> Dict[str, Any]:
        """
        Получение истории выполнения задачи

        Args:
            prompt_id: ID задачи

        Returns:
            История выполнения
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.http_url}/history/{prompt_id}") as response:
                    if response.status == 200:
                        history = await response.json()
                        return history
                    else:
                        return {}
        except Exception as e:
            logger.error(f"Ошибка при получении истории: {e}")
            return {}

    async def track_progress(
        self,
        prompt_id: str,
        on_progress: Optional[Callable[[int, int], None]] = None,
        on_complete: Optional[Callable[[Dict[str, Any]], None]] = None
    ):
        """
        Отслеживание прогресса выполнения workflow через WebSocket

        Args:
            prompt_id: ID задачи
            on_progress: Callback функция для обновления прогресса (current, total)
            on_complete: Callback функция при завершении
        """
        try:
            async with websockets.connect(self.ws_url) as websocket:
                logger.info(f"WebSocket подключен для отслеживания задачи {prompt_id}")

                while True:
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=300.0)
                        msg_data = json.loads(message)

                        msg_type = msg_data.get('type')

                        # Обработка прогресса выполнения
                        if msg_type == 'progress' and on_progress:
                            data = msg_data.get('data', {})
                            current = data.get('value', 0)
                            total = data.get('max', 100)
                            on_progress(current, total)

                        # Обработка завершения
                        elif msg_type == 'executing':
                            data = msg_data.get('data', {})
                            if data.get('node') is None and data.get('prompt_id') == prompt_id:
                                # Получаем результаты
                                history = await self.get_history(prompt_id)
                                if on_complete and prompt_id in history:
                                    on_complete(history[prompt_id])
                                break

                    except asyncio.TimeoutError:
                        logger.error("Timeout при ожидании ответа от WebSocket")
                        break

        except Exception as e:
            logger.error(f"Ошибка в WebSocket соединении: {e}")
            raise

    async def execute_workflow(
        self,
        workflow: Dict[str, Any],
        on_progress: Optional[Callable[[int, int], None]] = None
    ) -> Dict[str, Any]:
        """
        Выполнение workflow и получение результатов

        Args:
            workflow: Workflow в формате JSON
            on_progress: Callback функция для обновления прогресса

        Returns:
            Результаты выполнения с путями к выходным файлам
        """
        # Отправляем workflow в очередь
        prompt_id = await self.queue_prompt(workflow)

        # Создаем Future для результата
        result_future = asyncio.Future()

        def on_complete(history_data):
            result_future.set_result(history_data)

        # Отслеживаем прогресс
        await self.track_progress(prompt_id, on_progress, on_complete)

        # Получаем результат
        result = await result_future

        return result

    async def get_output_images(self, history_data: Dict[str, Any]) -> list[bytes]:
        """
        Извлечение выходных изображений из результатов выполнения

        Args:
            history_data: Данные истории выполнения

        Returns:
            Список изображений в байтах
        """
        images = []

        try:
            outputs = history_data.get('outputs', {})

            for node_id, node_output in outputs.items():
                if 'images' in node_output:
                    for image_info in node_output['images']:
                        filename = image_info.get('filename')
                        subfolder = image_info.get('subfolder', '')
                        folder_type = image_info.get('type', 'output')

                        if filename:
                            image_data = await self.get_image(filename, subfolder, folder_type)
                            images.append(image_data)

            logger.info(f"Получено {len(images)} выходных изображений")

        except Exception as e:
            logger.error(f"Ошибка при извлечении выходных изображений: {e}")

        return images
