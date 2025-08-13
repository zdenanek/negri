from django.urls import path
from . import views

urlpatterns = [
    path('post-list/', views.under_construction, name='forum-post-list'),
]