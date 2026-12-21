from django.contrib import admin

from .models import EmailMessage, EmailAddress


@admin.register(EmailMessage)
class EmailMessageAdmin(admin.ModelAdmin):
    list_display = (
        "uuid",
        "subject",
        "message_id",
        "is_read",
        "created",
        "updated",
    )


@admin.register(EmailAddress)
class EmailAddressAdmin(admin.ModelAdmin):
    list_display = ("uuid", "code", "user", "created", "updated")

