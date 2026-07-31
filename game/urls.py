# pyrefly: ignore [missing-import]
from django.urls import path
from . import views

app_name = 'game'
urlpatterns = [
    path('play/<int:pdf_id>/', views.play_game, name='play'),
    path('api/questions/<int:pdf_id>/', views.get_questions, name='get_questions'),
    path('api/submit_score/', views.submit_score, name='submit_score'),
    path('api/feedback/', views.submit_feedback, name='submit_feedback'),
    path('result/<int:attempt_id>/', views.show_result, name='result'),
    path('dashboard/', views.dashboard, name='dashboard'),
]
