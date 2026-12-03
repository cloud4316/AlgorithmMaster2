from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Sum
import uuid
import os

# ══════════════════════════════════════════════════════════════════════════════
# ПРЕДМЕТЫ
# ══════════════════════════════════════════════════════════════════════════════

class Subject(models.Model):
    slug        = models.SlugField(unique=True, max_length=20, verbose_name='Slug')
    title       = models.CharField(max_length=100, verbose_name='Название')
    icon        = models.CharField(max_length=50, default='fas fa-book', verbose_name='Иконка')
    color       = models.CharField(max_length=20, default='#667eea', verbose_name='Цвет')
    description = models.TextField(blank=True, verbose_name='Описание')
    order       = models.PositiveSmallIntegerField(default=0, verbose_name='Порядок')
    is_active   = models.BooleanField(default=True, verbose_name='Активен')
    method_guide = models.FileField(
        upload_to='coursework_guides/', null=True, blank=True,
        verbose_name='Методичка (PDF)'
    )
    example_cw_file = models.FileField(
        upload_to='coursework_guides/', null=True, blank=True,
        verbose_name='Пример курсовой работы'
    )

    class Meta:
        ordering = ['order']
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'

    def __str__(self):
        return self.title


# ══════════════════════════════════════════════════════════════════════════════
# ОБЪЯВЛЕНИЯ
# ══════════════════════════════════════════════════════════════════════════════

class Announcement(models.Model):
    author     = models.ForeignKey(User, on_delete=models.CASCADE,
                                   related_name='announcements', verbose_name='Автор')
    subject    = models.ForeignKey('Subject', null=True, blank=True, on_delete=models.SET_NULL,
                                   verbose_name='Предмет (пусто = все)')
    title      = models.CharField(max_length=200, verbose_name='Заголовок')
    body       = models.TextField(blank=True, verbose_name='Текст')
    is_active  = models.BooleanField(default=True, verbose_name='Активно')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='Скрыть с даты')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Объявление'
        verbose_name_plural = 'Объявления'

    def __str__(self):
        return self.title

    @property
    def is_expired(self):
        return bool(self.expires_at and timezone.now() > self.expires_at)


class PracticalWork(models.Model):
    TOPIC_CHOICES = [
        ('search', 'Алгоритмы поиска'),
        ('sorting', 'Сортировка'),
        ('data_structures', 'Структуры данных'),
        ('recursion', 'Рекурсия'),
        ('other', 'Другое'),
    ]
    DIFFICULTY_CHOICES = [
        ('easy', 'Легкая'),
        ('medium', 'Средняя'),
        ('hard', 'Сложная'),
    ]
    
    LANGUAGE_CHOICES = [
        ('python', 'Python'),
        ('java', 'Java'),
        ('cpp', 'C++'),
        ('c', 'C'),
        ('javascript', 'JavaScript'),
    ]
    
    title = models.CharField(max_length=200, verbose_name="Название работы")
    description = models.TextField(verbose_name="Описание задания")
    theory_text = models.TextField(verbose_name="Теоретический материал", blank=True)
    input_example = models.TextField(verbose_name="Пример входных данных", blank=True)
    output_example = models.TextField(verbose_name="Пример выходных данных", blank=True)
    topic = models.CharField(max_length=50, choices=TOPIC_CHOICES, default='other', verbose_name="Тема")
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES, default='python', verbose_name="Язык программирования")
    is_active = models.BooleanField(default=True, verbose_name="Доступна для сдачи")
    order = models.IntegerField(default=0, verbose_name="Порядковый номер")
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium', verbose_name="Сложность")
    deadline      = models.DateTimeField(null=True, blank=True, verbose_name="Срок сдачи")
    subject       = models.ForeignKey('Subject', null=True, blank=True, on_delete=models.SET_NULL,
                                      related_name='works', verbose_name='Предмет')
    tinkercad_url = models.URLField(blank=True, verbose_name='Ссылка Tinkercad (для МК)')
    wokwi_url     = models.URLField(blank=True, verbose_name='Ссылка Wokwi проекта (для МК)')
    max_score = models.IntegerField(default=10, verbose_name="Максимальный балл")
    theory_module = models.ForeignKey(
        'TheoryModule', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='related_works', verbose_name='Связанный модуль теории'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Практическая работа"
        verbose_name_plural = "Практические работы"
        ordering = ['order']


def solution_upload_path(instance, filename):
    # сохраняем исходное имя отдельно, файл кладём по UUID
    ext = os.path.splitext(filename)[1].lower()
    return os.path.join('solutions', timezone.now().strftime('%Y/%m/%d'), f"{uuid.uuid4()}{ext}")

class Solution(models.Model):
    STATUS_CHOICES = (
        ('submitted', 'Отправлено'),
        ('checking', 'Проверяется'),
        ('correct', 'Верно'),
        ('incorrect', 'Есть ошибки'),
        ('partially_correct', 'Частично верно'),
    )
    
    student = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Студент")
    work = models.ForeignKey(PracticalWork, on_delete=models.CASCADE, verbose_name="Работа")
    original_filename = models.CharField(max_length=255, blank=True, verbose_name="Оригинальное имя файла")
    code_file = models.FileField(upload_to=solution_upload_path, verbose_name="Файл с решением")
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="Дата отправки")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted', verbose_name="Статус")
    score = models.IntegerField(default=0, verbose_name="Баллы")
    execution_time = models.FloatField(null=True, blank=True, verbose_name="Время выполнения")
    memory_usage = models.FloatField(null=True, blank=True, verbose_name="Использование памяти")
    comment = models.TextField(blank=True, verbose_name="Комментарий проверяющего")
    test_results = models.JSONField(default=dict, verbose_name="Результаты тестов")
    compile_log = models.TextField(blank=True, verbose_name="Лог компиляции")
    run_log = models.TextField(blank=True, verbose_name="Лог выполнения")
    verdict_text = models.TextField(blank=True, verbose_name="Вердикт")
    attempt_number = models.PositiveIntegerField(default=1, verbose_name="Номер попытки")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    similarity_score = models.FloatField(null=True, blank=True, verbose_name="Макс. схожесть (%)")
    similarity_matches = models.JSONField(default=list, blank=True, verbose_name="Совпадения")

    @property
    def score_points(self):
        """Convert percentage score (0-100) to actual points based on work max_score."""
        return round((self.score or 0) * (self.work.max_score or 10) / 100)

    def __str__(self):
        return f"Решение {self.student.username} для {self.work.title}"

    class Meta:
        verbose_name = "Решение"
        verbose_name_plural = "Решения"
        ordering = ['-submitted_at']

