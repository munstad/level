from django.contrib import admin

from .models import DailyStreak, Profile, Quest, QuestCompletion

admin.site.site_header = "LevelUp — админка"
admin.site.site_title = "LevelUp"
admin.site.index_title = "Панель управления"


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "level", "xp", "coins")
    search_fields = ("user__username",)


@admin.register(Quest)
class QuestAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "category", "rank", "repeat", "xp_reward", "is_completed", "is_legendary")
    list_filter = ("category", "rank", "repeat", "is_completed", "is_legendary")
    search_fields = ("title", "user__username")


@admin.register(QuestCompletion)
class QuestCompletionAdmin(admin.ModelAdmin):
    list_display = ("quest", "date")
    list_filter = ("date",)


@admin.register(DailyStreak)
class DailyStreakAdmin(admin.ModelAdmin):
    list_display = ("user", "date")
    list_filter = ("date",)
