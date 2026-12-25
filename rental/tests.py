import tempfile
from io import BytesIO, StringIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from PIL import Image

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
