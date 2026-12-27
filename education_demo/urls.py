from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views
urlpatterns = [
    path("",views.home,name="edu_home"),
    path("login/",LoginView.as_view(template_name="education_demo/login.html"),name="edu_login"),
    path("logout/",LogoutView.as_view(),name="edu_logout"),
    path("lesson/",views.lesson,name="edu_lesson"),path("practice/",views.practice,name="edu_practice"),
    path("teacher/review/",views.review,name="edu_review"),
    path("teacher/review/<int:pk>/",views.review_detail,name="edu_review_detail"),
    path("admin-demo/",views.admin_demo,name="edu_admin")]
