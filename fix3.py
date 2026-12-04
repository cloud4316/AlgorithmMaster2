# -*- coding: utf-8 -*-
"""Fix patch3: replace transliterated SVG blocks with proper Cyrillic"""
import os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django; django.setup()
from works.models import TheoryLesson

DEFS = ('<defs>'
        '<marker id="ah" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
        '<path d="M0,0 L0,6 L8,3 z" fill="#64748b"/></marker>'
        '<marker id="ag" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
        '<path d="M0,0 L0,6 L8,3 z" fill="#059669"/></marker>'
        '<marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
        '<path d="M0,0 L0,6 L8,3 z" fill="#dc2626"/></marker>'
        '</defs>')

def svg(w, h, inner):
    return (f'<div style="overflow-x:auto;margin:1.2rem 0">'
            f'<svg viewBox="0 0 {w} {h}" style="max-width:100%;height:auto;display:block;margin:0 auto;font-family:sans-serif">'
            f'{DEFS}{inner}</svg></div>')

def box(x, y, w, h, fill, stroke='none', rx=7, tc='#1e293b', label='', fs=12):
    lines = label.split('\n'); lh = fs+5
    y0 = y+h//2-(lh*(len(lines)-1))//2
    sp = ''.join(f'<tspan x="{x+w//2}" dy="{0 if i==0 else lh}">{ln}</tspan>' for i,ln in enumerate(lines))
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            f'<text x="{x+w//2}" y="{y0}" text-anchor="middle" font-size="{fs}" fill="{tc}" dominant-baseline="middle">{sp}</text>')

