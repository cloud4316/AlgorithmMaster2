# Иванников Алексей Антонович
# ВКР «Разработка интеллектуальной веб-платформы для обучения с автоматической проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости»
import os, sys, webbrowser, threading
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
os.environ.update(DJANGO_SETTINGS_MODULE='review_settings', LOKY_MAX_CPU_COUNT='2')
import django
django.setup()
from django.core.management import call_command

def init():
    from django.contrib.auth.models import User
    from works.models import PracticalWork,UserProgress
    from django.db import transaction
    call_command('migrate',interactive=False,verbosity=0)
    call_command('collectstatic',interactive=False,verbosity=0)
    with transaction.atomic():
        if User.objects.exists():
            return
        for i,(name,role) in enumerate([('student_demo','Студент'),('teacher_demo','Преподаватель'),('admin_demo','Администратор')]):
            user=User.objects.create_user(name,password='DemoStudy'+str(i+1)+'!',first_name=role,last_name='Демо',is_staff=i>0,is_superuser=i==2)
            UserProgress.objects.update_or_create(user=user,defaults={'group':'Демо' if not i else ''})
        if not PracticalWork.objects.exists():
            PracticalWork.objects.bulk_create([PracticalWork(title='Сумма чисел',order=1,difficulty='easy',description='Найдите сумму двух целых чисел.'),PracticalWork(title='Поиск максимума',order=2,description='Найдите наибольшее число списка.')])

if __name__=='__main__':
    if not Path('ml_service/local/results/metrics.json').exists():
        import runpy
        runpy.run_module('prepare',run_name='__main__')
    action=sys.argv[1] if len(sys.argv)>1 else 'start'
    if action=='train':
        from ml_service.train_model import train
        train()
    elif action=='check':
        call_command('check')
    elif action in ['start','init','serve']:
        init()
        if action!='init':
            if action=='start':
                threading.Timer(2,lambda:webbrowser.open('http://127.0.0.1:8000/ml/')).start()
            call_command('runserver','127.0.0.1:8000',use_reloader=False)
    else:
        raise SystemExit('start | serve | init | train | check')
