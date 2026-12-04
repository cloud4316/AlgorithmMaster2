# -*- coding: utf-8 -*-
"""Add practice exercises to 'Основы Python' lessons that lack them."""
import os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django; django.setup()
from works.models import TheoryLesson

PRACTICE = {}

# ────────────────────────────────────────────
# [46] Ввод данных: input() и преобразование типов
# ────────────────────────────────────────────
PRACTICE[46] = """
<h2>Практические задания</h2>

<h3>Задание 1: Привет, пользователь!</h3>
<p>Напишите программу, которая спрашивает имя и возраст, затем выводит через сколько лет пользователю исполнится 100.</p>
<pre><code>name = input("Ваше имя: ")
age = int(input("Ваш возраст: "))
years_left = 100 - age
print(f"Привет, {name}! До 100 лет осталось {years_left} лет.")</code></pre>
<div class="tip">💡 Без int() сложение age + 1 даст "211" вместо 22 — input всегда возвращает строку.</div>

<h3>Задание 2: Простой калькулятор</h3>
<p>Читаем два числа и выводим результаты всех 4 операций. Обратите внимание на целочисленное деление <code>//</code> и остаток <code>%</code>.</p>
<pre><code>a = float(input("Первое число: "))
b = float(input("Второе число: "))

print(f"{a} + {b} = {a + b}")
print(f"{a} - {b} = {a - b}")
print(f"{a} * {b} = {a * b}")
if b != 0:
    print(f"{a} / {b} = {a / b:.4f}")
    print(f"{a} // {b} = {a // b}")
    print(f"{a} % {b} = {a % b}")
else:
    print("Деление на ноль невозможно!")</code></pre>

<h3>Задание 3: Площадь круга</h3>
<p>Попросите пользователя ввести радиус и выведите площадь и длину окружности с точностью 2 знака.</p>
<pre><code>import math

r = float(input("Радиус круга: "))
area = math.pi * r ** 2
perimeter = 2 * math.pi * r

print(f"Площадь: {area:.2f}")
print(f"Длина окружности: {perimeter:.2f}")</code></pre>

<h3>Задание 4: Перевод температуры</h3>
<p>Цельсий в Фаренгейт: F = C × 9/5 + 32. Считайте любую температуру и конвертируйте в обоих направлениях.</p>
<pre><code>celsius = float(input("Температура в °C: "))
fahrenheit = celsius * 9 / 5 + 32
kelvin = celsius + 273.15

print(f"{celsius}°C = {fahrenheit:.1f}°F = {kelvin:.2f} K")</code></pre>

<h3>Задание 5: Разбор строки с split()</h3>
<p>Пользователь вводит три числа через пробел — разберите их и посчитайте среднее.</p>
<pre><code>line = input("Введите три числа через пробел: ")
nums = [float(x) for x in line.split()]
avg = sum(nums) / len(nums)
print(f"Среднее: {avg:.2f}")</code></pre>
"""

# ────────────────────────────────────────────
# [47] Синтаксические и логические ошибки. Чтение traceback
# ────────────────────────────────────────────
PRACTICE[47] = """
<h2>Практические задания</h2>

<h3>Задание 1: Найдите и исправьте ошибки</h3>
<p>Код ниже содержит три ошибки. Найдите их, запустите и исправьте по traceback.</p>
<pre><code># Код с ошибками — исправьте:
def calculate_bmi(weight, height)
    bmi = weight / height ** 2
    if bmi &lt; 18.5
        print("Недостаточный вес")
    elif bmi &lt; 25.0:
        print("Норма")
    else:
        print("Избыточный вес")

calculate_bmi(70, 1.75)</code></pre>
<div class="info">ℹ️ Читайте traceback снизу вверх: последняя строка — тип ошибки, строки выше — путь вызова.</div>

<h3>Задание 2: Намеренно вызовите TypeError</h3>
<p>Напишите код, который вызывает <code>TypeError</code>, прочитайте traceback и объясните каждую строку.</p>
<pre><code># Запустите этот код и объясните traceback:
age = input("Возраст: ")
print("Через год вам будет", age + 1)  # TypeError!

# Исправление:
age = int(input("Возраст: "))
print("Через год вам будет", age + 1)</code></pre>

<h3>Задание 3: Поймайте исключение</h3>
<p>Напишите безопасную функцию ввода числа, которая повторяет запрос при неверном вводе.</p>
<pre><code>def safe_int_input(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Ошибка: введите целое число!")

age = safe_int_input("Ваш возраст: ")
print(f"Через 5 лет вам будет {age + 5}")</code></pre>

<h3>Задание 4: Логические ошибки (не вызывают исключений!)</h3>
<p>Найдите логическую ошибку — код работает, но выдаёт неверный результат.</p>
<pre><code># Что не так?
def average(a, b, c):
    return a + b + c / 3  # Неверно!

# Правильно:
def average_correct(a, b, c):
    return (a + b + c) / 3

print(average(3, 4, 5))          # 8.666... — неверно!
print(average_correct(3, 4, 5))  # 4.0 — верно</code></pre>
<div class="warning">⚠️ Логические ошибки — самые опасные: Python не сообщает о них, программа «работает», но неверно.</div>
"""

