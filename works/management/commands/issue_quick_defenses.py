"""
Выдаёт быструю защиту (вопросы из пула) тем, кто сдал работы раньше, чем появился пул.

Одна защита на пару «студент — работа», к последней попытке.
Студенту — одно общее уведомление.

Запуск: python manage.py issue_quick_defenses --hours 48
"""
from collections import defaultdict

from django.core.management.base import BaseCommand
from django.db.models import Max

from works.models import DefenseSession, Notification, Solution, WorkQuestion
from works.views import _create_quick_defense


class Command(BaseCommand):
    help = 'Выдаёт вопросы из пула студентам, которые уже сдали работы'

    def add_arguments(self, parser):
        parser.add_argument('--hours', type=int, default=48, help='Сколько часов на то, чтобы начать')

    def handle(self, *args, **options):
        works = set(WorkQuestion.objects.filter(is_active=True).values_list('work_id', flat=True))
        latest = (Solution.objects
                  .filter(work_id__in=works, student__is_staff=False, student__is_active=True)
                  .values('student_id', 'work_id').annotate(m=Max('id')).values_list('m', flat=True))
        per_student = defaultdict(int)
        for sol in Solution.objects.filter(id__in=list(latest)).select_related('student', 'work'):
            if _create_quick_defense(sol, start_minutes=options['hours'] * 60):
                per_student[sol.student] += 1

        for student, n in per_student.items():
            Notification.send(
                user=student, n_type='info',
                title=f'Защита сданных работ: {n}',
                message=(f'По сданным практическим нужно ответить на короткие вопросы. '
                         f'Начните в течение {options["hours"]} ч.'),
                link='/defense/',
            )
        self.stdout.write(self.style.SUCCESS(
            f'Выдано защит: {sum(per_student.values())}, студентов: {len(per_student)}'))
