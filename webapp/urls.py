from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("webapp.alerts.urls")),
    path("", include("webapp.sites.urls")),
]