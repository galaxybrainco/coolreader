from django.contrib import admin
from django.urls import include, path

from emails.views import EmailDetailView, HomeView, receive

from .views import LoginView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("auth/", include("stagedoor.urls", namespace="stagedoor")),
    path("email/<uuid:uuid>", EmailDetailView.as_view()),
    path("incoming", receive),
    path("login", LoginView.as_view(), name="login"),
    path("", HomeView.as_view()),
]
