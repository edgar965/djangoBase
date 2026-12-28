# -*- coding: utf-8 -*-
"""Das UML-Bild: vollständige Mitglieder, Objekte, gleichnamige Klassen.

ANLASS (Edgar, 28.12.2026)
==========================
    „Ich brauche die genauen Member-Namen. keine Romane!!!"
    „Ich brauche eine genaue Klassenstruktur nach UML."

Vorher zeigte ein Kasten höchstens fünf Felder und vier Methoden, jede Zeile
nach 30 Zeichen abgeschnitten.
"""

from dataclasses import dataclass, field

from djangobase.umbau.klassenbild import Klassenbild
from djangobase.umbau.klassenkasten import UMBRUCH, Objekt, Wert, Zeile
from djangobase.umbau.objektwerte import Objektwerte

from ..base import BasisTest
from .test_klassenmodell import _projekt

VIELE = "class A:\n" + "".join(
    "    def m%02d(self, wert: int) -> str:\n        pass\n\n" % n for n in range(12)
)
ZWEI = {
    "eins/welt.py": "class Welt:\n    def a(self):\n        pass\n",
    "zwei/welt.py": "class Welt:\n    def b(self):\n        pass\n",
}


class VollstaendigeMitglieder(BasisTest):
    def test_jede_operation_steht_mit_parametern_da(self):
        kaesten, linien = _projekt({"a.py": VIELE}).nachbarschaft("A", tiefe=1)
        svg = Klassenbild(kaesten, linien, "A").svg()
        for n in range(12):
            with self.subTest(n):
                self.assertIn("m%02d(wert: int) : str" % n, svg)

    def test_nur_die_startklasse_ist_hervorgehoben(self):
        m = _projekt({"a.py": "class A:\n    pass\n\n\nclass B(A):\n    pass\n"})
        kaesten, linien = m.nachbarschaft("B", tiefe=1)
        self.assertEqual(Klassenbild(kaesten, linien, "B").svg().count("km-start"), 1)


class ObjekteImBild(BasisTest):
    def _svg(self, *werte):
        kaesten, linien = _projekt({"a.py": "class A:\n    pass\n"}).nachbarschaft("A", tiefe=1)
        return Klassenbild(
            kaesten, linien, "A", objekte=[Objekt("A", "bauen()", "liste", "list", werte)]
        ).svg()

    def test_name_klasse_und_werte_stehen_da(self):
        svg = self._svg("rate : float = 0.5")
        self.assertIn("liste : list", svg)
        self.assertIn("rate : float = 0.5", svg)

    def test_ein_langer_wert_bricht_um_und_bleibt_vollstaendig(self):
        wert = " ".join("wort%02d" % n for n in range(40))
        zeilen = Zeile.mit_wert("text : str = " + wert)
        self.assertEqual(" ".join(z.text for z in zeilen), "text : str = " + wert)
        self.assertLessEqual(max(len(z.text) for z in zeilen), UMBRUCH)


class EintraegeMitAttributen(BasisTest):
    """Edgar, 28.12.2026: „Sind das Werte oder sind das Instanzen einer Regelklasse?
    Wo sehe ich den Impact und die anderen Attribute?"
    """

    QUELLE = {
        "a.py": "class Regel:\n    pass\n\n\n"
        "class Liste:\n    def __init__(self):\n        self.regeln = []\n\n\n"
        "class A:\n    def bauen(self) -> Liste:\n        return Liste()\n"
    }

    def _bild(self, *werte):
        m = _projekt(self.QUELLE)
        objekt = Objekt("A", "bauen()", "liste", "Liste", werte, m.klasse("Liste"), "regeln")
        kaesten, linien = m.nachbarschaft("A", tiefe=1, objekte=[objekt])
        return objekt, Klassenbild(kaesten, linien, "A", objekte=[objekt]).svg()

    def test_der_zusatz_steht_hinter_dem_wert(self):
        zeilen = Wert(
            "rate : Regel = 0.5", zusatz="{effekt = 3}", attribute=[{"name": "x", "wert": "1"}]
        ).zeilen("k")
        self.assertEqual(
            [(z.text, z.zusatz, z.eintrag) for z in zeilen], [("rate : Regel = 0.5", "{effekt = 3}", "k")]
        )

    def test_ein_eintrag_ohne_attribute_ist_nicht_anklickbar(self):
        self.assertEqual([z.eintrag for z in Wert("rate : Regel = 0.5").zeilen("k")], [""])

    def test_nur_eintraege_mit_attributen_bekommen_ein_fenster(self):
        voll = Wert("a : Regel = 1", klasse="Regel", attribute=[{"name": "x", "wert": "1"}])
        objekt, svg = self._bild(Wert("Bereich (1)", titel=True), voll)
        self.assertEqual([w for _s, w in objekt.eintraege()], [voll])
        self.assertEqual(svg.count("data-km-wert"), 1)

    def test_mit_vorlage_gibt_es_nur_einen_kasten(self):
        """Edgar, 28.12.2026: „Warum habe ich bei Wirtschaft zweimal Training-Regel-Liste?\""""
        _objekt, svg = self._bild(Wert("a : Regel = 1"))
        self.assertEqual(svg.count(">bauen()<"), 1)


class DataclassFelder(BasisTest):
    def test_felder_gehoeren_dem_objekt_und_classvar_der_klasse(self):
        quelle = (
            "@dataclass(frozen=True)\nclass A:\n    x: int\n    y: tuple = ()\n    Z: ClassVar[int] = 3\n"
        )
        glieder = {a.name: a for a in _projekt({"a.py": quelle}).klasse("A").attribute}
        self.assertEqual(
            {n: a.unterstrichen for n, a in glieder.items()}, {"x": False, "y": False, "Z": True}
        )
        self.assertEqual(glieder["y"].wert, "()")


class WerteEinesObjekts(BasisTest):
    def test_ein_teil_wird_mit_seinen_attributen_aufgeschlagen(self):
        @dataclass
        class Teil:
            zahl: int = 7

        @dataclass
        class Ganzes:
            name: str = "n"
            teil: Teil = field(default_factory=Teil)

        namen = {e["name"]: e for e in Objektwerte().lesen(Ganzes())}
        self.assertEqual(namen["name : str"]["wert"], "'n'")
        innen = [z for t in namen["teil : Teil"]["teile"] for z in t["zeilen"]]
        self.assertEqual([(z["name"], z["wert"]) for z in innen], [("zahl : int", "7")])


class GleichnamigeKlassen(BasisTest):
    def test_die_datei_entscheidet(self):
        m = _projekt(ZWEI)
        for ordner in ("eins", "zwei"):
            with self.subTest(ordner):
                datei = ordner + "/welt.py"
                self.assertEqual(m.klasse("Welt@" + datei).datei, datei)
                kaesten, _linien = m.nachbarschaft("Welt@" + datei, tiefe=1)
                self.assertEqual([k.datei for k in kaesten], [datei])

    def test_eine_falsche_datei_findet_nichts(self):
        self.assertIsNone(_projekt(ZWEI).klasse("Welt@drei/welt.py"))