class UserProgress(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    total_works = models.IntegerField(default=0, verbose_name="Всего работ")
    completed_works = models.IntegerField(default=0, verbose_name="Выполнено работ")
    total_score = models.IntegerField(default=0, verbose_name="Общий балл")
    average_score = models.FloatField(default=0, verbose_name="Средний балл")
    last_activity = models.DateTimeField(auto_now=True, verbose_name="Последняя активность")
    group       = models.CharField(max_length=20, blank=True, default="", verbose_name="Группа")
    streak_days = models.IntegerField(default=0, verbose_name="Дней подряд")
    level = models.IntegerField(default=1, verbose_name="Уровень")
    current_xp = models.IntegerField(default=0, verbose_name="Текущий опыт")
    next_level_xp = models.IntegerField(default=100, verbose_name="Опыт до след. уровня")
    must_change_password = models.BooleanField(default=False, verbose_name="Требует смены пароля")

    @property
    def completion_percentage(self):
        if self.total_works > 0:
            return round((self.completed_works / self.total_works) * 100)
        return 0
    
    @property
    def level_progress(self):
        if self.next_level_xp > 0:
            return round((self.current_xp / self.next_level_xp) * 100)
        return 0

    def __str__(self):
        return f"Прогресс {self.user.username}"

    class Meta:
        verbose_name = "Прогресс пользователя"
        verbose_name_plural = "Прогресс пользователей"


class SubjectAccess(models.Model):
    """Доступ пользователя к конкретному предмету с ролью."""
    ROLE_STUDENT = 'student'
    ROLE_TEACHER = 'teacher'
    ROLE_CHOICES = [
        (ROLE_STUDENT, 'Студент'),
        (ROLE_TEACHER, 'Преподаватель'),
    ]
    user    = models.ForeignKey(User, on_delete=models.CASCADE,
                                related_name='subject_accesses', verbose_name='Пользователь')
    subject = models.ForeignKey('Subject', on_delete=models.CASCADE,
                                related_name='user_accesses', verbose_name='Предмет')
    role    = models.CharField(max_length=20, choices=ROLE_CHOICES,
                               default=ROLE_STUDENT, verbose_name='Роль')

    class Meta:
        unique_together = ('user', 'subject')
        verbose_name = 'Доступ к предмету'
        verbose_name_plural = 'Доступы к предметам'

    def __str__(self):
        return f'{self.user.username} → {self.subject.title} ({self.get_role_display()})'


class UserSession(models.Model):
    """Модель для отслеживания времени, проведенного пользователем на сайте"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    session_key = models.CharField(max_length=40, verbose_name="Ключ сессии")
    start_time = models.DateTimeField(verbose_name="Время начала")
    end_time = models.DateTimeField(null=True, blank=True, verbose_name="Время окончания")
    duration_seconds = models.IntegerField(default=0, verbose_name="Длительность в секундах")
    page_views = models.IntegerField(default=0, verbose_name="Количество просмотров страниц")
    is_active = models.BooleanField(default=True, verbose_name="Активна")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создана")
    
    @property
    def duration_minutes(self):
        return round(self.duration_seconds / 60, 1)
    
    @property
    def duration_hours(self):
        return round(self.duration_seconds / 3600, 2)
    
    def __str__(self):
        return f"Сессия {self.user.username} - {self.duration_minutes} мин"
    
    class Meta:
        verbose_name = "Сессия пользователя"
        verbose_name_plural = "Сессии пользователей"
        ordering = ['-start_time']


class PageView(models.Model):
    """Модель для отслеживания просмотров страниц"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    session = models.ForeignKey(UserSession, on_delete=models.CASCADE, verbose_name="Сессия")
    page_url = models.CharField(max_length=500, verbose_name="URL страницы")
    page_title = models.CharField(max_length=200, verbose_name="Название страницы")
    view_time = models.DateTimeField(auto_now_add=True, verbose_name="Время просмотра")
    time_spent = models.IntegerField(default=0, verbose_name="Время на странице (сек)")
    
    def __str__(self):
        return f"{self.user.username} - {self.page_title}"
    
    class Meta:
        verbose_name = "Просмотр страницы"
        verbose_name_plural = "Просмотры страниц"


class CodeCheck(models.Model):
    """Модель для автоматической проверки кода"""
    STATUS_CHOICES = (
        ('pending', 'Ожидает проверки'),
        ('in_progress', 'Проверяется'),
        ('completed', 'Проверка завершена'),
        ('failed', 'Ошибка проверки'),
    )
    
    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, verbose_name="Решение")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Статус")
    score = models.IntegerField(default=0, verbose_name="Оценка")
    feedback = models.TextField(blank=True, verbose_name="Обратная связь")
    suggestions = models.JSONField(default=list, verbose_name="Предложения по улучшению")
    errors = models.JSONField(default=list, verbose_name="Найденные ошибки")
    warnings = models.JSONField(default=list, verbose_name="Предупреждения")
    check_type = models.CharField(max_length=50, default='comprehensive', verbose_name="Тип проверки")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Завершено")
    
    def __str__(self):
        return f"Проверка кода для {self.solution}"
    
    class Meta:
        verbose_name = "Проверка кода"
        verbose_name_plural = "Проверки кода"
        ordering = ['-created_at']

# ══════════════════════════════════════════════════════════════════════════════
# ТЕОРИЯ
# ══════════════════════════════════════════════════════════════════════════════

class TheoryModule(models.Model):
    """Раздел теории (напр. 'Переменные и типы данных')"""
    ICON_CHOICES = [
        ('fas fa-variable', 'Переменные'), ('fas fa-code-branch', 'Ветвление'),
        ('fas fa-sync', 'Циклы'), ('fas fa-function', 'Функции'),
        ('fas fa-list', 'Списки'), ('fas fa-book', 'Общее'),
        ('fas fa-file-alt', 'Файлы'), ('fas fa-cubes', 'ООП'),
        ('fas fa-sort', 'Сортировка'), ('fas fa-redo', 'Рекурсия'),
        ('fas fa-keyboard', 'Ввод/Вывод'), ('fas fa-calculator', 'Арифметика'),
    ]
    title       = models.CharField(max_length=200, verbose_name='Название раздела')
    description = models.TextField(blank=True, verbose_name='Описание')
    icon        = models.CharField(max_length=50, default='fas fa-book', verbose_name='Иконка')
    order       = models.PositiveIntegerField(default=0, verbose_name='Порядок')
    is_active          = models.BooleanField(default=True)
    requires_quiz_pass = models.BooleanField(default=False, verbose_name='Требует сдачи предыдущего теста')
    subject     = models.ForeignKey('Subject', null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='modules', verbose_name='Предмет')

    class Meta:
        verbose_name = 'Раздел теории'
        verbose_name_plural = 'Разделы теории'
        ordering = ['order']

    def __str__(self):
        return self.title

    @property
    def lessons_count(self):
        return self.lessons.count()


class TheoryLesson(models.Model):
    """Отдельный урок внутри раздела"""
    module            = models.ForeignKey(TheoryModule, on_delete=models.CASCADE,
                                          related_name='lessons', verbose_name='Раздел')
    title             = models.CharField(max_length=200, verbose_name='Название урока')
    content           = models.TextField(verbose_name='Содержание (HTML)')
    code_example      = models.TextField(blank=True, verbose_name='Пример кода')
    order             = models.PositiveIntegerField(default=0, verbose_name='Порядок')
    estimated_minutes = models.PositiveIntegerField(default=10, verbose_name='Время (мин)')

    class Meta:
        verbose_name = 'Урок теории'
        verbose_name_plural = 'Уроки теории'
        ordering = ['order']

    def __str__(self):
        return f'{self.module.title} → {self.title}'


