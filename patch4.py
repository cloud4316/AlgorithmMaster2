# -*- coding: utf-8 -*-
"""Patch 4: regex, search, testing, complexity, trees, DP, OOP advanced, patterns"""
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

def arr(x1,y1,x2,y2,c='#64748b',m='ah'):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="1.5" marker-end="url(#{m})"/>'

def path(d, c='#64748b', m='ah', dash=False):
    dk = 'stroke-dasharray="5,4"' if dash else ''
    return f'<path d="{d}" stroke="{c}" stroke-width="1.5" fill="none" marker-end="url(#{m})" {dk}/>'


# ─── diagrams ────────────────────────────────────────────────────────────────

def d_regex():
    parts = [
        lbl(270,18,'Regulyarnye vyrazheniya: anatomiya patterna',14,'#1e293b'),
        # pattern breakdown
        box(20,36,500,44,'#1e293b','#0f172a',label=r'pattern = r"^(\w+)\s+(\d{2,4})@[\w.-]+\.(com|ru)$"',fs=12,tc='#94a3b8',rx=7),
        # explain each part
        box(20,94,70,34,'#e0f2fe','#0284c7',label='^',fs=18,tc='#0369a1'),
        lbl(55,136,'nachalo',10,'#0369a1'),
        box(100,94,80,34,'#dcfce7','#16a34a',label=r'(\w+)',fs=14,tc='#15803d'),
        lbl(140,136,'gruppa: slova',10,'#15803d'),
        box(190,94,70,34,'#fef9c3','#ca8a04',label=r'\s+',fs=14,tc='#854d0e'),
        lbl(225,136,'probely',10,'#854d0e'),
        box(270,94,80,34,'#ede9fe','#7c3aed',label=r'(\d{2,4})',fs=13,tc='#4c1d95'),
        lbl(310,136,'2-4 tsifry',10,'#4c1d95'),
        box(360,94,70,34,'#fee2e2','#dc2626',label=r'[\w.-]+',fs=13,tc='#991b1b'),
        lbl(395,136,'klass',10,'#dc2626'),
        box(440,94,70,34,'#fff7ed','#ea580c',label='$',fs=18,tc='#9a3412'),
        lbl(475,136,'konets',10,'#9a3412'),
        # functions
        box(20,152,150,36,'#e0f2fe','#0284c7',label='re.search(p,s)\nnayt pervoe',fs=11,tc='#0369a1'),
        box(178,152,150,36,'#dcfce7','#16a34a',label='re.findall(p,s)\nvse sovpadeniya',fs=11,tc='#15803d'),
        box(336,152,150,36,'#fef9c3','#ca8a04',label='re.sub(p,r,s)\nzamena',fs=11,tc='#854d0e'),
        box(20,196,466,30,'#f1f5f9','#94a3b8',label='Флаги: re.I (case-insens) | re.M (multiline ^ и $ per line) | re.S (. matches newline)',fs=11,tc='#334155',rx=5),
    ]
    return svg(540, 240, ''.join(parts))


