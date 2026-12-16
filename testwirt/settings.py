"""Prüf-Wirt von djangoBase: ein Django-Projekt ohne eigenen Inhalt, in dem die Suite läuft.

Vorlage im Repo seit 16.12.2026 (Edgar: „mach du alles auf djangoBase“). Vorher war der Wirt nur ein
Wegwerfordner ``A:\\tmp_dbhost``; als er fehlte, ließ sich die Suite nur noch in einem Konsumenten
starten — dort messen die Konformitätsprüfungen den Konsumenten statt djangoBase.

Der Wirt läuft NEBEN dem Repo (``einrichten.ps1`` kopiert diese Datei nach ``..\\djangoBase_testwirt``):
Liegt über ``BASE_DIR`` ein Git-Repo, hält ``Werkzeug.wurzel()`` das ganze djangoBase-Repo für das
Projekt. Im ersten Lauf 16.12.2026 im Repo-Ordner gab das 3 rote Prüfungen (``languageserver``,
``dokumentation``).

Bewusst leer: kein LOGGING, keine Vorlagen, kein Menü. Prüfungen dürfen nichts vom Wirt erwarten (CLAUDE.md).
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if not (BASE_DIR / "urls_host.py").is_file():
    raise RuntimeError(f"Kein Prüf-Wirt unter {BASE_DIR}: urls_host.py fehlt")
if (BASE_DIR.parent / ".git").exists():
    raise RuntimeError(
        f"{BASE_DIR} liegt in einem Git-Repo — Wirt mit testwirt\\einrichten.ps1 daneben anlegen"
    )

# Kein Geheimnis: Der Wirt läuft nur für Tests und nie als Server.
SECRET_KEY = "testwirt-ohne-geheimnis"
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "djangobase",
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

ROOT_URLCONF = "urls_host"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "djangobase.context_processors.djangobase",
            ],
        },
    },
]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "de-de"
TIME_ZONE = "Europe/Berlin"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"

# Der Wirt ist kein Konsument: Die Konformitätsprüfungen werden übersprungen, mit Grund (konform/basis.py).
DJANGOBASE_KONFORM = False
