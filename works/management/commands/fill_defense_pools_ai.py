"""Заполняет пулы вопросов защиты через ИИ для работ, у которых пул пуст."""
from django.core.management.base import BaseCommand

from works.models import PracticalWork, WorkQuestion
from works.signals import fill_work_pool


class Command(BaseCommand):
    help = ('Генерирует ИИ пулы вопросов защиты для практических работ с пустым пулом. '
            'По умолчанию пропускает работы, у которых пул уже есть.')

    def add_arguments(self, parser):
        parser.add_argument('--work-ids', type=str, default='',
                            help='Список id работ через запятую (по умолчанию — все с пустым пулом)')
        parser.add_argument('--force', action='store_true',
                            help='Догенерировать даже для работ с непустым пулом')

    def handle(self, *args, **options):
        ids = [int(x) for x in options['work_ids'].split(',') if x.strip()]
        if ids:
            works = PracticalWork.objects.filter(id__in=ids)
        else:
            works = PracticalWork.objects.filter(is_active=True)
        total = 0
        for work in works.order_by('id'):
            if not options['force'] and WorkQuestion.objects.filter(work=work, is_active=True).exists():
                continue
            self.stdout.write(f'Работа id={work.id}: {work.title[:60]}...')
            self.stdout.flush()
            total += fill_work_pool(work.id, force=options['force'])
            self.stdout.write(self.style.SUCCESS(
                f'  -> пул: {WorkQuestion.objects.filter(work=work, is_active=True).count()} вопросов'))
            self.stdout.flush()
        self.stdout.write(self.style.SUCCESS(f'Всего добавлено вопросов: {total}'))