# ══════════════════════════════════════════════════════════════════════════════
# КОНСТРУКТОР СХЕМ
# ══════════════════════════════════════════════════════════════════════════════

class CircuitDraft(models.Model):
    """Черновик схемы — сохраняется автоматически при работе студента."""
    student    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='circuit_drafts')
    work       = models.ForeignKey('PracticalWork', on_delete=models.CASCADE,
                                   related_name='circuit_drafts')
    circuit_json = models.TextField(default='{}', verbose_name='JSON схемы')
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'work')
        verbose_name = 'Черновик схемы'
        verbose_name_plural = 'Черновики схем'

    def __str__(self):
        return f'{self.student} / {self.work}'


class CircuitSolution(models.Model):
    """Сданная схема как решение практической работы."""
    STATUS_CHOICES = [
        ('submitted',  'Сдано'),
        ('reviewed',   'Проверено'),
        ('correct',    'Зачтено'),
        ('incorrect',  'Не зачтено'),
    ]
    student      = models.ForeignKey(User, on_delete=models.CASCADE,
                                     related_name='circuit_solutions')
    work         = models.ForeignKey('PracticalWork', on_delete=models.CASCADE,
                                     related_name='circuit_solutions')
    circuit_json = models.TextField(verbose_name='JSON схемы')
    status       = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')
    score        = models.IntegerField(default=0, verbose_name='Балл')
    comment      = models.TextField(blank=True, verbose_name='Комментарий студента')
    teacher_comment = models.TextField(blank=True, verbose_name='Комментарий преподавателя')
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at  = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at']
        verbose_name = 'Решение схемы'
        verbose_name_plural = 'Решения схем'

    def __str__(self):
        return f'{self.student} / {self.work} — {self.get_status_display()}'


class LessonProgress(models.Model):
    """Отметка о прочитанном уроке + конспект"""
    user       = models.ForeignKey(User, on_delete=models.CASCADE)
    lesson     = models.ForeignKey(TheoryLesson, on_delete=models.CASCADE)
    completed  = models.BooleanField(default=False)
    notes      = models.TextField(blank=True, verbose_name='Конспект')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'lesson')
        verbose_name = 'Прогресс по уроку'
        verbose_name_plural = 'Прогресс по урокам'


# ══════════════════════════════════════════════════════════════════════════════
# ТЕСТЫ / КВИЗЫ
# ══════════════════════════════════════════════════════════════════════════════

class Quiz(models.Model):
    """Мини-тест (привязан к разделу теории или существует сам по себе)"""
    module      = models.ForeignKey(TheoryModule, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='quizzes',
                                    verbose_name='Раздел теории')
    title       = models.CharField(max_length=200, verbose_name='Название теста')
    description = models.TextField(blank=True, verbose_name='Описание')
    pass_score  = models.PositiveIntegerField(default=70, verbose_name='Проходной балл (%)')
    time_limit  = models.PositiveIntegerField(null=True, blank=True, verbose_name='Лимит времени (мин)')
    is_active   = models.BooleanField(default=True)
    order       = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Тест'
        verbose_name_plural = 'Тесты'
        ordering = ['order']

    def __str__(self):
        return self.title

    @property
    def questions_count(self):
        return self.questions.count()


class Question(models.Model):
    TYPE_SINGLE   = 'single'
    TYPE_MULTIPLE = 'multiple'
    TYPE_CODE     = 'code'
    TYPE_CHOICES  = [
        (TYPE_SINGLE,   'Один правильный ответ'),
        (TYPE_MULTIPLE, 'Несколько правильных ответов'),
        (TYPE_CODE,     'Вопрос по коду'),
    ]
    DIFF_EASY   = 1
    DIFF_MEDIUM = 2
    DIFF_HARD   = 3
    DIFF_CHOICES = [(1, 'Лёгкий'), (2, 'Средний'), (3, 'Сложный')]

    quiz        = models.ForeignKey(Quiz, on_delete=models.CASCADE,
                                    related_name='questions', verbose_name='Тест')
    text        = models.TextField(verbose_name='Текст вопроса')
    code_snippet= models.TextField(blank=True, verbose_name='Код (если нужен)')
    q_type      = models.CharField(max_length=10, choices=TYPE_CHOICES,
                                   default=TYPE_SINGLE, verbose_name='Тип вопроса')
    order       = models.PositiveIntegerField(default=0)
    explanation = models.TextField(blank=True, verbose_name='Пояснение к ответу')
    difficulty  = models.PositiveSmallIntegerField(default=2, choices=DIFF_CHOICES,
                                                   verbose_name='Сложность')

    class Meta:
        ordering = ['order']
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'

    def __str__(self):
        return f'[{self.quiz.title}] {self.text[:60]}'


class AnswerChoice(models.Model):
    question   = models.ForeignKey(Question, on_delete=models.CASCADE,
                                   related_name='choices', verbose_name='Вопрос')
    text       = models.CharField(max_length=500, verbose_name='Текст варианта')
    is_correct = models.BooleanField(default=False, verbose_name='Правильный')
    order      = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']
        verbose_name = 'Вариант ответа'
        verbose_name_plural = 'Варианты ответов'

    def __str__(self):
        return f'{"✓" if self.is_correct else "✗"} {self.text[:50]}'


class QuizAttempt(models.Model):
    """Одна попытка прохождения теста пользователем"""
    user       = models.ForeignKey(User, on_delete=models.CASCADE)
    quiz       = models.ForeignKey(Quiz, on_delete=models.CASCADE,
                                   related_name='attempts')
    score      = models.PositiveIntegerField(default=0, verbose_name='Баллы (%)')
    passed     = models.BooleanField(default=False, verbose_name='Пройден')
    created_at = models.DateTimeField(auto_now_add=True)
    answers    = models.JSONField(default=dict, verbose_name='Ответы пользователя')
    time_spent_seconds = models.PositiveIntegerField(default=0, verbose_name='Время прохождения (сек)')
    focus_loss_count   = models.PositiveIntegerField(default=0, verbose_name='Уходы со вкладки')
    suspicious         = models.BooleanField(default=False, verbose_name='Подозрительная попытка')

    class Meta:
        verbose_name = 'Попытка теста'
        verbose_name_plural = 'Попытки тестов'
        ordering = ['-created_at']

    @property
    def time_spent_fmt(self):
        secs = self.time_spent_seconds
        if not secs:
            return None
        m, s = divmod(secs, 60)
        return f"{m}м {s:02d}с" if m else f"{s}с"

    def __str__(self):
        return f'{self.user.username} → {self.quiz.title} ({self.score}%)'


# ══════════════════════════════════════════════════════════════════════════════
# УВЕДОМЛЕНИЯ
# ══════════════════════════════════════════════════════════════════════════════

