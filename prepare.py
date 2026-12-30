"""Подготовить контрольную выборку и модели при первом запуске."""
import hashlib
from ml_service.prepare_data import prepare, download
from ml_service.train_model import ROOT, train
import os
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "2")

if __name__ == "__main__":
    data = ROOT / "data.csv"
    source = ROOT.parent / "data" / "solution_outcomes.csv"
    results = ROOT / "results"
    if not data.exists():
        if source.exists() and hashlib.sha256(source.read_bytes()).hexdigest() != "eb290eac1db45c23d3809043673d8ed71e25d8275330c0963fde07ec58bdde3f":
            raise ValueError("Контрольная сумма исходного файла не совпадает")
        prepare(source if source.exists() else download())
    if hashlib.sha256(data.read_bytes()).hexdigest() != "f9b2f0f04574a359aa06fa58f51bd0735aebf444582660fabf1cc5e418b254b4":
        raise ValueError("Проверьте data.csv. Для собственной выборки используйте панель преподавателя.")
    expected = ["metrics.json", "predictions.csv"] + [f"model{i}.joblib" for i in range(1, 7)]
    if not all((results / name).is_file() for name in expected):
        train()
