from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import AuthorProfile

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    """Public and authenticated user summary including author profile fields."""

    full_name = serializers.SerializerMethodField()
    initials = serializers.SerializerMethodField()
    byline_title = serializers.CharField(source='profile.byline_title', read_only=True)
    bio = serializers.CharField(source='profile.bio', read_only=True)
    favorite_team = serializers.CharField(source='profile.favorite_team', read_only=True)
    avatar_color = serializers.CharField(source='profile.avatar_color', read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'initials',
            'byline_title',
            'bio',
            'favorite_team',
            'avatar_color',
            'date_joined',
        )

    def get_full_name(self, obj):
        name = f'{obj.first_name} {obj.last_name}'.strip()
        return name or obj.username

    def get_initials(self, obj):
        first = (obj.first_name or obj.username or 'C')[0]
        last = (obj.last_name or '')[:1]
        return f'{first}{last}'.upper()


class RegisterSerializer(serializers.ModelSerializer):
    """Handles new user registration with password confirmation."""

    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    byline_title = serializers.CharField(write_only=True, required=False, allow_blank=True)
    favorite_team = serializers.CharField(write_only=True, required=False, allow_blank=True)
    bio = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'password',
            'password_confirm',
            'byline_title',
            'favorite_team',
            'bio',
        )

    def validate_email(self, value):
        email = value.strip().lower()
        if not email:
            raise serializers.ValidationError('Email address is required.')
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return email

    def validate_username(self, value):
        username = value.strip()
        if User.objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError('This username is already taken.')
        return username

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        validate_password(attrs['password'])
        return attrs

    def create(self, validated_data):
        byline_title = validated_data.pop('byline_title', '').strip()
        favorite_team = validated_data.pop('favorite_team', '').strip()
        bio = validated_data.pop('bio', '').strip()
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')

        user = User.objects.create_user(password=password, **validated_data)
        profile, _ = AuthorProfile.objects.get_or_create(user=user)
        if byline_title:
            profile.byline_title = byline_title
        if favorite_team:
            profile.favorite_team = favorite_team
        if bio:
            profile.bio = bio
        profile.save()
        return user


class ProfileUpdateSerializer(serializers.Serializer):
    """Updates editable fields on User and AuthorProfile."""

    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False)
    byline_title = serializers.CharField(max_length=80, required=False, allow_blank=True)
    bio = serializers.CharField(max_length=400, required=False, allow_blank=True)
    favorite_team = serializers.CharField(max_length=60, required=False, allow_blank=True)
    avatar_color = serializers.CharField(max_length=16, required=False)

    def validate_email(self, value):
        user = self.context['request'].user
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('Another account is already using this email.')
        return email

    def update(self, instance, validated_data):
        profile, _ = AuthorProfile.objects.get_or_create(user=instance)
        for field in ('first_name', 'last_name', 'email'):
            if field in validated_data:
                setattr(instance, field, validated_data[field])
        instance.save()

        for field in ('byline_title', 'bio', 'favorite_team', 'avatar_color'):
            if field in validated_data:
                setattr(profile, field, validated_data[field])
        profile.save()
        return instance


class LoginSerializer(serializers.Serializer):
    """Authenticates via Django auth using username or email."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        identifier = attrs.get('username', '').strip()
        password = attrs.get('password', '')
        username = identifier
        if '@' in identifier:
            matched = User.objects.filter(email__iexact=identifier).first()
            if matched:
                username = matched.username

        user = authenticate(request=self.context.get('request'), username=username, password=password)
        if not user or not user.is_active:
            raise serializers.ValidationError('Invalid username/email or password.')
        attrs['user'] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    """Validates current password and enforces Django password rules for the new password."""

    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, min_length=8)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': 'New passwords do not match.'})
        if attrs['current_password'] == attrs['new_password']:
            raise serializers.ValidationError({'new_password': 'New password must be different from your current password.'})
        validate_password(attrs['new_password'], user=self.context['request'].user)
        return attrs
