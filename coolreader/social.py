from django.conf import settings
from social_core.exceptions import AuthPolicyError


def claim_groups(claims):
    groups = set()
    for key in ("groups", "client_groups"):
        value = claims.get(key) or []
        if isinstance(value, str):
            value = value.split()
        groups.update(value)
    return groups


def is_admin(claims):
    email = (claims.get("email") or "").strip().lower()
    admin_emails = {
        value.strip().lower()
        for value in settings.SOCIAL_AUTH_ADMIN_EMAILS
        if value.strip()
    }
    if email and email in admin_emails:
        return True
    return bool(claim_groups(claims) & set(settings.SOCIAL_AUTH_ADMIN_GROUPS))


def require_admin(backend, details=None, response=None, *args, **kwargs):
    claims = {**(details or {}), **(response or {})}
    if not is_admin(claims):
        raise AuthPolicyError(backend)
    return None


def grant_admin(backend, user=None, *args, **kwargs):
    if user is None:
        return None
    user.is_staff = True
    user.is_superuser = True
    user.set_unusable_password()
    user.save(update_fields=["is_staff", "is_superuser", "password"])
    return None
