# pyrefly: ignore [missing-import]
from django.urls import path
from . import views

app_name = 'quiz'
urlpatterns = [
    path('upload/', views.upload_pdf, name='upload'),
    path('register/', views.register_user, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('game/play/<int:pdf_id>/', views.play_game, name='play'),
    path('game/api/questions/<int:pdf_id>/', views.get_questions, name='get_questions'),
]
