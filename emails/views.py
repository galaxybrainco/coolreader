import json
from email import message_from_string
from email.policy import SMTPUTF8

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import DetailView

from .models import Email


@csrf_exempt
def receive(request):
    body = request.body.decode("utf8")
    body = json.loads(body.replace("\n", ""))
    if body.get("Type") == "Notification":
        message = body.get("Message")
        message = json.loads(message)
        content = message["content"]
        msg = message_from_string(content, policy=SMTPUTF8)
        text_content = msg.get_body(preferencelist=("plain"))
        html_content = msg.get_body(preferencelist=("html", "plain"))
        subject = message["mail"]["commonHeaders"]["subject"]
        sender = message["mail"]["source"]
        to = message["mail"]["destination"]
        message_id = message["mail"]["messageId"]
        email, created = Email.objects.get_or_create(message_id=message_id)
        email.sender = sender
        email.text_content = text_content
        email.html_content = html_content
        email.save()
    return HttpResponse()


class EmailDetailView(DetailView):
    model = Email
    pk_url_kwarg = "uuid"
    template_name = "email_detail.html"
