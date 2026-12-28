# -*- coding: utf-8 -*-
"""Ein Kasten im Klassenbild: die drei Fächer aus UML, nichts gekürzt.

Bis zum 28.12.2026 zeigte ein Kasten höchstens fünf Felder und vier Methoden,
jede Zeile nach 30 Zeichen abgeschnitten. Edgar dazu: „Ich brauche die
genauen Member-Namen." Seitdem richtet sich die Breite nach dem Text. Lange
Parameterlisten brechen um, statt zu verschwinden.

Gerechnet wird mit fester Zeichenbreite, deshalb steht der Text in einer
Schrift mit gleich breiten Zeichen: So stimmt die Breite, ohne dass ein
Browser sie messen muss.
"""

from html import escape
from textwrap import wrap

#: Breite eines Zeichens bei 11 und bei 13 Punkt (fett), großzügig genug für
#: Consolas, Menlo und DejaVu Sans Mono.
ZEICHEN = 6.7
ZEICHEN_NAME = 8.0
ZEILE = 16
RAND = 8
MIN_BREITE = 110
#: Ab dieser Länge bricht eine Zeile um.
UMBRUCH = 78
#: Mit dem matten Zusatz dahinter darf die Zeile länger sein, damit beides zusammensteht.
UMBRUCH_ZUSATZ = 120
SCHRIFT = "Consolas,Menlo,'DejaVu Sans Mono',monospace"


class Zeile:
    """Eine Textzeile im Kasten."""

    __slots__ = ("text", "einzug", "unterstrichen", "kursiv", "matt", "name", "zusatz", "eintrag")

    def __init__(
        self,
        text,
        einzug=0,
        unterstrichen=False,
        kursiv=False,
        matt=False,
        name=False,
        zusatz="",
        eintrag="",
    ):
        self.text = text
        #: Matt dahinter, etwa ``{effekt.staerke = 31}``.
        self.zusatz = zusatz
        #: Schlüssel eines ``Wert``: Ein Klick auf die Zeile öffnet sein Fenster.
        self.eintrag = eintrag
        self.einzug = einzug
        self.unterstrichen = unterstrichen
        self.kursiv = kursiv
        self.matt = matt
        #: Der Klassenname: größer, fett und in der Mitte.
        self.name = name

    @classmethod
    def mit_wert(cls, text, **art):
        """``feld : Typ = wert``; ein langer Wert steht umbrochen darunter."""
        vorn, gleich, wert = text.partition(" = ")
        if len(text) <= UMBRUCH or not gleich:
            return [cls(text, **art)]
        stuecke = wrap("= " + wert, UMBRUCH - 4, break_long_words=False, break_on_hyphens=False)
        return [cls(vorn, **art), *(cls(s, 24) for s in stuecke)]

    @property
    def breite(self):
        text = len(self.text) * (ZEICHEN_NAME if self.name else ZEICHEN) + self.einzug
        return text + (len(self.zusatz) + 1) * ZEICHEN * bool(self.zusatz)


class Wert:
    """Ein Eintrag eines Objekts, der selbst ein Objekt ist.

    Im Kasten steht eine Zeile, ``text`` und matt dahinter ``zusatz``. Der
    Klick darauf zeigt ``attribute`` (siehe ``objektwerte.py``) und die
    ``klasse``. Mit ``titel`` ist es eine Überschrift zwischen den Einträgen.
    """

    __slots__ = ("text", "zusatz", "klasse", "attribute", "titel")

    def __init__(self, text, zusatz="", klasse="", attribute=(), titel=False):
        self.text = text
        self.zusatz = zusatz
        #: Name oder ``Name@Datei`` der Klasse des Eintrags.
        self.klasse = klasse
        self.attribute = list(attribute)
        self.titel = titel

    def zeilen(self, eintrag):
        if self.titel:
            return [Zeile(self.text, matt=True, unterstrichen=True)]
        zeilen = Zeile.mit_wert(self.text)
        letzte = zeilen[-1]
        if self.zusatz and len(letzte.text) + len(self.zusatz) >= UMBRUCH_ZUSATZ:
            zeilen.append(Zeile("", 24, zusatz=self.zusatz))
        else:
            letzte.zusatz = self.zusatz
        for zeile in zeilen:
            zeile.eintrag = eintrag if self.attribute else ""
        return zeilen