def d_regex_groups():
    parts = [
        lbl(270,18,'Gruppy zakhvata v regulyarnykh vyrazheniyakh',14,'#1e293b'),
        box(20,36,500,40,'#1e293b','#0f172a',label='m = re.search(r"(\\w+)\\s(\\d+)", "John 25")',fs=12,tc='#94a3b8',rx=7),
        box(20,90,235,44,'#e0f2fe','#0284c7',label='m.group(0)  -> "John 25"\n(vsyo sovpadeniye)',fs=12,tc='#0369a1'),
        box(285,90,235,44,'#dcfce7','#16a34a',label='m.group(1)  -> "John"\nm.group(2)  -> "25"',fs=12,tc='#15803d'),
        lbl(270,148,'Imenovannyye gruppy:',12,'#334155'),
        box(20,160,500,40,'#ede9fe','#7c3aed',label='m = re.search(r"(?P<name>\\w+)\\s(?P<age>\\d+)", "John 25")',fs=12,tc='#4c1d95',rx=7),
        box(20,210,235,36,'#ddd6fe','#7c3aed',label='m.group("name")  -> "John"',fs=12,tc='#4c1d95'),
        box(285,210,235,36,'#ddd6fe','#7c3aed',label='m.group("age")  -> "25"',fs=12,tc='#4c1d95'),
        box(20,254,500,28,'#fff7ed','#ea580c',label='Lookahead (?=...) i lookbehind (?<=...) - proverka bez zakhvata',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 296, ''.join(parts))


def d_test_pyramid():
    parts = [
        lbl(270,18,'Piramida testirovaniya',14,'#1e293b'),
        # pyramid layers (bottom to top)
        box(80,200,360,52,'#e0f2fe','#0284c7',label='Unit tests (unitestirovaniye)\nBystro, mnogo, izolirovano. doctest, pytest, unittest.',fs=12,tc='#0369a1',rx=6),
        box(120,142,280,52,'#dcfce7','#16a34a',label='Integration tests\nProverka vzaimodeystviya moduley',fs=12,tc='#15803d',rx=6),
        box(160,84,200,52,'#fef9c3','#ca8a04',label='E2E / UI tests\nMedlenno, menshye',fs=12,tc='#854d0e',rx=6),
        box(200,36,120,42,'#fee2e2','#dc2626',label='Manual\nOchen malo',fs=11,tc='#991b1b',rx=6),
        lbl(270,270,'Chasto: 70% unit | 20% integration | 10% E2E',11,'#475569'),
        box(20,284,500,30,'#f1f5f9','#94a3b8',label='assert x == y  | pytest.raises(Error) | mock.patch("module.func")',fs=11,tc='#334155',rx=5),
    ]
    return svg(540, 328, ''.join(parts))


def d_big_o():
    parts = [
        lbl(270,18,'Slozhnost algoritmov: Big-O shpargalka',14,'#1e293b'),
    ]
    rows = [
        ('O(1)',     'Konstantnaya', '#dcfce7','#16a34a','#15803d', 'dict[key], list[i]'),
        ('O(log n)', 'Logarifmich.', '#e0f2fe','#0284c7','#0369a1', 'binarnyy poisk'),
        ('O(n)',     'Lineynaya',    '#ddd6fe','#7c3aed','#4c1d95', 'for in list'),
        ('O(n log n)','Kvazilin.',  '#fef9c3','#ca8a04','#854d0e', 'sorted(), Timsort'),
        ('O(n^2)',   'Kvadratichn.','#fed7aa','#ea580c','#9a3412', 'vlozhennye tsikly'),
        ('O(2^n)',   'Pokazatelnaya','#fecaca','#dc2626','#991b1b', 'rekursiya bez memo'),
    ]
    for i,(nota,name,f,s,tc,example) in enumerate(rows):
        y = 42 + i*38
        parts.append(box(20,y,100,34,f,s,label=nota,fs=13,tc=tc))
        parts.append(box(128,y,130,34,f,s,label=name,fs=11,tc=tc))
        parts.append(box(266,y,254,34,'#f8fafc','#e2e8f0',label=example,fs=11,tc='#334155'))
    parts.append(lbl(270,282,'n=1000: O(1)=1 | O(log)=10 | O(n)=1000 | O(n^2)=1M operatsiy!',11,'#64748b'))
    parts.append(box(20,292,500,26,'#dcfce7','#16a34a',label='list append/pop O(1) | insert/del O(n) | dict get/set O(1) | set in O(1)',fs=11,tc='#15803d',rx=5))
    return svg(540, 332, ''.join(parts))


def d_tree_traversal():
    # Binary tree diagram with traversal orders
    parts = [
        lbl(270,18,'Obkhody binarnogo dereva',14,'#1e293b'),
        # tree nodes
        box(210,34,60,34,'#e0f2fe','#0284c7',label='4',fs=18,tc='#0369a1'),
        path('M 225 68 L 165 102','#64748b','ah'),
        path('M 255 68 L 315 102','#64748b','ah'),
        box(135,102,60,34,'#dcfce7','#16a34a',label='2',fs=18,tc='#15803d'),
        box(285,102,60,34,'#dcfce7','#16a34a',label='6',fs=18,tc='#15803d'),
        path('M 150 136 L 105 170','#64748b','ah'),
        path('M 180 136 L 225 170','#64748b','ah'),
        path('M 300 136 L 255 170','#64748b','ah'),
        path('M 330 136 L 375 170','#64748b','ah'),
        box(75,170,60,34,'#ede9fe','#7c3aed',label='1',fs=18,tc='#4c1d95'),
        box(195,170,60,34,'#ede9fe','#7c3aed',label='3',fs=18,tc='#4c1d95'),
        box(225,170,60,34,'#ede9fe','#7c3aed',label='5',fs=18,tc='#4c1d95'),
        box(345,170,60,34,'#ede9fe','#7c3aed',label='7',fs=18,tc='#4c1d95'),
        # traversal results
        box(20,220,155,44,'#e0f2fe','#0284c7',label='Inorder (L-Root-R)\n1,2,3,4,5,6,7',fs=11,tc='#0369a1'),
        box(183,220,155,44,'#dcfce7','#16a34a',label='Preorder (Root-L-R)\n4,2,1,3,6,5,7',fs=11,tc='#15803d'),
        box(346,220,155,44,'#ede9fe','#7c3aed',label='Postorder (L-R-Root)\n1,3,2,5,7,6,4',fs=11,tc='#4c1d95'),
        lbl(270,280,'Inorder BST vsegda dayet otiortirovannyy poryadok!',11,'#059669'),
    ]
    return svg(520, 296, ''.join(parts))


def d_dfs_bfs():
    parts = [
        lbl(270,18,'DFS vs BFS: obkhod grafa',14,'#1e293b'),
        # graph nodes
        box(220,36,60,34,'#fef9c3','#ca8a04',label='A',fs=18,tc='#854d0e'),
        path('M 240 70 L 160 104','#64748b','ah'),
        path('M 260 70 L 320 104','#64748b','ah'),
        box(130,104,60,34,'#e0f2fe','#0284c7',label='B',fs=18,tc='#0369a1'),
        box(290,104,60,34,'#e0f2fe','#0284c7',label='C',fs=18,tc='#0369a1'),
        path('M 145 138 L 105 172','#64748b','ah'),
        path('M 175 138 L 215 172','#64748b','ah'),
        path('M 305 138 L 265 172','#64748b','ah'),
        path('M 335 138 L 375 172','#64748b','ah'),
        box(75,172,60,34,'#dcfce7','#16a34a',label='D',fs=18,tc='#15803d'),
        box(185,172,60,34,'#dcfce7','#16a34a',label='E',fs=18,tc='#15803d'),
        box(235,172,60,34,'#ede9fe','#7c3aed',label='F',fs=18,tc='#4c1d95'),
        box(345,172,60,34,'#ede9fe','#7c3aed',label='G',fs=18,tc='#4c1d95'),
        box(20,220,235,52,'#fee2e2','#dc2626',label='DFS (glubina) - stek/rekursiya:\nA->B->D->E->C->F->G\nIspolzuyet: stack ili rekursiya',fs=11,tc='#991b1b',rx=7),
        box(285,220,235,52,'#dcfce7','#16a34a',label='BFS (shirina) - ochered:\nA->B->C->D->E->F->G\nIspolzuyet: collections.deque',fs=11,tc='#15803d',rx=7),
        lbl(270,286,'DFS: topol.sort, labirinty | BFS: kratchaishiy put, urovni',11,'#64748b'),
    ]
    return svg(540, 300, ''.join(parts))


def d_knapsack():
    # 0/1 knapsack DP table visualization
    items = [('el1',2,3),('el2',3,4),('el3',4,5)]  # (name, weight, value)
    cap = 5
    parts = [
        lbl(270,18,'Zadacha o ryukzake 0/1: tablitsa DP',14,'#1e293b'),
        lbl(270,40,'Predmety: wt=[2,3,4] val=[3,4,5] Vmestimost=5',11,'#475569'),
    ]
    cw=50; rh=32; ox=70; oy=58
    # headers
    for j in range(cap+1):
        parts.append(box(ox+j*cw,oy,cw-2,rh-2,'#f1f5f9','#94a3b8',label=f'w={j}',fs=11,tc='#475569'))
    dp=[[0]*(cap+1) for _ in range(len(items)+1)]
    for i,(name,w,v) in enumerate(items):
        parts.append(box(20,oy+(i+1)*rh,44,rh-2,'#ede9fe','#7c3aed',label=name,fs=10,tc='#4c1d95'))
        for j in range(cap+1):
            if w<=j: dp[i+1][j]=max(dp[i][j], dp[i][j-w]+v)
            else: dp[i+1][j]=dp[i][j]
            val=dp[i+1][j]
            f='#dcfce7' if val>0 else '#f8fafc'; s='#16a34a' if val>0 else '#e2e8f0'
            parts.append(box(ox+j*cw,oy+(i+1)*rh,cw-2,rh-2,f,s,label=str(val),fs=12,tc='#15803d' if val>0 else '#94a3b8'))
    ans = dp[len(items)][cap]
    parts.append(lbl(270,oy+(len(items)+1)*rh+18,f'Otvet: dp[{len(items)}][{cap}] = {ans} — maks stoimost',12,'#059669'))
    parts.append(box(20,oy+(len(items)+1)*rh+30,500,28,'#f8fafc','#e2e8f0',label='dp[i][w]=max(dp[i-1][w], dp[i-1][w-wt]+val) — esli predmet vlezayet',fs=11,tc='#334155',rx=5))
    return svg(540, oy+(len(items)+1)*rh+72, ''.join(parts))


def d_dunder():
    parts = [
        lbl(270,18,'Dunder-metody (Magic methods)',14,'#1e293b'),
    ]
    groups = [
        ('#e0f2fe','#0284c7','#0369a1','Sozdaniye/unichtozh','__init__ __new__ __del__'),
        ('#dcfce7','#16a34a','#15803d','Predstavleniye','__str__ __repr__ __format__'),
        ('#ede9fe','#7c3aed','#4c1d95','Sravneniye','__eq__ __lt__ __gt__ __le__ __ge__'),
        ('#fef9c3','#ca8a04','#854d0e','Arifmetika','__add__ __mul__ __sub__ __truediv__'),
        ('#fff7ed','#ea580c','#9a3412','Konteyner','__len__ __getitem__ __setitem__ __contains__'),
        ('#fee2e2','#dc2626','#991b1b','Kontekst mgr','__enter__ __exit__'),
    ]
    for i,(f,s,tc,name,methods) in enumerate(groups):
        row,col = divmod(i,2)
        x = 20+col*260; y = 44+row*60
        parts.append(box(x,y,245,50,f,s,label=f'{name}\n{methods}',fs=11,tc=tc,rx=6))
    parts.append(box(20,224,500,30,'#f1f5f9','#94a3b8',label='str(obj) -> __str__ | len(obj) -> __len__ | obj[i] -> __getitem__ | obj+obj2 -> __add__',fs=11,tc='#334155',rx=5))
    return svg(540, 268, ''.join(parts))


def d_property():
    parts = [
        lbl(270,18,'Inkapsulyatsiya i @property',14,'#1e293b'),
        box(20,36,500,100,'#1e293b','#0f172a',label='class Circle:\n    def __init__(self, r): self._r = r   # _r - zashchishchennyy\n    @property\n    def radius(self): return self._r        # getter\n    @radius.setter\n    def radius(self, val):\n        if val < 0: raise ValueError\n        self._r = val                       # setter s proverke',fs=11,tc='#94a3b8',rx=8),
        arr(270,136,270,158),
        box(20,158,235,44,'#dcfce7','#16a34a',label='c = Circle(5)\nprint(c.radius)  -> 5\n# Kak atribut, no s logikey!',fs=11,tc='#15803d',rx=6),
        box(285,158,235,44,'#fee2e2','#dc2626',label='c.radius = -1\n# ValueError!\nc.radius = 10  -> OK',fs=11,tc='#991b1b',rx=6),
        box(20,210,500,36,'#fef9c3','#ca8a04',label='_ - zashchishchennyy (konventsiya) | __ - name mangling: __attr -> _Class__attr (privatnyy)',fs=11,tc='#854d0e',rx=6),
    ]
    return svg(540, 262, ''.join(parts))


def d_abc():
    parts = [
        lbl(270,18,'Abstraktnye klassy i Protocol',14,'#1e293b'),
        box(160,36,220,56,'#e0f2fe','#0284c7',label='from abc import ABC, abstractmethod\nclass Shape(ABC):\n    @abstractmethod\n    def area(self): ...',fs=11,tc='#0369a1',rx=7),
        path('M 220 92 L 140 126','#64748b','ah'),
        path('M 300 92 L 380 126','#64748b','ah'),
        box(80,126,130,44,'#dcfce7','#16a34a',label='class Circle(Shape):\n    def area(self):\n        return pi*r**2',fs=11,tc='#15803d',rx=6),
        box(320,126,130,44,'#dcfce7','#16a34a',label='class Rect(Shape):\n    def area(self):\n        return w*h',fs=11,tc='#15803d',rx=6),
        box(20,184,235,52,'#ede9fe','#7c3aed',label='Protocol (typing):\nclass Drawable(Protocol):\n    def draw(self) -> None: ...\n# Strukturnaya tipizatsiya!',fs=11,tc='#4c1d95',rx=6),
        box(285,184,235,52,'#fef9c3','#ca8a04',label='Shape() -> TypeError!\nAbstraktnyy klass nelzya\nsozdavat napryamuyu.\nNuzhno realizovat vse @abstractmethod.',fs=11,tc='#854d0e',rx=6),
    ]
    return svg(540, 254, ''.join(parts))


def d_solid():
    parts = [lbl(270,18,'SOLID printsipy na Python',14,'#1e293b')]
    principles = [
        ('S','Single Responsibility','#e0f2fe','#0284c7','#0369a1','Odin klass - odna otvetstvennost'),
        ('O','Open/Closed','#dcfce7','#16a34a','#15803d','Otkryt dlya rashir., zakryt dlya izm.'),
        ('L','Liskov Substitution','#ede9fe','#7c3aed','#4c1d95','Nasledniki zamenimye roditelya'),
        ('I','Interface Segregation','#fef9c3','#ca8a04','#854d0e','Mnogo malykh interfeysov'),
        ('D','Dependency Inversion','#fee2e2','#dc2626','#991b1b','Zaviset ot abstraktsii, ne ot detaley'),
    ]
    for i,(letter,name,f,s,tc,desc) in enumerate(principles):
        y = 38+i*42
        parts.append(box(20,y,40,34,f,s,label=letter,fs=18,tc=tc))
        parts.append(box(68,y,200,34,f,s,label=name,fs=12,tc=tc))
        parts.append(box(276,y,244,34,'#f8fafc','#e2e8f0',label=desc,fs=11,tc='#334155'))
    parts.append(box(20,252,500,30,'#f1f5f9','#94a3b8',label='DIP: zavisi ot ABC/Protocol, ne ot konkretno klassa. Ispolzuy inject zavisimostey.',fs=11,tc='#334155',rx=5))
    return svg(540, 296, ''.join(parts))


def d_patterns_creational():
    parts = [
        lbl(270,18,'Porozhdayushchie patterny',14,'#1e293b'),
        box(20,36,155,80,'#e0f2fe','#0284c7',label='Singleton\nOdin ekzemplyar\nna vsyu prog.\n_instance=None',fs=11,tc='#0369a1',rx=7),
        box(193,36,155,80,'#dcfce7','#16a34a',label='Factory\nSozdaniye bez\nukaz. klassa\nfactory(type)',fs=11,tc='#15803d',rx=7),
        box(366,36,155,80,'#ede9fe','#7c3aed',label='Builder\nPoshagov. postroye\nbuilder.set_a()\n.set_b().build()',fs=11,tc='#4c1d95',rx=7),
        box(20,130,505,44,'#1e293b','#0f172a',label='# Singleton:\nclass DB:\n    _inst=None\n    def __new__(cls): cls._inst=cls._inst or super().__new__(cls); return cls._inst',fs=11,tc='#94a3b8',rx=7),
        box(20,182,235,44,'#fef9c3','#ca8a04',label='# Factory:\ndef create_shape(type):\n    return {"circle":Circle,"rect":Rect}[type]()',fs=11,tc='#854d0e',rx=6),
        box(285,182,235,44,'#fee2e2','#dc2626',label='# Builder:\nhouse = (HouseBuilder()\n  .walls("kirpich")\n  .roof("cherepitsa")\n  .build())',fs=11,tc='#991b1b',rx=6),
    ]
    return svg(540, 242, ''.join(parts))


def d_patterns_behavioral():
    parts = [
        lbl(270,18,'Povedencheskie patterny',14,'#1e293b'),
        box(20,36,155,80,'#e0f2fe','#0284c7',label='Observer\nPodpischiki\nna sobytiya\nevent.notify()',fs=11,tc='#0369a1',rx=7),
        box(193,36,155,80,'#dcfce7','#16a34a',label='Strategy\nZamena\nalgoritmov\ncontext.strategy=X',fs=11,tc='#15803d',rx=7),
        box(366,36,155,80,'#ede9fe','#7c3aed',label='Command\nDeystviye kak\nobekt\ncmd.execute()',fs=11,tc='#4c1d95',rx=7),
        box(20,130,505,84,'#1e293b','#0f172a',
            label='# Observer:\nclass EventBus:\n    _subs=[]\n    def subscribe(self,fn): self._subs.append(fn)\n    def emit(self,data): [f(data) for f in self._subs]\n# Strategy: sort_ctx.strategy = BubbleSortStrategy()  zatm  MergeSort()',fs=11,tc='#94a3b8',rx=7),
        box(20,222,505,30,'#f1f5f9','#94a3b8',label='Command: undo/redo cherez stack komand | Chain of Resp: tsepochka obrabotchikov',fs=11,tc='#334155',rx=5),
    ]
    return svg(540, 268, ''.join(parts))


def d_json():
    rows=[('dict','object {}'),('list','array []'),('str','string'),('int/float','number'),('True/False','true/false'),('None','null')]
    cw2=120; ox2=(540-len(rows)*cw2)//2
    parts = [
        lbl(270,18,'Rabota s JSON v Python',14,'#1e293b'),
        box(20,36,235,80,'#e0f2fe','#0284c7',label='Python -> JSON\nimport json\ns=json.dumps(data)\n  ensure_ascii=False\n  indent=2',fs=11,tc='#0369a1',rx=7),
        arr(255,76,285,76),
        box(285,36,235,80,'#dcfce7','#16a34a',label='JSON -> Python\ndata=json.loads(s)\n# ili iz fayly:\nwith open(f) as fp:\n  data=json.load(fp)',fs=11,tc='#15803d',rx=7),
        lbl(270,130,'Otobrazheniye tipov:',12,'#334155'),
    ]
    for i,(py,js) in enumerate(rows):
        x2=ox2+i*cw2
        parts.append(box(x2,142,cw2-4,28,'#f1f5f9','#94a3b8',label=py,fs=11,tc='#475569'))
        parts.append(lbl(x2+(cw2-4)//2,178,js,10,'#64748b'))
    parts.append(box(20,186,500,30,'#fff7ed','#ea580c',label='ensure_ascii=False - obyazatelno dlya kirillitsy! indent=2 - krasivoe formatirovaniye',fs=11,tc='#9a3412',rx=5))
    return svg(540, 230, ''.join(parts))


def d_csv():
    parts = [
        lbl(270,18,'Rabota s CSV v Python',14,'#1e293b'),
        box(20,36,235,96,'#e0f2fe','#0284c7',label='Chteniye:\nimport csv\nwith open("f.csv","r") as f:\n  reader=csv.reader(f)\n  for row in reader:\n    print(row)  # list',fs=11,tc='#0369a1',rx=7),
        box(285,36,235,96,'#dcfce7','#16a34a',label='Zapis:\nwith open("f.csv","w",\n  newline="") as f:\n  w=csv.writer(f)\n  w.writerow(["a","b"])\n  w.writerows(data)',fs=11,tc='#15803d',rx=7),
        box(20,142,500,44,'#ede9fe','#7c3aed',label='DictReader / DictWriter: kazhday strok kak slovar\nwith open(f) as fp: dr=csv.DictReader(fp); for row in dr: row["name"]',fs=11,tc='#4c1d95',rx=7),
        box(20,194,235,32,'#fef9c3','#ca8a04',label='delimiter=";" - dlya Excel (ru)\nquotechar="\\'' - ekranirovanie',fs=11,tc='#854d0e',rx=5),
        box(285,194,235,32,'#fff7ed','#ea580c',label='pandas.read_csv("f.csv") -\nbolshe vozmozhnostey',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 242, ''.join(parts))


def d_datetime():
    parts = [
        lbl(270,18,'Modul datetime: daty i vremya',14,'#1e293b'),
        box(20,36,155,40,'#e0f2fe','#0284c7',label='datetime.date\ntolko data',fs=12,tc='#0369a1'),
        box(193,36,155,40,'#dcfce7','#16a34a',label='datetime.time\ntolko vremya',fs=12,tc='#15803d'),
        box(366,36,155,40,'#ede9fe','#7c3aed',label='datetime.datetime\ndata + vremya',fs=12,tc='#4c1d95'),
        box(20,90,500,44,'#1e293b','#0f172a',label='from datetime import datetime, timedelta, timezone\nnow=datetime.now()  |  utc=datetime.now(timezone.utc)  |  d=datetime(2025,1,15)',fs=11,tc='#94a3b8',rx=7),
        box(20,144,235,52,'#fef9c3','#ca8a04',label='Formatirovaniye:\nd.strftime("%d.%m.%Y %H:%M")\n-> "15.01.2025 14:30"',fs=11,tc='#854d0e',rx=6),
        box(285,144,235,52,'#fee2e2','#dc2626',label='Parsing:\ndatetime.strptime(\n  "15.01.2025","%d.%m.%Y")',fs=11,tc='#991b1b',rx=6),
        box(20,206,500,30,'#dcfce7','#16a34a',label='delta=timedelta(days=7)  |  date2=now+delta  |  diff=(d2-d1).days',fs=11,tc='#15803d',rx=5),
    ]
    return svg(540, 252, ''.join(parts))


def d_functools():
    parts = [
        lbl(270,18,'functools: instrumenty funktsionalnogo prog',14,'#1e293b'),
        box(20,36,155,56,'#e0f2fe','#0284c7',label='lru_cache(maxsize)\n@cache\nMemoizatsiya\nfib(n) O(n)->O(1)',fs=11,tc='#0369a1',rx=6),
        box(193,36,155,56,'#dcfce7','#16a34a',label='partial(func,arg)\nFiksirovanie\nchasti args\nadd5=partial(add,5)',fs=11,tc='#15803d',rx=6),
        box(366,36,155,56,'#ede9fe','#7c3aed',label='reduce(f,iterable)\nSvertka spiska\nreduce(op.add,[1..5])\n->15',fs=11,tc='#4c1d95',rx=6),
        box(20,106,500,44,'#fef9c3','#ca8a04',label='wraps(func): sokhranyayet metadata dekoratora\n@functools.total_ordering: opredelite __eq__ i __lt__, ostalnoye avto',fs=11,tc='#854d0e',rx=7),
        box(20,160,235,40,'#fee2e2','#dc2626',label='singledispatch: peregrzka\npo tipu 1-go argumenta',fs=11,tc='#991b1b',rx=5),
        box(285,160,235,40,'#fff7ed','#ea580c',label='cached_property: ленивое\nvychisleniye dlya class',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 218, ''.join(parts))


def d_typing():
    rows2=[('list[int]','[1,2,3]'),('dict[str,Any]','{"a":1}'),('tuple[int,...]','(1,2,3)'),
           ('Optional[str]','str or None'),('Union[int,str]','int ili str'),('Callable[[int],bool]','funktsiya')]
    cw2=160; colN=3; clrs2=[('#e0f2fe','#0284c7','#0369a1'),('#dcfce7','#16a34a','#15803d'),('#ede9fe','#7c3aed','#4c1d95')]
    parts = [
        lbl(270,18,'Annotatsii tipov v Python',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='def greet(name: str, times: int = 1) -> list[str]:\n    return [f"Hi {name}"] * times   # mypy proveryt tipy!',fs=12,tc='#94a3b8',rx=7),
    ]
    ox2 = (540 - colN*(cw2+6)) // 2
    for i,(typ,example) in enumerate(rows2):
        row,col = divmod(i,colN)
        x2 = ox2+col*(cw2+6); y2 = 96+row*46
        f,s,tc = clrs2[col]
        parts.append(box(x2,y2,cw2,36,f,s,label=f'{typ}\n{example}',fs=11,tc=tc))
    parts.append(box(20,198,500,30,'#fef9c3','#ca8a04',label='Python 3.10+: int|str vmesto Union | 3.12: type X = list[int]',fs=11,tc='#854d0e',rx=5))
    return svg(540, 244, ''.join(parts))


def d_dataclass():
    parts = [
        lbl(270,18,'dataclasses: avtomaticheskiy __init__ i dr.',14,'#1e293b'),
        box(20,36,235,100,'#fee2e2','#dc2626',label='Bez dataclass:\nclass Point:\n  def __init__(self,x,y):\n    self.x=x; self.y=y\n  def __repr__(self):\n    return f"Point({self.x},{self.y})"',fs=11,tc='#991b1b',rx=7),
        box(285,36,235,100,'#dcfce7','#16a34a',label='S @dataclass:\n@dataclass\nclass Point:\n    x: float\n    y: float\n# __init__,__repr__,__eq__\n# generiruyutsya avto!',fs=11,tc='#15803d',rx=7),
        box(20,148,500,44,'#ede9fe','#7c3aed',label='@dataclass(frozen=True)  -> neizmenayemyy (kak namedtuple)\nfield(default_factory=list)  -> per-ekzemplyarnoye polye',fs=11,tc='#4c1d95',rx=7),
        box(20,200,235,36,'#fef9c3','#ca8a04',label='asdict(p) -> {x:0,y:1}\nastuple(p) -> (0,1)',fs=11,tc='#854d0e',rx=5),
        box(285,200,235,36,'#e0f2fe','#0284c7',label='slots=True (3.10+) ->\n-> menshe pamyati',fs=11,tc='#0369a1',rx=5),
    ]
    return svg(540, 252, ''.join(parts))


def d_context_mgr():
    parts = [
        lbl(270,18,'with-bloki: protokol kontekstnogo menedzhera',14,'#1e293b'),
        box(20,36,500,44,'#e0f2fe','#0284c7',label='with open("f.txt") as f:  # __enter__ vozvrashchayet f\n    data = f.read()          # telo bloka\n# f.close() vsegda vyzyvayetsya -- dazhe pri oshibke (__exit__)',fs=11,tc='#0369a1',rx=7),
        lbl(270,96,'Svoy kontekstnyy menedzher:',12,'#334155'),
        box(20,108,235,96,'#dcfce7','#16a34a',label='class Timer:\n    def __enter__(self):\n        self.t=time.time()\n        return self\n    def __exit__(self,*_):\n        self.elapsed=time.time()-self.t\n    # with Timer() as t: ...',fs=11,tc='#15803d',rx=7),
        box(285,108,235,96,'#ede9fe','#7c3aed',label='@contextmanager\ndef timer():\n    t=time.time()\n    yield          # <- blok with\n    print(time.time()-t)\n# with timer(): ...',fs=11,tc='#4c1d95',rx=7),
        box(20,214,500,30,'#fef9c3','#ca8a04',label='__exit__(exc_type,exc_val,tb): vernut True -> podavit isklyucheniye',fs=11,tc='#854d0e',rx=5),
    ]
    return svg(540, 260, ''.join(parts))


# ─── patch map ───────────────────────────────────────────────────────────────

PATCHES = {
    59:  ('<h3>Regex anatomy diagram</h3>', d_regex),
    186: ('<h3>Regex anatomy diagram</h3>', d_regex),
    187: ('<h3>Regex groups diagram</h3>', d_regex_groups),
    109: ('<h3>Regex groups diagram</h3>', d_regex_groups),
    54:  ('<h3>Test pyramid</h3>', d_test_pyramid),
    189: ('<h3>Test pyramid</h3>', d_test_pyramid),
    104: ('<h3>Test pyramid</h3>', d_test_pyramid),
    105: ('<h3>Test pyramid</h3>', d_test_pyramid),
    55:  ('<h3>Big-O complexity chart</h3>', d_big_o),
    65:  ('<h3>Big-O complexity chart</h3>', d_big_o),
    66:  ('<h3>Big-O complexity chart</h3>', d_big_o),
    75:  ('<h3>Tree traversal orders</h3>', d_tree_traversal),
    79:  ('<h3>DFS vs BFS diagram</h3>', d_dfs_bfs),
    81:  ('<h3>Knapsack DP table</h3>', d_knapsack),
    82:  ('<h3>Big-O complexity chart</h3>', d_big_o),
    83:  ('<h3>JSON diagram</h3>', d_json),
    84:  ('<h3>CSV read write diagram</h3>', d_csv),
    85:  ('<h3>datetime module diagram</h3>', d_datetime),
    87:  ('<h3>Dunder methods map</h3>', d_dunder),
    88:  ('<h3>Property encapsulation</h3>', d_property),
    89:  ('<h3>Abstract classes diagram</h3>', d_abc),
    94:  ('<h3>functools diagram</h3>', d_functools),
    95:  ('<h3>functools diagram</h3>', d_functools),
    99:  ('<h3>Type annotations diagram</h3>', d_typing),
    100: ('<h3>dataclasses diagram</h3>', d_dataclass),
    101: ('<h3>Context manager protocol</h3>', d_context_mgr),
    102: ('<h3>Creational patterns diagram</h3>', d_patterns_creational),
    103: ('<h3>Behavioral patterns diagram</h3>', d_patterns_behavioral),
    122: ('<h3>SOLID principles diagram</h3>', d_solid),
    123: ('<h3>Behavioral patterns diagram</h3>', d_patterns_behavioral),
}


def already_has(lesson, header):
    idx = lesson.content.find(header)
    if idx == -1: return False
    return 'svg' in lesson.content[idx:idx+len(header)+120].lower()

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

print(f'\nPatch 4: updated={updated}, skipped={skipped}')
