"""
URL routing configuration for PDF upload, authentication, and chapter management.
"""
# pyrefly: ignore [missing-import]
from django.urls import path
from . import views

app_name = 'quiz'

# ─────────────────────────────────────────────────────────────────────────────
# 1. CORE VIEWS & AUTHENTICATION ROUTES
# ─────────────────────────────────────────────────────────────────────────────
urlpatterns = [
    path('upload/', views.upload_pdf, name='upload'),
    path('register/', views.register_user, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),

# ─────────────────────────────────────────────────────────────────────────────
# 2. SUBJECT & CHAPTER MANAGEMENT REST APIs
# ─────────────────────────────────────────────────────────────────────────────
    path('api/edit-subject/', views.api_edit_subject, name='api_edit_subject'),
    path('api/delete-subject/', views.api_delete_subject, name='api_delete_subject'),
    path('api/edit-chapter/', views.api_edit_chapter, name='api_edit_chapter'),
    path('api/delete-chapter/', views.api_delete_chapter, name='api_delete_chapter'),
]
