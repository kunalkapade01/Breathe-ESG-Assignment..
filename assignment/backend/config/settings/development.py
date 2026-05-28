from .base import *

DEBUG = True
SECRET_KEY = 'django-insecure-dev-key-for-breathe-esg-prototype'
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
