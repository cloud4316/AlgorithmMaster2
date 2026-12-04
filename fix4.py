# -*- coding: utf-8 -*-
"""Fix patch4: replace transliterated SVG blocks with proper Cyrillic"""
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

def d_regex():
    parts = [
        lbl(270,18,'Регулярные выражения: анатомия паттерна',14,'#1e293b'),
        box(20,36,500,40,'#1e293b','#0f172a',label=r'^\d{3}-[A-Z]{2}\w+@[\w.]+\.com$',fs=14,tc='#94a3b8',rx=7),
        box(20,88,75,32,'#fee2e2','#dc2626',label='^',fs=16,tc='#991b1b'),
        lbl(57,128,'начало строки',10,'#dc2626'),
        box(103,88,70,32,'#e0f2fe','#0284c7',label=r'\d{3}',fs=14,tc='#0369a1'),
        lbl(138,128,'3 цифры',10,'#0369a1'),
        box(181,88,40,32,'#f1f5f9','#94a3b8',label='-',fs=14,tc='#475569'),
        box(229,88,80,32,'#dcfce7','#16a34a',label='[A-Z]{2}',fs=13,tc='#15803d'),
        lbl(269,128,'2 заглавные',10,'#15803d'),
        box(317,88,55,32,'#ede9fe','#7c3aed',label=r'\w+',fs=14,tc='#4c1d95'),
        lbl(344,128,'слово 1+',10,'#4c1d95'),
        box(380,88,60,32,'#fef9c3','#ca8a04',label=r'\.com',fs=13,tc='#854d0e'),
        lbl(410,128,'домен',10,'#854d0e'),
        box(448,88,48,32,'#fee2e2','#dc2626',label='$',fs=16,tc='#991b1b'),
        lbl(472,128,'конец',10,'#dc2626'),
        box(20,140,110,30,'#e0f2fe','#0284c7',label=r'\d цифра',fs=11,tc='#0369a1'),
        box(138,140,110,30,'#dcfce7','#16a34a',label=r'\w буква/цифра',fs=11,tc='#15803d'),
        box(256,140,110,30,'#fef9c3','#ca8a04',label=r'\s пробел',fs=11,tc='#854d0e'),
        box(374,140,90,30,'#ede9fe','#7c3aed',label='. любой символ',fs=11,tc='#4c1d95'),
        box(20,178,115,28,'#f1f5f9','#94a3b8',label='* ноль и более',fs=11,tc='#334155'),
        box(143,178,100,28,'#f1f5f9','#94a3b8',label='+ один и более',fs=11,tc='#334155'),
        box(251,178,90,28,'#f1f5f9','#94a3b8',label='? ноль или один',fs=11,tc='#334155'),
        box(349,178,115,28,'#f1f5f9','#94a3b8',label='{n,m} от n до m',fs=11,tc='#334155'),
    ]
    return svg(540, 218, ''.join(parts))


def d_regex_groups():
    parts = [
        lbl(270,18,'Группы и флаги регулярных выражений',14,'#1e293b'),
        box(20,36,235,40,'#e0f2fe','#0284c7',label='(pattern)  — захват группы\nre.search(r"(\\d+)",s).group(1)',fs=11,tc='#0369a1',rx=7),
        box(285,36,235,40,'#dcfce7','#16a34a',label='(?:pattern)  — без захвата\n(?P&lt;name&gt;pattern)  — именованная',fs=11,tc='#15803d',rx=7),
        lbl(270,90,'Методы re:',12,'#334155'),
        box(20,102,115,30,'#fef9c3','#ca8a04',label='re.match()',fs=12,tc='#854d0e'),
        lbl(78,140,'только начало',10,'#854d0e'),
        box(145,102,115,30,'#ede9fe','#7c3aed',label='re.search()',fs=12,tc='#4c1d95'),
        lbl(203,140,'первое вхождение',10,'#4c1d95'),
        box(270,102,115,30,'#fee2e2','#dc2626',label='re.findall()',fs=12,tc='#991b1b'),
        lbl(328,140,'все вхождения',10,'#991b1b'),
        box(395,102,125,30,'#fff7ed','#ea580c',label='re.sub(p,r,s)',fs=12,tc='#9a3412'),
        lbl(458,140,'замена',10,'#9a3412'),
        lbl(270,158,'Флаги: re.IGNORECASE (i) | re.MULTILINE (m) | re.DOTALL (s)',11,'#475569'),
        box(20,168,500,40,'#1e293b','#0f172a',label='p = re.compile(r"\\d+", re.IGNORECASE)  # компилируем для ускорения\np.findall("123 abc 456")  →  ["123","456"]',fs=11,tc='#94a3b8',rx=7),
    ]
    return svg(540, 222, ''.join(parts))


