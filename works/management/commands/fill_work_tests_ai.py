"""Генерирует ИИ тест-кейсы авто-проверки для консольных Python-работ."""
from django.core.management.base import BaseCommand

from works.ai_checker import load_work_tests, looks_like_console_task
from works.models import PracticalWork
from works.signals import fill_work_tests


class Command(BaseCommand):
    help = ('Генерирует ИИ тест-кейсы для практических работ. '
            'По умолчанию — только консольные Python-работы без тестов.')

    def add_arguments(self, parser):
        parser.add_argument('--work-ids', type=str, default='',
                            help='Список id работ через запятую (по умолчанию — все подходящие без тестов)')
        parser.add_argument('--force', action='store_true',
                            help='Перегенерировать даже для работ с существующими тестами')

    def handle(self, *args, **options):
        ids = [int(x) for x in options['work_ids'].split(',') if x.strip()]
        works = PracticalWork.objects.filter(id__in=ids) if ids \
            else PracticalWork.objects.filter(is_active=True)
        total = 0
        for work in works.order_by('id'):
            if not looks_like_console_task(work):
                self.stdout.write(f'Работа id={work.id}: не консольная Python-задача — пропуск')
                continue
            if not options['force'] and load_work_tests(work.id):
                self.stdout.write(f'Работа id={work.id}: тесты уже есть — пропуск')
                continue
            self.stdout.write(f'Работа id={work.id}: {work.title[:60]}...')
            self.stdout.flush()
            total += fill_work_tests(work.id, force=options['force'])
            self.stdout.write(self.style.SUCCESS(
                f'  -> тестов: {len(load_work_tests(work.id))}'))
            self.stdout.flush()
        self.stdout.write(self.style.SUCCESS(f'Всего сохранено тестов: {total}'))
