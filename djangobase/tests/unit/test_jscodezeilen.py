# -*- coding: utf-8 -*-
"""JS-Module werden wie Python nach Code-Zeilen gemessen.

Edgar 16.12.2026: „JS wie Python nach Code-Zeilen zählen“.

Beide Richtungen: Kommentare fallen heraus, und ``//`` in einer Zeichenkette, Vorlage oder einem regulären
Ausdruck ist KEIN Kommentar — sonst zählte die Größenprüfung echten Code weg.
"""

from django.test import SimpleTestCase

from djangobase.skills.dateigroesse import Dateigroesse
from djangobase.skills.jscodezeilen import JsCodezeilen

ZAEHLEN = JsCodezeilen.zaehlen


class JsCodezeilenTest(SimpleTestCase):
    def test_kommentarzeilen_und_leerzeilen_zaehlen_nicht(self):
        self.assertEqual(ZAEHLEN("// Kopf\n\n/* Block\n   über\n   Zeilen */\nconst a = 1;\n"), 1)

    def test_kommentar_hinter_code_laesst_die_zeile_code(self):
        self.assertEqual(ZAEHLEN("const a = 1; // erklärt\nconst b = 2; /* auch */\n"), 2)

    def test_schraegstriche_in_zeichenkette_vorlage_und_regex_sind_code(self):
        text = (
            "const u = 'https://x.de';\n"
            "const t = `\n// in der Vorlage\n`;\n"
            "const r = s.replace(/\\/\\//g, '');\n"
        )
        self.assertEqual(ZAEHLEN(text), 5)

    def test_zeilenzahl_bleibt_gleich(self):
        """``jsschnitt`` ordnet die Code-Zeilen den Quellzeilen zu — das geht nur bei gleicher Zahl."""
        text = "/* a\nb\nc */ x();\n// d\ny();\n"
        self.assertEqual(JsCodezeilen.ohne_kommentare(text).count("\n"), text.count("\n"))


class _Datei:
    """Ein JS-Modul ohne Dateisystem: ``stat().st_size`` und ``read_text``."""

    def __init__(self, text):
        self.text, self.name, self.st_size = text, "modul.js", len(text)

    def stat(self):
        return self

    def read_text(self, **_):
        return self.text


class _Groesse(Dateigroesse):
    def __init__(self, text):
        super().__init__()
        self._datei = _Datei(text)

    def dateien(self, endung=".py"):
        return []

    def frontendquellen(self):
        datei = self._datei

        class _Quellen:
            @staticmethod
            def paare(_endung):
                return [(datei, "static/modul.js")]

        return _Quellen()


class DateigroesseJsTest(SimpleTestCase):
    def test_viel_kommentar_ist_kein_befund(self):
        erg = _Groesse("// Herleitung\n" * 400 + "const a = 1;\n").laufen()
        self.assertEqual([z for z in erg.zeilen if z["art"] == "JS-Modul"], [])
        self.assertIn("nur durch Doku", erg.zusammenfassung)

    def test_viel_code_bleibt_ein_befund(self):
        """DIE GEGENPROBE: 400 Code-Zeilen werden weiter gemeldet, mit beiden Zahlen."""
        erg = _Groesse("".join("const a%d = %d;\n" % (i, i) for i in range(400))).laufen()
        js = [z for z in erg.zeilen if z["art"] == "JS-Modul"]
        self.assertEqual([(z["code"], z["gesamt"]) for z in js], [(400, 401)])
