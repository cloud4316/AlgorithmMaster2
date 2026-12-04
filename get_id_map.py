# -*- coding: utf-8 -*-
import os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django; django.setup()
from works.models import TheoryLesson
import re

# Для patch1/patch2: вычислим IDs по заголовкам в контенте
headers_to_check = [
    ('Блок-схема: если / иначе если / иначе',  'diag_if_elif_else'),
    ('Блок-схема цикла while',                  'diag_while'),
    ('Блок-схема цикла for',                    'diag_for'),
    ('Как работает вызов функции',              'diag_function'),
    ('Индексы и срезы списка',                  'diag_list_index'),
    ('Поток выполнения try / except / finally', 'diag_try_except'),
    ('Дерево рекурсивных вызовов',              'diag_recursion'),
    ('Класс — шаблон, объект — экземпляр',      'diag_class_object'),
    ('Пузырьковая сортировка: шаги',            'diag_bubble_sort'),
    ('Сортировка слиянием: дерево разбиений',   'diag_merge_sort'),
    ('Вложенные условия: дерево решений',       'diag_nested_if'),
    ('Вложенные циклы: визуализация',           'diag_nested_loops'),
    ('Три числовых типа Python',                'diag_numbers'),
    ('Индексы и методы строки',                 'diag_string_ops'),
    ('Как работает range()',                    'diag_range'),
    ('Двумерный массив: индексы',               'diag_matrix'),
    ('Словарь: ключ → хеш → значение',         'diag_dict'),
    ('Операции над множествами',                'diag_set'),
    ('Иерархия классов и полиморфизм',          'diag_inheritance'),
    ('List comprehension vs цикл',              'diag_comprehension'),
    ('Как работает декоратор',                  'diag_decorator'),
    ('Протокол итератора',                      'diag_iterator'),
    ('Event Loop и корутины',                   'diag_asyncio'),
]

print('# patch1/patch2 ID mapping:')
for header_text, fn_name in headers_to_check:
    ids = []
    for lesson in TheoryLesson.objects.all():
        if f'<h3>{header_text}</h3>' in lesson.content:
            ids.append(lesson.id)
    if ids:
        print(f"    {ids}: '{fn_name}',")
