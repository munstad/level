from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import models
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.generic import CreateView

from .forms import QuestForm, RegisterForm, RuAuthenticationForm
from .models import CATEGORY_CHOICES, DailyStreak, Quest, QuestCompletion


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "quests/register.html"
    success_url = "/"

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response


class CustomLoginView(LoginView):
    template_name = "quests/login.html"
    authentication_form = RuAuthenticationForm


@login_required
def dashboard(request):
    profile = request.user.profile
    category = request.GET.get("category")
    only_daily = request.GET.get("daily") == "1"

    # Разовые квесты, которые ещё не выполнены + все ежедневные (они не "заканчиваются",
    # а просто обновляются каждый день — поэтому не фильтруются по is_completed).
    quests = Quest.objects.filter(user=request.user).filter(
        models.Q(repeat="once", is_completed=False) | models.Q(repeat="daily")
    )
    if category:
        quests = quests.filter(category=category)
    if only_daily:
        quests = quests.filter(repeat="daily")

    today = timezone.localdate()
    done_today_ids = set(
        QuestCompletion.objects.filter(quest__in=quests, date=today).values_list("quest_id", flat=True)
    )

    quests = list(quests)
    for q in quests:
        q.done_today = q.id in done_today_ids

    completed_once_today = Quest.objects.filter(
        user=request.user, is_completed=True, completed_at__date=today
    ).count()
    completed_daily_today = len(done_today_ids)

    context = {
        "profile": profile,
        "quests": quests,
        "categories": CATEGORY_CHOICES,
        "active_category": category,
        "only_daily": only_daily,
        "streak": DailyStreak.current_streak(request.user),
        "completed_today": completed_once_today + completed_daily_today,
    }
    return render(request, "quests/dashboard.html", context)


@login_required
def quest_create(request):
    if request.method == "POST":
        form = QuestForm(request.POST)
        if form.is_valid():
            quest = form.save(commit=False)
            quest.user = request.user
            quest.save()
            messages.success(request, "✅ Квест добавлен.")
            return redirect("dashboard")
    else:
        form = QuestForm()
    return render(request, "quests/quest_form.html", {"form": form})


@login_required
def quest_complete(request, pk):
    quest = get_object_or_404(Quest, pk=pk, user=request.user)
    if request.method == "POST":
        changed, leveled_up = quest.complete()
        if changed:
            DailyStreak.mark_today(request.user)
            if leveled_up:
                messages.success(request, f"🎉 Новый уровень: {request.user.profile.level}!")
            else:
                messages.success(request, f"⚡ +{quest.xp_reward} XP, 🪙 +{quest.coin_reward} монет")
        else:
            messages.info(request, "Этот квест на сегодня уже выполнен. Возвращайся завтра!")
    return redirect("dashboard")


@login_required
def quest_delete(request, pk):
    quest = get_object_or_404(Quest, pk=pk, user=request.user)
    if request.method == "POST":
        quest.delete()
        messages.info(request, "🗑 Квест удалён.")
    return redirect("dashboard")
