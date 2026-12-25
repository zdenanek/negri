from django.test import TestCase
from django.urls import reverse


class InfoPagesTests(TestCase):
    def test_pages_have_content(self):
        for name, text in (
            ("contact", "jeczny@gmail.com"),
            ("terms", "Půjčuje se zadarmo"),
            ("privacy", "Kdo co vidí"),
        ):
            with self.subTest(name):
                self.assertContains(self.client.get(reverse(name)), text)
