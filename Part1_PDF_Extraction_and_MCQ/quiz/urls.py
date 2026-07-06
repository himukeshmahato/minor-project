from django.urls import path
from . import views

app_name = 'quiz'
urlpatterns = [
    path('upload/', views.upload_pdf, name='upload'),
    path('questions/<int:pdf_id>/', views.list_questions, name='questions'),
    path('register/', views.register_user, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
]
