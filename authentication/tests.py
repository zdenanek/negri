from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Invitation

FORM = {"username": "novacek", "password1": "Kolo-Do-Kopce-29", "password2": "Kolo-Do-Kopce-29"}


class InvitationTests(TestCase):
    def test_register_works_once(self):
        url = Invitation.objects.create(note="Tom").get_absolute_url()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertRedirects(self.client.post(url, FORM), reverse("home"))
        self.assertEqual(Invitation.objects.get().used_by.username, "novacek")
        self.client.logout()
        self.assertEqual(self.client.post(url, {**FORM, "username": "druhy"}).status_code, 404)
        self.assertFalse(User.objects.filter(username="druhy").exists())

    def test_bad_form_keeps_invitation(self):
        invitation = Invitation.objects.create(note="Tom")
        self.client.post(invitation.get_absolute_url(), {**FORM, "password2": "jine"})
        invitation.refresh_from_db()
        self.assertTrue(invitation.is_valid)

    def test_expired_unknown_and_missing_token(self):
        old = Invitation.objects.create(note="x", expires_at=timezone.now() - timedelta(days=1))
        for url in (old.get_absolute_url(), "/auth/register/nesmysl/", "/auth/register/"):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_admin_shows_link(self):
        self.client.force_login(User.objects.create_superuser("sef", password="x"))
        invitation = Invitation.objects.create(note="Tom")
        response = self.client.get(reverse("admin:authentication_invitation_changelist"))
        self.assertContains(response, "http://testserver" + invitation.get_absolute_url())
        self.client.get(reverse("admin:authentication_invitation_add"))

    def test_login_ignores_foreign_next(self):
        User.objects.create_user("tom", password="x")
        data = {"username": "tom", "password": "x"}
        self.assertRedirects(self.client.post("/auth/login/?next=https://evil.example/", data), "/")
        self.assertRedirects(self.client.post("/auth/login/?next=/rental/bike/add/", data), "/rental/bike/add/")

    def test_registration_form_is_czech(self):
        response = self.client.get(Invitation.objects.create(note="Tom").get_absolute_url())
        self.assertContains(response, "Uživatelské jméno")
        self.assertContains(response, "Potvrzení hesla")
        self.assertNotContains(response, "Username")
        self.assertNotContains(response, "Password")
