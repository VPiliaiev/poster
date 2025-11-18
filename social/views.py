from rest_framework import generics, status, viewsets
from rest_framework.generics import get_object_or_404

from social.models import Profile, User, Follow, Post
from social.permissions import IsProfileOwner, IsAuthorOrReadOnly
from social.serializers import (
    UserSerializer,
    ProfileListSerializer,
    ProfileDetailSerializer,
    FollowingSerializer,
    FollowerSerializer,
    PostListSerializer,
    PostDetailSerializer,
)
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.response import Response
from django.utils.dateparse import parse_date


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
