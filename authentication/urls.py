from django.urls import path

from . import views

urlpatterns = [
    path('register/<str:token>/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('password/forgotten/', views.password_forgotten, name='password-forgotten'),
    path('password/change/', views.OwnPasswordChangeView.as_view(), name='password-change'),
    path('password/reset/<uidb64>/<token>/', views.PasswordResetLinkView.as_view(), name='password-reset'),
    path('logout', views.logout_view, name='logout'),
]
