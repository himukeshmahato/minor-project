"""
Views Package (`game/views/__init__.py`)

Re-exports all view handlers for seamless backward-compatibility with Django URLs.
"""

from .game_play import play_game, get_questions, submit_score, show_result
from .dashboard import dashboard
from .feedback import submit_feedback

__all__ = [
    'play_game',
    'get_questions',
    'submit_score',
    'show_result',
    'dashboard',
    'submit_feedback',
]
