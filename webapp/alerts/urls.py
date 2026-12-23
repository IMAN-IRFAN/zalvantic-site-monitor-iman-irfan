from django.urls import path

from . import views

urlpatterns = [
    path("sites/<int:pk>/settings/", views.site_settings, name="site_settings"),
    path(
        "sites/<int:pk>/settings/contacts/<int:contact_id>/delete/",
        views.delete_contact,
        name="delete_contact",
    ),
]