# ────────────────────────────────────────────
# [3] Переменные и операторы присваивания
# ────────────────────────────────────────────
PRACTICE[3] = """
<h2>Практические задания</h2>

<h3>Задание 1: Данные о студенте</h3>
<p>Создайте переменные для хранения данных студента и выведите их в удобном формате.</p>
<pre><code>student_name = "Алексей Иванов"
student_age = 19
gpa = 4.5
is_excellent = gpa >= 4.5

print(f"Студент: {student_name}")
print(f"Возраст: {student_age}")
print(f"Средний балл: {gpa}")
print(f"Отличник: {is_excellent}")</code></pre>

<h3>Задание 2: Обмен переменных</h3>
<p>Python позволяет менять значения двух переменных без временной переменной.</p>
<pre><code>a = 10
b = 25
print(f"До: a={a}, b={b}")

# Pythonic swap — в одну строку:
a, b = b, a
print(f"После: a={a}, b={b}")

# Параллельное присваивание:
x, y, z = 1, 2, 3
print(x, y, z)  # 1 2 3</code></pre>

<h3>Задание 3: Составные операторы</h3>
<p>Используйте <code>+=</code>, <code>-=</code>, <code>*=</code>, <code>//=</code> для обновления переменной.</p>
<pre><code>score = 100

score += 15   # добавить 15
score -= 10   # вычесть 10
score *= 2    # умножить на 2
score //= 3   # целочисленное деление на 3

print(f"Итоговый счёт: {score}")  # (100+15-10)*2//3 = 70</code></pre>

<h3>Задание 4: Множественное присваивание</h3>
<p>Распакуйте кортеж и используйте <code>_</code> для игнорирования значений.</p>
<pre><code># Распаковка
first, *rest = [10, 20, 30, 40, 50]
print(first)   # 10
print(rest)    # [20, 30, 40, 50]

# Первый и последний
head, *middle, tail = range(1, 6)
print(head, tail)  # 1 5

# Игнорируем ненужные значения
_, month, day = (2024, 6, 15)
print(f"Дата: {day}.{month}")</code></pre>
"""

# ────────────────────────────────────────────
# [4] Числа: int, float и арифметика
# ────────────────────────────────────────────
PRACTICE[4] = """
<h2>Практические задания</h2>

<h3>Задание 1: Арифметика и приоритет операций</h3>
<p>Предскажите результат каждого выражения, затем проверьте в Python.</p>
<pre><code>print(10 / 3)       # ?  (float)
print(10 // 3)      # ?  (int, округление вниз)
print(10 % 3)       # ?  (остаток)
print(2 ** 10)      # ?  (степень)
print(-7 // 2)      # ?  (осторожно — всегда округление вниз!)
print(-7 % 2)       # ?  (всегда неотрицательный!)</code></pre>
<div class="tip">💡 В Python <code>//</code> всегда округляет К МИНУС БЕСКОНЕЧНОСТИ: -7 // 2 = -4, не -3.</div>

<h3>Задание 2: Накопление погрешности float</h3>
<p>Изучите проблему точности вещественных чисел.</p>
<pre><code>print(0.1 + 0.2)          # 0.30000000000000004 !
print(0.1 + 0.2 == 0.3)   # False !

# Правильное сравнение float:
import math
print(math.isclose(0.1 + 0.2, 0.3))  # True

# Или используйте round():
print(round(0.1 + 0.2, 1) == 0.3)    # True

# Для денег — decimal:
from decimal import Decimal
print(Decimal("0.1") + Decimal("0.2"))  # 0.3</code></pre>

<h3>Задание 3: Квадратное уравнение</h3>
<p>Найдите корни уравнения ax² + bx + c = 0 с обработкой всех случаев.</p>
<pre><code>import math

a, b, c = 1, -5, 6   # x² - 5x + 6 = 0 → корни 2 и 3
discriminant = b**2 - 4*a*c

if discriminant > 0:
    x1 = (-b + math.sqrt(discriminant)) / (2*a)
    x2 = (-b - math.sqrt(discriminant)) / (2*a)
    print(f"Два корня: x1={x1}, x2={x2}")
elif discriminant == 0:
    x = -b / (2*a)
    print(f"Один корень: x={x}")
else:
    print("Корней нет (D < 0)")</code></pre>

<h3>Задание 4: Число Фибоначчи и большие числа</h3>
<p>Python поддерживает числа произвольной точности — int без ограничений.</p>
<pre><code># int в Python — BigInteger, никакого overflow!
print(2 ** 100)       # точное значение!
print(10 ** 50 + 1)   # работает корректно

# Факториал через встроенную функцию:
import math
print(math.factorial(100))  # 100! — огромное число

# Для сравнения — sys.maxsize:
import sys
print(sys.maxsize)    # максимум C long, но int Python больше не ограничен</code></pre>
"""

