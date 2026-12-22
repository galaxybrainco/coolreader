import logging

from django.conf import settings
from mozilla_django_oidc.auth import OIDCAuthenticationBackend

logger = logging.getLogger(__name__)


def claim_groups(claims):
    groups = set()
    for key in ("groups", "client_groups"):
        value = claims.get(key) or []
        if isinstance(value, str):
            value = value.split()
        groups.update(value)
    return groups


class CoolReaderOIDCBackend(OIDCAuthenticationBackend):
    """Authenticate admin users through Pocket ID and restrict who may enter."""

    def is_admin_claim(self, claims):
        email = (claims.get("email") or "").strip().lower()
        if email and email in settings.OIDC_ADMIN_EMAILS:
            return True
        return bool(claim_groups(claims) & set(settings.OIDC_ADMIN_GROUPS))

    def verify_claims(self, claims):
        return super().verify_claims(claims) and self.is_admin_claim(claims)

    def _username_for(self, claims):
        username = (
            claims.get("preferred_username")
            or claims.get("email")
            or claims.get("sub")
            or "oidc-admin"
        )
        if self.UserModel.objects.filter(username=username).exists():
            username = f"oidc-{claims.get('sub', 'admin')}"
        return username[:150]

    def create_user(self, claims):
        if not self.is_admin_claim(claims):
            return None
        user = self.UserModel.objects.create_user(
            self._username_for(claims), email=claims.get("email", "")
        )
        user.is_staff = True
        user.is_superuser = True
        user.set_unusable_password()
        user.save()
        return user

    def update_user(self, user, claims):
        if not self.is_admin_claim(claims):
            return None
        user.is_staff = True
        user.is_superuser = True
        user.set_unusable_password()
        if claims.get("email"):
            user.email = claims["email"]
        user.save()
        return user
