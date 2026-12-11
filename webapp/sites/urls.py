from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("sites/<int:pk>/", views.site_detail, name="site_detail"),
]