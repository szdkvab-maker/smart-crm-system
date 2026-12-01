from functools import wraps

from django.conf import settings
from django.http import Http404


def template_features(request):
    return {"model_ai_enabled": settings.MODEL_AI_ENABLED}


def model_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not settings.MODEL_AI_ENABLED:
            raise Http404
        return view(request, *args, **kwargs)
    return wrapped
