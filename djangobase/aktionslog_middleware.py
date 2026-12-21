"""Hängt ``aktionsprotokoll.js`` in jede HTML-Seite, auch in Projekte mit eigener Basis-Vorlage.

In der Kette steht sie nur, wenn ``DJANGOBASE["aktionslog"]`` gesetzt ist (``Aktionslog.einschalten``).
"""

import re

from django.urls import reverse
from django.utils.html import escape

from .aktionslog import Aktionslog
from .aufzeichnung_middleware import AufzeichnungMiddleware
from .middleware_basis import ZweiwegMiddleware


class AktionslogMiddleware(ZweiwegMiddleware):
    BODY_ENDE = re.compile(rb"</body\s*>", re.IGNORECASE)
    #: ``request.user`` fragt die Datenbank (``aktionslog_konten``).
    braucht_faden = True

    def nachbereiten(self, request, antwort):
        if getattr(antwort, "streaming", False) or "text/html" not in (antwort.get("Content-Type") or ""):
            return
        inhalt = antwort.content
        treffer = list(self.BODY_ENDE.finditer(inhalt))
        if not treffer or b"data-djb-aktionslog" in inhalt:
            return  # nachgeladenes Stück einer Seite, oder das Skript ist schon da
        if not Aktionslog.fuer(request):
            return
        stelle = treffer[-1].start()
        antwort.content = inhalt[:stelle] + self.schnipsel() + inhalt[stelle:]
        if antwort.has_header("Content-Length"):
            antwort["Content-Length"] = str(len(antwort.content))

    @staticmethod
    def schnipsel() -> bytes:
        from .statik import Statik

        pfad = AufzeichnungMiddleware._modulpfad("aktionsprotokoll.js", Statik.kennung())
        ziel = escape(reverse("djangobase:logs_aktion"))
        inhalte = "ja" if Aktionslog.inhalte() else "nein"
        werte = f'data-djb-aktionslog="{ziel}" data-djb-inhalte="{inhalte}"'
        if Aktionslog.ids():
            werte += ' data-djb-ids="ja"'
        return f'\n<script type="module" src="{pfad}" {werte}></script>\n'.encode()
