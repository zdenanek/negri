from django.urls import path
from .views import contact_view, terms_view, privacy_view

urlpatterns = [
    path('contact/', contact_view, name='contact'),
    path('terms/', terms_view, name='terms'),
    path('privacy/', privacy_view, name='privacy'),
]
