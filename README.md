# Poster API

### Overview
API for a social media platform that allows users to create profiles, follow other users, create and retrieve posts, manage likes and comments, and perform basic social media actions.

### Features
- **User Management:** Register, login, update profiles with image, bio, and social links.
- **Follows:** Follow and unfollow users; see followers and following.  
- **Posts:** Create, edit, delete posts with media; like/unlike posts;
- **Celery:** Schedule posts for future publishing.

### Technologies Used
- **Backend:** Django, Django REST Framework
- **Authentication:** Token-based authentication
- **Task Queue:** Celery with Redis
- **Database:** PostgreSQL
- **Containerization:** Docker, Docker Compose

### How to run:
- Copy .env.sample -> .env and populate with required data 
- 'docker-compose up --build'
- Create admin user & create scheduled for running sync in DB
