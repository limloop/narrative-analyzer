import os
import time
import json
from pathlib import Path
from openai import OpenAI
import re
import argparse
from typing import Dict, List, Any, Optional, Tuple

class UniversalContentAnalyzer:
    def __init__(self, config_path: Optional[str] = None):
        self.config = self.load_config(config_path)
        self.client = None
        self.stats = {
            'processed': 0,
            'skipped': 0,
            'errors': 0,
            'total_files': 0
        }
        
    def load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """Загрузка конфигурации с подробными комментариями"""
        default_config = {
            "project_name": "Анализ контента",  # Название проекта для логов
            "content_series_name": "Неизвестный проект",  # Название серии/проекта
            
            # Настройки путей
            "input_dir": "clean",  # Папка с исходными текстовыми файлами
            "output_dir": "data",  # Папка для сохранения результатов анализа
            "file_extension": ".txt",  # Расширение файлов для обработки
            
            # Настройки модели
            "model_settings": {
                "name": "z-ai/glm-4.5-air:free",  # Название модели AI
                "temperature": 0.5,  # Креативность ответов (0.0-1.0)
                "max_tokens": 4096,  # Максимальное количество токенов в ответе
                "top_p": 0.9  # Параметр diversity sampling
            },
            
            # Настройки API
            "api_settings": {
                "base_url": "https://openrouter.ai/api/v1",  # URL API
                "max_retries": 5,  # Максимальное количество попыток запроса
                "delay_between_requests": 3,  # Задержка между запросами (сек)
                "request_timeout": 30,  # Таймаут запроса (сек)
                "max_errors_before_stop": 3  # Максимум ошибок перед остановкой
            },
            
            # Паттерны для имен файлов
            "file_naming_patterns": {
                "episode_number_regex": "#(\\d+\\.?\\d*)",  # Регулярка для номера
                "episode_title_regex": "#\\d+\\.?\\d*\\s*(.*)",  # Регулярка для названия
                "clean_patterns": [".*"]  # Паттерны для очистки имен файлов
            },
            
            # Настройки контекста
            "context_settings": {
                "full_context_episodes": 3,  # Сколько последних эпизодов показывать полностью
                "max_context_length": 35000,  # Максимальная длина контекста
                "enable_context_summary": True,  # Включить суммирование контекста
                "min_content_length": 100  # Минимальная длина контента для обработки
            },
            
            # Настройки промптов
            "analysis_prompt": {
                "system_message": "Ты эксперт по анализу контента. Анализируй материалы глубоко. Отвечай строго в JSON.",
                "user_prompt_template": "{context}\n\nПроанализируй: {full_text}\n\nФормат JSON:\n{\n  \"episode_number\": {episode_number},\n  \"episode_title\": \"{episode_title}\",\n  \"main_plot_advancements\": [\"развитие сюжета 1\", \"развитие сюжета 2\"],\n  \"key_discoveries\": [\"важное открытие 1\", \"важное открытие 2\"],\n  \"character_development\": \"как изменился подход/навыки {main_character}\",\n  \"emotional_highlights\": [\"запоминающийся момент 1\", \"момент 2\"],\n  \"unanswered_questions\": [\"новые загадки 1\", \"вопросы 2\"],\n  \"connection_to_previous\": \"связи с прошлыми {content_units}\",\n  \"speculations\": [\"возможные развития 1\", \"теории 2\"]\n}"
            },
            
            # Настройки контента
            "content_settings": {
                "content_type": "материале",  # Тип контента (сериале, подкасте, игре)
                "content_unit": "эпизод",  # Единица контента (серия, выпуск, глава)
                "content_units": "эпизодов",  # Множественное число
                "main_character": "автор",  # Главный персонаж/автор
                "audience": "читателя",  # Аудитория (зрителя, читателя, слушателя)
                "tone": "стиль"  # Тон контента (humor, серьезный, и т.д.)
            },
            
            # Настройки вывода
            "output_settings": {
                "pretty_print_json": True,  # Красивое форматирование JSON
                "ensure_ascii": False,  # Сохранять Unicode символы
                "backup_existing": True  # Создавать бэкапы существующих файлов
            }
        }
        
        if config_path and Path(config_path).exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                return self._deep_update(default_config, user_config)
            except Exception as e:
                print(f"⚠️ Ошибка загрузки конфига: {e}, используем значения по умолчанию")
                return default_config
        return default_config
    
    def _deep_update(self, base: Dict, update: Dict) -> Dict:
        """Рекурсивное обновление словаря"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_update(base[key], value)
            else:
                base[key] = value
        return base
    
    def setup_openai_client(self) -> OpenAI:
        """Настройка клиента OpenAI"""
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY не установлен")
        
        return OpenAI(
            base_url=self.config["api_settings"]["base_url"],
            api_key=api_key,
        )
    
    def extract_content_info(self, filename: str) -> Tuple[float, str]:
        """Извлекает информацию из имени файла"""
        name = Path(filename).stem
        
        # Очистка имени файла
        for pattern in self.config["file_naming_patterns"]["clean_patterns"]:
            name = re.sub(pattern, '', name)
        name = name.strip()

        # Извлечение номера
        number_match = re.search(
            self.config["file_naming_patterns"]["episode_number_regex"], 
            name
        )
        content_number = float(number_match.group(1)) if number_match else 0
        
        # Извлечение названия
        title_match = re.search(
            self.config["file_naming_patterns"]["episode_title_regex"], 
            name
        )
        title = title_match.group(1).strip() if title_match else "Без названия"
        
        return content_number, title
    
    def get_sorted_files(self) -> List[Path]:
        """Получаем отсортированный список файлов"""
        input_dir = Path(self.config["input_dir"])
        if not input_dir.exists():
            return []
        
        extension = self.config["file_extension"]
        files = list(input_dir.glob(f'*{extension}'))
        
        # Сортировка по номеру эпизода
        files.sort(key=lambda x: self.extract_content_info(x)[0])
        
        self.stats['total_files'] = len(files)
        
        content_unit = self.config["content_settings"]["content_unit"]
        print(f"📋 Найдено {len(files)} {content_unit}(ов) для обработки:")
        
        for i, file in enumerate(files, 1):
            num, title = self.extract_content_info(file)
            print(f"   {i:2d}. #{num} - {title}")
        
        return files
    
    def load_existing_data(self) -> Dict[float, Dict]:
        """Загружаем существующие данные"""
        output_dir = Path(self.config["output_dir"])
        if not output_dir.exists():
            return {}
        
        existing_data = {}
        
        for json_file in output_dir.glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    content_unit = self.config["content_settings"]["content_unit"]
                    content_number = data.get(f"{content_unit}_number", 0)
                    existing_data[content_number] = data
            except Exception as e:
                print(f"⚠️ Ошибка загрузки {json_file}: {str(e)}")
        
        return existing_data
    
    def build_context(self, existing_data: Dict, current_index: int) -> str:
        """Строим контекст из предыдущих файлов"""
        if not existing_data or current_index == 0:
            content_unit = self.config["content_settings"]["content_unit"]
            return f"Контекст: первая {content_unit}. Предыдущих данных нет."
        
        content_unit = self.config["content_settings"]["content_unit"].upper()
        content_units = self.config["content_settings"]["content_units"].upper()
        
        context_parts = [f"ПОЛНАЯ ИСТОРИЯ ПРЕДЫДУЩИХ {content_units}:"]
        
        # Сортируем данные по номеру
        sorted_data = sorted(
            [(num, data) for num, data in existing_data.items()],
            key=lambda x: x[0]
        )
        
        # Разделение на полные и сокращенные контексты
        full_cutoff = max(0, len(sorted_data) - self.config["context_settings"]["full_context_episodes"])
        
        for i, (content_num, data) in enumerate(sorted_data):
            unit_title = data.get(f'{self.config["content_settings"]["content_unit"]}_title', '')
            context_parts.append(f"\n{content_unit} #{content_num}: {unit_title}")
            
            if i < full_cutoff and self.config["context_settings"]["enable_context_summary"]:
                # Сокращенная версия
                summary_fields = ['main_plot_advancements', 'character_development', 'speculations']
                for field in summary_fields:
                    if field in data and data[field]:
                        if isinstance(data[field], list):
                            context_parts.append(f"{field.upper()}: " + "; ".join(data[field][:3]))
                        else:
                            context_parts.append(f"{field.upper()}: " + data[field][:200] + "...")
            else:
                # Полная версия
                for key in ['main_plot_advancements', 'character_development', 'speculations', 
                           'key_discoveries', 'emotional_highlights', 'unanswered_questions']:
                    if key in data and data[key]:
                        if isinstance(data[key], list):
                            context_parts.append(f"{key.upper()}: " + "; ".join(data[key]))
                        else:
                            context_parts.append(f"{key.upper()}: " + data[key])
        
        context_parts.append(f"\nТЕКУЩАЯ {content_unit} ДЛЯ АНАЛИЗА:")
        context = "\n".join(context_parts)
        
        # Обрезка если слишком длинный
        max_len = self.config["context_settings"]["max_context_length"]
        if len(context) > max_len:
            truncated = context[-max_len:]
            first_content_start = truncated.find(f'\n{content_unit} #')
            context = "..." + truncated[first_content_start:] if first_content_start > 0 else "..." + truncated
        
        return context
    
    def render_prompt(self, template: str, variables: Dict) -> str:
        """Рендеринг промпта с переменными"""
        for key, value in variables.items():
            placeholder = "{" + key + "}"
            if isinstance(value, str):
                template = template.replace(placeholder, value)
            else:
                template = template.replace(placeholder, str(value))
        return template
    
    def call_ai_api(self, system_message: str, user_prompt: str) -> Dict:
        """Вызов API AI с обработкой ошибок"""
        api_settings = self.config["api_settings"]
        model_settings = self.config["model_settings"]
        
        for attempt in range(api_settings["max_retries"]):
            try:
                completion = self.client.chat.completions.create(
                    extra_headers={
                        "HTTP-Referer": "https://github.com",
                        "X-Title": self.config['project_name'],
                    },
                    model=model_settings["name"],
                    messages=[
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=model_settings["temperature"],
                    max_tokens=model_settings["max_tokens"],
                    top_p=model_settings.get("top_p", 1.0),
                    timeout=api_settings["request_timeout"]
                )
                
                response = completion.choices[0].message.content
                json_start = response.find('{')
                json_end = response.rfind('}') + 1
                
                if json_start == -1 or json_end == 0:
                    raise ValueError("JSON не найден в ответе")
                
                return json.loads(response[json_start:json_end])
                
            except Exception as e:
                print(f"⚠️ Попытка {attempt + 1} не удалась: {str(e)}")
                if attempt < api_settings["max_retries"] - 1:
                    wait_time = api_settings["delay_between_requests"] * (attempt + 1)
                    print(f"⏳ Ожидание {wait_time} секунд...")
                    time.sleep(wait_time)
        
        raise Exception(f"Не удалось обработать после {api_settings['max_retries']} попыток")
    
    def process_single_file(self, file: Path, existing_data: Dict, index: int) -> bool:
        """Обработка одного файла"""
        content_number, content_title = self.extract_content_info(file)
        output_file = self.get_output_path(content_number, content_title)
        
        if content_number in existing_data:
            print(f"⏭️ Пропускаем: #{content_number} - {content_title}")
            self.stats['skipped'] += 1
            return False
        
        try:
            print(f"\n🔍 Обработка {index + 1}/{self.stats['total_files']}: #{content_number} - {content_title}")
            
            content = self.read_file_content(file)
            if not content:
                return False
            
            context = self.build_context(existing_data, index)
            
            print("🤖 Запрос к AI...")
            result = self.analyze_content(content, context, content_number, content_title)
            
            self.save_result(result, output_file)
            existing_data[content_number] = result
            self.stats['processed'] += 1
            
            print(f"✅ Сохранен: #{content_number} - {content_title}")
            return True
            
        except Exception as e:
            self.stats['errors'] += 1
            print(f"❌ Ошибка обработки #{content_number}: {str(e)}")
            return False
    
    def read_file_content(self, file: Path) -> str:
        """Чтение содержимого файла с проверкой"""
        with open(file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        min_length = self.config["context_settings"]["min_content_length"]
        if len(content) < min_length:
            print(f"⚠️ Файл слишком короткий ({len(content)} < {min_length}), пропускаем")
            return ""
        return content
    
    def get_output_path(self, content_number: float, content_title: str) -> Path:
        """Генерация пути для выходного файла"""
        output_dir = Path(self.config["output_dir"])
        output_dir.mkdir(exist_ok=True)
        
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', content_title)
        filename = f"{self.config['content_series_name']} #{content_number} {safe_title}.json"
        
        return output_dir / filename
    
    def analyze_content(self, content: str, context: str, 
                       content_number: float, content_title: str) -> Dict:
        """Анализ контента с помощью AI"""
        prompt_vars = {
            'context': context,
            'full_text': content,
            'content_series_name': self.config['content_series_name'],
            'content_type': self.config['content_settings']['content_type'],
            'content_unit': self.config['content_settings']['content_unit'],
            'content_units': self.config['content_settings']['content_units'],
            'main_character': self.config['content_settings']['main_character'],
            'audience': self.config['content_settings']['audience'],
            'tone': self.config['content_settings']['tone'],
            'episode_number': content_number,
            'episode_title': content_title.replace('"', '\\"')
        }
        
        system_message = self.render_prompt(
            self.config['analysis_prompt']['system_message'],
            prompt_vars
        )
        
        user_prompt = self.render_prompt(
            self.config['analysis_prompt']['user_prompt_template'],
            prompt_vars
        )
        
        return self.call_ai_api(system_message, user_prompt)
    
    def save_result(self, result: Dict, output_file: Path):
        """Сохранение результата с опцией бэкапа"""
        output_settings = self.config["output_settings"]
        
        if output_settings["backup_existing"] and output_file.exists():
            backup_file = output_file.with_suffix('.json.bak')
            output_file.rename(backup_file)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(
                result, 
                f, 
                ensure_ascii=output_settings["ensure_ascii"],
                indent=2 if output_settings["pretty_print_json"] else None
            )
    
    def generate_config_template(self) -> str:
        """Генерация шаблона конфигурационного файла"""
        template_path = "config_template.json"
        with open(template_path, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
        
        print(f"📝 Шаблон конфига создан: {template_path}")
        print("ℹ️ Отредактируйте config_template.json и переименуйте в config.json")
        return template_path
    
    def process_files(self):
        """Основная функция обработки"""
        print(f"🚀 Запуск анализатора: {self.config['project_name']}")
        print("=" * 60)
        
        files = self.get_sorted_files()
        if not files:
            print(f"❌ Файлы не найдены в {self.config['input_dir']}")
            return
        
        existing_data = self.load_existing_data()
        print(f"📊 Загружено {len(existing_data)} существующих анализов")
        
        try:
            self.client = self.setup_openai_client()
        except ValueError as e:
            print(f"❌ {str(e)}")
            return
        
        max_errors = self.config["api_settings"]["max_errors_before_stop"]
        delay = self.config["api_settings"]["delay_between_requests"]
        
        for i, file in enumerate(files):
            if self.stats['errors'] >= max_errors:
                print("🛑 Слишком много ошибок, останавливаемся")
                break
            
            success = self.process_single_file(file, existing_data, i)
            
            if success and i < len(files) - 1:
                print(f"⏳ Ожидание {delay} сек...")
                time.sleep(delay)
        
        # Вывод статистики
        content_unit = self.config["content_settings"]["content_unit"]
        print(f"\n🎉 Завершено! Обработано {content_unit}(ов):")
        print(f"   ✅ Успешно: {self.stats['processed']}")
        print(f"   ⏭️ Пропущено: {self.stats['skipped']}")
        print(f"   ❌ Ошибки: {self.stats['errors']}")
        print(f"   📊 Всего: {self.stats['total_files']}")

def main():
    parser = argparse.ArgumentParser(description='Универсальный анализатор последовательного контента')
    parser.add_argument('--config', '-c', default='config.json', 
                       help='Путь к конфигурационному файлу (по умолчанию: config.json)')
    parser.add_argument('--generate-config', '-g', action='store_true', 
                       help='Сгенерировать шаблон конфига и выйти')
    
    args = parser.parse_args()
    
    if args.generate_config:
        analyzer = UniversalContentAnalyzer()
        analyzer.generate_config_template()
        return
    
    analyzer = UniversalContentAnalyzer(args.config)
    analyzer.process_files()

if __name__ == "__main__":
    main()