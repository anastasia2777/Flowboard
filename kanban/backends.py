from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


CurrentUserModel = get_user_model()


class EmailBackend(ModelBackend):
    """Authenticate users by case-insensitive username or email."""
    def authenticate(
        self, request, username=None, password=None, **kwargs
    ):
        try:
            user = CurrentUserModel.objects.get(
                Q(username__iexact=username) |
                Q(email__iexact=username)
            )
        except CurrentUserModel.DoesNotExist:
            return None

        if user.check_password(password):
            return user
        return None
