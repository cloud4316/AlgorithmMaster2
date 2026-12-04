import os, django, time, json
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
django.setup()
from works.models import PracticalWork, WorkQuestion
from works.ai_checker import load_work_tests

w = PracticalWork.objects.create(
    title='ТЕСТ_АВТОТЕСТЫ_Временная',
    description='<p>Напишите программу, которая считывает целое число n и выводит квадрат числа в формате: Квадрат: n*n.</p>',
    language='python', topic='other', difficulty='easy')
wid = w.id
print(f"Создана работа id={wid}, жду автогенерацию (пул + тесты)...")

pool_n = tests_n = 0
for i in range(36):  # до ~6 минут
    time.sleep(10)
    pool_n = WorkQuestion.objects.filter(work=w).count()
    tests_n = len(load_work_tests(wid))
    if pool_n and tests_n:
        break
print(f"Пул: {pool_n} вопросов, тесты: {tests_n}")
for t in load_work_tests(wid):
    print(f"  input={t['input']!r} expected={t['expected']!r}")

# проверка эталоном: верное решение проходит, неверное — нет
from works.ai_checker import check_solution_with_tests
good = "n = int(input())\nprint(f'Квадрат: {n*n}')"
bad = "n = int(input())\nprint(n + 1)"
r1 = check_solution_with_tests(good, wid)
r2 = check_solution_with_tests(bad, wid)
print("Верное решение:", r1.get('passed'), f"({r1.get('passed_count', '?')}/{r1.get('total', '?')})")
print("Неверное решение:", r2.get('passed'), f"({r2.get('passed_count', '?')}/{r2.get('total', '?')})")

# уборка
w.delete()
with open('works/test_data/auto_tests.json', encoding='utf-8') as f:
    data = json.load(f)
data.pop(str(wid), None)
with open('works/test_data/auto_tests.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
print("Тестовая работа и её тесты удалены")