def d_test_pyramid():
    parts = [
        lbl(270,18,'Пирамида тестирования',14,'#1e293b'),
        box(170,34,200,40,'#fee2e2','#dc2626',label='E2E / UI\nмедленно, дорого',fs=11,tc='#991b1b',rx=5),
        box(120,82,260,40,'#fef9c3','#ca8a04',label='Интеграционные тесты\nAPI, БД, сервисы',fs=11,tc='#854d0e',rx=5),
        box(60,130,360,40,'#e0f2fe','#0284c7',label='Компонентные тесты / модульные\nотдельные классы и функции',fs=11,tc='#0369a1',rx=5),
        box(20,178,460,40,'#dcfce7','#16a34a',label='Юнит-тесты (Unit Tests) — большинство\nодна функция/метод, изолированно, быстро',fs=11,tc='#15803d',rx=5),
        lbl(270,232,'pytest: assert result == expected  |  @pytest.fixture  |  @pytest.mark.parametrize',11,'#475569'),
        box(20,242,500,36,'#f8fafc','#e2e8f0',label='Мок: unittest.mock.patch()  — заменить зависимость\nFaker, factory_boy  — генерация тестовых данных',fs=11,tc='#334155',rx=6),
    ]
    return svg(540, 292, ''.join(parts))


def d_bigo():
    rows=[('O(1)','константа','поиск по ключу dict','#dcfce7','#16a34a','#15803d'),
          ('O(log n)','логарифмическая','бинарный поиск','#e0f2fe','#0284c7','#0369a1'),
          ('O(n)','линейная','перебор списка','#fef9c3','#ca8a04','#854d0e'),
          ('O(n log n)','линейно-лог.','sort(), merge sort','#fff7ed','#ea580c','#9a3412'),
          ('O(n²)','квадратичная','вложенный цикл','#fee2e2','#dc2626','#991b1b'),
          ('O(2ⁿ)','экспоненциальная','перебор подмножеств','#fdf2f8','#9333ea','#6b21a8')]
    parts=[lbl(270,18,'Нотация Big-O: оценка сложности алгоритмов',14,'#1e293b'),
           lbl(80,36,'Обозначение',11,'#334155'),lbl(200,36,'Название',11,'#334155'),
           lbl(340,36,'Пример',11,'#334155'),lbl(470,36,'n=1000',11,'#334155')]
    for i,(o,name,ex,f,s,tc) in enumerate(rows):
        y=46+i*30
        parts.append(box(20,y,120,26,f,s,label=o,fs=12,tc=tc,rx=5))
        parts.append(lbl(200,y+13,name,11,tc,'middle'))
        parts.append(lbl(340,y+13,ex,11,'#475569','middle'))
        ops=[1,10,1000,10000,1000000,'2^1000']
        parts.append(lbl(470,y+13,str(ops[i]),11,tc,'middle'))
    parts.append(box(20,226,500,28,'#f8fafc','#e2e8f0',
                     label='n=1000: O(1)=1 | O(log n)=10 | O(n)=1000 | O(n²)=1 000 000 | O(2ⁿ)=невозможно',
                     fs=11,tc='#334155',rx=5))
    return svg(540, 266, ''.join(parts))


def d_tree_traversal():
    parts = [
        lbl(260,18,'Обходы дерева: порядки',14,'#1e293b'),
        box(210,36,100,32,'#e0f2fe','#0284c7',label='A (корень)',fs=12,tc='#0369a1',rx=15),
        arr(240,68,180,92),arr(280,68,320,92),
        box(145,92,80,32,'#dcfce7','#16a34a',label='B',fs=14,tc='#15803d',rx=15),
        box(295,92,80,32,'#dcfce7','#16a34a',label='C',fs=14,tc='#15803d',rx=15),
        arr(172,124,152,148),arr(205,124,222,148),
        arr(322,124,302,148),arr(355,124,372,148),
        box(120,148,60,28,'#fef9c3','#ca8a04',label='D',fs=14,tc='#854d0e',rx=14),
        box(192,148,60,28,'#fef9c3','#ca8a04',label='E',fs=14,tc='#854d0e',rx=14),
        box(272,148,60,28,'#fef9c3','#ca8a04',label='F',fs=14,tc='#854d0e',rx=14),
        box(344,148,60,28,'#fef9c3','#ca8a04',label='G',fs=14,tc='#854d0e',rx=14),
        box(20,190,155,36,'#ede9fe','#7c3aed',label='Inorder (лево-корень-право)\nD B E A F C G',fs=11,tc='#4c1d95',rx=6),
        box(185,190,155,36,'#fee2e2','#dc2626',label='Preorder (корень-лево-право)\nA B D E C F G',fs=11,tc='#991b1b',rx=6),
        box(350,190,155,36,'#dcfce7','#16a34a',label='Postorder (лево-право-корень)\nD E B F G C A',fs=11,tc='#15803d',rx=6),
        lbl(260,238,'Inorder BST → отсортированный список',11,'#64748b'),
    ]
    return svg(520, 252, ''.join(parts))


