# -*- coding: utf-8 -*-
import os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django; django.setup()
from works.models import TheoryLesson, TheoryModule, Subject

# Найти предмет "Основы Python"
subjects = Subject.objects.all()
for s in subjects:
    print(f"Subject id={s.id}: {s.name}")

print()

# Найти модули предмета
for s in subjects:
    if 'python' in s.name.lower() or 'питон' in s.name.lower() or 'основ' in s.name.lower():
        print(f"\n=== Subject: {s.name} (id={s.id}) ===")
        modules = TheoryModule.objects.filter(subject=s).order_by('order')
        for m in modules:
            lessons = TheoryLesson.objects.filter(module=m).order_by('order')
            print(f"  Module [{m.id}]: {m.title} ({lessons.count()} уроков)")
            for l in lessons:
                # Проверим что есть в уроке
                has_practice = '<h3>Задание' in l.content or 'Практик' in l.content or 'задач' in l.content.lower()
                has_svg = '<img' in l.content and 'diagrams' in l.content
                has_code = '<pre>' in l.content or '<code>' in l.content
                print(f"    [{l.id}] {l.title} | практика={'ДА' if has_practice else 'НЕТ'} | svg={'ДА' if has_svg else 'НЕТ'} | код={'ДА' if has_code else 'НЕТ'} | len={len(l.content)}")
