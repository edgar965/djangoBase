# -*- coding: utf-8 -*-
"""Wo welcher Kasten steht — eine Richtung je Beziehung.

    oben     die Oberklassen, Ebene für Ebene
    Mitte    die Startklasse
    unten    ihre Unterklassen
    rechts   was eine Klasse hält oder zurückgibt, und was diese hält
    Beilage  unter der Startklasse, siehe ``klassenbeilage``

DIE LINIEN KREUZEN KEINEN KASTEN (28.12.2026)
=============================================
Bis dahin hingen Oberklassen und gehaltene Klassen durcheinander unter der
Wurzel, und jede Linie lief schräg von Mitte zu Mitte, auch quer durch
Kästen. Edgar: „Das ist noch ein ziemliches Wirrwarr."

Jetzt hat jede Richtung ihre eigene Seite des Kastens, und jede Gruppe von
Kindern hängt an einer Sammelschiene, die in einer freien Gasse läuft. Eine
Klasse, die an mehreren Stellen gebraucht wird, steht einmal ganz da; an den
anderen Stellen steht ein Kasten nur mit ihrem Namen. Das ist in UML erlaubt
und spart die Linien quer durchs Bild.
"""

from .klassenbeilage import Klassenbeilage
from .klassenkasten import Kasten

#: Der Punkt am Kasten, an dem Linien nach oben und unten ansetzen.
ANSATZ_X = 20
#: Höhe des Klassennamens: Dort setzen die Linien nach rechts an.
ANSATZ_Y = 14
LUFT_X = 26
LUFT_Y = 22
EBENE = 34
SPUR = 12
SCHRIFT_ROLLE = 6.2
#: Die gesuchte Form eines Blocks: breiter als hoch, wie ein Bildschirm.
ZIEL_VERHAELTNIS = 1.5

ERBT, HAELT, NUTZT = "erbt", "haelt", "nutzt"


class Strecke:
    """Eine Linie mit Knicken; ``ende`` ist ihr Zeichen am ersten Punkt."""

    __slots__ = ("punkte", "art", "zeichen")

    def __init__(self, punkte, art, zeichen=True):
        self.punkte = punkte
        self.art = art
        #: Dreieck, Raute oder Pfeil gehören nur an eine der Teilstrecken.
        self.zeichen = zeichen


class Rolle:
    """Rollenname und Vielfachheit an einer Linie."""

    __slots__ = ("x", "y", "rechts", "name", "viel")

    def __init__(self, x, y, rechts, name, viel):
        self.x, self.y, self.rechts, self.name, self.viel = x, y, rechts, name, viel


class Ast:
    """Ein Kasten mit allem, was rechts und unter ihm hängt."""

    def __init__(self, kasten, rollen=()):
        self.kasten = kasten
        self.rollen = list(rollen)
        self.rechts = {HAELT: [], NUTZT: []}
        self.unten = []
        #: ``Klassenbeilage`` unter dem Kasten; nur die Startklasse hat eine.
        self.beilage = None
        self._masse = None

    @property
    def spalte(self):
        """Breite der linken Spalte: der Kasten und die Beilage darunter."""
        return max(self.kasten.breite, self.beilage.breite if self.beilage else 0)

    @property
    def spaltenhoehe(self):
        return self.kasten.hoehe + (self.beilage.hoehe if self.beilage else 0)

    @property
    def gasse(self):
        """Platz für die Rollennamen links vom Kasten."""
        laengste = max((len(n) + len(v) + 2 for n, v in self.rollen), default=0)
        return laengste * SCHRIFT_ROLLE + 20

    def masse(self):
        if self._masse is None:
            breite, hoehe = self.spalte, self.spaltenhoehe
            gruppen = [Gitter(k, True) for k in self.rechts.values() if k]
            if gruppen:
                breite += LUFT_X + max(g.breite for g in gruppen)
                hoehe = max(hoehe, sum(g.hoehe for g in gruppen) + LUFT_Y * (len(gruppen) - 1))
            hoehe = max(hoehe, 12 + 13 * len(self.rollen))
            if self.unten:
                g = Gitter(self.unten, False)
                breite = max(breite, g.breite + g.einzug)
                hoehe += EBENE + g.hoehe
            self._masse = (breite, hoehe)
        return self._masse


