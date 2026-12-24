from django.contrib import admin
from django.urls import include, path

from coolreader import oidc
from emails.views import (
    EmailDetailView,
    EmailHTMLView,
    EmailListView,
    EmailReadToggle,
    HealthView,
    LoginView,
    receive,
)

urlpatterns = [
    path("admin/login/", oidc.admin_login, name="admin_oidc_login"),
    path("admin/", admin.site.urls),
    path("login/oidc", oidc.oidc_begin),
    path("login/oidc/", oidc.oidc_begin),
    path("", include("social_django.urls", namespace="social")),
    path("auth/", include("stagedoor.urls", namespace="stagedoor")),
    path("email/<uuid:uuid>", EmailDetailView.as_view(), name="email-detail"),
    path("email/<uuid:uuid>/html", EmailHTMLView.as_view(), name="email-html"),
    path("email/<uuid:uuid>/read", EmailReadToggle.as_view(), name="email-read-toggle"),
    path("incoming", receive, name="email-incoming"),
    path("healthz", HealthView.as_view(), name="healthz"),
    path("login", LoginView.as_view(), name="login"),
    path("", EmailListView.as_view(), name="home"),
]