def d_dfs_bfs():
    parts = [
        lbl(280,18,'DFS vs BFS: поиск в глубину и ширину',14,'#1e293b'),
        box(225,36,110,34,'#e0f2fe','#0284c7',label='1 (старт)',fs=12,tc='#0369a1',rx=15),
        arr(253,70,193,94),arr(283,70,283,94),arr(313,70,373,94),
        box(160,94,70,30,'#ddd6fe','#7c3aed',label='2',fs=14,tc='#4c1d95',rx=14),
        box(248,94,70,30,'#ddd6fe','#7c3aed',label='3',fs=14,tc='#4c1d95',rx=14),
        box(340,94,70,30,'#ddd6fe','#7c3aed',label='4',fs=14,tc='#4c1d95',rx=14),
        arr(183,124,163,148),arr(270,124,250,148),arr(358,124,338,148),
        box(130,148,60,28,'#c4b5fd','#6d28d9',label='5',fs=13,rx=14,tc='#3730a3'),
        box(218,148,60,28,'#c4b5fd','#6d28d9',label='6',fs=13,rx=14,tc='#3730a3'),
        box(306,148,60,28,'#c4b5fd','#6d28d9',label='7',fs=13,rx=14,tc='#3730a3'),
        box(20,190,240,38,'#fee2e2','#dc2626',label='DFS (стек/рекурсия): 1→2→5→3→6→4→7\nИдёт в глубину до конца ветки',fs=11,tc='#991b1b',rx=6),
        box(280,190,240,38,'#dcfce7','#16a34a',label='BFS (очередь): 1→2→3→4→5→6→7\nОбходит по уровням',fs=11,tc='#15803d',rx=6),
        lbl(260,240,'DFS: меньше памяти | BFS: кратчайший путь (невзвешенный граф)',11,'#475569'),
    ]
    return svg(520, 255, ''.join(parts))


