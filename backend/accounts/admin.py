from django.contrib import admin

from .models import AuthorProfile


@admin.register(AuthorProfile)
class AuthorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'byline_title', 'favorite_team', 'created_at')
    search_fields = ('user__username', 'user__email', 'byline_title', 'favorite_team')
