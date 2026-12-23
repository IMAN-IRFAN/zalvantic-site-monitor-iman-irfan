from django import forms
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render

from webapp.sites.models import Site

from .models import AlertContact


class ContactForm(forms.ModelForm):
    class Meta:
        model = AlertContact
        fields = ["email"]


@staff_member_required
def site_settings(request, pk):
    site = get_object_or_404(Site, pk=pk)
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        AlertContact.objects.get_or_create(site=site, email=form.cleaned_data["email"])
        return redirect("site_settings", pk=site.pk)
    contacts = site.contacts.order_by("email")
    return render(
        request, "alerts/site_settings.html", {"site": site, "form": form, "contacts": contacts}
    )


@staff_member_required
def delete_contact(request, pk, contact_id):
    if request.method == "POST":
        AlertContact.objects.filter(pk=contact_id, site_id=pk).delete()
    return redirect("site_settings", pk=pk)