# ────────────────────────────────────────────
# [5] Строки и функция input()
# ────────────────────────────────────────────
PRACTICE[5] = """
<h2>Практические задания</h2>

<h3>Задание 1: Форматирование строк</h3>
<p>Три способа форматирования — выберите лучший для каждой ситуации.</p>
<pre><code>name = "Мария"
score = 95.5
rank = 1

# f-string (Python 3.6+) — предпочтительно:
print(f"Студент {name!r} набрал {score:.1f} баллов, место #{rank}")

# format() — универсально:
print("{} набрал {:.1f} баллов".format(name, score))

# % — устаревший стиль:
print("%s набрал %.1f баллов" % (name, score))

# Выравнивание:
for item, price in [("Кофе", 150), ("Чай", 90), ("Сок", 120)]:
    print(f"{item:<10} {price:>6} руб.")</code></pre>

<h3>Задание 2: Методы строк — анализ текста</h3>
<pre><code>text = "  Hello, Python World!  "

print(text.strip())           # убрать пробелы
print(text.lower())           # в нижний регистр
print(text.upper())           # в верхний регистр
print(text.replace(",", ""))  # заменить символ
print(text.split())           # разбить по пробелам

words = text.strip().split()
print(f"Слов: {len(words)}")
print(f"Заглавных букв: {sum(c.isupper() for c in text)}")
print(f"Начинается с Hello: {text.strip().startswith('Hello')}")</code></pre>

<h3>Задание 3: Срезы строк</h3>
<pre><code>s = "Python 3.12"

print(s[0])       # 'P'
print(s[-1])      # '2'
print(s[:6])      # 'Python'
print(s[7:])      # '3.12'
print(s[::2])     # 'Pto .2' (каждый второй)
print(s[::-1])    # '21.3 nohtyP' (реверс)

# Проверка палиндрома:
def is_palindrome(word):
    w = word.lower().replace(" ", "")
    return w == w[::-1]

print(is_palindrome("ротор"))  # True
print(is_palindrome("Python")) # False</code></pre>

<h3>Задание 4: Работа с пользовательским вводом</h3>
<p>Обработайте ввод: удалите лишние пробелы, приведите к единому регистру, проверьте корректность.</p>
<pre><code>def get_clean_name():
    raw = input("Введите имя и фамилию: ")
    parts = raw.strip().split()
    if len(parts) != 2:
        return None
    return " ".join(p.capitalize() for p in parts)

name = get_clean_name()
if name:
    print(f"Добрый день, {name}!")
else:
    print("Введите ровно два слова: имя и фамилию")</code></pre>

<h3>Задание 5: Шифр Цезаря</h3>
<pre><code>def caesar_latin(text, shift):
    result = []
    for ch in text:
        if ch.isalpha():
            base = ord('A') if ch.isupper() else ord('a')
            result.append(chr((ord(ch) - base + shift) % 26 + base))
        else:
            result.append(ch)
    return ''.join(result)

msg = "Hello, World!"
enc = caesar_latin(msg, 3)
dec = caesar_latin(enc, -3)
print(f"Исходное:  {msg}")
print(f"Зашифрован: {enc}")
print(f"Расшифрован: {dec}")</code></pre>
"""

# ────────────────────────────────────────────
# [6] Булевы значения и логические операторы
# ────────────────────────────────────────────
PRACTICE[6] = """
<h2>Практические задания</h2>

<h3>Задание 1: Таблица истинности</h3>
<p>Разберите, почему Python возвращает объект, а не True/False напрямую.</p>
<pre><code># and возвращает первый «ложный» или последний операнд:
print(0 and 5)     # 0   (первый ложный)
print(3 and 5)     # 5   (последний, оба истинны)
print("" and "x")  # ""  (пустая строка — ложная)

# or возвращает первый «истинный» или последний операнд:
print(0 or 5)      # 5   (первый истинный)
print(0 or "")     # ""  (оба ложные — последний)
print(3 or 5)      # 3   (первый истинный)

# Практический паттерн — значение по умолчанию:
user_input = ""
name = user_input or "Гость"
print(f"Привет, {name}!")</code></pre>

<h3>Задание 2: Кино для взрослых</h3>
<p>Напишите проверку — может ли человек попасть на фильм 18+ (сам или с родителем).</p>
<pre><code>def can_watch_r18(age, with_parent=False):
    if age >= 18:
        return True
    if age >= 14 and with_parent:
        return True
    return False

# Тесты:
cases = [(16, False), (16, True), (18, False), (12, True)]
for age, parent in cases:
    result = can_watch_r18(age, parent)
    parent_str = " (с родителем)" if parent else ""
    print(f"Возраст {age}{parent_str}: {'Можно' if result else 'Нельзя'}")</code></pre>

<h3>Задание 3: Валидация пароля</h3>
<pre><code>def validate_password(pwd):
    checks = {
        "длина >= 8":    len(pwd) >= 8,
        "есть цифра":    any(c.isdigit() for c in pwd),
        "есть заглавная": any(c.isupper() for c in pwd),
        "есть строчная":  any(c.islower() for c in pwd),
        "есть спецсимвол": any(c in "!@#$%^&*" for c in pwd),
    }
    for rule, ok in checks.items():
        print(f"  {'✓' if ok else '✗'} {rule}")
    return all(checks.values())

print("Пароль 'Abc12!xy':", validate_password("Abc12!xy"))</code></pre>

<h3>Задание 4: De Morgan и упрощение</h3>
<pre><code># Законы де Моргана:
# not (A and B) == not A or not B
# not (A or B)  == not A and not B

a, b = True, False
print(not (a and b))        # True
print(not a or not b)       # True — то же самое

# Упрощение условий:
x = 5
# Сложно:
if not (x < 0 or x > 10):
    print("в диапазоне [0, 10]")

# Просто:
if 0 <= x <= 10:
    print("в диапазоне [0, 10]")</code></pre>
"""

