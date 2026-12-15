from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class AuthorProfile(models.Model):
    """Extended profile details for cricket magazine writers and readers."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    byline_title = models.CharField(
        max_length=80,
        default='Cricket Correspondent',
        blank=True,
    )
    bio = models.TextField(max_length=400, blank=True)
    favorite_team = models.CharField(max_length=60, blank=True)
    avatar_color = models.CharField(max_length=16, default='#133A2A')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} Profile'


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def ensure_author_profile(sender, instance, created, **kwargs):
    """Automatically create an AuthorProfile whenever a User is created."""
    if created:
        AuthorProfile.objects.get_or_create(user=instance)
