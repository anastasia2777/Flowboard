import secrets

from django.core.cache import cache

PREFIX = "ftok"


def set_form_token(request, action):
    """Generate and store a one-time form token for the given action."""
    token = secrets.token_urlsafe(32)
    key = f"{PREFIX}:{request.user.pk}:{action}:{token}"
    cache.set(key, True, 300)
    return token


def check_form_token(request, action, token):
    """Validate and consume a one-time form token. Returns True if valid."""
    if not token:
        return False
    key = f"{PREFIX}:{request.user.pk}:{action}:{token}"
    deleted = cache.delete(key)
    return bool(deleted)
