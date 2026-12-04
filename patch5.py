# -*- coding: utf-8 -*-
"""Patch 5: tools, DB, HTTP, NumPy, Pandas, viz, advanced"""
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
    dk='stroke-dasharray="5,4"' if dash else ''
    return f'<path d="{d}" stroke="{c}" stroke-width="1.5" fill="none" marker-end="url(#{m})" {dk}/>'


# ─── diagrams ────────────────────────────────────────────────────────────────

def d_sqlite():
    parts = [
        lbl(270,18,'sqlite3: CRUD operatsii',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='import sqlite3\nconn=sqlite3.connect("db.sqlite3")  |  cur=conn.cursor()',fs=12,tc='#94a3b8',rx=7),
        box(20,92,117,36,'#dcfce7','#16a34a',label='CREATE\ncur.execute(\n"CREATE TABLE...")',fs=10,tc='#15803d'),
        box(144,92,117,36,'#e0f2fe','#0284c7',label='INSERT\ncur.execute(\n"INSERT...",(v,))',fs=10,tc='#0369a1'),
        box(268,92,117,36,'#fef9c3','#ca8a04',label='SELECT\ncur.execute(\n"SELECT ...")\nfetchall()',fs=10,tc='#854d0e'),
        box(392,92,128,36,'#fee2e2','#dc2626',label='UPDATE / DELETE\ncur.execute(\n"UPDATE ...",(v,id))',fs=10,tc='#991b1b'),
        box(20,140,500,44,'#ede9fe','#7c3aed',label='Parametrizatsiya (bezopasno!): cur.execute("SELECT * FROM t WHERE id=?", (42,))\nNIKOGDA ne: "... WHERE id="+str(id)  -- SQL-inyektsiya!',fs=11,tc='#4c1d95',rx=7),
        box(20,194,235,36,'#dcfce7','#16a34a',label='conn.commit()  -- sokhranit\nconn.close()   -- zakryt',fs=11,tc='#15803d',rx=5),
        box(285,194,235,36,'#fff7ed','#ea580c',label='with conn:  -- avto-commit\n  cur.execute(...)',fs=11,tc='#9a3412',rx=5),
    ]
    return svg(540, 246, ''.join(parts))


def d_orm():
    parts = [
        lbl(270,18,'ORM vs SQL: abstraktsiya BD',14,'#1e293b'),
        box(20,36,235,80,'#fee2e2','#dc2626',label='Chistyy SQL:\nSELECT * FROM users\nWHERE age > 18\nORDER BY name;\n# Rabotayet tolko s SQL',fs=11,tc='#991b1b',rx=7),
        arr(255,76,285,76),
        box(285,36,235,80,'#dcfce7','#16a34a',label='ORM (SQLAlchemy/Django):\nUser.query\n  .filter(User.age>18)\n  .order_by(User.name)\n# Rabotayet s lyuboy BD!',fs=11,tc='#15803d',rx=7),
        box(20,128,500,44,'#1e293b','#0f172a',label='# Patterb Repository - izoliruyem BD logiku:\nclass UserRepo:\n    def get_adults(self): return session.query(User).filter(User.age>18).all()',fs=11,tc='#94a3b8',rx=7),
        box(20,182,235,44,'#e0f2fe','#0284c7',label='ORM plyusy:\nBezopasnost, portabilnost\nOOP-stil, migr.',fs=11,tc='#0369a1',rx=5),
        box(285,182,235,44,'#fef9c3','#ca8a04',label='SQL plyusy:\nSkorost, kontrol\nSlozhnye zaprosy\nJOINs',fs=11,tc='#854d0e',rx=5),
    ]
    return svg(540, 242, ''.join(parts))


