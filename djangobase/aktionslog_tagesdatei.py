"""``client.log`` für jeden Tag, nach 14 Tagen gelöscht: das Protokoll aller Besucher (Modus ``ids``).

Die Datenschutzerklärung von StayNestor nennt 14 Tage für Server-Protokolle. ``TimedRotatingFileHandler``
taugt hier nicht: Mehrere gunicorn-Prozesse schreiben in dieselbe Datei, und beim Tageswechsel überschriebe
der zweite die eben abgelegte des ersten. Nur für Linux, unter Windows lässt sich eine offene Datei nicht
umbenennen.
"""

import os
from datetime import date
from logging.handlers import WatchedFileHandler
from pathlib import Path


class Tagesdatei(WatchedFileHandler):
    TAGE = 14
    #: Je Tag. Jeder Besucher kann hierher schreiben, die Platte darf davon nicht volllaufen.
    BYTES = 20 * 1024 * 1024

    def __init__(self, pfad):
        super().__init__(pfad, encoding="utf-8", delay=True)
        self.tag = None

    def emit(self, record):
        heute = date.today()
        if heute != self.tag:
            self.tag = heute
            self.ablegen(heute)
            self.loeschen(heute)
        try:
            voll = os.path.getsize(self.baseFilename) >= self.BYTES
        except OSError:
            voll = False
        if not voll:
            super().emit(record)  # öffnet neu, wenn ein anderer Prozess die Datei abgelegt hat

    def ablegen(self, heute):
        """``client.log`` von gestern → ``client.log.2026-12-20``. Schon geschehen: ``link`` scheitert."""
        pfad = Path(self.baseFilename)
        try:
            tag = date.fromtimestamp(pfad.stat().st_mtime)
            if tag < heute:
                os.link(pfad, f"{pfad}.{tag.isoformat()}")
                pfad.unlink()
        except OSError:
            pass

    def loeschen(self, heute):
        pfad = Path(self.baseFilename)
        for alt in pfad.parent.glob(f"{pfad.name}.*"):
            try:
                if (heute - date.fromisoformat(alt.name[len(pfad.name) + 1 :])).days >= self.TAGE:
                    alt.unlink()
            except (ValueError, OSError):
                continue  # keine Tagesdatei, oder ein anderer Prozess war schneller
