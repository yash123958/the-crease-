from django.contrib import admin

from .models import Article, Bookmark, Category, Comment, Like


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'accent_color')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'status', 'is_featured', 'views_count', 'published_at')
    list_filter = ('status', 'is_featured', 'category')
    search_fields = ('title', 'subtitle', 'content', 'tags', 'author__username')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('article', 'author', 'created_at')
    search_fields = ('body', 'author__username', 'article__title')


admin.site.register(Like)
admin.site.register(Bookmark)