class Notification(models.Model):
    TYPE_CHOICES = [
        ('approved',   'Регистрация одобрена'),
        ('graded',     'Работа проверена'),
        ('commented',  'Новый комментарий'),
        ('deadline',   'Скоро дедлайн'),
        ('info',       'Информация'),
    ]
    user       = models.ForeignKey(User, on_delete=models.CASCADE,
                                   related_name='notifications')
    n_type     = models.CharField(max_length=20, choices=TYPE_CHOICES, default='info')
    title      = models.CharField(max_length=200)
    message    = models.TextField(blank=True)
    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    link       = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'

    def __str__(self):
        return f'{self.user.last_name}: {self.title}'

    @classmethod
    def send(cls, user, n_type, title, message='', link=''):
        return cls.objects.create(
            user=user, n_type=n_type,
            title=title, message=message, link=link
        )


# ══════════════════════════════════════════════════════════════════════════════
# КОММЕНТАРИИ ПРЕПОДАВАТЕЛЯ К РЕШЕНИЯМ
# ══════════════════════════════════════════════════════════════════════════════

class TeacherComment(models.Model):
    solution    = models.ForeignKey(Solution, on_delete=models.CASCADE,
                                    related_name='teacher_comments')
    teacher     = models.ForeignKey(User, on_delete=models.CASCADE)
    text        = models.TextField(verbose_name='Комментарий')
    score       = models.PositiveIntegerField(null=True, blank=True,
                                               verbose_name='Оценка (0-100)')
    line_number = models.PositiveIntegerField(null=True, blank=True,
                                              verbose_name='Номер строки кода')
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Комментарий преподавателя'
        verbose_name_plural = 'Комментарии преподавателя'

    def __str__(self):
        return f'{self.teacher.last_name} → {self.solution}'


# ══════════════════════════════════════════════════════════════════════════════
# ДОСТИЖЕНИЯ
# ══════════════════════════════════════════════════════════════════════════════

class Achievement(models.Model):
    ICON_CHOICES = [
        ('⭐', 'Звезда'), ('🔥', 'Огонь'), ('🏆', 'Трофей'),
        ('📚', 'Книга'), ('💻', 'Код'), ('🎯', 'Цель'),
        ('🚀', 'Ракета'), ('🧠', 'Мозг'), ('⚡', 'Молния'),
    ]
    key         = models.CharField(max_length=50, unique=True, verbose_name='Ключ')
    title       = models.CharField(max_length=100, verbose_name='Название')
    description = models.TextField(verbose_name='Описание')
    icon        = models.CharField(max_length=4, default='⭐', verbose_name='Иконка')
    xp_reward   = models.PositiveIntegerField(default=0, verbose_name='Награда XP')

    class Meta:
        verbose_name = 'Достижение'
        verbose_name_plural = 'Достижения'

    def __str__(self):
        return f'{self.icon} {self.title}'


class UserAchievement(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE,
                                    related_name='achievements', verbose_name='Пользователь')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE,
                                    verbose_name='Достижение')
    earned_at   = models.DateTimeField(auto_now_add=True, verbose_name='Получено')

    class Meta:
        unique_together = ('user', 'achievement')
        verbose_name = 'Достижение пользователя'
        verbose_name_plural = 'Достижения пользователей'
        ordering = ['-earned_at']

    def __str__(self):
        return f'{self.user.last_name}: {self.achievement.title}'


# ══════════════════════════════════════════════════════════════════════════════
# ПОДСКАЗКИ К ЗАДАНИЯМ
# ══════════════════════════════════════════════════════════════════════════════

class WorkHint(models.Model):
    work     = models.ForeignKey(PracticalWork, on_delete=models.CASCADE,
                                 related_name='hints', verbose_name='Работа')
    order    = models.PositiveSmallIntegerField(default=1, verbose_name='Порядок')
    title    = models.CharField(max_length=100, default='Подсказка', verbose_name='Заголовок')
    text     = models.TextField(verbose_name='Текст подсказки')
    xp_cost  = models.PositiveIntegerField(default=5, verbose_name='Стоимость (XP)')

    class Meta:
        ordering = ['order']
        verbose_name = 'Подсказка'
        verbose_name_plural = 'Подсказки'

    def __str__(self):
        return f'[{self.work.title}] Подсказка {self.order}'


class UserHintUnlock(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    hint        = models.ForeignKey(WorkHint, on_delete=models.CASCADE, verbose_name='Подсказка')
    unlocked_at = models.DateTimeField(auto_now_add=True, verbose_name='Открыто')

    class Meta:
        unique_together = ('user', 'hint')
        verbose_name = 'Открытая подсказка'
        verbose_name_plural = 'Открытые подсказки'


# ══════════════════════════════════════════════════════════════════════════════
# ПРОДЛЕНИЕ ДЕДЛАЙНА
# ══════════════════════════════════════════════════════════════════════════════

class DeadlineExtension(models.Model):
    STATUS_CHOICES = [
        ('pending',  'Ожидает'),
        ('approved', 'Одобрено'),
        ('rejected', 'Отклонено'),
    ]
    user         = models.ForeignKey(User, on_delete=models.CASCADE,
                                     related_name='deadline_extensions', verbose_name='Студент')
    work         = models.ForeignKey(PracticalWork, on_delete=models.CASCADE,
                                     verbose_name='Работа')
    reason       = models.TextField(verbose_name='Причина')
    new_deadline = models.DateTimeField(null=True, blank=True, verbose_name='Новый дедлайн')
    status       = models.CharField(max_length=20, choices=STATUS_CHOICES,
                                    default='pending', verbose_name='Статус')
    requested_at = models.DateTimeField(auto_now_add=True, verbose_name='Запрошено')
    reviewed_at  = models.DateTimeField(null=True, blank=True, verbose_name='Рассмотрено')

    class Meta:
        unique_together = ('user', 'work')
        verbose_name = 'Запрос продления дедлайна'
        verbose_name_plural = 'Запросы продления дедлайна'
        ordering = ['-requested_at']

    def __str__(self):
        return f'{self.user.last_name} → {self.work.title} ({self.get_status_display()})'


# ══════════════════════════════════════════════════════════════════════════════
# ХРАНИЛИЩЕ ПРОЕКТОВ СТУДЕНТОВ
# ══════════════════════════════════════════════════════════════════════════════

class StudentProject(models.Model):
    LANG_CHOICES = [
        ('python',     'Python'),
        ('cpp',        'C++'),
        ('java',       'Java'),
        ('javascript', 'JavaScript'),
        ('other',      'Другое'),
    ]

    student     = models.ForeignKey(User, on_delete=models.CASCADE,
                                    related_name='projects', verbose_name='Студент')
    title       = models.CharField(max_length=200, verbose_name='Название проекта')
    description = models.TextField(blank=True, verbose_name='Описание')
    language    = models.CharField(max_length=20, choices=LANG_CHOICES,
                                   default='python', verbose_name='Язык')
    code        = models.TextField(blank=True, verbose_name='Код')
    subject     = models.ForeignKey('Subject', null=True, blank=True,
                                    on_delete=models.SET_NULL, verbose_name='Предмет')
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Проект студента'
        verbose_name_plural = 'Проекты студентов'

    def __str__(self):
        return f'{self.student.last_name} — {self.title}'


# ══════════════════════════════════════════════════════════════════════════════
# КУРСОВЫЕ РАБОТЫ
# ══════════════════════════════════════════════════════════════════════════════

class CourseWork(models.Model):
    STATUS_CHOICES = [
        ('assigned',    'Назначена'),
        ('in_progress', 'Выполняется'),
        ('submitted',   'Сдана на проверку'),
        ('defended',    'Защищена'),
        ('rejected',    'На доработку'),
    ]

    student     = models.ForeignKey(User, on_delete=models.CASCADE,
                                    related_name='course_works', verbose_name='Студент')
    subject     = models.ForeignKey('Subject', null=True, blank=True,
                                    on_delete=models.SET_NULL, verbose_name='Предмет')
    title       = models.CharField(max_length=300, verbose_name='Тема курсовой работы')
    description = models.TextField(blank=True, verbose_name='Описание / задание')
    status      = models.CharField(max_length=20, choices=STATUS_CHOICES,
                                   default='assigned', verbose_name='Статус')
    assigned_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='assigned_course_works', verbose_name='Назначил')
    assigned_at = models.DateTimeField(auto_now_add=True)
    deadline    = models.DateField(null=True, blank=True, verbose_name='Срок сдачи')
    teacher_note = models.TextField(blank=True, verbose_name='Комментарий преподавателя')
    grade       = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Оценка (1-5)')
    submitted_file = models.FileField(upload_to='coursework/', null=True, blank=True, verbose_name='Файл курсовой работы')

    class Meta:
        ordering = ['-assigned_at']
        verbose_name = 'Курсовая работа'
        verbose_name_plural = 'Курсовые работы'

    def __str__(self):
        return f'{self.student.last_name} — {self.title}'

    @property
    def status_color(self):
        return {
            'assigned':    '#3b82f6',
            'in_progress': '#f59e0b',
            'submitted':   '#8b5cf6',
            'defended':    '#10b981',
            'rejected':    '#ef4444',
        }.get(self.status, '#6b7280')