class Objekt:
    """Ein Objekt statt einer Klasse: ``name : Klasse`` mit seinen Werten.

    Damit zeigt ein Projekt, was es erst beim Laufen baut und was deshalb
    nicht im Quelltext steht, etwa eine Liste von Regeln mit ihren Werten.
    ``werte`` sind fertige Zeilen der Form ``feld : Typ = wert`` oder
    ``Wert``-Einträge.

    Mit ``vorlage``, der Klasse aus dem Modell, ist es ein einziger Kasten:
    Oberklasse, Attribute und Operationen der Klasse und darunter die Werte.
    Vorher stand das Objekt im Bild und seine Klasse noch einmal daneben,
    beide an einer Linie ``training()``. Edgar, 28.12.2026: „Warum habe ich
    bei Wirtschaft zweimal Training-Regel-Liste?"
    """

    __slots__ = ("schluessel", "von", "rolle", "name", "klasse", "werte", "vorlage", "feld")

    def __init__(self, von, rolle, name, klasse, werte, vorlage=None, feld=""):
        self.vorlage = vorlage
        #: Das Attribut, in dem das Objekt seine Einträge hält.
        self.feld = feld
        self.schluessel = "%s.%s" % (von, rolle)
        #: Schlüssel der Klasse, die das Objekt baut, und womit.
        self.von = von
        self.rolle = rolle
        self.name = name
        self.klasse = klasse
        self.werte = list(werte)

    def eintraege(self):
        """``[(Schlüssel, Wert), …]`` für die Fenster; nur Einträge mit Attributen."""
        return [
            (self._schluessel(nr), w)
            for nr, w in enumerate(self.werte)
            if isinstance(w, Wert) and w.attribute
        ]

    def _schluessel(self, nr):
        return "%s|%d" % (self.rolle, nr)

    def faecher(self):
        name = Zeile("%s : %s" % (self.name, self.klasse), unterstrichen=True, name=True)
        faecher = Kasten.klassenfaecher(self.vorlage) if self.vorlage else [[name]]
        faecher[0] = [name if z.name else z for z in faecher[0]]
        werte = []
        for nr, w in enumerate(self.werte):
            werte += w.zeilen(self._schluessel(nr)) if isinstance(w, Wert) else Zeile.mit_wert(w)
        return [*faecher, werte]


