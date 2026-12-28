# -*- coding: utf-8 -*-
"""Alle Attribute eines Objekts mit genauem Namen, Klasse und Wert.

WOZU (Edgar, 28.12.2026)
========================
    „Da stehen einzelne Einträge. Sind das Werte oder sind das Instanzen
     einer Regelklasse? Wo sehe ich den Impact und die anderen Attribute?"

Im Klassenbild ist ein Eintrag eine Zeile. Was dahinter steht, zeigt das
Fenster beim Klick. Diese Klasse liest es aus dem Objekt selbst: erst die
Felder in der Reihenfolge der Klasse, dann die berechneten Attribute
(``/name`` wie in den Kästen). Teile, die selbst Datenklassen sind, werden mit
aufgeschlagen.
"""

from dataclasses import fields, is_dataclass


class Objektwerte:
    #: So tief wird aufgeschlagen: das Objekt, seine Teile, deren Teile kurz.
    TIEFE = 2

    def __init__(self, kurz=()):
        """``kurz``: Namen, die nur mit ihrer Klasse dastehen, weil ihr Inhalt schon anderswo steht."""
        self.kurz = frozenset(kurz)

    def lesen(self, objekt, ersetzt=None, tiefe=TIEFE):
        """``[{"name", "wert"} | {"name", "teile": [{"name", "zeilen"}, …]}, …]``

        ``ersetzt``: ``{Name: Wert}`` für Felder, deren Wert erst das Projekt
        ausrechnet, etwa eine Funktion statt einer Zahl.
        """
        ersetzt = ersetzt or {}
        aus = []
        for zeichen, name in self._namen(objekt):
            if name in ersetzt:
                wert = ersetzt[name]
            else:
                try:
                    wert = getattr(objekt, name)
                except Exception as fehler:  # ein berechnetes Attribut darf die Seite nicht kosten
                    aus.append({"name": zeichen + name, "wert": "(%s)" % type(fehler).__name__})
                    continue
            aus.append(self._eintrag(zeichen + name, wert, name in self.kurz, tiefe))
        return aus

    @staticmethod
    def _namen(objekt):
        """``(Zeichen, Name)``: Felder, dann berechnete Attribute, Oberklassen zuerst."""
        klasse = type(objekt)
        felder = [f.name for f in fields(objekt)] if is_dataclass(objekt) else list(vars(objekt))
        berechnet = dict.fromkeys(
            name
            for stufe in reversed(klasse.__mro__)
            for name, wert in vars(stufe).items()
            if isinstance(wert, property)
        )
        return [("", n) for n in felder if not n.startswith("_")] + [
            ("/", n) for n in berechnet if not n.startswith("_") and n not in felder
        ]

    def _eintrag(self, name, wert, kurz, tiefe):
        art = type(wert).__name__
        if is_dataclass(wert) and not isinstance(wert, type):
            if kurz or tiefe <= 1:
                return {"name": "%s : %s" % (name, art), "wert": "" if kurz else self.text(wert)}
            return {"name": "%s : %s" % (name, art), "teile": [self._teil("", wert, tiefe)]}
        if isinstance(wert, (tuple, list)) and wert and all(is_dataclass(w) for w in wert):
            kopf = "%s : %s [%d]" % (name, type(wert[0]).__name__, len(wert))
            if kurz or tiefe <= 1:
                return {"name": kopf, "wert": "" if kurz else self.text(wert)}
            return {"name": kopf, "teile": [self._teil("[%d]" % nr, w, tiefe) for nr, w in enumerate(wert)]}
        return {"name": name if wert is None else "%s : %s" % (name, art), "wert": self.text(wert)}

    def _teil(self, name, wert, tiefe):
        return {"name": name, "zeilen": self.lesen(wert, tiefe=tiefe - 1)}

    @staticmethod
    def text(wert):
        """``repr`` in einer Zeile; ein geschütztes Leerzeichen schreibt ``repr`` als ``\\xa0``."""
        return " ".join(repr(wert).replace("\\xa0", " ").split())


__all__ = ["Objektwerte"]
