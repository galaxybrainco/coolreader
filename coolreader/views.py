from django.shortcuts import redirect, render
from django.views.generic.base import TemplateView
from rest_framework.renderers import (
    BrowsableAPIRenderer,
    JSONRenderer,
    TemplateHTMLRenderer,
)


class CoolReaderAPIMixin(object):

    renderer_classes = [
        JSONRenderer,
        TemplateHTMLRenderer,
    ]

    def get_renderers(self):
        renderer_classes = self.renderer_classes
        if self.request.user.is_staff:
            renderer_classes += [BrowsableAPIRenderer]
        return [renderer() for renderer in renderer_classes]


class LoginView(TemplateView):

    template_name = "login.html"

    def get_context_data(self, *args, **kwargs):
        context = super(LoginView, self).get_context_data(*args, **kwargs)
        context["next"] = "/"
        if self.request.GET.get("next"):
            context["next"] = self.request.GET.get("next")
        return context
