from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from django.urls import reverse
from django.contrib.auth import get_user_model

from social.models import Post, Profile, Follow
from django.utils import timezone
from PIL import Image
import tempfile
import os

POST_LIST_URL = reverse("social:posts-list")


def sample_user1():
    return get_user_model().objects.create_user(
        email="user1@example.com", username="user1", password="Test123456"
    )


def sample_user2():
    return get_user_model().objects.create_user(
        email="user2@example.com", username="user2", password="Test123456"
    )


def sample_profile(user, **params):
    defaults = {"bio": "Hello!"}
    defaults.update(params)
    return Profile.objects.create(user=user, **defaults)


def sample_post(author, **params):
    defaults = {"content": "Sample post"}
    defaults.update(params)
    return Post.objects.create(author=author, **defaults)


def post_detail_url(post_id):
    return reverse("social:posts-detail", kwargs={"pk": post_id})


def post_comments_url(post_id):
    return reverse("social:posts-comments", kwargs={"pk": post_id})


def follow_url(username):
    return reverse("social:follow-action", kwargs={"username": username})


class UnauthenticatedPosterApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required_for_post_create(self):
        res = self.client.post(POST_LIST_URL, {"content": "Test"})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_auth_required_for_post_update(self):
        post = sample_post(author=sample_user1())
        url = post_detail_url(post.id)
        res = self.client.patch(url, {"content": "New"})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_auth_required_for_comment(self):
        post = sample_post(author=sample_user1())
        url = post_comments_url(post.id)
        res = self.client.post(url, {"content": "Nice!"})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedPosterApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user1 = sample_user1()
        self.user2 = sample_user2()
        self.client.force_authenticate(user=self.user1)

    def test_create_post(self):
        payload = {"content": "Hello world"}
        res = self.client.post(POST_LIST_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content"], payload["content"])
        self.assertEqual(res.data["author"], self.user1.username)

    def test_retrieve_post(self):
        post = sample_post(author=self.user1, content="My post")

        url = post_detail_url(post.id)
        res = self.client.get(url)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["content"], post.content)
        self.assertEqual(res.data["author"], self.user1.username)

    def test_update_post(self):
        post = sample_post(author=self.user1)

        payload = {"content": "Updated"}
        url = post_detail_url(post.id)

        res = self.client.patch(url, payload)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        post.refresh_from_db()
        self.assertEqual(post.content, payload["content"])

    def test_list_posts(self):
        sample_post(author=self.user1, content="User1 post")
        sample_post(author=self.user2, content="User2 post")

        res = self.client.get(POST_LIST_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)

    def test_comment_post(self):
        post = sample_post(author=self.user2)
        url = post_comments_url(post.id)

        payload = {"content": "Nice!"}
        res = self.client.post(url, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content"], payload["content"])
        self.assertEqual(res.data["author"], self.user1.username)

    def test_like_and_dislike_post(self):
        post = sample_post(author=self.user2)

        url_like = reverse("social:posts-like", kwargs={"pk": post.id})

        res = self.client.post(url_like)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        res2 = self.client.post(url_like)
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)

        url_dislike = reverse("social:posts-dislike", kwargs={"pk": post.id})
        res3 = self.client.delete(url_dislike)
        self.assertEqual(res3.status_code, status.HTTP_204_NO_CONTENT)

    def test_filter_posts_by_author(self):
        sample_post(author=self.user1, content="A1")
        sample_post(author=self.user2, content="A2")

        res = self.client.get(POST_LIST_URL, {"author": "user1"})

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["author"], "user1")

    def test_filter_posts_by_content(self):
        sample_post(author=self.user1, content="Hello Django")
        sample_post(author=self.user2, content="Python test")

        res = self.client.get(POST_LIST_URL, {"content": "Django"})

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertIn("Django", res.data[0]["content"])

    def test_filter_posts_by_date(self):
        today = timezone.now().date()

        p1 = sample_post(author=self.user1, content="Today")
        p1.created_at = timezone.now()
        p1.save(update_fields=["created_at"])

        p2 = sample_post(author=self.user2, content="Tomorrow")
        p2.created_at = timezone.now() + timezone.timedelta(days=1)
        p2.save(update_fields=["created_at"])

        res = self.client.get(POST_LIST_URL, {"created_at": today.isoformat()})

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], p1.id)

    def test_follow_user(self):
        url = follow_url(self.user2.username)

        res = self.client.post(url)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Follow.objects.filter(follower=self.user1, following=self.user2).exists()
        )

    def test_follow_user_twice(self):
        url = follow_url(self.user2.username)

        self.client.post(url)

        res = self.client.post(url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["detail"], "Already following")

    def test_unfollow_user(self):
        Follow.objects.create(follower=self.user1, following=self.user2)

        url = follow_url(self.user2.username)
        res = self.client.delete(url)

        self.assertEqual(res.status_code, 204)
        self.assertFalse(
            Follow.objects.filter(follower=self.user1, following=self.user2).exists()
        )

    def test_unfollow_not_following(self):
        url = follow_url(self.user2.username)
        res = self.client.delete(url)

        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data["detail"], "You are not following this user")

    def test_upload_media_to_post(self):
        post = sample_post(author=self.user1)
        url = reverse("social:posts-media", kwargs={"pk": post.id})

        with tempfile.NamedTemporaryFile(suffix=".jpg") as ntf:
            img = Image.new("RGB", (10, 10))
            img.save(ntf, format="JPEG")
            ntf.seek(0)

            res = self.client.post(
                url, {"file": [ntf], "type": "Image"}, format="multipart"
            )

        post.refresh_from_db()
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["type"], "Image")
        self.assertTrue(os.path.exists(post.media.first().file.path))

    def test_upload_profile_image(self):
        profile = self.user1.profile
        url = reverse("social:profile-detail", kwargs={"username": self.user1.username})

        with tempfile.NamedTemporaryFile(suffix=".jpg") as ntf:
            img = Image.new("RGB", (10, 10))
            img.save(ntf, format="JPEG")
            ntf.seek(0)

            res = self.client.patch(url, {"image": ntf}, format="multipart")

        profile.refresh_from_db()
        self.assertEqual(res.status_code, 200)
        self.assertTrue(bool(profile.image))
        self.assertTrue(os.path.exists(profile.image.path))
