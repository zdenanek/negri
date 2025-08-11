from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from decouple import config

@receiver(post_migrate)
def create_default_user(sender, **kwargs):
    User = get_user_model()
    if not User.objects.filter(username='club').exists():
        User.objects.create(
            username='club',
            password=make_password(config('DEFAULT_PASSWORD')),
            is_staff=True
        )
