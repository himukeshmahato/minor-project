"""
Database models for tracking user gameplay sessions and feedback.
"""
# pyrefly: ignore [missing-import]
from django.db import models
# pyrefly: ignore [missing-import]
from django.contrib.auth.models import User
from quiz.models import PDFDocument

class GameAttempt(models.Model):
    """
    Stores metrics and logs for a single gameplay training session.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    pdf = models.ForeignKey(PDFDocument, on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    total_questions = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    wrong_answers = models.IntegerField(default=0)
    score = models.IntegerField(default=0)
    accuracy = models.FloatField(default=0.0)
    level_reached = models.IntegerField(default=1)
    attempt_log = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"Attempt by {self.user} on {self.pdf.title}"

class LearnerFeedback(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    chapter = models.ForeignKey(PDFDocument, on_delete=models.CASCADE, null=True, blank=True)
    quality = models.CharField(max_length=50)
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback by {self.user} on {self.chapter}"