# ────────────────────────────────────────────
# [8] Оператор if-elif-else
# ────────────────────────────────────────────
PRACTICE[8] = """
<h2>Практические задания</h2>

<h3>Задание 1: Оценка по баллам</h3>
<pre><code>def grade(score):
    if score >= 90:
        return "Отлично (A)"
    elif score >= 75:
        return "Хорошо (B)"
    elif score >= 60:
        return "Удовлетворительно (C)"
    elif score >= 50:
        return "Неудовлетворительно (D)"
    else:
        return "Провал (F)"

for s in [95, 80, 65, 52, 30]:
    print(f"{s} баллов → {grade(s)}")</code></pre>

<h3>Задание 2: Сезоны и месяцы</h3>
<pre><code>def season(month):
    if month in (12, 1, 2):
        return "Зима"
    elif month in (3, 4, 5):
        return "Весна"
    elif month in (6, 7, 8):
        return "Лето"
    elif month in (9, 10, 11):
        return "Осень"
    else:
        return "Некорректный месяц"

for m in range(1, 13):
    print(f"Месяц {m:2d} → {season(m)}")</code></pre>

<h3>Задание 3: Вместо длинного if-elif — словарь</h3>
<pre><code># Длинный if-elif:
def day_name_slow(n):
    if n == 1:   return "Пн"
    elif n == 2: return "Вт"
    elif n == 3: return "Ср"
    elif n == 4: return "Чт"
    elif n == 5: return "Пт"
    elif n == 6: return "Сб"
    elif n == 7: return "Вс"
    else:        return "?"

# Словарь — быстрее и чище:
DAYS = {1:"Пн", 2:"Вт", 3:"Ср", 4:"Чт", 5:"Пт", 6:"Сб", 7:"Вс"}
def day_name(n):
    return DAYS.get(n, "?")

print([day_name(i) for i in range(1, 8)])</code></pre>

<h3>Задание 4: Тернарный оператор</h3>
<pre><code># if-else в одну строку:
x = 15
result = "нечётное" if x % 2 else "чётное"
print(f"{x} — {result}")

# Абсолютное значение:
a = -7
abs_a = a if a >= 0 else -a
print(abs_a)  # 7

# Максимум двух чисел:
a, b = 8, 12
maximum = a if a > b else b
print(maximum)  # 12</code></pre>
"""

# ────────────────────────────────────────────
# [10] Цикл for и функция range()
# ────────────────────────────────────────────
PRACTICE[10] = """
<h2>Практические задания</h2>

<h3>Задание 1: range() во всех формах</h3>
<pre><code># range(stop)
print(list(range(5)))          # [0, 1, 2, 3, 4]

# range(start, stop)
print(list(range(1, 6)))       # [1, 2, 3, 4, 5]

# range(start, stop, step)
print(list(range(0, 20, 5)))   # [0, 5, 10, 15]

# Обратный порядок:
print(list(range(10, 0, -1)))  # [10, 9, ..., 1]

# Чётные числа от 2 до 20:
evens = list(range(2, 21, 2))
print(evens)</code></pre>

<h3>Задание 2: enumerate() и zip()</h3>
<pre><code>fruits = ["яблоко", "банан", "вишня"]

# enumerate — индекс + значение:
for i, fruit in enumerate(fruits, start=1):
    print(f"{i}. {fruit.capitalize()}")

# zip — параллельный обход:
prices = [50, 30, 80]
for fruit, price in zip(fruits, prices):
    print(f"{fruit}: {price} руб.")</code></pre>

<h3>Задание 3: Таблица умножения</h3>
<pre><code>n = 5
for i in range(1, n + 1):
    row = "  ".join(f"{i}*{j}={i*j:2d}" for j in range(1, n + 1))
    print(row)</code></pre>

<h3>Задание 4: break, continue, else</h3>
<pre><code># Поиск первого делителя (кроме 1):
def smallest_factor(n):
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return i
    return n  # n простое

print(smallest_factor(49))  # 7
print(smallest_factor(13))  # 13 (простое)

# else при for — выполняется если break НЕ сработал:
for n in [4, 7, 9, 11]:
    for i in range(2, n):
        if n % i == 0:
            print(f"{n} составное")
            break
    else:
        print(f"{n} простое")</code></pre>
"""

