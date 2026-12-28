# -*- coding: utf-8 -*-
"""Das Klassenbild einer Seite: einlesen, Ausschnitt wählen, zeichnen.

Herausgelöst aus ``views/klassenmodell.py`` (28.12.2026), weil das Bild jetzt
an zwei Stellen gebraucht wird: im Werkzeug „Klassenmodell" mit seinen sieben
Reitern und auf Seiten eines Projekts, die einen festen Ausschnitt zeigen
(``KlassenbildView``). Edgar dazu: „Baue dir nichts Eigenes."
"""

from ..umbau import (
    klassenglieder as klassenglieder_modul,
    klassenmodell as klassenmodell_modul,
    klassenumfeld as klassenumfeld_modul,
)
from ..umbau.ablage import Speicher
from ..umbau.klassenbild import Klassenbild
from ..umbau.klassenmodell import Klassenmodell

#: Vorgabe fuer die Nachbarschaft. Zwei Schritte zeigen die Wurzel, was sie
#: haelt, und was DIESE halten — bei drei wird es eine Tapete.
TIEFE_VORGABE = 2

#: Alles, was beim Einlesen mitredet. Ändert sich eines davon, gilt keine
#: Ablage mehr, die daraus gebaut ist.
EINLESER = (klassenmodell_modul, klassenglieder_modul, klassenumfeld_modul)


class Modellspeicher(Speicher):
    """Hält das eingelesene Modell, bis jemand ausdruecklich neu liest.

    DIE ANSAGE (Edgar, 24.08.2026)
    ==============================
        „mach auch einen Refresh button, damit der nicht alles neu
         durchgeht?"

    Berechtigt: Der Durchgang liest jede ``.py`` des Projekts — bei
    CamTrack 1021 Klassen.

    UND EINE ZWEITE (24.08.2026)
    ============================
        „cache die Ergebnisse des letzten Laufs"

    Vorher lag alles nur im Arbeitsspeicher des Web-Dienstes. Der wird
    nach jeder Änderung neu gestartet (Daphne lädt nicht nach), und
    danach stand die Seite wieder leer da. Jetzt liegt das Ergebnis unter
    ``BASE_DIR/.cache/umbau/`` und ueberlebt den Neustart — siehe
    ``djangobase/umbau/ablage.py``.
    """

    bereich = "klassenmodell"
    #: Aendert sich die Auswertung, gilt das alte Ergebnis nicht mehr.
    #: Am 02.09.2026 hat genau das gefehlt: Der Filter bekam die
    #: virtuellen Umgebungen dazu, und die Seite zeigte trotzdem weiter
    #: die Zahlen mit dem Fremdcode darin.
    quellen = EINLESER

    @staticmethod
    def bauen(wurzel):
        return Klassenmodell(wurzel).lesen()


