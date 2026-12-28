# -*- coding: utf-8 -*-
"""Ein fester Ausschnitt des Klassenmodells als eigene Seite eines Projekts.

WOZU (Edgar, 28.12.2026)
========================
    „Mache unter Architektur ein Untermenü mit dem Namen KI."
    „Wenn Django Base so schlecht ist, dann passe Django Base an. Baue dir
     nichts Eigenes."

Das Werkzeug „Klassenmodell" merkt sich eine einzige letzte Ansicht für
alle. Eine Seite wie „Architektur · KI" braucht dagegen immer denselben
Anfang. Ein Projekt schreibt dafür nur::

    class ArchitekturKi(KlassenbildView):
        titel, aktiv = "KI", "hilfe_architektur_ki"
        start = "Minischach"

Was eine Klasse erst beim Laufen baut, liefert ``objekte``; ``beilage`` nennt
die Klassen, aus denen deren Einträge bestehen (siehe ``Klassenbaum``).

Eingelesen, gezeichnet und dargestellt wird wie im Werkzeug, mit derselben
Vorlage. Startklasse und Schritte stehen in der Adresse (``?start=…``), damit
sich eine Ansicht verlinken lässt.
"""

from urllib.parse import urlencode

from django.http import HttpResponseRedirect

from .klassenbaum import Modellspeicher
from .klassenmodell import KlassenmodellView


class KlassenbildView(KlassenmodellView):
    #: Überschrift und Menüpunkt der Seite.
    titel = "Klassenbild"
    aktiv = ""
    #: Welcher Teil des Projekts eingelesen wird; leer ist das ganze.
    bereich = ""
    #: Startklasse und Schritte ohne Angabe in der Adresse.
    start = ""
    tiefe = 1

    def startklassen(self):
        """Die Klassen für die Knöpfe über dem Bild.

        Gibt es den Namen mehrmals im Projekt: ``Name@Datei``; auf dem Knopf
        steht nur der Name.
        """
        return []

    def get(self, request):
        daten = {
            "bereich": self.bereich,
            "start": request.GET.get("start") or self.start,
            "tiefe": request.GET.get("tiefe") or self.tiefe,
        }
        # Gerechnet wird auch ohne Knopf: Die Seite zeigt immer dasselbe
        # Bild, leer nützt sie niemandem. Der Durchgang läuft nur beim ersten
        # Mal, danach liegt er in der Ablage.
        return self._zeigen(request, daten, rechnen=True)

    def post(self, request):
        if request.POST.get("neu"):
            Modellspeicher.holen(self._wurzel(self.bereich), neu=True)
        angaben = {k: request.POST[k] for k in ("start", "tiefe") if request.POST.get(k)}
        return HttpResponseRedirect("?" + urlencode(angaben))

    def _seite(self, request, **zusatz):
        startnamen = zusatz.pop("startnamen", ())
        knoepfe = [
            {"name": n, "titel": n.partition("@")[0], "aktiv": n in startnamen}
            for n in self.startklassen()
        ]
        fest = {
            "titel": self.titel,
            "aktiv": self.aktiv,
            "nur_bild": True,
            "startknoepfe": knoepfe,
            "reiter_liste": [],
            "aeste": [],
            "bereiche": [],
        }
        return super()._seite(request, **{**zusatz, **fest})


__all__ = ["KlassenbildView"]
