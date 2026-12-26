# pyrefly: ignore [missing-import]
from django.urls import path
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from . import arcade, auth_views, views

app_name = "quiz"
urlpatterns = [
    path("upload/", arcade.home, name="upload"),
    path("game/api/generate/", arcade.generate, name="generate"),
    path("game/api/score/", arcade.score, name="score"),
    path("game/api/remove/", arcade.remove, name="remove"),
    path("register/", views.register_user, name="register"),
    path("login/", auth_views.login_page, name="login"),
    path("login/password/", auth_views.password_login, name="password_login"),
    path("login/google/", auth_views.google_login, name="google_login"),
    path("login/otp/send/", auth_views.send_otp, name="send_otp"),
    path("login/otp/verify/", auth_views.verify_otp, name="verify_otp"),
    path("logout/", views.logout_user, name="logout"),
    path(
        "game/play/<int:pdf_id>/",
        never_cache(login_required(views.play_game)),
        name="play",
    ),
    path(
        "game/api/questions/<int:pdf_id>/",
        never_cache(arcade.account_required(views.get_questions)),
        name="get_questions",
    ),
]