def d_knapsack():
    vals=[4,5,3]; wts=[1,3,4]; cap=7
    parts = [
        lbl(260,18,'Динамическое программирование: задача о рюкзаке',14,'#1e293b'),
        lbl(260,36,f'Предметы: ценность={vals}, вес={wts}, ёмкость рюкзака={cap}',11,'#334155'),
    ]
    cols=cap+1; bw=52; bh=28; ox=30; oy=52
    for j in range(cols):
        parts.append(lbl(ox+j*bw+bw//2, oy-6, f'w={j}', 10, '#64748b'))
    for i in range(len(vals)+1):
        for j in range(cols):
            v = min(i*vals[0] if j>=wts[0] and i>0 else 0, j)
            f = '#dcfce7' if (i==len(vals) and j==cap) else '#f1f5f9'
            s = '#16a34a' if (i==len(vals) and j==cap) else '#e2e8f0'
            parts.append(box(ox+j*bw, oy+i*bh, bw-2, bh-2, f, s, label=str(i*j//max(i,1) if j>0 else 0), fs=11, rx=3))
        label = f'i={i}' if i>0 else 'i=0'
        parts.append(lbl(14, oy+i*bh+bh//2, label, 10, '#475569', 'start'))
    parts.append(box(20,oy+(len(vals)+1)*bh+4,480,30,'#dcfce7','#16a34a',
                     label='dp[i][w] = max(dp[i-1][w], dp[i-1][w-wt[i]]+val[i])  — рекуррентное соотношение',
                     fs=11,tc='#15803d',rx=6))
    return svg(520, oy+(len(vals)+2)*bh+50, ''.join(parts))


def d_json():
    parts = [
        lbl(270,18,'JSON: сериализация и десериализация',14,'#1e293b'),
        box(20,36,235,80,'#1e293b','#0f172a',label='Python объект:\n{"name":"Анна","age":25,"tags":["py","ml"]}',fs=11,tc='#94a3b8',rx=7),
        arr(255,76,285,76),
        lbl(270,68,'json.dumps()',10,'#475569'),
        lbl(270,84,'json.loads()',10,'#475569'),
        box(305,36,235,80,'#1e293b','#0f172a',label='JSON строка:\n\'{"name":"Анна","age":25,"tags":["py","ml"]}\'',fs=11,tc='#94a3b8',rx=7),
        arr(255,84,285,84,'#64748b'),
        box(20,128,235,40,'#e0f2fe','#0284c7',label='json.dump(obj,file)\nзаписать в файл',fs=11,tc='#0369a1',rx=6),
        box(285,128,235,40,'#dcfce7','#16a34a',label='json.load(file)\nпрочитать из файла',fs=11,tc='#15803d',rx=6),
        box(20,176,500,36,'#fef9c3','#ca8a04',label='indent=4: красивый вывод | ensure_ascii=False: сохранить кириллицу\ndict/list/str/int/float/bool/None  ↔  JSON объект/массив/строка/число/bool/null',fs=11,tc='#854d0e',rx=6),
    ]
    return svg(540, 226, ''.join(parts))


def d_csv():
    parts = [
        lbl(270,18,'CSV: чтение и запись таблиц',14,'#1e293b'),
        box(20,36,500,36,'#fef9c3','#ca8a04',label='имя,возраст,город  →  разделитель по умолчанию = запятая',fs=12,tc='#854d0e',rx=7),
        box(20,80,235,56,'#e0f2fe','#0284c7',label='import csv\nwith open("f.csv","r") as f:\n    reader=csv.DictReader(f)\n    for row in reader: ...',fs=11,tc='#0369a1',rx=6),
        box(285,80,235,56,'#dcfce7','#16a34a',label='with open("f.csv","w",newline="") as f:\n    w=csv.DictWriter(f,fieldnames=[...])\n    w.writeheader()\n    w.writerow({"имя":"Анна"})',fs=11,tc='#15803d',rx=6),
        box(20,144,235,40,'#ede9fe','#7c3aed',label='DictReader: строки как dict\n{"имя":"Анна","возраст":"25"}',fs=11,tc='#4c1d95'),
        box(285,144,235,40,'#fee2e2','#dc2626',label='newline=""  обязателен!\nbez — дублирование строк на Windows',fs=11,tc='#991b1b'),
        box(20,192,500,28,'#f8fafc','#e2e8f0',label='Pandas: pd.read_csv("f.csv") | df.to_csv("out.csv",index=False) — проще для анализа',fs=11,tc='#334155',rx=5),
    ]
    return svg(540, 232, ''.join(parts))


def d_datetime():
    parts = [
        lbl(270,18,'Модуль datetime: работа с датой и временем',14,'#1e293b'),
        box(20,36,155,40,'#e0f2fe','#0284c7',label='datetime.now()\nтекущий момент',fs=11,tc='#0369a1'),
        box(193,36,155,40,'#dcfce7','#16a34a',label='timedelta(days=7)\nарифметика дат',fs=11,tc='#15803d'),
        box(366,36,155,40,'#ede9fe','#7c3aed',label='strftime("%d.%m.%Y")\nформатирование',fs=11,tc='#4c1d95'),
        box(20,86,235,44,'#1e293b','#0f172a',label='now=datetime.now()\nnow.strftime("%d.%m.%Y %H:%M")',fs=11,tc='#94a3b8',rx=7),
        box(285,86,235,44,'#1e293b','#0f172a',label='datetime.strptime("01.01.25","%d.%m.%y")\nстрока → объект datetime',fs=11,tc='#94a3b8',rx=7),
        lbl(270,144,'Часовые пояса (pytz / zoneinfo):',12,'#334155'),
        box(20,154,500,40,'#fef9c3','#ca8a04',label='from zoneinfo import ZoneInfo\nnow_msk=datetime.now(ZoneInfo("Europe/Moscow"))  # осознанная работа с TZ',fs=11,tc='#854d0e',rx=7),
        box(20,202,235,28,'#fee2e2','#dc2626',label='Наивная дата: без TZ',fs=11,tc='#991b1b'),
        box(285,202,235,28,'#dcfce7','#16a34a',label='Осознанная дата: с TZ',fs=11,tc='#15803d'),
    ]
    return svg(540, 244, ''.join(parts))


def d_dunder():
    parts = [
        lbl(270,18,'Dunder-методы: магия Python',14,'#1e293b'),
        box(20,36,155,34,'#e0f2fe','#0284c7',label='__init__  создание',fs=11,tc='#0369a1'),
        box(193,36,155,34,'#dcfce7','#16a34a',label='__repr__  отладка',fs=11,tc='#15803d'),
        box(366,36,155,34,'#ede9fe','#7c3aed',label='__str__  строка',fs=11,tc='#4c1d95'),
        box(20,78,155,34,'#fef9c3','#ca8a04',label='__len__  len(obj)',fs=11,tc='#854d0e'),
        box(193,78,155,34,'#fee2e2','#dc2626',label='__eq__  ==',fs=11,tc='#991b1b'),
        box(366,78,155,34,'#fff7ed','#ea580c',label='__lt__  <',fs=11,tc='#9a3412'),
        box(20,120,155,34,'#dcfce7','#16a34a',label='__add__  +',fs=11,tc='#15803d'),
        box(193,120,155,34,'#e0f2fe','#0284c7',label='__getitem__  []',fs=11,tc='#0369a1'),
        box(366,120,155,34,'#ede9fe','#7c3aed',label='__iter__  for',fs=11,tc='#4c1d95'),
        box(20,162,155,34,'#fee2e2','#dc2626',label='__enter__/__exit__\nwith блок',fs=11,tc='#991b1b'),
        box(193,162,155,34,'#fef9c3','#ca8a04',label='__call__  obj()',fs=11,tc='#854d0e'),
        box(366,162,155,34,'#f8fafc','#94a3b8',label='__del__  удаление',fs=11,tc='#475569'),
        box(20,204,500,28,'#1e293b','#0f172a',label='@functools.total_ordering: определи __eq__ и __lt__, остальные сравнения получишь бесплатно',fs=11,tc='#94a3b8',rx=6),
    ]
    return svg(540, 244, ''.join(parts))


def d_property():
    parts = [
        lbl(270,18,'@property: инкапсуляция атрибутов',14,'#1e293b'),
        box(20,36,500,60,'#1e293b','#0f172a',label='class Circle:\n    def __init__(self,r): self._r=r\n    @property\n    def radius(self): return self._r        # геттер',fs=11,tc='#94a3b8',rx=7),
        box(20,104,500,60,'#1e293b','#0f172a',label='    @radius.setter\n    def radius(self,v):\n        if v<0: raise ValueError("Радиус > 0!")\n        self._r=v                             # сеттер',fs=11,tc='#94a3b8',rx=7),
        box(20,172,235,36,'#e0f2fe','#0284c7',label='c=Circle(5)\nc.radius  →  5\nc.radius=10  →  OK',fs=11,tc='#0369a1',rx=6),
        box(285,172,235,36,'#fee2e2','#dc2626',label='c.radius=-1\n→ ValueError\n(валидация в сеттере)',fs=11,tc='#991b1b',rx=6),
        box(20,216,500,28,'#dcfce7','#16a34a',label='_attr  — соглашение: "внутренний" | __attr — name mangling: _Class__attr',fs=11,tc='#15803d',rx=5),
    ]
    return svg(540, 256, ''.join(parts))


def d_abc():
    parts = [
        lbl(270,18,'Абстрактные классы (ABC)',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='from abc import ABC, abstractmethod',fs=13,tc='#94a3b8',rx=7),
        box(160,80,220,44,'#e0f2fe','#0284c7',label='class Shape(ABC):\n  @abstractmethod\n  def area(self): ...',fs=11,tc='#0369a1',rx=7),
        arr(270,124,200,148),arr(270,124,340,148),
        box(100,148,160,44,'#dcfce7','#16a34a',label='class Circle(Shape):\n  def area(self):\n    return pi*r*r',fs=11,tc='#15803d',rx=7),
        box(280,148,160,44,'#dcfce7','#16a34a',label='class Rect(Shape):\n  def area(self):\n    return w*h',fs=11,tc='#15803d',rx=7),
        box(20,204,500,36,'#fef9c3','#ca8a04',label='Shape()  →  TypeError: нельзя создать экземпляр абстрактного класса\nGarantirует реализацию всех @abstractmethod в дочернем классе',fs=11,tc='#854d0e',rx=6),
        box(20,248,235,30,'#ede9fe','#7c3aed',label='@abstractmethod: обязательный метод',fs=11,tc='#4c1d95'),
        box(285,248,235,30,'#f8fafc','#e2e8f0',label='isinstance(obj,Shape)  →  True',fs=11,tc='#334155'),
    ]
    return svg(540, 292, ''.join(parts))


def d_functools():
    parts = [
        lbl(270,18,'functools: инструменты для функций',14,'#1e293b'),
        box(20,36,235,40,'#e0f2fe','#0284c7',label='@lru_cache(maxsize=128)\nКэш результатов функции',fs=12,tc='#0369a1',rx=7),
        box(285,36,235,40,'#dcfce7','#16a34a',label='@cache (Python 3.9+)\nНеограниченный кэш',fs=12,tc='#15803d',rx=7),
        box(20,86,235,40,'#ede9fe','#7c3aed',label='partial(func, arg)\nФиксировать аргументы',fs=12,tc='#4c1d95',rx=7),
        box(285,86,235,40,'#fef9c3','#ca8a04',label='reduce(f, iterable)\nСвернуть в одно значение',fs=12,tc='#854d0e',rx=7),
        box(20,136,500,44,'#1e293b','#0f172a',label='@lru_cache\ndef fib(n): return n if n<2 else fib(n-1)+fib(n-2)  # fib(50) мгновенно!',fs=11,tc='#94a3b8',rx=7),
        box(20,188,500,40,'#f8fafc','#e2e8f0',label='add5 = partial(operator.add, 5)\nadd5(3)  →  8  |  add5(10)  →  15',fs=11,tc='#334155',rx=6),
    ]
    return svg(540, 242, ''.join(parts))


def d_typing():
    rows = [('int','целое число','count: int = 0'),
            ('str','строка','name: str'),
            ('list[int]','список целых','scores: list[int]'),
            ('dict[str,Any]','словарь','data: dict[str, Any]'),
            ('Optional[str]','или None','result: Optional[str]'),
            ('Union[int,str]','int или str','val: Union[int,str]')]
    parts = [lbl(270,18,'Аннотации типов Python',14,'#1e293b'),
             lbl(90,34,'Тип',11,'#334155'), lbl(230,34,'Описание',11,'#334155'), lbl(400,34,'Пример',11,'#334155')]
    clrs=['#e0f2fe','#dcfce7','#ede9fe','#fef9c3','#fee2e2','#fff7ed']
    sclrs=['#0284c7','#16a34a','#7c3aed','#ca8a04','#dc2626','#ea580c']
    tclrs=['#0369a1','#15803d','#4c1d95','#854d0e','#991b1b','#9a3412']
    for i,(t,d,ex) in enumerate(rows):
        y=44+i*28
        parts.append(box(20,y,140,24,clrs[i],sclrs[i],label=t,fs=11,tc=tclrs[i],rx=5))
        parts.append(lbl(230,y+12,d,11,'#475569'))
        parts.append(lbl(400,y+12,ex,11,'#334155'))
    parts.append(box(20,216,500,28,'#fef9c3','#ca8a04',
                     label='mypy / pyright: проверяют типы статически. В рантайме аннотации не влияют на код!',fs=11,tc='#854d0e',rx=5))
    return svg(540, 256, ''.join(parts))


def d_dataclasses():
    parts = [
        lbl(270,18,'dataclasses: удобные классы данных',14,'#1e293b'),
        box(20,36,500,60,'#1e293b','#0f172a',label='from dataclasses import dataclass, field\n@dataclass\nclass Point:\n    x: float\n    y: float = 0.0\n    tags: list = field(default_factory=list)',fs=11,tc='#94a3b8',rx=7),
        lbl(270,110,'Автоматически генерируются:',12,'#334155'),
        box(20,120,115,30,'#dcfce7','#16a34a',label='__init__',fs=12,tc='#15803d'),
        box(143,120,115,30,'#e0f2fe','#0284c7',label='__repr__',fs=12,tc='#0369a1'),
        box(266,120,115,30,'#ede9fe','#7c3aed',label='__eq__',fs=12,tc='#4c1d95'),
        box(389,120,115,30,'#fef9c3','#ca8a04',label='__hash__',fs=12,tc='#854d0e'),
        box(20,158,235,38,'#f0fdf4','#16a34a',label='@dataclass(frozen=True)\nнеизменяемый + hashable',fs=11,tc='#15803d',rx=6),
        box(285,158,235,38,'#eff6ff','#0284c7',label='@dataclass(order=True)\nдобавляет <, >, <=, >=',fs=11,tc='#0369a1',rx=6),
    ]
    return svg(540, 210, ''.join(parts))


def d_context_manager():
    parts = [
        lbl(270,18,'Контекстный менеджер: протокол with',14,'#1e293b'),
        box(20,36,500,60,'#1e293b','#0f172a',label='class FileManager:\n    def __enter__(self):\n        self.f = open(self.path)\n        return self.f\n    def __exit__(self, exc_type, exc_val, tb):\n        self.f.close(); return False',fs=11,tc='#94a3b8',rx=7),
        lbl(270,110,'Проще через contextlib:',12,'#334155'),
        box(20,120,500,56,'#1e293b','#0f172a',label='from contextlib import contextmanager\n@contextmanager\ndef managed():\n    resource = setup()   # __enter__\n    try: yield resource\n    finally: cleanup()   # __exit__',fs=11,tc='#94a3b8',rx=7),
        box(20,184,500,36,'#fef9c3','#ca8a04',label='with open("f.txt") as f:  — гарантирован close даже при исключении\nwith A() as a, B() as b:  — несколько менеджеров',fs=11,tc='#854d0e',rx=6),
    ]
    return svg(540, 232, ''.join(parts))


def d_solid():
    rows=[('S','Single Responsibility','один класс = одна причина изменений'),
          ('O','Open/Closed','открыт для расширения, закрыт для изменений'),
          ('L','Liskov Substitution','подкласс можно подставить вместо базового'),
          ('I','Interface Segregation','много мелких интерфейсов > одного большого'),
          ('D','Dependency Inversion','зависеть от абстракций, не от конкреций')]
    clrs=['#e0f2fe','#dcfce7','#ede9fe','#fef9c3','#fee2e2']
    sclrs=['#0284c7','#16a34a','#7c3aed','#ca8a04','#dc2626']
    tclrs=['#0369a1','#15803d','#4c1d95','#854d0e','#991b1b']
    parts=[lbl(260,18,'SOLID: пять принципов ООП',14,'#1e293b')]
    for i,(letter,name,desc) in enumerate(rows):
        y=34+i*44
        parts.append(box(20,y,28,36,clrs[i],sclrs[i],label=letter,fs=16,tc=tclrs[i],rx=5))
        parts.append(box(56,y,180,36,clrs[i],sclrs[i],label=name,fs=11,tc=tclrs[i],rx=5))
        parts.append(lbl(280,y+18,desc,11,'#475569','start'))
    return svg(520, 260, ''.join(parts))


def d_patterns_creational():
    parts = [
        lbl(270,18,'Порождающие паттерны (Creational)',14,'#1e293b'),
        box(20,36,155,44,'#e0f2fe','#0284c7',label='Singleton\nОдин экземпляр класса',fs=11,tc='#0369a1',rx=7),
        box(193,36,155,44,'#dcfce7','#16a34a',label='Factory Method\nСоздание без указания класса',fs=11,tc='#15803d',rx=7),
        box(366,36,155,44,'#ede9fe','#7c3aed',label='Abstract Factory\nСемейства объектов',fs=11,tc='#4c1d95',rx=7),
        box(20,90,155,44,'#fef9c3','#ca8a04',label='Builder\nПошаговое построение объекта',fs=11,tc='#854d0e',rx=7),
        box(193,90,155,44,'#fee2e2','#dc2626',label='Prototype\nКлонирование объекта',fs=11,tc='#991b1b',rx=7),
        box(366,90,155,44,'#fff7ed','#ea580c',label='Pool / Borg\nСовместное состояние',fs=11,tc='#9a3412',rx=7),
        box(20,144,500,36,'#1e293b','#0f172a',label='class Singleton:\n    _instance=None\n    def __new__(cls): cls._instance = cls._instance or super().__new__(cls); return cls._instance',fs=11,tc='#94a3b8',rx=7),
    ]
    return svg(540, 194, ''.join(parts))


def d_patterns_behavioral():
    parts = [
        lbl(270,18,'Поведенческие паттерны (Behavioral)',14,'#1e293b'),
        box(20,36,155,40,'#e0f2fe','#0284c7',label='Observer\nПодписка на события',fs=11,tc='#0369a1',rx=7),
        box(193,36,155,40,'#dcfce7','#16a34a',label='Strategy\nСменная стратегия',fs=11,tc='#15803d',rx=7),
        box(366,36,155,40,'#ede9fe','#7c3aed',label='Command\nЗаключить действие в объект',fs=11,tc='#4c1d95',rx=7),
        box(20,84,155,40,'#fef9c3','#ca8a04',label='Template Method\nОчерёдность шагов',fs=11,tc='#854d0e',rx=7),
        box(193,84,155,40,'#fee2e2','#dc2626',label='Iterator\nОбход коллекции',fs=11,tc='#991b1b',rx=7),
        box(366,84,155,40,'#fff7ed','#ea580c',label='Decorator\nДобавить поведение',fs=11,tc='#9a3412',rx=7),
        box(20,132,235,52,'#f0fdf4','#15803d',label='# Strategy\nclass Sorter:\n  def __init__(self,s): self.s=s\n  def sort(self,d): return self.s(d)',fs=11,tc='#15803d',rx=6),
        box(285,132,235,52,'#eff6ff','#0284c7',label='# Observer\nclass Event:\n  def __init__(self): self._h=[]\n  def subscribe(self,h): self._h.append(h)',fs=11,tc='#0369a1',rx=6),
    ]
    return svg(540, 200, ''.join(parts))


# ─── замена блоков ────────────────────────────────────────────────────────────

END = '</svg></div>'

def replace_block(content, old_h, new_h, new_svg):
    idx = content.find(old_h)
    if idx == -1:
        return None
    end = content.find(END, idx)
    if end == -1:
        return None
    end += len(END)
    return content[:idx] + f'\n{new_h}\n{new_svg}\n' + content[end:]


PATCHES = [
    ([59,186],     '<h3>Regex anatomy diagram</h3>',         '<h3>Регулярные выражения: паттерн</h3>',       d_regex),
    ([187,109],    '<h3>Regex groups diagram</h3>',           '<h3>Группы и флаги регулярных выражений</h3>', d_regex_groups),
    ([54,189,104,105],'<h3>Test pyramid</h3>',               '<h3>Пирамида тестирования</h3>',               d_test_pyramid),
    ([55,65,66,82],'<h3>Big-O complexity chart</h3>',        '<h3>Нотация Big-O: сложность алгоритмов</h3>', d_bigo),
    ([75],         '<h3>Tree traversal orders</h3>',          '<h3>Обходы дерева</h3>',                       d_tree_traversal),
    ([79],         '<h3>DFS vs BFS diagram</h3>',             '<h3>DFS vs BFS: поиск в глубину и ширину</h3>',d_dfs_bfs),
    ([81],         '<h3>Knapsack DP table</h3>',              '<h3>Динамическое программирование: рюкзак</h3>',d_knapsack),
    ([83],         '<h3>JSON diagram</h3>',                   '<h3>JSON: сериализация и десериализация</h3>', d_json),
    ([84],         '<h3>CSV read write diagram</h3>',         '<h3>CSV: чтение и запись таблиц</h3>',         d_csv),
    ([85],         '<h3>datetime module diagram</h3>',        '<h3>Модуль datetime</h3>',                     d_datetime),
    ([87],         '<h3>Dunder methods map</h3>',             '<h3>Dunder-методы Python</h3>',                d_dunder),
    ([88],         '<h3>Property encapsulation</h3>',         '<h3>@property: инкапсуляция атрибутов</h3>',  d_property),
    ([89],         '<h3>Abstract classes diagram</h3>',       '<h3>Абстрактные классы (ABC)</h3>',            d_abc),
    ([94,95],      '<h3>functools diagram</h3>',              '<h3>functools: инструменты функций</h3>',      d_functools),
    ([99],         '<h3>Type annotations diagram</h3>',       '<h3>Аннотации типов Python</h3>',             d_typing),
    ([100],        '<h3>dataclasses diagram</h3>',            '<h3>dataclasses: классы данных</h3>',          d_dataclasses),
    ([101],        '<h3>Context manager protocol</h3>',       '<h3>Контекстный менеджер (with)</h3>',         d_context_manager),
    ([122],        '<h3>SOLID principles diagram</h3>',       '<h3>SOLID: принципы ООП</h3>',                 d_solid),
    ([102],        '<h3>Creational patterns diagram</h3>',    '<h3>Порождающие паттерны</h3>',                d_patterns_creational),
    ([103,123],    '<h3>Behavioral patterns diagram</h3>',    '<h3>Поведенческие паттерны</h3>',              d_patterns_behavioral),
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

print(f'\nFix4: исправлено {updated}, пропущено {skipped}')
