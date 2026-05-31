import pytest

from django.http import Http404
from django.urls import reverse

from .models import Board, Column, Task, CustomUser
from .services import TaskService, ColumnService, BoardService


@pytest.mark.django_db
def test_cannot_create_task_in_inactive_board():
    """
    Verify that TaskService.create_task raises Http404 when the column
    belongs to a board that is not active.
    """
    user = CustomUser.objects.create_user(
        username='user',
        email='user@gmail.com',
        password='12345678ab'
    )

    inactive_board = Board.objects.create(
        board_name='Inactive',
        owner=user,
        is_active=False
    )

    inactive_column = Column.objects.create(
        board=inactive_board,
        title='hack'
    )

    with pytest.raises(Http404):
        TaskService.create_task(
            user=user,
            column_id=inactive_column.id,
            text='hack'
        )


@pytest.mark.django_db
def test_cannot_create_task_for_another_user():
    """
    TaskService.create_task must raise Http404 when the column
    belongs to another user's board.
    """
    user1 = CustomUser.objects.create_user(
        username='user1',
        email='user1@gmail.com',
        password='12345678ab'
    )

    user2 = CustomUser.objects.create_user(
        username='user2',
        email='user2@gmail.com',
        password='12345678ab'
    )

    board = Board.objects.create(
        board_name='User 1 Board',
        owner=user1,
        is_active=True
    )

    user1_column = Column.objects.create(
        board=board,
        title='secret'
    )

    with pytest.raises(Http404):
        TaskService.create_task(
            user=user2,
            column_id=user1_column.id,
            text='hack'
        )


@pytest.mark.django_db
def test_cannot_create_column_in_inactive_board():
    """
    Verify that ColumnService.create_column refuses to create a column
    in an inactive board (Http404).
    """
    user = CustomUser.objects.create_user(
        username='user',
        email='user@gmail.com',
        password='12345678ab'
    )

    board = Board.objects.create(
        board_name='Inactive Board',
        owner=user,
        is_active=False
    )

    with pytest.raises(Http404):
        ColumnService.create_column(
            user=user,
            board_id=board.id,
            title='hack'
        )


@pytest.mark.django_db
def test_cannot_create_column_in_another_user_board():
    """
    ColumnService.create_column must raise Http404 when
    the board belongs to another user.
    """
    user1 = CustomUser.objects.create_user(
        username='user1',
        email='user1@gmail.com',
        password='12345678ab'
    )

    user2 = CustomUser.objects.create_user(
        username='user2',
        email='user2@gmail.com',
        password='12345678ab'
    )

    board = Board.objects.create(
        board_name='User 1 Board',
        owner=user1,
        is_active=True
    )

    with pytest.raises(Http404):
        ColumnService.create_column(
            user=user2,
            board_id=board.id,
            title='hack'
        )


@pytest.mark.django_db
def test_cannot_create_board_for_another_user(client):
    """
    Protection against cross‑user board creation.
    The view ignores any supplied owner_id and always assigns the board
    to the currently authenticated user.
    """
    user1 = CustomUser.objects.create_user(
        username='user1',
        email='user1@gmail.com',
        password='12345678ab'
    )

    user2 = CustomUser.objects.create_user(
        username='user2',
        email='user2@gmail.com',
        password='12345678ab'
    )

    client.force_login(user1)

    response = client.post(
        reverse('kanban:create_board'),
        {
            'board_name': 'hacked board',
            'owner_id': user2.id
        }
    )

    assert response.status_code == 302

    board = Board.objects.get(board_name='hacked board')

    assert board.owner == user1
    assert board.owner != user2
