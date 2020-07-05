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
