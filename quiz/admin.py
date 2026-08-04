"""
Django Admin Configuration (`quiz/admin.py`)

Provides ModelAdmin interfaces for PDFDocument, Question, and TextChunk management.
"""
# pyrefly: ignore [missing-import]
from django.contrib import admin
# pyrefly: ignore [missing-import]
from django.utils.html import format_html
from .models import PDFDocument, TextChunk, Question


@admin.register(PDFDocument)
class PDFDocumentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'subject',
        'get_username',
        'question_count',
        'uploaded_at',
    )
    list_filter = ('subject', 'uploaded_at')
    search_fields = ('title', 'subject', 'user__username')
    date_hierarchy = 'uploaded_at'
    ordering = ('-uploaded_at',)

    @admin.display(description='Uploaded By', ordering='user__username')
    def get_username(self, obj):
        return obj.user.username if obj.user else 'Guest / Anonymous'

    @admin.display(description='Total Questions')
    def question_count(self, obj):
        return obj.questions.count()


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'get_pdf_title',
        'get_subject',
        'question_summary',
        'correct_answer_badge',
        'difficulty_badge',
        'topic',
    )
    list_filter = ('difficulty', 'correct_answer', 'pdf__subject')
    search_fields = (
        'question_text',
        'option_a',
        'option_b',
        'option_c',
        'option_d',
        'explanation',
        'pdf__title',
    )
    ordering = ('-created_at',)
    list_per_page = 30

    @admin.display(description='PDF Chapter', ordering='pdf__title')
    def get_pdf_title(self, obj):
        return obj.pdf.title if obj.pdf else '-'

    @admin.display(description='Subject', ordering='pdf__subject')
    def get_subject(self, obj):
        return obj.pdf.subject if obj.pdf else '-'

    @admin.display(description='Question Summary')
    def question_summary(self, obj):
        q = obj.question_text or ''
        return q[:70] + ('…' if len(q) > 70 else '')

    @admin.display(description='Correct Answer', ordering='correct_answer')
    def correct_answer_badge(self, obj):
        return format_html(
            '<span style="background-color:#d1fae5; color:#065f46; padding: 3px 9px; border-radius: 8px; font-weight: 800;">Option {}</span>',
            obj.correct_answer
        )

    @admin.display(description='Difficulty', ordering='difficulty')
    def difficulty_badge(self, obj):
        d = (obj.difficulty or 'Medium').capitalize()
        if d == 'Easy':
            color = '#10b981'
            bg = '#d1fae5'
        elif d == 'Hard':
            color = '#ef4444'
            bg = '#fee2e2'
        else:
            color = '#3b82f6'
            bg = '#dbeafe'

        return format_html(
            '<span style="background-color:{}; color:{}; padding: 3px 8px; border-radius: 8px; font-weight: 700; font-size: 0.8rem;">{}</span>',
            bg, color, d
        )


@admin.register(TextChunk)
class TextChunkAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_pdf_title', 'chunk_number', 'created_at')
    list_filter = ('pdf__subject', 'created_at')
    search_fields = ('pdf__title', 'chunk_text')

    @admin.display(description='PDF Chapter', ordering='pdf__title')
    def get_pdf_title(self, obj):
        return obj.pdf.title if obj.pdf else '-'
