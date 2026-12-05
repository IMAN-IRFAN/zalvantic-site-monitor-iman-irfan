from django.contrib import admin

from .models import Check, Result


@admin.register(Check)
class CheckAdmin(admin.ModelAdmin):
    list_display = ("site", "check_type", "is_active")
    list_filter = ("check_type", "is_active")


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("site_check", "status", "value", "checked_at")
    list_filter = ("status", "site_check__check_type")