# ────────────────────────────────────────────
# [11] Генераторы списков и встроенные функции
# ────────────────────────────────────────────
PRACTICE[11] = """
<h2>Практические задания</h2>

<h3>Задание 1: List comprehension vs цикл</h3>
<pre><code># Квадраты чисел — классический цикл:
squares_loop = []
for x in range(1, 11):
    squares_loop.append(x ** 2)

# List comprehension — в одну строку:
squares_lc = [x ** 2 for x in range(1, 11)]
print(squares_lc)

# С условием — только чётные квадраты:
even_squares = [x**2 for x in range(1, 11) if x % 2 == 0]
print(even_squares)  # [4, 16, 36, 64, 100]</code></pre>

<h3>Задание 2: Встроенные функции</h3>
<pre><code>data = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3]

print(f"Сумма:    {sum(data)}")
print(f"Минимум:  {min(data)}")
print(f"Максимум: {max(data)}")
print(f"Длина:    {len(data)}")
print(f"Среднее:  {sum(data)/len(data):.2f}")

# sorted не изменяет оригинал:
print(f"Отсортировано: {sorted(data)}")
print(f"Оригинал:      {data}")

# Сортировка по ключу:
words = ["яблоко", "кот", "программирование", "ДА"]
print(sorted(words, key=len))        # по длине
print(sorted(words, key=str.lower))  # без учёта регистра</code></pre>

<h3>Задание 3: Вложенный list comprehension</h3>
<pre><code># Матрица 3×3:
matrix = [[i * 3 + j for j in range(3)] for i in range(3)]
for row in matrix:
    print(row)

# Плоский список из матрицы:
flat = [x for row in matrix for x in row]
print(flat)

# Транспонирование:
transposed = [[matrix[j][i] for j in range(3)] for i in range(3)]
# Или через zip:
transposed2 = [list(row) for row in zip(*matrix)]</code></pre>

<h3>Задание 4: any(), all(), filter(), map()</h3>
<pre><code>nums = [2, 4, 6, 8, 10, 11]

print(all(n % 2 == 0 for n in nums))   # False (11 нечётное)
print(any(n > 10 for n in nums))        # True (11 > 10)

# map — применить функцию к каждому:
doubled = list(map(lambda x: x * 2, nums))
print(doubled)

# filter — отфильтровать:
evens = list(filter(lambda x: x % 2 == 0, nums))
print(evens)

# Предпочтительно — list comprehension:
evens_lc = [x for x in nums if x % 2 == 0]
print(evens_lc)</code></pre>
"""

# ────────────────────────────────────────────
# [12] Определение и вызов функций
# ────────────────────────────────────────────
PRACTICE[12] = """
<h2>Практические задания</h2>

<h3>Задание 1: Функция с несколькими возвращаемыми значениями</h3>
<pre><code>def stats(numbers):
    # Возвращает минимум, максимум и среднее
    return min(numbers), max(numbers), sum(numbers) / len(numbers)

data = [4, 7, 2, 9, 1, 5]
lo, hi, avg = stats(data)
print(f"Min={lo}, Max={hi}, Avg={avg:.2f}")</code></pre>

<h3>Задание 2: Параметры по умолчанию</h3>
<pre><code>def power(base, exp=2):
    return base ** exp

print(power(3))      # 9  (exp=2 по умолчанию)
print(power(3, 3))   # 27
print(power(2, 10))  # 1024

def greet(name, greeting="Привет", punctuation="!"):
    return f"{greeting}, {name}{punctuation}"

print(greet("Аня"))                   # Привет, Аня!
print(greet("Аня", "Здравствуйте", "."))  # Здравствуйте, Аня.</code></pre>
<div class="warning">⚠️ Никогда не используйте изменяемый объект (list, dict) как значение по умолчанию — это классическая ловушка Python!</div>

<h3>Задание 3: *args и **kwargs</h3>
<pre><code>def total(*prices, discount=0):
    # Суммирует любое количество цен, применяет скидку
    s = sum(prices)
    return s * (1 - discount / 100)

print(total(100, 200, 300))            # 600.0
print(total(100, 200, 300, discount=10))  # 540.0

def print_info(**fields):
    for key, val in fields.items():
        print(f"  {key}: {val}")

print_info(имя="Иван", возраст=20, город="Москва")</code></pre>

<h3>Задание 4: Рекурсивная функция</h3>
<pre><code>def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)

def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

print(factorial(10))  # 3628800
print([fibonacci(i) for i in range(10)])  # [0,1,1,2,3,5,8,13,21,34]</code></pre>
"""

