import json
import re
from pathlib import Path
from typing import List, Dict, Any

def extract_episode_number(filename: str) -> float:
    """Извлекает номер серии из имени файла"""
    match = re.search(r'#(\d+\.?\d*)', filename)
    return float(match.group(1)) if match else 0.0

def get_sorted_analysis_files(data_dir: Path) -> List[Path]:
    """Получает отсортированный список JSON файлов"""
    json_files = list(data_dir.glob('*.json'))
    json_files.sort(key=lambda x: extract_episode_number(x.name))
    return json_files

def create_combined_prompt(analysis_files: List[Path]) -> str:
    """Создает объединенный промпт со всеми сериями"""
    prompt_parts = ["ПОЛНЫЙ АНАЛИЗ ВСЕХ СЕРИЙ 'ИГРА БОГА':", ""]
    
    for file_path in analysis_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        episode_num = data.get('episode_number', 0)
        episode_title = data.get('episode_title', 'Без названия')
        
        prompt_parts.append(f"=== СЕРИЯ #{episode_num}: {episode_title} ===")
        prompt_parts.append("")
        
        # Основные события сюжета
        prompt_parts.append("ОСНОВНЫЕ СОБЫТИЯ СЮЖЕТА:")
        for event in data.get('main_plot_advancements', []):
            prompt_parts.append(f"• {event}")
        prompt_parts.append("")
        
        # Ключевые открытия
        prompt_parts.append("КЛЮЧЕВЫЕ ОТКРЫТИЯ:")
        for discovery in data.get('key_discoveries', []):
            prompt_parts.append(f"• {discovery}")
        prompt_parts.append("")
        
        # Развитие персонажа
        prompt_parts.append("РАЗВИТИЕ ПЕРСОНАЖА:")
        prompt_parts.append(data.get('character_development', 'Нет данных'))
        prompt_parts.append("")
        
        # Эмоциональные моменты
        prompt_parts.append("ЭМОЦИОНАЛЬНЫЕ МОМЕНТЫ:")
        for highlight in data.get('emotional_highlights', []):
            prompt_parts.append(f"• {highlight}")
        prompt_parts.append("")
        
        # Неразгаданные загадки
        prompt_parts.append("НЕРАЗГАДАННЫЕ ЗАГАДКИ:")
        for question in data.get('unanswered_questions', []):
            prompt_parts.append(f"• {question}")
        prompt_parts.append("")
        
        # Связи с предыдущим
        prompt_parts.append("СВЯЗИ С ПРЕДЫДУЩИМ:")
        prompt_parts.append(data.get('connection_to_previous', 'Нет данных'))
        prompt_parts.append("")
        
        # Спекуляции и теории
        prompt_parts.append("ТЕОРИИ И СПЕКУЛЯЦИИ:")
        for speculation in data.get('speculations', []):
            prompt_parts.append(f"• {speculation}")
        prompt_parts.append("")
        
        prompt_parts.append("=" * 60)
        prompt_parts.append("")
    
    return "\n".join(prompt_parts)

def create_compact_prompt(analysis_files: List[Path]) -> str:
    """Создает компактный промпт только с ключевой информацией"""
    prompt_parts = ["КОМПАКТНЫЙ АНАЛИЗ ВСЕХ СЕРИЙ 'ИГРА БОГА':", ""]
    
    for file_path in analysis_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        episode_num = data.get('episode_number', 0)
        episode_title = data.get('episode_title', 'Без названия')
        
        prompt_parts.append(f"СЕРИЯ #{episode_num}: {episode_title}")
        prompt_parts.append("СОБЫТИЯ: " + "; ".join(data.get('main_plot_advancements', [])))
        prompt_parts.append("ОТКРЫТИЯ: " + "; ".join(data.get('key_discoveries', [])))
        prompt_parts.append("ЗАГАДКИ: " + "; ".join(data.get('unanswered_questions', [])))
        prompt_parts.append("")
    
    return "\n".join(prompt_parts)

