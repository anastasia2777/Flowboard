import random

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models, transaction

BOARD_GRADIENT_CHOICES = [
    ("blue", "Blue"),
    ("pink", "Pink"),
    ("green", "Green"),
    ("orange", "Orange"),
]


class CustomUser(AbstractUser):
    """Custom user model that supports authentication via email and username."""

    email = models.EmailField(unique=True)

    def save(self, *args, **kwargs):
        if self.username:
            self.username = self.username.lower()
        if self.email:
            self.email = self.email.lower()
        super().save(*args, **kwargs)


class Board(models.Model):
    board_name = models.CharField(max_length=70)
    color = models.CharField(max_length=20, default="blue")
    owner = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="boards"
    )
    is_active = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "is_active"],
                condition=models.Q(is_active=True),
                name="unique_active_board_per_user",
            )
        ]

    @staticmethod
    def _random_color():
        return random.choice([c[0] for c in BOARD_GRADIENT_CHOICES])

    @classmethod
    @transaction.atomic
    def create_default_board(cls, user):
        """Return a new board with columns and sample tasks."""
        board = cls.objects.create(
            board_name="My Tasks", owner=user, is_active=True, color=cls._random_color()
        )
        column1 = Column.objects.create(board=board, title="To Do")
        column2 = Column.objects.create(board=board, title="In Progress")
        column3 = Column.objects.create(board=board, title="Done")

        Task.objects.create(column=column1, text="Water the plants")
        Task.objects.create(column=column2, text="Do a workout")
        Task.objects.create(column=column2, text="Finish reading a book")
        Task.objects.create(column=column3, text="Walk the dog")

        return board

    @transaction.atomic
    def set_active(self):
        """Ensure exactly one active board per user by deactivating all others first."""
        Board.objects.filter(owner=self.owner).update(is_active=False)
        self.is_active = True
        self.save(update_fields=["is_active"])


class UserProfile(models.Model):
    """Stores supplementary user information and user-defined notification preferences."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    avatar = models.ImageField(upload_to="avatars", blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True)
    pending_email = models.EmailField(blank=True, null=True)

    class Meta:
        db_table = "user_profile"
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"


class Column(models.Model):
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="columns")
    title = models.CharField(max_length=70)


class Task(models.Model):
    column = models.ForeignKey(Column, on_delete=models.CASCADE, related_name="tasks")
    text = models.CharField(max_length=255)