class CourseWorkVersion(models.Model):
    """Архивная версия файла курсовой — сохраняется при каждой перезагрузке."""
    coursework   = models.ForeignKey(CourseWork, on_delete=models.CASCADE,
                                     related_name='versions', verbose_name='Курсовая работа')
    file         = models.FileField(upload_to='coursework/versions/', verbose_name='Файл версии')
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name='Загружена')

    class Meta:
        ordering = ['-submitted_at']
        verbose_name = 'Версия курсовой работы'
        verbose_name_plural = 'Версии курсовых работ'

    def __str__(self):
        return f'{self.coursework} — {self.submitted_at:%d.%m.%Y %H:%M}'

    @property
    def filename(self):
        return os.path.basename(self.file.name) if self.file else ''

    @property
    def size_kb(self):
        try:
            return round(self.file.size / 1024, 1)
        except Exception:
            return None


# ══════════════════════════════════════════════════════════════════════════════
# PYGRID ЛИДЕРБОРД
# ══════════════════════════════════════════════════════════════════════════════

class PyGridScore(models.Model):
    user             = models.OneToOneField(User, on_delete=models.CASCADE,
                                            related_name='pygrid_score', verbose_name='Студент')
    rounds_completed = models.PositiveIntegerField(default=0, verbose_name='Раундов пройдено')
    stars_total      = models.PositiveIntegerField(default=0, verbose_name='Всего звёзд')
    best_steps       = models.PositiveIntegerField(default=0, verbose_name='Лучший суммарный шаг')
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-rounds_completed', '-stars_total', 'best_steps']
        verbose_name = 'Результат PyGrid'
        verbose_name_plural = 'Результаты PyGrid'

    def __str__(self):
        return f'{self.user.get_full_name()} — {self.rounds_completed} раундов'


# ══════════════════════════════════════════════════════════════════════════════
# ЗАПРОС НА ПРОВЕРКУ ВСЕХ РАБОТ
# ══════════════════════════════════════════════════════════════════════════════

class ReviewRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ожидает проверки'),
        ('seen',    'Просмотрено'),
        ('done',    'Проверено'),
    ]
    student        = models.ForeignKey(User, on_delete=models.CASCADE,
                                       related_name='review_requests', verbose_name='Студент')
    requested_at   = models.DateTimeField(auto_now_add=True, verbose_name='Запрошено')
    seen_at        = models.DateTimeField(null=True, blank=True, verbose_name='Просмотрено')
    status         = models.CharField(max_length=20, choices=STATUS_CHOICES,
                                      default='pending', verbose_name='Статус')
    solutions_count = models.PositiveIntegerField(default=0, verbose_name='Кол-во решений')
    comment        = models.TextField(blank=True, verbose_name='Комментарий студента')

    class Meta:
        ordering = ['-requested_at']
        verbose_name = 'Запрос на проверку'
        verbose_name_plural = 'Запросы на проверку'

    def __str__(self):
        return f'{self.student.last_name} — {self.requested_at:%d.%m.%Y %H:%M}'


# ══════════════════════════════════════════════════════════════════════════════
# ЧЕК-ЛИСТЫ ЗАНЯТИЙ (только для преподавателей)
# ══════════════════════════════════════════════════════════════════════════════

class LessonChecklist(models.Model):
    TYPE_CHOICES = [
        ('pd',          'Теоретическое занятие (ПД/МДК)'),
        ('lpz',         'Лабораторно-практическое занятие'),
        ('oup',         'Общеобразовательный предмет (ОУП)'),
        ('up_pp',       'Учебная/производственная практика'),
        ('attestation', 'Аттестация'),
        ('online',      'Онлайн-занятие'),
    ]
    teacher         = models.ForeignKey(User, on_delete=models.CASCADE,
                                        related_name='lesson_checklists', verbose_name='Преподаватель')
    checklist_type  = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name='Тип занятия')
    subject         = models.CharField(max_length=200, verbose_name='Дисциплина/МДК')
    topic           = models.CharField(max_length=300, verbose_name='Тема занятия')
    group           = models.CharField(max_length=50, verbose_name='Группа')
    lesson_date     = models.DateField(verbose_name='Дата занятия')
    expert_name     = models.CharField(max_length=200, blank=True, verbose_name='ФИО методиста/эксперта')
    visit_purpose   = models.CharField(
        max_length=1, blank=True,
        choices=[('1', 'Анализ методики'), ('2', 'Открытое занятие'), ('3', 'После КПК/стажировки')],
        verbose_name='Цель посещения'
    )
    scores          = models.JSONField(default=dict, verbose_name='Баллы по критериям')
    total_score     = models.PositiveIntegerField(default=0, verbose_name='Итоговый балл')
    max_score       = models.PositiveIntegerField(default=0, verbose_name='Максимальный балл')
    notes           = models.TextField(blank=True, verbose_name='Общие комментарии')
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-lesson_date', '-created_at']
        verbose_name = 'Чек-лист занятия'
        verbose_name_plural = 'Чек-листы занятий'

    def __str__(self):
        return f'{self.get_checklist_type_display()} — {self.subject} — {self.lesson_date:%d.%m.%Y}'

    def get_percent(self):
        if self.max_score:
            return round(self.total_score / self.max_score * 100)
        return 0

    def get_grade(self):
        p = self.get_percent()
        if p >= 90: return ('Отлично', 'success')
        if p >= 75: return ('Хорошо', 'info')
        if p >= 60: return ('Удовлетворительно', 'warning')
        return ('Требует доработки', 'danger')