class Kasten:
    """Eine Klasse (oder ein Objekt) mit ihrem Platz im Bild."""

    __slots__ = ("inhalt", "schluessel", "nur_name", "faecher", "x", "y", "breite", "hoehe")

    def __init__(self, inhalt, gezeichnete_basen=(), nur_name=False):
        self.inhalt = inhalt
        self.schluessel = inhalt.schluessel
        #: Die Klasse steht schon ganz im Bild; hier nur ihr Name.
        self.nur_name = nur_name
        if nur_name:
            self.faecher = [[Zeile(inhalt.name, name=True)]]
        elif isinstance(inhalt, Objekt):
            self.faecher = inhalt.faecher()
        else:
            self.faecher = self.klassenfaecher(inhalt, set(gezeichnete_basen))
        self.x = self.y = 0
        breiteste = max(z.breite for fach in self.faecher for z in fach)
        self.breite = max(MIN_BREITE, round(breiteste + 2 * RAND))
        self.hoehe = sum(self._fachhoehe(f) for f in self.faecher)

    @property
    def ist_objekt(self):
        return isinstance(self.inhalt, Objekt)

    @property
    def klassenschluessel(self):
        """Wessen Steckbrief der Klick zeigt; leer, wenn das Modell die Klasse nicht kennt."""
        if not self.ist_objekt:
            return self.schluessel
        return self.inhalt.vorlage.schluessel if self.inhalt.vorlage else ""

    @property
    def wertehoehe(self):
        """So weit unter dem oberen Rand beginnt das letzte Fach, bei Objekten die Werte."""
        return sum(self._fachhoehe(f) for f in self.faecher[:-1])

    # ── Inhalt ───────────────────────────────────────────────────

    @classmethod
    def klassenfaecher(cls, k, gezeichnet=()):
        kopf = [Zeile("«%s»" % d, matt=True) for d in k.dekorateure if d]
        kopf.append(Zeile(k.name, kursiv=k.abstrakt, name=True))
        # Eine Oberklasse ohne Linie muss trotzdem dastehen.
        offen = [text for name, text in k.basentexte if name not in gezeichnet]
        if offen:
            kopf.append(Zeile("erbt von: " + ", ".join(offen), matt=True))
        kopf.append(Zeile("%s:%d" % (k.datei, k.zeile), matt=True))
        attribute = [z for a in k.attribute for z in Zeile.mit_wert(a.zeile, unterstrichen=a.unterstrichen)]
        operationen = [z for o in k.operationen for z in cls._operation(o)]
        return [kopf, attribute, operationen]

    @staticmethod
    def _operation(o):
        art = {"unterstrichen": o.unterstrichen, "kursiv": o.abstrakt}
        if len(o.zeile) <= UMBRUCH:
            return [Zeile(o.zeile, **art)]
        zeilen, reihe = [Zeile(o.kopf, **art)], ""
        for nr, p in enumerate(o.parameter):
            stueck = p + (", " if nr + 1 < len(o.parameter) else "")
            if reihe and len(reihe) + len(stueck) > UMBRUCH - 6:
                zeilen.append(Zeile(reihe.rstrip(), 24, **art))
                reihe = ""
            reihe += stueck
        return [*zeilen, Zeile(reihe, 24, **art), Zeile(o.schluss, 12, **art)]

    @staticmethod
    def _fachhoehe(fach):
        return max(1, len(fach)) * ZEILE + RAND

    # ── Zeichnen ─────────────────────────────────────────────────

    def svg(self, hovertext, start=False):
        """``start``: die Startklasse, mit dickem Rand; die Seite rollt zu ihr."""
        art = " km-verweis" if self.nur_name else " km-objekt" if not self.klassenschluessel else ""
        art += " km-start" if start else ""
        teile = [
            '<g class="km-kasten%s" data-km-klasse="%s">'
            % (art, escape(self.klassenschluessel)),
            '<rect x="%d" y="%d" width="%d" height="%d" fill="var(--km-fuell,#1b2129)" '
            'stroke="var(--km-strich,#7aa2c8)" stroke-width="%s"%s/>'
            % (
                self.x,
                self.y,
                self.breite,
                self.hoehe,
                "3" if start else "1.2",
                ' stroke-dasharray="3 3"' if self.nur_name else "",
            ),
        ]
        y = self.y
        for nr, fach in enumerate(self.faecher):
            if nr:
                teile.append(
                    '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="var(--km-strich,#7aa2c8)" '
                    'stroke-width="0.8"/>' % (self.x, y, self.x + self.breite, y)
                )
            for z_nr, zeile in enumerate(fach):
                teile.append(self._zeile(zeile, y + (z_nr + 1) * ZEILE, mitte=not nr))
            y += self._fachhoehe(fach)
        teile.append("<title>%s</title></g>" % hovertext)
        return "\n".join(teile)

    def _zeile(self, z, y, mitte):
        art = ' font-size="13" font-weight="600"' if z.name else ' font-size="11"'
        if mitte:
            art += ' text-anchor="middle"'
        if z.unterstrichen:
            art += ' text-decoration="underline"'
        if z.kursiv:
            art += ' font-style="italic"'
        farbe = "var(--km-matt,#8b98a5)" if z.matt else "var(--km-text,#e6edf3)"
        x = self.x + (self.breite / 2 if mitte else RAND + z.einzug)
        if z.eintrag:
            art += ' class="km-wert" data-km-wert="%s"' % escape(z.eintrag)
        text = escape(z.text)
        if z.zusatz:
            text += '<tspan fill="var(--km-matt,#8b98a5)"> %s</tspan>' % escape(z.zusatz)
        return '<text x="%d" y="%d" fill="%s"%s>%s</text>' % (x, y, farbe, art, text)


__all__ = ["Kasten", "Objekt", "Wert", "Zeile", "SCHRIFT"]
