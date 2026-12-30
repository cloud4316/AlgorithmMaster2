# Иванников Алексей Антонович
# ВКР «Разработка интеллектуальной веб-платформы для обучения с автоматической проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости»
"""Обучение, независимые по студентам фолды и сохранение результатов."""
from pathlib import Path
import json, hashlib, time
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import GroupKFold
from sklearn.metrics import accuracy_score, roc_auc_score, f1_score, confusion_matrix, roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.inspection import permutation_importance
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent / 'local'
ROOT.mkdir(exist_ok=True)
XCOL = 'prev_solutions prev_correct_share last3_correct_share attempt_no prev_attempt_correct minutes_since_prev_attempt others_correct_share difficulty max_score'.split()
COLS = ['group_id', *XCOL, 'target_correct']
NAMES = ['Большинство','Логистическая регрессия','Случайный лес','Градиентный бустинг','MLP 16','MLP 32 × 16']

def read(path):
    frame = pd.read_csv(path, sep=';', nrows=10001)
    if list(frame)!=COLS or not 50<=len(frame)<=10000:
        raise ValueError('Ожидается от 50 до 10 000 строк по образцу CSV.')
    frame = frame.apply(pd.to_numeric,errors='raise')
    if not frame.target_correct.isin([0,1]).all() or frame.group_id.isna().any() or frame.group_id.nunique()<5:
        raise ValueError('Нужны бинарная цель и минимум пять групп.')
    if (frame.abs()>1e8).any().any() or frame[XCOL].isna().all().any():
        raise ValueError('Проверьте диапазоны и пустые столбцы.')
    for c in ['prev_correct_share','last3_correct_share','prev_attempt_correct','others_correct_share']:
        if not frame[c].dropna().between(0,1).all():
            raise ValueError('Доли должны находиться в интервале от 0 до 1.')
    for field in ['group_id','prev_solutions','attempt_no','difficulty','max_score']:
        values=frame[field]
        if values.isna().any() or (values%1!=0).any() or (values<0).any():
            raise ValueError('Ожидается целое неотрицательное поле '+field)
    if (frame.attempt_no<1).any() or (frame.attempt_no>frame.prev_solutions+1).any():
        raise ValueError('Номер попытки не согласуется с историей.')
    if not frame.difficulty.isin([0,1,2]).all() or (frame.max_score<=0).any():
        raise ValueError('Проверьте сложность и максимальный балл.')
    if (frame.minutes_since_prev_attempt<0).any() or not frame.prev_attempt_correct.dropna().isin([0,1]).all():
        raise ValueError('Проверьте прошлые попытки.')
    return frame

def create(i):
    # Преобразования подгоняются заново внутри каждого обучающего блока.
    models = [DummyClassifier(strategy='most_frequent'), LogisticRegression(max_iter=500),
              RandomForestClassifier(n_estimators=150,min_samples_leaf=6,random_state=42),
              HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=9,random_state=42),
              MLPClassifier((16,),random_state=42,max_iter=500,tol=.001,alpha=.1),
              MLPClassifier((32,16),random_state=42,max_iter=500,tol=.001,alpha=.1)]
    return make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),models[i])

def train(source=ROOT/'data.csv', out=ROOT/'results'):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    data=read(source)
    x,y,g=data[XCOL],data.target_correct,data.group_id
    folds=list(GroupKFold(5).split(x,y,g))
    for tr,te in folds:
        if min(y.iloc[tr].nunique(),y.iloc[te].nunique())<2:
            raise ValueError('Нужны оба класса в каждом блоке.')
        assert set(g.iloc[tr]).isdisjoint(g.iloc[te])
    result={'sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),
            'rows':len(x),'groups':int(g.nunique()),'positive':int(y.sum()),'models':[]}
    predictions=pd.DataFrame({'target':y})
    with threadpool_limits(limits=1):
        for i,name in enumerate(NAMES):
            start=time.perf_counter()
            prob=np.zeros(len(y))
            scores=[]
            ranks=[]
            for j,(tr,te) in enumerate(folds):
                model=create(i).fit(x.iloc[tr],y.iloc[tr])
                prob[te]=model.predict_proba(x.iloc[te])[:,1]
                predictions.loc[te,'fold']=j+1
                scores.append(accuracy_score(y.iloc[te],prob[te]>=.5))
                if i==5:
                    ranks.append(permutation_importance(model,x.iloc[te],y.iloc[te],
                        scoring='accuracy',n_repeats=5,random_state=42).importances_mean)
            # Финальная модель служит для применения. Для оценки используются только отложенные ответы.
            final=create(i).fit(x,y)
            joblib.dump(final,out/f'model{i+1}.joblib',compress=3)
            predictions[f'p{i+1}']=prob
            item=dict(id=i+1,name=name,accuracy=accuracy_score(y,prob>=.5),
                      auc=roc_auc_score(y,prob),f1=f1_score(y,prob>=.5),
                      confusion=confusion_matrix(y,prob>=.5).tolist(),folds=scores,
                      seconds=round(time.perf_counter()-start,3))
            if ranks:
                item['importance']=dict(zip(XCOL,np.mean(ranks,axis=0)))
                item['loss']=final[-1].loss_curve_
            result['models'].append(item)
            print(name,item['accuracy'],item['auc'],flush=True)
    predictions.to_csv(out/'predictions.csv',index=False)
    (out/'metrics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    return result

if __name__=='__main__':
    train()
