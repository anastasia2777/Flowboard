from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .decorators import require_token
from .forms import ColumnForm, CustomLoginForm, CustomUserCreationForm, TaskForm
from .services import BoardService, ColumnService, TaskService, UserService
from .tasks import send_activation_email


@login_required
def get_main_board_page(request, board_id=None):
    """Display the current user's kanban board."""
    last_board_id = request.session.get("last_board_id")
    board = BoardService.get_or_create_board(
        user=request.user,
        board_id=board_id,
        last_board_id=last_board_id,
    )

    request.session["last_board_id"] = board.id

    columns = board.columns.all()
    column_form = ColumnForm()
    task_form = TaskForm()

    context = {
        "board": board,
        "columns": columns,
        "column_form": column_form,
        "task_form": task_form,
    }

    return render(request, "kanban/main.html", context)


@login_required
@require_token("create_board")
def create_and_activate_board(request):
    """Create a new board and set it as active."""
    board_name = request.POST.get("board_name", "").strip()
    if not board_name:
        messages.error(request, "Board name is required")
        return redirect("kanban:main_board")

    board = BoardService.create_and_activate_board(
        user=request.user,
        board_name=board_name,
    )
    request.session["last_board_id"] = board.id
    messages.success(request, f'Board "{board.board_name}" is now active')
    return redirect("kanban:main_board")


@login_required
def switch_board(request, board_id):
    """Switch the active board to the selected one."""
    if request.method != "POST":
        messages.error(request, "Invalid method.")
        return redirect("kanban:main_board")
    board = BoardService.switch_board(
        user=request.user,
        board_id=board_id,
    )
    request.session["last_board_id"] = board.id
    messages.info(request, f'Board "{board.board_name}" selected')
    return redirect("kanban:main_board")


@login_required
@require_token("delete_board")
def delete_board(request):
    """Remove the specified board and switch to a remaining board."""
    board_id = request.POST.get("board_id")
    deleted_board_name, active_board = BoardService.delete_board(
        user=request.user,
        board_id=board_id,
    )

    if active_board:
        request.session["last_board_id"] = active_board.id
    messages.success(request, f'Board "{deleted_board_name}" has been deleted')
    return redirect("kanban:main_board")


@login_required
@require_token("add_column")
def add_column(request):
    """Add a new column to the current board."""
    column_form = ColumnForm(request.POST)

    if not column_form.is_valid():
        messages.error(request, "Invalid column title")
        return redirect("kanban:main_board")

    board_id = request.POST.get("board_id")
    if not board_id:
        messages.error(request, "An unexpected error occurred")
        return redirect("kanban:main_board")

    ColumnService.create_column(
        user=request.user,
        board_id=board_id,
        title=column_form.cleaned_data["title"],
    )
    messages.success(request, "Column created")
    return redirect("kanban:main_board")


@login_required
@require_token("delete_column")
def delete_column(request):
    """Delete a column from the board."""
    column_id = request.POST.get("column_id")

    if not column_id:
        messages.error(request, "An unexpected error occurred")
        return redirect("kanban:main_board")

    ColumnService.delete_column(
        user=request.user,
        column_id=column_id,
    )
    messages.success(request, "Column deleted")
    return redirect("kanban:main_board")


@login_required
@require_token("add_task")
def add_task(request):
    """Add a new task to a column."""
    task_form = TaskForm(request.POST)

    if not task_form.is_valid():
        messages.error(request, "Please enter a valid task description")
        return redirect("kanban:main_board")

    column_id = request.POST.get("column_id")
    TaskService.create_task(
        user=request.user,
        column_id=column_id,
        text=task_form.cleaned_data["text"],
    )
    messages.success(request, "Task added")
    return redirect("kanban:main_board")


@login_required
@require_token("delete_task")
def delete_task(request):
    """Delete a board and ensure an active board exists afterwards."""
    task_id = request.POST.get("task_id")

    if not task_id:
        messages.error(request, "Something went wrong")
        return redirect("kanban:main_board")

    TaskService.delete_task(
        user=request.user,
        task_id=task_id,
    )
    messages.success(request, "Task deleted")
    return redirect("kanban:main_board")


def register_view(request):
    """Process account creation and redirect to login."""
    if request.method == "POST":
        user_register_form = CustomUserCreationForm(request.POST)

        if not user_register_form.is_valid():
            messages.error(request, "There are errors in the form")
            return render(request, "kanban/register.html", {"form": user_register_form})

        username = user_register_form.cleaned_data["username"]
        email = user_register_form.cleaned_data["email"]
        password = user_register_form.cleaned_data["password1"]

        user = UserService.create_user(
            username=username,
            email=email,
            password=password,
        )

        send_activation_email.delay(user.id)

        messages.success(
            request, "Account created. Please check your email to activate it."
        )
        return redirect("kanban:login")

    else:
        user_register_form = CustomUserCreationForm()
    return render(request, "kanban/register.html", {"form": user_register_form})


def activate_account(
    request,
    user_id,
    token,
):
    try:
        UserService.activate_user_by_token(
            user_id,
            token,
        )
        messages.success(request, "Account activated.")
    except ValueError:
        messages.error(request, "Invalid activation link.")
    return redirect("kanban:login")


def login_view(request):
    """Authenticate the user and redirect to the board."""
    if request.method == "POST":
        login_form = CustomLoginForm(request.POST)

        if not login_form.is_valid():
            messages.error(request, "There are errors in the form")
            return render(request, "kanban/login.html", {"form": login_form})

        email_or_username = login_form.cleaned_data["email_or_username"]
        password = login_form.cleaned_data["password"]
        user = UserService.login_user(
            request,
            username=email_or_username,
            password=password,
        )

        if user is not None:
            login(request, user)
            messages.success(request, "Logged in successfully")
            return redirect("kanban:main_board")
        else:
            login_form.add_error(None, "Incorrect username or password")
    else:
        login_form = CustomLoginForm()
    return render(request, "kanban/login.html", {"form": login_form})


@login_required
@require_POST
def logout_view(request):
    """Log out the current user."""
    messages.info(request, "You have been logged out")
    logout(request)
    return redirect("kanban:login")
