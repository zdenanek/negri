from django.urls import path

from . import views

urlpatterns = [
    path('register/<str:token>/', views.register_view, name='register'),
    path('invitation/', views.invitation_request, name='invitation-request'),
    path('invitation/sent/', views.invitation_request_sent, name='invitation-request-sent'),
    path('invitation/requests/', views.invitation_requests, name='invitation-requests'),
    path('invitation/requests/<int:pk>/<str:action>/', views.invitation_request_action, name='invitation-request-action'),
    path('login/', views.login_view, name='login'),
    path('password/forgotten/', views.password_forgotten, name='password-forgotten'),
    path('password/change/', views.OwnPasswordChangeView.as_view(), name='password-change'),
    path('password/reset/<uidb64>/<token>/', views.PasswordResetLinkView.as_view(), name='password-reset'),
    path('logout', views.logout_view, name='logout'),
]