# ══════════════════════════════════════════════════════════════════════════════
# ЗАЩИТА РАБОТЫ: вопросы преподавателя с ограничением времени
# ══════════════════════════════════════════════════════════════════════════════

class DefenseSession(models.Model):
    """Вопросы по решению. Время считает сервер: started_at + time_limit_min."""
    STATUS_CHOICES = [
        ('pending',   'Ожидает начала'),
        ('active',    'Идёт'),
        ('submitted', 'Сдано'),
        ('expired',   'Не начато в срок'),
        ('reviewed',  'Оценено'),
    ]
    VERDICT_CHOICES = [('', '—'), ('passed', 'Защищено'), ('failed', 'Не защищено')]
    GRACE_SECONDS = 30  # запас на задержку сети при отправке

    solution        = models.ForeignKey(Solution, on_delete=models.CASCADE,
                                        related_name='defenses', verbose_name='Решение')
    teacher         = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                        related_name='defenses_created', verbose_name='Преподаватель')
    time_limit_min  = models.PositiveIntegerField(default=10, verbose_name='Лимит времени (мин)')
    start_deadline  = models.DateTimeField(verbose_name='Начать до')
    started_at      = models.DateTimeField(null=True, blank=True, verbose_name='Начато')
    submitted_at    = models.DateTimeField(null=True, blank=True, verbose_name='Сдано')
    status          = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    verdict         = models.CharField(max_length=10, choices=VERDICT_CHOICES, blank=True, default='')
    teacher_comment = models.TextField(blank=True, verbose_name='Комментарий преподавателя')
    focus_loss_count = models.PositiveIntegerField(default=0, verbose_name='Уходы со вкладки')
    # Быстрая защита из пула: вопросы по одному, на каждый per_question_sec секунд
    per_question_sec = models.PositiveIntegerField(null=True, blank=True, verbose_name='Секунд на вопрос')
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Защита работы'
        verbose_name_plural = 'Защиты работ'

    def __str__(self):
        return f'{self.solution.student.last_name}: {self.solution.work.title} ({self.get_status_display()})'

    QUESTION_GRACE = 3  # секунд запаса на отправку ответа в быстрой защите

    @property
    def is_quick(self):
        return bool(self.per_question_sec)

    @property
    def expires_at(self):
        if not self.started_at:
            return None
        if self.is_quick:
            # Общий предел: все вопросы подряд + небольшой запас на переходы
            n = self.questions.count()
            return self.started_at + timezone.timedelta(
                seconds=n * (self.per_question_sec + self.QUESTION_GRACE) + 30)
        return self.started_at + timezone.timedelta(minutes=self.time_limit_min)

    @property
    def auto_score(self):
        """(верно, всего проверяемых) по эталонным ответам; None, если эталонов нет."""
        checked = [q for q in self.questions.all() if q.accepted]
        if not checked:
            return None
        return sum(1 for q in checked if q.is_correct), len(checked)

    def seconds_left(self):
        if self.status != 'active':
            return 0
        return max(0, int((self.expires_at - timezone.now()).total_seconds()))

    def accepts_answers(self):
        return (self.status == 'active' and
                timezone.now() <= self.expires_at + timezone.timedelta(seconds=self.GRACE_SECONDS))

    def refresh_status(self):
        """Закрывает просроченные сессии. Вызывается при каждом открытии — фоновые задачи не нужны."""
        now = timezone.now()
        if self.status == 'pending' and now > self.start_deadline:
            self.status = 'expired'
            self.save(update_fields=['status'])
        elif self.status == 'active' and self.is_quick and not self.questions.filter(answered_at__isnull=True).exists():
            self.status = 'submitted'
            self.submitted_at = self.questions.order_by('-answered_at').values_list('answered_at', flat=True).first() or now
            self.save(update_fields=['status', 'submitted_at'])
        elif self.status == 'active' and not self.accepts_answers():
            # Время вышло, а студент не отправил — засчитывается последний сохранённый черновик
            self.status = 'submitted'
            self.submitted_at = self.expires_at
            self.save(update_fields=['status', 'submitted_at'])
        return self

    @property
    def time_spent_fmt(self):
        if not (self.started_at and self.submitted_at):
            return None
        m, s = divmod(int((self.submitted_at - self.started_at).total_seconds()), 60)
        return f'{m}м {s:02d}с'


class DefenseQuestion(models.Model):
    session = models.ForeignKey(DefenseSession, on_delete=models.CASCADE, related_name='questions')
    order   = models.PositiveIntegerField(default=0)
    text    = models.TextField(verbose_name='Вопрос')
    answer  = models.TextField(blank=True, verbose_name='Ответ студента')
    accepted = models.CharField(max_length=500, blank=True, verbose_name='Верные ответы (через |)')
    shown_at = models.DateTimeField(null=True, blank=True, verbose_name='Показан')
    answered_at = models.DateTimeField(null=True, blank=True, verbose_name='Закрыт')

    @property
    def is_correct(self):
        return bool(self.accepted) and normalize_short_answer(self.answer) in {
            normalize_short_answer(a) for a in self.accepted.split('|') if a.strip()}

    @property
    def seconds_taken(self):
        if self.shown_at and self.answered_at and self.answer:
            return max(0, int((self.answered_at - self.shown_at).total_seconds()))
        return None

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Вопрос защиты'
        verbose_name_plural = 'Вопросы защиты'

    def __str__(self):
        return self.text[:60]


def normalize_short_answer(s: str) -> str:
    """Сравнение коротких ответов: без регистра, «ё», пробелов, кавычек и точки в конце."""
    import re
    s = (s or '').strip().lower().replace('ё', 'е')
    s = re.sub(r'''[«»"'`]''', '', s)
    return re.sub(r'\s+', '', s).rstrip('.;')


class WorkQuestion(models.Model):
    """Пул вопросов к практической: при сдаче студенту выдаются случайные из пула."""
    work      = models.ForeignKey(PracticalWork, on_delete=models.CASCADE,
                                  related_name='pool_questions', verbose_name='Работа')
    text      = models.TextField(verbose_name='Вопрос')
    accepted  = models.CharField(max_length=500, blank=True,
                                 verbose_name='Верные ответы (через |)',
                                 help_text='Пусто — ответ проверяет преподаватель')
    is_active = models.BooleanField(default=True, verbose_name='Активен')

    class Meta:
        ordering = ['work', 'id']
        verbose_name = 'Вопрос из пула'
        verbose_name_plural = 'Пул вопросов к работам'

    def __str__(self):
        return self.text[:60]


