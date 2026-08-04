"""
Data models for uploaded PDF documents, text chunks, and generated MCQs.
"""
# pyrefly: ignore [missing-import]
from django.db import models
# pyrefly: ignore [missing-import]
from django.contrib.auth.models import User

# ─────────────────────────────────────────────────────────────────────────────
# 1. PDF DOCUMENT MODEL
# Stores uploaded PDF files, metadata, subject categorization, and raw extracted text
# ─────────────────────────────────────────────────────────────────────────────

class PDFDocument(models.Model):
    """Represents an uploaded study PDF document categorized by subject."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    subject = models.CharField(max_length=255, default='General')
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='uploaded_pdfs/')
    extracted_text = models.TextField(blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# ─────────────────────────────────────────────────────────────────────────────
# 2. TEXT CHUNK MODEL
# Stores character-window splits of PDF text for LLM question generation
# ─────────────────────────────────────────────────────────────────────────────

class TextChunk(models.Model):
    pdf = models.ForeignKey(PDFDocument, on_delete=models.CASCADE, related_name="chunks")
    chunk_number = models.IntegerField()
    chunk_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pdf.title} - Chunk {self.chunk_number}"


# ─────────────────────────────────────────────────────────────────────────────
# 3. QUESTION MODEL
# Stores generated MCQs with distractor options, correct key, and explanation
# ─────────────────────────────────────────────────────────────────────────────

class Question(models.Model):
    pdf = models.ForeignKey(PDFDocument, on_delete=models.CASCADE, related_name="questions")
    chunk = models.ForeignKey(TextChunk, on_delete=models.SET_NULL, null=True, blank=True)
    question_text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_answer = models.CharField(max_length=1, choices=[('A','A'), ('B','B'), ('C','C'), ('D','D')])
    explanation = models.TextField(blank=True, null=True)
    topic = models.CharField(max_length=100, blank=True, null=True)
    difficulty = models.CharField(max_length=50, default="Medium")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.question_text
