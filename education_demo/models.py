from django.conf import settings
from django.db import models

class LessonProgress(models.Model):
    student = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    completed = models.BooleanField(default=False)

class Submission(models.Model):
    class State(models.TextChoices):
        SUBMITTED = "submitted", "На ручной проверке"
        REVISE = "revise", "На доработку"
        REVIEWED = "reviewed", "Рассмотрено"
    student = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    answer = models.TextField(max_length=4000)
    comment = models.TextField(max_length=1000, blank=True)
    state = models.CharField(max_length=12, choices=State.choices, default=State.SUBMITTED)
    updated_at = models.DateTimeField(auto_now=True)
