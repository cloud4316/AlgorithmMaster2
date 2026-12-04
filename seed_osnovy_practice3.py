# -*- coding: utf-8 -*-
"""Add practice to списки/кортежи lessons."""
import os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django; django.setup()
from works.models import TheoryLesson

PRACTICE = {}

# ────────────────────────────────────────────
# [36] Списки: создание, индексация, методы
# ────────────────────────────────────────────
PRACTICE[36] = """
<h2>Практические задания</h2>

<h3>Задание 1: Манипуляции со списком</h3>
<pre><code>lst = list(range(1, 11))  # [1, 2, ..., 10]

# Срезы:
print(lst[2:7])      # [3, 4, 5, 6, 7]
print(lst[::-1])     # реверс
print(lst[::2])      # нечётные индексы → [1, 3, 5, 7, 9]

# Изменение через срез:
lst[1:4] = [20, 30, 40]
print(lst)  # [1, 20, 30, 40, 5, 6, 7, 8, 9, 10]

# Удаление среза:
del lst[1:4]
print(lst)  # [1, 5, 6, 7, 8, 9, 10]</code></pre>

<h3>Задание 2: Копирование — мелкая и глубокая</h3>
<pre><code>import copy

original = [[1, 2], [3, 4], [5, 6]]

shallow = original.copy()       # или original[:]
deep = copy.deepcopy(original)

original[0].append(99)  # изменяем вложенный список

print(original)  # [[1, 2, 99], [3, 4], [5, 6]]
print(shallow)   # [[1, 2, 99], [3, 4], [5, 6]] — тоже изменился!
print(deep)      # [[1, 2], [3, 4], [5, 6]]     — не тронут</code></pre>
<div class="warning">⚠️ list.copy() делает мелкую копию — вложенные объекты всё равно shared. Используйте copy.deepcopy() для вложенных структур.</div>

<h3>Задание 3: Часто используемые паттерны</h3>
<pre><code>scores = [85, 92, 78, 95, 88, 73, 91, 84]

# Фильтрация:
passed = [s for s in scores if s >= 80]
print(f"Сдали: {len(passed)} из {len(scores)}")

# Нормализация (0-1):
mn, mx = min(scores), max(scores)
normalized = [(s - mn) / (mx - mn) for s in scores]
print([f"{n:.2f}" for n in normalized])

# Индекс максимума:
best_idx = scores.index(max(scores))
print(f"Лучший результат: {scores[best_idx]} (позиция {best_idx})")</code></pre>

<h3>Задание 4: Плоский список из вложенного</h3>
<pre><code>nested = [[1, 2, 3], [4, 5], [6, 7, 8, 9]]

# List comprehension:
flat = [x for row in nested for x in row]
print(flat)

# Для произвольной глубины — рекурсия:
def flatten(lst):
    result = []
    for item in lst:
        if isinstance(item, list):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result

deep = [1, [2, [3, [4]], 5], 6]
print(flatten(deep))  # [1, 2, 3, 4, 5, 6]</code></pre>
"""

# ────────────────────────────────────────────
# [37] Кортежи, множества и их применение
# ────────────────────────────────────────────
PRACTICE[37] = """
<h2>Практические задания</h2>

<h3>Задание 1: Кортежи — неизменяемые последовательности</h3>
<pre><code># Создание:
point = (3, 4)
rgb = (255, 128, 0)
single = (42,)    # одиночный — нужна запятая!
empty = ()

# Распаковка:
x, y = point
r, g, b = rgb
print(f"Точка: x={x}, y={y}")

# Кортеж как ключ словаря (список нельзя!):
grid = {(0,0): "старт", (3,4): "финиш"}
print(grid[(3,4)])

# Расстояние между точками:
import math
p1, p2 = (0, 0), (3, 4)
dist = math.hypot(p2[0]-p1[0], p2[1]-p1[1])
print(f"Расстояние: {dist}")</code></pre>

<h3>Задание 2: Множества — уникальные элементы</h3>
<pre><code>a = {1, 2, 3, 4, 5}
b = {3, 4, 5, 6, 7}

print(f"Объединение:    {a | b}")
print(f"Пересечение:    {a & b}")
print(f"Разность a-b:   {a - b}")
print(f"Симм. разность: {a ^ b}")

# Практическое применение:
words1 = set("программирование на питоне".split())
words2 = set("программирование на языке".split())
common = words1 & words2
only_1 = words1 - words2
print(f"Общие слова: {common}")
print(f"Только в 1-й: {only_1}")</code></pre>

<h3>Задание 3: Удаление дублей с множеством</h3>
<pre><code>data = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5]

# Быстро, но порядок не сохраняется:
unique = list(set(data))
print(sorted(unique))

# С сохранением порядка:
seen = set()
unique_ordered = [x for x in data if not (x in seen or seen.add(x))]
print(unique_ordered)  # [3, 1, 4, 5, 9, 2, 6]</code></pre>

<h3>Задание 4: namedtuple — именованные кортежи</h3>
<pre><code>from collections import namedtuple

Point = namedtuple("Point", ["x", "y"])
Color = namedtuple("Color", ["red", "green", "blue"])

p = Point(3, 4)
print(p.x, p.y)      # доступ по имени
print(p[0], p[1])    # доступ по индексу

# Работает как кортеж:
x, y = p
print(f"Расстояние от начала: {(x**2 + y**2)**0.5}")

palette = [Color(255, 0, 0), Color(0, 255, 0), Color(0, 0, 255)]
for c in palette:
    print(f"RGB({c.red}, {c.green}, {c.blue})")</code></pre>
"""

# ────────────────────────────────────────────
# Применение
# ────────────────────────────────────────────
updated = 0
for lesson_id, practice_html in PRACTICE.items():
    try:
        lesson = TheoryLesson.objects.get(id=lesson_id)
        if 'Практические задания' in lesson.content:
            print(f"[{lesson_id}] ПРОПУСК: {lesson.title[:50]}")
            continue
        lesson.content += practice_html
        lesson.save()
        updated += 1
        print(f"[{lesson_id}] ОБНОВЛЁН: {lesson.title[:55]}")
    except TheoryLesson.DoesNotExist:
        print(f"[{lesson_id}] НЕ НАЙДЕН")

print(f"\nИтого обновлено: {updated} уроков")
