from celery import shared_task
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.core.signing import TimestampSigner
from django.urls import reverse

from .models import CustomUser


@shared_task
def send_activation_email(user_id):
    user = CustomUser.objects.get(pk=user_id)

    token = default_token_generator.make_token(user)

    activation_url = (
        f"{settings.SITE_URL}"
        f"{reverse('kanban:activate_account', args=[user.id, token])}"
    )

    subject = "Activate your account"

    message = (
        f"Hello {user.username}, \n\n"
        f"Activate your account using the link below:\n\n"
        f"{activation_url}\n\n"
        f"If you did not register, ignore this email"
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


@shared_task
def send_email_change_activation(user_id, new_email):
    user = CustomUser.objects.get(pk=user_id)

    signer = TimestampSigner()
    token = signer.sign(str(user.id))

    activation_url = (
        f"{settings.SITE_URL}"
        f"{reverse('kanban:confirm_email_change', args=[user.id, token])}"
    )

    subject = "Confirm your new email address"

    message = (
        f"Hello {user.username},\n\n"
        f"You requested to change your email address. Please confirm it by clicking the link below:\n\n"
        f"{activation_url}\n\n"
        f"If you did not request this change, please ignore this email."
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[new_email],
        fail_silently=False,
    )
