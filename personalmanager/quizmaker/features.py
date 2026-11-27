from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect


def feature_enabled(name):
    return settings.FEATURES.get(name, False)


def feature_required(name):
    """Wraps a view so it redirects home while the feature is switched off."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not feature_enabled(name):
                messages.info(request, "That feature has been retired for now.")
                return redirect("quiz:home")
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def features(request):
    """Context processor: exposes {{ features.news_digest }} etc. to templates."""
    return {"features": settings.FEATURES}

def analytics(request):
    """Context processor: Umami settings for base.html."""
    return {"analytics": settings.UMAMI}