def create_jsonl_file(analysis_files: List[Path], output_path: Path):
    """Создает JSONL файл со всеми данными"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for file_path in analysis_files:
            with open(file_path, 'r', encoding='utf-8') as src_file:
                data = json.load(src_file)
                # Добавляем имя исходного файла для отслеживания
                data['source_file'] = file_path.name
                f.write(json.dumps(data, ensure_ascii=False) + '\n')

def create_season_summary(analysis_files: List[Path], output_path: Path):
    """Создает сводку по всему сезону"""
    summary = {
        "total_episodes": len(analysis_files),
        "all_plot_advancements": [],
        "all_key_discoveries": [],
        "all_unanswered_questions": [],
        "all_speculations": [],
        "character_arc": []
    }
    
    for file_path in analysis_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            # Добавляем данные с указанием серии
            episode_info = f"Серия #{data.get('episode_number', 0)}"
            
            for event in data.get('main_plot_advancements', []):
                summary["all_plot_advancements"].append(f"{episode_info}: {event}")
            
            for discovery in data.get('key_discoveries', []):
                summary["all_key_discoveries"].append(f"{episode_info}: {discovery}")
            
            for question in data.get('unanswered_questions', []):
                summary["all_unanswered_questions"].append(f"{episode_info}: {question}")
            
            for speculation in data.get('speculations', []):
                summary["all_speculations"].append(f"{episode_info}: {speculation}")
            
            # Развитие персонажа по сериям
            if data.get('character_development'):
                summary["character_arc"].append(f"{episode_info}: {data['character_development']}")
    
    # Сохраняем сводку
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

def main():
    data_dir = Path("data")
    output_dir = Path("combined_results")
    output_dir.mkdir(exist_ok=True)
    
    # Получаем отсортированные файлы
    analysis_files = get_sorted_analysis_files(data_dir)
    
    if not analysis_files:
        print("❌ В папке data нет JSON файлов")
        return
    
    print(f"📁 Найдено {len(analysis_files)} файлов для обработки")
    
    # Создаем объединенный промпт
    combined_prompt = create_combined_prompt(analysis_files)
    prompt_output = output_dir / "full_prompt.txt"
    
    with open(prompt_output, 'w', encoding='utf-8') as f:
        f.write(combined_prompt)
    
    print(f"✅ Промпт сохранен: {prompt_output}")
    print(f"   Длина: {len(combined_prompt)} символов")
    
    # Создаем сжатый промпт
    compact_prompt = create_compact_prompt(analysis_files)
    compact_output = output_dir / "compact_season_prompt.txt"
    
    with open(compact_output, 'w', encoding='utf-8') as f:
        f.write(compact_prompt)
    
    print(f"✅ Компактный промпт сохранен: {compact_output}")

    # Создаем JSONL файл
    jsonl_output = output_dir / "all_episodes.jsonl"
    create_jsonl_file(analysis_files, jsonl_output)
    
    print(f"✅ JSONL файл сохранен: {jsonl_output}")
    print(f"   Записей: {len(analysis_files)}")
    
    # Создаем сводку сезона
    summary_output = output_dir / "season_summary.json"
    create_season_summary(analysis_files, summary_output)
    
    print(f"✅ Сводка сезона сохранена: {summary_output}")
    
    # Дополнительная статистика
    total_episodes = len(analysis_files)
    total_events = 0
    total_discoveries = 0
    total_questions = 0
    total_speculations = 0
    
    for file_path in analysis_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            total_events += len(data.get('main_plot_advancements', []))
            total_discoveries += len(data.get('key_discoveries', []))
            total_questions += len(data.get('unanswered_questions', []))
            total_speculations += len(data.get('speculations', []))
    
    print(f"📊 Статистика:")
    print(f"   Всего событий сюжета: {total_events}")
    print(f"   Всего открытий: {total_discoveries}")
    print(f"   Всего загадок: {total_questions}")
    print(f"   Всего теорий: {total_speculations}")
    print(f"   Среднее событий на серию: {total_events/total_episodes:.1f}")
    print(f"   Среднее открытий на серию: {total_discoveries/total_episodes:.1f}")
    print(f"   Среднее загадок на серию: {total_questions/total_episodes:.1f}")

if __name__ == "__main__":
    print("🚀 Сборка полного анализа сезона...")
    print("=" * 50)
    main()