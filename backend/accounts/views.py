from django.contrib.auth import get_user_model
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSummarySerializer,
)

User = get_user_model()


class RegisterView(APIView):
    """Create a new user account using Django auth and return an auth token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'user': UserSummarySerializer(user).data,
                'token': token.key,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate with username or email via Django auth and return an auth token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'user': UserSummarySerializer(user).data,
                'token': token.key,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """Revoke the current user's Django auth token."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({'detail': 'Signed out successfully.'}, status=status.HTTP_200_OK)


class MeView(APIView):
    """Retrieve or update the currently authenticated user's profile."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user_data = UserSummarySerializer(request.user).data
        user_data['stats'] = {
            'published_count': request.user.articles.filter(status='published').count(),
            'draft_count': request.user.articles.filter(status='draft').count(),
            'bookmarks_count': request.user.article_bookmarks.count(),
            'likes_given_count': request.user.article_likes.count(),
        }
        return Response(user_data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            data=request.data,
            context={'request': request},
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.update(request.user, serializer.validated_data)
        return Response(UserSummarySerializer(request.user).data)


class ChangePasswordView(APIView):
    """Allow an authenticated user to change their password and rotate their auth token."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        Token.objects.filter(user=request.user).delete()
        token = Token.objects.create(user=request.user)
        return Response(
            {
                'detail': 'Password updated successfully.',
                'token': token.key,
            },
            status=status.HTTP_200_OK,
        )
