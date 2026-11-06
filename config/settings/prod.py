from .base import *
import environ

# 1. In production, debugging is, by-default, OFF. However, it should be able to be turned on (i.e., to analyse the cause of 500 errors in production)
env = environ.Env()
DEBUG = env.bool("DEBUG", default=False)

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

# 5. Trust the X-Forwarded-Proto header from Cloud Run's proxy
#   (fixes infinite rendering loop when visitng website (https://uva-books-817507673691.us-east1.run.app/) in production)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")