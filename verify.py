"""Проверка локального комплекта после python main.py init."""
import main
from django.test import Client
from ml_service.train_model import ROOT,read, XCOL
from sklearn.metrics import accuracy_score,roc_auc_score,f1_score
from sklearn.model_selection import GroupKFold
import hashlib,json,numpy as np,pandas as pd,joblib,sys
from threadpoolctl import threadpool_limits
d=read(ROOT/'data.csv')
stats=json.loads((ROOT/'results/metrics.json').read_text(encoding='utf8'))
assert stats['sha256']==hashlib.sha256((ROOT/'data.csv').read_bytes()).hexdigest()
o=pd.read_csv(ROOT/'results/predictions.csv')
assert np.array_equal(o.target,d.target_correct)
assert o.groupby(d.group_id).fold.nunique().max()==1
with threadpool_limits(1):
    for m in stats['models']:
        n=m['id']
        p=o[f'p{n}']
        assert np.allclose([accuracy_score(o.target,p>=.5),roc_auc_score(o.target,p),f1_score(o.target,p>=.5)],[m['accuracy'],m['auc'],m['f1']])
        fitted=joblib.load(ROOT/f'results/model{n}.joblib')
        assert np.isfinite(fitted.predict_proba(d[XCOL])).all()
print('OK: 6 models, groups, data and metrics')
for i,name in enumerate(['student_demo','teacher_demo','admin_demo']):
    c=Client()
    assert c.login(username=name,password=f'DemoStudy{i+1}!')
    assert c.get('/ml/').status_code==(200 if i else 403)
    if i:
        page=c.get('/teacher/gradebook/')
        assert page.status_code==200 and 'Прогноз' in page.content.decode()
        assert c.post('/ml/',{'action':'load','model':4}).status_code==302
        assert c.session['idx']==4
        for key in ['csv','model','predictions','metrics']:
            assert c.get('/ml/',{'get':key}).status_code==200
print('OK: roles, gradebook, model selection and downloads')
if '--full' in sys.argv:
    with (ROOT/'data.csv').open('rb') as f:
        assert c.post('/ml/',{'action':'train','csv':f}).status_code==302
    folder=ROOT/'runs'/c.session['run']/'results'
    assert np.allclose(pd.read_csv(folder/'predictions.csv'),o,atol=1e-6)
    assert c.post('/ml/',{'action':'reset'}).status_code==302
    print('OK: CSV upload, training, saved predictions and reset')
