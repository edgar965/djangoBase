# -*- coding: utf-8 -*-
"""Attribute und Operationen einer Klasse, genau wie sie im Quelltext stehen.

WOZU (Edgar, 28.12.2026)
========================
    „Ich brauche die genauen Member-Namen … mit den genauen Klassennamen
     und genauen Variablennamen … eine genaue Klassenstruktur nach UML."

Bis dahin kannte das Klassenmodell nur ``self.x = …`` ohne Typ und von den
Methoden nur die Namen der öffentlichen. Klassenattribute, Dataclass-Felder,
``@property``, Parameter und Rückgabetypen fehlten ganz.

Geschrieben wird nach UML::

    + name : typ = wert        Attribut des Objekts (``self.name``)
    + name : typ = wert        unterstrichen: gilt für die ganze Klasse
    + /name : typ              berechnet (``@property``)
    - _name : typ              privat (Unterstrich)
    + tun(a: int, b=1) : str   Operation mit Parametern und Rückgabe
"""

import ast

#: Typen, die VIELE enthalten: ``list[Regel]`` hält 0..* Regeln.
VIELE = {
    "list",
    "dict",
    "set",
    "tuple",
    "frozenset",
    "deque",
    "defaultdict",
    "OrderedDict",
    "List",
    "Dict",
    "Set",
    "Tuple",
    "Sequence",
    "Iterable",
    "Iterator",
    "Collection",
    "Mapping",
}
#: ``type[X]`` und ``Callable[[X], Y]`` halten kein X, sie nennen es nur.
NUR_GENANNT = {"type", "Type", "Callable"}


def kurzname(knoten):
    """Der letzte Name: ``nn.Module`` → ``Module``, ``dataclass(frozen=True)`` → ``dataclass``."""
    if isinstance(knoten, ast.Call):
        return kurzname(knoten.func)
    if isinstance(knoten, ast.Subscript):
        return kurzname(knoten.value)
    if isinstance(knoten, ast.Attribute):
        return knoten.attr
    return knoten.id if isinstance(knoten, ast.Name) else ""


def quelltext(knoten):
    return " ".join(ast.unparse(knoten).split()) if knoten is not None else ""


class Attribut:
    """``+ name : typ = wert``."""

    KLASSE, OBJEKT, BERECHNET = "klasse", "objekt", "berechnet"

    #: Namen und Typen stehen immer ganz da. Nur ein langer Wert (eine
    #: Tabelle im Klassenkörper) endet mit „…".
    WERT_LAENGE = 60

    __slots__ = ("name", "typ", "wert", "art", "haelt", "nennt")

    def __init__(self, name, typ="", wert="", art=OBJEKT, haelt=(), nennt=()):
        self.name = name
        self.typ = typ
        self.wert = wert
        self.art = art
        #: ``[(Klassenname, Vielfachheit)]`` aus Typ und Wert.
        self.haelt = list(haelt)
        #: Klassen, die als Wert dastehen, ohne Objekt: ``lerner = EigenLerner``.
        self.nennt = list(nennt)

    @property
    def oeffentlich(self):
        return not self.name.startswith("_")

    @property
    def unterstrichen(self):
        return self.art == self.KLASSE

    @property
    def kopf(self):
        zeichen = "+" if self.oeffentlich else "-"
        return "%s %s%s" % (zeichen, "/" if self.art == self.BERECHNET else "", self.name)

    @property
    def zeile(self):
        wert = self.wert
        if len(wert) > self.WERT_LAENGE:
            wert = wert[: self.WERT_LAENGE - 1] + "…"
        return self.kopf + (" : %s" % self.typ if self.typ else "") + (" = %s" % wert if wert else "")


class Operation:
    """``+ name(parameter) : rueckgabe``."""

    __slots__ = ("name", "parameter", "rueckgabe", "unterstrichen", "abstrakt", "nennt")

    def __init__(self, name, parameter=(), rueckgabe="", unterstrichen=False, abstrakt=False, nennt=()):
        self.name = name
        self.parameter = list(parameter)
        self.rueckgabe = rueckgabe
        #: ``@classmethod`` und ``@staticmethod`` — in UML unterstrichen.
        self.unterstrichen = unterstrichen
        self.abstrakt = abstrakt
        #: Klassen im Rückgabetyp.
        self.nennt = list(nennt)

    @property
    def oeffentlich(self):
        return not self.name.startswith("_") or self.name.startswith("__")

    @property
    def kopf(self):
        return "%s %s(" % ("+" if self.oeffentlich else "-", self.name)

    @property
    def schluss(self):
        return ")" + (" : %s" % self.rueckgabe if self.rueckgabe else "")

    @property
    def zeile(self):
        return self.kopf + ", ".join(self.parameter) + self.schluss


