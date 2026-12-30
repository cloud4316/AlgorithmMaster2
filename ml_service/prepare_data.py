# Иванников Алексей Антонович
# ВКР «Разработка интеллектуальной веб-платформы для обучения с автоматической проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости»
import sys
import pandas as pd
from ml_service.train_model import ROOT,COLS
# Убираем исходные идентификаторы, точные даты, номера работ и ненужные поля.
def prepare(source):
    raw=pd.read_csv(source,sep=';')
    raw['group_id']=pd.factorize(raw.student_hash)[0]+1
    raw['difficulty']=raw.difficulty.map({'easy':0,'medium':1,'hard':2})
    assert raw.group_id.min()>0 and raw.difficulty.notna().all()
    raw[COLS].sample(frac=1,random_state=42).to_csv(ROOT/'data.csv',sep=';',index=False,lineterminator='\n')

def download():
    # Только фиксированный источник. Если автор обновил таблицу, не подменяем данные эксперимента.
    import hashlib,io,requests
    url='https://raw.githubusercontent.com/cloud4316/AlgorithmMaster2/main/ml_service/data/solution_outcomes.csv'
    response=requests.get(url,timeout=40)
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest()!='eb290eac1db45c23d3809043673d8ed71e25d8275330c0963fde07ec58bdde3f':
        raise ValueError('Источник изменился. Для повторения нужна исходная выгрузка с ожидаемой контрольной суммой.')
    return io.BytesIO(response.content)

if __name__=='__main__':
    prepare(download() if sys.argv[1:] == ['--download'] else sys.argv[1])
