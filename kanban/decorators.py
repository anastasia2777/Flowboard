from django.contrib import messages
from django.shortcuts import redirect

from .utils import check_form_token


def require_token(action):
    """Decorator that blocks duplicate form submissions using a one-time token."""

    def decorator(view_func):
        def wrapped_view(request, *args, **kwargs):
            if request.method != "POST":
                return view_func(request, *args, **kwargs)

            token = request.POST.get("form_token")
            if not check_form_token(request, action, token):
                messages.error(
                    request, "Form already submitted. Please refresh the page."
                )
                return redirect("kanban:main_board")

            return view_func(request, *args, **kwargs)

        return wrapped_view

    return decorator