class Gliederleser:
    """Liest Attribute und Operationen aus einem ``ast.ClassDef``."""

    def __init__(self, knoten):
        self.knoten = knoten
        self.attribute = {}
        self.operationen = []

    def lesen(self):
        funktionen = []
        daten = self._ist_dataclass()
        for teil in self.knoten.body:
            if isinstance(teil, ast.AnnAssign) and isinstance(teil.target, ast.Name):
                # In einer Dataclass gehört ``feld: typ`` dem Objekt, nur ``ClassVar`` der Klasse.
                eigen = daten and kurzname(teil.annotation) != "ClassVar"
                art = Attribut.OBJEKT if eigen else Attribut.KLASSE
                self._attribut(teil.target.id, teil.annotation, teil.value, art, vorgabe=eigen)
            elif isinstance(teil, ast.Assign):
                for ziel, wert in self._paare(teil):
                    if isinstance(ziel, ast.Name):
                        self._attribut(ziel.id, None, wert, Attribut.KLASSE)
            elif isinstance(teil, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funktionen.append(teil)
        for funktion in funktionen:
            self._operation(funktion)
        for funktion in funktionen:
            self._objektfelder(funktion)
        return self

    # ── Attribute ────────────────────────────────────────────────

    def _ist_dataclass(self):
        return any(kurzname(d) == "dataclass" for d in self.knoten.decorator_list)

    @staticmethod
    def _paare(teil):
        """``a, b = 1, 2`` ist zweimal ein Feld; ``a = b = 1`` auch."""
        for ziel in teil.targets:
            if not isinstance(ziel, (ast.Tuple, ast.List)):
                yield ziel, teil.value
                continue
            einzeln = isinstance(teil.value, ast.Tuple) and len(teil.value.elts) == len(ziel.elts)
            for nr, eintrag in enumerate(ziel.elts):
                yield eintrag, (teil.value.elts[nr] if einzeln else None)

    def _objektfelder(self, funktion):
        a = funktion.args
        typen = {p.arg: p.annotation for p in a.posonlyargs + a.args + a.kwonlyargs if p.annotation}
        for teil in ast.walk(funktion):
            if isinstance(teil, ast.AnnAssign) and self._selbst(teil.target):
                self._attribut(teil.target.attr, teil.annotation, teil.value, Attribut.OBJEKT)
            elif isinstance(teil, ast.Assign):
                for ziel, wert in self._paare(teil):
                    if not self._selbst(ziel):
                        continue
                    # ``self.netz = netz``: Der Typ steht am Parameter.
                    typ = typen.get(wert.id) if isinstance(wert, ast.Name) else None
                    self._attribut(ziel.attr, typ, wert, Attribut.OBJEKT)

    @staticmethod
    def _selbst(ziel):
        return (
            isinstance(ziel, ast.Attribute) and isinstance(ziel.value, ast.Name) and ziel.value.id == "self"
        )

    def _attribut(self, name, annotation, wert, art, vorgabe=False):
        """``vorgabe``: Der Wert ist die Vorgabe eines Dataclass-Felds und steht immer da."""
        if name in self.attribute or name == "__slots__":
            return
        haelt = self.bezuege(annotation) if annotation is not None else self._gebaut(wert)
        typ = quelltext(annotation) if annotation is not None else self._typ(wert)
        zeigen = Attribut.KLASSE if vorgabe else art
        self.attribute[name] = Attribut(
            name, typ, self._wert(typ, wert, zeigen), art, haelt, self._klassen_als_wert(wert)
        )

    @staticmethod
    def _wert(typ, wert, art):
        """Klassenattribute zeigen ihren Wert, Objektfelder nur einen festen.

        ``self.netz = netz`` sagt mit ``= netz`` nichts Neues; ohne Typ
        ist der Ausdruck dagegen die einzige Auskunft.
        """
        if wert is None or (art == Attribut.OBJEKT and isinstance(wert, ast.Name)):
            return ""
        if art == Attribut.KLASSE or isinstance(wert, ast.Constant) or not typ:
            return quelltext(wert)
        return ""

    @staticmethod
    def _typ(wert):
        if isinstance(wert, ast.Call):
            name = kurzname(wert.func)
            return name if name[:1].isupper() or name in VIELE else ""
        if isinstance(wert, ast.Constant):
            return "" if wert.value is None else type(wert.value).__name__
        for arten, name in (
            ((ast.List, ast.ListComp), "list"),
            ((ast.Dict, ast.DictComp), "dict"),
            ((ast.Set, ast.SetComp), "set"),
            ((ast.Tuple,), "tuple"),
        ):
            if isinstance(wert, arten):
                return name
        return ""

    @classmethod
    def _gebaut(cls, wert):
        """``Zimmer()`` hält eines, ``[Zimmer(), …]`` viele."""
        if isinstance(wert, ast.Call):
            name = kurzname(wert.func)
            if name in VIELE:
                return cls._viele(wert.args)
            return [(name, "1")] if name[:1].isupper() else []
        if isinstance(wert, (ast.List, ast.Set, ast.Tuple)):
            return cls._viele(wert.elts)
        if isinstance(wert, ast.Dict):
            return cls._viele(wert.values)
        if isinstance(wert, (ast.ListComp, ast.SetComp)):
            return cls._viele([wert.elt])
        return cls._viele([wert.value]) if isinstance(wert, ast.DictComp) else []

    @classmethod
    def _viele(cls, eintraege):
        namen = [kurzname(e.func) for e in eintraege if isinstance(e, ast.Call)]
        return [(n, "0..*") for n in dict.fromkeys(namen) if n[:1].isupper()]

    @staticmethod
    def _klassen_als_wert(wert):
        teile = [wert]
        if isinstance(wert, (ast.Tuple, ast.List, ast.Set)):
            teile = wert.elts
        elif isinstance(wert, ast.Dict):
            teile = wert.values
        namen = [kurzname(t) for t in teile if isinstance(t, (ast.Name, ast.Attribute))]
        return [n for n in dict.fromkeys(namen) if n[:1].isupper()]

    @classmethod
    def bezuege(cls, annotation, viel="1"):
        """Welche Klassen nennt ein Typ, und wie viele davon?

        ``Regel`` → 1, ``Regel | None`` → 0..1, ``list[Regel]`` → 0..*.
        """
        if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
            try:
                return cls.bezuege(ast.parse(annotation.value, mode="eval").body, viel)
            except SyntaxError:
                return []
        if isinstance(annotation, (ast.Name, ast.Attribute)):
            name = kurzname(annotation)
            return [(name, viel)] if name[:1].isupper() else []
        if isinstance(annotation, ast.BinOp):
            seiten = [annotation.left, annotation.right]
            leer = any(isinstance(s, ast.Constant) and s.value is None for s in seiten)
            weiter = "0..1" if leer and viel == "1" else viel
            return [b for s in seiten for b in cls.bezuege(s, weiter)]
        if isinstance(annotation, ast.Subscript):
            aussen = kurzname(annotation.value)
            if aussen in NUR_GENANNT:
                return []
            weiter = "0..*" if aussen in VIELE else "0..1" if aussen == "Optional" and viel == "1" else viel
            innen = annotation.slice
            teile = innen.elts if isinstance(innen, ast.Tuple) else [innen]
            selbst = [] if aussen in VIELE else [(aussen, viel)] if aussen[:1].isupper() else []
            return selbst + [b for t in teile for b in cls.bezuege(t, weiter)]
        return []

    # ── Operationen ──────────────────────────────────────────────

    def _operation(self, f):
        marken = {kurzname(d) for d in f.decorator_list}
        if marken & {"setter", "deleter"}:
            return
        nennt = [name for name, _viel in self.bezuege(f.returns)] if f.returns else []
        if marken & {"property", "cached_property"}:
            self.attribute.setdefault(
                f.name, Attribut(f.name, quelltext(f.returns), "", Attribut.BERECHNET, nennt=nennt)
            )
            return
        self.operationen.append(
            Operation(
                f.name,
                self._parameter(f.args, "staticmethod" not in marken),
                quelltext(f.returns),
                bool(marken & {"staticmethod", "classmethod"}),
                "abstractmethod" in marken,
                nennt,
            )
        )

    @staticmethod
    def _parameter(a, mit_selbst):
        vorn = a.posonlyargs + a.args
        vorgaben = [None] * (len(vorn) - len(a.defaults)) + a.defaults

        def text(p, vorgabe=None):
            if vorgabe is None:
                return quelltext(p)
            return quelltext(p) + (" = " if p.annotation else "=") + quelltext(vorgabe)

        aus = []
        for nr, (p, vorgabe) in enumerate(zip(vorn, vorgaben)):  # noqa: B905
            if nr or not mit_selbst:
                aus.append(text(p, vorgabe))
            if nr + 1 == len(a.posonlyargs):
                aus.append("/")
        if a.vararg:
            aus.append("*" + quelltext(a.vararg))
        elif a.kwonlyargs:
            aus.append("*")
        aus += [text(p, v) for p, v in zip(a.kwonlyargs, a.kw_defaults)]  # noqa: B905
        if a.kwarg:
            aus.append("**" + quelltext(a.kwarg))
        return aus


__all__ = ["Attribut", "Operation", "Gliederleser", "kurzname", "quelltext"]
