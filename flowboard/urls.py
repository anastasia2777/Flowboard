from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, reverse_lazy

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "password_reset/",
        auth_views.PasswordResetView.as_view(
            template_name="kanban/password/password_reset.html",
            success_url=reverse_lazy("password_reset_email_sent"),
        ),
        name="password_reset",
    ),
    path(
        "password_reset/email_sent/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="kanban/password/password_reset_email_sent.html"
        ),
        name="password_reset_email_sent",
    ),
    path(
        "password_reset_confirm/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="kanban/password/password_reset_confirm.html",
            success_url=reverse_lazy("password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "password_reset_complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="kanban/password/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    path("", include("kanban.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
