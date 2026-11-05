from .base import *

# 1. In production, debugging is always OFF
DEBUG = False

# 2. Allow the Cloud-Run URL
#   11/04 19:28 (Wed). BUGFIX - default to wildcard for ALLOWED_HOSTS for the (docker) build step
ALLOWED_HOSTS = [env('ALLOWED_HOST', default='*'), '*.run.app']

# 3. (Google) Cloud-Run uses a Unix-socket for the DB
#   (Note: this overrides HOST/PORT settings in base.py)
DATABASES['default']['HOST'] = f"/cloudsql/{env('CLOUD_SQL_CONNECTION_NAME', default='dummy-instance')}"
DATABASES['default']['PORT'] = None

# 4. Security settings for production
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True