class Gitter:
    """Kinder in Spalten (rechts) oder Reihen (unten), möglichst bildschirmförmig."""

    def __init__(self, kinder, spalten):
        self.kinder, self.spalten = kinder, spalten
        #: Ein einzelnes Kind steht gerade darunter, mehrere rücken ein.
        self.einzug = 0 if spalten or len(kinder) == 1 else 2 * ANSATZ_X
        beste = None
        for anzahl in range(1, len(kinder) + 1):
            teile = self._teilen(anzahl)
            breite, hoehe = self._groesse(teile)
            weit = max(breite / hoehe / ZIEL_VERHAELTNIS, ZIEL_VERHAELTNIS * hoehe / breite)
            if beste is None or weit < beste[0]:
                beste = (weit, teile, breite, hoehe)
        _weit, self.teile, self.breite, self.hoehe = beste

    @property
    def kopfraum(self):
        """Mehrere Spalten brauchen über sich Platz für die Schiene."""
        return 2 * ANSATZ_Y + 6 if self.spalten and len(self.teile) > 1 else 0

    def _laenge(self, kind):
        return kind.masse()[1 if self.spalten else 0]

    def _teilen(self, anzahl):
        """Der Reihe nach verteilen, jede Spalte etwa gleich lang."""
        ziel = sum(self._laenge(k) for k in self.kinder) / anzahl
        teile, summe = [[]], 0
        for kind in self.kinder:
            laenge = self._laenge(kind)
            if teile[-1] and len(teile) < anzahl and summe + laenge / 2 > ziel * len(teile):
                teile.append([])
            teile[-1].append(kind)
            summe += laenge
        return teile

    def _groesse(self, teile):
        if self.spalten:
            breite = sum(max(k.gasse + k.masse()[0] for k in t) for t in teile) + LUFT_X * (len(teile) - 1)
            hoehe = max(sum(k.masse()[1] for k in t) + LUFT_Y * (len(t) - 1) for t in teile)
            return breite, hoehe + (2 * ANSATZ_Y + 6 if len(teile) > 1 else 0)
        breite = max(sum(k.masse()[0] for k in t) + LUFT_X * (len(t) - 1) for t in teile)
        return breite, sum(max(k.masse()[1] for k in t) for t in teile) + EBENE * (len(teile) - 1)


