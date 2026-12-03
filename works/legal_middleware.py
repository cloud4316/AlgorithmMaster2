"""
Требует согласие на обработку ПДн у вошедших пользователей, которые его ещё не давали
(старые учётки или новая версия документов).
"""
from django.shortcuts import redirect
from django.utils.http import urlencode

# Пути, которые работают без согласия: сами документы, выход, служебные запросы.
EXEMPT_PREFIXES = (
    '/consent/', '/privacy/', '/cookies/', '/logout', '/admin/', '/static/', '/media/',
    '/api/', '/updates/', '/notifications/count/', '/defense/', '/favicon',
)


class PersonalDataConsentMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if (user is not None and user.is_authenticated and not user.is_superuser
                and request.method == 'GET'
                and not request.headers.get('x-requested-with')
                and not request.path.startswith(EXEMPT_PREFIXES)):
            from .models import LegalSettings, PersonalDataConsent
            ls = LegalSettings.get()
            # Без ФИО и e-mail оператора документы неполные — согласие не запрашиваем.
            if not ls.is_complete:
                return self.get_response(request)
            if request.session.get('pd_consent_ok') != ls.version:
                if PersonalDataConsent.has_current(user):
                    request.session['pd_consent_ok'] = ls.version
                else:
                    return redirect('/consent/accept/?' + urlencode({'next': request.get_full_path()}))
        return self.get_response(request)
