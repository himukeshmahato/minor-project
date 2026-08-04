"""
URL routing configuration for game execution, API endpoints, results, and dashboard.
"""
# pyrefly: ignore [missing-import]
from django.urls import path
from .game_play import play_game, get_questions, submit_score, show_result
from .dashboard import dashboard
from .feedback import submit_feedback

app_name = 'game'
urlpatterns = [
    path('play/<int:pdf_id>/', play_game, name='play'),
    path('api/questions/<int:pdf_id>/', get_questions, name='get_questions'),
    path('api/submit_score/', submit_score, name='submit_score'),
    path('api/feedback/', submit_feedback, name='submit_feedback'),
    path('result/<int:attempt_id>/', show_result, name='result'),
    path('dashboard/', dashboard, name='dashboard'),
]