def d_requests():
    parts = [
        lbl(270,18,'requests: HTTP-zapros v Python',14,'#1e293b'),
        box(20,36,500,44,'#e0f2fe','#0284c7',label='import requests\nr = requests.get("https://api.example.com/data", params={"q":"python"}, timeout=5)',fs=12,tc='#0369a1',rx=7),
        arr(270,80,270,104,'#059669','ag'),
        box(20,104,500,44,'#dcfce7','#16a34a',label='r.status_code -> 200 | r.json() -> dict | r.text -> str | r.content -> bytes\nr.headers["Content-Type"]  |  r.raise_for_status()  -> isklyucheniye pri 4xx/5xx',fs=11,tc='#15803d',rx=7),
        box(20,160,235,44,'#fef9c3','#ca8a04',label='POST:\nrequests.post(url,\n  json={"k":"v"},\n  headers={"Auth":"token"})',fs=11,tc='#854d0e',rx=6),
        box(285,160,235,44,'#ede9fe','#7c3aed',label='Session (keep-alive):\nwith requests.Session() as s:\n  s.headers["X"]=v\n  s.get(url1); s.get(url2)',fs=11,tc='#4c1d95',rx=6),
        box(20,214,500,26,'#fee2e2','#dc2626',label='timeout=5 -- vsegda stavit! | verify=False -- otkl. TLS (tolko dlya testa)',fs=11,tc='#991b1b',rx=5),
    ]
    return svg(540, 256, ''.join(parts))


def d_rest_api():
    parts = [lbl(270,18,'REST API: arkhitektura i metody',14,'#1e293b')]
    methods = [
        ('GET',   '#dcfce7','#16a34a','#15803d', '/users/42','Poluchit resurs'),
        ('POST',  '#e0f2fe','#0284c7','#0369a1', '/users','Sozdat novyy'),
        ('PUT',   '#fef9c3','#ca8a04','#854d0e', '/users/42','Zamenit tsyelikoom'),
        ('PATCH', '#ede9fe','#7c3aed','#4c1d95', '/users/42','Chastichno obnovit'),
        ('DELETE','#fee2e2','#dc2626','#991b1b', '/users/42','Udalit'),
    ]
    for i,(m,f,s,tc,url,desc) in enumerate(methods):
        y=40+i*38
        parts.append(box(20,y,70,30,f,s,label=m,fs=12,tc=tc))
        parts.append(box(98,y,130,30,'#f1f5f9','#94a3b8',label=url,fs=11,tc='#475569'))
        parts.append(box(236,y,284,30,'#f8fafc','#e2e8f0',label=desc,fs=11,tc='#334155'))
    parts.append(box(20,234,500,44,'#1e293b','#0f172a',label='Otvet: {"id":42,"name":"Anna"}  | Status: 200 OK | 201 Created | 400 Bad Req | 404 Not Found | 500 Error',fs=11,tc='#94a3b8',rx=7))
    parts.append(box(20,288,500,26,'#fef9c3','#ca8a04',label='REST: stateless, JSON, resursy = URL-puti, CRUD = HTTP-metody',fs=11,tc='#854d0e',rx=5))
    return svg(540, 330, ''.join(parts))


def d_argparse():
    parts = [
        lbl(270,18,'argparse: argumenty komandnoy stroki',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='python script.py input.txt -o out.csv --verbose --count 5',fs=12,tc='#94a3b8',rx=7),
        box(20,92,500,56,'#ede9fe','#7c3aed',label='import argparse\nparser = argparse.ArgumentParser(description="Opisaniye")\nparser.add_argument("input")               # pozitsionnyy\nparser.add_argument("-o","--output")       # imenovannyy\nparser.add_argument("--verbose",action="store_true")  # flag\nparser.add_argument("--count",type=int,default=1)',fs=11,tc='#4c1d95',rx=7),
        arr(270,148,270,170),
        box(20,170,500,36,'#dcfce7','#16a34a',label='args = parser.parse_args()\nprint(args.input, args.output, args.verbose, args.count)',fs=11,tc='#15803d',rx=7),
        box(20,216,500,26,'#fef9c3','#ca8a04',label='--help avto-generiruyetsya! | subparsers dlya komandy: git commit, git push',fs=11,tc='#854d0e',rx=5),
    ]
    return svg(540, 258, ''.join(parts))


