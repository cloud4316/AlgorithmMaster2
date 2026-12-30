from django.urls import path
from django.http import HttpResponseForbidden
from algorithm_site.urls import urlpatterns as platform_routes
from ml_service.web import panel, gradebook

urlpatterns = [path('ml/',panel,name='ml'),
               path('teacher/gradebook/',gradebook,name='ml_gradebook'),
               *platform_routes]

class ReviewAccess:
    # В учебном режиме не принимаем программы на исполнение.
    def __init__(self,get_response):
        self.get_response=get_response

    def __call__(self,request):
        if request.method not in ('GET','HEAD','OPTIONS') and request.path not in (
                '/login/','/accounts/login/','/accounts/logout/','/ml/'):
            return HttpResponseForbidden('Действие недоступно в режиме проверки модели.')
        return self.get_response(request)
