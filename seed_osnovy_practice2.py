# -*- coding: utf-8 -*-
"""Add practice to remaining basic Python lessons."""
import os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django; django.setup()
from works.models import TheoryLesson

PRACTICE = {}

# ────────────────────────────────────────────
# [9] Цикл while — синтаксис и примеры
# ────────────────────────────────────────────
PRACTICE[9] = """
<h2>Практические задания</h2>

<h3>Задание 1: Накопление суммы</h3>
<p>Считайте числа от пользователя пока не введут 0, выведите сумму и количество.</p>
<pre><code>total = 0
count = 0
print("Вводите числа (0 для завершения):")

while True:
    n = int(input("Число: "))
    if n == 0:
        break
    total += n
    count += 1

if count > 0:
    print(f"Сумма: {total}, Среднее: {total/count:.2f}")
else:
    print("Числа не введены")</code></pre>

<h3>Задание 2: Угадай число (упрощённая версия)</h3>
<pre><code>secret = 42
guess = 0

while guess != secret:
    guess = int(input("Угадайте число (1-100): "))
    if guess < secret:
        print("Больше!")
    elif guess > secret:
        print("Меньше!")

print("Правильно!")</code></pre>

<h3>Задание 3: Цифры числа</h3>
<p>Выведите все цифры числа в обратном порядке через while и <code>%</code> / <code>//</code>.</p>
<pre><code>n = int(input("Введите целое число: "))
digits = []

while n > 0:
    digits.append(n % 10)
    n //= 10

print("Цифры:", digits)
print("Сумма цифр:", sum(digits))</code></pre>

<h3>Задание 4: Итерация Ньютона</h3>
<pre><code>def cube_root(n, eps=1e-9):
    x = n / 3.0
    while True:
        x_new = (2*x + n / (x*x)) / 3
        if abs(x_new - x) < eps:
            return x_new
        x = x_new

print(f"Кубический корень из 27: {cube_root(27):.6f}")  # 3.0
print(f"Кубический корень из 2:  {cube_root(2):.6f}")</code></pre>
"""

# ────────────────────────────────────────────
# [15] Списки: создание, методы, сортировка
# ────────────────────────────────────────────
PRACTICE[15] = """
<h2>Практические задания</h2>

<h3>Задание 1: Методы списка</h3>
<pre><code>lst = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3]

lst.append(7)        # добавить в конец
lst.insert(0, 0)     # вставить в начало
lst.remove(1)        # удалить первое вхождение 1
popped = lst.pop()   # удалить и вернуть последний

print(f"Список: {lst}")
print(f"Убрали: {popped}")
print(f"Число 5 встречается: {lst.count(5)} раз")
print(f"Индекс 9: {lst.index(9)}")</code></pre>

<h3>Задание 2: Сортировка</h3>
<pre><code>names = ["Борис", "Анна", "Дмитрий", "Вера", "Алексей"]

# sort() — сортирует на месте:
names.sort()
print(names)

# sorted() — возвращает новый список:
by_length = sorted(names, key=len, reverse=True)
print(by_length)

# Сортировка чисел как строк — типичная ошибка:
nums_as_str = ["10", "9", "100", "2"]
print(sorted(nums_as_str))           # ['10', '100', '2', '9'] — неверно!
print(sorted(nums_as_str, key=int))  # ['2', '9', '10', '100'] — верно</code></pre>

<h3>Задание 3: Стек и очередь через список</h3>
<pre><code># Стек (LIFO):
stack = []
stack.append("a")
stack.append("b")
stack.append("c")
print(stack.pop())  # "c"

# Очередь (FIFO) — медленно через list.pop(0):
from collections import deque
queue = deque()
queue.append("a")
queue.append("b")
queue.append("c")
print(queue.popleft())  # "a"</code></pre>

<h3>Задание 4: Уникальные элементы с сохранением порядка</h3>
<pre><code>def unique_ordered(lst):
    seen = set()
    result = []
    for item in lst:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result

data = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5]
print(unique_ordered(data))  # [3, 1, 4, 5, 9, 2, 6]</code></pre>
"""

