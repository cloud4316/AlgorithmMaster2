"""Сверка доверенного комплекта моделей с результатом локального обучения."""
import argparse
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
from threadpoolctl import threadpool_limits
from ml_service.train_model import ROOT, XCOL, read

def compare(folder):
    expected = json.loads((Path(__file__).parent / 'ml_service/model_hashes.json').read_text())
    data = ROOT / 'data.csv'
    reference = json.loads((ROOT / 'results/metrics.json').read_text())
    if hashlib.sha256(data.read_bytes()).hexdigest() != expected['data']:
        raise ValueError('Используйте контрольный набор.')
    x = read(data)[XCOL]
    with threadpool_limits(1):
        for i in range(1,7):
            name = f'model{i}.joblib'
            model = folder / name
            if hashlib.sha256(model.read_bytes()).hexdigest() != expected[name]:
                raise ValueError(f'Контрольная сумма {name} не совпадает.')
            packaged = joblib.load(model)
            local = joblib.load(ROOT / 'results' / name)
            np.testing.assert_allclose(packaged.predict_proba(x),local.predict_proba(x),atol=1e-6)
            print(name, 'OK', reference['models'][i-1]['name'])

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    compare(parser.parse_args().folder)
