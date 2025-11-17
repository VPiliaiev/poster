from rest_framework import generics, status

from social.models import Profile
from social.permissions import IsProfileOwner
from social.serializers import (
    UserSerializer,
    ProfileListSerializer,
    ProfileDetailSerializer,
)
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.response import Response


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
