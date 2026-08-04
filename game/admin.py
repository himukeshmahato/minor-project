"""
Django Admin Configuration (`game/admin.py`)

Provides rich, production-grade ModelAdmin interfaces for LearnerFeedback
and GameAttempt metrics with formatted status badges, filters, and search capabilities.
"""
# pyrefly: ignore [missing-import]
from django.contrib import admin
# pyrefly: ignore [missing-import]
from django.utils.html import format_html
from .models import GameAttempt, LearnerFeedback


@admin.register(LearnerFeedback)
class LearnerFeedbackAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'get_username',
        'get_chapter_title',
        'get_subject',
        'quality_badge',
        'comments_summary',
        'created_at',
    )
    list_filter = ('quality', 'created_at', 'chapter__subject')
    search_fields = (
        'user__username',
        'user__email',
        'chapter__title',
        'chapter__subject',
        'comments',
    )
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    list_per_page = 25

    @admin.display(description='User', ordering='user__username')
    def get_username(self, obj):
        return obj.user.username if obj.user else 'Guest / Anonymous'

    @admin.display(description='Chapter / PDF', ordering='chapter__title')
    def get_chapter_title(self, obj):
        return obj.chapter.title if obj.chapter else 'General Feedback'

    @admin.display(description='Subject', ordering='chapter__subject')
    def get_subject(self, obj):
        return obj.chapter.subject if obj.chapter else '-'

    @admin.display(description='Feedback Quality', ordering='quality')
    def quality_badge(self, obj):
        q = (obj.quality or '').lower()
        if 'excellent' in q or 'great' in q or 'good' in q:
            color = '#10b981' # emerald green
            bg = '#d1fae5'
        elif 'improvement' in q or 'fair' in q or 'average' in q:
            color = '#f59e0b' # amber
            bg = '#fef3c7'
        else:
            color = '#ef4444' # rose red
            bg = '#fee2e2'

        return format_html(
            '<span style="background-color:{}; color:{}; padding: 4px 10px; border-radius: 12px; font-weight: 700; font-size: 0.8rem; display: inline-block;">{}</span>',
            bg, color, obj.quality or 'Good'
        )

    @admin.display(description='Comments Summary')
    def comments_summary(self, obj):
        if not obj.comments:
            return format_html('<span style="color: #9ca3af; font-style: italic;">{}</span>', 'No detailed comments')
        return obj.comments[:75] + ('…' if len(obj.comments) > 75 else '')


@admin.register(GameAttempt)
class GameAttemptAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'get_username',
        'get_pdf_title',
        'score',
        'accuracy_badge',
        'correct_answers',
        'wrong_answers',
        'level_reached',
        'started_at',
    )
    list_filter = ('level_reached', 'started_at', 'pdf__subject')
    search_fields = ('user__username', 'pdf__title', 'pdf__subject')
    date_hierarchy = 'started_at'
    ordering = ('-started_at',)
    readonly_fields = ('started_at', 'completed_at', 'attempt_log')
    list_per_page = 25

    @admin.display(description='User', ordering='user__username')
    def get_username(self, obj):
        return obj.user.username if obj.user else 'Guest'

    @admin.display(description='PDF / Chapter', ordering='pdf__title')
    def get_pdf_title(self, obj):
        return obj.pdf.title if obj.pdf else '-'

    @admin.display(description='Accuracy', ordering='accuracy')
    def accuracy_badge(self, obj):
        acc = round(obj.accuracy or 0.0, 1)
        if acc >= 80:
            color = '#10b981'
            bg = '#d1fae5'
        elif acc >= 50:
            color = '#f59e0b'
            bg = '#fef3c7'
        else:
            color = '#ef4444'
            bg = '#fee2e2'

        return format_html(
            '<span style="background-color:{}; color:{}; padding: 4px 8px; border-radius: 10px; font-weight: 700; font-size: 0.8rem;">{}%</span>',
            bg, color, acc
        )
