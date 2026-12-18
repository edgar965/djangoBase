/* TabellenDatum - deutsche Datumsangaben als Sortierschlüssel (seit 19.12.2026).
   ==========================================================================
   Vorher las ``TabellenSortierung._zahl`` „16.12.2026" als deutsche Zahl
   16122026 (jeder Punkt gilt dort als Tausenderzeichen). Sortiert wurde damit
   nach dem TAG: „01.12.2026" stand vor „31.01.2025". Jede Tabelle brauchte ein
   ``data-sort`` am Datum (Befund assistant 19.12.2026, Mailsuche und Gewerbe).

   Erkannt am ANFANG der Zelle, Ergebnis JJJJMMTThhmmss als Zahl:
     "16.12.2026"  "1.2.2026"  "16.12.2026 03:47"  "16.12.2026, 03:47:12"
     (toLocaleString 'de-DE')  "09.11.2026 (überfällig)"  "16.12.2026 · E-Mail"
     "Dez. 2025"  "Dezember 2025"  "März 2024"   (Monat: Tag 0, steht vor dem 1.)

   Text dahinter ist erlaubt, nur nicht Ziffer oder Punkt: "16.12.2026.pdf" ist
   ein Dateiname. Nur vierstellige Jahre - "1.10.20" bleibt eine Versionsnummer.
   Ohne Jahr ("16.12. 03:47") ist die Folge über den Jahreswechsel offen; dort
   bleibt ``data-sort`` nötig. Unmögliche Werte ("45.13.2026") sind kein Datum. */

const TAG = /^(\d{1,2})\.(\d{1,2})\.(\d{4})(?![\d.])(?:,?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?(?![\d:]))?/;
const MONAT = new RegExp('^(Jan(?:uar)?|Feb(?:ruar)?|Mär(?:z)?|Apr(?:il)?|Mai|Jun(?:i)?|Jul(?:i)?'
  + '|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Okt(?:ober)?|Nov(?:ember)?|Dez(?:ember)?)\\.?\\s+(\\d{4})(?![\\d.])', 'i');
const MONATE = ['jan', 'feb', 'mär', 'apr', 'mai', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dez'];

export class TabellenDatum {

  /** "16.12.2026 03:47" -> 20261216034700; kein deutsches Datum -> null. */
  static wert(text) {
    if (typeof text !== 'string') return null;
    const t = text.trim();
    const d = t.match(TAG);
    if (d) {
      const [tag, monat, jahr, std, min, sek] = d.slice(1).map(x => Number(x || 0));
      const moeglich = monat >= 1 && monat <= 12 && tag >= 1 && tag <= 31
        && std <= 23 && min <= 59 && sek <= 59;
      return moeglich ? TabellenDatum._schluessel(jahr, monat, tag, std, min, sek) : null;
    }
    const m = t.match(MONAT);
    if (!m) return null;
    const monat = MONATE.indexOf(m[1].slice(0, 3).toLowerCase()) + 1;
    return TabellenDatum._schluessel(Number(m[2]), monat, 0, 0, 0, 0);
  }

  static _schluessel(jahr, monat, tag, std, min, sek) {
    return ((((jahr * 100 + monat) * 100 + tag) * 100 + std) * 100 + min) * 100 + sek;
  }
}
