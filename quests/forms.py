from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Quest


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["username", "password1", "password2"]
        labels = {
            "username": "Имя игрока",
        }
        help_texts = {
            "username": "Только буквы, цифры и @/./+/-/_",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "Пароль"
        self.fields["password2"].label = "Подтверждение пароля"
        self.fields["password2"].help_text = "Введи тот же пароль ещё раз."
        for field in self.fields.values():
            field.widget.attrs["type"] = field.widget.attrs.get(
                "type", "password" if "пароль" in field.label.lower() else "text"
            )


class RuAuthenticationForm(AuthenticationForm):
    """Форма входа с русскими подписями (стандартная показывает Username/Password)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Имя игрока"
        self.fields["username"].widget.attrs["type"] = "text"
        self.fields["password"].label = "Пароль"
        self.fields["password"].widget.attrs["type"] = "password"

    error_messages = {
        "invalid_login": "Неверное имя игрока или пароль.",
        "inactive": "Этот аккаунт отключён.",
    }


class QuestForm(forms.ModelForm):
    class Meta:
        model = Quest
        fields = ["title", "description", "category", "rank", "repeat", "xp_reward", "coin_reward", "deadline"]
        labels = {
            "title": "Название",
            "description": "Описание",
            "category": "Категория",
            "rank": "Ранг",
            "repeat": "Повтор",
            "xp_reward": "Награда XP",
            "coin_reward": "Награда, монеты",
            "deadline": "Срок (необязательно)",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "deadline": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }

