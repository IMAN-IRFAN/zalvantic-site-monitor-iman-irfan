from monitor.ssl_check import check_ssl
from monitor.uptime import check_uptime
from webapp.alerts.logic import process_result
from webapp.sites.models import Site

from .models import Check, Result


def _save(site, check_type, status, value):
    check, _ = Check.objects.get_or_create(site=site, check_type=check_type)
    if not check.is_active:
        return 0
    result = Result.objects.create(site_check=check, status=status, value=value)
    process_result(result)
    return 1


def run_all_checks():
    saved = 0
    for site in Site.objects.filter(is_active=True):
        up = check_uptime(site.url)
        saved += _save(site, Check.Type.UPTIME, "up" if up["up"] else "down", up["latency_ms"])
        ssl_result = check_ssl(site.url)
        saved += _save(
            site,
            Check.Type.SSL,
            "ok" if ssl_result["error"] is None else "error",
            ssl_result["days_left"],
        )
    return saved