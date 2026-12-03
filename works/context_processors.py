from .models import Subject


def subjects(request):
    """Передаёт список активных предметов и текущий предмет во все шаблоны."""
    all_subjects = list(Subject.objects.filter(is_active=True))
    current_slug = request.session.get('subject_slug', 'python')
    return {
        'subjects': all_subjects,
        'current_subject_slug': current_slug,
    }


def pending_defenses(request):
    """Сколько защит студенту нужно пройти — для баннера в шапке."""
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated or user.is_staff:
        return {}
    from django.utils import timezone
    from .models import DefenseSession
    from django.db.models import Q
    n = DefenseSession.objects.filter(solution__student=user).filter(
        Q(status='active') | Q(status='pending', start_deadline__gt=timezone.now())).count()
    return {'pending_defenses_count': n}


def site_updates(request):
    """Непрочитанные «Что нового» — показываются всплывающим окном один раз."""
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {}
    from .models import SiteUpdate
    audience = ['all', 'teachers' if user.is_staff else 'students']
    updates = list(SiteUpdate.objects.filter(is_active=True, audience__in=audience)
                   .exclude(seen_by=user)[:5])
    return {'site_updates': updates}


def legal(request):
    """Реквизиты оператора ПДн для футера, баннера cookie и документов."""
    from .models import LegalSettings
    ls = LegalSettings.get()
    return {
        'pd_operator': {'name': ls.operator_name, 'email': ls.email, 'address': ls.address,
                        'complete': ls.is_complete},
        'pd_docs_date': ls.docs_date,
    }
