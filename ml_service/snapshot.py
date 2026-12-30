# Иванников Алексей Антонович
# ВКР «Разработка интеллектуальной веб-платформы для обучения с автоматической проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости»
"""Подготовка выборки на компьютере колледжа из отдельной копии SQLite."""
import argparse
import io
import sqlite3
from pathlib import Path
from collections import defaultdict, Counter, deque
from contextlib import closing
from itertools import groupby
import pandas as pd
from .train_model import COLS,read

QUERY = """
SELECT s.student_id,s.work_id,s.submitted_at,s.status,w.difficulty,w.max_score
FROM works_solution AS s JOIN works_practicalwork AS w ON w.id=s.work_id
WHERE s.status IN ('correct','incorrect','partially_correct') AND w.language='python'
ORDER BY s.submitted_at,s.id LIMIT 10001
"""

def features(records):
    # Результаты всех одновременных сдач становятся доступны только после пакета.
    records=sorted(records,key=lambda item:item[2])
    ids={}
    recent=defaultdict(lambda:deque(maxlen=3))
    total,passed,work_n,work_ok,pair_n,pair_ok=[Counter() for _ in range(6)]
    last={}
    for stamp,batch in groupby(records,key=lambda item:item[2]):
        rows=list(batch)
        for u,w,_,state,level,maximum in rows:
            key=u,w
            n=total[u]
            others=work_n[w]-pair_n[key]
            history=recent[u]
            previous=last.get(key)
            yield [ids.setdefault(u,len(ids)+1),n,round((passed[u]+1)/(n+2),4),
                   round(sum(history)/len(history),4) if history else None,
                   pair_n[key]+1,previous[1] if previous else None,
                   round((stamp-previous[0]).total_seconds()/60,1) if previous else None,
                   round((work_ok[w]-pair_ok[key])/others,4) if others else None,
                   {'easy':0,'medium':1,'hard':2}.get(level),maximum,int(state=='correct')]
        for u,w,_,state,level,maximum in rows:
            ok=int(state=='correct')
            total[u]+=1
            passed[u]+=ok
            recent[u].append(ok)
            pair_n[u,w]+=1
            pair_ok[u,w]+=ok
            work_n[w]+=1
            work_ok[w]+=ok
            last[u,w]=(stamp,ok)

def extract(source):
    source=Path(source).resolve(strict=True)
    # Соединение только на чтение. В запрос не входят ФИО, тексты и файлы решений.
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA trusted_schema=OFF')
        rows=db.execute(QUERY).fetchall()
    if not 50<=len(rows)<=10000:
        raise ValueError(f'Число завершённых решений Python — {len(rows)}. Нужна выборка от 50 до 10000.')
    dated=[(u,w,pd.to_datetime(t,utc=True),s,l,m) for u,w,t,s,l,m in rows]
    if any(pd.isna(r[2]) for r in dated):
        raise ValueError('У решения отсутствует дата сдачи.')
    frame=pd.DataFrame(features(dated),columns=COLS).sample(frac=1,random_state=42)
    content=frame.to_csv(index=False,sep=';',lineterminator='\n')
    read(io.StringIO(content))
    return content

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    try:
        if args.output.suffix.lower()!='.csv':
            raise ValueError('Выберите новый файл CSV.')
        data=extract(args.database)
        with args.output.open('x',encoding='utf8',newline='') as f:
            f.write(data)
        print('Сохранено строк:',len(data.splitlines())-1)
    except (ValueError,sqlite3.Error,OSError) as exc:
        parser.error(str(exc))
if __name__=='__main__':
    main()
