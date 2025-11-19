from rest_framework import generics, status, viewsets
from rest_framework.generics import get_object_or_404

from social.models import Profile, User, Follow, Post, Like, Media
from social.permissions import IsProfileOwner, IsAuthorOrReadOnly
from social.serializers import (
    UserSerializer,
    ProfileListSerializer,
    ProfileDetailSerializer,
    FollowingSerializer,
    FollowerSerializer,
    PostListSerializer,
    PostDetailSerializer,
    CommentSerializer,
    CommentCreateSerializer,
    MediaSerializer, MediaUploadSerializer,
)
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.response import Response
from django.utils.dateparse import parse_date
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes, OpenApiResponse


class CreateUserView(generics.CreateAPIView):
    serializer_class = UserSerializer


class ManageUserView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        return self.request.user


class LogoutView(APIView):
    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return Response(
                {"detail": "Invalid refresh token"}, status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {"detail": "Logged out successfully"}, status=status.HTTP_205_RESET_CONTENT
        )


class ProfileListView(generics.ListAPIView):
    serializer_class = ProfileListSerializer

    def get_queryset(self):
        queryset = Profile.objects.select_related("user")
        username = self.request.query_params.get("username")

        if username:
            queryset = queryset.filter(user__username__icontains=username.strip())

        return queryset


class ProfileDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileDetailSerializer
    queryset = Profile.objects.select_related("user")
    permission_classes = [IsAuthenticatedOrReadOnly, IsProfileOwner]

    def get_object(self):
        username = self.kwargs.get("username")
        return generics.get_object_or_404(self.queryset, user__username=username)


class FollowView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, username):
        user_to_follow = get_object_or_404(User, username=username)

        if user_to_follow == request.user:
            return Response(
                {"detail": "You cannot follow yourself"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        follow, created = Follow.objects.get_or_create(
            follower=request.user, following=user_to_follow
        )

        if not created:
            return Response({"detail": "Already following"}, status=200)

        return Response({"detail": "Followed successfully"}, status=201)

    def delete(self, request, username):
        user_to_unfollow = get_object_or_404(User, username=username)

        deleted, _ = Follow.objects.filter(
            follower=request.user, following=user_to_unfollow
        ).delete()

        if deleted == 0:
            return Response({"detail": "You are not following this user"}, status=400)

        return Response({"detail": "Unfollowed successfully"}, status=204)


class FollowersListView(generics.ListAPIView):
    serializer_class = FollowerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Follow.objects.filter(following=self.request.user)
            .select_related("follower", "following")
            .order_by("-created_at")
        )


class FollowingListView(generics.ListAPIView):
    serializer_class = FollowingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Follow.objects.filter(follower=self.request.user)
            .select_related("follower", "following")
            .order_by("-created_at")
        )


class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.select_related("author").order_by("-created_at")
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]

    def get_permissions(self):
        if self.action in ["like", "dislike", "comments", "media"]:
            return [IsAuthenticated()]
        return [IsAuthenticatedOrReadOnly(), IsAuthorOrReadOnly()]

    def get_serializer_class(self):
        if self.action == "list":
            return PostListSerializer
        return PostDetailSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @staticmethod
    def _param_to_str(query_string):
        return [
            str_param.strip()
            for str_param in query_string.split(",")
            if str_param.strip()
        ]

    @staticmethod
    def _param_to_date(query_string):
        return parse_date(query_string)

    def get_queryset(self):
        queryset = self.queryset

        author_username = self.request.query_params.get("author")
        content_post = self.request.query_params.get("content")
        post_created_at = self.request.query_params.get("created_at")

        if author_username:
            author_list = self._param_to_str(author_username)

            queryset = queryset.filter(author__username__in=author_list)

        if content_post:
            queryset = queryset.filter(content__icontains=content_post.strip())

        if post_created_at:
            date_parsed = self._param_to_date(post_created_at)

            if date_parsed:
                queryset = queryset.filter(created_at__date=date_parsed)

        return queryset

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="author",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter posts by author username (ex. ?author=admin)",
            ),
            OpenApiParameter(
                name="content",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter posts by content (ex. ?content=Python)",
            ),
            OpenApiParameter(
                name="post_created_at",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by creation date (ex. ?post_created_at=2025-01-01)",
            ),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Like a post",
        description="Adds a like from the authenticated user",
        responses={
            201: OpenApiResponse(description="Liked"),
            400: OpenApiResponse(description="Already liked"),
            403: OpenApiResponse(description="Authentication required"),
        },
    )
    @action(detail=True, methods=["post"])
    def like(self, request, pk=None):
        post = self.get_object()
        like, created = Like.objects.get_or_create(user=request.user, post=post)
        if not created:
            return Response({"detail": "Already liked"}, status=400)
        return Response({"detail": "Liked"}, status=201)

    @extend_schema(
        summary="Remove like from post",
        description="Deletes the like of the authenticated user if it exists.",
        responses={
            204: OpenApiResponse(description="Disliked"),
            403: OpenApiResponse(description="Authentication required"),
        }
    )
    @action(detail=True, methods=["delete"])
    def dislike(self, request, pk=None):
        post = self.get_object()
        Like.objects.filter(user=request.user, post=post).delete()
        return Response({"detail": "Disliked"}, status=204)

    @extend_schema(
        methods=["GET"],
        summary="List post comments",
        responses=CommentSerializer(many=True)
    )
    @extend_schema(
        methods=["POST"],
        summary="Add comment to post",
        request=CommentCreateSerializer,
        responses={201: CommentSerializer}
    )
    @action(detail=True, methods=["get", "post"])
    def comments(self, request, pk=None):
        post = self.get_object()

        if request.method == "GET":
            queryset = post.post_comments.all()
            serializer = CommentSerializer(queryset, many=True)
            return Response(serializer.data)

        if request.method == "POST":
            serializer = CommentCreateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(author=request.user, post=post)
            return Response(CommentSerializer(serializer.instance).data, status=201)

    @extend_schema(
        summary="Upload media files to post",
        description="Uploads images or videos using multipart/form-data.",
        request=MediaUploadSerializer,
        responses={201: MediaSerializer(many=True)}
    )
    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def media(self, request, pk=None):

        serializer = MediaUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        post = self.get_object()

        files = request.FILES.getlist("file")
        media_type = serializer.validated_data.get("type", "Image")

        media_instances = []

        for item in files:
            media_obj = Media.objects.create(
                post=post,
                file=item,
                type=media_type
            )
            media_instances.append(media_obj)

        return Response(MediaSerializer(media_instances, many=True).data, status=201)