# ────────────────────────────────────────────
# [29] Переменные, имена и память
# ────────────────────────────────────────────
PRACTICE[29] = """
<h2>Практические задания</h2>

<h3>Задание 1: id() и is — одинаковый объект?</h3>
<pre><code>a = [1, 2, 3]
b = a         # b — тот же объект
c = a.copy()  # c — копия

print(a is b)  # True
print(a is c)  # False
print(a == c)  # True (содержимое одинаково)

b.append(4)
print(a)   # [1, 2, 3, 4] — изменился вместе с b!
print(c)   # [1, 2, 3]   — независимая копия</code></pre>
<div class="warning">⚠️ Присваивание списка не создаёт копию — создаётся новое имя для того же объекта.</div>

<h3>Задание 2: Интернирование чисел и строк</h3>
<pre><code># Python кеширует маленькие целые (-5 до 256):
a = 100; b = 100
print(a is b)   # True (один объект!)

a = 1000; b = 1000
print(a is b)   # False (возможно)

# Строки тоже могут интернироваться:
s1 = "hello"; s2 = "hello"
print(s1 is s2)   # True (оптимизация)

s1 = "hello world"; s2 = "hello world"
print(s1 is s2)   # Возможно False

# Правило: используйте == для сравнения значений, is — только для None/True/False</code></pre>

<h3>Задание 3: Глобальные и локальные переменные</h3>
<pre><code>counter = 0

def increment():
    global counter   # объявляем что работаем с глобальной
    counter += 1

increment()
increment()
print(counter)  # 2

# Лучший подход — возвращать новое значение:
def better_increment(n):
    return n + 1

counter = better_increment(counter)
print(counter)  # 3</code></pre>
"""

# ────────────────────────────────────────────
# [30] Числовые типы: int, float, complex
# ────────────────────────────────────────────
PRACTICE[30] = """
<h2>Практические задания</h2>

<h3>Задание 1: Системы счисления</h3>
<pre><code># Число в разных системах:
n = 255
print(f"Decimal: {n}")
print(f"Binary:  {bin(n)}  → {n:08b}")
print(f"Octal:   {oct(n)}  → {n:o}")
print(f"Hex:     {hex(n)}  → {n:X}")

# Обратное преобразование:
print(int("11111111", 2))   # 255
print(int("377", 8))         # 255
print(int("FF", 16))         # 255</code></pre>

<h3>Задание 2: Комплексные числа</h3>
<pre><code>z1 = 3 + 4j
z2 = 1 - 2j

print(f"Сумма: {z1 + z2}")
print(f"Произведение: {z1 * z2}")
print(f"Модуль z1: {abs(z1):.4f}")  # √(3²+4²) = 5.0

import cmath
print(f"Корень из -1: {cmath.sqrt(-1)}")   # 1j</code></pre>

<h3>Задание 3: math и числовые функции</h3>
<pre><code>import math

print(math.ceil(3.2))    # 4  (вверх)
print(math.floor(3.8))   # 3  (вниз)
print(math.trunc(3.8))   # 3  (к нулю)
print(round(3.5))         # 4  (банковское округление — к чётному!)
print(round(2.5))         # 2  (!)

# Тригонометрия в радианах:
angle_deg = 30
angle_rad = math.radians(angle_deg)
print(f"sin(30°) = {math.sin(angle_rad):.4f}")  # 0.5000
print(f"cos(30°) = {math.cos(angle_rad):.4f}")</code></pre>
"""

