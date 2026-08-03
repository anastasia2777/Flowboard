from django.contrib.auth import authenticate
from django.contrib.auth.tokens import default_token_generator
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import Board, Column, CustomUser, Task


class BoardService:
    """
    Handles all business logic related to boards.

    Responsible for retrieving, creating, switching, and deleting boards,
    ensuring ownership checks.
    """

    @staticmethod
    def get_or_create_board(user, board_id=None, last_board_id=None):
        """Resolve the correct board to display for the given user."""
        if board_id:
            board = get_object_or_404(Board, id=board_id, owner=user)
            return board

        if last_board_id:
            board = Board.objects.filter(id=last_board_id, owner=user).first()
            if board:
                return board

        board = Board.objects.filter(owner=user).first()
        if board:
            return board

        return Board.create_default_board(user)

    @staticmethod
    @transaction.atomic
    def create_and_activate_board(user, board_name):
        """Create a new board and set it as active."""

        board = Board.objects.create(
            board_name=board_name,
            owner=user,
            is_active=False,
            color=Board._random_color(),
        )
        board.set_active()
        return board

    @staticmethod
    def switch_board(user, board_id):
        """Set the specified board as the user's active board."""

        board = get_object_or_404(Board, id=board_id, owner=user)
        board.set_active()
        return board

    @staticmethod
    @transaction.atomic
    def delete_board(user, board_id):
        """Delete the specified board and handle active-board reassignment."""

        board = get_object_or_404(Board, id=board_id, owner=user)
        deleted_board_name = board.board_name
        was_active = board.is_active

        board.delete()

        active_board = None

        if was_active:
            new_active_board = Board.objects.filter(owner=user).first()
            if not new_active_board:
                new_active_board = Board.create_default_board(user)
            new_active_board.set_active()
            active_board = new_active_board

        return deleted_board_name, active_board

    @staticmethod
    def has_reached_board_limit(user):
        """Check if the user has reached the maximum allowed number of boards (30)."""
        return Board.objects.filter(owner=user).count() >= 30


class ColumnService:
    """Handles creation and deletion of columns within boards."""

    @staticmethod
    def create_column(user, board_id, title):
        """Create a new column on the specified board."""
        board = get_object_or_404(
            Board,
            id=board_id,
            owner=user,
            is_active=True,
        )
        column = Column.objects.create(board=board, title=title)
        return column

    @staticmethod
    def delete_column(user, column_id):
        """Delete a column and all its tasks."""
        column = get_object_or_404(Column, id=column_id, board__owner=user)
        column.delete()

    @staticmethod
    def has_reached_column_limit(board_id):
        """Check if the specified board has reached the maximum allowed number of columns (30)."""
        return Column.objects.filter(board_id=board_id).count() >= 30


class TaskService:
    """Handles creation and deletion of tasks within columns."""

    @staticmethod
    def create_task(user, column_id, text):
        """Create a new task in the specified column."""
        column = get_object_or_404(
            Column,
            id=column_id,
            board__owner=user,
            board__is_active=True,
        )
        task = Task.objects.create(column=column, text=text)
        return task

    @staticmethod
    def delete_task(user, task_id):
        """Delete a task."""
        task = get_object_or_404(Task, id=task_id, column__board__owner=user)
        task.delete()

    @staticmethod
    def has_reached_task_limit(column_id):
        """Check if the specified column has reached the maximum allowed number of tasks (30)."""
        return Task.objects.filter(column_id=column_id).count() >= 30


class UserService:
    """Handles user registration and authentication."""

    @staticmethod
    def create_user(username, email, password):
        """Create a new user account."""
        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_active=False,
        )
        return user

    @staticmethod
    def is_email_taken(email):
        """Check if the given email already exists in the database."""
        return CustomUser.objects.filter(email=email.lower().strip()).exists()

    @staticmethod
    def activate_user_by_token(user_id, token):
        """Validate the token for a specific user ID and mark the account as active."""
        user = get_object_or_404(
            CustomUser,
            pk=user_id,
        )

        if not default_token_generator.check_token(
            user,
            token,
        ):
            raise ValueError("Invalid token")
        user.is_active = True

        user.save(update_fields=["is_active"])

        return user

    @staticmethod
    def get_user_by_id(user_id):
        """Retrieve a specific user instance by its primary key id."""
        return get_object_or_404(
            CustomUser,
            pk=user_id,
        )

    @staticmethod
    def login_user(request, username, password):
        """Authenticate a user by username/email and password."""
        user = authenticate(request, username=username, password=password)
        return user


class ProfileService:
    """Handles fetching statistics, updating user accounts, profiles, and password management."""

    @staticmethod
    def get_profile_stats(user):
        """Count and return the total number of boards and tasks owned by the specified user."""
        boards_count = Board.objects.filter(owner=user).count()
        tasks_count = Task.objects.filter(column__board__owner=user).count()

        return boards_count, tasks_count

    @staticmethod
    def update_user(user, username):
        """Persist new username"""
        user.username = username
        user.save(update_fields=["username"])

    @staticmethod
    def update_profile(profile, bio, avatar):
        """Persist new bio and optionally avatar."""
        profile.bio = bio
        if avatar:
            profile.avatar = avatar
        profile.save()

    @staticmethod
    def save_pending_email(profile, email):
        """Store the unverified email in the profile pending state."""
        profile.pending_email = email
        profile.save(update_fields=["pending_email"])

    @staticmethod
    def process_email_confirmation(user, token):
        """
        Validate the cryptographic timestamp token and safely migrate the pending email
        to the user's main email field, clearing the pending state.
        """
        signer = TimestampSigner()
        try:
            valid_user_id = signer.unsign(token, max_age=86400)

            if valid_user_id != str(user.id):
                return False

        except (SignatureExpired, BadSignature):
            return False

        profile = user.profile
        if profile.pending_email:
            user.email = profile.pending_email
            user.save(update_fields=["email"])

            profile.pending_email = None
            profile.save(update_fields=["pending_email"])
            return True

        return False

    @staticmethod
    def change_password(user, new_password):
        """Change the password of a user."""

        user.set_password(new_password)
        user.save()
        return user
