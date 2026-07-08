from app.application.services.auth import slugify


def test_slugify_keeps_tenant_slugs_url_safe() -> None:
    assert slugify("Acme Office 2026!") == "acme-office-2026"
