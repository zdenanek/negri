from django.contrib.auth.models import User
from django.test import TestCase

from .models import Post


class ReadOnlyBlogTests(TestCase):
    def test_reading_works_and_upload_is_gone(self):
        author = User.objects.create_user("autor", password="x")
        Post.objects.create(title="Holanďani", content="<p>text</p>", author=author)
        self.assertContains(self.client.get("/blog/"), "Holanďani")
        self.assertEqual(self.client.get("/blog/holandani/").status_code, 200)
        self.assertIn(self.client.post("/blog/upload_image/").status_code, (404, 405))