def d_pathlib():
    parts = [
        lbl(270,18,'pathlib: sovremennyy rabota s putyami',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='from pathlib import Path\np = Path("/home/user/docs/file.txt")',fs=12,tc='#94a3b8',rx=7),
        box(20,84,235,88,'#e0f2fe','#0284c7',label='Informatsiya:\np.name -> "file.txt"\np.stem -> "file"\np.suffix -> ".txt"\np.parent -> Path("/home/user/docs")\np.exists() -> True/False',fs=11,tc='#0369a1',rx=6),
        box(285,84,235,88,'#dcfce7','#16a34a',label='Operatsii:\np.read_text(encoding="utf-8")\np.write_text("data")\np.mkdir(parents=True)\np / "subdir" / "f.txt"  # konkatenatsiya!\nlist(p.glob("*.py"))',fs=11,tc='#15803d',rx=6),
        box(20,182,500,36,'#ede9fe','#7c3aed',label='Path(__file__).parent  -- katalog tekushchego skripta | Path.home()  -- domashn katalog',fs=11,tc='#4c1d95',rx=5),
        box(20,226,500,26,'#fef9c3','#ca8a04',label='pathlib luchshe os.path: chitayemyy sintaksis, krossplatform, OOP',fs=11,tc='#854d0e',rx=5),
    ]
    return svg(540, 268, ''.join(parts))


def d_bs4():
    parts = [
        lbl(270,18,'BeautifulSoup: parsing HTML',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='from bs4 import BeautifulSoup\nsoup = BeautifulSoup(html_str, "html.parser")',fs=12,tc='#94a3b8',rx=7),
        box(20,84,235,88,'#e0f2fe','#0284c7',label='Poisk elementov:\nsoup.find("h1")\nsoup.find_all("a")\nsoup.select("div.price")\nsoup.select_one("#main")',fs=11,tc='#0369a1',rx=6),
        box(285,84,235,88,'#dcfce7','#16a34a',label='Atributy i tekst:\ntag.text  -- tekst\ntag.get_text(strip=True)\ntag["href"]  -- atribut\ntag.attrs   -- vse attrib',fs=11,tc='#15803d',rx=6),
        box(20,182,500,44,'#ede9fe','#7c3aed',label='Tsepochka BS4:\nimport requests\nr = requests.get(url)\nsoup = BeautifulSoup(r.text, "html.parser")\nfor link in soup.find_all("a"): print(link["href"])',fs=11,tc='#4c1d95',rx=7),
        box(20,236,500,26,'#fef9c3','#ca8a04',label='lxml-parser bystree: BeautifulSoup(html, "lxml")  | pip install lxml',fs=11,tc='#854d0e',rx=5),
    ]
    return svg(540, 278, ''.join(parts))


def d_logging():
    parts = [
        lbl(270,18,'Loggirovanie: urovni i obrabotchiki',14,'#1e293b'),
    ]
    levels = [
        ('DEBUG',  10,'#f1f5f9','#94a3b8','#475569','Otladka, podrobno'),
        ('INFO',   20,'#e0f2fe','#0284c7','#0369a1','Normalnaya rabota'),
        ('WARNING',30,'#fef9c3','#ca8a04','#854d0e','Vnimanie, no rab'),
        ('ERROR',  40,'#fed7aa','#ea580c','#9a3412','Oshibka, chast ne rab'),
        ('CRITICAL',50,'#fecaca','#dc2626','#991b1b','Kritich, vsyo upalo'),
    ]
    for i,(name,num,f,s,tc,desc) in enumerate(levels):
        y = 38+i*34
        parts.append(box(20,y,90,28,f,s,label=name,fs=11,tc=tc))
        parts.append(box(118,y,40,28,'#f8fafc','#e2e8f0',label=str(num),fs=11,tc='#475569'))
        parts.append(box(166,y,354,28,'#f8fafc','#e2e8f0',label=desc,fs=11,tc='#334155'))
    parts.append(box(20,212,500,56,'#1e293b','#0f172a',
        label='import logging\nlogging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")\nlogger=logging.getLogger(__name__)\nlogger.info("Start") | logger.error("Oshibka: %s", e)',fs=11,tc='#94a3b8',rx=7))
    parts.append(box(20,278,500,26,'#dcfce7','#16a34a',
        label='Handlers: StreamHandler(stdout) | FileHandler("app.log") | RotatingFileHandler',fs=11,tc='#15803d',rx=5))
    return svg(540, 320, ''.join(parts))


