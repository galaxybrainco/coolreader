import base64
import hmac
import json
import logging

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.utils.html import escape
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView, TemplateView

from .models import EmailAddress, EmailMessage
from .sanitize import sanitize_email_html

logger = logging.getLogger(__name__)


def user_emails(user):
    """All messages addressed to a user, either directly or through an address."""
    return EmailMessage.objects.filter(
        Q(receiving_user=user) | Q(receiving_address__user=user)
    ).distinct()


def webhook_is_authorized(request):
    username = settings.POSTMARK_WEBHOOK_USERNAME
    password = settings.POSTMARK_WEBHOOK_PASSWORD
    if not username and not password:
        return settings.DEBUG
    header = request.headers.get("Authorization", "")
    if not header.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(header[6:]).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return False
    return hmac.compare_digest(decoded, f"{username}:{password}")


def recipient_email(payload):
    """Prefer the clean ToFull address, falling back to raw recipient fields."""
    for entry in payload.get("ToFull") or []:
        if entry.get("Email"):
            return entry["Email"]
    recipient = payload.get("OriginalRecipient") or payload.get("To", "")
    if "<" in recipient and ">" in recipient:
        recipient = recipient[recipient.find("<") + 1 : recipient.find(">")]
    return recipient.strip()


def recipient_code(payload):
    """Find the local-part address code from a Postmark payload."""
    recipient = recipient_email(payload)
    if not recipient or "@" not in recipient:
        return ""
    return recipient.split("@", 1)[0].split("+", 1)[0].strip().lower()


def store_postmark_email(payload):
    """Persist a Postmark inbound webhook payload as an EmailMessage."""
    message_id = payload.get("MessageID")
    if not message_id:
        raise ValueError("Postmark payload is missing MessageID")

    recipient = recipient_email(payload)
    email = EmailMessage.objects.filter(message_id=message_id).first()
    if email is None:
        email = EmailMessage(message_id=message_id)
    email.sender = payload.get("From", "")
    email.recipient = recipient
    email.subject = payload.get("Subject", "")
    email.text_content = payload.get("TextBody", "")
    email.html_content = payload.get("HtmlBody", "")

    code = recipient_code(payload)
    address = EmailAddress.objects.filter(code__iexact=code).first() if code else None
    if address is None:
        logger.warning("EmailAddress for %s not found", recipient)

    email.receiving_address = address
    email.receiving_user = address.user if address and address.user_id else None
    email.save()
    return email


@csrf_exempt
@require_POST
def receive(request):
    if not webhook_is_authorized(request):
        response = HttpResponse(status=401)
        response["WWW-Authenticate"] = 'Basic realm="incoming"'
        return response

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponseBadRequest("Invalid JSON payload")

    try:
        store_postmark_email(payload)
    except ValueError as exc:
        return HttpResponseBadRequest(str(exc))

    return HttpResponse()


class HealthView(View):
    def get(self, request):
        return HttpResponse("ok", content_type="text/plain")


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
        html = render_to_string("emails/email_html.html", {"body": body})
        response = HttpResponse(html, content_type="text/html; charset=utf-8")
        response["Content-Security-Policy"] = (
            "sandbox; default-src 'none'; img-src https: data:; "
            "style-src 'unsafe-inline'; font-src data:"
        )
        response["X-Frame-Options"] = "SAMEORIGIN"
        response["X-Content-Type-Options"] = "nosniff"
        return response
