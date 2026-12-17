from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


# (значение_в_БД, подпись, эмодзи-иконка)
CATEGORY_CHOICES = [
    ("discipline", "Дисциплина", "🎯"),
    ("fitness", "Фитнес", "🏋️"),
    ("growth", "Саморазвитие", "🌱"),
    ("knowledge", "Знания", "📚"),
    ("own", "Своё", "✨"),
    ("rest", "Покой", "🧘"),
]

RANK_CHOICES = [
    ("D", "D", "🥉"),
    ("C", "C", "🥈"),
    ("B", "B", "🥇"),
    ("A", "A", "💎"),
    ("S", "S", "👑"),
]

REPEAT_CHOICES = [
    ("once", "Разовый"),
    ("daily", "Ежедневный"),
]

CATEGORY_ICONS = {value: icon for value, _, icon in CATEGORY_CHOICES}
RANK_ICONS = {value: icon for value, _, icon in RANK_CHOICES}


def xp_required_for_level(level: int) -> int:
    """Сколько XP нужно, чтобы перейти с `level` на следующий уровень."""
    base = 100
    return int(base * (level ** 1.5))


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile", verbose_name="Игрок")
    level = models.PositiveIntegerField(default=1, verbose_name="Уровень")
    xp = models.PositiveIntegerField(default=0, verbose_name="Опыт (XP)")
    coins = models.PositiveIntegerField(default=0, verbose_name="Монеты")

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def __str__(self):
        return f"{self.user.username} — {self.level} ур."

    @property
    def xp_to_next_level(self) -> int:
        return xp_required_for_level(self.level)

    @property
    def progress_percent(self) -> int:
        needed = self.xp_to_next_level
        if needed <= 0:
            return 100
        return min(100, int(self.xp / needed * 100))

    @property
    def rank_title(self) -> str:
        """Звание игрока по уровню — для украшения профиля."""
        if self.level >= 100:
            return "Легенда"
        if self.level >= 50:
            return "Мастер"
        if self.level >= 25:
            return "Ветеран"
        if self.level >= 10:
            return "Искатель"
        return "Новичок"

    def add_xp(self, amount: int):
        """Начисляет XP и каскадно поднимает уровень, если хватает опыта."""
        self.xp += amount
        leveled_up = False
        while self.xp >= self.xp_to_next_level:
            self.xp -= self.xp_to_next_level
            self.level += 1
            leveled_up = True
        self.save()
        return leveled_up

    def add_coins(self, amount: int):
        self.coins += amount
        self.save()


class Quest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="quests", verbose_name="Игрок")
    title = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    category = models.CharField(
        max_length=20,
        choices=[(v, l) for v, l, _ in CATEGORY_CHOICES],
        default="own",
        verbose_name="Категория",
    )
    rank = models.CharField(
        max_length=1,
        choices=[(v, l) for v, l, _ in RANK_CHOICES],
        default="D",
        verbose_name="Ранг",
    )
    repeat = models.CharField(
        max_length=10, choices=REPEAT_CHOICES, default="once", verbose_name="Повтор"
    )
    xp_reward = models.PositiveIntegerField(default=20, verbose_name="Награда XP")
    coin_reward = models.PositiveIntegerField(default=5, verbose_name="Награда, монеты")
    is_legendary = models.BooleanField(default=False, verbose_name="Легендарный квест недели")
    is_completed = models.BooleanField(
        default=False,
        verbose_name="Выполнен",
        help_text="Для разовых квестов — окончательный статус. Для ежедневных не используется.",
    )
    deadline = models.DateTimeField(blank=True, null=True, verbose_name="Срок")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создан")
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name="Выполнен когда")

    class Meta:
        verbose_name = "Квест"
        verbose_name_plural = "Квесты"
        ordering = ["is_completed", "-is_legendary", "repeat", "-created_at"]

    def __str__(self):
        return self.title

    @property
    def category_icon(self) -> str:
        return CATEGORY_ICONS.get(self.category, "✨")

    @property
    def rank_icon(self) -> str:
        return RANK_ICONS.get(self.rank, "🥉")

    @property
    def is_daily(self) -> bool:
        return self.repeat == "daily"

    def completed_today(self) -> bool:
        """Для ежедневных квестов — выполнен ли он уже сегодня."""
        if not self.is_daily:
            return self.is_completed
        return self.completions.filter(date=timezone.localdate()).exists()

    def complete(self, user=None):
        """Засчитывает выполнение. Для ежедневных — не блокирует квест навсегда,
        а просто логирует выполнение за сегодняшний день."""
        if self.is_daily:
            today = timezone.localdate()
            if self.completions.filter(date=today).exists():
                return False, False  # уже выполнено сегодня
            self.completions.create(date=today)
        else:
            if self.is_completed:
                return False, False
            self.is_completed = True
            self.completed_at = timezone.now()
            self.save()

        profile = self.user.profile
        leveled_up = profile.add_xp(self.xp_reward)
        profile.add_coins(self.coin_reward)
        return True, leveled_up


class QuestCompletion(models.Model):
    """Лог выполнения ежедневного квеста — одна запись на квест на календарный день."""
    quest = models.ForeignKey(Quest, on_delete=models.CASCADE, related_name="completions", verbose_name="Квест")
    date = models.DateField(default=timezone.localdate, verbose_name="Дата")

    class Meta:
        unique_together = ("quest", "date")
        ordering = ["-date"]
        verbose_name = "Выполнение ежедневного квеста"
        verbose_name_plural = "Выполнения ежедневных квестов"

    def __str__(self):
        return f"{self.quest.title} — {self.date}"


class DailyStreak(models.Model):
    """Одна запись на пользователя на календарный день, когда он выполнил хотя бы один квест."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="streak_days", verbose_name="Игрок")
    date = models.DateField(default=timezone.localdate, verbose_name="Дата")

    class Meta:
        unique_together = ("user", "date")
        ordering = ["-date"]
        verbose_name = "День стрика"
        verbose_name_plural = "Дни стрика"

    @classmethod
    def mark_today(cls, user):
        obj, created = cls.objects.get_or_create(user=user, date=timezone.localdate())
        return obj

    @classmethod
    def current_streak(cls, user) -> int:
        days = set(cls.objects.filter(user=user).values_list("date", flat=True))
        streak = 0
        cursor = timezone.localdate()
        while cursor in days:
            streak += 1
            cursor = cursor - timezone.timedelta(days=1)
        return streak
