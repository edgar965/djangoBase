"""Welche Beschriftungen stehen fest im Programm? Nur die zeigt das Aktionsprotokoll (``ids``) im Klartext.

„Zug beenden“ steht in einer Vorlage, „Anna Schmidt“ nicht: Gesammelt werden die ganzen Textstücke und die
Zeichenketten aus den Vorlagen und Skripten des Projekts. Ein Text zählt nur als Ganzes, nicht Wort für
Wort. Was fehlt (etwa Beschriftungen, die erst in Python entstehen), wird eine Kennung: Im Zweifel steht
zu wenig im Protokoll, nicht zu viel.
"""

import html
import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.template.utils import get_app_template_dirs


class Wortschatz:
    #: So lang schickt der Browser eine Beschriftung höchstens (``TEXT_MAX`` in ``aktionsprotokoll.js``).
    GEKUERZT = 60
    LAENGE = 200
    #: Größere Skripte sind fremde Pakete.
    BYTES = 300_000
    #: Mehr Ziffern in einem Text können ein Geburtstag, ein Betrag oder eine Telefonnummer sein.
    ZIFFERN = 4

    KOMMENTAR = re.compile(r"<!--.*?-->|\{#.*?#\}|\{%\s*comment.*?endcomment\s*%\}|/\*.*?\*/", re.S)
    MARKE = re.compile(r"<[^<>]*>|\{%.*?%\}|\{\{.*?\}\}", re.S)
    ZITAT = re.compile(r"\"([^\"\n<>{}]{1,200})\"|'([^'\n<>{}]{1,200})'|`([^`\n<>{}]{1,200})`")
    BEIWERK = re.compile(r"\b\d{1,4}\b|[^\w\s@]")

    @classmethod
    def _kern(cls, text) -> str:
        """Ohne Zahlen, Zeichen und Symbole: „Nachrichten (3)“ und „Nachrichten“ sind dasselbe."""
        return " ".join(cls.BEIWERK.sub(" ", text).split()).casefold()

    @classmethod
    def kennt(cls, text) -> bool:
        if sum(z.isdigit() for z in text) > cls.ZIFFERN:
            return False
        kern = cls._kern(text)
        return not kern or kern in cls._bestand()

    @classmethod
    def _dateien(cls):
        ordner = {Path(d) for d in (*get_app_template_dirs("templates"), *get_app_template_dirs("static"))}
        ordner |= {Path(d) for vorlagen in settings.TEMPLATES for d in vorlagen.get("DIRS") or []}
        for eintrag in getattr(settings, "STATICFILES_DIRS", None) or []:
            ordner.add(Path(eintrag[1] if isinstance(eintrag, (list, tuple)) else eintrag))
        for wo in ordner:
            for muster in ("*.html", "*.js"):
                yield from (d for d in wo.rglob(muster) if not d.name.endswith(".min.js"))

    @classmethod
    @lru_cache(maxsize=1)
    def _bestand(cls) -> frozenset:
        kerne = set()
        for datei in cls._dateien():
            try:
                if datei.stat().st_size > cls.BYTES:
                    continue
                inhalt = cls.KOMMENTAR.sub(" ", datei.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
            stuecke = [s for treffer in cls.ZITAT.findall(inhalt) for s in treffer if s]
            if datei.suffix == ".html":
                stuecke += cls.MARKE.split(inhalt)
            for stueck in stuecke:
                text = " ".join(html.unescape(stueck).split())
                if text and len(text) <= cls.LAENGE:
                    kerne.add(cls._kern(text))
                    kerne.add(cls._kern(text[: cls.GEKUERZT]))
        return frozenset(kerne)
