from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="LessonProgress", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("completed", models.BooleanField(default=False)),
            ("student", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name="Submission", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("answer", models.TextField(max_length=4000)), ("comment", models.TextField(blank=True,max_length=1000)),
            ("state", models.CharField(choices=[("submitted","На ручной проверке"),("revise","На доработку"),("reviewed","Рассмотрено")],default="submitted",max_length=12)),
            ("updated_at",models.DateTimeField(auto_now=True)),
            ("student",models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))])]
