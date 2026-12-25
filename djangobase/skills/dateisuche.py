# -*- coding: utf-8 -*-
"""Dateien zu einem Namensmuster — dieselbe Menge wie ``sorted(Path.rglob(muster))``, nur ohne die Ordner,
aus denen keine Datei die Filter von :meth:`Werkzeug.pfade` passieren kann.

ANLASS (25.12.2026, consequenter)
=================================
Edgar: „Gehe alle Seiten im UI durch und überprüfe die Ladezeit. … Die Wartezeit sollte deutlich unter einer
Sekunde sein.“ Hilfe → Cache brauchte 12,6 s. Gemessen (``_wegwerf/ladezeiten/cache_profil.py``): 11,3 s davon
in zwei ``rglob`` über 149.124 Ordner (``python/``, ``fremd/``, ``daten/``), für am Ende 182 Vorlagen und 82
Skripte. Die Ausschlussliste und der git-Filter sortierten erst danach aus.

Welche Ordner übersprungen werden — und warum das nichts an der Menge ändert:
- Ordnername in der Ausschlussliste: ``Pfadteile.trifft`` verwirft jede Datei darunter, weil der Name in ihren
  Pfadteilen steht.
- git kennt keine erlaubte Datei unter dem (aufgelösten) Ordner und er liegt im Repository:
  ``GitFilter.erlaubt`` verwirft jede Datei darunter.
Danach gilt für jeden Treffer derselbe Filter wie vorher. Muster mit Ordnerteil (``/``, ``**``) gehen weiter
über ``rglob``.
"""

import fnmatch
import os
from pathlib import Path

__all__ = ["Dateisuche"]


class Dateisuche:
    """Ein Lauf über einen Ordnerbaum mit Ausschlussliste und git-Filter."""

    def __init__(self, raus, git):
        self.raus = raus
        self.git = git
        self._ordner = None

    def ordner_mit_dateien(self):
        """Alle aufgelösten Ordner (als Text), unter denen git eine erlaubte Datei kennt."""
        if self._ordner is None:
            aus = set()
            for datei in self.git.erlaubte or ():
                teil = os.path.dirname(datei)
                while teil not in aus:
                    aus.add(teil)
                    oben = os.path.dirname(teil)
                    if oben == teil:
                        break
                    teil = oben
            self._ordner = aus
        return self._ordner

    def _betreten(self, pfad, name):
        if name in self.raus:
            return False
        if not self.git.aktiv:
            return True
        try:
            voll = str(pfad.resolve())
        except OSError:
            return True
        gitwurzel = str(self.git.wurzel)
        im_repo = voll == gitwurzel or voll.startswith(gitwurzel.rstrip(os.sep) + os.sep)
        return not im_repo or voll in self.ordner_mit_dateien()

    def finden(self, start, muster):
        """Treffer wie ``sorted(Path(start).rglob(muster))``, ohne die übersprungenen Ordner."""
        start = Path(start)
        if "/" in muster or "\\" in muster or "**" in muster:
            return sorted(start.rglob(muster))
        aus, stapel = [], [start]
        while stapel:
            ordner = stapel.pop()
            try:
                with os.scandir(ordner) as eintraege:
                    eintraege = list(eintraege)
            except OSError:
                continue
            for eintrag in eintraege:
                pfad = ordner / eintrag.name
                if fnmatch.fnmatch(eintrag.name, muster):
                    aus.append(pfad)
                try:
                    ist_ordner = eintrag.is_dir(follow_symlinks=False)
                except OSError:
                    ist_ordner = False
                if ist_ordner and self._betreten(pfad, eintrag.name):
                    stapel.append(pfad)
        return sorted(aus)
