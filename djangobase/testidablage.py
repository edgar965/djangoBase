# -*- coding: utf-8 -*-
"""Test-IDs eines Labels auf Platte — gültig, solange sich keine ``.py`` unter dem Label ändert.

ANLASS (25.12.2026, consequenter)
=================================
Edgar: „Gehe alle Seiten im UI durch und überprüfe die Ladezeit. … Die Wartezeit sollte deutlich unter einer
Sekunde sein.“ Hilfe → Tests (Reiter „Alle“) brauchte beim ersten Abruf je Prozess 1,3 bis 3,7 s: Die Suche
importiert jedes Testmodul (1,7 s im Profil, consequenter
``_wegwerf/ladezeiten/kalt__hilfe_tests__tab_Alle.txt``). Bis dahin lagen die IDs nur 10 Minuten im Speicher
des Prozesses, und consequenter startet seinen Server nach jeder Änderung neu. Danach: 0,36 und 0,38 s.

Der Schlüssel ist das Label samt Pfad, Änderungszeit und Größe jeder ``.py`` darunter. Eine neue oder
geänderte Testdatei gibt also einen neuen Schlüssel. Nicht bemerkt wird nur eine Basisklasse AUSSERHALB des
Labels, die Testmethoden hinzufügt; dann gilt die alte Liste, bis sich unter dem Label etwas ändert.
"""

import hashlib
import importlib.util
import logging
from pathlib import Path

from .umbau import ablage

__all__ = ["Testidablage"]

logger = logging.getLogger("djangobase.tests")


class Testidablage:
    BEREICH = "testids"

    @staticmethod
    def stand(label):
        """Prüfsumme über Pfad, Änderungszeit und Größe aller ``.py`` unter dem Label."""
        spec = importlib.util.find_spec(label)
        if spec is None:
            raise ModuleNotFoundError(label)
        orte = [Path(o) for o in (spec.submodule_search_locations or [])]
        dateien = sorted(p for o in orte for p in o.rglob("*.py") if "__pycache__" not in p.parts)
        if not orte and spec.origin:
            dateien = [Path(spec.origin)]
        summe = hashlib.sha1()
        for pfad in dateien:
            st = pfad.stat()
            summe.update(("%s|%d|%d\n" % (pfad, st.st_mtime_ns, st.st_size)).encode("utf-8"))
        return summe.hexdigest()

    @staticmethod
    def vollstaendig(ids):
        """Nur eine Liste ohne Importfehler gilt. ``_FailedTest`` hängt oft an der Umgebung des Prozesses
        (25.12.2026: drei Module ohne sichtbare Grafikkarte), nicht an den Dateien; die Liste wäre dann für
        alle anderen Prozesse falsch."""
        return bool(ids) and not any("_FailedTest" in str(i) for i in ids)

    @classmethod
    def holen(cls, label, suchen):
        """IDs aus der Ablage, sonst ``suchen(label)``; abgelegt wird nur eine vollständige Liste."""
        try:
            schluessel = "%s#%s" % (label, cls.stand(label))
        except Exception:  # noqa: BLE001 - ohne Stand rechnen wie vorher
            logger.info("Testidablage: kein Stand für %s", label, exc_info=True)
            return suchen(label)
        ids, _alter = ablage.lesen(cls.BEREICH, schluessel)
        if not cls.vollstaendig(ids):
            ids = suchen(label)
            if cls.vollstaendig(ids):
                ablage.schreiben(cls.BEREICH, schluessel, ids)
        return ids
