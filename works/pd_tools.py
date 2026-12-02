"""
Права субъекта ПДн (152-ФЗ): выгрузка всех данных пользователя и их уничтожение.
"""
from django.core import serializers
from django.db import models, transaction
from django.utils import timezone

# Служебные таблицы, где пользователь — не субъект, а автор/отметка (например, «прочитал новость»).
_SKIP_MODELS = {'logentry'}


def _user_relations(user):
    """Все объекты, которые ссылаются на пользователя через FK/OneToOne (по всем приложениям)."""
    for rel in user._meta.related_objects:
        if rel.many_to_many or rel.related_model._meta.model_name in _SKIP_MODELS:
            continue
        model = rel.related_model
        qs = model._default_manager.filter(**{rel.field.name: user})
        yield model, qs


def export_user_data(user):
    """Словарь со всеми данными пользователя — для «Скачать мои данные»."""
    data = {
        'exported_at': timezone.now().isoformat(),
        'account': {
            'username': user.username,
            'last_name': user.last_name,
            'first_name': user.first_name,
            'email': user.email,
            'date_joined': user.date_joined.isoformat(),
            'last_login': user.last_login.isoformat() if user.last_login else None,
            'is_active': user.is_active,
        },
        'records': {},
    }
    for model, qs in _user_relations(user):
        if not qs.exists():
            continue
        key = f'{model._meta.verbose_name_plural} ({model._meta.label})'
        rows = []
        for obj in serializers.serialize('python', qs):
            fields = obj['fields']
            fields.pop('password', None)
            rows.append({'id': obj['pk'], **fields})
        data['records'][str(key)] = rows
    return data


def erase_user(user):
    """Уничтожить пользователя и все связанные данные, включая загруженные файлы."""
    files = []
    for model, qs in _user_relations(user):
        file_fields = [f for f in model._meta.fields if isinstance(f, models.FileField)]
        for obj in qs:
            for f in file_fields:
                fobj = getattr(obj, f.name)
                if fobj:
                    files.append((fobj.storage, fobj.name))
    with transaction.atomic():
        user.delete()
    for storage, name in files:
        try:
            storage.delete(name)
        except Exception:
            pass
    return len(files)