# ────────────────────────────────────────────
# [16] Двумерные массивы (матрицы)
# ────────────────────────────────────────────
PRACTICE[16] = """
<h2>Практические задания</h2>

<h3>Задание 1: Создание матрицы</h3>
<pre><code># Правильный способ — не делайте [[0]*3]*3!
rows, cols = 3, 4
matrix = [[0] * cols for _ in range(rows)]  # правильно

# Заполнение:
for i in range(rows):
    for j in range(cols):
        matrix[i][j] = i * cols + j + 1

for row in matrix:
    print(row)</code></pre>
<div class="warning">⚠️ [[0]*3]*3 создаёт три ссылки на ОДНУ строку — изменение [0][1] меняет [1][1] и [2][1]!</div>

<h3>Задание 2: Поворот матрицы на 90°</h3>
<pre><code>matrix = [
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9]
]

# Транспонирование + отражение = поворот на 90° по часовой:
def rotate_90(m):
    n = len(m)
    return [[m[n-1-j][i] for j in range(n)] for i in range(n)]

rotated = rotate_90(matrix)
for row in rotated:
    print(row)
# [7, 4, 1]
# [8, 5, 2]
# [9, 6, 3]</code></pre>

<h3>Задание 3: Сумма по строкам и столбцам</h3>
<pre><code>matrix = [
    [1, 2, 3, 4],
    [5, 6, 7, 8],
    [9, 10, 11, 12]
]

row_sums = [sum(row) for row in matrix]
col_sums = [sum(matrix[i][j] for i in range(len(matrix))) for j in range(len(matrix[0]))]

print("Суммы строк:", row_sums)
print("Суммы столбцов:", col_sums)
print("Главная диагональ:", [matrix[i][i] for i in range(min(len(matrix), len(matrix[0])))])</code></pre>
"""

# ────────────────────────────────────────────
# [17] Словари (dict)
# ────────────────────────────────────────────
PRACTICE[17] = """
<h2>Практические задания</h2>

<h3>Задание 1: Частота элементов</h3>
<pre><code>from collections import Counter

text = "banana"
freq = {}
for ch in text:
    freq[ch] = freq.get(ch, 0) + 1
print(freq)   # {'b': 1, 'a': 3, 'n': 2}

# Короче — Counter:
print(dict(Counter(text)))

# Самый частый символ:
most_common_char = max(freq, key=freq.get)
print(f"Чаще всего: '{most_common_char}' ({freq[most_common_char]} раз)")</code></pre>

<h3>Задание 2: Инвертирование словаря</h3>
<pre><code>original = {"a": 1, "b": 2, "c": 3}
inverted = {v: k for k, v in original.items()}
print(inverted)  # {1: "a", 2: "b", 3: "c"}

# Когда значения могут повторяться:
data = {"яблоко": "фрукт", "банан": "фрукт", "морковь": "овощ"}
by_category = {}
for item, cat in data.items():
    by_category.setdefault(cat, []).append(item)
print(by_category)</code></pre>

<h3>Задание 3: Вложенный словарь</h3>
<pre><code>students = {
    "Иван":  {"math": 90, "python": 85, "english": 78},
    "Мария": {"math": 95, "python": 92, "english": 88},
    "Пётр":  {"math": 70, "python": 75, "english": 82},
}

# Средний балл каждого:
for name, grades in students.items():
    avg = sum(grades.values()) / len(grades)
    print(f"{name}: {avg:.1f}")

# Лучший студент по Python:
best = max(students, key=lambda s: students[s]["python"])
print(f"Лучший по Python: {best}")</code></pre>

<h3>Задание 4: Слияние словарей</h3>
<pre><code>defaults = {"color": "blue", "size": "M", "qty": 1}
custom  = {"color": "red", "qty": 3}

# Python 3.9+:
merged = defaults | custom
print(merged)  # {'color': 'red', 'size': 'M', 'qty': 3}

# Или через unpacking:
merged2 = {**defaults, **custom}
print(merged2)</code></pre>
"""

