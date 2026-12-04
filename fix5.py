# -*- coding: utf-8 -*-
"""Fix patch5: replace transliterated SVG blocks with proper Cyrillic"""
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

def d_sqlite3():
    parts = [
        lbl(270,18,'sqlite3: CRUD операции с базой данных',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import sqlite3; conn=sqlite3.connect("db.sqlite3"); cur=conn.cursor()',fs=11,tc='#94a3b8',rx=7),
        box(20,80,235,40,'#dcfce7','#16a34a',label='C — CREATE / INSERT\ncur.execute("INSERT INTO t VALUES(?,?)",(a,b))',fs=11,tc='#15803d',rx=6),
        box(285,80,235,40,'#e0f2fe','#0284c7',label='R — SELECT\nrows=cur.execute("SELECT * FROM t").fetchall()',fs=11,tc='#0369a1',rx=6),
        box(20,128,235,40,'#fef9c3','#ca8a04',label='U — UPDATE\ncur.execute("UPDATE t SET x=? WHERE id=?",(v,i))',fs=11,tc='#854d0e',rx=6),
        box(285,128,235,40,'#fee2e2','#dc2626',label='D — DELETE\ncur.execute("DELETE FROM t WHERE id=?",(i,))',fs=11,tc='#991b1b',rx=6),
        box(20,176,500,34,'#ede9fe','#7c3aed',label='ОБЯЗАТЕЛЬНО: conn.commit() после изменений | conn.close() в конце\nИли: with conn: — авто-commit при выходе',fs=11,tc='#4c1d95',rx=6),
        box(20,218,500,28,'#fff7ed','#ea580c',label='Параметры: ? — защита от SQL-инъекций! Никогда не форматируй строки вручную.',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 258, ''.join(parts))


def d_orm():
    parts = [
        lbl(270,18,'ORM vs чистый SQL: сравнение подходов',14,'#1e293b'),
        box(20,36,235,60,'#fee2e2','#dc2626',label='Чистый SQL:\ncur.execute("SELECT * FROM users WHERE age>?",(18,))\nrows=cur.fetchall()',fs=11,tc='#991b1b',rx=7),
        box(285,36,235,60,'#dcfce7','#16a34a',label='Django ORM:\nUser.objects.filter(age__gt=18)\n.values("name","email")',fs=11,tc='#15803d',rx=7),
        box(20,108,235,60,'#fef9c3','#ca8a04',label='SQLAlchemy ORM:\ndb.query(User).filter(User.age>18)\n.all()',fs=11,tc='#854d0e',rx=7),
        box(285,108,235,60,'#e0f2fe','#0284c7',label='SQLAlchemy Core:\nselect(users).where(users.c.age>18)',fs=11,tc='#0369a1',rx=7),
        box(20,176,235,36,'#dcfce7','#16a34a',label='ORM +: читаемость, безопасность,\nмиграции, переносимость БД',fs=11,tc='#15803d'),
        box(285,176,235,36,'#fee2e2','#dc2626',label='SQL +: полный контроль,\nсложные запросы, производительность',fs=11,tc='#991b1b'),
    ]
    return svg(540, 226, ''.join(parts))


def d_requests():
    parts = [
        lbl(270,18,'Библиотека requests: HTTP-запросы',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import requests\nr = requests.get("https://api.example.com/data", headers={"Authorization":"Bearer TOKEN"})',fs=11,tc='#94a3b8',rx=7),
        box(20,80,120,34,'#dcfce7','#16a34a',label='GET',fs=13,tc='#15803d',rx=15),
        box(150,80,120,34,'#e0f2fe','#0284c7',label='POST',fs=13,tc='#0369a1',rx=15),
        box(280,80,120,34,'#fef9c3','#ca8a04',label='PUT/PATCH',fs=13,tc='#854d0e',rx=15),
        box(410,80,110,34,'#fee2e2','#dc2626',label='DELETE',fs=13,tc='#991b1b',rx=15),
        box(20,122,235,44,'#f0fdf4','#16a34a',label='r.status_code  →  200\nr.json()  →  dict\nr.text  →  строка\nr.headers  →  dict',fs=11,tc='#15803d',rx=6),
        box(285,122,235,44,'#eff6ff','#0284c7',label='requests.post(url, json=data)\nrequests.get(url, params={"k":"v"})\nsession=requests.Session()',fs=11,tc='#0369a1',rx=6),
        box(20,174,500,34,'#fef9c3','#ca8a04',label='Обработка: if r.status_code==200: data=r.json()\nr.raise_for_status()  — исключение при ошибке 4xx/5xx',fs=11,tc='#854d0e',rx=6),
    ]
    return svg(540, 222, ''.join(parts))


def d_rest():
    parts = [
        lbl(270,18,'REST API: методы и коды ответа',14,'#1e293b'),
        box(20,36,100,30,'#dcfce7','#16a34a',label='GET',fs=13,tc='#15803d',rx=5),
        lbl(200,51,'Получить ресурс (безопасный)',11,'#334155','start'),
        box(20,74,100,30,'#e0f2fe','#0284c7',label='POST',fs=13,tc='#0369a1',rx=5),
        lbl(200,89,'Создать ресурс',11,'#334155','start'),
        box(20,112,100,30,'#fef9c3','#ca8a04',label='PUT',fs=13,tc='#854d0e',rx=5),
        lbl(200,127,'Заменить полностью',11,'#334155','start'),
        box(20,150,100,30,'#ede9fe','#7c3aed',label='PATCH',fs=13,tc='#4c1d95',rx=5),
        lbl(200,165,'Частичное обновление',11,'#334155','start'),
        box(20,188,100,30,'#fee2e2','#dc2626',label='DELETE',fs=13,tc='#991b1b',rx=5),
        lbl(200,203,'Удалить ресурс',11,'#334155','start'),
        box(330,36,80,30,'#dcfce7','#16a34a',label='200 OK',fs=11,tc='#15803d',rx=5),
        lbl(450,51,'Успех',11,'#475569','start'),
        box(330,74,80,30,'#dcfce7','#16a34a',label='201 Created',fs=11,tc='#15803d',rx=5),
        lbl(450,89,'Создан',11,'#475569','start'),
        box(330,112,80,30,'#fef9c3','#ca8a04',label='400 Bad Req',fs=11,tc='#854d0e',rx=5),
        lbl(450,127,'Плохой запрос',11,'#475569','start'),
        box(330,150,80,30,'#fee2e2','#dc2626',label='401/403',fs=11,tc='#991b1b',rx=5),
        lbl(450,165,'Не авторизован',11,'#475569','start'),
        box(330,188,80,30,'#fee2e2','#dc2626',label='404 Not Found',fs=11,tc='#991b1b',rx=5),
        lbl(450,203,'Не найден',11,'#475569','start'),
        box(20,226,500,28,'#fff7ed','#ea580c',label='JSON — стандартный формат REST. URL: /api/users/{id}  |  Версионирование: /api/v2/...',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 266, ''.join(parts))


def d_argparse():
    parts = [
        lbl(270,18,'argparse: аргументы командной строки',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import argparse\nparser=argparse.ArgumentParser(description="Описание программы")',fs=11,tc='#94a3b8',rx=7),
        box(20,80,235,44,'#e0f2fe','#0284c7',label='Позиционный аргумент:\nparser.add_argument("filename")\nargs.filename',fs=11,tc='#0369a1',rx=6),
        box(285,80,235,44,'#dcfce7','#16a34a',label='Ключевой аргумент:\nparser.add_argument("--count",type=int,default=1)\nargs.count',fs=11,tc='#15803d',rx=6),
        box(20,132,235,40,'#fef9c3','#ca8a04',label='Флаг (bool):\nparser.add_argument("--verbose","-v",\naction="store_true")',fs=11,tc='#854d0e',rx=6),
        box(285,132,235,40,'#ede9fe','#7c3aed',label='Запуск:\npython prog.py file.txt --count=5 -v\nargs=parser.parse_args()',fs=11,tc='#4c1d95',rx=6),
        box(20,180,500,28,'#fee2e2','#dc2626',label='parser.parse_known_args()  — игнорировать неизвестные | subparsers — подкоманды (git commit, git push...)',fs=11,tc='#991b1b',rx=5),
    ]
    return svg(540, 222, ''.join(parts))


def d_pathlib():
    parts = [
        lbl(270,18,'pathlib: объектно-ориентированная работа с путями',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='from pathlib import Path\np = Path("/home/user/docs/report.txt")',fs=12,tc='#94a3b8',rx=7),
        box(20,80,235,36,'#e0f2fe','#0284c7',label='p.name  →  "report.txt"\np.stem  →  "report"\np.suffix  →  ".txt"',fs=11,tc='#0369a1',rx=6),
        box(285,80,235,36,'#dcfce7','#16a34a',label='p.parent  →  Path("/home/user/docs")\np.parts  →  кортеж\np / "sub" / "f.txt"  — соединить',fs=11,tc='#15803d',rx=6),
        box(20,124,235,38,'#fef9c3','#ca8a04',label='p.exists()  | p.is_file()  | p.is_dir()\np.mkdir(parents=True,exist_ok=True)',fs=11,tc='#854d0e',rx=6),
        box(285,124,235,38,'#ede9fe','#7c3aed',label='p.read_text(encoding="utf-8")\np.write_text("данные")\nlist(p.glob("**/*.py"))',fs=11,tc='#4c1d95',rx=6),
        box(20,170,500,28,'#fee2e2','#dc2626',label='Path.cwd() — текущий каталог | Path.home() — домашний каталог пользователя',fs=11,tc='#991b1b',rx=5),
    ]
    return svg(540, 212, ''.join(parts))


def d_bs4():
    parts = [
        lbl(270,18,'BeautifulSoup: парсинг HTML',14,'#1e293b'),
        box(20,36,500,30,'#1e293b','#0f172a',label='from bs4 import BeautifulSoup; soup=BeautifulSoup(html,"html.parser")',fs=11,tc='#94a3b8',rx=7),
        box(20,74,235,40,'#e0f2fe','#0284c7',label='soup.find("a")  — первый тег\nsoup.find_all("p")  — все теги',fs=11,tc='#0369a1',rx=6),
        box(285,74,235,40,'#dcfce7','#16a34a',label='soup.select("div.card a")  — CSS-селектор\nsoup.select_one("h1")  — первый',fs=11,tc='#15803d',rx=6),
        box(20,122,235,40,'#fef9c3','#ca8a04',label='tag.text  — текст внутри тега\ntag["href"]  — атрибут\ntag.get("href","#")  — безопасно',fs=11,tc='#854d0e',rx=6),
        box(285,122,235,40,'#ede9fe','#7c3aed',label='for tag in soup.find_all("a"):\n    url=tag.get("href","")\n    print(tag.text,url)',fs=11,tc='#4c1d95',rx=6),
        box(20,170,500,30,'#fee2e2','#dc2626',label='Парсеры: "html.parser" (встроен) | "lxml" (быстрее) | "html5lib" (толерантный)',fs=11,tc='#991b1b',rx=5),
        box(20,208,500,28,'#fff7ed','#ea580c',label='requests.get(url).text → передать в BeautifulSoup для парсинга веб-страниц',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 250, ''.join(parts))


def d_logging():
    rows=[('DEBUG',10,'#e0f2fe','#0284c7','#0369a1'),
          ('INFO',20,'#dcfce7','#16a34a','#15803d'),
          ('WARNING',30,'#fef9c3','#ca8a04','#854d0e'),
          ('ERROR',40,'#fee2e2','#dc2626','#991b1b'),
          ('CRITICAL',50,'#fdf2f8','#9333ea','#6b21a8')]
    parts = [lbl(270,18,'Уровни логирования Python',14,'#1e293b')]
    for i,(name,lvl,f,s,tc) in enumerate(rows):
        y=34+i*34
        parts.append(box(20,y,90,28,f,s,label=name,fs=12,tc=tc,rx=5))
        parts.append(lbl(130,y+14,str(lvl),11,'#475569'))
        descs=['Подробный дебаг','Нормальная работа','Что-то необычное','Ошибка, программа работает','Критично, возможна остановка']
        parts.append(lbl(250,y+14,descs[i],11,'#334155','start'))
    parts += [
        box(20,206,500,36,'#1e293b','#0f172a',label='import logging\nlogging.basicConfig(level=logging.DEBUG,format="%(asctime)s %(levelname)s %(message)s")',fs=11,tc='#94a3b8',rx=7),
        box(20,250,235,36,'#f0fdf4','#16a34a',label='logging.info("Сообщение")\nlogging.error("Ошибка",exc_info=True)',fs=11,tc='#15803d',rx=6),
        box(285,250,235,36,'#eff6ff','#0284c7',label='logger=logging.getLogger(__name__)\nFileHandler, StreamHandler',fs=11,tc='#0369a1',rx=6),
    ]
    return svg(540, 300, ''.join(parts))


def d_profiling():
    parts = [
        lbl(270,18,'Профилирование и оптимизация Python',14,'#1e293b'),
        box(20,36,235,40,'#e0f2fe','#0284c7',label='timeit — точное время\ntimeit.timeit("1+1",number=1000000)',fs=11,tc='#0369a1',rx=7),
        box(285,36,235,40,'#dcfce7','#16a34a',label='time.perf_counter()\nВременной блок кода',fs=11,tc='#15803d',rx=7),
        box(20,84,235,40,'#fef9c3','#ca8a04',label='cProfile — статистика вызовов\npython -m cProfile -s cumtime app.py',fs=11,tc='#854d0e',rx=7),
        box(285,84,235,40,'#ede9fe','#7c3aed',label='memory_profiler — расход RAM\n@profile декоратор',fs=11,tc='#4c1d95',rx=7),
        box(20,132,500,36,'#1e293b','#0f172a',label='python -m cProfile script.py  |  %timeit в Jupyter  |  line_profiler для построчного анализа',fs=11,tc='#94a3b8',rx=7),
        lbl(270,182,'Основные советы оптимизации:',12,'#334155'),
        box(20,192,235,40,'#f0fdf4','#16a34a',label='set/dict вместо list для поиска\nlist comprehension вместо for+append',fs=11,tc='#15803d',rx=6),
        box(285,192,235,40,'#eff6ff','#0284c7',label='NumPy вместо циклов по числам\ngenerators вместо списков (RAM)',fs=11,tc='#0369a1',rx=6),
    ]
    return svg(540, 246, ''.join(parts))


def d_numpy():
    parts = [
        lbl(270,18,'NumPy ndarray: массивы и операции',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import numpy as np\na=np.array([1,2,3]);  m=np.zeros((3,3));  r=np.arange(0,10,0.5)',fs=11,tc='#94a3b8',rx=7),
        box(20,80,235,40,'#e0f2fe','#0284c7',label='a.shape  (строки,столбцы)\na.dtype  float64,int32...\na.ndim   число измерений',fs=11,tc='#0369a1',rx=6),
        box(285,80,235,40,'#dcfce7','#16a34a',label='a*2  a+b  a@b  — векторизация\nnp.sum(a)  np.mean(a)\nnp.dot(a,b)  — скалярное произв.',fs=11,tc='#15803d',rx=6),
        box(20,128,235,40,'#fef9c3','#ca8a04',label='Индексация:\na[1,2]  a[0:2,:]  a[a>5]\nFancy: a[[0,2,4]]',fs=11,tc='#854d0e',rx=6),
        box(285,128,235,40,'#ede9fe','#7c3aed',label='a.reshape(3,4)\na.T  — транспонирование\nnp.concatenate([a,b])',fs=11,tc='#4c1d95',rx=6),
        box(20,176,500,28,'#fee2e2','#dc2626',label='NumPy в 10-100 раз быстрее Python-циклов. Хранится в C-массиве, нет boxing/unboxing!',fs=11,tc='#991b1b',rx=5),
    ]
    return svg(540, 218, ''.join(parts))


def d_pandas():
    parts = [
        lbl(270,18,'Pandas DataFrame: табличные данные',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import pandas as pd\ndf=pd.read_csv("data.csv")  |  df=pd.DataFrame({"A":[1,2],"B":[3,4]})',fs=11,tc='#94a3b8',rx=7),
        box(20,80,235,44,'#e0f2fe','#0284c7',label='Выбор:\ndf["col"]  — Series\ndf[["c1","c2"]]  — DataFrame',fs=11,tc='#0369a1',rx=6),
        box(285,80,235,44,'#dcfce7','#16a34a',label='Фильтрация:\ndf[df["age"]>18]\ndf.query("age>18 and city==\'MSK\'")',fs=11,tc='#15803d',rx=6),
        box(20,132,235,40,'#fef9c3','#ca8a04',label='df.groupby("city").agg({"sal":"mean"})\ndf.pivot_table()',fs=11,tc='#854d0e',rx=6),
        box(285,132,235,40,'#ede9fe','#7c3aed',label='df.merge(df2,on="id",how="left")\ndf.join(df2)\npd.concat([df1,df2])',fs=11,tc='#4c1d95',rx=6),
        box(20,180,500,28,'#fff7ed','#ea580c',label='df.info()  df.describe()  df.isna().sum()  df.dropna()  df.fillna(0)',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 222, ''.join(parts))


def d_matplotlib():
    parts = [
        lbl(270,18,'matplotlib и seaborn: визуализация данных',14,'#1e293b'),
        box(20,36,155,36,'#e0f2fe','#0284c7',label='plt.plot()\nлинейный график',fs=11,tc='#0369a1',rx=6),
        box(193,36,155,36,'#dcfce7','#16a34a',label='plt.scatter()\nточечная диаграмма',fs=11,tc='#15803d',rx=6),
        box(366,36,155,36,'#fef9c3','#ca8a04',label='plt.bar()\nстолбчатая диаграмма',fs=11,tc='#854d0e',rx=6),
        box(20,80,155,36,'#ede9fe','#7c3aed',label='plt.hist()\nгистограмма',fs=11,tc='#4c1d95',rx=6),
        box(193,80,155,36,'#fee2e2','#dc2626',label='plt.pie()\nкруговая диаграмма',fs=11,tc='#991b1b',rx=6),
        box(366,80,155,36,'#fff7ed','#ea580c',label='plt.imshow()\nизображение/тепловая карта',fs=11,tc='#9a3412',rx=6),
        box(20,124,500,40,'#1e293b','#0f172a',label='fig,ax=plt.subplots(1,2,figsize=(10,4))\nax[0].plot(x,y,label="данные");ax[0].set_xlabel("X");plt.legend();plt.show()',fs=11,tc='#94a3b8',rx=7),
        box(20,172,500,36,'#dcfce7','#16a34a',label='seaborn: sns.heatmap(corr)  |  sns.boxplot(data=df)  |  sns.pairplot(df)\nSeaborn надстройка над matplotlib, красивее по умолчанию',fs=11,tc='#15803d',rx=6),
    ]
    return svg(540, 222, ''.join(parts))


def d_bits():
    parts = [
        lbl(270,18,'Системы счисления и битовые операции',14,'#1e293b'),
        box(20,36,155,40,'#e0f2fe','#0284c7',label='0b1010  двоичное\nbin(10) = "0b1010"',fs=11,tc='#0369a1'),
        box(193,36,155,40,'#dcfce7','#16a34a',label='0o17  восьмеричное\noct(15) = "0o17"',fs=11,tc='#15803d'),
        box(366,36,155,40,'#fef9c3','#ca8a04',label='0xFF  шестнадцатеричное\nhex(255) = "0xff"',fs=11,tc='#854d0e'),
        box(20,86,500,36,'#1e293b','#0f172a',label='10 = 1010₂ = 12₈ = A₁₆    |    int("FF",16)=255    |    int("1010",2)=10',fs=11,tc='#94a3b8',rx=7),
        lbl(270,136,'Битовые операторы:',12,'#334155'),
        box(20,146,95,28,'#e0f2fe','#0284c7',label='& AND',fs=12,tc='#0369a1',rx=5),
        box(123,146,95,28,'#dcfce7','#16a34a',label='| OR',fs=12,tc='#15803d',rx=5),
        box(226,146,95,28,'#ede9fe','#7c3aed',label='^ XOR',fs=12,tc='#4c1d95',rx=5),
        box(329,146,95,28,'#fee2e2','#dc2626',label='~ NOT',fs=12,tc='#991b1b',rx=5),
        box(20,182,235,28,'#fef9c3','#ca8a04',label='<< сдвиг влево (×2)',fs=12,tc='#854d0e',rx=5),
        box(285,182,235,28,'#fff7ed','#ea580c',label='>> сдвиг вправо (÷2)',fs=12,tc='#9a3412',rx=5),
        box(20,218,500,28,'#f8fafc','#e2e8f0',label='5 & 3 = 1  |  5 | 3 = 7  |  5 ^ 3 = 6  |  n<<1 = n*2  (быстрее умножения!)',fs=11,tc='#334155',rx=5),
    ]
    return svg(540, 258, ''.join(parts))


def d_hashlib():
    parts = [
        lbl(270,18,'hashlib: хеширование и безопасные пароли',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import hashlib\nhashlib.sha256(b"text").hexdigest()  →  строка из 64 hex-символов',fs=11,tc='#94a3b8',rx=7),
        box(20,80,235,36,'#fee2e2','#dc2626',label='MD5, SHA-1\nНЕ для паролей! Взломаны.\nТолько для контрольных сумм.',fs=11,tc='#991b1b',rx=6),
        box(285,80,235,36,'#dcfce7','#16a34a',label='SHA-256, SHA-3\nДля файлов и данных.\nСоврем. безопасные алгоритмы.',fs=11,tc='#15803d',rx=6),
        lbl(270,130,'Пароли — только через bcrypt/Argon2:',12,'#334155'),
        box(20,140,500,36,'#1e293b','#0f172a',label='import bcrypt\nhashed=bcrypt.hashpw(pwd.encode(),bcrypt.gensalt())\nbcrypt.checkpw(pwd.encode(),hashed)',fs=11,tc='#94a3b8',rx=7),
        box(20,184,500,36,'#fef9c3','#ca8a04',label='Соль (salt) — случайные байты, добавляемые к паролю перед хешированием.\nЗащищает от rainbow-table атак.',fs=11,tc='#854d0e',rx=6),
        box(20,228,235,28,'#e0f2fe','#0284c7',label='HMAC: подпись сообщений',fs=11,tc='#0369a1'),
        box(285,228,235,28,'#dcfce7','#16a34a',label='secrets.token_hex()  — крипто-случайность',fs=11,tc='#15803d'),
    ]
    return svg(540, 270, ''.join(parts))


def d_metaclass():
    parts = [
        lbl(270,18,'Метаклассы: классы классов',14,'#1e293b'),
        box(20,36,235,40,'#e0f2fe','#0284c7',label='type — метакласс по умолчанию\ntype(obj)→класс | type("X",(B,),{})',fs=11,tc='#0369a1',rx=7),
        box(285,36,235,40,'#dcfce7','#16a34a',label='Объект → Класс → Метакласс → type\ntype создаёт классы в Python',fs=11,tc='#15803d',rx=7),
        box(20,84,500,56,'#1e293b','#0f172a',label='class Meta(type):\n    def __new__(mcs,name,bases,ns):\n        ns["created_at"]=datetime.now()\n        return super().__new__(mcs,name,bases,ns)\nclass MyClass(metaclass=Meta): pass',fs=11,tc='#94a3b8',rx=7),
        box(20,148,235,44,'#ede9fe','#7c3aed',label='Когда нужен метакласс:\nАвторегистрация подклассов\nВалидация методов',fs=11,tc='#4c1d95',rx=6),
        box(285,148,235,44,'#fef9c3','#ca8a04',label='Часто проще:\n@classmethod __init_subclass__\nили декораторы класса',fs=11,tc='#854d0e',rx=6),
    ]
    return svg(540, 208, ''.join(parts))


def d_gen_pipeline():
    parts = [
        lbl(270,18,'Пайплайн генераторов: потоковая обработка',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='# Каждый генератор обрабатывает один элемент за раз — O(1) память!',fs=11,tc='#94a3b8',rx=7),
        box(20,80,155,40,'#e0f2fe','#0284c7',label='Источник\nopen("log.txt")',fs=12,tc='#0369a1',rx=7),
        arr(175,100,215,100),
        box(215,80,155,40,'#dcfce7','#16a34a',label='Фильтр\n(l for l in f\nif "ERROR" in l)',fs=11,tc='#15803d',rx=7),
        arr(370,100,410,100),
        box(410,80,110,40,'#fef9c3','#ca8a04',label='Потребитель\nfor l in gen',fs=12,tc='#854d0e',rx=7),
        box(20,130,500,44,'#1e293b','#0f172a',label='lines=(l.strip() for l in open("f.txt"))   # gen\nerrors=(l for l in lines if "ERROR" in l)   # gen\nfor e in errors: process(e)  # только тут читаем файл!',fs=11,tc='#94a3b8',rx=7),
        box(20,182,235,36,'#dcfce7','#16a34a',label='itertools.chain(g1,g2)  — соединить\nitertools.islice(g,10)  — первые 10',fs=11,tc='#15803d',rx=6),
        box(285,182,235,36,'#e0f2fe','#0284c7',label='itertools.groupby(data,key)\nitertools.product(a,b)  — декарт',fs=11,tc='#0369a1',rx=6),
    ]
    return svg(540, 232, ''.join(parts))


def d_pure_functions():
    parts = [
        lbl(270,18,'Чистые функции и функциональная композиция',14,'#1e293b'),
        box(20,36,235,50,'#dcfce7','#16a34a',label='Чистая функция:\n- нет побочных эффектов\n- тот же вход → тот же выход\ndef add(a,b): return a+b',fs=11,tc='#15803d',rx=7),
        box(285,36,235,50,'#fee2e2','#dc2626',label='Нечистая функция:\nчитает/пишет глобальную переменную\nprint(), random(), datetime.now()\nменяет входные данные!',fs=11,tc='#991b1b',rx=7),
        lbl(270,102,'map / filter / reduce:',12,'#334155'),
        box(20,112,155,36,'#e0f2fe','#0284c7',label='list(map(str,nums))\n→ ["1","2","3"]',fs=11,tc='#0369a1',rx=6),
        box(193,112,155,36,'#ede9fe','#7c3aed',label='list(filter(bool,lst))\n→ убрать Falsy',fs=11,tc='#4c1d95',rx=6),
        box(366,112,155,36,'#fef9c3','#ca8a04',label='reduce(lambda a,b:a+b,[1,2,3])\n→ 6',fs=11,tc='#854d0e',rx=6),
        lbl(270,162,'Композиция функций:',12,'#334155'),
        box(20,172,500,40,'#1e293b','#0f172a',label='from functools import reduce\ncompose=lambda *fs: reduce(lambda f,g: lambda x: f(g(x)),fs)\nupperstrip=compose(str.upper,str.strip)\nupperstrip("  hello  ")  →  "HELLO"',fs=11,tc='#94a3b8',rx=7),
    ]
    return svg(540, 228, ''.join(parts))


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
    ([106],          '<h3>SQLite3 CRUD diagram</h3>',       '<h3>sqlite3: CRUD с базой данных</h3>',        d_sqlite3),
    ([107,120],      '<h3>ORM vs SQL diagram</h3>',         '<h3>ORM vs SQL: сравнение подходов</h3>',      d_orm),
    ([108],          '<h3>requests HTTP diagram</h3>',      '<h3>requests: HTTP-запросы</h3>',              d_requests),
    ([191],          '<h3>REST API methods</h3>',           '<h3>REST API: методы и коды ответа</h3>',      d_rest),
    ([110],          '<h3>argparse diagram</h3>',           '<h3>argparse: аргументы командной строки</h3>',d_argparse),
    ([111],          '<h3>pathlib diagram</h3>',            '<h3>pathlib: работа с путями</h3>',            d_pathlib),
    ([113],          '<h3>BeautifulSoup diagram</h3>',      '<h3>BeautifulSoup: парсинг HTML</h3>',         d_bs4),
    ([114,201,202],  '<h3>Logging levels diagram</h3>',     '<h3>Уровни логирования Python</h3>',           d_logging),
    ([115,203],      '<h3>Profiling tools diagram</h3>',    '<h3>Профилирование Python</h3>',               d_profiling),
    ([118,192,193],  '<h3>NumPy ndarray diagram</h3>',      '<h3>NumPy ndarray: массивы</h3>',              d_numpy),
    ([119,194,195],  '<h3>Pandas DataFrame diagram</h3>',   '<h3>Pandas DataFrame: таблицы</h3>',           d_pandas),
    ([124,125],      '<h3>matplotlib seaborn chart types</h3>','<h3>matplotlib и seaborn: визуализация</h3>',d_matplotlib),
    ([92],           '<h3>Number systems and bit ops</h3>', '<h3>Системы счисления и битовые операции</h3>',d_bits),
    ([130,204],      '<h3>Hashing and secure passwords</h3>','<h3>Хеширование и безопасные пароли</h3>',   d_hashlib),
    ([129],          '<h3>Metaclass hierarchy</h3>',        '<h3>Метаклассы Python</h3>',                  d_metaclass),
    ([132],          '<h3>Generator pipeline diagram</h3>', '<h3>Пайплайн генераторов</h3>',               d_gen_pipeline),
    ([128],          '<h3>Pure functions and composition</h3>','<h3>Чистые функции и композиция</h3>',     d_pure_functions),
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

print(f'\nFix5: исправлено {updated}, пропущено {skipped}')
