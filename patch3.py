# -*- coding: utf-8 -*-
"""Patch 3: basics, types, collections, sorting, files, generators"""
import os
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
    lines = label.split('\n'); lh = fs + 5
    y0 = y + h // 2 - (lh * (len(lines) - 1)) // 2
    spans = ''.join(f'<tspan x="{x+w//2}" dy="{0 if i==0 else lh}">{ln}</tspan>' for i,ln in enumerate(lines))
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            f'<text x="{x+w//2}" y="{y0}" text-anchor="middle" font-size="{fs}" fill="{tc}" dominant-baseline="middle">{spans}</text>')

def lbl(x, y, text, fs=11, color='#475569', anchor='middle'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{fs}" fill="{color}">{text}</text>'

def arr(x1, y1, x2, y2, c='#64748b', m='ah'):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="1.5" marker-end="url(#{m})"/>'


# ─── diagrams ────────────────────────────────────────────────────────────────

def d_install():
    parts = [
        lbl(270, 18, 'Python: ot koda do zapuska', 14, '#1e293b'),
        box(20,36,120,44,'#e0f2fe','#0284c7',label='Vash kod\n.py fail',fs=12,tc='#0369a1'),
        arr(140,58,180,58),
        box(180,36,120,44,'#ede9fe','#7c3aed',label='Interpreter\nCPython',fs=12,tc='#4c1d95'),
        arr(300,58,340,58),
        box(340,36,90,44,'#dcfce7','#16a34a',label='Bayt-kod\n.pyc',fs=12,tc='#15803d'),
        arr(430,58,470,58),
        box(470,36,60,44,'#fff7ed','#ea580c',label='PVM\n(VM)',fs=12,tc='#9a3412'),
        box(20,108,115,44,'#fef9c3','#ca8a04',label='python\n(REPL)',fs=12,tc='#854d0e'),
        box(155,108,120,44,'#f1f5f9','#94a3b8',label='VS Code / IDE\n+ otladchik',fs=11,tc='#475569'),
        box(295,108,115,44,'#dcfce7','#16a34a',label='pip install\npakety',fs=12,tc='#15803d'),
        box(430,108,100,44,'#fee2e2','#dc2626',label='venv\nokruzhenie',fs=12,tc='#991b1b'),
        lbl(270,168,'python script.py  = vypolnit fail  |  python -c "..."  = odna stroka',11,'#64748b'),
    ]
    return svg(540, 180, ''.join(parts))


def d_input():
    # conversion types row
    conv = [('#e0f2fe','#0284c7','#0369a1','int(x)','tselo'),
            ('#dcfce7','#16a34a','#15803d','float(x)','drobno'),
            ('#ede9fe','#7c3aed','#4c1d95','bool(x)','True/False'),
            ('#fff7ed','#ea580c','#9a3412','list(x)','spisok')]
    w2=110; gap=6; total=len(conv)*(w2+gap); ox=(540-total)//2
    row_parts = []
    for i,(f,s,tc,fn,desc) in enumerate(conv):
        x = ox+i*(w2+gap)
        row_parts.append(box(x,152,w2,34,f,s,label=fn,fs=12,tc=tc))
        row_parts.append(lbl(x+w2//2,196,desc,10,'#64748b'))
    parts = [
        lbl(270,18,'input() i preobrazovanie tipov',14,'#1e293b'),
        box(180,32,180,40,'#1e293b','#0f172a',label='input("Vvedi: ")',fs=13,tc='#e2e8f0'),
        arr(270,72,270,108),
        box(175,108,190,36,'#fef9c3','#ca8a04',label='Vsegda str!',fs=13,tc='#854d0e'),
        lbl(270,156,'Nuzhno drugoe? Yavnoe preobrazovanie:',11,'#475569'),
    ] + row_parts
    return svg(540, 210, ''.join(parts))


def d_traceback():
    parts = [
        lbl(270,18,'Struktura traceback - chitaem snizu vverkh',14,'#1e293b'),
        box(20,34,500,40,'#fee2e2','#dc2626',label='TypeError: unsupported operand type(s) for +',fs=11,tc='#991b1b'),
        lbl(270,82,'<-- 1. TIP OSHIBKI i OPISANIE - chitaem pervym',11,'#dc2626'),
        box(20,92,500,36,'#fef9c3','#ca8a04',label='    result = x + y    # <-- 2. STROKA oshibki',fs=11,tc='#854d0e'),
        box(20,134,500,36,'#ede9fe','#7c3aed',label='File "main.py", line 5, in add_numbers',fs=11,tc='#4c1d95'),
        lbl(270,178,'<-- 3. FAIL i FUNKTSIYA (freym steka)',11,'#7c3aed'),
        box(20,186,500,36,'#e0f2fe','#0284c7',label='File "main.py", line 9, in module   add_numbers(3, "x")',fs=11,tc='#0369a1'),
        lbl(270,230,'<-- 4. TOCHKA VYZOVA (nachalo tsepochki)',11,'#0369a1'),
        lbl(270,248,'Chitaem SNIZU VVERKH: posled. vyzov = istochnik oshibki',11,'#64748b'),
    ]
    return svg(540, 260, ''.join(parts))


def d_bool():
    rows=[('T','T','T','T','F'),('T','F','F','T','F'),('F','T','F','T','T'),('F','F','F','F','T')]
    cols=['A','B','A and B','A or B','not A']
    cw=[38,38,78,78,68]; ox=30; oy=90
    parts = [
        lbl(270,18,'Logicheskie operatory i tablitsa istinnosti',14,'#1e293b'),
        box(20,34,155,40,'#e0f2fe','#0284c7',label='A and B - oba True',fs=12,tc='#0369a1'),
        box(193,34,155,40,'#dcfce7','#16a34a',label='A or B - khot odin True',fs=12,tc='#15803d'),
        box(366,34,155,40,'#ede9fe','#7c3aed',label='not A - inversiya',fs=12,tc='#4c1d95'),
    ]
    clrs=['#1e293b','#1e293b','#0369a1','#15803d','#4c1d95']
    for i,h in enumerate(cols):
        x=ox+sum(cw[:i])+i*4
        parts.append(box(x,oy,cw[i],30,'#f1f5f9','#94a3b8',label=h,fs=12,tc=clrs[i]))
        for j,(a_v,b_v,and_v,or_v,not_v) in enumerate(rows):
            v=[a_v,b_v,and_v,or_v,not_v][i]
            f='#dcfce7' if v=='T' else '#fee2e2'
            s='#16a34a' if v=='T' else '#dc2626'
            tc='#15803d' if v=='T' else '#991b1b'
            parts.append(box(x,oy+34+j*32,cw[i],28,f,s,label=v,fs=12,tc=tc))
    parts.append(lbl(270,228,'Falsy: False, None, 0, 0.0, "", [], {} - vsyo ostalnoe Truthy',11,'#475569'))
    return svg(540, 240, ''.join(parts))


def d_typeconv():
    parts = [
        lbl(270,18,'Yavnoe i neyavnoe preobrazovanie tipov',14,'#1e293b'),
        box(20,36,230,60,'#e0f2fe','#0284c7',label='Neyavnoe (implicit)\n3 + 4.0 = 7.0  (int to float avto)',fs=12,tc='#0369a1',rx=8),
        box(290,36,230,60,'#dcfce7','#16a34a',label='Yavnoe (explicit)\nint("42") = 42  (vy ukazyvayete)',fs=12,tc='#15803d',rx=8),
        lbl(270,110,'Bezopasnye vs Nebezopas.:',12,'#334155'),
        box(20,122,235,52,'#dcfce7','#16a34a',label='int-float: 5-5.0  OK\nbool-int: True-1  OK',fs=12,tc='#15803d'),
        box(285,122,235,52,'#fee2e2','#dc2626',label='float-int: 3.9-3  OBREZKA!\nstr-int: "3x" - ValueError!',fs=12,tc='#991b1b'),
        box(20,182,500,30,'#fff7ed','#ea580c',label='Pravilo: Python NE delaet neyavnykh poter. Yavnoe luchshe neyavnogo.',fs=11,tc='#9a3412',rx=6),
    ]
    return svg(540, 224, ''.join(parts))


def d_pitfalls():
    parts = [
        lbl(280,18,'Chastye lovushki Python',14,'#1e293b'),
        box(20,34,250,44,'#fee2e2','#dc2626',label='x = y = []  # odin obekt!\nx.append(1)  # y tozhe [1]!',fs=11,tc='#991b1b'),
        box(290,34,250,44,'#fef9c3','#ca8a04',label='def f(lst=[]):  # default = 1 raz!\n    lst.append(1)  # nakaplivaetsya!',fs=11,tc='#854d0e'),
        box(20,90,250,44,'#ede9fe','#7c3aed',label='0.1 + 0.2 != 0.3  # float nepochnost\nIspolzuy: round() ili decimal',fs=11,tc='#4c1d95'),
        box(290,90,250,44,'#e0f2fe','#0284c7',label='i=0\nfor i in range(5): pass\nprint(i)  # 4, ne oshibka!',fs=11,tc='#0369a1'),
        box(20,146,250,44,'#dcfce7','#16a34a',label='"==" vs "is": == znacheniye\nis - tot zhe obekt v pamyati',fs=11,tc='#15803d'),
        box(290,146,250,44,'#fff7ed','#ea580c',label='a=[1,2,3]; b=a  # b - psevdonim!\nb=a[:]  ili  b=a.copy()  - kopiya',fs=11,tc='#9a3412'),
    ]
    return svg(560, 204, ''.join(parts))


def d_binary_search():
    items=[1,3,5,7,9,11,13,15,17,19]; bw=46; ox=20
    parts = [lbl(270,18,'Binarnyy poisk: O(log n) vs lineynyy O(n)',14,'#1e293b')]
    for i,v in enumerate(items):
        is_target=(i==6); is_dead=(i<5); is_mid=(i==4)
        f='#dcfce7' if is_target else ('#fee2e2' if is_dead else ('#fef9c3' if is_mid else '#e0f2fe'))
        s='#16a34a' if is_target else ('#dc2626' if is_dead else ('#ca8a04' if is_mid else '#0284c7'))
        parts.append(box(ox+i*bw,36,bw-2,36,f,s,label=str(v),fs=13))
        parts.append(lbl(ox+i*bw+(bw-2)//2,80,str(i),10,'#94a3b8'))
    parts += [
        lbl(200,96,'mid=4 (9)',10,'#ca8a04'),
        lbl(305,96,'iskat prave',10,'#64748b'),
        lbl(350,96,'tsel=13',10,'#16a34a'),
        box(20,108,500,76,'#f8fafc','#e2e8f0',label='',rx=8),
        lbl(270,126,'left=0, right=n-1',12,'#334155'),
        lbl(270,144,'mid = (left+right)//2',12,'#4c1d95'),
        lbl(270,162,'arr[mid]==target: naydeno! | arr[mid]<target: left=mid+1 | inache: right=mid-1',11,'#475569'),
        lbl(270,182,'Za 10 shagov naydyom v 1024 el: log2(1024)=10',11,'#059669'),
        box(20,192,230,30,'#dcfce7','#16a34a',label='Lineynyy O(n): do 19 srav',fs=11,tc='#15803d'),
        box(290,192,230,30,'#e0f2fe','#0284c7',label='Binarnyy O(log n): do 4 srav',fs=11,tc='#0369a1'),
    ]
    return svg(540, 234, ''.join(parts))


def d_args_kwargs():
    parts = [
        lbl(270,18,'*args i **kwargs - peremennoe chislo argumentov',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='def func(a, b, *args, **kwargs):  # a,b-pozits | *args-kortezh dop | **kwargs-slovar',fs=11,tc='#94a3b8',rx=8),
        arr(270,80,270,104),
        box(20,104,235,44,'#e0f2fe','#0284c7',label='func(1, 2, 3, 4, 5)\na=1, b=2, args=(3,4,5)',fs=11,tc='#0369a1'),
        box(285,104,235,44,'#dcfce7','#16a34a',label='func(1,2, x=10,y=20)\nkwargs={"x":10,"y":20}',fs=11,tc='#15803d'),
        lbl(270,162,'Zamykaniya (closures):',12,'#334155'),
        box(20,174,500,56,'#ede9fe','#7c3aed',label='def make_adder(n):\n    def add(x): return x + n  # n zakhvachena iz vneshney!\n    return add\nadd5 = make_adder(5);  add5(3)  -> 8',fs=11,tc='#4c1d95',rx=8),
    ]
    return svg(540, 244, ''.join(parts))


def d_set_ops():
    parts = [
        lbl(270,18,'Mnozhestvo (set): svoystva i operatsii',14,'#1e293b'),
        box(20,36,155,44,'#e0f2fe','#0284c7',label='set() / {1,2,3}\nNet dublikatov!',fs=12,tc='#0369a1'),
        box(193,36,155,44,'#dcfce7','#16a34a',label='O(1): x in s\nO(1): s.add(x)',fs=12,tc='#15803d'),
        box(366,36,155,44,'#fef9c3','#ca8a04',label='frozenset()\nneizmenyaemoye',fs=12,tc='#854d0e'),
        box(20,96,155,44,'#ede9fe','#7c3aed',label='s1 | s2  obyedineniye',fs=12,tc='#4c1d95'),
        box(193,96,155,44,'#fee2e2','#dc2626',label='s1 & s2  peresecheniye',fs=12,tc='#991b1b'),
        box(366,96,155,44,'#fff7ed','#ea580c',label='s1 - s2  raznost',fs=12,tc='#9a3412'),
        box(20,156,500,44,'#f8fafc','#e2e8f0',label='Unikalnye znacheniya: list(set([1,1,2,2,3])) -> [1,2,3]\nProverka: 5 in {1,3,5,7} -> True  (mgnovenno, khesh!)',fs=11,tc='#334155',rx=7),
    ]
    return svg(540, 214, ''.join(parts))


def d_dict_methods():
    parts = [
        lbl(270,18,'Metody slovarya: glavnye operatsii',14,'#1e293b'),
        box(20,36,235,34,'#e0f2fe','#0284c7','#7','#0369a1','d.get(key, default)  - bez KeyError',11),
        box(275,36,245,34,'#dcfce7','#16a34a','#7','#15803d','d.setdefault(k, v)  - dobavit esli net',11),
        box(20,78,235,34,'#fef9c3','#ca8a04','#7','#854d0e','d.update({k:v})  - obnovit/dobavit',11),
        box(275,78,245,34,'#ede9fe','#7c3aed','#7','#4c1d95','d.pop(k, default)  - udalit i vernut',11),
        box(20,120,235,34,'#fee2e2','#dc2626','#7','#991b1b','d.items()  - (klyuch, znacheniye) pary',11),
        box(275,120,245,34,'#fff7ed','#ea580c','#7','#9a3412','d.keys() / d.values()',11),
        box(20,162,500,36,'#1e293b','#0f172a','#6','#94a3b8','merged = d1 | d2  (Python 3.9+)  |  d1 |= d2  - obnovit na meste',11),
        box(20,206,500,28,'#f1f5f9','#94a3b8','#5','#334155','for k,v in d.items(): print(k,"->",v)  - perebor par',11),
    ]
    return svg(540, 246, ''.join(parts))


def d_dict_comp():
    parts = [
        lbl(270,18,'Dict comprehension: anatomiya',14,'#1e293b'),
        box(20,36,500,40,'#ede9fe','#7c3aed',label='{klyuch: znacheniye  for perem in iteriruyemoye  if usloviye}',fs=13,tc='#4c1d95',rx=8),
        lbl(270,90,'Primery:',12,'#334155'),
        box(20,102,235,36,'#e0f2fe','#0284c7',label='{x: x**2 for x in range(5)}\n-> {0:0, 1:1, 2:4, 3:9, 4:16}',fs=11,tc='#0369a1'),
        box(285,102,235,36,'#dcfce7','#16a34a',label='{w: len(w) for w in words}\n-> {"abc":3, "hi":2}',fs=11,tc='#15803d'),
        box(20,146,235,36,'#fef9c3','#ca8a04',label='{k:v for k,v in d.items() if v>0}\n-> tolko polozhitelnye',fs=11,tc='#854d0e'),
        box(285,146,235,36,'#fee2e2','#dc2626',label='{v:k for k,v in d.items()}\n-> inversiya slovarya',fs=11,tc='#991b1b'),
    ]
    return svg(540, 196, ''.join(parts))


def d_selection_sort():
    arr0=[64,25,12,22,11]; arr1=[11,25,12,22,64]; arr2=[11,12,25,22,64]
    parts = [lbl(260,18,'Sortirovka vyborom: O(n^2)',14,'#1e293b')]
    for i,v in enumerate(arr0):
        parts.append(box(20+i*60,36,56,36,'#e0f2fe','#0284c7',label=str(v),fs=16,tc='#0369a1'))
    parts.append(lbl(260,82,'Prokhod 1: nayt min (11) -> pomenyat s pozitsiyey 0',11,'#475569'))
    for i,v in enumerate(arr1):
        f='#dcfce7' if i==0 else '#e0f2fe'; s='#16a34a' if i==0 else '#0284c7'
        parts.append(box(20+i*60,92,56,36,f,s,label=str(v),fs=16,tc=('#15803d' if i==0 else '#0369a1')))
    parts.append(lbl(260,138,'Prokhod 2: nayt min ostavshikhsya (12) -> poz 1',11,'#475569'))
    for i,v in enumerate(arr2):
        f='#dcfce7' if i<=1 else '#e0f2fe'; s='#16a34a' if i<=1 else '#0284c7'
        parts.append(box(20+i*60,148,56,36,f,s,label=str(v),fs=16,tc=('#15803d' if i<=1 else '#0369a1')))
    parts.append(lbl(260,194,'Vsego: n(n-1)/2 sravneniy -> O(n^2)',11,'#64748b'))
    parts.append(box(20,202,480,22,'#fef9c3','#ca8a04',label='Vsegda O(n^2) - dazhe dlya otiortirovanogo massiva',fs=11,tc='#854d0e',rx=5))
    return svg(520, 236, ''.join(parts))


def d_insertion_sort():
    a0=[5,2,4,6,1]; a1=[2,5,4,6,1]; a2=[2,4,5,6,1]
    parts = [lbl(260,18,'Sortirovka vstavkami: O(n^2) / O(n) luchshiy',14,'#1e293b')]
    for i,v in enumerate(a0):
        parts.append(box(20+i*60,36,56,36,'#e0f2fe','#0284c7',label=str(v),fs=16,tc='#0369a1'))
    parts.append(lbl(260,82,'Shag 1: beryom 2 -> vstavlyayem pered 5',11,'#475569'))
    for i,v in enumerate(a1):
        f='#dcfce7' if i<=1 else '#e0f2fe'; s='#16a34a' if i<=1 else '#0284c7'
        parts.append(box(20+i*60,92,56,36,f,s,label=str(v),fs=16))
    parts.append(lbl(260,138,'Shag 2: beryom 4 -> vstavlyayem mezhdu 2 i 5',11,'#475569'))
    for i,v in enumerate(a2):
        f='#dcfce7' if i<=2 else '#e0f2fe'; s='#16a34a' if i<=2 else '#0284c7'
        parts.append(box(20+i*60,148,56,36,f,s,label=str(v),fs=16))
    parts.append(box(20,196,480,28,'#dcfce7','#16a34a',label='Luchshiy sluchay O(n): massiv pochti otiortirovan -> min sdvigov. Ispolzuetsya v Timsort!',fs=11,tc='#15803d',rx=6))
    return svg(520, 236, ''.join(parts))


def d_timsort():
    parts = [
        lbl(270,18,'Timsort - sortirovka Python: O(n log n)',14,'#1e293b'),
        box(20,36,500,40,'#1e293b','#0f172a',label='Timsort = Merge Sort + Insertion Sort  (Tim Peters, 2002)',fs=13,tc='#e2e8f0',rx=8),
        lbl(270,90,'Shag 1: razbit massiv na "run" - uzhe otiortirovanye kuski (>=32 el)',11,'#334155'),
    ]
    clrs=[('#e0f2fe','#0284c7'),('#dcfce7','#16a34a'),('#fef9c3','#ca8a04'),('#ede9fe','#7c3aed'),('#fee2e2','#dc2626'),('#fff7ed','#ea580c')]
    for i,(f,s) in enumerate(clrs):
        parts.append(box(20+i*86,102,82,34,f,s,label=f'run {i+1}',fs=12))
    parts += [
        lbl(270,148,'Shag 2: slit runs metodom merge sort',11,'#334155'),
        box(20,158,500,44,'#dcfce7','#16a34a',label='Garantii Timsort:\nO(n) dlya pochti otiortirovanykh | O(n log n) v khud sluchaye | Stabilnaya',fs=11,tc='#15803d',rx=7),
        lbl(270,218,'list.sort() i sorted() v Python vsegda ispolzuyut Timsort',11,'#059669'),
    ]
    return svg(540, 232, ''.join(parts))


def d_recursion2():
    parts = [
        lbl(260,18,'Rekursiya: baza i induktivnyy shag',14,'#1e293b'),
        box(160,36,200,40,'#e0f2fe','#0284c7',label='fib(5)  Vyzov',fs=13,tc='#0369a1'),
        arr(260,76,260,114),
        box(160,114,200,36,'#ddd6fe','#7c3aed',label='fib(4) + fib(3)',fs=12,tc='#4c1d95'),
        arr(260,150,260,186),
        box(160,186,200,36,'#c4b5fd','#6d28d9',label='fib(3)+fib(2) | fib(2)+fib(1)',fs=11,tc='#3730a3'),
        arr(260,222,260,258),
        box(160,258,200,36,'#a78bfa','#6d28d9',label='fib(2)+fib(1) | fib(1) | fib(0)+fib(1)',fs=11,tc='#2e1065'),
        box(80,296,170,36,'#dcfce7','#16a34a',label='fib(1)=1  fib(0)=0',fs=12,tc='#15803d'),
        box(270,296,170,36,'#dcfce7','#16a34a',label='BAZA - vozvrashchayem',fs=13,tc='#15803d'),
        box(20,36,130,44,'#fee2e2','#dc2626',label='Bez bazy:\nbeskone. tsikl!',fs=11,tc='#991b1b'),
        lbl(75,88,'RecursionError',10,'#dc2626'),
    ]
    return svg(520, 346, ''.join(parts))


def d_file_io():
    parts = [
        lbl(270,18,'Faylovyy vvod-vyvod: open() i rezhimy',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='with open("file.txt", mode, encoding="utf-8") as f:',fs=13,tc='#94a3b8',rx=7),
        box(20,90,105,34,'#dcfce7','#16a34a',label='"r"\nchteniye',fs=11,tc='#15803d'),
        box(133,90,105,34,'#e0f2fe','#0284c7',label='"w"\nzapis',fs=11,tc='#0369a1'),
        box(246,90,105,34,'#fef9c3','#ca8a04',label='"a"\ndodat',fs=11,tc='#854d0e'),
        box(359,90,75,34,'#ede9fe','#7c3aed',label='"rb"\nbinarnyy',fs=11,tc='#4c1d95'),
        box(442,90,78,34,'#fee2e2','#dc2626',label='"r+"\nchit+zap',fs=11,tc='#991b1b'),
        box(20,134,235,56,'#f0fdf4','#15803d',label='f.read()  -> vsya stroka\nf.readlines()  -> spisok strok\nfor line in f:  -> postrochno',fs=11,tc='#15803d',rx=6),
        box(285,134,235,56,'#eff6ff','#0284c7',label='f.write("tekst")\nf.writelines(lst)\nprint("...", file=f)',fs=11,tc='#0369a1',rx=6),
        box(20,198,500,22,'#fff7ed','#ea580c',label='with - garantiruet zakrytiye fayly dazhe pri oshibke',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 232, ''.join(parts))


def d_modules():
    parts = [
        lbl(270,18,'Moduli i pakety Python',14,'#1e293b'),
        box(20,36,155,40,'#e0f2fe','#0284c7',label='import math',fs=13,tc='#0369a1'),
        box(193,36,155,40,'#dcfce7','#16a34a',label='from math import sqrt',fs=13,tc='#15803d'),
        box(366,36,155,40,'#ede9fe','#7c3aed',label='import numpy as np',fs=13,tc='#4c1d95'),
        box(20,90,500,44,'#f8fafc','#e2e8f0',label='sys.path: [tekushchiy katalog] -> [stdlib] -> [site-packages pip]\nPython ishchet modul imenno v takom poryadke',fs=11,tc='#334155',rx=7),
        lbl(270,148,'Struktura paketa:',12,'#334155'),
        box(20,158,235,56,'#fef9c3','#ca8a04',label='mypackage/\n  __init__.py\n  module_a.py\n  module_b.py',fs=11,tc='#854d0e',rx=6),
        box(285,158,235,56,'#dcfce7','#16a34a',label='from mypackage import module_a\nfrom mypackage.module_a import func\nif __name__ == "__main__": ...',fs=11,tc='#15803d',rx=6),
    ]
    return svg(540, 228, ''.join(parts))


def d_generators():
    parts = [
        lbl(270,18,'Generatory: yield - lenivyye vychisleniya',14,'#1e293b'),
        box(20,36,235,56,'#fee2e2','#dc2626',label='Spisok: khranit VSYO v pamyati\n[x**2 for x in range(1000000)]\n-> 8 MB RAM',fs=11,tc='#991b1b',rx=7),
        box(285,36,235,56,'#dcfce7','#16a34a',label='Generator: vydayet po odnomu\n(x**2 for x in range(1000000))\n-> ~100 bayt RAM',fs=11,tc='#15803d',rx=7),
        lbl(270,106,'yield prevrashchayet funktsiyu v generator:',12,'#334155'),
        box(20,118,500,60,'#1e293b','#0f172a',label='def squares(n):\n    for i in range(n):\n        yield i**2          # pauza, vernut znacheniye\n# next() -> sleduyushcheye znacheniye | for x in squares(5): - perebrat vse',fs=11,tc='#94a3b8',rx=7),
        box(20,186,235,40,'#ede9fe','#7c3aed',label='yield - pauza i vozvrat\nnext() - vozobnovit',fs=11,tc='#4c1d95'),
        box(285,186,235,40,'#fef9c3','#ca8a04',label='yield from iterable\n-> delegirovat drugomu gen.',fs=11,tc='#854d0e'),
    ]
    return svg(540, 240, ''.join(parts))


def d_decorator_params():
    parts = [
        lbl(270,18,'Dekorator s parametrami: fabrika dekoratorov',14,'#1e293b'),
        box(20,36,500,70,'#1e293b','#0f172a',label='def repeat(n):           # fabrika dekoratorov\n    def decorator(func):  # sam dekorator\n        def wrapper(*a,**kw):\n            for _ in range(n): func(*a,**kw)\n        return wrapper\n    return decorator',fs=11,tc='#94a3b8',rx=7),
        lbl(270,120,'Ispolzovaniye:',12,'#334155'),
        box(20,132,235,44,'#ede9fe','#7c3aed',label='@repeat(3)\ndef say_hi(): print("Hi!")\nsay_hi()  # "Hi!" x 3',fs=11,tc='#4c1d95',rx=6),
        box(285,132,235,44,'#e0f2fe','#0284c7',label='functools.wraps(func)\n-> sokhranyayet __name__\n__doc__ originala',fs=11,tc='#0369a1',rx=6),
        box(20,184,500,44,'#dcfce7','#16a34a',label='Stend vyzovov: @repeat(3) -> repeat(3) vozvrashchayet decorator -> decorator(say_hi) -> wrapper\nVlozhennost: @a @b def f()  ===  f = a(b(f))',fs=11,tc='#15803d',rx=7),
    ]
    return svg(540, 242, ''.join(parts))


# ─── patch map ───────────────────────────────────────────────────────────────

PATCHES = {
    2:   ('<h3>Python: workflow diagram</h3>', d_install),
    28:  ('<h3>Python: workflow diagram</h3>', d_install),
    46:  ('<h3>input() and type conversion</h3>', d_input),
    47:  ('<h3>How to read traceback</h3>', d_traceback),
    6:   ('<h3>Boolean operators truth table</h3>', d_bool),
    48:  ('<h3>Boolean operators truth table</h3>', d_bool),
    49:  ('<h3>Explicit and implicit type conversion</h3>', d_typeconv),
    7:   ('<h3>Common Python pitfalls</h3>', d_pitfalls),
    53:  ('<h3>Binary search O(log n)</h3>', d_binary_search),
    14:  ('<h3>*args **kwargs and closures</h3>', d_args_kwargs),
    18:  ('<h3>Set operations diagram</h3>', d_set_ops),
    182: ('<h3>Dict methods diagram</h3>', d_dict_methods),
    183: ('<h3>Dict comprehension anatomy</h3>', d_dict_comp),
    22:  ('<h3>Selection sort diagram</h3>', d_selection_sort),
    23:  ('<h3>Insertion sort diagram</h3>', d_insertion_sort),
    24:  ('<h3>Timsort: how Python sorts</h3>', d_timsort),
    25:  ('<h3>Recursion call tree</h3>', d_recursion2),
    20:  ('<h3>File IO modes diagram</h3>', d_file_io),
    43:  ('<h3>File IO modes diagram</h3>', d_file_io),
    45:  ('<h3>Modules and packages</h3>', d_modules),
    57:  ('<h3>Generators and yield</h3>', d_generators),
    184: ('<h3>Decorator with parameters</h3>', d_decorator_params),
}


def already_has(lesson, header):
    idx = lesson.content.find(header)
    if idx == -1: return False
    return 'svg' in lesson.content[idx:idx+len(header)+120].lower()

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

updated = skipped = 0
for lid, (header, fn) in PATCHES.items():
    try:
        lesson = TheoryLesson.objects.get(id=lid)
    except TheoryLesson.DoesNotExist:
        print(f'[MISS] id={lid}'); continue
    if already_has(lesson, header):
        print(f'[SKIP] id={lid}'); skipped += 1; continue
    lesson.content = f'\n{header}\n{fn()}\n' + lesson.content
    lesson.save()
    print(f'[OK]   id={lid} {lesson.title!r}')
    updated += 1

print(f'\nPatch 3: updated={updated}, skipped={skipped}')
