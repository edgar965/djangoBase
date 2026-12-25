"""Was der Benutzer im Browser tut, als Zeilen im Serverprotokoll (``logs/client.log``).

Edgar, 21.12.2026: „Da ist alles in Logs, was der User macht. Alles im Log auf dem Server.“ Der Browser
sammelt (``static/djangobase/js/aktionsprotokoll.js``) und schickt Pakete an ``<hilfe>/logs/aktion/``.

Ein Schalter je Projekt: ``DJANGOBASE["aktionslog"]`` (``doku/aktionslog.md``). Alles Übrige hängt sich beim
Start selbst ein. Eine ältere djangoBase-Kopie auf einem Server kennt den Schlüssel nicht und läuft weiter;
ein Eintrag in ``MIDDLEWARE`` oder ein neuer Parameter in ``dblog.config`` ließe sie dort nicht mehr starten.
"""

import logging
import os
import re
from pathlib import Path

from django.conf import settings
from django.utils.module_loading import import_string

MIDDLEWARE = "djangobase.aktionslog_middleware.AktionslogMiddleware"
LOGGER = "djangobase.client"
#: Letztes Stück der Adresse, an die der Browser schickt.
ADRESSE = "logs/aktion/"


class Aktionslog:
    DATEI = "client.log"
    BYTES = 10 * 1024 * 1024
    #: Schlüssel und Titel unter Hilfe → Logs.
    QUELLE = ("client", "Browser (was auf den Seiten bedient wird)")
    #: Mehr nimmt eine Anfrage nicht an; der Browser schickt höchstens 100 je Paket.
    EINTRAEGE = 200
    #: Zeichen je Meldung. Reicht für eine ganze Spielstellung als JSON.
    DETAIL = 6000
    #: Mit Kennungen (``ids``) kann jeder Besucher schreiben, da reicht weniger.
    DETAIL_IDS = 500
    #: Älter als das: Die Zeile sagt, wie lange die Meldung unterwegs war (Server war weg).
    SPAET_MS = 3000
    STUFEN = {"error": logging.ERROR, "fehler": logging.ERROR}
    STUFEN |= dict.fromkeys(("warning", "warn", "warnung"), logging.WARNING)
    #: Browser und Version aus dem Kopf ``User-Agent``, den der Browser ohnehin mitschickt. Bis 22.12.2026
    #: las das Skript ``navigator.userAgent``; das ist nach § 25 TDDDG ein Zugriff auf das Endgerät (DSK,
    #: Orientierungshilfe Digitale Dienste, Rn. 24). Dieselben Muster wie damals im Skript: Opera, Edge,
    #: Firefox vor Chrome.
    BROWSER = (re.compile(r"(OPR|Edg|Firefox)/[\d.]+"), re.compile(r"Chrome/[\d.]+"))

    # --- Einschalten

    @staticmethod
    def _schalter(name):
        return (getattr(settings, "DJANGOBASE", None) or {}).get(name)

    @classmethod
    def wahl(cls):
        """``False``: aus. ``True``: alles. ``"ids"``: ohne Werte, Personendaten als Kennungen.
        Jeder andere Wert (``"ohne_inhalte"``): ohne eingegebene Werte."""
        return cls._schalter("aktionslog") or False

    @classmethod
    def fuer(cls, request) -> bool:
        """Wird diese Anfrage protokolliert? Mit ``aktionslog_konten`` nur die der genannten Benutzernamen;
        eine leere Liste heißt: niemand."""
        konten = cls._schalter("aktionslog_konten")
        if not cls.wahl() or konten is None:
            return bool(cls.wahl())
        # Ohne Sitzung nicht erst nachsehen: ``request.user`` kostet eine Abfrage und setzt „Vary: Cookie“.
        if settings.SESSION_COOKIE_NAME not in request.COOKIES:
            return False
        benutzer = getattr(request, "user", None)
        return bool(benutzer and benutzer.is_authenticated and benutzer.get_username() in konten)

    @classmethod
    def inhalte(cls) -> bool:
        return cls.wahl() is True

    @classmethod
    def ids(cls) -> bool:
        return cls.wahl() == "ids"

    @classmethod
    def einschalten(cls):
        """Aus ``DjangoBaseConfig.ready()``: Middleware, ``client.log`` und die Ruhe in ``django.log``."""
        if not cls.wahl():
            return
        kette = list(getattr(settings, "MIDDLEWARE", None) or [])
        if MIDDLEWARE not in kette:
            settings.MIDDLEWARE = [*kette, MIDDLEWARE]
        log = logging.getLogger(LOGGER)
        if not log.handlers:
            log.setLevel(logging.INFO)
            log.propagate = False
            log.addHandler(cls._datei_handler())
            for handler in logging.getLogger().handlers:
                # Fehler aus dem Browser auch in ``error.log``, aber nicht die fremder Besucher
                if handler.get_name() == "error_file" and not cls.ids():
                    log.addHandler(handler)
        logging.getLogger("django.server").addFilter(OhneAktionslog())

    @classmethod
    def pfad(cls) -> Path:
        """Neben ``django.log``; ohne diesen Handler im ``log_verzeichnis``."""
        handler = (getattr(settings, "LOGGING", None) or {}).get("handlers") or {}
        datei = (handler.get("django_file") or {}).get("filename")
        if datei:
            return Path(str(datei)).with_name(cls.DATEI)
        from .conf import conf

        return Path(conf()["log_verzeichnis"]) / cls.DATEI

    @classmethod
    def _datei_handler(cls) -> logging.Handler:
        from . import logging as dblog

        if cls.ids() and os.name != "nt":
            from .aktionslog_tagesdatei import Tagesdatei

            handler = Tagesdatei(str(cls.pfad()))
        else:
            klasse = import_string(dblog.handler_class())
            handler = klasse(str(cls.pfad()), maxBytes=cls.BYTES, backupCount=5, encoding="utf-8", delay=True)
        zeile = "{asctime} [{levelname}] {name}: {message}"  # wie „voll“ in ``dblog.config``
        handler.setFormatter(logging.Formatter(zeile, "%Y-%m-%d %H:%M:%S", style="{"))
        return handler

    @classmethod
    def quellen(cls, quellen: list) -> list:
        """Die Quellen der Seite Logs, dazu ``client.log``, wenn das Projekt sie nicht selbst nennt."""
        genannt = [str(name) for quelle in quellen for name in quelle[2:] if name]
        if not cls.wahl() or any(name.endswith(cls.DATEI) for name in genannt):
            return quellen
        return [*quellen, (*cls.QUELLE, str(cls.pfad()), None)]

    # --- Schreiben

    @staticmethod
    def zeile(text, laenge) -> str:
        """Eine Meldung bleibt eine Zeile: Ein Umbruch könnte sonst eine fremde Protokollzeile vortäuschen."""
        return " ".join(str(text if text is not None else "").split())[:laenge]

    @classmethod
    def browser(cls, request) -> str:
        """``Chrome/131.0.0.0`` und ähnlich aus dem Kopf der Anfrage, sonst „Browser unbekannt“."""
        kopf = request.META.get("HTTP_USER_AGENT", "") if request is not None else ""
        treffer = next((t for muster in cls.BROWSER if (t := muster.search(kopf))), None)
        return treffer[0] if treffer else "Browser unbekannt"

    @classmethod
    def schreiben(cls, daten: dict, request=None) -> int:
        """``{seite, tab, eintraege: [{aktion, detail, stufe, alter_ms}]}`` → Zahl der Zeilen."""
        eintraege = daten.get("eintraege") if isinstance(daten, dict) else None
        if not isinstance(eintraege, list):
            raise ValueError("„eintraege“ fehlt.")
        log = logging.getLogger(LOGGER)
        laenge, sauber = cls.DETAIL, str
        wo = f"[{cls.zeile(daten.get('seite'), 120)}] [{cls.zeile(daten.get('tab'), 8)}]"
        if cls.ids():
            from .aktionslog_kennung import Kennungen

            laenge, sauber = cls.DETAIL_IDS, Kennungen.reinigen
            seite = sauber(Kennungen.pfad(cls.zeile(daten.get("seite"), 300)))[:120]
            wo = f"[{seite}] [{cls.zeile(daten.get('tab'), 4)}] [{Kennungen.anfrage(request)}]"
        gut = [e for e in eintraege[: cls.EINTRAEGE] if isinstance(e, dict)]
        for e in gut:
            text = f"{wo} {sauber(cls.zeile(e.get('aktion'), 40)) or '?'}"
            detail = e.get("detail")
            if e.get("aktion") == "seite_offen":
                detail = f"{detail} · {cls.browser(request)}"
            detail = sauber(cls.zeile(detail, laenge))
            if detail:
                text += f" - {detail}"
            alter = e.get("alter_ms")
            if isinstance(alter, (int, float)) and alter > cls.SPAET_MS:
                text += f" (vor {alter / 1000:.0f} s)"
            log.log(cls.STUFEN.get(str(e.get("stufe")).lower(), logging.INFO), "%s", text)
        return len(gut)


class OhneAktionslog(logging.Filter):
    """Hält die Anfragen des Aktionsprotokolls selbst aus dem Serverprotokoll: eine je Sekunde Bedienung."""

    def filter(self, record):
        return record.levelno >= logging.WARNING or ADRESSE not in record.getMessage()
