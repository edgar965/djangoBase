# -*- coding: utf-8 -*-
"""Die Beilage: woraus die Werte in den Objekten bestehen, unter der Startklasse.

WOZU (Edgar, 28.12.2026)
========================
    „Du hattest doch eine Regel als eigene Klasse gemacht, mit Impact und
     vielen anderen zusätzlichen Attributen. Wo sehe ich die?"

Rechts hängen Objekte mit vielen Einträgen (``Objekt.werte``). Die Klasse
dieser Einträge stand bis dahin ganz rechts, weit außerhalb der Sicht. Unter
der Startklasse ist neben den langen Kästen Platz: Dort steht sie jetzt, und
darunter eingerückt, was sie selbst hält oder liefert.

    ┌ Start ────┐ ┈┈> ┌ Objekt ─────┐
    └───────────┘     │ Einträge    │
      ┌ Klasse ┐ <─◆──│             │
      └◆┬──────┘      └─────────────┘
        └─ ┌ Teil ┐
           └──────┘
"""

from .klassenkasten import Kasten


class Klassenbeilage:
    """``klassen``: die Klasse der Einträge zuerst, dann ihre Teile."""

    EINZUG = 40
    ABSTAND = 34
    LUFT = 22
    ANSATZ_X, ANSATZ_Y = 20, 14
    ZEICHEN = 6.2

    def __init__(self, klassen, linien):
        kopf = klassen[0]
        self.kasten = Kasten(kopf)
        self.teile = []
        for klasse in klassen[1:]:
            rollen = [z for z in linien if (z.von, z.nach) == (kopf.schluessel, klasse.schluessel)]
            self.teile.append((Kasten(klasse), rollen[0] if rollen else None))
        laengste = max((len(z.name) + len(z.vielfachheit) + 2 for _k, z in self.teile if z), default=0)
        self.gasse = self.ANSATZ_X + laengste * self.ZEICHEN + 24
        self.breite = self.EINZUG + max(
            [self.kasten.breite, *(self.gasse + k.breite for k, _z in self.teile)]
        )
        self.hoehe = self.ABSTAND + sum(k.hoehe + self.LUFT for k in self.kaesten) - self.LUFT

    @property
    def kaesten(self):
        return [self.kasten, *(k for k, _z in self.teile)]

    def setzen(self, bild, x, y):
        """Unter (x, y), der linken unteren Ecke der Startklasse; ``bild``: die ``Klassenanordnung``."""
        kopf = self.kasten
        kopf.x, kopf.y = x + self.EINZUG, y + self.ABSTAND
        ky = kopf.y + kopf.hoehe + self.LUFT
        for nr, (kasten, linie) in enumerate(self.teile):
            kasten.x, kasten.y = kopf.x + self.gasse, ky
            ky += kasten.hoehe + self.LUFT
            if linie:
                # Jede Linie hat ihre eigene Spur: die oberste liegt am weitesten rechts.
                spur = kopf.x + self.ANSATZ_X - 8 + 8 * (len(self.teile) - 1 - nr)
                self._linie(bild, linie, kasten, spur)
        bild.kaesten += self.kaesten

    def _linie(self, bild, linie, kasten, spur):
        stelle = kasten.y + self.ANSATZ_Y
        punkte = [(spur, self.kasten.y + self.kasten.hoehe), (spur, stelle), (kasten.x, stelle)]
        haelt = linie.art == bild.HAELT
        bild.strecke(punkte if haelt else punkte[::-1], linie.art)
        bild.rolle(
            self.kasten.x + self.ANSATZ_X + 14, stelle - 4, kasten.x - 6, linie.name, linie.vielfachheit
        )

    def anbinden(self, bild, objekte, gasse):
        """Von den Objekten zur Klasse ihrer Einträge, die Raute am Objekt.

        ``gasse``: x der freien Spur. Nur die Objekte der ersten Spalte: Zu
        den übrigen liefe die Linie quer durch deren Kästen.
        """
        if not objekte:
            return
        nach, rechts = self.kasten.y + self.ANSATZ_Y, self.kasten.x + self.kasten.breite
        for objekt in objekte:
            if objekt.x != objekte[0].x:
                continue
            von = objekt.y + objekt.wertehoehe + self.ANSATZ_Y
            bild.strecke([(objekt.x, von), (gasse, von), (gasse, nach), (rechts, nach)], bild.HAELT)
            bild.rolle(gasse + 15, von - 6, objekt.x - 6, objekt.inhalt.feld, "*")


__all__ = ["Klassenbeilage"]
