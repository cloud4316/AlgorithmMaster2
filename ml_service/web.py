# Иванников Алексей Антонович
# ВКР «Разработка интеллектуальной веб-платформы для обучения с автоматической проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости»
from django.shortcuts import render, redirect
from django.http import FileResponse,HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.utils.timezone import now
from works.models import Solution,PracticalWork
from django.contrib.auth.models import User
from .train_model import ROOT,read,train,XCOL
from pathlib import Path
from uuid import uuid4
import json, joblib, pandas as pd

def paths(request):
    # Файлы вычисляются сервером. Загрузка произвольных pickle через форму запрещена.
    base=ROOT/'runs'/request.session['run'] if 'run' in request.session else ROOT
    return base/'data.csv',base/'results'

def estimate(students,work,folder,index):
    # Считаем признаки для следующей сдачи только по завершённым проверкам.
    if not students or not work:
        return []
    history={s.pk:[] for s in students}
    all_work=[]
    for sol in Solution.objects.filter(status__in=['correct','incorrect','partially_correct']).order_by('submitted_at','pk').values_list('student_id','work_id','submitted_at','status'):
        u,w,t,state=sol
        ok=int(state=='correct')
        if u in history:
            history[u].append((w,t,ok))
        if w==work.pk:
            all_work.append((u,ok))
    rows=[]
    for s in students:
        h=history[s.pk]
        prev=[r for r in h if r[0]==work.pk]
        other=[v for u,v in all_work if u!=s.pk]
        rows.append([len(h),round((sum(r[2] for r in h)+1)/(len(h)+2),4),
            round(sum(r[2] for r in h[-3:])/min(len(h),3),4) if h else None,
            len(prev)+1,prev[-1][2] if prev else None,
            round((now()-prev[-1][1]).total_seconds()/60,1) if prev else None,
            round(sum(other)/len(other),4) if other else None,
            {'easy':0,'medium':1,'hard':2}.get(work.difficulty,1),work.max_score])
    model=joblib.load(folder/f'model{index}.joblib')
    scores=model.predict_proba(pd.DataFrame(rows,columns=XCOL,dtype=float))[:,1]
    return [f'{p:.1%}'+(' • нет истории' if not r[0] else '') for p,r in zip(scores,rows)]

@login_required
def panel(request):
    if not request.user.is_staff:
        return HttpResponseForbidden('Доступ преподавателя')
    src,out=paths(request)
    error=''
    if request.method=='POST':
        try:
            action=request.POST.get('action')
            if action=='reset':
                request.session.pop('run',None)
            elif action=='train':
                run=uuid4().hex
                folder=ROOT/'runs'/run
                file=request.FILES.get('csv')
                if file and file.size>2000000:
                    raise ValueError('Размер CSV ограничен 2 МБ.')
                data=read(file or src)
                folder.mkdir(parents=True)
                data.to_csv(folder/'data.csv',sep=';',index=False,lineterminator='\n')
                train(folder/'data.csv',folder/'results')
                request.session['run']=run
            elif action=='load':
                idx=int(request.POST['model'])
                if idx not in range(1,7):
                    raise ValueError('Выберите модель.')
                joblib.load(out/f'model{idx}.joblib')
                request.session['idx']=idx
            return redirect('ml')
        except (ValueError,KeyError,UnicodeError) as exc:
            error='Проверьте CSV и параметры. '+str(exc)[:160]
    idx=request.session.get('idx',6)
    files={'csv':src,'metrics':out/'metrics.json','predictions':out/'predictions.csv','model':out/f'model{idx}.joblib'}
    if request.GET.get('get') in files:
        return FileResponse(files[request.GET['get']].open('rb'),as_attachment=True)
    stats=json.loads(files['metrics'].read_text(encoding='utf8'))
    works=PracticalWork.objects.filter(is_active=True,language='python')
    work=next((w for w in works if str(w.pk)==request.GET.get('work')),works.first())
    students=list(User.objects.filter(is_active=True,is_staff=False).order_by('pk'))
    predictions=zip(students,[v.split(' • ') for v in estimate(students,work,out,idx)])
    return render(request,'ml.html',dict(stats=stats,selected=stats['models'][idx-1],error=error,
        predictions=predictions,works=works,work=work,custom='run' in request.session))

from works.views import _staff_required
from works.models import UserProgress

@_staff_required
def gradebook(request):
    group_filter = request.GET.get('group', '')
    students_qs  = User.objects.filter(is_active=True, is_staff=False).order_by('last_name', 'first_name')

    # Фильтрация по группе
    all_groups = list(
        UserProgress.objects.filter(group__gt='')
        .values_list('group', flat=True).distinct().order_by('group')
    )
    if group_filter:
        students_qs = students_qs.filter(userprogress__group=group_filter)

    students  = list(students_qs.select_related('userprogress'))
    works     = list(PracticalWork.objects.filter(is_active=True).order_by('order'))
    total_works_count = len(works)

    # Матрица оценок: {student_id: {work_id: best_score}}
    all_solutions = Solution.objects.filter(
        student__in=students,
        work__in=works,
    ).values('student_id', 'work_id', 'score', 'status').order_by('student_id', 'work_id', '-score')

    matrix = {}
    for sol in all_solutions:
        sid, wid = sol['student_id'], sol['work_id']
        if sid not in matrix:
            matrix[sid] = {}
        if wid not in matrix[sid]:
            matrix[sid][wid] = {'score': sol['score'], 'status': sol['status']}

    # Добавляем progress к студентам
    prog_map = {p.user_id: p for p in UserProgress.objects.filter(user__in=students)}
    for s in students:
        s.progress = prog_map.get(s.id)
        s.row = [matrix.get(s.id, {}).get(w.id) for w in works]
        scores = [c['score'] for c in matrix.get(s.id, {}).values() if c['score']]
        s.avg_score = round(sum(scores) / len(scores), 1) if scores else 0
        s.done_count = sum(1 for w in works if matrix.get(s.id, {}).get(w.id, {}).get('status') in ('correct','partially_correct'))

    
    forecast_work = next((w for w in works if w.language=='python'), None)
    for student, value in zip(students,estimate(students,forecast_work,paths(request)[1],request.session.get('idx',6))):
        student.forecast = value

    export = request.GET.get('export')
    if export == 'csv':
        import csv
        from django.http import HttpResponse as HR
        resp = HR(content_type='text/csv; charset=utf-8-sig')
        resp['Content-Disposition'] = 'attachment; filename="gradebook.csv"'
        writer = csv.writer(resp)
        header = ['Студент', 'Группа'] + [f'ПР{w.order}' for w in works] + ['Среднее', 'Сдано']
        writer.writerow(header)
        for s in students:
            row_scores = []
            for w in works:
                cell = matrix.get(s.id, {}).get(w.id)
                row_scores.append(cell['score'] if cell else '')
            writer.writerow([
                f'{s.last_name} {s.first_name}',
                getattr(s.progress, 'group', ''),
                *row_scores,
                s.avg_score,
                s.done_count,
            ])
        return resp

    return render(request, 'ml_gradebook.html', {
        'forecast_work':forecast_work, 'students': students,
        'works': works,
        'all_groups': all_groups,
        'group_filter': group_filter,
    })