def d_profiling():
    parts = [
        lbl(270,18,'Profirovanie: naydi uzkoe gorlyshko',14,'#1e293b'),
        box(20,36,235,56,'#e0f2fe','#0284c7',label='timeit: izmerenie vremeni\nimport timeit\nt=timeit.timeit("sorted(lst)",\n  setup="lst=range(1000)",\n  number=1000)\nprint(t/1000, "s per call")',fs=11,tc='#0369a1',rx=7),
        box(285,36,235,56,'#dcfce7','#16a34a',label='cProfile: profil vsego\nimport cProfile\ncProfile.run("main()")\n# ili:\npython -m cProfile -s cumtime\n  script.py | head -20',fs=11,tc='#15803d',rx=7),
        box(20,104,500,44,'#ede9fe','#7c3aed',label='pstats: analiz rezultatov cProfile\nimport pstats, io\nstream=io.StringIO()\nstats=pstats.Stats(pr,stream=stream).sort_stats("cumulative")\nstats.print_stats(10)  # top 10 samykh medlennykh funktsiy',fs=11,tc='#4c1d95',rx=7),
        box(20,158,235,36,'#fef9c3','#ca8a04',label='line_profiler: @profile\n%lprun -f func main()',fs=11,tc='#854d0e',rx=5),
        box(285,158,235,36,'#fee2e2','#dc2626',label='memory_profiler: @profile\nrazmer pamyati po strokam',fs=11,tc='#991b1b',rx=5),
        box(20,204,500,26,'#f1f5f9','#94a3b8',label='Pravilo: sначala izmerish, potom optimiziruy! Ne uygaday gde medlenno.',fs=11,tc='#334155',rx=5),
    ]
    return svg(540, 246, ''.join(parts))


