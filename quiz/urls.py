# pyrefly: ignore [missing-import]
from django.urls import path
from . import views

app_name = 'quiz'
urlpatterns = [
    path('upload/', views.upload_pdf, name='upload'),
    path('register/', views.register_user, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
]
