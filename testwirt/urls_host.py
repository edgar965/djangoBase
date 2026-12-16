"""Adressen des Prüf-Wirts: die djangoBase-Seiten unter ``hilfe/`` und die Fassungsstatik.

Ohne die Fassungsstatik meldet ``cachekonzept`` den Wirt im Leeren (doku/claude_vollfassung.md).
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("hilfe/", include("djangobase.urls")),
    path("", include("djangobase.fassungsstatik")),
]
