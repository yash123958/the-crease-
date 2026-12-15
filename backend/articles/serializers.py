from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from .models import Article, Category, Comment


class CategorySerializer(serializers.ModelSerializer):
    """Magazine section metadata with published article count."""

    articles_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'description', 'accent_color', 'articles_count')


class CommentSerializer(serializers.ModelSerializer):
    """Reader comment serializer with author summary."""

    author = UserSummarySerializer(read_only=True)
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ('id', 'body', 'author', 'can_delete', 'created_at', 'updated_at')
        read_only_fields = ('id', 'author', 'can_delete', 'created_at', 'updated_at')

    def validate_body(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('Comment cannot be empty.')
        return cleaned

    def get_can_delete(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.author_id == request.user.id or obj.article.author_id == request.user.id


class ArticleBaseSerializer(serializers.ModelSerializer):
    """Shared presentation helpers for article list and detail serializers."""

    author = UserSummarySerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    cover_url = serializers.SerializerMethodField()
    tags_list = serializers.SerializerMethodField()
    likes_count = serializers.IntegerField(read_only=True)
    comments_count = serializers.IntegerField(read_only=True)
    bookmarks_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    def get_cover_url(self, obj):
        if obj.cover_image:
            request = self.context.get('request')
            url = obj.cover_image.url
            return request.build_absolute_uri(url) if request else url
        return obj.cover_image_url or ''

    def get_tags_list(self, obj):
        if not obj.tags:
            return []
        return [tag.strip() for tag in obj.tags.split(',') if tag.strip()]

    def _has_relation(self, obj, attr_name, model_rel_name):
        if hasattr(obj, attr_name):
            return bool(getattr(obj, attr_name))
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return getattr(obj, model_rel_name).filter(user=request.user).exists()

    def get_is_liked(self, obj):
        return self._has_relation(obj, '_user_liked', 'likes')

    def get_is_bookmarked(self, obj):
        return self._has_relation(obj, '_user_bookmarked', 'bookmarks')

    def get_is_owner(self, obj):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and obj.author_id == request.user.id)


class ArticleListSerializer(ArticleBaseSerializer):
    """Compact magazine card payload without full body prose."""

    class Meta:
        model = Article
        fields = (
            'id',
            'title',
            'subtitle',
            'slug',
            'excerpt',
            'cover_url',
            'tags_list',
            'status',
            'is_featured',
            'read_time_minutes',
            'views_count',
            'published_at',
            'created_at',
            'updated_at',
            'author',
            'category',
            'likes_count',
            'comments_count',
            'bookmarks_count',
            'is_liked',
            'is_bookmarked',
            'is_owner',
        )


class ArticleDetailSerializer(ArticleBaseSerializer):
    """Full editorial article payload including body content."""

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + ('content', 'tags')


class ArticleWriteSerializer(serializers.ModelSerializer):
    """Creates and updates articles with draft/publish workflow."""

    category_id = serializers.PrimaryKeyRelatedField(
        source='category',
        queryset=Category.objects.all(),
        required=False,
        allow_null=True,
    )
    clear_cover_image = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Article
        fields = (
            'title',
            'subtitle',
            'category_id',
            'excerpt',
            'content',
            'cover_image',
            'cover_image_url',
            'clear_cover_image',
            'tags',
            'status',
            'is_featured',
        )

    def validate_title(self, value):
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise serializers.ValidationError('Headline must be at least 5 characters.')
        return cleaned

    def validate_content(self, value):
        cleaned = value.strip()
        if len(cleaned) < 20:
            raise serializers.ValidationError('Article body must be at least 20 characters.')
        return cleaned

    def create(self, validated_data):
        validated_data.pop('clear_cover_image', None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        clear_cover = validated_data.pop('clear_cover_image', False)
        if clear_cover and instance.cover_image:
            instance.cover_image.delete(save=False)
            instance.cover_image = None
        if validated_data.get('cover_image'):
            # Uploaded file supersedes external/preset cover URL
            validated_data['cover_image_url'] = ''
        elif validated_data.get('cover_image_url') and instance.cover_image:
            instance.cover_image.delete(save=False)
            instance.cover_image = None
        return super().update(instance, validated_data)
