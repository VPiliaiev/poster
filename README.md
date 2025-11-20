# Poster

### Requirements:
1. User Registration with email and password
2. Users can log in and receive an authentication token
3. Users can create and update their profile
4. Users can follow and unfollow other users
5. Users can create posts
6. Users can like and unlike posts
7. Add possibility to schedule Post creation

### Technologies to use:
1. Use Django and Django REST framework to build the API.
2. Use token-based authentication for user authentication.
3. Use appropriate serializers for data validation and representation.
4. Use appropriate views and viewsets for handling CRUD operations on models.
5. Use appropriate URL routing for different API endpoints.
6. Use appropriate permissions and authentication classes to implement API permissions.
7. Follow best practices for RESTful API design and documentation.

### How to run:
- Create venv: 'python3 -m venv venv'
- Activate venv: 'source venv/bin/activate'
- Install requirements: 'pip install -r requirements.txt'
- Run Django migrations: 'python manage.py migrate'
- Run Redis server: 'docker run -d -p 6379:6379 redis'
- Run Celery worker for tasks handling: ' celery -A poster_api worker -l INFO'
- Run Celery beat for task scheduling: 'celery -A poster_api  beat -l INFO --scheduler'
- Create scheduled for running sync in DB
- Run Django server: 'python manage.py runserver'