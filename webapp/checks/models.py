from django.db import models


class Check(models.Model):
    class Type(models.TextChoices):
        UPTIME = "uptime", "Uptime"
        SSL = "ssl", "SSL expiry"

    site = models.ForeignKey("sites.Site", on_delete=models.CASCADE, related_name="checks")
    check_type = models.CharField(max_length=20, choices=Type.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("site", "check_type")

    def __str__(self):
        return f"{self.site.name} - {self.get_check_type_display()}"


class Result(models.Model):
    site_check = models.ForeignKey(Check, on_delete=models.CASCADE, related_name="results")
    status = models.CharField(max_length=20)
    value = models.FloatField(null=True, blank=True)
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-checked_at"]
        indexes = [models.Index(fields=["site_check", "checked_at"])]

    def __str__(self):
        return f"{self.site_check} - {self.status} at {self.checked_at:%Y-%m-%d %H:%M}"