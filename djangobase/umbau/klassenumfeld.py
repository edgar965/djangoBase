# -*- coding: utf-8 -*-
"""Welche Klasse ist gemeint, und was gehört zu ihr ins Bild?

Zwei Fragen, die das Klassenmodell bis zum 28.12.2026 nur grob beantwortete:

* **Gleiche Namen.** In consequenter gibt es zwei ``Messwert`` und drei
  ``Welt``. Gemerkt wurde nur die erste Datei; das Bild zeigte dann die
  falsche Klasse. ``Namensaufloesung`` nimmt die, die am Kopf der Datei
  importiert ist.
* **Der Ausschnitt.** Gezeigt wurde, was eine Klasse hält und wovon sie
  erbt, nie ihre Unterklassen, und die Oberklassen nur bis zur gewählten
  Schrittzahl. ``Klassenumfeld`` nimmt immer die ganze Kette nach oben.
"""

import ast


class Namensaufloesung:
    """Findet zu einem Namen in einer Datei die gemeinte Klasse."""

    def __init__(self, wurzelname=""):
        self.wurzelname = wurzelname
        #: ``{Name: [Klasse, …]}`` in Lesereihenfolge.
        self.klassen = {}
        #: ``{Datei: {Name im Text: (Modul, Name dort)}}``
        self.importe = {}

    def datei(self, kurz, baum):
        aus = self.importe.setdefault(kurz, {})
        for knoten in ast.walk(baum):
            if isinstance(knoten, ast.ImportFrom):
                for eintrag in knoten.names:
                    modul = "." * knoten.level + (knoten.module or "")
                    aus[eintrag.asname or eintrag.name] = (modul, eintrag.name)

    def merken(self, klasse):
        self.klassen.setdefault(klasse.name, []).append(klasse)

    def finden(self, name, datei):
        """Die Klasse, die ``name`` in ``datei`` meint — oder ``None`` für fremden Code."""
        modul, dort = self.importe.get(datei, {}).get(name, ("", name))
        auswahl = self.klassen.get(dort) or []
        if not auswahl:
            return None
        if not modul:
            return next((k for k in auswahl if k.datei == datei), auswahl[0])
        pfad = modul.strip(".").replace(".", "/")
        if pfad:
            for k in auswahl:
                ort = "/%s/%s" % (self.wurzelname, k.datei)
                if "/%s/" % pfad in ort or ort.endswith("/%s.py" % pfad):
                    return k
        # Weitergereicht (``from paket import X``, steht aber woanders):
        # Das gilt nur für Pakete dieses Projekts, sonst ist es fremder Code.
        eigene = modul.startswith(".") or pfad.split("/")[0] in self._aeste()
        return auswahl[0] if eigene else None

    def _aeste(self):
        aeste = {self.wurzelname}
        for datei in self.importe:
            aeste.add(datei.split("/")[0].removesuffix(".py"))
        return aeste


class Klassenumfeld:
    """Startklasse, alle Oberklassen, ihre Unterklassen und was sie hält."""

    def __init__(self, modell):
        from .klassenmodell import Beziehung

        self.modell = modell
        self.arten = Beziehung
        self.linien = modell.beziehungen()
        self.von, self.zu = {}, {}
        for linie in self.linien:
            self.von.setdefault((linie.von, linie.art), []).append(linie)
            self.zu.setdefault((linie.nach, linie.art), []).append(linie)

    def ausschnitt(self, start, tiefe, objekte=(), beilage=()):
        """``(Klassen, Linien)`` — Klassen nach Schlüssel sortiert.

        ``objekte``: Was ein ``Objekt`` schon zeigt, bekommt keine zweite
        Linie. ``beilage``: Schlüssel von Klassen, die immer dabei sind,
        samt den Linien von der ersten zu den übrigen.
        """
        tiefe = max(0, int(tiefe))
        stamm = self._gehen(start, self.von, "nach", 99)
        unten = self._gehen(start, self.zu, "von", tiefe)[1:]
        drin = dict.fromkeys(stamm + unten)
        genannt = self._genannt(stamm, objekte) if tiefe else []
        rand = stamm
        for schritt in range(tiefe):
            neu = [z.nach for n in rand for z in self.von.get((n, self.arten.HAELT), [])]
            if not schritt:
                neu += [z.nach for z in genannt]
            rand = [n for n in dict.fromkeys(neu) if n not in drin]
            drin.update(dict.fromkeys(rand))
        drin.update(dict.fromkeys(beilage))
        genannt += self._beilagelinien(beilage)
        linien = [
            z for z in self.linien if z.art != self.arten.NUTZT and z.von in drin and z.nach in drin
        ] + genannt
        return [self.modell.klasse(n) for n in sorted(drin)], linien

    def _gehen(self, start, richtung, ende, schritte):
        """Entlang der Vererbung, Ebene für Ebene; der Start steht vorn."""
        gefunden, rand = {start: 0}, [start]
        for _ in range(schritte):
            rand = [
                getattr(z, ende)
                for n in rand
                for z in richtung.get((n, self.arten.ERBT), [])
                if getattr(z, ende) not in gefunden
            ]
            if not rand:
                break
            gefunden.update(dict.fromkeys(rand))
        return list(gefunden)

    def _genannt(self, stamm, objekte=()):
        """Klassen, die eine Operation zurückgibt, je einmal.

        Die Unterklasse überschreibt oft, was die Oberklasse schon nennt.
        Gezeichnet wird die Linie an der Klasse, die dem Start am nächsten
        ist; der Rückgabetyp steht trotzdem an jeder Operation.

        Baut ein Objekt den Rückgabewert schon ins Bild, entfällt die Linie:
        ``training()`` zeigt dann auf das Objekt und nicht noch einmal auf
        seine Klasse.
        """
        gehalten = {z.nach for n in stamm for z in self.von.get((n, self.arten.HAELT), [])}
        gezeigt = {o.rolle for o in objekte}
        fertig = gehalten | set(stamm) | {o.vorlage.schluessel for o in objekte if o.vorlage}
        halter, aus = {}, []
        for name in stamm:
            eigene = self.von.get((name, self.arten.NUTZT), [])
            for z in eigene:
                if z.name in gezeigt or z.nach in fertig or halter.setdefault(z.nach, name) != name:
                    continue
                aus.append(z)
            if objekte:
                # Was die Unterklasse überschreibt, zeigt auch die Oberklasse nicht mehr.
                gezeigt.update(z.name for z in eigene)
        return aus

    def _beilagelinien(self, beilage):
        """Was die erste Klasse der Beilage zurückgibt, soweit sie es nicht schon hält."""
        kopf = beilage[0] if beilage else None
        gehalten = {z.nach for z in self.von.get((kopf, self.arten.HAELT), [])}
        return [
            z
            for z in self.von.get((kopf, self.arten.NUTZT), [])
            if z.nach in beilage and z.nach != kopf and z.nach not in gehalten
        ]


__all__ = ["Namensaufloesung", "Klassenumfeld"]
