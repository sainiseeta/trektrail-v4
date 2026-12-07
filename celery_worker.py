from app import app
from tasks import celery, make_celery

# Bind Celery with Flask application context
celery = make_celery(app)

if __name__ == '__main__':
    # This file is used to start the Celery worker and beat scheduler.
    # Commands to run in terminal:
    # 1. Start Worker: celery -A celery_worker.celery worker --loglevel=info
    # 2. Start Beat (Scheduler): celery -A celery_worker.celery beat --loglevel=info
    celery.start()