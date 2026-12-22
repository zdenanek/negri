from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Bike, Equipment, Part


class RentalAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("majitel_x", password="x")
        cls.other = User.objects.create_user("kamarad_y", password="x")
        cls.bike = Bike.objects.create(brand="Giant", model="Fathom", owner=cls.owner, temporary_owner=cls.other)
        cls.part = Part.objects.create(name="Sedlo", material="alu", owner=cls.owner)
        cls.equipment = Equipment.objects.create(name="Stojan", owner=cls.owner)

    def test_owner_visible_only_after_login(self):
        for name in ("bike-list", "part-list", "equipment-list", "borrowed-items-list"):
            with self.subTest(name):
                self.client.logout()
                self.assertNotContains(self.client.get(reverse(name)), "majitel_x")
                self.client.force_login(self.other)
                self.assertContains(self.client.get(reverse(name)), "majitel_x")

    def test_borrower_hidden_and_bike_named(self):
        response = self.client.get(reverse("borrowed-items-list"))
        self.assertContains(response, "Giant Fathom")
        self.assertNotContains(response, "kamarad_y")

    def test_only_owner_can_edit_and_delete(self):
        for kind in ("bike", "part", "equipment"):
            for action in ("update", "delete"):
                url = reverse(f"{kind}-{action}", args=[getattr(self, kind).pk])
                with self.subTest(url):
                    self.client.logout()
                    self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
                    self.client.force_login(self.other)
                    self.assertEqual(self.client.post(url).status_code, 403)
                    self.client.force_login(self.owner)
                    self.assertEqual(self.client.get(url).status_code, 200)