# ────────────────────────────────────────────
# [31] Строки: создание, операции, методы
# ────────────────────────────────────────────
PRACTICE[31] = """
<h2>Практические задания</h2>

<h3>Задание 1: Все методы строк на практике</h3>
<pre><code>s = "  Hello, Python World!  "

# Очистка и регистр:
clean = s.strip()
print(clean.upper())
print(clean.lower())
print(clean.swapcase())
print(clean.title())

# Поиск:
print(clean.find("Python"))    # 7 (индекс) или -1
print(clean.count("l"))        # 3
print(clean.startswith("Hello"))  # True
print(clean.endswith("!"))     # True

# Замена и разбивка:
print(clean.replace("Python", "Мир"))
words = clean.split()
print(words)
print(", ".join(words))</code></pre>

<h3>Задание 2: Форматирование с f-string</h3>
<pre><code>pi = 3.14159265
price = 1234567.89
text = "Python"

# Число знаков после запятой:
print(f"{pi:.2f}")       # 3.14
print(f"{pi:.6f}")       # 3.141593

# Разделитель тысяч:
print(f"{price:,.2f}")   # 1,234,567.89
print(f"{price:_.2f}")   # 1_234_567.89

# Ширина и выравнивание:
print(f"|{text:<15}|")  # |Python         |  (влево)
print(f"|{text:>15}|")  # |         Python|  (вправо)
print(f"|{text:^15}|")  # |    Python     |  (по центру)
print(f"|{text:*^15}|") # |****Python*****|  (заполнитель)</code></pre>

<h3>Задание 3: Проверка строки</h3>
<pre><code>tests = ["Hello", "12345", "hello123", "", "   ", "UPPER"]
for s in tests:
    print(f"{s!r:15}: isalpha={s.isalpha()}, isdigit={s.isdigit()}, "
          f"isalnum={s.isalnum()}, isupper={s.isupper()}")</code></pre>

<h3>Задание 4: Сортировка слов</h3>
<pre><code>sentence = "банан яблоко вишня арбуз груша"
words = sentence.split()

by_alpha = sorted(words)
by_length = sorted(words, key=len)
by_last = sorted(words, key=lambda w: w[-1])

print("По алфавиту:", by_alpha)
print("По длине:   ", by_length)
print("По последней букве:", by_last)</code></pre>
"""

# ────────────────────────────────────────────
# [48] bool и None: логический тип и отсутствие значения
# ────────────────────────────────────────────
PRACTICE[48] = """
<h2>Практические задания</h2>

<h3>Задание 1: Истинность объектов Python</h3>
<pre><code># Что является False в Python?
falsy_values = [False, 0, 0.0, 0j, "", [], {}, set(), None]
for val in falsy_values:
    print(f"bool({val!r:8}) = {bool(val)}")

# Всё остальное — True:
truthy = [1, -1, "0", [0], {0: False}, "False"]
for val in truthy:
    print(f"bool({val!r}) = {bool(val)}")</code></pre>

<h3>Задание 2: None как «нет значения»</h3>
<pre><code>def find_user(user_id, db):
    for user in db:
        if user["id"] == user_id:
            return user
    return None  # явно возвращаем отсутствие

database = [{"id": 1, "name": "Алиса"}, {"id": 2, "name": "Боб"}]

user = find_user(1, database)
if user is not None:
    print(f"Найден: {user['name']}")
else:
    print("Пользователь не найден")</code></pre>

<h3>Задание 3: Паттерны с булевыми значениями</h3>
<pre><code># Счётчик истинных значений:
answers = [True, False, True, True, False]
correct = sum(answers)
total = len(answers)
print(f"{correct}/{total} правильных ответов")

# any() и all():
scores = [85, 92, 78, 95, 88]
print(f"Все >= 75: {all(s >= 75 for s in scores)}")
print(f"Есть >= 90: {any(s >= 90 for s in scores)}")

# Бит-флаги через bool:
is_admin = True
is_active = True
can_edit = is_admin and is_active
print(f"Может редактировать: {can_edit}")</code></pre>
"""

# ────────────────────────────────────────────
# [53] Числовые алгоритмы с while
# ────────────────────────────────────────────
PRACTICE[53] = """
<h2>Практические задания</h2>

<h3>Задание 1: НОД методом Евклида</h3>
<pre><code>def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

def lcm(a, b):
    return a * b // gcd(a, b)

print(gcd(48, 18))   # 6
print(lcm(4, 6))     # 12</code></pre>

<h3>Задание 2: Бинарный поиск</h3>
<pre><code>def binary_search(arr, target):
    left, right = 0, len(arr) - 1
    steps = 0
    while left <= right:
        steps += 1
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid, steps
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1, steps

arr = list(range(0, 100, 2))  # [0, 2, 4, ..., 98]
idx, steps = binary_search(arr, 76)
print(f"Найден на позиции {idx} за {steps} шагов")</code></pre>

<h3>Задание 3: Метод Ньютона (квадратный корень)</h3>
<pre><code>def sqrt_newton(n, eps=1e-10):
    if n < 0:
        raise ValueError("Нельзя брать корень из отрицательного")
    x = n
    iterations = 0
    while abs(x * x - n) > eps:
        x = (x + n / x) / 2
        iterations += 1
    return x, iterations

result, iters = sqrt_newton(2)
print(f"√2 ≈ {result:.10f} (за {iters} итераций)")
print(f"Проверка: {result**2:.10f}")</code></pre>

<h3>Задание 4: Угадай число — игровой цикл</h3>
<pre><code>import random

def guess_game():
    secret = random.randint(1, 100)
    attempts = 0
    print("Угадайте число от 1 до 100!")

    while True:
        try:
            guess = int(input("Ваша догадка: "))
        except ValueError:
            print("Введите целое число!")
            continue

        attempts += 1
        if guess < secret:
            print("Больше!")
        elif guess > secret:
            print("Меньше!")
        else:
            print(f"Правильно! Угадали за {attempts} попыток.")
            break

# guess_game()  # раскомментируйте для запуска</code></pre>
"""

