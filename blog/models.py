from django.conf import settings
from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
import bleach

ALLOWED_TAGS = [
    'p', 'strong', 'em', 'u', 'a', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'blockquote', 'br', 'img'
]

ALLOWED_ATTRIBUTES = {
    'a': ['href', 'title', 'target', 'rel'],
    'img': ['src', 'alt']
}

ALLOWED_PROTOCOLS = ['http', 'https', 'mailto', 'data']

def sanitize_html(html):
    return bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True
    )


class Post(models.Model):
    title = models.CharField(max_length=200, verbose_name="Nadpis")
    slug = models.SlugField(unique=True, blank=True, max_length=200, verbose_name="URL slug")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="posts")
    content = models.TextField(verbose_name="Obsah")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Datum vytvoření")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Datum úpravy")
    published = models.BooleanField(default=True, verbose_name="Publikováno")

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Post.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Příspěvek"
        verbose_name_plural = "Příspěvky"

    def __str__(self):
        return self.title

class Comment(models.Model):
    post = models.ForeignKey("Post", on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blog_comments")
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Comment by {self.author} on {self.post}"
