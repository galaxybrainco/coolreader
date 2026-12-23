from urllib.parse import urlencode

from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse


class AdminOIDCMiddleware:
    """Send admin traffic through Pocket ID instead of Django passwords."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if self._enabled() and request.path.startswith("/admin/"):
            is_staff = request.user.is_authenticated and request.user.is_staff

            if request.path == "/admin/login/":
                if is_staff:
                    return redirect("/admin/")
                return self._to_oidc(request)

            if not is_staff:
                return self._to_oidc(request)

        return self.get_response(request)

    @staticmethod
    def _enabled():
        return bool(
            settings.SOCIAL_AUTH_OIDC_KEY and settings.SOCIAL_AUTH_OIDC_SECRET
        )

    @staticmethod
    def _to_oidc(request):
        query = urlencode({"next": request.get_full_path()})
        return redirect(f"{reverse('social:begin', args=['oidc'])}?{query}")
