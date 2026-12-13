# -*- coding: utf-8 -*-
"""
文件名: settings/base.py
描述: 公共配置。业务页统一走 Jinja2（排 TEMPLATES 第一位），DjangoTemplates
      仅保留给 /django-admin/；静态资源本地化，断网可运行；数据库由 DB_BACKEND 切换。
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
# 把 apps/ 加入导入路径，七个业务 app 以短名（accounts/catalog/...）注册。
APPS_DIR = BASE_DIR / "apps"
if str(APPS_DIR) not in sys.path:
    sys.path.insert(0, str(APPS_DIR))


def _load_dotenv(path: Path) -> None:
    """极简 .env 解析，不依赖第三方库；仅补全尚未存在的环境变量。"""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-anxinpeizhen-demo-key-change-in-production-2026",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")

# 公网隧道 / 反向代理（HTTPS 在网关终止）下的 CSRF 与协议识别
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CSRF_TRUSTED_ORIGINS",
        "https://*.hwtunnel.com,https://*.devbridge-s2.hwtunnel.com,"
        "https://*.onrender.com,https://*.koyeb.app,https://*.up.railway.app,"
        "https://*.zeabur.app,"
        "https://za3qfch7-8000.devbridge-s2.hwtunnel.com,"
        "https://pl5c2nxe-8000.devbridge-s2.hwtunnel.com",
    ).split(",")
    if origin.strip()
]
USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "common",
    "accounts",
    "catalog",
    "orders",
    "welfare",
    "work",
    "ops",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.jinja2.Jinja2",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": False,
        "OPTIONS": {
            "environment": "config.jinja2.environment",
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "common.context.site_context",
            ],
        },
    },
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# 数据库：DB_BACKEND=mysql 时切换 MySQL 8，并把 PyMySQL 注册为 MySQLdb。
DB_BACKEND = os.environ.get("DB_BACKEND", "sqlite").lower()
if DB_BACKEND == "mysql":
    try:
        import pymysql

        pymysql.install_as_MySQLdb()
    except ImportError:
        pass
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ.get("DB_NAME", "anxinpeizhen"),
            "USER": os.environ.get("DB_USER", "root"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "3306"),
            "OPTIONS": {"charset": "utf8mb4"},
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.environ.get("SQLITE_PATH", str(BASE_DIR / "db.sqlite3")),
            "OPTIONS": {"timeout": 20},
        }
    }

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"

# 允许同源 iframe（用于站内验收/嵌入），跨域仍默认拒绝。
X_FRAME_OPTIONS = "SAMEORIGIN"

# 业务参数（可由 .env 覆盖；禁止在模板中写死金额与权重）。
COMMISSION_RATE = float(os.environ.get("COMMISSION_RATE", "0.18"))
WELFARE_FUND_RATE = float(os.environ.get("WELFARE_FUND_RATE", "0.02"))
# 匹配四项加权：时段、院区熟悉度、评分与好评率、特殊需求。
MATCHING_WEIGHTS = {
    "period": float(os.environ.get("WEIGHT_PERIOD", "0.20")),
    "hospital": float(os.environ.get("WEIGHT_HOSPITAL", "0.30")),
    "rating": float(os.environ.get("WEIGHT_RATING", "0.30")),
    "special": float(os.environ.get("WEIGHT_SPECIAL", "0.20")),
}