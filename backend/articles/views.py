from django.db.models import BooleanField, Count, Exists, F, OuterRef, Q, Value
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from .models import Article, Bookmark, Category, Comment, Like
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    ArticleDetailSerializer,
    ArticleListSerializer,
    ArticleWriteSerializer,
    CategorySerializer,
    CommentSerializer,
)


def annotate_article_queryset(queryset, user):
    """Attach engagement counts and per-user like/bookmark flags in a single query."""
    queryset = queryset.select_related('author', 'author__profile', 'category').annotate(
        likes_count=Count('likes', distinct=True),
        comments_count=Count('comments', distinct=True),
        bookmarks_count=Count('bookmarks', distinct=True),
    )
    if user and user.is_authenticated:
        queryset = queryset.annotate(
            _user_liked=Exists(Like.objects.filter(article=OuterRef('pk'), user=user)),
            _user_bookmarked=Exists(Bookmark.objects.filter(article=OuterRef('pk'), user=user)),
        )
    else:
        queryset = queryset.annotate(
            _user_liked=Value(False, output_field=BooleanField()),
            _user_bookmarked=Value(False, output_field=BooleanField()),
        )
    return queryset


class CategoryListView(generics.ListAPIView):
    """List cricket magazine categories with published article counts."""

    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        return Category.objects.annotate(
            articles_count=Count(
                'articles',
                filter=Q(articles__status=Article.STATUS_PUBLISHED),
                distinct=True,
            )
        ).order_by('name')


