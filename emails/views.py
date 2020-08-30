import json
from email import message_from_string
from email.policy import SMTPUTF8
from pathlib import Path

import boto3
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import DetailView

from rest_framework import generics

from coolreader.views import CoolReaderAPIMixin

from .models import EmailMessage, EmailAddress, IncomingWebhook
from .serializers import EmailMessageSerializer


@csrf_exempt
def receive(request):
    body = request.body.decode("utf8")
    body = json.loads(body.replace("\n", ""))

    if body.get("Type") == "SubscriptionConfirmation":
        webhook_confirmation = IncomingWebhook.objects.create(
            confirmation_url=body.get("SubscribeURL"), topic_arn=body.get("TopicArn")
        )

    if body.get("Type") == "Notification":
        message = body.get("Message")
        message = json.loads(message)
        s3 = boto3.client("s3")

        file_name = message["receipt"]["action"]["objectKey"]
        Path("./.tmp/").mkdir(parents=True, exist_ok=True)

        s3.download_file(
            settings.AWS_STORAGE_BUCKET_NAME, file_name, f".tmp/{file_name}"
        )

        with open(f".tmp/{file_name}") as email_file:
            content = email_file.read()

        msg = message_from_string(content, policy=SMTPUTF8)
        email, created = EmailMessage.objects.get_or_create(
            message_id=message["mail"]["messageId"]
        )
        email.sender = message["mail"]["source"]
        email.recipient = message["mail"]["destination"][0]
        email.text_content = msg.get_body(preferencelist=("plain")).get_payload()
        email.html_content = msg.get_body(
            preferencelist=("html", "plain")
        ).get_payload()
        email.subject = message["mail"]["commonHeaders"]["subject"]

        # TODO: Should we iterate over recipients here?
        address_code = email.recipient.split("@")[0]
        try:
            email.receiving_address = EmailAddress.objects.get(code=address_code)
        except EmailAddress.DoesNotExist:
            print("EmailAddress for email not found")
        email.save()
    return HttpResponse()


class EmailDetailView(DetailView):
    model = EmailMessage
    pk_url_kwarg = "uuid"
    template_name = "email_detail.html"


class HomeView(CoolReaderAPIMixin, generics.ListCreateAPIView):
    template_name = "home.html"
    queryset = EmailMessage.objects.all()
    serializer_class = EmailMessageSerializer