class SiteUpdate(models.Model):
    """«Что нового»: всплывающее окно, которое пользователь видит один раз."""
    AUDIENCE_CHOICES = [('students', 'Студентам'), ('teachers', 'Преподавателям'), ('all', 'Всем')]

    title      = models.CharField(max_length=200, verbose_name='Заголовок')
    body       = models.TextField(verbose_name='Текст', help_text='Каждый абзац — с новой строки')
    link       = models.CharField(max_length=300, blank=True, verbose_name='Ссылка (необязательно)',
                                  help_text='Например /defense/')
    link_text  = models.CharField(max_length=100, blank=True, verbose_name='Текст кнопки-ссылки')
    audience   = models.CharField(max_length=10, choices=AUDIENCE_CHOICES, default='students',
                                  verbose_name='Кому показывать')
    is_active  = models.BooleanField(default=True, verbose_name='Показывать')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    seen_by    = models.ManyToManyField(User, blank=True, related_name='seen_site_updates',
                                        verbose_name='Прочитали')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Что нового (всплывающее)'
        verbose_name_plural = 'Что нового (всплывающие)'

    def __str__(self):
        return self.title

    @property
    def body_html(self):
        """Текст с абзацами и списками: строки «1. …» — нумерованный, «• …»/«- …» — маркированный."""
        import re
        from django.utils.html import escape
        from django.utils.safestring import mark_safe
        out, kind, items = [], None, []

        def flush():
            nonlocal kind, items
            if kind:
                out.append(f'<{kind}>' + ''.join(f'<li>{i}</li>' for i in items) + f'</{kind}>')
            kind, items = None, []

        for raw in self.body.splitlines():
            line = raw.strip()
            m_ol = re.match(r'^\d+[.)]\s+(.*)', line)
            m_ul = re.match(r'^[•\-–*]\s+(.*)', line)
            if m_ol or m_ul:
                k = 'ol' if m_ol else 'ul'
                if kind != k:
                    flush()
                    kind = k
                items.append(escape((m_ol or m_ul).group(1)))
                continue
            flush()
            if line:
                out.append(f'<p>{escape(line)}</p>')
        flush()
        return mark_safe(''.join(out))

    @property
    def notification_title(self):
        return f'Что нового: {self.title}'

    def recipients(self):
        users = User.objects.filter(is_active=True)
        if self.audience == 'students':
            users = users.filter(is_staff=False)
        elif self.audience == 'teachers':
            users = users.filter(is_staff=True)
        return users

    def notify_users(self):
        """Дублирует новость в «Уведомления», чтобы её можно было найти после закрытия окна."""
        if not self.is_active:
            return 0
        have = set(Notification.objects.filter(title=self.notification_title)
                   .values_list('user_id', flat=True))
        new = [Notification(user=u, n_type='info', title=self.notification_title,
                            message=self.body, link=self.link)
               for u in self.recipients() if u.id not in have]
        Notification.objects.bulk_create(new, batch_size=500)
        return len(new)


class PersonalDataConsent(models.Model):
    """Факт согласия на обработку персональных данных (152-ФЗ) — доказательство для проверок."""
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pd_consents',
                                    verbose_name='Пользователь')
    version     = models.CharField(max_length=20, verbose_name='Версия документов')
    accepted_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата согласия')
    ip          = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP')
    user_agent  = models.CharField(max_length=300, blank=True, verbose_name='Браузер')
    source      = models.CharField(max_length=20, default='register', verbose_name='Где дано',
                                   choices=[('register', 'При регистрации'), ('login', 'После входа')])

    class Meta:
        ordering = ['-accepted_at']
        verbose_name = 'Согласие на обработку ПДн'
        verbose_name_plural = 'Согласия на обработку ПДн'

    def __str__(self):
        return f'{self.user} — {self.version}'

    @classmethod
    def record(cls, request, user, source):
        ip = (request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip()
              or request.META.get('REMOTE_ADDR'))
        return cls.objects.create(user=user, version=LegalSettings.get().version, ip=ip or None,
                                  user_agent=request.META.get('HTTP_USER_AGENT', '')[:300],
                                  source=source)

    @classmethod
    def has_current(cls, user):
        return cls.objects.filter(user=user, version=LegalSettings.get().version).exists()


class DataDeletionRequest(models.Model):
    """Отзыв согласия / запрос на уничтожение ПДн. Хранится и после удаления пользователя — как журнал."""
    user_id_ref   = models.IntegerField(verbose_name='ID пользователя')
    username      = models.CharField(max_length=150, verbose_name='Логин')
    full_name     = models.CharField(max_length=200, verbose_name='ФИО')
    reason        = models.CharField(max_length=20, default='withdraw', verbose_name='Основание',
                                     choices=[('withdraw', 'Отзыв согласия'),
                                              ('request', 'Обращение пользователя'),
                                              ('retention', 'Истёк срок хранения')])
    requested_at  = models.DateTimeField(auto_now_add=True, verbose_name='Запрошено')
    scheduled_for = models.DateTimeField(verbose_name='Удалить после')
    completed_at  = models.DateTimeField(null=True, blank=True, verbose_name='Уничтожено')
    files_deleted = models.IntegerField(default=0, verbose_name='Удалено файлов')

    class Meta:
        ordering = ['-requested_at']
        verbose_name = 'Удаление ПДн'
        verbose_name_plural = 'Удаление ПДн (журнал)'

    def __str__(self):
        return f'{self.full_name} ({self.get_reason_display()})'

    def execute(self):
        from django.utils import timezone
        from .pd_tools import erase_user
        user = User.objects.filter(id=self.user_id_ref).first()
        if user:
            self.files_deleted = erase_user(user)
        self.completed_at = timezone.now()
        self.save(update_fields=['files_deleted', 'completed_at'])


class LegalSettings(models.Model):
    """Реквизиты оператора ПДн и версия документов — редактируются в админке (одна запись)."""
    operator_name = models.CharField(max_length=200, blank=True, verbose_name='ФИО оператора',
                                     help_text='Например: Иванов Иван Иванович')
    email         = models.EmailField(blank=True, verbose_name='E-mail для обращений')
    address       = models.CharField(max_length=300, blank=True, verbose_name='Адрес для корреспонденции',
                                     help_text='Необязательно; на сайте показывается, только если заполнен')
    docs_date     = models.DateField(verbose_name='Дата редакции документов',
                                     help_text='Измените дату при существенной правке текстов — '
                                               'все пользователи подтвердят согласие заново')

    class Meta:
        verbose_name = 'Реквизиты оператора ПДн'
        verbose_name_plural = 'Реквизиты оператора ПДн'

    def __str__(self):
        return self.operator_name or 'Реквизиты не заполнены'

    @property
    def is_complete(self):
        return bool(self.operator_name and self.email)

    @property
    def version(self):
        return self.docs_date.isoformat()

    @classmethod
    def get(cls):
        import datetime
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create(docs_date=datetime.date(2026, 10, 28))
        return obj