# ────────────────────────────────────────────
# [34] Цикл for: итерация по последовательностям
# ────────────────────────────────────────────
PRACTICE[34] = """
<h2>Практические задания</h2>

<h3>Задание 1: Итерация по разным типам</h3>
<pre><code># Строка — это тоже последовательность:
for ch in "Python":
    print(ch, end=" ")
print()

# Словарь:
d = {"a": 1, "b": 2, "c": 3}
for key in d:           print(key)
for val in d.values():  print(val)
for k, v in d.items():  print(f"{k}={v}")

# Вложенный for:
for i in range(3):
    for j in range(3):
        print(f"({i},{j})", end=" ")
    print()</code></pre>

<h3>Задание 2: Накопление результатов</h3>
<pre><code>words = ["яблоко", "банан", "арбуз", "абрикос", "вишня"]

# Собрать слова на букву "а":
a_words = [w for w in words if w.startswith("а")]
print(a_words)

# Подсчёт частоты букв:
text = "программирование"
freq = {}
for ch in text:
    freq[ch] = freq.get(ch, 0) + 1

# Сортируем по частоте:
for ch, cnt in sorted(freq.items(), key=lambda x: -x[1]):
    print(f"'{ch}': {'█' * cnt} ({cnt})")</code></pre>

<h3>Задание 3: Матричные операции</h3>
<pre><code>A = [[1, 2, 3],
     [4, 5, 6]]
B = [[7, 8],
     [9, 10],
     [11, 12]]

# Умножение матриц:
rows_A, cols_A = len(A), len(A[0])
cols_B = len(B[0])

C = [[sum(A[i][k] * B[k][j] for k in range(cols_A))
      for j in range(cols_B)]
     for i in range(rows_A)]

for row in C:
    print(row)
# [[58, 64], [139, 154]]</code></pre>
"""

# ────────────────────────────────────────────
# [50] Вложенные условия и упрощение логики
# ────────────────────────────────────────────
PRACTICE[50] = """
<h2>Практические задания</h2>

<h3>Задание 1: Упростите вложенные условия</h3>
<pre><code># Плохо — вложенные if:
def check_v1(x, y):
    if x > 0:
        if y > 0:
            return "Q1"
        else:
            return "Q4"
    else:
        if y > 0:
            return "Q2"
        else:
            return "Q3"

# Лучше — составные условия:
def check_v2(x, y):
    if x > 0 and y > 0:   return "Q1"
    if x <= 0 and y > 0:  return "Q2"
    if x <= 0 and y <= 0: return "Q3"
    return "Q4"

# Ещё лучше — early return:
def quadrant(x, y):
    if x == 0 or y == 0:
        return "На оси"
    if x > 0:
        return "Q1" if y > 0 else "Q4"
    return "Q2" if y > 0 else "Q3"</code></pre>

<h3>Задание 2: match-case (Python 3.10+)</h3>
<pre><code>def describe_point(point):
    match point:
        case (0, 0):
            return "Начало координат"
        case (x, 0):
            return f"На оси X, x={x}"
        case (0, y):
            return f"На оси Y, y={y}"
        case (x, y) if x == y:
            return f"На диагонали, x=y={x}"
        case (x, y):
            return f"Точка ({x}, {y})"

for pt in [(0,0), (3,0), (0,5), (4,4), (1,2)]:
    print(describe_point(pt))</code></pre>

<h3>Задание 3: Страховая премия</h3>
<pre><code>def insurance_premium(age, accidents, years_licensed):
    base = 5000

    # Возрастной коэффициент:
    if age < 25:
        base *= 1.5
    elif age > 65:
        base *= 1.2

    # Аварии:
    base += accidents * 2000

    # Опыт вождения:
    if years_licensed >= 10:
        base *= 0.85  # скидка 15%
    elif years_licensed >= 5:
        base *= 0.95

    return round(base)

print(insurance_premium(22, 0, 2))   # молодой, без аварий
print(insurance_premium(35, 1, 12))  # опытный, 1 авария</code></pre>
"""

# ────────────────────────────────────────────
# Применение
# ────────────────────────────────────────────
updated = 0
for lesson_id, practice_html in PRACTICE.items():
    try:
        lesson = TheoryLesson.objects.get(id=lesson_id)
        # Не добавлять дважды
        if 'Практические задания' in lesson.content:
            print(f"[{lesson_id}] ПРОПУСК (практика уже есть): {lesson.title[:50]}")
            continue
        lesson.content += practice_html
        lesson.save()
        updated += 1
        print(f"[{lesson_id}] ОБНОВЛЁН: {lesson.title[:55]}")
    except TheoryLesson.DoesNotExist:
        print(f"[{lesson_id}] НЕ НАЙДЕН")

print(f"\nИтого обновлено: {updated} уроков")