class Klassenanordnung:
    """Setzt alle Kästen und sammelt Strecken und Rollennamen ein."""

    ERBT, HAELT, NUTZT = ERBT, HAELT, NUTZT

    def __init__(self, klassen, linien, wurzel, objekte=(), beilage=()):
        """``beilage``: Schlüssel der Klassen unter der Startklasse, siehe ``klassenbeilage``."""
        self.klassen = klassen
        self.wurzel = wurzel
        self.objekte = list(objekte)
        self.kaesten, self.strecken, self.rollen = [], [], []
        self.von, self.zu = {}, {}
        for z in linien:
            if z.von in klassen and z.nach in klassen and (z.art != ERBT or z.von != z.nach):
                self.von.setdefault((z.von, z.art), []).append(z)
                self.zu.setdefault((z.nach, z.art), []).append(z)
        beigelegt = [n for n in beilage if n in klassen and n != wurzel]
        self.beilage = Klassenbeilage([klassen[n] for n in beigelegt], linien) if beigelegt else None
        self.vergeben = set(beigelegt)

    def strecke(self, punkte, art, zeichen=True):
        self.strecken.append(Strecke(punkte, art, zeichen))

    def rolle(self, x, y, rechts, name, viel):
        self.rollen.append(Rolle(x, y, rechts, name, viel))

    def rechnen(self, x, y):
        """Alles anordnen, von (x, y) an; was übrig bleibt, als eigenes Bild darunter."""
        offen = [self.wurzel, *sorted(self.klassen)]
        for start in offen:
            if start in self.klassen and start not in self.vergeben:
                y = self._bild(start, x, y) + 2 * EBENE
        return self

    # ── Wer gehört wohin ─────────────────────────────────────────

    def _bild(self, start, x, y):
        ebenen = self._ebenen(start)
        aeste = {name: self._ast(name, self._basen(name, ebenen)) for name in ebenen}
        if start == self.wurzel:
            aeste[start].beilage = self.beilage
        reihe = [aeste[start]]
        while reihe:
            naechste = []
            for ast in reihe:
                for z in self.zu.get((ast.kasten.schluessel, ERBT), []):
                    if z.von not in self.vergeben:
                        kind = self._ast(z.von, [ast.kasten.inhalt.name])
                        ast.unten.append(kind)
                        naechste.append(kind)
            reihe = naechste
        self._rechts_fuellen(list(aeste.values()))
        return self._stamm_setzen(start, ebenen, aeste, x, y)

    def _basen(self, name, ebenen):
        """Die Oberklassen, zu denen im Stamm eine Linie führt."""
        return [self.klassen[z.nach].name for z in self.von.get((name, ERBT), []) if z.nach in ebenen]

    def _ast(self, name, basen=(), rollen=()):
        """``basen``: Oberklassen mit Linie; die übrigen nennt der Kasten."""
        self.vergeben.add(name)
        return Ast(Kasten(self.klassen[name], basen), rollen)

    def _ebenen(self, start):
        """``{Klasse: Ebene}`` — der längste Weg vom Start nach oben."""
        ebenen = {start: 0}
        for _ in range(len(self.klassen)):
            neu = {}
            for name, ebene in ebenen.items():
                for z in self.von.get((name, ERBT), []):
                    if z.nach not in self.vergeben and ebenen.get(z.nach, -1) < ebene + 1:
                        neu[z.nach] = max(neu.get(z.nach, 0), ebene + 1)
            neu.pop(start, None)
            if not neu:
                break
            ebenen.update(neu)
        return ebenen

    def _rechts_fuellen(self, aeste):
        """Ebene für Ebene, damit jede Klasse nah am Stamm ganz dasteht."""
        for ast in aeste:
            for o in self.objekte:
                if o.von == ast.kasten.schluessel:
                    ast.rechts[NUTZT].append(Ast(Kasten(o), [(o.rolle, "")]))
        while aeste:
            naechste = []
            for ast in aeste:
                for art in (HAELT, NUTZT):
                    ziele = {}
                    for z in self.von.get((ast.kasten.schluessel, art), []):
                        ziele.setdefault(z.nach, []).append((z.name, z.vielfachheit))
                    for name, rollen in ziele.items():
                        if name in self.vergeben:
                            kind = Ast(Kasten(self.klassen[name], nur_name=True), rollen)
                        else:
                            kind = self._ast(name, rollen=rollen)
                            naechste.append(kind)
                        ast.rechts[art].append(kind)
            aeste = naechste

    # ── Setzen ───────────────────────────────────────────────────

    def _setzen(self, ast, x, y):
        k = ast.kasten
        k.x, k.y = x, y
        self.kaesten.append(k)
        gx, gy, unterkante = x + ast.spalte + LUFT_X, y, y + ast.spaltenhoehe
        gruppen = [(art, Gitter(kinder, True)) for art, kinder in ast.rechts.items() if kinder]
        for nr, (art, g) in enumerate(gruppen):
            # Die zweite Gruppe geht tiefer aus dem Kasten und links an der
            # Schiene der ersten vorbei nach unten.
            schiene = gy + ANSATZ_Y
            if nr:
                ab, gasse = y + ANSATZ_Y + 20, x + ast.spalte + 9
                punkte = [(x + k.breite, ab), (gasse, ab), (gasse, schiene), (gx, schiene)]
            else:
                punkte = [(x + k.breite, schiene), (gx, schiene)]
            # Die Raute sitzt am Halter, der Pfeil am Ziel.
            self.strecken.append(Strecke(punkte, art, art == HAELT))
            self._spalten_setzen(g, art, gx, gy, schiene)
            gy += g.hoehe + LUFT_Y
            unterkante = max(unterkante, gy - LUFT_Y)
        if ast.beilage:
            ast.beilage.setzen(self, x, y + k.hoehe)
            objekte = [kind.kasten for kind in ast.rechts[NUTZT] if kind.kasten.ist_objekt]
            ast.beilage.anbinden(self, objekte, x + ast.spalte + 17)
        if ast.unten:
            self._reihen_setzen(ast, x, unterkante + EBENE)

    def _spalten_setzen(self, g, art, x, y, schiene):
        erste = letzte = x
        for teil in g.teile:
            ky, unten = y + g.kopfraum, schiene
            for kind in teil:
                stelle = ky + ANSATZ_Y
                self.strecken.append(Strecke([(x + kind.gasse, stelle), (x, stelle)], art, art == NUTZT))
                for nr, (name, viel) in enumerate(kind.rollen):
                    self.rollen.append(
                        Rolle(x + 6, stelle - 4 + (13 * nr + 2 if nr else 0), x + kind.gasse - 6, name, viel)
                    )
                self._setzen(kind, x + kind.gasse, ky)
                unten = stelle
                ky += kind.masse()[1] + LUFT_Y
            if unten > schiene:
                self.strecken.append(Strecke([(x, schiene), (x, unten)], art, False))
            letzte = x
            x += max(k.gasse + k.masse()[0] for k in teil) + LUFT_X
        if letzte > erste:
            self.strecken.append(Strecke([(erste, schiene), (letzte, schiene)], art, False))

    def _reihen_setzen(self, ast, x, y):
        g = Gitter(ast.unten, False)
        k, stamm = ast.kasten, x + ANSATZ_X
        bus = y
        for teil in g.teile:
            kx, bus = x + g.einzug, y - EBENE / 2
            for kind in teil:
                self.strecken.append(Strecke([(kx + ANSATZ_X, bus), (kx + ANSATZ_X, y)], ERBT, False))
                self._setzen(kind, kx, y)
                rechts = kx + ANSATZ_X
                kx += kind.masse()[0] + LUFT_X
            if rechts > stamm:
                self.strecken.append(Strecke([(stamm, bus), (rechts, bus)], ERBT, False))
            y += max(a.masse()[1] for a in teil) + EBENE
        self.strecken.append(Strecke([(stamm, k.y + k.hoehe), (stamm, bus)], ERBT))

    # ── Der Stamm: Startklasse und Oberklassen ───────────────────

    def _stamm_setzen(self, start, ebenen, aeste, x, y):
        """Ebenen von oben nach unten; liefert die Unterkante."""
        hoechste = max(ebenen.values())
        reihen = [[] for _ in range(hoechste + 1)]
        for name, ebene in ebenen.items():
            reihen[ebene].append(name)
        # Überspringt eine Linie eine Ebene, bekommt sie dort eine eigene Gasse.
        hoch = {}
        for name, ebene in ebenen.items():
            for z in self.von.get((name, ERBT), []):
                if ebenen.get(z.nach, -1) <= ebene:
                    continue
                unten = name
                for zwischen in range(ebene + 1, ebenen[z.nach]):
                    gasse = (name, z.nach, zwischen)
                    reihen[zwischen].append(gasse)
                    hoch.setdefault(unten, []).append(gasse)
                    unten = gasse
                hoch.setdefault(unten, []).append(z.nach)
        plaetze = {start: x}
        for ebene in range(1, hoechste + 1):
            # Über ihren Unterklassen, damit sich die Linien nicht kreuzen.
            wunsch = {}
            for nr, name in enumerate(reihen[ebene - 1]):
                for stelle, ziel in enumerate(hoch.get(name, [])):
                    wunsch.setdefault(ziel, []).append(nr + stelle / 100)
            reihen[ebene].sort(key=lambda n: sum(wunsch[n]) / len(wunsch[n]))  # noqa: B023
            kx = x
            for name in reihen[ebene]:
                plaetze[name] = kx
                kx += (aeste[name].masse()[0] if name in aeste else ANSATZ_X) + LUFT_X
        oben = {}
        for ebene in range(hoechste, -1, -1):
            oben[ebene] = y
            hoehe = max((aeste[n].masse()[1] for n in reihen[ebene] if n in aeste), default=0)
            for name in reihen[ebene]:
                if name in aeste:
                    self._setzen(aeste[name], plaetze[name], y)
                else:
                    gasse = plaetze[name] + ANSATZ_X
                    self.strecken.append(Strecke([(gasse, y), (gasse, y + hoehe)], ERBT, False))
            y += hoehe
            if ebene:
                y += EBENE + SPUR * len(reihen[ebene - 1])
        for ebene in range(hoechste):
            self._spuren(reihen[ebene], hoch, plaetze, aeste, oben, ebene)
        return y

    def _spuren(self, reihe, hoch, plaetze, aeste, oben, ebene):
        """Die Linien von einer Ebene zur nächsthöheren, jede auf ihrer Spur."""
        for nr, name in enumerate(reihe):
            unten_x, unten_y = plaetze[name] + ANSATZ_X, oben[ebene]
            spur = unten_y - LUFT_Y / 2 - SPUR * nr
            for ziel in hoch.get(name, []):
                ziel_x = plaetze[ziel] + ANSATZ_X
                if ziel in aeste:
                    k = aeste[ziel].kasten
                    ziel_y = k.y + k.hoehe
                else:
                    ziel_y = unten_y - EBENE - SPUR * len(reihe)
                punkte = [(ziel_x, ziel_y), (ziel_x, spur), (unten_x, spur), (unten_x, unten_y)]
                self.strecken.append(Strecke(punkte, ERBT, ziel in aeste))


__all__ = ["Klassenanordnung", "Strecke", "Rolle"]
