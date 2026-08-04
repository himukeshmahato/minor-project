"""
Django form definitions for PDF uploads and user registration.
"""
# pyrefly: ignore [missing-import]
from django import forms
# pyrefly: ignore [missing-import]
from django.contrib.auth.models import User
# pyrefly: ignore [missing-import]
from django.contrib.auth.forms import UserCreationForm
# pyrefly: ignore [missing-import]
from .models import PDFDocument

# ─────────────────────────────────────────────────────────────────────────────
# 1. PDF UPLOAD FORM
# Handles form validation and styling for PDF document uploads
# ─────────────────────────────────────────────────────────────────────────────

class PDFDocumentForm(forms.ModelForm):
    class Meta:
        model = PDFDocument
        fields = ['subject', 'title', 'file']
        widgets = {
            'subject': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Enter Subject (e.g. Science)'}),
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Enter Chapter (e.g. Gravity)'}),
            'file': forms.FileInput(attrs={'class': 'form-input'}),
        }


# ─────────────────────────────────────────────────────────────────────────────
# 2. USER REGISTRATION FORM
# Extends UserCreationForm with styled input attributes for email & username
# ─────────────────────────────────────────────────────────────────────────────

class UserRegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'email']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-input'})
