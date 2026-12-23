from django.contrib import admin

from .models import AlertContact, AlertState


@admin.register(AlertContact)
class AlertContactAdmin(admin.ModelAdmin):
    list_display = ("email", "site")


@admin.register(AlertState)
class AlertStateAdmin(admin.ModelAdmin):
    list_display = ("site_check", "consecutive_failures", "is_alerting", "updated_at")