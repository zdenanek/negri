import tempfile
from datetime import timedelta
from io import BytesIO, StringIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Bike, Equipment, Loan, Part


def day(offset):
    return timezone.localdate() + timedelta(days=offset)


class RentalAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("majitel_x", password="x")
        cls.other = User.objects.create_user("kamarad_y", password="x")
        cls.bike = Bike.objects.create(brand="Giant", model="Fathom", owner=cls.owner)
        Loan.objects.create(item=cls.bike, borrower=cls.other, start=day(-1), end=day(1), status="approved")
        cls.part = Part.objects.create(name="Sedlo", material="alu", owner=cls.owner)
        cls.equipment = Equipment.objects.create(name="Stojan", owner=cls.owner)

    def test_owner_visible_only_after_login(self):
        for name in ("bike-list", "part-list", "equipment-list", "borrowed-items-list"):
            with self.subTest(name):
                self.client.logout()
                self.assertNotContains(self.client.get(reverse(name)), "majitel_x")
                self.client.force_login(self.other)
                self.assertContains(self.client.get(reverse(name)), "majitel_x")

    def test_note_is_saved_and_shown_only_after_login(self):
        forms = {
            "bike": {"brand": "Giant", "model": "Fathom", "type": "MTBH", "year": 2021},
            "part": {"name": "Sedlo", "material": "alu"},
            "equipment": {"name": "Stojan"},
        }
        for kind, data in forms.items():
            with self.subTest(kind):
                item = getattr(self, kind)
                self.client.force_login(self.owner)
                url = reverse(f"{kind}-update", args=[item.pk])
                self.assertContains(self.client.get(url), "Poznámka")
                response = self.client.post(url, {**data, "description": "Tajná <b>\ndruhý řádek", "available": "on"})
                self.assertEqual(response.status_code, 302)
                self.assertContains(self.client.get(reverse(f"{kind}-list")), "Tajná &lt;b&gt;<br>druhý řádek")
                self.client.force_login(self.other)
                self.assertContains(self.client.get(reverse("loan-request", args=[kind, item.pk])), "druhý řádek")
                self.client.logout()
                self.assertNotContains(self.client.get(reverse(f"{kind}-list")), "Tajná")
        self.assertNotContains(self.client.get(reverse("offer")), "Tajná")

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


def photo(fmt="JPEG"):
    """Fotka 40x20 s GPS polohou a s příznakem otočení o 90 stupňů."""
    image = Image.new("RGB", (40, 20), "red")
    exif = Image.Exif()
    exif[0x0112] = 6
    exif.get_ifd(0x8825).update({1: "N", 2: (50.0, 26.0, 0.0), 3: "E", 4: (15.0, 48.0, 0.0)})
    output = BytesIO()
    image.save(output, fmt, exif=exif)
    return output.getvalue()


class PhotoMetadataTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.media = Path(folder.name)
        override = self.settings(MEDIA_ROOT=folder.name)
        override.enable()
        self.addCleanup(override.disable)
        self.user = User.objects.create_superuser("tom", password="x")
        self.client.force_login(self.user)

    def add_part(self, content, name="sedlo.jpg", url=None):
        data = {"name": "Sedlo", "material": "alu", "owner": self.user.pk,
                "image": SimpleUploadedFile(name, content)}
        return self.client.post(url or reverse("part-add"), data)

    def assertClean(self, path, size=(20, 40)):
        with Image.open(path) as image:
            self.assertFalse(image.getexif())
            self.assertFalse(image.getexif().get_ifd(0x8825))
            self.assertEqual(image.size, size)

    def test_upload_removes_location_and_keeps_orientation(self):
        for url in (reverse("part-add"), reverse("admin:rental_part_add")):
            for fmt, name in (("JPEG", "a.jpg"), ("WEBP", "a.webp"), ("PNG", "a.png")):
                with self.subTest(url=url, fmt=fmt):
                    self.assertIn(0x8825, Image.open(BytesIO(photo(fmt))).getexif())
                    self.assertEqual(self.add_part(photo(fmt), name, url).status_code, 302)
                    self.assertClean(Part.objects.latest("pk").image.path)

    def test_damaged_photo_shows_error(self):
        content = photo()
        self.assertEqual(self.add_part(content[: len(content) - 60]).status_code, 200)
        self.assertFalse(Part.objects.exists())

    def test_edit_without_new_photo_keeps_it(self):
        self.add_part(photo())
        part = Part.objects.get()
        name = part.image.name
        self.client.post(reverse("part-update", args=[part.pk]), {"name": "Jiné", "material": "alu"})
        part.refresh_from_db()
        self.assertEqual((part.name, part.image.name), ("Jiné", name))

    def test_command_cleans_existing_photos_once(self):
        (self.media / "bikes").mkdir()
        old = self.media / "bikes" / "stare.jpg"
        old.write_bytes(photo())
        (self.media / "poznamka.txt").write_text("nic")
        out = StringIO()
        call_command("clean_photos", stdout=out, stderr=StringIO())
        self.assertIn("Vyčištěno 1", out.getvalue())
        self.assertClean(old)
        before = old.read_bytes()
        call_command("clean_photos", stdout=out, stderr=StringIO())
        self.assertEqual(old.read_bytes(), before)


class LoanTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("majitel", password="x")
        cls.tom = User.objects.create_user("tom", password="x")
        cls.eva = User.objects.create_user("eva", password="x")
        cls.bike = Bike.objects.create(brand="Giant", model="Fathom", owner=cls.owner)

    def ask(self, user, start, end, item=None, kind="bike"):
        self.client.force_login(user)
        url = reverse("loan-request", args=[kind, (item or self.bike).pk])
        return self.client.post(url, {"start": day(start).isoformat(), "end": day(end).isoformat(), "note": "Díky"})

    def act(self, user, loan, action):
        self.client.force_login(user)
        response = self.client.post(reverse("loan-action", args=[loan.pk, action]))
        loan.refresh_from_db()
        return response

    def loan(self, start, end, borrower=None, status="approved"):
        return Loan.objects.create(
            item=self.bike, borrower=borrower or self.tom, start=day(start), end=day(end), status=status
        )

    def test_whole_story(self):
        response = self.ask(self.tom, 0, 3)
        loan = Loan.objects.get()
        self.assertRedirects(response, f"{reverse('loans')}?nova={loan.pk}")
        self.assertEqual((loan.item, loan.borrower, loan.status), (self.bike, self.tom, "requested"))
        self.assertIsNone(self.bike.current_loan)

        self.client.force_login(self.owner)
        page = self.client.get(reverse("loans"))
        self.assertEqual(page.context["waiting_loans_count"], 1)
        self.assertContains(page, "Potvrdit")
        self.act(self.owner, loan, "approve")
        self.assertEqual(Bike.objects.get().current_loan, loan)
        self.assertContains(self.client.get(reverse("bike-list")), "Teď půjčené")

        self.act(self.owner, loan, "return")
        self.assertEqual((loan.status, loan.returned_on), ("returned", day(0)))
        self.assertContains(self.client.get(reverse("borrowed-items-list")), "nikdo si nic nepučil")

    def test_all_kinds_can_be_borrowed(self):
        part = Part.objects.create(name="Sedlo", material="alu", owner=self.owner)
        stand = Equipment.objects.create(name="Stojan", owner=self.owner)
        self.ask(self.tom, 1, 2, part, "part")
        self.ask(self.tom, 1, 2, stand, "equipment")
        self.assertEqual({loan.item for loan in Loan.objects.all()}, {part, stand})
        self.client.force_login(self.owner)
        self.assertEqual(len(self.client.get(reverse("loans")).context["waiting"]), 2)

    def test_wrong_requests(self):
        self.loan(5, 8)
        for start, end in ((-1, 1), (3, 2), (4, 5), (8, 9), (6, 7), (1, 20)):
            with self.subTest(start=start, end=end):
                self.assertEqual(self.ask(self.eva, start, end).status_code, 200)
        self.assertEqual(Loan.objects.count(), 1)
        self.assertEqual(self.ask(self.eva, 1, 4).status_code, 302)
        self.assertEqual(self.ask(self.eva, 2, 3).status_code, 200)
        self.assertEqual(self.ask(self.eva, 9, 9).status_code, 302)

    def test_owner_and_unavailable_item(self):
        self.ask(self.owner, 1, 2)
        Bike.objects.update(available=False)
        self.ask(self.tom, 1, 2)
        self.assertFalse(Loan.objects.exists())

    def test_overdue_item_is_blocked_today_only(self):
        loan = self.loan(-5, -2)
        self.assertTrue(loan.is_overdue)
        self.assertEqual(self.ask(self.eva, 0, 1).status_code, 200)
        self.assertEqual(self.ask(self.eva, 1, 2).status_code, 302)

    def test_only_one_of_two_requests_is_approved(self):
        first, second = self.loan(1, 3, self.tom, "requested"), self.loan(2, 4, self.eva, "requested")
        self.act(self.owner, first, "approve")
        self.act(self.owner, second, "approve")
        self.assertEqual((first.status, second.status), ("approved", "requested"))
        self.act(self.owner, second, "reject")
        self.assertEqual(second.status, "rejected")

    def test_permissions(self):
        loan = self.loan(1, 3, status="requested")
        for action in ("approve", "reject", "return"):
            for user in (self.tom, self.eva):
                self.assertEqual(self.act(user, loan, action).status_code, 403)
        self.assertEqual(self.act(self.eva, loan, "cancel").status_code, 403)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("loan-action", args=[loan.pk, "approve"])).status_code, 405)
        self.assertEqual(self.act(self.owner, loan, "nesmysl").status_code, 302)
        self.assertEqual(loan.status, "requested")
        self.client.logout()
        self.assertRedirects(self.client.get(reverse("loans")), f"{reverse('login')}?next={reverse('loans')}")

    def test_cancel_only_before_start(self):
        future, running = self.loan(2, 3), self.loan(0, 1)
        self.act(self.tom, future, "cancel")
        self.act(self.tom, running, "cancel")
        self.assertEqual((future.status, running.status), ("cancelled", "approved"))

    def test_requests_are_private(self):
        self.loan(1, 2, self.tom, "requested")
        self.client.force_login(self.eva)
        self.assertNotContains(self.client.get(reverse("loans")), "Giant Fathom")

    def test_reminder_to_write_to_owner(self):
        Bike.objects.update(model="Fathom & syn")
        loan = self.loan(1, 2, self.tom, "requested")
        url = f"{reverse('loans')}?nova={loan.pk}"
        self.client.force_login(self.tom)
        page = self.client.get(url)
        self.assertContains(page, "Ještě napiš majiteli!")
        self.assertContains(page, "Fathom%20%26%20syn%20od")
        self.assertNotContains(self.client.get(reverse("loans")), "Ještě napiš majiteli!")
        self.assertEqual(self.client.get(reverse("loans") + "?nova=x").status_code, 200)
        self.client.force_login(self.eva)
        self.assertNotContains(self.client.get(url), "Ještě napiš majiteli!")

    def test_offer_for_blog(self):
        Bike.objects.create(brand="Skrytý", model="bajk", owner=self.owner, available=False)
        lent = Bike.objects.create(brand="Půjčený", model="bajk", owner=self.owner)
        Loan.objects.create(item=lent, borrower=self.tom, start=day(-1), end=day(1), status="approved")
        self.loan(3, 4)
        response = self.client.get(reverse("offer"))
        items = response.json()["items"]
        self.assertEqual([item["name"] for item in items], ["Giant Fathom"])
        self.assertEqual(items[0]["url"], f"http://testserver/rental/bike-list/#bike-{self.bike.pk}")
        self.assertEqual(response["Access-Control-Allow-Origin"], "*")
        self.assertNotContains(response, "majitel")
        self.assertContains(self.client.get(reverse("bike-list")), f'id="bike-{self.bike.pk}"')

    def test_unknown_kind(self):
        self.client.force_login(self.tom)
        for name in ("loan-request", "update-owner"):
            self.assertEqual(self.client.get(reverse(name, args=["loan", 1])).status_code, 404)

    def test_deleting_item_deletes_its_loans(self):
        self.loan(1, 2)
        self.bike.delete()
        self.assertFalse(Loan.objects.exists())

    def test_admin(self):
        loan = self.loan(1, 2)
        self.client.force_login(User.objects.create_superuser("sef", password="x"))
        self.assertContains(self.client.get(reverse("admin:rental_loan_changelist")), "Giant Fathom")
        self.assertEqual(self.client.get(reverse("admin:rental_loan_change", args=[loan.pk])).status_code, 200)