class Klassenbaum:
    """Mixin: baut aus dem Formular die Seite mit dem Bild.

    Erwartet von der Ansicht ``_aus_speicher``, ``_leerer_reiter`` und
    ``_seite``.
    """

    #: Diese Angaben ersetzt im Fenster die volle Liste der Mitglieder.
    KURZFORM = ("felder", "methoden")

    def objekte(self, modell, start):
        """``[Objekt, …]`` — was erst beim Laufen entsteht. Hier nichts."""
        return []

    #: Klassen, aus denen die Einträge der Objekte bestehen: Name oder
    #: ``Name@Datei``, die Klasse der Einträge zuerst. Sie stehen unter der
    #: Startklasse, sobald sie Objekte hat.
    beilage = ()

    @staticmethod
    def _werte(modell, objekte):
        """``{Schlüssel: {text, klasse, attribute}}`` für die Fenster der Einträge."""
        aus = {}
        for objekt in objekte:
            for schluessel, wert in objekt.eintraege():
                klasse = modell.klasse(wert.klasse) if wert.klasse else None
                aus[schluessel] = {
                    "text": wert.text,
                    "klasse": klasse.schluessel if klasse else "",
                    "attribute": wert.attribute,
                }
        return aus

    def _baum(self, request, daten, wurzel, neu, rechnen):
        modell, alter = self._aus_speicher(Modellspeicher, wurzel, neu, rechnen)
        if modell is None:
            return self._leerer_reiter(request, "baum", daten)
        start = (daten.get("start") or "").strip() or None
        tiefe = self._tiefe(daten.get("tiefe"))
        gewaehlt = start or modell.dickster_ast()
        steckbriefe = self._steckbriefe(modell)
        klasse = modell.klasse(gewaehlt) if gewaehlt else None
        wurzelklasse = klasse.schluessel if klasse else None
        objekte = self.objekte(modell, wurzelklasse) if klasse else ()
        dazu = [k.schluessel for k in map(modell.klasse, self.beilage) if k] if objekte else []
        kaesten, linien = modell.nachbarschaft(start, tiefe, objekte, dazu)
        bild = Klassenbild(kaesten, linien, wurzelklasse, steckbriefe, objekte, dazu)
        return self._seite(
            request,
            bild=bild.svg() if kaesten else "",
            # Das Woerterbuch selbst, NICHT als Zeichenkette: `json_script`
            # kodiert noch einmal, und `JSON.parse` liefert dann eine
            # Zeichenkette statt eines Objekts. Das Popup blieb still leer.
            steckbriefe_json=steckbriefe,
            werte_json=self._werte(modell, objekte),
            kennzahlen=modell.kennzahlen(),
            gewaehlt=gewaehlt,
            startnamen=(gewaehlt, klasse.schluessel, klasse.adresse) if klasse else (gewaehlt,),
            tiefe=tiefe,
            bereich=daten.get("bereich", ""),
            gezeigt=len(kaesten),
            aeste=self._aeste(modell),
            # Alle Klassen, nach Verzeichnis gebuendelt — sonst nennt die
            # Seite eine Zahl, zu der es keinen Weg gibt.
            bereiche_klassen=modell.nach_bereich(),
            # Zwei Ebenen: Rolle im Projekt, darunter das Verzeichnis.
            rollen=modell.nach_rolle(),
            gesamt=len(modell.alle()),
            klassen_gesamt=len(modell.klassen),
            alter=int(alter) if alter is not None else None,
            leer=not kaesten and bool(start),
            reiter="baum",
        )

    @staticmethod
    def _tiefe(angabe):
        try:
            return max(1, min(4, int(angabe or TIEFE_VORGABE)))
        except (TypeError, ValueError):
            return TIEFE_VORGABE

    @classmethod
    def _steckbriefe(cls, modell):
        """Steckbriefe für ALLES, was auf der Seite steht.

        Bis zum 24.08.2026 gab es sie nur für die Kästen im Bild, mit der
        Begründung „alle 1004 wären ein Megabyte JSON". Gemeldet: „ich hatte
        dir aufgegeben, bei jedem Klassen-Eintrag einen Popup zu machen mit
        den Infos … warum fehlt das???" Wer einen Knopf der Liste anklickte,
        bekam nichts. Nachgemessen waren es 430 KB; mit allen Mitgliedern
        sind es bei consequenter (1.633 Klassen) 1,1 MB (28.12.2026).
        """
        voll = modell.steckbriefe(k.schluessel for k in modell.alle())
        return {
            name: {feld: wert for feld, wert in s.items() if feld not in cls.KURZFORM}
            for name, s in voll.items()
        }

    @staticmethod
    def _aeste(modell, wie_viele=12):
        """Die dicksten Aeste als Vorschlagsliste — Wer hält wie viele?"""
        gezaehlt = []
        for k in modell.klassen.values():
            # Tests halten oft genau ein Objekt und fuellten die Liste auf
            # zwoelf auf — dabei gibt es nur sechs echte Aeste. Ein Test
            # RUFT das Programm, er ist nicht Teil seines Modells.
            if k.ist_test:
                continue
            eigene = {z for _f, z, _v in k.haelt if z in modell.klassen}
            if len(eigene) > 1:
                gezaehlt.append((len(eigene), k.name))
        gezaehlt.sort(reverse=True)
        return [{"name": n, "zahl": z} for z, n in gezaehlt[:wie_viele]]


__all__ = ["Klassenbaum", "Modellspeicher", "EINLESER", "TIEFE_VORGABE"]
