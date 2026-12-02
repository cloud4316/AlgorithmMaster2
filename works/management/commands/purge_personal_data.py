"""
Уничтожение персональных данных по сроку (152-ФЗ):
  • выполняет отложенные запросы на удаление (отзыв согласия);
  • удаляет журналы посещений старше --log-days дней.
Запускается при старте сервера (start_server_network.ps1) и вручную:
    python manage.py purge_personal_data [--dry-run]
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from works.models import DataDeletionRequest, PageView, UserSession


class Command(BaseCommand):
    help = 'Удаляет ПДн по отзыву согласия и старые журналы посещений'

    def add_arguments(self, parser):
        parser.add_argument('--log-days', type=int, default=365)
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, log_days, dry_run, **opts):
        now = timezone.now()
        due = DataDeletionRequest.objects.filter(completed_at__isnull=True, scheduled_for__lte=now)
        for req in due:
            self.stdout.write(f'Удаление: {req.full_name} (id={req.user_id_ref})')
            if not dry_run:
                req.execute()
        border = now - timedelta(days=log_days)
        pv = PageView.objects.filter(view_time__lt=border)
        us = UserSession.objects.filter(start_time__lt=border)
        self.stdout.write(f'Запросов выполнено: {due.count() if dry_run else len(due)}; '
                          f'старых просмотров: {pv.count()}, сессий: {us.count()}')
        if not dry_run:
            pv.delete()
            us.delete()
