from django.db import models


class AlertContact(models.Model):
    site = models.ForeignKey("sites.Site", on_delete=models.CASCADE, related_name="contacts")
    email = models.EmailField()

    class Meta:
        unique_together = ("site", "email")

    def __str__(self):
        return f"{self.email} ({self.site.name})"


class AlertState(models.Model):
    site_check = models.OneToOneField(
        "checks.Check", on_delete=models.CASCADE, related_name="alert_state"
    )
    consecutive_failures = models.PositiveIntegerField(default=0)
    is_alerting = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)