def lbl(x, y, text, fs=11, color='#475569', anchor='middle'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{fs}" fill="{color}">{text}</text>'

def arr(x1, y1, x2, y2, c='#64748b', m='ah'):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="1.5" marker-end="url(#{m})"/>'


# ─── Диаграммы с кириллицей ──────────────────────────────────────────────────

def d_install():
    parts = [
        lbl(270, 18, 'Python: от кода до запуска', 14, '#1e293b'),
        box(20,36,120,44,'#e0f2fe','#0284c7',label='Ваш код\n.py файл',fs=12,tc='#0369a1'),
        arr(140,58,180,58),
        box(180,36,120,44,'#ede9fe','#7c3aed',label='Интерпретатор\nCPython',fs=12,tc='#4c1d95'),
        arr(300,58,340,58),
        box(340,36,90,44,'#dcfce7','#16a34a',label='Байт-код\n.pyc',fs=12,tc='#15803d'),
        arr(430,58,470,58),
        box(470,36,60,44,'#fff7ed','#ea580c',label='PVM\n(ВМ)',fs=12,tc='#9a3412'),
        box(20,108,115,44,'#fef9c3','#ca8a04',label='python\n(REPL)',fs=12,tc='#854d0e'),
        box(155,108,120,44,'#f1f5f9','#94a3b8',label='VS Code / IDE\n+ отладчик',fs=11,tc='#475569'),
        box(295,108,115,44,'#dcfce7','#16a34a',label='pip install\nпакеты',fs=12,tc='#15803d'),
        box(430,108,100,44,'#fee2e2','#dc2626',label='venv\nокружение',fs=12,tc='#991b1b'),
        lbl(270,168,'python script.py → запустить файл  |  python -c "..."  → одна строка',11,'#64748b'),
    ]
    return svg(540, 180, ''.join(parts))


def d_input():
    conv = [('#e0f2fe','#0284c7','#0369a1','int(x)','целое'),
            ('#dcfce7','#16a34a','#15803d','float(x)','дробное'),
            ('#ede9fe','#7c3aed','#4c1d95','bool(x)','True/False'),
            ('#fff7ed','#ea580c','#9a3412','list(x)','список')]
    w2=110; gap=6; ox=(540-len(conv)*(w2+gap))//2
    row_parts = []
    for i,(f,s,tc,fn,desc) in enumerate(conv):
        x = ox+i*(w2+gap)
        row_parts.append(box(x,152,w2,34,f,s,label=fn,fs=12,tc=tc))
        row_parts.append(lbl(x+w2//2,196,desc,10,'#64748b'))
    parts = [
        lbl(270,18,'input() и преобразование типов',14,'#1e293b'),
        box(180,32,180,40,'#1e293b','#0f172a',label='input("Введите: ")',fs=13,tc='#e2e8f0'),
        arr(270,72,270,108),
        box(175,108,190,36,'#fef9c3','#ca8a04',label='Всегда возвращает str!',fs=13,tc='#854d0e'),
        lbl(270,156,'Нужен другой тип? Явное преобразование:',11,'#475569'),
    ] + row_parts
    return svg(540, 210, ''.join(parts))


def d_traceback():
    parts = [
        lbl(270,18,'Структура traceback — читаем снизу вверх',14,'#1e293b'),
        box(20,34,500,40,'#fee2e2','#dc2626',label='TypeError: unsupported operand type(s) for +',fs=11,tc='#991b1b'),
        lbl(270,82,'← 1. ТИП ОШИБКИ и ОПИСАНИЕ — читаем первым',11,'#dc2626'),
        box(20,92,500,36,'#fef9c3','#ca8a04',label='    result = x + y    # ← 2. СТРОКА где произошла ошибка',fs=11,tc='#854d0e'),
        box(20,134,500,36,'#ede9fe','#7c3aed',label='File "main.py", line 5, in add_numbers',fs=11,tc='#4c1d95'),
        lbl(270,178,'← 3. ФАЙЛ и ФУНКЦИЯ (фрейм стека)',11,'#7c3aed'),
        box(20,186,500,36,'#e0f2fe','#0284c7',label='File "main.py", line 9, in module   add_numbers(3, "x")',fs=11,tc='#0369a1'),
        lbl(270,230,'← 4. ТОЧКА ВЫЗОВА (начало цепочки)',11,'#0369a1'),
        lbl(270,248,'Читаем СНИЗУ ВВЕРХ: последний вызов = источник ошибки',11,'#64748b'),
    ]
    return svg(540, 260, ''.join(parts))


def d_bool():
    rows=[('Д','Д','Д','Д','Н'),('Д','Н','Н','Д','Н'),('Н','Д','Н','Д','Д'),('Н','Н','Н','Н','Д')]
    cols=['A','B','A and B','A or B','not A']
    cw=[38,38,78,78,68]; ox=30; oy=90
    parts = [
        lbl(270,18,'Логические операторы и таблица истинности',14,'#1e293b'),
        box(20,34,155,40,'#e0f2fe','#0284c7',label='A and B — оба True',fs=12,tc='#0369a1'),
        box(193,34,155,40,'#dcfce7','#16a34a',label='A or B — хоть один True',fs=12,tc='#15803d'),
        box(366,34,155,40,'#ede9fe','#7c3aed',label='not A — инверсия',fs=12,tc='#4c1d95'),
    ]
    clrs=['#1e293b','#1e293b','#0369a1','#15803d','#4c1d95']
    for i,h in enumerate(cols):
        x=ox+sum(cw[:i])+i*4
        parts.append(box(x,oy,cw[i],30,'#f1f5f9','#94a3b8',label=h,fs=12,tc=clrs[i]))
        for j,row in enumerate(rows):
            v=row[i]
            f='#dcfce7' if v=='Д' else '#fee2e2'; s='#16a34a' if v=='Д' else '#dc2626'
            tc='#15803d' if v=='Д' else '#991b1b'
            parts.append(box(x,oy+34+j*32,cw[i],28,f,s,label=v,fs=12,tc=tc))
    parts.append(lbl(270,228,'Ложные значения: False, None, 0, 0.0, "", [], {} — всё остальное истинно',11,'#475569'))
    return svg(540, 240, ''.join(parts))


def d_typeconv():
    parts = [
        lbl(270,18,'Явное и неявное преобразование типов',14,'#1e293b'),
        box(20,36,230,60,'#e0f2fe','#0284c7',label='Неявное (implicit)\n3 + 4.0 → 7.0  (int → float авто)',fs=12,tc='#0369a1',rx=8),
        box(290,36,230,60,'#dcfce7','#16a34a',label='Явное (explicit)\nint("42") → 42  (вы указываете)',fs=12,tc='#15803d',rx=8),
        lbl(270,110,'Безопасные (без потерь) vs Небезопасные:',12,'#334155'),
        box(20,122,235,52,'#dcfce7','#16a34a',label='int→float: 5→5.0  ✓\nbool→int: True→1  ✓',fs=12,tc='#15803d'),
        box(285,122,235,52,'#fee2e2','#dc2626',label='float→int: 3.9→3  ОБРЕЗАНИЕ!\nstr→int: "3x" → ValueError!',fs=12,tc='#991b1b'),
        box(20,182,500,30,'#fff7ed','#ea580c',label='Правило: Python НЕ делает неявных потерь. Явное лучше неявного (Zen of Python).',fs=11,tc='#9a3412',rx=6),
    ]
    return svg(540, 224, ''.join(parts))


def d_pitfalls():
    parts = [
        lbl(280,18,'Частые ловушки Python — запомни!',14,'#1e293b'),
        box(20,34,250,44,'#fee2e2','#dc2626',label='x = y = []  # один объект!\nx.append(1)  # y тоже [1]!',fs=11,tc='#991b1b'),
        box(290,34,250,44,'#fef9c3','#ca8a04',label='def f(lst=[]):  # дефолт создаётся раз!\n    lst.append(1)  # накапливается!',fs=11,tc='#854d0e'),
        box(20,90,250,44,'#ede9fe','#7c3aed',label='0.1 + 0.2 != 0.3  # float неточность\nИспользуй: round() или decimal',fs=11,tc='#4c1d95'),
        box(290,90,250,44,'#e0f2fe','#0284c7',label='i = 0\nfor i in range(5): pass\nprint(i)  # 4, не ошибка!',fs=11,tc='#0369a1'),
        box(20,146,250,44,'#dcfce7','#16a34a',label='"==" vs "is": == значение\nis — тот же объект в памяти',fs=11,tc='#15803d'),
        box(290,146,250,44,'#fff7ed','#ea580c',label='a=[1,2,3]; b=a  # b — псевдоним!\nb=a[:]  или  b=a.copy()  — копия',fs=11,tc='#9a3412'),
    ]
    return svg(560, 204, ''.join(parts))


def d_binary_search():
    items=[1,3,5,7,9,11,13,15,17,19]; bw=46; ox=20
    parts = [lbl(270,18,'Бинарный поиск: O(log n) vs линейный O(n)',14,'#1e293b')]
    for i,v in enumerate(items):
        is_target=(i==6); is_dead=(i<5); is_mid=(i==4)
        f='#dcfce7' if is_target else ('#fee2e2' if is_dead else ('#fef9c3' if is_mid else '#e0f2fe'))
        s='#16a34a' if is_target else ('#dc2626' if is_dead else ('#ca8a04' if is_mid else '#0284c7'))
        parts.append(box(ox+i*bw,36,bw-2,36,f,s,label=str(v),fs=13))
        parts.append(lbl(ox+i*bw+(bw-2)//2,80,str(i),10,'#94a3b8'))
    parts += [
        lbl(200,96,'mid=4 (9)',10,'#ca8a04'),
        lbl(305,96,'искать правее',10,'#64748b'),
        lbl(350,96,'цель=13 ✓',10,'#16a34a'),
        box(20,108,500,76,'#f8fafc','#e2e8f0',label='',rx=8),
        lbl(270,126,'left=0, right=n-1',12,'#334155'),
        lbl(270,144,'mid = (left+right)//2',12,'#4c1d95'),
        lbl(270,162,'arr[mid]==цель: найдено! | arr[mid]<цель: left=mid+1 | иначе: right=mid-1',11,'#475569'),
        lbl(270,182,'За 10 шагов находим в 1024 элементах: log₂(1024)=10',11,'#059669'),
        box(20,192,230,30,'#dcfce7','#16a34a',label='Линейный O(n): до 19 сравнений',fs=11,tc='#15803d'),
        box(290,192,230,30,'#e0f2fe','#0284c7',label='Бинарный O(log n): до 4 сравнений',fs=11,tc='#0369a1'),
    ]
    return svg(540, 234, ''.join(parts))


def d_args_kwargs():
    parts = [
        lbl(270,18,'*args и **kwargs — переменное число аргументов',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='def func(a, b, *args, **kwargs):  # a,b — позиц. | *args — кортеж доп. | **kwargs — словарь',fs=11,tc='#94a3b8',rx=8),
        arr(270,80,270,104),
        box(20,104,235,44,'#e0f2fe','#0284c7',label='func(1, 2, 3, 4, 5)\na=1, b=2, args=(3,4,5)',fs=11,tc='#0369a1'),
        box(285,104,235,44,'#dcfce7','#16a34a',label='func(1,2, x=10,y=20)\nkwargs={"x":10,"y":20}',fs=11,tc='#15803d'),
        lbl(270,162,'Замыкания (closures):',12,'#334155'),
        box(20,174,500,56,'#ede9fe','#7c3aed',label='def make_adder(n):\n    def add(x): return x + n  # n захвачена из внешней области!\n    return add\nadd5 = make_adder(5);  add5(3)  →  8',fs=11,tc='#4c1d95',rx=8),
    ]
    return svg(540, 244, ''.join(parts))


def d_set_ops():
    parts = [
        lbl(270,18,'Множество (set): свойства и операции',14,'#1e293b'),
        box(20,36,155,44,'#e0f2fe','#0284c7',label='set() / {1,2,3}\nНет дубликатов!',fs=12,tc='#0369a1'),
        box(193,36,155,44,'#dcfce7','#16a34a',label='O(1): x in s\nO(1): s.add(x)',fs=12,tc='#15803d'),
        box(366,36,155,44,'#fef9c3','#ca8a04',label='frozenset()\nнеизменяемое',fs=12,tc='#854d0e'),
        box(20,96,155,44,'#ede9fe','#7c3aed',label='s1 | s2  объединение',fs=12,tc='#4c1d95'),
        box(193,96,155,44,'#fee2e2','#dc2626',label='s1 & s2  пересечение',fs=12,tc='#991b1b'),
        box(366,96,155,44,'#fff7ed','#ea580c',label='s1 - s2  разность',fs=12,tc='#9a3412'),
        box(20,156,500,44,'#f8fafc','#e2e8f0',label='Уникальные: list(set([1,1,2,2,3])) → [1,2,3]\nПроверка: 5 in {1,3,5,7} → True  (мгновенно, хеш!)',fs=11,tc='#334155',rx=7),
    ]
    return svg(540, 214, ''.join(parts))


def d_dict_methods():
    parts = [
        lbl(270,18,'Методы словаря: главные операции',14,'#1e293b'),
        box(20,36,235,34,'#e0f2fe','#0284c7',7,'#0369a1','d.get(key, default) - без KeyError',11),
        box(275,36,245,34,'#dcfce7','#16a34a',7,'#15803d','d.setdefault(k,v) - добавить если нет',11),
        box(20,78,235,34,'#fef9c3','#ca8a04',7,'#854d0e','d.update({k:v}) - обновить/добавить',11),
        box(275,78,245,34,'#ede9fe','#7c3aed',7,'#4c1d95','d.pop(k, default) - удалить и вернуть',11),
        box(20,120,235,34,'#fee2e2','#dc2626',7,'#991b1b','d.items() - пары (ключ, значение)',11),
        box(275,120,245,34,'#fff7ed','#ea580c',7,'#9a3412','d.keys() / d.values()',11),
        box(20,162,500,36,'#1e293b','#0f172a',6,'#94a3b8','merged = d1 | d2  (Python 3.9+)  |  d1 |= d2',11),
        box(20,206,500,28,'#f1f5f9','#94a3b8',5,'#334155','for k,v in d.items(): print(k, v) - перебор пар',11),
    ]
    return svg(540, 246, ''.join(parts))


def d_dict_comp():
    parts = [
        lbl(270,18,'Dict comprehension: анатомия',14,'#1e293b'),
        box(20,36,500,40,'#ede9fe','#7c3aed',label='{ключ: значение  for переменная in итерируемое  if условие}',fs=13,tc='#4c1d95',rx=8),
        lbl(270,90,'Примеры:',12,'#334155'),
        box(20,102,235,36,'#e0f2fe','#0284c7',label='{x: x**2 for x in range(5)}\n→ {0:0, 1:1, 2:4, 3:9, 4:16}',fs=11,tc='#0369a1'),
        box(285,102,235,36,'#dcfce7','#16a34a',label='{w: len(w) for w in words}\n→ {"abc":3, "hi":2}',fs=11,tc='#15803d'),
        box(20,146,235,36,'#fef9c3','#ca8a04',label='{k:v for k,v in d.items() if v>0}\n→ только положительные',fs=11,tc='#854d0e'),
        box(285,146,235,36,'#fee2e2','#dc2626',label='{v:k for k,v in d.items()}\n→ инверсия словаря',fs=11,tc='#991b1b'),
    ]
    return svg(540, 196, ''.join(parts))


def d_selection_sort():
    a0=[64,25,12,22,11]; a1=[11,25,12,22,64]; a2=[11,12,25,22,64]
    parts = [lbl(260,18,'Сортировка выбором: O(n²)',14,'#1e293b')]
    for i,v in enumerate(a0):
        parts.append(box(20+i*60,36,56,36,'#e0f2fe','#0284c7',label=str(v),fs=16,tc='#0369a1'))
    parts.append(lbl(260,82,'Проход 1: найти минимум (11) → поменять с позицией 0',11,'#475569'))
    for i,v in enumerate(a1):
        f='#dcfce7' if i==0 else '#e0f2fe'; s='#16a34a' if i==0 else '#0284c7'
        parts.append(box(20+i*60,92,56,36,f,s,label=str(v),fs=16,tc=('#15803d' if i==0 else '#0369a1')))
    parts.append(lbl(260,138,'Проход 2: найти минимум оставшихся (12) → позиция 1',11,'#475569'))
    for i,v in enumerate(a2):
        f='#dcfce7' if i<=1 else '#e0f2fe'; s='#16a34a' if i<=1 else '#0284c7'
        parts.append(box(20+i*60,148,56,36,f,s,label=str(v),fs=16,tc=('#15803d' if i<=1 else '#0369a1')))
    parts.append(lbl(260,194,'Итого: n(n-1)/2 сравнений → O(n²)',11,'#64748b'))
    parts.append(box(20,202,480,22,'#fef9c3','#ca8a04',label='Всегда O(n²) — даже для отсортированного массива',fs=11,tc='#854d0e',rx=5))
    return svg(520, 236, ''.join(parts))


def d_insertion_sort():
    a0=[5,2,4,6,1]; a1=[2,5,4,6,1]; a2=[2,4,5,6,1]
    parts = [lbl(260,18,'Сортировка вставками: O(n²) / O(n) лучший случай',14,'#1e293b')]
    for i,v in enumerate(a0):
        parts.append(box(20+i*60,36,56,36,'#e0f2fe','#0284c7',label=str(v),fs=16,tc='#0369a1'))
    parts.append(lbl(260,82,'Шаг 1: берём 2 → вставляем перед 5',11,'#475569'))
    for i,v in enumerate(a1):
        f='#dcfce7' if i<=1 else '#e0f2fe'; s='#16a34a' if i<=1 else '#0284c7'
        parts.append(box(20+i*60,92,56,36,f,s,label=str(v),fs=16))
    parts.append(lbl(260,138,'Шаг 2: берём 4 → вставляем между 2 и 5',11,'#475569'))
    for i,v in enumerate(a2):
        f='#dcfce7' if i<=2 else '#e0f2fe'; s='#16a34a' if i<=2 else '#0284c7'
        parts.append(box(20+i*60,148,56,36,f,s,label=str(v),fs=16))
    parts.append(box(20,196,480,28,'#dcfce7','#16a34a',label='Лучший случай O(n): массив почти отсортирован → минимум сдвигов. Используется в Timsort!',fs=11,tc='#15803d',rx=6))
    return svg(520, 236, ''.join(parts))


def d_timsort():
    parts = [
        lbl(270,18,'Timsort — сортировка Python: O(n log n)',14,'#1e293b'),
        box(20,36,500,40,'#1e293b','#0f172a',label='Timsort = Merge Sort + Insertion Sort  (Тим Питерс, 2002)',fs=13,tc='#e2e8f0',rx=8),
        lbl(270,90,'Шаг 1: разбить массив на «run» — уже отсортированные куски (≥32 элем.)',11,'#334155'),
    ]
    clrs=[('#e0f2fe','#0284c7'),('#dcfce7','#16a34a'),('#fef9c3','#ca8a04'),('#ede9fe','#7c3aed'),('#fee2e2','#dc2626'),('#fff7ed','#ea580c')]
    for i,(f,s) in enumerate(clrs):
        parts.append(box(20+i*86,102,82,34,f,s,label=f'run {i+1}',fs=12))
    parts += [
        lbl(270,148,'Шаг 2: слить runs методом merge sort',11,'#334155'),
        box(20,158,500,44,'#dcfce7','#16a34a',label='Гарантии Timsort:\nO(n) для почти отсортированных | O(n log n) в худшем случае | Стабильная',fs=11,tc='#15803d',rx=7),
        lbl(270,218,'list.sort() и sorted() в Python всегда используют Timsort',11,'#059669'),
    ]
    return svg(540, 232, ''.join(parts))


def d_recursion2():
    parts = [
        lbl(260,18,'Рекурсия: базовый случай и индуктивный шаг',14,'#1e293b'),
        box(160,36,200,40,'#e0f2fe','#0284c7',label='fib(5)  Вызов',fs=13,tc='#0369a1'),
        arr(260,76,260,114),
        box(160,114,200,36,'#ddd6fe','#7c3aed',label='fib(4) + fib(3)',fs=12,tc='#4c1d95'),
        arr(260,150,260,186),
        box(160,186,200,36,'#c4b5fd','#6d28d9',label='fib(3)+fib(2)  |  fib(2)+fib(1)',fs=11,tc='#3730a3'),
        arr(260,222,260,258),
        box(160,258,200,36,'#a78bfa','#6d28d9',label='fib(2)+fib(1)  |  fib(1)  |  fib(0)+fib(1)',fs=11,tc='#2e1065'),
        box(80,296,170,36,'#dcfce7','#16a34a',label='fib(1)=1  fib(0)=0',fs=12,tc='#15803d'),
        box(270,296,170,36,'#dcfce7','#16a34a',label='БАЗА — возвращаем',fs=13,tc='#15803d'),
        box(20,36,130,44,'#fee2e2','#dc2626',label='Без базы:\nbесконечность!',fs=11,tc='#991b1b'),
        lbl(75,88,'RecursionError',10,'#dc2626'),
    ]
    return svg(520, 346, ''.join(parts))


def d_file_io():
    parts = [
        lbl(270,18,'Файловый ввод-вывод: open() и режимы',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='with open("file.txt", mode, encoding="utf-8") as f:',fs=13,tc='#94a3b8',rx=7),
        box(20,90,105,34,'#dcfce7','#16a34a',label='"r"\nчтение',fs=11,tc='#15803d'),
        box(133,90,105,34,'#e0f2fe','#0284c7',label='"w"\nзапись',fs=11,tc='#0369a1'),
        box(246,90,105,34,'#fef9c3','#ca8a04',label='"a"\nдобавить',fs=11,tc='#854d0e'),
        box(359,90,75,34,'#ede9fe','#7c3aed',label='"rb"\nбинарный',fs=11,tc='#4c1d95'),
        box(442,90,78,34,'#fee2e2','#dc2626',label='"r+"\nчит+зап',fs=11,tc='#991b1b'),
        box(20,134,235,56,'#f0fdf4','#15803d',label='f.read()  → вся строка\nf.readlines()  → список строк\nfor line in f:  → построчно',fs=11,tc='#15803d',rx=6),
        box(285,134,235,56,'#eff6ff','#0284c7',label='f.write("текст")\nf.writelines(lst)\nprint("...", file=f)',fs=11,tc='#0369a1',rx=6),
        box(20,198,500,22,'#fff7ed','#ea580c',label='with — гарантирует закрытие файла даже при ошибке (контекстный менеджер)',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 232, ''.join(parts))


def d_modules():
    parts = [
        lbl(270,18,'Модули и пакеты Python',14,'#1e293b'),
        box(20,36,155,40,'#e0f2fe','#0284c7',label='import math',fs=13,tc='#0369a1'),
        box(193,36,155,40,'#dcfce7','#16a34a',label='from math import sqrt',fs=13,tc='#15803d'),
        box(366,36,155,40,'#ede9fe','#7c3aed',label='import numpy as np',fs=13,tc='#4c1d95'),
        box(20,90,500,44,'#f8fafc','#e2e8f0',label='sys.path: [текущий каталог] → [stdlib] → [site-packages pip]\nPython ищет модуль именно в таком порядке',fs=11,tc='#334155',rx=7),
        lbl(270,148,'Структура пакета:',12,'#334155'),
        box(20,158,235,56,'#fef9c3','#ca8a04',label='mypackage/\n  __init__.py\n  module_a.py\n  module_b.py',fs=11,tc='#854d0e',rx=6),
        box(285,158,235,56,'#dcfce7','#16a34a',label='from mypackage import module_a\nfrom mypackage.module_a import func\nif __name__ == "__main__": ...',fs=11,tc='#15803d',rx=6),
    ]
    return svg(540, 228, ''.join(parts))


def d_generators():
    parts = [
        lbl(270,18,'Генераторы: yield — ленивые вычисления',14,'#1e293b'),
        box(20,36,235,56,'#fee2e2','#dc2626',label='Список: хранит ВСЁ в памяти\n[x**2 for x in range(1000000)]\n→ 8 МБ RAM',fs=11,tc='#991b1b',rx=7),
        box(285,36,235,56,'#dcfce7','#16a34a',label='Генератор: выдаёт по одному\n(x**2 for x in range(1000000))\n→ ~100 байт RAM',fs=11,tc='#15803d',rx=7),
        lbl(270,106,'yield превращает функцию в генератор:',12,'#334155'),
        box(20,118,500,60,'#1e293b','#0f172a',label='def squares(n):\n    for i in range(n):\n        yield i**2          # пауза, вернуть значение\n# next() → следующее значение | for x in squares(5): — перебрать все',fs=11,tc='#94a3b8',rx=7),
        box(20,186,235,40,'#ede9fe','#7c3aed',label='yield — пауза и возврат\nnext() — возобновить',fs=11,tc='#4c1d95'),
        box(285,186,235,40,'#fef9c3','#ca8a04',label='yield from iterable\n→ делегировать другому gen.',fs=11,tc='#854d0e'),
    ]
    return svg(540, 240, ''.join(parts))


def d_decorator_params():
    parts = [
        lbl(270,18,'Декоратор с параметрами: фабрика декораторов',14,'#1e293b'),
        box(20,36,500,70,'#1e293b','#0f172a',label='def repeat(n):           # фабрика декораторов\n    def decorator(func):  # сам декоратор\n        def wrapper(*a,**kw):\n            for _ in range(n): func(*a,**kw)\n        return wrapper\n    return decorator',fs=11,tc='#94a3b8',rx=7),
        lbl(270,120,'Использование:',12,'#334155'),
        box(20,132,235,44,'#ede9fe','#7c3aed',label='@repeat(3)\ndef say_hi(): print("Привет!")\nsay_hi()  # "Привет!" × 3',fs=11,tc='#4c1d95',rx=6),
        box(285,132,235,44,'#e0f2fe','#0284c7',label='functools.wraps(func)\n→ сохраняет __name__,\n__doc__ оригинала',fs=11,tc='#0369a1',rx=6),
        box(20,184,500,44,'#dcfce7','#16a34a',label='Стек: @repeat(3) → repeat(3) возвращает decorator → decorator(say_hi) → wrapper\nВложенность: @a @b def f()  ≡  f = a(b(f))',fs=11,tc='#15803d',rx=7),
    ]
    return svg(540, 242, ''.join(parts))


# ─── замена блоков ───────────────────────────────────────────────────────────

END = '</svg></div>'

def replace_block(content, old_h, new_h, new_svg):
    idx = content.find(old_h)
    if idx == -1:
        return None  # не нашли старый блок
    end = content.find(END, idx)
    if end == -1:
        return None
    end += len(END)
    return content[:idx] + f'\n{new_h}\n{new_svg}\n' + content[end:]


PATCHES = [
    ([2,28],  '<h3>Python: workflow diagram</h3>',    '<h3>Python: от кода до запуска</h3>',          d_install),
    ([46],    '<h3>input() and type conversion</h3>', '<h3>input() и преобразование типов</h3>',      d_input),
    ([47],    '<h3>How to read traceback</h3>',       '<h3>Как читать traceback</h3>',                d_traceback),
    ([6,48],  '<h3>Boolean operators truth table</h3>','<h3>Логические операторы: таблица истинности</h3>', d_bool),
    ([49],    '<h3>Explicit and implicit type conversion</h3>','<h3>Явное и неявное преобразование</h3>', d_typeconv),
    ([7],     '<h3>Common Python pitfalls</h3>',      '<h3>Частые ловушки Python</h3>',               d_pitfalls),
    ([53],    '<h3>Binary search O(log n)</h3>',      '<h3>Бинарный поиск O(log n)</h3>',             d_binary_search),
    ([14],    '<h3>*args **kwargs and closures</h3>', '<h3>*args, **kwargs и замыкания</h3>',          d_args_kwargs),
    ([18],    '<h3>Set operations diagram</h3>',      '<h3>Операции с множествами (set)</h3>',         d_set_ops),
    ([182],   '<h3>Dict methods diagram</h3>',        '<h3>Методы словаря</h3>',                      d_dict_methods),
    ([183],   '<h3>Dict comprehension anatomy</h3>',  '<h3>Dict comprehension: анатомия</h3>',        d_dict_comp),
    ([22],    '<h3>Selection sort diagram</h3>',      '<h3>Сортировка выбором</h3>',                   d_selection_sort),
    ([23],    '<h3>Insertion sort diagram</h3>',      '<h3>Сортировка вставками</h3>',                 d_insertion_sort),
    ([24],    '<h3>Timsort: how Python sorts</h3>',   '<h3>Timsort: как сортирует Python</h3>',       d_timsort),
    ([25],    '<h3>Recursion call tree</h3>',          '<h3>Дерево рекурсивных вызовов</h3>',          d_recursion2),
    ([20,43], '<h3>File IO modes diagram</h3>',        '<h3>Файловый ввод-вывод</h3>',                d_file_io),
    ([45],    '<h3>Modules and packages</h3>',         '<h3>Модули и пакеты Python</h3>',             d_modules),
    ([57],    '<h3>Generators and yield</h3>',          '<h3>Генераторы и yield</h3>',                d_generators),
    ([184],   '<h3>Decorator with parameters</h3>',    '<h3>Декоратор с параметрами</h3>',            d_decorator_params),
]

updated = skipped = 0
for ids, old_h, new_h, fn in PATCHES:
    new_svg = fn()
    for lid in ids:
        try:
            lesson = TheoryLesson.objects.get(id=lid)
        except TheoryLesson.DoesNotExist:
            print(f'[MISS] id={lid}'); continue
        new_content = replace_block(lesson.content, old_h, new_h, new_svg)
        if new_content is None:
            print(f'[SKIP] id={lid} — старый блок не найден')
            skipped += 1; continue
        lesson.content = new_content
        lesson.save()
        print(f'[OK]   id={lid} {lesson.title!r}')
        updated += 1

print(f'\nFix3: исправлено {updated}, пропущено {skipped}')
