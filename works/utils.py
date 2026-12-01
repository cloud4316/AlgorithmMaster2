"""
Утилиты для работы с файлами и кодировками
"""
import os
try:
    import chardet
    HAS_CHARDET = True
except ImportError:
    HAS_CHARDET = False
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage


def fix_file_encoding(file_path: str) -> str:
    """Читает файл, определяя кодировку. UTF-8 — приоритет."""
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()

        # UTF-8 — всегда первый приоритет (современные редакторы)
        try:
            return raw_data.decode('utf-8')
        except UnicodeDecodeError:
            pass

        # cp1251 — Windows-кодировка для русского
        try:
            content = raw_data.decode('cp1251')
            if is_valid_text(content):
                return content
        except (UnicodeDecodeError, UnicodeError):
            pass

        # chardet как последний вариант
        if HAS_CHARDET:
            detected = chardet.detect(raw_data)
            enc = detected.get('encoding') or 'utf-8'
            try:
                content = raw_data.decode(enc)
                if has_corrupted_text(content):
                    content = fix_corrupted_text(content)
                return content
            except (UnicodeDecodeError, UnicodeError):
                pass

        return raw_data.decode('utf-8', errors='replace')

    except Exception:
        try:
            with open(file_path, 'rb') as f:
                return f.read().decode('utf-8', errors='replace')
        except Exception:
            return ''


def is_valid_text(text: str) -> bool:
    """Проверяет, что текст не содержит кракозябр"""
    # Проверяем на наличие русских букв в правильной кодировке
    russian_chars = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
    russian_chars += russian_chars.upper()
    
    # Если есть русские символы, проверяем, что они читаемые
    if any(char in text.lower() for char in russian_chars):
        # Проверяем, что нет кракозябр типа "Р'РІРµРґРёС‚Рµ"
        if 'Р' in text and 'РІ' in text:
            return False
    
    return True


def has_corrupted_text(text: str) -> bool:
    """Проверяет, есть ли в тексте кракозябры"""
    corrupted_patterns = [
        'Р' + 'РІ',  # Типичный паттерн кракозябр
        'РІРµРґРёС‚Рµ',  # "введите" в кракозябрах
        'РґР»СЏ',  # "для" в кракозябрах
        'СЃС‚СЂРѕРєРё',  # "строки" в кракозябрах
        'Р±РµРіСѓС‰РµР№',  # "бегущей" в кракозябрах
        'С‚РµРєСЃС‚',  # "текст" в кракозябрах
        'Р' + 'РІРµРґРёС‚Рµ',  # "введите" в кракозябрах
    ]
    
    return any(pattern in text for pattern in corrupted_patterns)


def fix_corrupted_text(text: str) -> str:
    """Пытается исправить кракозябры в тексте"""
    # Расширенный словарь для замены кракозябр на правильный текст
    replacements = {
        # Основные слова
        'Р' + 'РІРµРґРёС‚Рµ': 'введите',
        'РґР»СЏ': 'для',
        'СЃС‚СЂРѕРєРё': 'строки',
        'Р±РµРіСѓС‰РµР№': 'бегущей',
        'С‚РµРєСЃС‚': 'текст',
        'РІРІРµРґРёС‚Рµ': 'введите',
        'РІРІРµРґРёС‚Рµ': 'введите',
        
        # Дополнительные паттерны
        'Р' + 'РІРµРґРёС‚Рµ С‚РµРєСЃС‚ РґР»СЏ Р±РµРіСѓС‰РµР№ СЃС‚СЂРѕРєРё': 'введите текст для бегущей строки',
        'Р' + 'РІРµРґРёС‚Рµ': 'введите',
        'С‚РµРєСЃС‚': 'текст',
        'РґР»СЏ': 'для',
        'Р±РµРіСѓС‰РµР№': 'бегущей',
        'СЃС‚СЂРѕРєРё': 'строки',
        
        # Буквы по отдельности
        'Р' + 'РІ': 'в',
        'Рµ': 'е',
        'Рґ': 'д',
        'Рё': 'и',
        'С‚': 'т',
        'Рµ': 'е',
        'СЃ': 'с',
        'СЂ': 'р',
        'Рѕ': 'о',
        'Рє': 'к',
        'Рё': 'и',
        'Р±': 'б',
        'Рі': 'г',
        'Сѓ': 'у',
        'С‰': 'щ',
        'Рµ': 'е',
        'Р№': 'й',
    }
    
    # Применяем замены
    for corrupted, correct in replacements.items():
        text = text.replace(corrupted, correct)
    
    return text


def save_file_with_correct_encoding(file_path: str, content: str) -> str:
    """
    Сохраняет файл с правильной кодировкой UTF-8
    """
    try:
        # Создаем новый файл с правильной кодировкой
        new_file_path = file_path + '.utf8'
        
        with open(new_file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # Заменяем старый файл новым
        if os.path.exists(file_path):
            os.remove(file_path)
        os.rename(new_file_path, file_path)
        
        return file_path
        
    except Exception as e:
        print(f"Ошибка сохранения файла с правильной кодировкой: {e}")
        return file_path