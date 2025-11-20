from celery import shared_task
from django.utils import timezone
from .models import Post


@shared_task
def publish_scheduled_posts():
    posts = Post.objects.filter(is_published=False, published_at__lte=timezone.now())
    for post in posts:
        post.is_published = True
        post.save()
    return f"Published {posts.count()} posts"
