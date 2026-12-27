import re
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Permission, User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import notifications
from .models import Invitation, InvitationRequest, PasswordChangeRequired
from .views import MAX_WAITING_REQUESTS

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


class PasswordTests(TestCase):
    NEW = "Nove-Heslo-Na-Kole-7"

    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser("sef", password="Sef-Ma-Heslo-9")
        cls.tom = User.objects.create_user("tom", password="Stare-Heslo-Toma-3")

    def login(self, username, password):
        self.client.logout()
        return self.client.post(reverse("login"), {"username": username, "password": password})

    def set_by_admin(self, user, password):
        self.client.force_login(self.boss)
        url = reverse("admin:auth_user_password_change", args=[user.pk])
        return self.client.post(url, {"password1": password, "password2": password, "usable_password": "true"})

    def reset_link(self, user):
        self.client.force_login(self.boss)
        page = self.client.get(reverse("admin:auth_user_change", args=[user.pk])).content.decode()
        return re.search(r"http://testserver(/auth/password/reset/[^\s<]+)", page)[1]

    def test_password_from_admin_must_be_changed(self):
        self.assertEqual(self.set_by_admin(self.tom, "Docasne-Heslo-5").status_code, 302)
        self.login("tom", "Docasne-Heslo-5")
        for url in (reverse("home"), reverse("loans"), reverse("bike-add")):
            self.assertRedirects(self.client.get(url), reverse("password-change"))
        self.assertContains(self.client.get(reverse("password-change")), "nastavil správce")

        data = {"old_password": "Docasne-Heslo-5", "new_password1": "Docasne-Heslo-5", "new_password2": "Docasne-Heslo-5"}
        self.assertContains(self.client.post(reverse("password-change"), data), "musí být jiné")
        data.update(new_password1=self.NEW, new_password2=self.NEW)
        self.assertRedirects(self.client.post(reverse("password-change"), data), reverse("home"))
        self.assertEqual(self.client.get(reverse("loans")).status_code, 200)
        self.assertTrue(self.client.login(username="tom", password=self.NEW))

    def test_forced_user_can_log_out(self):
        PasswordChangeRequired.objects.create(user=self.tom)
        self.client.force_login(self.tom)
        self.client.get(reverse("logout"))
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_new_user_from_admin_must_change_password(self):
        self.client.force_login(self.boss)
        self.client.post(reverse("admin:auth_user_add"), {
            "username": "novy", "password1": self.NEW, "password2": self.NEW, "usable_password": "true",
        })
        self.assertTrue(PasswordChangeRequired.objects.filter(user__username="novy").exists())

    def test_own_password_and_mistake_do_not_force_change(self):
        self.set_by_admin(self.boss, self.NEW)
        self.client.force_login(self.boss)
        self.client.post(reverse("admin:auth_user_password_change", args=[self.tom.pk]), {
            "password1": self.NEW, "password2": "jine", "usable_password": "true",
        })
        self.assertFalse(PasswordChangeRequired.objects.exists())

    def test_reset_link_works_once(self):
        PasswordChangeRequired.objects.create(user=self.tom)
        link = self.reset_link(self.tom)
        self.client.logout()
        page = self.client.get(link, follow=True)
        self.assertContains(page, "tom")
        form_url = page.redirect_chain[-1][0]
        response = self.client.post(form_url, {"new_password1": self.NEW, "new_password2": self.NEW})
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(self.client.get(reverse("loans")).status_code, 200)
        self.client.logout()
        self.assertContains(self.client.get(link, follow=True), "odkaz neplatí")
        self.assertTrue(self.client.login(username="tom", password=self.NEW))

    def test_reset_link_expires(self):
        link = self.reset_link(self.tom)
        self.client.logout()
        with self.settings(PASSWORD_RESET_TIMEOUT=-1):
            self.assertContains(self.client.get(link, follow=True), "odkaz neplatí")

    def test_reset_link_only_for_superuser(self):
        clerk = User.objects.create_user("clerk", password="x", is_staff=True)
        clerk.user_permissions.set(Permission.objects.filter(content_type__model="user"))
        self.client.force_login(clerk)
        page = self.client.get(reverse("admin:auth_user_change", args=[self.tom.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, "/auth/password/reset/")

    def test_forgotten_page(self):
        self.assertContains(self.client.get(reverse("login")), reverse("password-forgotten"))
        self.assertContains(self.client.get(reverse("password-forgotten")), "https://wa.me/?text=Ahoj%2C")


class InvitationRequestTests(TestCase):
    DATA = {"name": "Karel & syn", "contact": "+420 777 123 456", "message": "Znám Toma"}

    def setUp(self):
        self.boss = User.objects.create_superuser("sef", password="x")
        self.url = reverse("invitation-request")

    def ask(self, **changes):
        return self.client.post(self.url, {**self.DATA, **changes})

    def act(self, item, action):
        return self.client.post(reverse("invitation-request-action", args=[item.pk, action]))

    def test_whole_story(self):
        self.assertRedirects(self.ask(), reverse("invitation-request-sent"))
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(reverse("home")).context["invitation_requests_count"], 1)
        self.assertContains(self.client.get(reverse("invitation-requests")), "Znám Toma")
        self.act(InvitationRequest.objects.get(), "invite")

        invitation = Invitation.objects.get()
        self.assertEqual(invitation.note, "Karel & syn")
        page = self.client.get(reverse("invitation-requests"))
        self.assertContains(page, "https://wa.me/420777123456?text=Ahoj%2C")
        self.assertContains(page, invitation.token)
        self.assertEqual(page.context["invitation_requests_count"], 0)

        self.client.logout()
        self.client.post(invitation.get_absolute_url(), FORM)
        self.assertTrue(User.objects.filter(username="novacek").exists())
        self.assertFalse(InvitationRequest.objects.exists())
        self.assertTrue(Invitation.objects.get().used_at)

    def test_contact(self):
        for bad in ("Karel", "123", "a@b", "javascript:alert(1)", "777 123 456 volej večer"):
            with self.subTest(bad):
                self.assertEqual(self.ask(contact=bad).status_code, 200)
        self.assertFalse(InvitationRequest.objects.exists())
        for contact, number in (("777123456", "420777123456"), ("00421 905 123 456", "421905123456")):
            self.assertEqual(InvitationRequest(contact=contact).whatsapp_number, number)

    def test_email_request(self):
        self.ask(contact="karel@example.com")
        self.client.force_login(self.boss)
        self.act(InvitationRequest.objects.get(), "invite")
        self.assertContains(self.client.get(reverse("invitation-requests")), "mailto:karel@example.com?subject=Pozv")

    def test_robots_duplicates_and_flood(self):
        self.assertRedirects(self.ask(extra_info="http://spam"), reverse("invitation-request-sent"))
        self.assertFalse(InvitationRequest.objects.exists())
        self.ask()
        self.assertRedirects(self.ask(), reverse("invitation-request-sent"))
        self.assertEqual(InvitationRequest.objects.count(), 1)
        for number in range(MAX_WAITING_REQUESTS):
            InvitationRequest.objects.create(name="x", contact=str(number))
        self.assertContains(self.ask(contact="novy@example.com"), "moc žádostí")

    def test_reject_and_cancel(self):
        self.ask()
        self.client.force_login(self.boss)
        self.act(InvitationRequest.objects.get(), "delete")
        self.assertFalse(InvitationRequest.objects.exists())

        item = InvitationRequest.objects.create(name="x", contact="777123456", invitation=Invitation.objects.create(note="x"))
        self.act(item, "delete")
        self.assertFalse(InvitationRequest.objects.exists() or Invitation.objects.exists())

    def test_only_superuser(self):
        self.ask()
        item = InvitationRequest.objects.get()
        self.assertEqual(self.client.get(reverse("invitation-requests")).status_code, 302)
        self.client.force_login(User.objects.create_user("tom", password="x"))
        self.assertEqual(self.client.get(reverse("invitation-requests")).status_code, 403)
        self.assertEqual(self.act(item, "invite").status_code, 403)
        self.assertNotContains(self.client.get(reverse("home")), reverse("invitation-requests"))
        self.assertFalse(Invitation.objects.exists())


@override_settings(NTFY_URL="https://ntfy.example.com/blesak", NTFY_TOKEN="tk_tajny")
class NotificationTests(TestCase):
    DATA = {"name": "Karel", "contact": "777 123 456", "message": "Znám Toma"}

    def ask(self, **changes):
        return self.client.post(reverse("invitation-request"), {**self.DATA, **changes})

    def test_request_sends_message_without_personal_data(self):
        with patch.object(notifications, "urlopen") as web:
            self.ask()
            self.ask()
            self.ask(extra_info="robot", contact="777 999 999")
        self.assertEqual(web.call_count, 1)
        sent = web.call_args.args[0]
        self.assertEqual(sent.full_url, "https://ntfy.example.com/blesak")
        self.assertEqual(sent.data.decode(), "Crnčí blešák: nová žádost o pozvánku")
        self.assertEqual(sent.get_header("Authorization"), "Bearer tk_tajny")
        self.assertEqual(sent.get_header("Click"), "http://testserver" + reverse("invitation-requests"))

    def test_outage_does_not_stop_request(self):
        with patch.object(notifications, "urlopen", side_effect=OSError("tk_tajny")):
            with self.assertLogs(notifications.logger) as logs:
                self.assertRedirects(self.ask(), reverse("invitation-request-sent"))
        self.assertTrue(InvitationRequest.objects.exists())
        self.assertNotIn("tk_tajny", "".join(logs.output))

    def test_without_setting_nothing_is_sent(self):
        with self.settings(NTFY_URL=""), patch.object(notifications, "urlopen") as web:
            self.ask()
            with self.assertRaises(CommandError):
                call_command("test_ntfy")
        web.assert_not_called()
