import os
import re
from pathlib import Path

def clean_vtt_text(content):
    """Очищает VTT контент от разметки и временных меток"""
    # Удаляем заголовок WEBVTT и метаданные
    content = re.sub(r'^WEBVTT\s*\n', '', content, flags=re.MULTILINE)
    content = re.sub(r'^Kind:\s*captions\s*\n', '', content, flags=re.MULTILINE | re.IGNORECASE)
    content = re.sub(r'^Language:\s*[a-z]+\s*\n', '', content, flags=re.MULTILINE | re.IGNORECASE)
    
    # Удаляем временные метки (разные форматы)
    content = re.sub(r'\d{2}:\d{2}:\d{2}\.\d{3} --> \d{2}:\d{2}:\d{2}\.\d{3}\n', '', content)
    content = re.sub(r'\d{2}:\d{2}\.\d{3} --> \d{2}:\d{2}\.\d{3}\n', '', content)
    
    # Удаляем HTML теги
    content = re.sub(r'<[^>]+>', '', content)
    
    # Удаляем спецсимволы
    content = re.sub(r'&nbsp;', ' ', content)
    content = re.sub(r'&amp;', '&', content)
    content = re.sub(r'&lt;', '<', content)
    content = re.sub(r'&gt;', '>', content)
    
    # Удаляем звуковые описания в квадратных скобках
    content = re.sub(r'\[[^\]]*\]', '', content)  # удаляет [музыка], [аплодисменты] и т.д.
    
    # Разбиваем на строки и очищаем
    lines = content.split('\n')
    clean_lines = []
    
    for line in lines:
        line = line.strip()
        # Пропускаем пустые строки, цифры (номера), временные метки и служебные строки
        if (line and 
            not line.isdigit() and 
            not '-->' in line and
            not line.startswith('Kind:') and
            not line.startswith('Language:') and
            not re.match(r'^[a-zA-Z]+:', line)):  # пропускаем другие метаданные
            clean_lines.append(line)
    
    return clean_lines

def remove_duplicate_lines(lines):
    """Удаляет последовательные дубликаты строк"""
    if not lines:
        return []
    
    result = []
    previous_line = None
    
    for line in lines:
        # Удаляем лишние пробелы перед сравнением
        clean_line = ' '.join(line.split())
        if clean_line != previous_line:
            result.append(clean_line)
            previous_line = clean_line
    
    return result

def process_vtt_files():
    """Основная функция обработки файлов"""
    # Создаем папку clean если её нет
    clean_dir = Path("clean")
    clean_dir.mkdir(exist_ok=True)
    
    # Ищем все VTT файлы в текущей папке
    vtt_files = list(Path('.').glob('*.vtt'))
    
    if not vtt_files:
        print("❌ VTT файлы не найдены в текущей папке")
        return
    
    print(f"📁 Найдено {len(vtt_files)} VTT файлов для обработки")
    
    processed_count = 0
    
    for vtt_file in vtt_files:
        try:
            # Читаем исходный файл
            with open(vtt_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Очищаем текст
            cleaned_lines = clean_vtt_text(content)
            
            # Удаляем дубликаты
            final_lines = remove_duplicate_lines(cleaned_lines)
            
            if not final_lines:
                print(f"⚠️  Файл {vtt_file.name} после очистки пуст")
                continue
            
            # Формируем имя выходного файла
            output_file = clean_dir / f"{vtt_file.stem}_clean.txt"
            
            # Сохраняем результат
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(final_lines))
            
            print(f"✅ Обработан: {vtt_file.name} -> {output_file.name}")
            print(f"   Строк: {len(cleaned_lines)} → {len(final_lines)} (после удаления дубликатов)")
            processed_count += 1
            
        except UnicodeDecodeError:
            # Пробуем другие кодировки если UTF-8 не работает
            try:
                with open(vtt_file, 'r', encoding='cp1251') as f:
                    content = f.read()
                # Повторяем обработку...
            except:
                print(f"❌ Ошибка кодировки в файле: {vtt_file.name}")
        except Exception as e:
            print(f"❌ Ошибка при обработке {vtt_file.name}: {str(e)}")
    
    print(f"\n🎉 Обработка завершена! Обработано файлов: {processed_count}/{len(vtt_files)}")
    print(f"📂 Результаты сохранены в папке: {clean_dir.absolute()}")

if __name__ == "__main__":
    print("🚀 Запуск очистки VTT файлов...")
    print("=" * 50)
    process_vtt_files()