# ────────────────────────────────────────────
# [32] if / elif / else — полный разбор
# ────────────────────────────────────────────
PRACTICE[32] = """
<h2>Практические задания</h2>

<h3>Задание 1: Классификатор числа</h3>
<pre><code>def classify(n):
    if n == 0:
        return "ноль"
    sign = "положительное" if n > 0 else "отрицательное"
    parity = "чётное" if n % 2 == 0 else "нечётное"
    return f"{sign} {parity}"

for n in [-4, -3, 0, 5, 8]:
    print(f"{n:4d}: {classify(n)}")</code></pre>

<h3>Задание 2: Тарифная сетка</h3>
<pre><code>def taxi_fare(km, is_night=False):
    BASE = 100       # посадка
    PER_KM = 15      # за км
    NIGHT_RATE = 1.2 # ночной коэффициент

    fare = BASE + km * PER_KM
    if is_night:
        fare *= NIGHT_RATE

    # Скидка за дальность:
    if km > 50:
        fare *= 0.85
    elif km > 20:
        fare *= 0.92

    return round(fare, 2)

for km in [5, 25, 60]:
    print(f"{km} км (день): {taxi_fare(km)} руб.")
    print(f"{km} км (ночь): {taxi_fare(km, is_night=True)} руб.")</code></pre>

<h3>Задание 3: Вложенные условия — банковский перевод</h3>
<pre><code>def can_transfer(balance, amount, is_verified, daily_limit):
    if amount <= 0:
        return False, "Сумма должна быть положительной"
    if not is_verified:
        return False, "Аккаунт не верифицирован"
    if amount > balance:
        return False, "Недостаточно средств"
    if amount > daily_limit:
        return False, f"Превышен дневной лимит ({daily_limit} руб.)"
    return True, "OK"

ok, msg = can_transfer(5000, 2000, True, 10000)
print(f"Перевод: {'✓' if ok else '✗'} {msg}")</code></pre>
"""

# ────────────────────────────────────────────
# [13] Область видимости. Рекурсия
# ────────────────────────────────────────────
PRACTICE[13] = """
<h2>Практические задания</h2>

<h3>Задание 1: LEGB — поиск имён</h3>
<pre><code>x = "global"

def outer():
    x = "outer"
    def inner():
        x = "inner"
        print(f"inner видит: {x}")   # inner
    inner()
    print(f"outer видит: {x}")       # outer

outer()
print(f"global видит: {x}")          # global</code></pre>

<h3>Задание 2: nonlocal и замыкания</h3>
<pre><code>def make_counter(start=0):
    count = start
    def increment(by=1):
        nonlocal count
        count += by
        return count
    return increment

c1 = make_counter()
c2 = make_counter(10)

print(c1())    # 1
print(c1())    # 2
print(c2())    # 11  (независимый счётчик)</code></pre>

<h3>Задание 3: Рекурсия с мемоизацией</h3>
<pre><code>from functools import lru_cache

@lru_cache(maxsize=None)
def fib(n):
    if n <= 1:
        return n
    return fib(n-1) + fib(n-2)

# Без кеша fib(40) считает ~10^8 вызовов, с кешем — 40:
print([fib(i) for i in range(15)])

# Рекурсия с аккумулятором (tail-call style):
def fib_iter(n, a=0, b=1):
    if n == 0: return a
    return fib_iter(n-1, b, a+b)

print(fib_iter(10))  # 55</code></pre>

<h3>Задание 4: Ханойские башни</h3>
<pre><code>def hanoi(n, source="A", target="C", auxiliary="B"):
    if n == 1:
        print(f"Перемести диск 1: {source} → {target}")
        return
    hanoi(n-1, source, auxiliary, target)
    print(f"Перемести диск {n}: {source} → {target}")
    hanoi(n-1, auxiliary, target, source)

hanoi(3)  # 7 ходов для 3 дисков (2^n - 1)</code></pre>
"""

# ────────────────────────────────────────────
# Применение
# ────────────────────────────────────────────
updated = 0
for lesson_id, practice_html in PRACTICE.items():
    try:
        lesson = TheoryLesson.objects.get(id=lesson_id)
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
