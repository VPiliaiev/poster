from django.contrib.auth import get_user_model, authenticate
from rest_framework import serializers
from django.utils.translation import gettext as _

from social.models import Profile, Follow, Post, Media, Comment


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ("id", "email", "username", "password", "is_staff")
        read_only_fields = ("id", "is_staff")
        extra_kwargs = {
            "password": {
                "write_only": True,
                "min_length": 5,
                "style": {"input_type": "password"},
            },
            "username": {"required": True},
        }

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)

        if password:
            user.set_password(password)
            user.save()

        return user


class AuthTokenSerializer(serializers.Serializer):
    email = serializers.CharField(label=_("Email"), write_only=True)
    password = serializers.CharField(
        label=_("Password"),
        style={"input_type": "password"},
        trim_whitespace=False,
        write_only=True,
    )
    token = serializers.CharField(label=_("Token"), read_only=True)

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        if email and password:
            user = authenticate(
                request=self.context.get("request"), email=email, password=password
            )
            if not user:
                msg = _("Unable to log in with provided credentials.")
                raise serializers.ValidationError(msg, code="authorization")
        else:
            msg = _('Must include "email" and "password".')
            raise serializers.ValidationError(msg, code="authorization")

        attrs["user"] = user
        return attrs


class ProfileListSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")

    class Meta:
        model = Profile
        fields = ["id", "username", "image"]


class ProfileDetailSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")
    email = serializers.CharField(source="user.email")

    class Meta:
        model = Profile
        fields = ["id", "username", "email", "bio", "image", "date_of_birth"]


class FollowerSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="follower.username", read_only=True)

    class Meta:
        model = Follow
        fields = ["id", "user", "created_at"]


class FollowingSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="following.username", read_only=True)

    class Meta:
        model = Follow
        fields = ["id", "user", "created_at"]


class PostListSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = Post
        fields = ("id", "author", "content", "is_published", "created_at")


class MediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Media
        fields = ("id", "file", "type")


class MediaUploadSerializer(serializers.Serializer):
    file = serializers.ListField(
        child=serializers.FileField(),
        help_text="One or multiple files"
    )
    type = serializers.CharField(default="Image")


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "author", "content", "created_at")


class CommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ("content",)


class PostDetailSerializer(serializers.ModelSerializer):
    media = MediaSerializer(many=True, read_only=True)
    likes_count = serializers.IntegerField(source="post_likes.count", read_only=True)
    comments = CommentSerializer(many=True, source="post_comments", read_only=True)
    liked_users = serializers.SerializerMethodField()
    author = serializers.CharField(source="author.username", read_only=True)

    def get_liked_users(self, obj):
        return [like.user.username for like in obj.post_likes.all()]

    class Meta:
        model = Post
        fields = (
            "id",
            "author",
            "content",
            "is_published",
            "created_at",
            "updated_at",
            "published_at",
            "media",
            "likes_count",
            "liked_users",
            "comments",
        )
