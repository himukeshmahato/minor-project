# pyrefly: ignore [missing-import]
from django.urls import path
from . import auth_views, views

app_name = 'quiz'
urlpatterns = [
    path('upload/', views.upload_pdf, name='upload'),
    path('register/', views.register_user, name='register'),
    path('login/', auth_views.login_page, name='login'),
    path('login/password/', auth_views.password_login, name='password_login'),
    path('login/google/', auth_views.google_login, name='google_login'),
    path('login/otp/send/', auth_views.send_otp, name='send_otp'),
    path('login/otp/verify/', auth_views.verify_otp, name='verify_otp'),
    path('logout/', views.logout_user, name='logout'),
    path('game/play/<int:pdf_id>/', views.play_game, name='play'),
    path('game/api/questions/<int:pdf_id>/', views.get_questions, name='get_questions'),
]
