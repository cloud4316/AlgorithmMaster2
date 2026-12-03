"""
Вставляет ПР №4 «Реализация работы со строками» и сдвигает старые ПР №4–15 → №5–16.
Запуск: python manage.py renumber_works_insert_pr4
"""
from django.core.management.base import BaseCommand
from works.models import PracticalWork

RENAMES = [
    ("ПР №15. Работа с файлами. Журнал оценок",     "ПР №16. Работа с файлами. Журнал оценок",     16),
    ("ПР №14. Двумерный массив. Матрица",             "ПР №15. Двумерный массив. Матрица",            15),
    ("ПР №13. Рекурсия. Факториал и степень",         "ПР №14. Рекурсия. Факториал и степень",        14),
    ("ПР №12. Рекурсия. Числа Фибоначчи",             "ПР №13. Рекурсия. Числа Фибоначчи",            13),
    ("ПР №11. Бинарный поиск",                        "ПР №12. Бинарный поиск",                       12),
    ("ПР №10. Линейный поиск",                        "ПР №11. Линейный поиск",                       11),
    ("ПР №9. Сортировка выбором",                     "ПР №10. Сортировка выбором",                   10),
    ("ПР №8. Пузырьковая сортировка",                 "ПР №9. Пузырьковая сортировка",                 9),
    ("ПР №7. Функции. Калькулятор",                   "ПР №8. Функции. Калькулятор",                   8),
    ("ПР №6. Строки. Анализ текста",                  "ПР №7. Строки. Анализ текста",                  7),
    ("ПР №5. Массивы. Статистика оценок",             "ПР №6. Массивы. Статистика оценок",             6),
    ("ПР №4. Цикл с параметром. Таблица умножения",   "ПР №5. Цикл с параметром. Таблица умножения",   5),
]

NEW_PR4 = {
    "title": "ПР №4. Реализация работы со строками",
    "topic": "other",
    "difficulty": "easy",
    "language": "python",
    "order": 4,
    "max_score": 10,
    "description": """<h3>Условие задачи</h3>
<p>Напишите программу, которая выполняет набор операций над строками. Программа считывает строку <code>s</code>, символ <code>ch</code> и два числа <code>start</code>, <code>end</code>.</p>
<p>Программа должна вывести:</p>
<ol>
  <li>Длину строки</li>
  <li>Строку в верхнем и нижнем регистре</li>
  <li>Количество вхождений символа <code>ch</code> в строку</li>
  <li>Строку с заменой всех вхождений <code>ch</code> на <code>*</code></li>
  <li>Подстроку с индексами от <code>start</code> до <code>end</code> (включительно)</li>
  <li>Является ли строка палиндромом (<code>Да</code> / <code>Нет</code>)</li>
</ol>

<h3>Формат ввода</h3>
<pre>Строка: &lt;строка&gt;
Символ: &lt;символ&gt;
Начало: &lt;число&gt;
Конец: &lt;число&gt;</pre>

<h3>Формат вывода</h3>
<pre>Длина: 10
Верхний: ПРИВЕТ МИР
Нижний: привет мир
Вхождений 'и': 2
Замена: Пр*вет м*р
Подстрока [2:5]: ивет
Палиндром: Нет</pre>

<h3>Подсказки</h3>
<ul>
  <li><code>len(s)</code> — длина строки</li>
  <li><code>s.upper()</code>, <code>s.lower()</code> — регистр</li>
  <li><code>s.count(ch)</code> — количество вхождений</li>
  <li><code>s.replace(ch, '*')</code> — замена</li>
  <li><code>s[start:end+1]</code> — срез</li>
  <li><code>s == s[::-1]</code> — проверка палиндрома</li>
</ul>""",
    "input_example": "Привет мир\nи\n2\n5",
    "output_example": "Длина: 10\nВерхний: ПРИВЕТ МИР\nНижний: привет мир\nВхождений 'и': 2\nЗамена: Пр*вет м*р\nПодстрока [2:5]: ивет\nПалиндром: Нет",
    "theory_text": "Строка (str) — неизменяемая последовательность символов. Методы: len(), upper(), lower(), count(), replace(), split(). Срез s[start:end] извлекает подстроку. Палиндром — строка, которая читается одинаково слева направо и справа налево: s == s[::-1].",
}


class Command(BaseCommand):
    help = 'Вставляет ПР №4 (строки) и сдвигает ПР №4–15 → №5–16'

    def handle(self, *args, **options):
        renamed = 0
        for old_title, new_title, new_order in RENAMES:
            updated = PracticalWork.objects.filter(title=old_title).update(
                title=new_title, order=new_order
            )
            if updated:
                self.stdout.write(f'  {old_title} -> {new_title}')
                renamed += updated
            else:
                self.stdout.write(self.style.WARNING(f'  Не найдено: {old_title}'))

        work, created = PracticalWork.objects.update_or_create(
            title=NEW_PR4['title'],
            defaults=NEW_PR4,
        )
        status = 'Создано' if created else 'Уже существует'

        self.stdout.write(self.style.SUCCESS(
            f'Переименовано: {renamed}. {status}: {NEW_PR4["title"]}'
        ))
