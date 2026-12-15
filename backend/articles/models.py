import math
import re

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    """Editorial magazine section (e.g., Test Cricket, Tactics & Analytics)."""

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    description = models.CharField(max_length=220, blank=True)
    accent_color = models.CharField(max_length=16, default='#133A2A')

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Article(models.Model):
    """Cricket magazine article supporting drafts, publishing, and engagement."""

    STATUS_DRAFT = 'draft'
    STATUS_PUBLISHED = 'published'
    STATUS_CHOICES = (
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PUBLISHED, 'Published'),
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='articles',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='articles',
    )
    title = models.CharField(max_length=180)
    subtitle = models.CharField(max_length=240, blank=True)
    slug = models.SlugField(max_length=210, unique=True, blank=True)
    excerpt = models.TextField(max_length=420, blank=True)
    content = models.TextField()
    cover_image = models.ImageField(upload_to='covers/', blank=True, null=True)
    cover_image_url = models.CharField(max_length=500, blank=True)
    tags = models.CharField(max_length=250, blank=True)
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
        db_index=True,
    )
    is_featured = models.BooleanField(default=False, db_index=True)
    read_time_minutes = models.PositiveSmallIntegerField(default=1)
    views_count = models.PositiveIntegerField(default=0)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-published_at', '-created_at']

    def _generate_unique_slug(self):
        base_slug = slugify(self.title)[:180] or 'cricket-dispatch'
        candidate = base_slug
        counter = 2
        while Article.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            candidate = f'{base_slug}-{counter}'
            counter += 1
        return candidate

    def _compute_read_time(self):
        words = len(re.findall(r'\w+', self.content or ''))
        return max(1, math.ceil(words / 210))

    def _build_default_excerpt(self):
        plain = re.sub(r'[#>*_`\[\]]+', '', self.content or '')
        plain = re.sub(r'\s+', ' ', plain).strip()
        if len(plain) <= 220:
            return plain
        return plain[:217].rsplit(' ', 1)[0] + '...'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_unique_slug()
        self.read_time_minutes = self._compute_read_time()
        if not self.excerpt.strip() and self.content:
            self.excerpt = self._build_default_excerpt()
        if self.status == self.STATUS_PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.title} ({self.status})'


class Like(models.Model):
    """Tracks user likes on published articles."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='article_likes',
    )
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name='likes',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'article'], name='unique_user_article_like'),
        ]


class Bookmark(models.Model):
    """Tracks user reading list bookmarks on published articles."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='article_bookmarks',
    )
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name='bookmarks',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'article'],
                name='unique_user_article_bookmark',
            ),
        ]


class Comment(models.Model):
    """Reader discussion comments on published articles."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='article_comments',
    )
    body = models.TextField(max_length=1200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Comment by {self.author.username} on {self.article.slug}'
