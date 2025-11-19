from django.urls import path, include

from social import views
from social.views import (
    CreateUserView,
    ManageUserView,
    LogoutView,
    FollowView,
    FollowersListView,
    FollowingListView,
    PostViewSet,
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

router = DefaultRouter()
router.register("posts", PostViewSet, basename="posts")

urlpatterns = [
    path("register/", CreateUserView.as_view(), name="create"),
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("token/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", ManageUserView.as_view(), name="manage_user"),
    path("profiles/", views.ProfileListView.as_view(), name="profile-list"),
    path(
        "profiles/<str:username>/",
        views.ProfileDetailView.as_view(),
        name="profile-detail",
    ),
    path("follow/<str:username>/", FollowView.as_view(), name="follow-action"),
    path("followers/", FollowersListView.as_view(), name="followers-list"),
    path("following/", FollowingListView.as_view(), name="following-list"),
    path("", include(router.urls)),
]
app_name = "social"
