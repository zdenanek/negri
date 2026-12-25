import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

INVITATION_DAYS = 30


def new_token():
    return secrets.token_urlsafe(24)


def default_expiry():
    return timezone.now() + timedelta(days=INVITATION_DAYS)


class Invitation(models.Model):
    """Jednorázová pozvánka k registraci."""

    note = models.CharField("pro koho", max_length=100)
    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    expires_at = models.DateTimeField("platí do", default=default_expiry)
    used_by = models.OneToOneField(
        settings.AUTH_USER_MODEL, verbose_name="použil", related_name="invitation",
        null=True, blank=True, editable=False, on_delete=models.SET_NULL,
    )
    used_at = models.DateTimeField("použito", null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "pozvánka"
        verbose_name_plural = "pozvánky"

    def __str__(self):
        return f"Pozvánka pro: {self.note}"

    @property
    def is_valid(self):
        return self.used_at is None and self.expires_at > timezone.now()

    def get_absolute_url(self):
        return reverse("register", args=[self.token])


class PasswordChangeRequired(models.Model):
    """Uživatel má heslo od správce a musí si nastavit vlastní."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, verbose_name="uživatel", related_name="password_change_required",
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)

    class Meta:
        verbose_name = "vynucená změna hesla"
        verbose_name_plural = "vynucené změny hesla"

    def __str__(self):
        return str(self.user)