class RegistrationSettings(models.Model):
    """Настройки регистрации студентов — редактируются в админке (одна запись)."""
    auto_approve = models.BooleanField(
        default=False, verbose_name='Автоматическое одобрение регистрации',
        help_text='Если включено, студент получает активную учётную запись сразу после '
                  'регистрации — без одобрения преподавателя. Он может войти в систему немедленно.')

    class Meta:
        verbose_name = 'Настройки регистрации'
        verbose_name_plural = 'Настройки регистрации'

    def __str__(self):
        return 'Авто-одобрение: ' + ('включено' if self.auto_approve else 'выключено')

    @classmethod
    def get(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj


# ══════════════════════════════════════════════════════════════════════════════
# ИТОГОВАЯ РАБОТА: случайная задача + 2 теоретических вопроса на студента
# ══════════════════════════════════════════════════════════════════════════════

class FinalTask(models.Model):
    """Пул практических задач для итоговой работы."""
    subject        = models.ForeignKey(Subject, on_delete=models.CASCADE,
                                       related_name='final_tasks', verbose_name='Предмет')
    title          = models.CharField(max_length=200, verbose_name='Название')
    description    = models.TextField(verbose_name='Условие')
    input_example  = models.TextField(blank=True, verbose_name='Пример входных данных')
    output_example = models.TextField(blank=True, verbose_name='Пример выходных данных')
    is_active      = models.BooleanField(default=True, verbose_name='Активна')

    class Meta:
        ordering = ['subject', 'id']
        verbose_name = 'Задача итоговой работы'
        verbose_name_plural = 'Итоговая: задачи'

    def __str__(self):
        return self.title


class FinalTheoryQuestion(models.Model):
    """Пул теоретических вопросов для итоговой работы (развёрнутый ответ)."""
    subject   = models.ForeignKey(Subject, on_delete=models.CASCADE,
                                  related_name='final_questions', verbose_name='Предмет')
    text      = models.TextField(verbose_name='Вопрос')
    is_active = models.BooleanField(default=True, verbose_name='Активен')

    class Meta:
        ordering = ['subject', 'id']
        verbose_name = 'Вопрос итоговой работы'
        verbose_name_plural = 'Итоговая: теоретические вопросы'

    def __str__(self):
        return self.text[:60]


class FinalExam(models.Model):
    """Вариант итоговой работы студента. Выдаётся один раз при первом открытии."""
    STATUS_CHOICES = [
        ('draft',     'Выполняется'),
        ('submitted', 'На проверке'),
        ('graded',    'Оценено'),
    ]
    GRADE_CHOICES = [(5, '5'), (4, '4'), (3, '3'), (2, '2')]

    student     = models.ForeignKey(User, on_delete=models.CASCADE,
                                    related_name='final_exams', verbose_name='Студент')
    subject     = models.ForeignKey(Subject, on_delete=models.CASCADE,
                                    related_name='final_exams', verbose_name='Предмет')
    task        = models.ForeignKey(FinalTask, on_delete=models.PROTECT, verbose_name='Задача')
    question1   = models.ForeignKey(FinalTheoryQuestion, on_delete=models.PROTECT,
                                    related_name='+', verbose_name='Вопрос 1')
    question2   = models.ForeignKey(FinalTheoryQuestion, on_delete=models.PROTECT,
                                    related_name='+', verbose_name='Вопрос 2')
    code        = models.TextField(blank=True, verbose_name='Код решения')
    answer1     = models.TextField(blank=True, verbose_name='Ответ на вопрос 1')
    answer2     = models.TextField(blank=True, verbose_name='Ответ на вопрос 2')
    status      = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft',
                                   verbose_name='Статус')
    grade       = models.PositiveSmallIntegerField(null=True, blank=True, choices=GRADE_CHOICES,
                                                   verbose_name='Оценка')
    teacher_comment = models.TextField(blank=True, verbose_name='Комментарий преподавателя')
    ai_verdict   = models.JSONField(default=dict, blank=True, verbose_name='Вердикт ИИ')
    graded_by   = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='+', verbose_name='Проверил')
    assigned_at  = models.DateTimeField(auto_now_add=True, verbose_name='Выдано')
    started_at   = models.DateTimeField(null=True, blank=True, verbose_name='Начато')
    focus_losses = models.PositiveIntegerField(default=0, verbose_name='Уходы со вкладки')
    submitted_at = models.DateTimeField(null=True, blank=True, verbose_name='Сдано')
    graded_at    = models.DateTimeField(null=True, blank=True, verbose_name='Оценено')

    class Meta:
        ordering = ['-assigned_at']
        unique_together = [('student', 'subject')]
        verbose_name = 'Итоговая работа'
        verbose_name_plural = 'Итоговая: работы студентов'

    TIME_LIMIT_MIN = 15
    GRACE_SECONDS = 30  # запас на задержку сети при отправке

    def __str__(self):
        return f'{self.student.last_name}: {self.task.title}'

    @property
    def expires_at(self):
        if not self.started_at:
            return None
        return self.started_at + timezone.timedelta(minutes=self.TIME_LIMIT_MIN)

    def seconds_left(self):
        if self.status != 'draft' or not self.started_at:
            return 0
        return max(0, int((self.expires_at - timezone.now()).total_seconds()))

    def accepts_answers(self):
        return (self.status == 'draft' and self.started_at is not None and
                timezone.now() <= self.expires_at + timezone.timedelta(seconds=self.GRACE_SECONDS))

    def refresh_status(self):
        """Время вышло, а студент не сдал — засчитывается последний сохранённый черновик."""
        if self.status == 'draft' and self.started_at and not self.accepts_answers():
            self.status = 'submitted'
            self.submitted_at = self.expires_at
            self.save(update_fields=['status', 'submitted_at'])
        return self

    @property
    def time_spent_fmt(self):
        if not (self.started_at and self.submitted_at):
            return None
        m, s = divmod(int((self.submitted_at - self.started_at).total_seconds()), 60)
        return f'{m}м {s:02d}с'

    @classmethod
    def assign(cls, student, subject):
        """Возвращает вариант студента, при первом обращении выдаёт случайный."""
        import random
        exam = cls.objects.filter(student=student, subject=subject).first()
        if exam:
            return exam
        tasks = list(FinalTask.objects.filter(subject=subject, is_active=True).values_list('id', flat=True))
        questions = list(FinalTheoryQuestion.objects.filter(subject=subject, is_active=True)
                         .values_list('id', flat=True))
        if not tasks or len(questions) < 2:
            return None
        q1, q2 = random.sample(questions, 2)
        exam, _ = cls.objects.get_or_create(
            student=student, subject=subject,
            defaults={'task_id': random.choice(tasks), 'question1_id': q1, 'question2_id': q2})
        return exam
