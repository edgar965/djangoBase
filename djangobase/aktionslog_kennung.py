"""Personendaten im Aktionsprotokoll als Kennungen: ``DJANGOBASE["aktionslog"] = "ids"``.

Edgar, 21.12.2026: „Kannst du das Logging für alle einschalten und die Personendaten irgendwie
verschlüsseln als IDs?“ Ersetzt wird auf dem Server, bevor eine Zeile geschrieben wird; was der Browser
schickt, gilt als unbekannt.

    U-3f9a1c07be   ein Konto      „gast“: nicht angemeldet
    T-81c2d40e6a   ein Text oder ein Stück Adresse

Dieselbe Person und derselbe Text bekommen immer dieselbe Kennung (HMAC-SHA256 mit ``SECRET_KEY``). Ohne den
Schlüssel lässt sie sich nicht zurückrechnen; wer ihn hat, kann die Kennung eines Kontos nachrechnen. Das ist
pseudonym, nicht anonym.
"""

import re
from urllib.parse import unquote

from django.conf import settings
from django.urls import Resolver404, resolve
from django.utils.crypto import salted_hmac

from .aktionslog_wortschatz import Wortschatz


class Kennungen:
    SALZ = "djangobase.aktionslog"
    GAST = "gast"
    #: Was der Browser als Text („…“) oder als Adresse (⟦…⟧) schickt. Abgeschnittene Enden zählen mit.
    TEXT = re.compile(r"„([^“]*)(?:“|$)")
    ADRESSE = re.compile(r"⟦([^⟧]*)(?:⟧|$)")
    #: Zahlen (Nummern von Datensätzen) und Tage in einer Adresse bleiben stehen.
    HARMLOS = re.compile(r"\d{1,8}|\d{4}-\d\d-\d\d")
    #: Was auch außerhalb davon nicht stehen bleibt: Mail, UUID, IBAN, Zugangsschlüssel, Telefonnummer.
    MUSTER = re.compile(
        r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
        r"|[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}"
        r"|\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,}(?: ?[A-Z0-9]{1,3})?\b"
        r"|(?=[A-Za-z]*\d)(?=\d*[A-Za-z])[A-Za-z0-9]{16,}"
        r"|(?<![TU]-)(?<!\w)(?!\d{4}-\d\d-\d\d(?!\d))\+?\(?\d[\d /()-]{7,}\d"
    )

    @classmethod
    def _kennung(cls, art, wert) -> str:
        return f"{art}-{salted_hmac(cls.SALZ, f'{art}:{wert}', algorithm='sha256').hexdigest()[:10]}"

    @classmethod
    def konto(cls, benutzer) -> str:
        if benutzer is None or not benutzer.is_authenticated:
            return cls.GAST
        return cls._kennung("U", benutzer.pk)

    @classmethod
    def anfrage(cls, request) -> str:
        """Wer schickt? Ohne Sitzung nicht erst in der Datenbank nachsehen."""
        if request is None or settings.SESSION_COOKIE_NAME not in request.COOKIES:
            return cls.GAST
        return cls.konto(getattr(request, "user", None))

    @classmethod
    def text(cls, text) -> str:
        """Beschriftungen aus den Vorlagen bleiben lesbar, alles andere (Namen, Notizen) wird eine Kennung."""
        text = " ".join(text.split())
        return text if Wortschatz.kennt(text) else cls._kennung("T", text.casefold())

    @classmethod
    def pfad(cls, pfad) -> str:
        """``/m/mueller/gaeste/17/`` → ``/m/T-81c2d40e6a/gaeste/17/``: Was fest ist, weiß ``urls.py``."""
        pfad = unquote(re.split(r"[?#]", pfad)[0])
        if pfad.startswith((settings.STATIC_URL or "/static/", "/statik/")):
            return pfad
        try:
            treffer = resolve(pfad)
        except (Resolver404, ValueError):
            return cls._kennung("T", pfad)
        werte = [str(w) for w in (*treffer.args, *treffer.kwargs.values()) if w not in (None, "")]
        stuecke = {teil.casefold() for w in werte for teil in w.split("/") if teil}
        offen = {teil for teil in stuecke if not cls.HARMLOS.fullmatch(teil)}
        teile = pfad.split("/")
        for i, teil in enumerate(teile):
            klein = teil.casefold()
            drin = {w for w in offen if w == klein or (len(w) > 2 and w in klein)}
            if drin and not cls.HARMLOS.fullmatch(teil):
                teile[i] = cls.text(teil)
        return "/".join(teile)

    @classmethod
    def reinigen(cls, zeile) -> str:
        """Eine Meldung aus dem Browser, ohne Personendaten."""
        zeile = cls.ADRESSE.sub(lambda m: cls.pfad(m[1]), zeile)
        zeile = cls.TEXT.sub(lambda m: f"„{cls.text(m[1])}“", zeile)
        return cls.MUSTER.sub(lambda m: cls._kennung("T", m[0].casefold()), zeile)
