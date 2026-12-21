from django.contrib import admin

from .models import EmailMessage, EmailAddress, IncomingWebhook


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


@admin.register(IncomingWebhook)
class IncomingWebhookAdmin(admin.ModelAdmin):
    list_display = ("uuid", "confirmation_url", "topic_arn", "created", "updated")

