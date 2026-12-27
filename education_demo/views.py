"""Synthetic lesson/practice/manual review only; never executes submitted source."""
from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_GET
from .models import LessonProgress, Submission

class AnswerForm(forms.Form):
    answer = forms.CharField(max_length=4000, strip=True, label="Текст решения", widget=forms.Textarea(attrs={"rows":8}))
class ReviewForm(forms.Form):
    state = forms.ChoiceField(choices=[("reviewed","Рассмотрено"),("revise","На доработку")],label="Статус ручного рассмотрения")
    comment = forms.CharField(max_length=1000, strip=True, label="Комментарий",widget=forms.Textarea(attrs={"rows":4}))

def role(user, *, student=False, teacher=False, admin=False):
    if student and not user.is_staff and not user.is_superuser: return
    if teacher and user.is_staff and not user.is_superuser: return
    if admin and user.is_superuser: return
    raise PermissionDenied("This synthetic role does not have access")

@login_required
@require_GET
def home(request):
    return render(request,"education_demo/home.html")

@login_required
@require_http_methods(["GET","POST"])
def lesson(request):
    role(request.user,student=True)
    progress=LessonProgress.objects.filter(student=request.user).first()
    if request.method=="POST":
        LessonProgress.objects.update_or_create(student=request.user,defaults={"completed":True})
        messages.success(request,"Изучение темы отмечено.")
        return redirect("edu_practice")
    return render(request,"education_demo/lesson.html",{"complete":bool(progress and progress.completed)})

@login_required
@require_http_methods(["GET","POST"])
def practice(request):
    role(request.user,student=True)
    if not LessonProgress.objects.filter(student=request.user,completed=True).exists():
        messages.info(request,"Сначала отметьте изучение темы.")
        return redirect("edu_lesson")
    submission=Submission.objects.filter(student=request.user).first()
    form=AnswerForm(request.POST if request.method=="POST" else None,initial={"answer":submission.answer} if submission else None)
    if request.method=="POST" and form.is_valid():
        with transaction.atomic():
            obj=Submission.objects.select_for_update().filter(student=request.user).first()
            if obj and obj.state!=Submission.State.REVISE:
                messages.error(request,"Повторная отправка возможна только после запроса доработки.")
            else:
                Submission.objects.update_or_create(student=request.user,defaults={"answer":form.cleaned_data["answer"],"state":Submission.State.SUBMITTED,"comment":""})
                messages.success(request,"Текст решения сохранён для ручного рассмотрения.")
        return redirect("edu_practice")
    return render(request,"education_demo/practice.html",{"form":form,"submission":submission})

@login_required
@require_GET
def review(request):
    role(request.user,teacher=True)
    items=Submission.objects.filter(student__is_staff=False,student__is_superuser=False).select_related("student").order_by("-updated_at")
    return render(request,"education_demo/review.html",{"items":items})

@login_required
@require_http_methods(["GET","POST"])
def review_detail(request,pk):
    role(request.user,teacher=True)
    queryset=Submission.objects.filter(student__is_staff=False,student__is_superuser=False).select_related("student")
    obj=get_object_or_404(queryset,pk=pk)
    form=ReviewForm(request.POST if request.method=="POST" else None,initial={"state":Submission.State.REVIEWED,"comment":obj.comment})
    if request.method=="POST" and form.is_valid():
        with transaction.atomic():
            actual=queryset.select_for_update().get(pk=pk)
            if actual.state!=Submission.State.SUBMITTED:
                messages.error(request,"Решение уже рассмотрено.")
            else:
                actual.comment=form.cleaned_data["comment"]; actual.state=form.cleaned_data["state"]
                actual.save(update_fields=["comment","state","updated_at"])
                messages.success(request,"Учебный комментарий сохранён. Оценка не выставлялась.")
        return redirect("edu_review")
    return render(request,"education_demo/review_detail.html",{"item":obj,"form":form})

@login_required
@require_GET
def admin_demo(request):
    role(request.user,admin=True)
    users=get_user_model().objects.values("first_name","last_name","is_staff","is_superuser").order_by("id")
    return render(request,"education_demo/admin.html",{"users":users})