def d_numpy():
    parts = [
        lbl(270,18,'NumPy: ndarray i operatsii',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import numpy as np  |  a=np.array([1,2,3,4,5])  |  m=np.zeros((3,4))',fs=12,tc='#94a3b8',rx=7),
    ]
    # visual array
    vals=[1,2,3,4,5]; bw=60; ox=90
    for i,v in enumerate(vals):
        parts.append(box(ox+i*bw,84,bw-3,36,'#e0f2fe','#0284c7',label=str(v),fs=16,tc='#0369a1'))
        parts.append(lbl(ox+i*bw+(bw-3)//2,128,f'[{i}]',10,'#94a3b8'))
    parts += [
        lbl(270,144,'Vektor a = np.array([1,2,3,4,5])   dtype=int64   shape=(5,)',11,'#475569'),
        box(20,156,235,80,'#dcfce7','#16a34a',label='Operatsii (vectorized):\na*2 -> [2,4,6,8,10]\na+a -> [2,4,6,8,10]\nnp.sqrt(a) -> [...]\na[a>2]  -> [3,4,5]  (mask)',fs=11,tc='#15803d',rx=6),
        box(285,156,235,80,'#fef9c3','#ca8a04',label='2D matritsa:\nm=np.zeros((3,4))\nm.shape -> (3,4)\nm[0,:]  -> 1ya strok\nm[:,1]  -> 2y stolbets\nm.T     -> transponirov',fs=11,tc='#854d0e',rx=6),
        box(20,246,500,26,'#ede9fe','#7c3aed',label='np.dot(a,b) matrichnoye umnozhenie | np.sum/mean/std/max/min/argmax',fs=11,tc='#4c1d95',rx=5),
    ]
    return svg(540, 288, ''.join(parts))


def d_pandas():
    parts = [
        lbl(270,18,'Pandas: DataFrame - tablitsa dannykh',14,'#1e293b'),
        box(20,36,500,36,'#1e293b','#0f172a',label='import pandas as pd  |  df=pd.read_csv("data.csv")  |  df=pd.DataFrame({"A":[1,2],"B":[3,4]})',fs=12,tc='#94a3b8',rx=7),
    ]
    # draw mini DataFrame
    cols3=['name','age','city']; rows3=[('Anna',21,'MSK'),('Bob',25,'SPB'),('Carl',19,'EKB')]
    cw3=110; oy3=84
    for j,c in enumerate(cols3):
        parts.append(box(90+j*cw3,oy3,cw3-3,28,'#e0f2fe','#0284c7',label=c,fs=11,tc='#0369a1'))
    for i,(n,a,c) in enumerate(rows3):
        parts.append(lbl(68,oy3+32+i*30,str(i),11,'#94a3b8'))
        for j,v in enumerate([n,str(a),c]):
            parts.append(box(90+j*cw3,oy3+32+i*30,cw3-3,26,'#f8fafc','#e2e8f0',label=v,fs=11,tc='#334155'))
    parts += [
        box(20,190,235,70,'#dcfce7','#16a34a',label='Filtratsiya:\ndf[df["age"]>20]\ndf.loc[0,"name"]\ndf.iloc[0:2, 1:]\ndf.query("age>20")',fs=11,tc='#15803d',rx=6),
        box(285,190,235,70,'#fef9c3','#ca8a04',label='Gruppirovka:\ndf.groupby("city").mean()\ndf.sort_values("age")\ndf.isna().sum()  -- NaN\ndf.fillna(0)',fs=11,tc='#854d0e',rx=6),
        box(20,270,500,26,'#ede9fe','#7c3aed',label='df.to_csv("out.csv") | df.to_excel("out.xlsx") | pd.merge(df1,df2,on="id")',fs=11,tc='#4c1d95',rx=5),
    ]
    return svg(540, 312, ''.join(parts))


def d_matplotlib():
    parts = [
        lbl(270,18,'matplotlib / seaborn: vizualizatsiya',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='import matplotlib.pyplot as plt\nimport seaborn as sns  |  sns.set_theme()',fs=12,tc='#94a3b8',rx=7),
    ]
    charts = [
        ('Line','#e0f2fe','#0284c7','#0369a1','plt.plot(x,y)\nTrend, dinamika'),
        ('Bar', '#dcfce7','#16a34a','#15803d','plt.bar(x,h)\nSravneniye'),
        ('Hist','#fef9c3','#ca8a04','#854d0e','plt.hist(data,bins)\nRaspredeleniye'),
        ('Scatter','#ede9fe','#7c3aed','#4c1d95','plt.scatter(x,y)\nKorrelyatsiya'),
        ('Heatmap','#fee2e2','#dc2626','#991b1b','sns.heatmap(df)\nMatritsa korrelyatsiy'),
    ]
    cw4=98
    for i,(name,f,s,tc,code) in enumerate(charts):
        parts.append(box(20+i*(cw4+2),92,cw4,64,f,s,label=f'{name}\n{code}',fs=10,tc=tc,rx=6))
    parts += [
        box(20,168,500,44,'#f8fafc','#e2e8f0',label='plt.figure(figsize=(10,6))\nplt.title("Title") | plt.xlabel("X") | plt.ylabel("Y") | plt.legend()\nplt.savefig("plot.png",dpi=150) | plt.show()',fs=11,tc='#334155',rx=7),
        box(20,222,500,26,'#fef9c3','#ca8a04',label='seaborn = krasivee + statstic: sns.boxplot | violinplot | pairplot | regplot',fs=11,tc='#854d0e',rx=5),
    ]
    return svg(540, 264, ''.join(parts))


def d_bits():
    parts = [
        lbl(270,18,'Sistemy schisleniya i bitovye operatsii',14,'#1e293b'),
        box(20,36,155,56,'#e0f2fe','#0284c7',label='Desyatichnoye\n42\nOsnovaniye 10',fs=12,tc='#0369a1',rx=6),
        box(193,36,155,56,'#dcfce7','#16a34a',label='Dvoichnoye\n0b101010\n42 v dv-nom',fs=12,tc='#15803d',rx=6),
        box(366,36,155,56,'#ede9fe','#7c3aed',label='Shestnadtsat\n0x2A\n42 v hex',fs=12,tc='#4c1d95',rx=6),
        lbl(270,106,'Bitovye operatsii:',12,'#334155'),
        box(20,118,155,34,'#fef9c3','#ca8a04',label='a & b  -- AND\n(oba bita = 1)',fs=11,tc='#854d0e'),
        box(193,118,155,34,'#fee2e2','#dc2626',label='a | b  -- OR\n(khot odin = 1)',fs=11,tc='#991b1b'),
        box(366,118,155,34,'#fff7ed','#ea580c',label='a ^ b  -- XOR\n(raznye bity)',fs=11,tc='#9a3412'),
        box(20,160,155,34,'#f1f5f9','#94a3b8',label='~a  -- NOT\n(invert vse)',fs=11,tc='#475569'),
        box(193,160,155,34,'#e0f2fe','#0284c7',label='a << n  -- sdvig\nvlevo (*2^n)',fs=11,tc='#0369a1'),
        box(366,160,155,34,'#dcfce7','#16a34a',label='a >> n  -- sdvig\nvpravo (//2^n)',fs=11,tc='#15803d'),
        box(20,204,500,30,'#f1f5f9','#94a3b8',label='bin(42)="0b101010" | hex(42)="0x2a" | int("101010",2)=42 | int("2a",16)=42',fs=11,tc='#334155',rx=5),
    ]
    return svg(540, 250, ''.join(parts))


def d_hashlib():
    parts = [
        lbl(270,18,'Kheshirovaniye i bezopasnyye paroli',14,'#1e293b'),
        box(20,36,200,34,'#e0f2fe','#0284c7',label='Otkrytyy tekst: "password123"',fs=11,tc='#0369a1'),
        arr(220,53,260,53),
        box(260,36,260,34,'#1e293b','#0f172a',label='hashlib.sha256(text.encode()).hexdigest()',fs=10,tc='#94a3b8'),
        arr(270,70,270,90,'#059669','ag'),
        box(100,90,340,30,'#fee2e2','#dc2626',label='ef92b778bafe771...  (khesh - nelzya obratit!)',fs=11,tc='#991b1b'),
        box(20,136,500,44,'#fef9c3','#ca8a04',label='NIKOGDA ne khranit paroli otkryto!\nIspolzovat: bcrypt / argon2 / hashlib.pbkdf2_hmac -- oni MEDLENNYE spetsyalno!',fs=11,tc='#854d0e',rx=7),
        box(20,190,235,52,'#dcfce7','#16a34a',label='HMAC (podpis):\nimport hmac\nhmac.new(key,msg,"sha256")\n-> proverka tselostnosti',fs=11,tc='#15803d',rx=6),
        box(285,190,235,52,'#ede9fe','#7c3aed',label='secrets (kriptobezop):\nsecrets.token_hex(32)\nsecrets.token_urlsafe()\n-> bezop. tokeny',fs=11,tc='#4c1d95',rx=6),
    ]
    return svg(540, 258, ''.join(parts))


def d_metaclass():
    parts = [
        lbl(270,18,'Metaklass: klass dlya klassov',14,'#1e293b'),
        box(160,36,220,40,'#1e293b','#0f172a',label='type  -- bazovyy metaklass vsego',fs=12,tc='#e2e8f0',rx=7),
        path('M 200 76 L 120 110','#64748b','ah'),
        path('M 280 76 L 360 110','#64748b','ah'),
        box(60,110,140,40,'#e0f2fe','#0284c7',label='MyMeta\n(nasledulet type)',fs=11,tc='#0369a1',rx=6),
        box(300,110,140,40,'#dcfce7','#16a34a',label='class MyClass\n(metaclass=MyMeta)',fs=11,tc='#15803d',rx=6),
        path('M 380 150 L 380 184','#64748b','ah'),
        box(300,184,140,40,'#ede9fe','#7c3aed',label='obj = MyClass()\n(ekzemplyar)',fs=11,tc='#4c1d95',rx=6),
        box(20,238,500,44,'#1e293b','#0f172a',label='class Meta(type):\n    def __new__(mcs,name,bases,ns): ...\n# __init_subclass__: prosche dlya ogranich nasledovaniya',fs=11,tc='#94a3b8',rx=7),
        box(20,292,500,26,'#fef9c3','#ca8a04',label='type(x) -> klass | type("Name",(Base,),{"attr":v}) -> sozdayot klass dinamicheski',fs=11,tc='#854d0e',rx=5),
    ]
    return svg(540, 334, ''.join(parts))


def d_gen_pipeline():
    parts = [
        lbl(270,18,'Generatornyy pipelain: ленивая обраб',14,'#1e293b'),
        box(20,36,500,44,'#1e293b','#0f172a',label='def read_lines(f): yield from open(f)        # chitat po odnomu\ndef parse(lines):  yield from (l.strip() for l in lines if l.strip())\ndef filter_big(items,n): yield from (x for x in items if len(x)>n)',fs=11,tc='#94a3b8',rx=7),
        arr(270,80,270,104,'#059669','ag'),
        box(20,104,500,36,'#dcfce7','#16a34a',label='pipeline = filter_big(parse(read_lines("data.txt")), 5)\nfor item in pipeline: process(item)  # pamyat O(1) - ne zagruzhayet ves fayl!',fs=11,tc='#15803d',rx=7),
        lbl(270,158,'send() - peredacha znacheniya v generator:',12,'#334155'),
        box(20,170,500,56,'#ede9fe','#7c3aed',label='def accumulator():\n    total=0\n    while True:\n        val = yield total   # yield vozvrashchayet, a poluchayet cherez send\n        total += val\nacc=accumulator(); next(acc)  # zapustit do yield\nacc.send(10)  # -> 10  |  acc.send(5)  -> 15',fs=11,tc='#4c1d95',rx=7),
    ]
    return svg(540, 242, ''.join(parts))


def d_pure_func():
    parts = [
        lbl(270,18,'Funktsional. programm: chist. funktsii i kompozitsiya',14,'#1e293b'),
        box(20,36,235,60,'#fee2e2','#dc2626',label='Nechistaya (side effects):\ndef add_to_db(user):\n    db.insert(user)  # menyayet vneshne!',fs=11,tc='#991b1b',rx=6),
        box(285,36,235,60,'#dcfce7','#16a34a',label='Chistaya (pure):\ndef format_name(name):\n    return name.strip().title()\n# vsegda odin output dlya odnog input',fs=11,tc='#15803d',rx=6),
        lbl(270,112,'Kompozitsiya funktsiy:',12,'#334155'),
        box(20,124,500,44,'#ede9fe','#7c3aed',label='# Pipe-style (functools.reduce):\ndef pipe(*fns): return lambda x: reduce(lambda v,f: f(v), fns, x)\nresult = pipe(str.strip, str.upper, lambda s: s+"!")(input_str)',fs=11,tc='#4c1d95',rx=7),
        box(20,178,235,44,'#e0f2fe','#0284c7',label='Karrirovanie (currying):\ndef mul(x): return lambda y: x*y\ndouble = mul(2)\ndouble(5)  -> 10',fs=11,tc='#0369a1',rx=6),
        box(285,178,235,44,'#fef9c3','#ca8a04',label='map/filter/reduce:\nlist(map(f, lst))\nlist(filter(pred, lst))\nreduce(op.add, lst)',fs=11,tc='#854d0e',rx=6),
    ]
    return svg(540, 238, ''.join(parts))


# ─── patch map ───────────────────────────────────────────────────────────────

PATCHES = {
    106: ('<h3>SQLite3 CRUD diagram</h3>', d_sqlite),
    107: ('<h3>ORM vs SQL diagram</h3>', d_orm),
    108: ('<h3>requests HTTP diagram</h3>', d_requests),
    191: ('<h3>REST API methods</h3>', d_rest_api),
    110: ('<h3>argparse diagram</h3>', d_argparse),
    111: ('<h3>pathlib diagram</h3>', d_pathlib),
    113: ('<h3>BeautifulSoup diagram</h3>', d_bs4),
    114: ('<h3>Logging levels diagram</h3>', d_logging),
    201: ('<h3>Logging levels diagram</h3>', d_logging),
    202: ('<h3>Logging levels diagram</h3>', d_logging),
    115: ('<h3>Profiling tools diagram</h3>', d_profiling),
    203: ('<h3>Profiling tools diagram</h3>', d_profiling),
    118: ('<h3>NumPy ndarray diagram</h3>', d_numpy),
    192: ('<h3>NumPy ndarray diagram</h3>', d_numpy),
    193: ('<h3>NumPy ndarray diagram</h3>', d_numpy),
    119: ('<h3>Pandas DataFrame diagram</h3>', d_pandas),
    194: ('<h3>Pandas DataFrame diagram</h3>', d_pandas),
    195: ('<h3>Pandas DataFrame diagram</h3>', d_pandas),
    120: ('<h3>ORM vs SQL diagram</h3>', d_orm),
    124: ('<h3>matplotlib seaborn chart types</h3>', d_matplotlib),
    125: ('<h3>matplotlib seaborn chart types</h3>', d_matplotlib),
    92:  ('<h3>Number systems and bit ops</h3>', d_bits),
    130: ('<h3>Hashing and secure passwords</h3>', d_hashlib),
    204: ('<h3>Hashing and secure passwords</h3>', d_hashlib),
    129: ('<h3>Metaclass hierarchy</h3>', d_metaclass),
    132: ('<h3>Generator pipeline diagram</h3>', d_gen_pipeline),
    128: ('<h3>Pure functions and composition</h3>', d_pure_func),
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

print(f'\nPatch 5: updated={updated}, skipped={skipped}')
