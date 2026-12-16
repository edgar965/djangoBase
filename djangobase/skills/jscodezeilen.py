# -*- coding: utf-8 -*-
"""JsCodezeilen — die Code-Zeilen eines JS-Moduls, gezählt wie bei Python.

DIE ANSAGE (Edgar, 16.12.2026)
==============================
    „JS wie Python nach Code-Zeilen zählen"

Bis dahin maß ``dateigroesse`` Python nach Code-Zeilen (``Quelldatei.codezeilen``: ohne Leerzeilen, Kommentare
und Docstrings), JS aber nach ALLEN Zeilen. Ein JS-Modul mit Erklärung im Kopf war so ein Befund, eine gleich
lange Python-Datei nicht. Gemessen in StayNestor: ``seite.js`` 312 Zeilen, davon 274 Code;
``AufgabenartModal.js`` 301, davon 244 — beide unter der Grenze von 300 (``rechnung_positionen.js`` 386/334
bleibt ein Befund).

WIE GEZÄHLT WIRD
================
Mit dem Scanner von ``Codesicht`` (Zeichen für Zeichen; kennt Zeichenketten, Vorlagen und reguläre
Ausdrücke), nicht mit einem regulären Ausdruck: ``'https://…'`` ist kein Kommentar, ein ``//`` am
Zeilenanfang einer Vorlage auch nicht. Kommentare werden entfernt, ihre Zeilenumbrüche bleiben. Eine Zeile
ist Code, wenn danach noch etwas auf ihr steht — ein Kommentar HINTER Code lässt sie Code bleiben, wie bei
Python.
"""

from ..umbau.codesicht import Codesicht


class JsCodezeilen:
    KOMMENTARE = ("zeilenkommentar", "blockkommentar")

    @classmethod
    def ohne_kommentare(cls, text):
        """Der Text ohne Kommentare; jeder Kommentar hinterlässt nur seine Zeilenumbrüche."""
        teile, zuletzt = [], 0
        for anfang, ende, art in Codesicht._teile(text):
            if art in cls.KOMMENTARE:
                teile += [text[zuletzt:anfang], "\n" * text.count("\n", anfang, ende)]
                zuletzt = ende
        teile.append(text[zuletzt:])
        return "".join(teile)

    @classmethod
    def zaehlen(cls, text):
        """Zahl der Zeilen, auf denen nach dem Entfernen der Kommentare noch etwas steht."""
        return sum(1 for zeile in cls.ohne_kommentare(text).split("\n") if zeile.strip())
