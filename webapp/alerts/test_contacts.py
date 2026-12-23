from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from webapp.sites.models import Site

from .models import AlertContact


class ContactSettingsTests(TestCase):
    def setUp(self):
        self.site = Site.objects.create(name="Shop", url="https://shop.example")
        self.staff = get_user_model().objects.create_user("staff1", password="pw", is_staff=True)
        self.url = reverse("site_settings", args=[self.site.pk])

    def test_page_requires_login(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_add_contact(self):
        self.client.force_login(self.staff)
        self.client.post(self.url, {"email": "owner@example.com"})
        self.assertEqual(AlertContact.objects.filter(site=self.site).count(), 1)

    def test_duplicate_contact_is_added_once(self):
        self.client.force_login(self.staff)
        self.client.post(self.url, {"email": "owner@example.com"})
        self.client.post(self.url, {"email": "owner@example.com"})
        self.assertEqual(AlertContact.objects.count(), 1)

    def test_invalid_email_is_rejected(self):
        self.client.force_login(self.staff)
        response = self.client.post(self.url, {"email": "not-an-email"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AlertContact.objects.count(), 0)

    def test_remove_contact(self):
        self.client.force_login(self.staff)
        contact = AlertContact.objects.create(site=self.site, email="a@example.com")
        self.client.post(reverse("delete_contact", args=[self.site.pk, contact.pk]))
        self.assertFalse(AlertContact.objects.filter(pk=contact.pk).exists())