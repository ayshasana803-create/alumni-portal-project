import os
from pathlib import Path
from django.core.management.utils import get_random_secret_key
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("DEBUG", "1") == "1"   # set DEBUG=0 in production
KEY = BASE_DIR / ".secret_key"
if not KEY.exists(): KEY.write_text(get_random_secret_key())
SECRET_KEY = os.getenv("SECRET_KEY") or KEY.read_text()
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
INSTALLED_APPS = [f"django.contrib.{a}" for a in ("admin","auth","contenttypes","sessions","messages","staticfiles")] + ["portal"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware","django.contrib.sessions.middleware.SessionMiddleware",
 "django.middleware.common.CommonMiddleware","django.middleware.csrf.CsrfViewMiddleware",
 "django.contrib.auth.middleware.AuthenticationMiddleware","django.contrib.messages.middleware.MessageMiddleware",
 "django.middleware.clickjacking.XFrameOptionsMiddleware"]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","APP_DIRS":True,"OPTIONS":{"context_processors":[
 "django.template.context_processors.request","django.contrib.auth.context_processors.auth","django.contrib.messages.context_processors.messages"]}}]
DATABASES = {"default":{"ENGINE":"django.db.backends.sqlite3","NAME":BASE_DIR/"db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = [{"NAME":f"django.contrib.auth.password_validation.{v}"} for v in ("UserAttributeSimilarityValidator","MinimumLengthValidator","CommonPasswordValidator","NumericPasswordValidator")]
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
TIME_ZONE = "Asia/Kolkata"; USE_TZ = True
STATIC_URL = "/static/"; STATIC_ROOT = BASE_DIR/"staticfiles"
MEDIA_URL = "/media/"; MEDIA_ROOT = BASE_DIR/"media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG

