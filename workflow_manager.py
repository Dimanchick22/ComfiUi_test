import json
import random
import copy
from typing import Dict, Any, List, Optional
from pathlib import Path


class AdvancedWorkflowManager:
    """Менеджер для работы с продвинутым workflow ComfyUI"""

    # ID важных узлов в workflow
    NODE_WILDCARD_ENCODE = "152"  # Positive prompt
    NODE_NEGATIVE_PROMPT = "122"  # Negative prompt
    NODE_SEED_GENERATOR = "279"   # Seed
    NODE_ASPECT_RATIO = "196"     # Resolution
    NODE_UPSCALE_FACTOR = "288"   # Upscale factor
    NODE_CHECKPOINT = "270"       # Model checkpoint
    NODE_KSAMPLER = "146"         # KSampler settings
    NODE_UPSCALE = "35"           # Ultimate SD Upscale
    NODE_SAVE_IMAGE = "290"       # Save final image

    def __init__(self, workflow_path: str = "workflows/advanced_workflow.json"):
        """
        Инициализация менеджера workflow

        Args:
            workflow_path: Путь к файлу workflow
        """
        self.workflow_path = Path(workflow_path)
        self.workflow = self._load_workflow()

    def _load_workflow(self) -> Dict[str, Any]:
        """Загрузка workflow из файла"""
        with open(self.workflow_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _find_node_by_id(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Поиск узла по ID"""
        for node in self.workflow.get('nodes', []):
            if str(node.get('id')) == node_id:
                return node
        return None

    def get_workflow(self) -> Dict[str, Any]:
        """
        Получение готового workflow

        Returns:
            Словарь с workflow
        """
        # Конвертируем в формат prompt для ComfyUI API
        prompt = {}
        for node in self.workflow.get('nodes', []):
            node_id = str(node['id'])
            prompt[node_id] = {
                'inputs': node.get('inputs', {}),
                'class_type': node['type']
            }

            # Копируем widget values как inputs
            if 'widgets_values' in node and node['widgets_values']:
                # Для каждого узла нужно правильно маппить widget values
                prompt[node_id]['inputs'].update(
                    self._map_widget_values(node)
                )

        return prompt

    def _map_widget_values(self, node: Dict[str, Any]) -> Dict[str, Any]:
        """Маппинг widget values в inputs для конкретного узла"""
        node_type = node['type']
        widgets = node.get('widgets_values', [])
        inputs = {}

        # Маппинг для разных типов узлов
        if node_type == "ImpactWildcardEncode":
            if len(widgets) > 0:
                inputs['wildcard_text'] = widgets[0]
            if len(widgets) > 1:
                inputs['populated_text'] = widgets[1]

        elif node_type == "CLIPTextEncode":
            if len(widgets) > 0:
                inputs['text'] = widgets[0]

        elif node_type == "CheckpointLoaderSimple":
            if len(widgets) > 0:
                inputs['ckpt_name'] = widgets[0]

        elif node_type == "Seed (rgthree)":
            if len(widgets) > 0:
                inputs['seed'] = widgets[0]

        elif node_type == "CR Aspect Ratio":
            if len(widgets) >= 2:
                inputs['width'] = widgets[0]
                inputs['height'] = widgets[1]
            if len(widgets) >= 3:
                inputs['aspect_ratio'] = widgets[2]
            if len(widgets) >= 7:
                inputs['batch_size'] = widgets[6]

        elif node_type == "ImpactFloat":
            if len(widgets) > 0:
                inputs['value'] = widgets[0]

        elif node_type == "KSampler":
            if len(widgets) >= 7:
                inputs['seed'] = widgets[0]
                inputs['control_after_generate'] = widgets[1]
                inputs['steps'] = widgets[2]
                inputs['cfg'] = widgets[3]
                inputs['sampler_name'] = widgets[4]
                inputs['scheduler'] = widgets[5]
                inputs['denoise'] = widgets[6]

        elif node_type == "UltimateSDUpscale":
            if len(widgets) >= 20:
                inputs['seed'] = widgets[1]
                inputs['steps'] = widgets[3]
                inputs['cfg'] = widgets[4]
                inputs['sampler_name'] = widgets[5]
                inputs['scheduler'] = widgets[6]
                inputs['denoise'] = widgets[7]
                inputs['mode_type'] = widgets[8]

        elif node_type == "SaveImage":
            if len(widgets) > 0:
                inputs['filename_prefix'] = widgets[0]

        return inputs

    def set_positive_prompt(self, prompt: str):
        """
        Установка позитивного промпта

        Args:
            prompt: Текст промпта
        """
        node = self._find_node_by_id(self.NODE_WILDCARD_ENCODE)
        if node and 'widgets_values' in node:
            node['widgets_values'][0] = prompt
            node['widgets_values'][1] = prompt

    def set_negative_prompt(self, prompt: str):
        """
        Установка негативного промпта

        Args:
            prompt: Текст негативного промпта
        """
        node = self._find_node_by_id(self.NODE_NEGATIVE_PROMPT)
        if node and 'widgets_values' in node:
            node['widgets_values'][0] = prompt

    def set_seed(self, seed: int = -1):
        """
        Установка seed для генерации

        Args:
            seed: Seed (-1 для случайного)
        """
        node = self._find_node_by_id(self.NODE_SEED_GENERATOR)
        if node and 'widgets_values' in node:
            node['widgets_values'][0] = seed

    def set_random_seed(self):
        """Установка случайного seed"""
        self.set_seed(random.randint(0, 2**32 - 1))

    def set_resolution(self, width: int, height: int):
        """
        Установка разрешения изображения

        Args:
            width: Ширина
            height: Высота
        """
        node = self._find_node_by_id(self.NODE_ASPECT_RATIO)
        if node and 'widgets_values' in node:
            node['widgets_values'][0] = width
            node['widgets_values'][1] = height

    def set_upscale_factor(self, factor: float):
        """
        Установка коэффициента апскейла

        Args:
            factor: Коэффициент (например, 2.0 для удвоения разрешения)
        """
        node = self._find_node_by_id(self.NODE_UPSCALE_FACTOR)
        if node and 'widgets_values' in node:
            node['widgets_values'][0] = factor

    def set_checkpoint(self, checkpoint_name: str):
        """
        Установка модели checkpoint

        Args:
            checkpoint_name: Имя файла checkpoint
        """
        node = self._find_node_by_id(self.NODE_CHECKPOINT)
        if node and 'widgets_values' in node:
            node['widgets_values'][0] = checkpoint_name

    def set_steps(self, steps: int):
        """
        Установка количества шагов sampling

        Args:
            steps: Количество шагов (обычно 20-50)
        """
        node = self._find_node_by_id(self.NODE_KSAMPLER)
        if node and 'widgets_values' in node:
            node['widgets_values'][2] = steps

    def set_cfg_scale(self, cfg: float):
        """
        Установка CFG scale

        Args:
            cfg: CFG scale (обычно 5-8)
        """
        node = self._find_node_by_id(self.NODE_KSAMPLER)
        if node and 'widgets_values' in node:
            node['widgets_values'][3] = cfg

    def set_sampler(self, sampler_name: str):
        """
        Установка sampler

        Args:
            sampler_name: Имя sampler (euler, dpmpp_sde и т.д.)
        """
        node = self._find_node_by_id(self.NODE_KSAMPLER)
        if node and 'widgets_values' in node:
            node['widgets_values'][4] = sampler_name

    def set_denoise(self, denoise: float):
        """
        Установка уровня denoise для upscale

        Args:
            denoise: Уровень denoise (0.0-1.0)
        """
        node = self._find_node_by_id(self.NODE_UPSCALE)
        if node and 'widgets_values' in node:
            node['widgets_values'][7] = denoise

    def set_user_id(self, user_id: str):
        """
        Установка ID пользователя для сохранения изображения

        Args:
            user_id: ID пользователя
        """
        node = self._find_node_by_id(self.NODE_SAVE_IMAGE)
        if node and 'widgets_values' in node:
            node['widgets_values'][0] = f"Bot_AI/user_{user_id}_"

    def create_custom_workflow(
        self,
        prompt: str,
        negative_prompt: str = "lazyneg",
        width: int = 720,
        height: int = 1080,
        steps: int = 20,
        cfg: float = 5.0,
        upscale_factor: float = 2.0,
        seed: int = -1,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Создание кастомного workflow с заданными параметрами

        Args:
            prompt: Позитивный промпт
            negative_prompt: Негативный промпт
            width: Ширина изображения
            height: Высота изображения
            steps: Количество шагов
            cfg: CFG scale
            upscale_factor: Коэффициент апскейла
            seed: Seed (-1 для случайного)
            user_id: ID пользователя

        Returns:
            Готовый workflow
        """
        # Создаем копию базового workflow
        self.workflow = self._load_workflow()

        # Устанавливаем параметры
        self.set_positive_prompt(prompt)
        self.set_negative_prompt(negative_prompt)
        self.set_resolution(width, height)
        self.set_steps(steps)
        self.set_cfg_scale(cfg)
        self.set_upscale_factor(upscale_factor)

        if seed == -1:
            self.set_random_seed()
        else:
            self.set_seed(seed)

        if user_id:
            self.set_user_id(user_id)

        return self.get_workflow()

    def get_available_resolutions(self) -> List[tuple]:
        """Получение списка доступных разрешений"""
        return [
            (512, 512, "Square"),
            (512, 768, "Portrait"),
            (768, 512, "Landscape"),
            (720, 1080, "HD Portrait"),
            (1080, 720, "HD Landscape"),
            (1024, 1024, "Square HD"),
            (1280, 720, "720p"),
            (1920, 1080, "1080p"),
        ]

    def get_available_samplers(self) -> List[str]:
        """Получение списка доступных samplers"""
        return [
            "euler",
            "euler_ancestral",
            "heun",
            "dpm_2",
            "dpm_2_ancestral",
            "lms",
            "dpm_fast",
            "dpm_adaptive",
            "dpmpp_2s_ancestral",
            "dpmpp_sde",
            "dpmpp_2m",
            "ddim",
            "uni_pc",
        ]

    def save_workflow(self, filename: str):
        """
        Сохранение текущего workflow в файл

        Args:
            filename: Имя файла для сохранения
        """
        output_path = Path("workflows") / filename
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.workflow, f, indent=2, ensure_ascii=False)
