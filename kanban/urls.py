from django.urls import path

from . import views

app_name = "kanban"

urlpatterns = [
    path("", views.get_main_board_page, name="main_board"),
    path("board/<int:board_id>/", views.get_main_board_page, name="board"),
    path("create_board/", views.create_and_activate_board, name="create_board"),
    path("switch_board/<int:board_id>/", views.switch_board, name="switch_board"),
    path("delete_board/", views.delete_board, name="delete_board"),
    path("add_column/", views.add_column, name="add_column"),
    path("add_task/", views.add_task, name="add_task"),
    path("delete_task/", views.delete_task, name="delete_task"),
    path("delete_column/", views.delete_column, name="delete_column"),
    path("profile/", views.profile_view, name="profile_view"),
    path("profile_edit/", views.profile_edit, name="profile_edit"),
    path("profile_security/", views.profile_security, name="profile_security"),
    path("register/", views.register_view, name="register"),
    path("activation-pending/", views.activation_pending, name="activation_pending"),
    path("resend-activation/", views.resend_activation_email, name="resend_activation"),
    path(
        "activate/<int:user_id>/<str:token>/",
        views.activate_account,
        name="activate_account",
    ),
    path(
        "confirm-email/<int:user_id>/<str:token>/",
        views.confirm_email_change,
        name="confirm_email_change",
    ),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
]
