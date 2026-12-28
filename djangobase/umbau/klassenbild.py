# -*- coding: utf-8 -*-
"""Das Klassenmodell als SVG — ein Klassendiagramm nach UML.

WARUM SELBST GEZEICHNET (24.08.2026)
====================================
Im Projekt liegt keine Zeichen-Bibliothek: kein Mermaid, kein d3, kein
Graphviz. Eine nachzuladen hieße, für ein Bild eine Abhängigkeit ins Haus zu
holen, die offline nicht lädt und beim nächsten Umbau gepflegt werden will.
SVG von Hand läuft ohne Netz, lässt sich vergrößern ohne zu verpixeln und mit
Rechtsklick speichern.

DIE ZEICHEN (28.12.2026, Edgar: „eine genaue Klassenstruktur nach UML")
======================================================================
    durchgezogen, hohles Dreieck    erbt von (Dreieck an der Oberklasse)
    durchgezogen, hohle Raute       hält (Raute am Halter), mit Name und Zahl
    gestrichelt, offener Pfeil      nutzt: eine Operation gibt die Klasse zurück
    unterstrichen                   gehört der Klasse statt dem Objekt
    kursiv                          abstrakt
    /name                           berechnet (``@property``)

Bis dahin war die Vererbung gestrichelt, und die Kästen kürzten Namen,
Felder und Methoden. Was in den Kästen steht, rechnet ``klassenkasten``; wo
sie stehen, ``klassenanordnung``.
"""

from html import escape

from .klassenanordnung import ERBT, HAELT, NUTZT, Klassenanordnung
from .klassenkasten import SCHRIFT, Kasten, Objekt, Wert

#: Luft am Bildrand.
RAHMEN = 24

FARBE = "var(--km-strich,#7aa2c8)"
GRUND = "var(--km-grund,#12161c)"

#: Das Zeichen am ersten Punkt einer Linie: Form, Breite, Höhe, gefüllt.
ZEICHEN = {
    ERBT: ("M1,6 L12,1 L12,11 z", 13, 12, True),
    HAELT: ("M1,5 L9,1 L17,5 L9,9 z", 18, 10, True),
    NUTZT: ("M10,1 L1,5 L10,9", 11, 10, False),
}