class ArticleViewSet(viewsets.ModelViewSet):
    """REST API for reading, creating, editing, publishing, and engaging with articles."""

    lookup_field = 'slug'
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return ArticleWriteSerializer
        if self.action == 'retrieve':
            return ArticleDetailSerializer
        return ArticleListSerializer

    def get_queryset(self):
        qs = annotate_article_queryset(Article.objects.all(), self.request.user)

        if self.action == 'list':
            qs = qs.filter(status=Article.STATUS_PUBLISHED)
            category_slug = self.request.query_params.get('category', '').strip()
            if category_slug:
                qs = qs.filter(category__slug=category_slug)

            author_username = self.request.query_params.get('author', '').strip()
            if author_username:
                qs = qs.filter(author__username__iexact=author_username)

            featured = self.request.query_params.get('featured', '').strip().lower()
            if featured in ('true', '1', 'yes'):
                qs = qs.filter(is_featured=True)

            search = self.request.query_params.get('search', '').strip()
            if search:
                qs = qs.filter(
                    Q(title__icontains=search)
                    | Q(subtitle__icontains=search)
                    | Q(excerpt__icontains=search)
                    | Q(content__icontains=search)
                    | Q(tags__icontains=search)
                    | Q(author__username__icontains=search)
                    | Q(author__first_name__icontains=search)
                    | Q(author__last_name__icontains=search)
                )

            ordering = self.request.query_params.get('ordering', '-published_at').strip()
            allowed_orderings = {
                '-published_at': ('-published_at', '-created_at'),
                'published_at': ('published_at', 'created_at'),
                '-likes_count': ('-likes_count', '-published_at'),
                '-views_count': ('-views_count', '-published_at'),
                '-comments_count': ('-comments_count', '-published_at'),
            }
            qs = qs.order_by(*allowed_orderings.get(ordering, ('-published_at', '-created_at')))
            return qs

        if self.action == 'retrieve':
            if self.request.user.is_authenticated:
                return qs.filter(Q(status=Article.STATUS_PUBLISHED) | Q(author=self.request.user))
            return qs.filter(status=Article.STATUS_PUBLISHED)

        return qs

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        skip_count = request.query_params.get('no_count') in ('1', 'true')
        if instance.status == Article.STATUS_PUBLISHED and not skip_count:
            Article.objects.filter(pk=instance.pk).update(views_count=F('views_count') + 1)
            instance.views_count += 1
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        article = serializer.save(author=request.user)
        hydrated = annotate_article_queryset(Article.objects.filter(pk=article.pk), request.user).first()
        return Response(
            ArticleDetailSerializer(hydrated, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        article = serializer.save()
        hydrated = annotate_article_queryset(Article.objects.filter(pk=article.pk), request.user).first()
        return Response(ArticleDetailSerializer(hydrated, context={'request': request}).data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated], url_path='my')
    def my_articles(self, request):
        """Return all articles authored by the signed-in user (drafts & published)."""
        qs = annotate_article_queryset(
            Article.objects.filter(author=request.user),
            request.user,
        )
        status_filter = request.query_params.get('status', '').strip()
        if status_filter in (Article.STATUS_DRAFT, Article.STATUS_PUBLISHED):
            qs = qs.filter(status=status_filter)
        qs = qs.order_by('-updated_at')

        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = ArticleListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = ArticleListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated], url_path='bookmarks')
    def bookmarked_articles(self, request):
        """Return published articles bookmarked by the signed-in user."""
        qs = annotate_article_queryset(
            Article.objects.filter(
                status=Article.STATUS_PUBLISHED,
                bookmarks__user=request.user,
            ),
            request.user,
        ).order_by('-bookmarks__created_at')

        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = ArticleListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = ArticleListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[permissions.IsAuthenticated, IsAuthorOrReadOnly],
    )
    def publish(self, request, slug=None):
        """Publish a draft article."""
        article = self.get_object()
        self.check_object_permissions(request, article)
        article.status = Article.STATUS_PUBLISHED
        if not article.published_at:
            article.published_at = timezone.now()
        article.save()
        hydrated = annotate_article_queryset(Article.objects.filter(pk=article.pk), request.user).first()
        return Response(ArticleDetailSerializer(hydrated, context={'request': request}).data)

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[permissions.IsAuthenticated, IsAuthorOrReadOnly],
    )
    def unpublish(self, request, slug=None):
        """Revert a published article back to draft."""
        article = self.get_object()
        self.check_object_permissions(request, article)
        article.status = Article.STATUS_DRAFT
        article.save()
        hydrated = annotate_article_queryset(Article.objects.filter(pk=article.pk), request.user).first()
        return Response(ArticleDetailSerializer(hydrated, context={'request': request}).data)

    def _require_published(self, article):
        if article.status != Article.STATUS_PUBLISHED:
            raise ValidationError({'detail': 'Engagement is only available on published articles.'})

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def like(self, request, slug=None):
        """Toggle like on a published article."""
        article = get_object_or_404(Article, slug=slug, status=Article.STATUS_PUBLISHED)
        existing = Like.objects.filter(user=request.user, article=article)
        if existing.exists():
            existing.delete()
            liked = False
        else:
            Like.objects.create(user=request.user, article=article)
            liked = True
        return Response({'liked': liked, 'likes_count': article.likes.count()})

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def bookmark(self, request, slug=None):
        """Toggle bookmark on a published article."""
        article = get_object_or_404(Article, slug=slug, status=Article.STATUS_PUBLISHED)
        existing = Bookmark.objects.filter(user=request.user, article=article)
        if existing.exists():
            existing.delete()
            bookmarked = False
        else:
            Bookmark.objects.create(user=request.user, article=article)
            bookmarked = True
        return Response({'bookmarked': bookmarked, 'bookmarks_count': article.bookmarks.count()})

    @action(detail=True, methods=['get', 'post'], permission_classes=[permissions.IsAuthenticatedOrReadOnly])
    def comments(self, request, slug=None):
        """List or create reader comments for a published article."""
        article = get_object_or_404(Article, slug=slug, status=Article.STATUS_PUBLISHED)
        if request.method == 'GET':
            queryset = article.comments.select_related('author', 'author__profile').all()
            serializer = CommentSerializer(queryset, many=True, context={'request': request})
            return Response(serializer.data)

        serializer = CommentSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(article=article, author=request.user)
        return Response(
            CommentSerializer(comment, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True,
        methods=['delete'],
        permission_classes=[permissions.IsAuthenticated],
        url_path=r'comments/(?P<comment_id>\d+)',
    )
    def delete_comment(self, request, slug=None, comment_id=None):
        """Allow comment author or article author to remove a comment."""
        article = get_object_or_404(Article, slug=slug)
        comment = get_object_or_404(Comment, pk=comment_id, article=article)
        if comment.author_id != request.user.id and article.author_id != request.user.id:
            raise PermissionDenied('You do not have permission to delete this comment.')
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
