"""djangobase.gpu_prozesse - welcher Prozess die Grafikkarte belegt (Ressourcenleiste 2).

Edgar 25.12.2026: „An zweiter Stelle sollte der aktuelle Prozess erscheinen, mit Prozentanzahl, der die meiste
Performance der GPU belegt. Bei Klick soll eine Liste erscheinen mit den restlichen Prozessen auf der GPU.“

Quelle ist ``nvidia-smi pmon -c 1 -s um``: je Prozess der Anteil der Rechenwerke (Spalte ``sm``)
und, wo der Treiber es liefert, der belegte Kartenspeicher (``fb``, unter Windows/WDDM meist 0).
Gemessen 25.12.2026 auf Eds11-Buero (Windows 11): ein Aufruf 0,15 bis 0,37 s; ein rechnender
python.exe stand bei 98 %, der Windows-Zähler ``\\GPU Engine(*)\\Utilization Percentage`` zeigte
für dieselbe PID 96 %. pmon läuft auch unter Linux, der Zähler nicht.

Wie die Gesamtlast ist auch der Wert je Prozess ein Momentwert; gemittelt wird über dieselbe
Fensterbreite wie in ``SystemStats.FENSTER``. Gezeigt werden Prozesse mit Last und reine
Rechenprozesse (Typ ``C``), nicht die vielen Fenster-Programme, die nur einen leeren
Grafik-Kontext halten (Typ ``C+G`` ohne Last).
"""

import subprocess
from pathlib import PurePath

#: So viele Messungen je Prozess werden gemittelt (wie ``SystemStats.FENSTER``).
FENSTER = 5


def _ohne_fenster():
    from .system_stats import ohne_fenster

    return ohne_fenster()


class GpuProzesse:
    """Prozesse auf der Karte, nach Last absteigend: ``[{pid, name, befehl, prozent, vram_mb}]``."""

    _verlauf: dict[int, list[float]] = {}

    @classmethod
    def lesen(cls) -> list[dict] | None:
        """``None``, wenn nvidia-smi fehlt oder pmon nichts liefert."""
        zeilen = cls._pmon()
        if zeilen is None:
            return None
        prozesse = []
        for pid, typ, sm, fb in zeilen:
            prozent = cls._glaetten(pid, sm)
            if prozent > 0 or typ == "C":
                name, befehl = cls._name(pid)
                prozesse.append(
                    {"pid": pid, "name": name, "befehl": befehl, "prozent": prozent, "vram_mb": fb}
                )
        for pid in set(cls._verlauf) - {z[0] for z in zeilen}:  # beendete Prozesse vergessen
            del cls._verlauf[pid]
        prozesse.sort(key=lambda p: (-p["prozent"], p["name"]))
        return prozesse

    @staticmethod
    def _pmon() -> list[tuple[int, str, float, int]] | None:
        """→ [(pid, Typ, sm %, fb MB)]; ``-`` zählt als 0."""
        try:
            r = subprocess.run(
                ["nvidia-smi", "pmon", "-c", "1", "-s", "um"],
                capture_output=True,
                text=True,
                timeout=3,
                **_ohne_fenster(),
            )
        except (subprocess.TimeoutExpired, OSError):
            return None
        if r.returncode != 0:
            return None
        kopf, zeilen = None, []
        for zeile in (r.stdout or "").splitlines():
            teile = zeile.split()
            if zeile.startswith("#"):
                kopf = kopf or teile[1:]  # erste Kopfzeile: gpu pid type sm mem … fb … command
                continue
            if not kopf or len(teile) < len(kopf) - 1:
                continue
            spalte = dict(zip(kopf, teile, strict=False))
            try:
                pid = int(spalte["pid"])
            except (KeyError, ValueError):
                continue
            zeilen.append(
                (pid, spalte.get("type", ""), _zahl(spalte.get("sm")), int(_zahl(spalte.get("fb"))))
            )
        return zeilen

    @classmethod
    def _glaetten(cls, pid: int, wert: float) -> float:
        reihe = cls._verlauf.setdefault(pid, [])
        reihe.append(wert)
        del reihe[:-FENSTER]
        return round(sum(reihe) / len(reihe), 1)

    @staticmethod
    def _name(pid: int) -> tuple[str, str]:
        """Kurzname für die Leiste und die Befehlszeile für den Tooltip.

        Bei Python das Skript oder Modul, sonst hieße jeder Eintrag „python.exe“."""
        try:
            import psutil

            p = psutil.Process(pid)
            exe, args = p.name(), p.cmdline()
        except Exception:  # noqa: BLE001 - Prozess weg, kein Zugriff oder psutil fehlt
            return f"PID {pid}", ""
        befehl = " ".join(args)[:400]
        kurz = PurePath(exe).stem
        if kurz.lower().startswith("python"):
            for i, a in enumerate(args[1:], 1):
                if a == "-m" and i + 1 < len(args):
                    return args[i + 1], befehl
                if a.endswith(".py"):
                    name = PurePath(a).name
                    if name == "manage.py" and i + 1 < len(args):
                        name += " " + args[i + 1]
                    return name, befehl
        return kurz, befehl


def _zahl(text) -> float:
    try:
        return float(text)
    except (TypeError, ValueError):
        return 0.0
