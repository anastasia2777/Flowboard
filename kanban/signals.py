from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import CustomUser, UserProfile


@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    """Automatically creates a blank UserProfile instance whenever a new CustomUser is registered."""
    if created:
        UserProfile.objects.create(user=instance)
