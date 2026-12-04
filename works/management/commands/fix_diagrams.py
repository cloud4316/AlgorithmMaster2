"""
Удаляет шаблонный SVG-флоучарт «Входные данные → Обработка → Выходные данные»
из контента теоретических уроков, где он не относится к теме урока.

Флоучарт идентифицируется по трём прямоугольникам с фиксированными координатами:
  x="100" y="50" width="400" height="60"
  x="100" y="140" width="400" height="60"
  x="100" y="230" width="400" height="60"

Запуск: python manage.py fix_diagrams [--dry-run]
"""
from django.core.management.base import BaseCommand
from works.models import TheoryLesson

MARKER1 = 'x="100" y="50" width="400" height="60"'
MARKER2 = 'x="100" y="140" width="400" height="60"'
MARKER3 = 'x="100" y="230" width="400" height="60"'


def _remove_generic_flowchart(content: str) -> str:
    while MARKER1 in content and MARKER2 in content and MARKER3 in content:
        idx = content.find(MARKER3)
        svg_start = content.rfind('<div', 0, idx)
        svg_end = content.find('</div>', idx)
        if svg_start < 0 or svg_end < 0:
            break
        svg_end += 6  # include </div>
        content = content[:svg_start] + content[svg_end:]
    return content


class Command(BaseCommand):
    help = 'Удаляет шаблонный generic-флоучарт из уроков теории'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true',
                            help='Показать что изменится, не сохранять')

    def handle(self, *args, **options):
        dry = options['dry_run']
        updated = 0

        for lesson in TheoryLesson.objects.all():
            c = lesson.content or ''
            if MARKER1 not in c or MARKER2 not in c or MARKER3 not in c:
                continue
            new_c = _remove_generic_flowchart(c)
            if new_c != c:
                removed = len(c) - len(new_c)
                self.stdout.write(f'  Урок #{lesson.id} «{lesson.title[:50]}» — удалено {removed} символов')
                if not dry:
                    lesson.content = new_c
                    lesson.save(update_fields=['content'])
                updated += 1

        suffix = ' (dry-run)' if dry else ''
        self.stdout.write(self.style.SUCCESS(f'\nОбработано уроков: {updated}{suffix}'))
