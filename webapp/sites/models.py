from django.db import models


class Site(models.Model):
    name = models.CharField(max_length=100)
    url = models.URLField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name