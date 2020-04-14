from django.contrib import admin
from django.urls import path

from emails.views import receive, EmailDetailView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("incoming", receive),
    path("email/<uuid:uuid>", EmailDetailView.as_view()),
]