class Klassenbild:
    """Schreibt das SVG.

    ``wurzel`` ist der Schlüssel der Startklasse, ``steckbriefe`` liefert den
    Text beim Zeigen, ``objekte`` sind ``Objekt``-Kästen für das, was erst
    beim Laufen entsteht, ``beilage`` die Schlüssel der Klassen, aus denen
    deren Einträge bestehen.
    """

    def __init__(self, kaesten, linien, wurzel=None, steckbriefe=None, objekte=(), beilage=()):
        self.klassen = {k.schluessel: k for k in kaesten}
        self.linien = linien
        self.wurzel = wurzel if wurzel in self.klassen else next(iter(self.klassen), None)
        self.steckbriefe = steckbriefe or {}
        self.objekte = objekte
        self.beilage = beilage
        self.anordnung = None

    def anordnen(self):
        self.anordnung = Klassenanordnung(
            self.klassen, self.linien, self.wurzel, self.objekte, self.beilage
        )
        self.anordnung.rechnen(RAHMEN, RAHMEN)
        return self

    def masse(self):
        kaesten = self.anordnung.kaesten
        if not kaesten:
            return (400, 200)
        breite = max(k.x + k.breite for k in kaesten) + RAHMEN
        hoehe = max(k.y + k.hoehe for k in kaesten) + RAHMEN
        return (int(breite), int(hoehe))

    # ── Zeichnen ────────────────────────────────────────────────
    def svg(self):
        self.anordnen()
        breite, hoehe = self.masse()
        return "\n".join(
            [
                '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
                'class="km-bild" font-family="%s">' % (breite, hoehe, breite, hoehe, SCHRIFT),
                self._muster(),
                '<rect width="100%%" height="100%%" fill="%s"/>' % GRUND,
                # Linien zuerst: Sie liegen hinter den Kästen.
                *(self._strecke(s) for s in self.anordnung.strecken),
                *(self._rolle(r) for r in self.anordnung.rollen),
                *(k.svg(self._hovertext(k.inhalt), self._ist_start(k)) for k in self.anordnung.kaesten),
                "</svg>",
            ]
        )

    def _ist_start(self, kasten):
        return kasten.schluessel == self.wurzel and not kasten.nur_name

    @staticmethod
    def _muster():
        return "<defs>%s</defs>" % "".join(
            '<marker id="km-%s" viewBox="0 0 %d %d" refX="1" refY="%d" markerWidth="%d" '
            'markerHeight="%d" markerUnits="userSpaceOnUse" orient="auto"><path d="%s" fill="%s" '
            'stroke="%s" stroke-width="1.2"/></marker>'
            % (art, b, h, h // 2, b, h, form, GRUND if gefuellt else "none", FARBE)
            for art, (form, b, h, gefuellt) in ZEICHEN.items()
        )

    @staticmethod
    def _strecke(s):
        weg = "M" + " L".join("%d,%d" % (x, y) for x, y in s.punkte)
        return '<path d="%s" fill="none" stroke="%s" stroke-width="1.2"%s%s/>' % (
            weg,
            FARBE,
            ' stroke-dasharray="5 4"' if s.art == NUTZT else "",
            ' marker-start="url(#km-%s)"' % s.art if s.zeichen else "",
        )

    @staticmethod
    def _rolle(r):
        art = 'font-size="10" fill="var(--km-matt,#8b98a5)"'
        name = '<text x="%d" y="%d" %s>%s</text>' % (r.x, r.y, art, escape(r.name))
        viel = '<text x="%d" y="%d" text-anchor="end" %s>%s</text>' % (r.rechts, r.y, art, escape(r.viel))
        return name + (viel if r.viel else "")

    def _hovertext(self, klasse):
        """Was beim Zeigen erscheint — beide Richtungen der Beziehung.

        DIE ANSAGE (Edgar, 24.08.2026)
        ==============================
            „kannst du bei den Klassen im Hover und bei Klick darauf (Popup)
             eigenschaften zeigen, wie: Von wem genutzt, und welche
             Unterklassen (als Instanzen) als Member"

        WER eine Klasse hält, ist im Bild oft gar nicht zu sehen, weil der
        Halter außerhalb des gezeigten Ausschnitts liegt.
        """
        if isinstance(klasse, Objekt):
            return escape("%s : %s, gebaut von %s" % (klasse.name, klasse.klasse, klasse.von))
        s = self.steckbriefe.get(klasse.schluessel)
        zeilen = ["%s   (%s:%d)" % (klasse.name, klasse.datei, klasse.zeile)]
        if not s:
            return escape(chr(10).join(zeilen))
        genutzt = ["%s.%s" % (g["von"], g["feld"]) for g in s["genutzt_von"]]
        zeilen.append("genutzt von: " + (self._liste(genutzt) or "niemandem"))
        for titel, namen in (
            ("hält", ["%s = %s (%s)" % (h["feld"], h["klasse"], h["viel"]) for h in s["haelt"]]),
            ("beerbt von", s["beerbt_von"]),
            ("erbt von", s["basen"]),
        ):
            if namen:
                zeilen.append("%s: %s" % (titel, self._liste(namen)))
        zeilen.append("%d Attribute, %d Operationen" % (len(klasse.attribute), len(klasse.operationen)))
        return escape(chr(10).join(zeilen))

    @staticmethod
    def _liste(namen, hoechstens=6):
        rest = len(namen) - hoechstens
        return ", ".join(namen[:hoechstens]) + (" und %d weitere" % rest if rest > 0 else "")


__all__ = ["Klassenbild", "Kasten", "Objekt", "Wert"]
