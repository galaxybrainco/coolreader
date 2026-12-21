import json
import logging
from email import message_from_string
from email.policy import SMTPUTF8
from pathlib import Path

import boto3
from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render
from django.utils.html import escape
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import DetailView, ListView, TemplateView

from .models import EmailAddress, EmailMessage, IncomingWebhook
from .sanitize import sanitize_email_html

logger = logging.getLogger(__name__)


def user_emails(user):
    """All messages addressed to a user, either directly or through an address."""
    return EmailMessage.objects.filter(
        Q(receiving_user=user) | Q(receiving_address__user=user)
    ).distinct()


def webhook_is_authorized(request):
    secret = settings.SNS_WEBHOOK_SECRET
    if not secret:
        return settings.DEBUG
    return request.headers.get("X-Webhook-Secret") == secret


def store_email(content, message):
    """Parse a raw MIME message and persist it as an EmailMessage."""
    parsed = message_from_string(content, policy=SMTPUTF8)
    email, _ = EmailMessage.objects.get_or_create(
        message_id=message["mail"]["messageId"]
    )
    email.sender = message["mail"]["source"]
    email.recipient = message["mail"]["destination"][0]
    email.subject = message["mail"]["commonHeaders"].get("subject", "")

    body = parsed.get_body(preferencelist=("plain",))
    email.text_content = body.get_content() if body else ""

    html_body = parsed.get_body(preferencelist=("html", "plain"))
    email.html_content = html_body.get_content() if html_body else ""

    address_code = email.recipient.split("@")[0]
    try:
        address = EmailAddress.objects.get(code=address_code)
    except EmailAddress.DoesNotExist:
        logger.warning("EmailAddress for %s not found", email.recipient)
        address = None

    email.receiving_address = address
    if address and address.user_id:
        email.receiving_user = address.user
    email.save()
    return email


def process_notification(message):
    """Download the SES object and store the email it contains."""
    s3 = boto3.client("s3")
    file_name = message["receipt"]["action"]["objectKey"]
    Path("./.tmp/").mkdir(parents=True, exist_ok=True)
    local_path = Path(".tmp") / file_name
    s3.download_file(settings.AWS_STORAGE_BUCKET_NAME, file_name, str(local_path))
    return store_email(local_path.read_text(), message)


@csrf_exempt
def receive(request):
    if not webhook_is_authorized(request):
        return HttpResponseForbidden()

    try:
        body = json.loads(request.body.decode("utf8").replace("\n", ""))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponseBadRequest("Invalid JSON payload")

    if body.get("Type") == "SubscriptionConfirmation":
        IncomingWebhook.objects.create(
            confirmation_url=body.get("SubscribeURL", ""),
            topic_arn=body.get("TopicArn", ""),
        )

    if body.get("Type") == "Notification":
        process_notification(json.loads(body.get("Message", "{}")))

    return HttpResponse()


class LoginView(TemplateView):
    template_name = "login.html"

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        context["next"] = self.request.GET.get("next", "/")
        return context


class EmailListView(LoginRequiredMixin, ListView):
    model = EmailMessage
    template_name = "emails/email_list.html"
    context_object_name = "emails"
    paginate_by = 50

    def get_queryset(self):
        queryset = user_emails(self.request.user).order_by("-created")
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(subject__icontains=query)
                | Q(sender__icontains=query)
                | Q(text_content__icontains=query)
            )
        return queryset

    def get_template_names(self):
        if self.request.headers.get("HX-Request"):
            return ["emails/_email_list.html"]
        return [self.template_name]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["q"] = self.request.GET.get("q", "").strip()
        return context


class EmailDetailView(LoginRequiredMixin, DetailView):
    model = EmailMessage
    pk_url_kwarg = "uuid"
    context_object_name = "email"
    template_name = "emails/email_detail.html"

    def get_queryset(self):
        return user_emails(self.request.user)

    def get_template_names(self):
        if self.request.headers.get("HX-Request"):
            return ["emails/_email_detail.html"]
        return [self.template_name]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["oob_row"] = bool(self.request.headers.get("HX-Request"))
        return context

    def get_object(self, queryset=None):
        email = super().get_object(queryset)
        if not email.is_read:
            email.is_read = True
            email.save(update_fields=["is_read", "updated"])
        return email


class EmailReadToggle(LoginRequiredMixin, View):
    def post(self, request, uuid):
        email = get_object_or_404(user_emails(request.user), uuid=uuid)
        email.is_read = not email.is_read
        email.save(update_fields=["is_read", "updated"])
        return render(request, "emails/_email_row.html", {"email": email})


class EmailHTMLView(LoginRequiredMixin, DetailView):
    model = EmailMessage
    pk_url_kwarg = "uuid"

    def get_queryset(self):
        return user_emails(self.request.user)

    def render_to_response(self, context, **kwargs):
        email = self.object
        body = sanitize_email_html(email.html_content)
        if not body:
            body = f"<pre>{escape(email.text_content)}</pre>" if email.text_content else ""
        response = HttpResponse(body, content_type="text/html; charset=utf-8")
        response["Content-Security-Policy"] = (
            "sandbox; default-src 'none'; img-src https: data:; "
            "style-src 'unsafe-inline'; font-src data:"
        )
        response["X-Content-Type-Options"] = "nosniff"
        return response
