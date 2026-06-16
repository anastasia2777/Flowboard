from django.contrib.auth import authenticate
from django.contrib.auth.tokens import default_token_generator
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
    def activate_user_by_token(user_id, token):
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
    def login_user(request, username, password):
        """Authenticate a user by username/email and password."""
        user = authenticate(request, username=username, password=password)
        return user
