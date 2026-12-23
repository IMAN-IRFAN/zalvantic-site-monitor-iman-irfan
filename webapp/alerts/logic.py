from django.conf import settings
from django.core.mail import send_mail

from .models import AlertState

FAILURES_BEFORE_ALERT = 2  # alert after 2 failed checks in a row
SSL_WARN_DAYS = 14


def is_failure(check, status, value):
    if check.check_type == "uptime":
        return status != "up"
    return status != "ok" or (value is not None and value < SSL_WARN_DAYS)


def send_alert_email(check, result, action):
    site = check.site
    recipients = list(site.contacts.values_list("email", flat=True))
    if not recipients:
        return 0
    label = check.get_check_type_display()
    if action == "alert":
        subject = f"[ALERT] {site.name}: {label} check is failing"
        body = (
            f"{site.name} ({site.url}) has failed {FAILURES_BEFORE_ALERT} {label} checks in a row.\n"
            f"Latest result: {result.status} (value: {result.value})"
        )
    else:
        subject = f"[RECOVERED] {site.name}: {label} check is OK again"
        body = f"{site.name} ({site.url}) is back to normal."
    return send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, recipients)


def process_result(result):
    """Update the alert state for one new result. Returns 'alert', 'recovery' or None."""
    check = result.site_check
    state, _ = AlertState.objects.get_or_create(site_check=check)
    action = None
    if is_failure(check, result.status, result.value):
        state.consecutive_failures += 1
        if state.consecutive_failures >= FAILURES_BEFORE_ALERT and not state.is_alerting:
            state.is_alerting = True
            action = "alert"
    else:
        if state.is_alerting:
            action = "recovery"
        state.consecutive_failures = 0
        state.is_alerting = False
    state.save()
    if action:
        send_alert_email(check, result, action)
    return action