from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from .decorators import require_token
from .forms import (
    ColumnForm,
    CustomLoginForm,
    CustomPasswordChangeForm,
    CustomUserCreationForm,
    ProfileEditForm,
    TaskForm,
    UserEditForm,
)
from .services import (
    BoardService,
    ColumnService,
    ProfileService,
    TaskService,
    UserService,
)
from .tasks import send_activation_email, send_email_change_activation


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

    columns = board.columns.prefetch_related("tasks").all()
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

    if BoardService.has_reached_board_limit(request.user):
        messages.error(request, "Board limit reached")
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
    """Delete a board and ensure an active board exists afterwards"""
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

    if ColumnService.has_reached_column_limit(board_id):
        messages.error(request, "Column limit reached")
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

    if TaskService.has_reached_task_limit(column_id):
        messages.error(request, "Task limit reached")
        return redirect("kanban:main_board")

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
    """Validate the form token and safely delete the specified task from its column."""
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

        request.session["pending_activation_user_id"] = user.id

        return redirect("kanban:activation_pending")

    else:
        user_register_form = CustomUserCreationForm()
    return render(request, "kanban/register.html", {"form": user_register_form})


def activation_pending(request):
    """
    Render a landing page indicating that account activation is required,
    displaying details of the user stored in the session.
    """

    user_id = request.session.get("pending_activation_user_id")

    if not user_id:
        return redirect("kanban:login")

    user = UserService.get_user_by_id(user_id)

    return render(request, "kanban/activation_pending.html", {"user": user})


@require_POST
def resend_activation_email(request):
    """
    Retrieve the pending user from the session and queue a background Celery task
    to send a new account activation email.
    """

    user_id = request.session.get("pending_activation_user_id")

    if not user_id:
        return redirect("kanban:login")

    send_activation_email.delay(user_id)

    messages.success(request, "Activation email sent again.")

    return redirect("kanban:activation_pending")


def activate_account(request, user_id, token):
    """
    Validate the token for the given user ID to activate their account,
    clean up the pending activation session data, and handle invalid links.
    """

    try:
        UserService.activate_user_by_token(user_id, token)
        request.session.pop(
            "pending_activation_user_id",
            None,
        )
        messages.success(request, "Account activated.")
    except ValueError:
        messages.error(request, "Invalid activation link.")
    return redirect("kanban:login")


@ratelimit(key="ip", rate="5/m", block=True)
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


@login_required
def profile_view(request):
    """Display the user's personal profile information along with board and task statistics."""

    boards_count, tasks_count = ProfileService.get_profile_stats(user=request.user)

    context = {
        "boards_count": boards_count,
        "tasks_count": tasks_count,
    }
    return render(request, "kanban/profile/profile_view.html", context)


@login_required
def profile_edit(request):
    """
    Render the profile editing page and process updates for user credentials
    and profile details, delegating email verification logic to a helper function.
    """

    if request.method == "POST":
        user_form = UserEditForm(request.POST, instance=request.user)
        profile_form = ProfileEditForm(
            request.POST, request.FILES, instance=request.user.profile
        )

        if user_form.is_valid() and profile_form.is_valid():
            ProfileService.update_user(
                request.user,
                username=user_form.cleaned_data["username"],
            )
            ProfileService.update_profile(
                profile=request.user.profile,
                bio=profile_form.cleaned_data["bio"],
                avatar=profile_form.cleaned_data.get("avatar"),
            )

            if "email" in user_form.changed_data:
                return _handle_email_change(request, user_form)

            messages.success(request, "Profile updated successfully.")
            return redirect("kanban:profile_view")
    else:
        user_form = UserEditForm(instance=request.user)
        profile_form = ProfileEditForm(instance=request.user.profile)

    context = {
        "user_form": user_form,
        "profile_form": profile_form,
    }

    return render(request, "kanban/profile/profile_edit.html", context)


def _handle_email_change(request, user_form):
    """
    Process the email change request by validating availability,
    saving the pending state, and queueing a Celery task.
    """

    new_email = user_form.cleaned_data["email"].lower().strip()

    if UserService.is_email_taken(new_email):
        user_form.add_error("email", "This email is already taken.")
        messages.error(request, "This email is already taken by another user.")
        return render(
            request,
            "kanban/profile/profile_edit.html",
            {
                "user_form": user_form,
                "profile_form": ProfileEditForm(instance=request.user.profile),
            },
        )

    ProfileService.save_pending_email(request.user.profile, new_email)

    send_email_change_activation.delay(request.user.id, new_email)
    messages.info(
        request,
        f"A confirmation link has been sent to your new email address: {new_email}. ",
    )

    return redirect("kanban:profile_view")


def confirm_email_change(request, user_id, token):
    """Validate token, apply email update via Service, and manage web redirection responses."""
    user = UserService.get_user_by_id(user_id)

    success = ProfileService.process_email_confirmation(user, token)

    if success:
        messages.success(request, "Your email address has been successfully updated.")
    else:
        messages.error(request, "The activation link is invalid or has expired.")

    return redirect("kanban:profile_view")


@login_required
def profile_security(request):
    """Provide password management"""

    if request.method == "POST":
        form = CustomPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            new_password = form.cleaned_data["new_password1"]

            ProfileService.change_password(
                user=request.user,
                new_password=new_password,
            )

            update_session_auth_hash(request, request.user)
            messages.success(request, "Password changed successfully.")
            return redirect("kanban:profile_view")
    else:
        form = CustomPasswordChangeForm(user=request.user)

    return render(request, "kanban/profile/profile_security.html", {"form": form})
