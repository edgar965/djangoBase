# Aktionsprotokoll: was der Benutzer im Browser tut

Jede Bedienung steht als Zeile in `logs/client.log` und unter Hilfe → Logs → „Browser“. Vorlage war 3DTools
(`aktionsprotokoll.js`, 12.10.2026); in djangoBase seit dem 21.12.2026.

## Einschalten
Ein Schlüssel in `DJANGOBASE`, danach den Server neu starten:

| Wert | Wirkung |
|---|---|
| `"aktionslog": True` | alles, auch die Werte aus Textfeldern |
| `"aktionslog": "ohne_inhalte"` | für Seiten mit Personendaten: was bedient wurde, aber nicht, was darin steht |
| `"aktionslog": "ids"` | für alle Besucher eines öffentlichen Servers: wie `ohne_inhalte`, Personendaten als Kennungen |
| `False` oder kein Eintrag | aus; es ändert sich nichts |

Middleware, Logdatei und der Eintrag unter Hilfe → Logs kommen von selbst (`Aktionslog.einschalten`, aufgerufen in
`apps.py`). `client.log` liegt neben `django.log`. Eine ältere Kopie von djangoBase auf einem Server ignoriert den
Schlüssel.

**Nur bestimmte Konten:** `"aktionslog_konten": ["edgar"]` protokolliert nur diese Benutzernamen; alle anderen bekommen
das Skript nicht, und ihre Meldungen nimmt der Server nicht an (404). Ohne Eintrag oder mit `None` gilt es für alle.

**Öffentliche Server** (staynestor.com, walkhop.com, noisespy.com): `"ids"` für alle (Edgar, 21.12.2026: „Kannst du das
Logging für alle einschalten und die Personendaten irgendwie verschlüsseln als IDs?“). Lokal bleibt es bei `ohne_inhalte`
oder `True`. Auf WalkHop liegt eine ältere djangoBase-Kopie, in die nur diese Funktion kam; dort bindet
`aktionslog_middleware.py` das Skript über `static()` mit fester Fassung ein (`?v=20261222`, bei jeder Änderung am Skript
hochzählen). Die nächste vollständige Übertragung ersetzt das von selbst. NoiseSpy hat seit 22.12.2026 das ganze
djangoBase.

**3DTools** hat sein eigenes Aktionsprotokoll in derselben Datei; beide zusammen schrieben jeden Klick doppelt.

## Was darin steht
`[Adresse] [Tab] aktion - Einzelheiten`, zum Beispiel:

```
2026-12-21 21:10:04 [INFO] djangobase.client: [/spiele/eroberung/spiel/] [k3x9] klick - button „Zug beenden“ in #eroberung-knoepfe
```

Seite geöffnet und verlassen, Klicks, geänderte Felder mit neuem Wert, Enter/Escape/Kürzel, abgeschickte Formulare,
Meldungsfenster, Fehler im Skript. Ist der Server weg, kommen die Meldungen nach („vor 12 s“). Browser und Version bei
`seite_offen` ergänzt der Server aus dem Kopf `User-Agent` (`Aktionslog.browser`).

**§ 25 TDDDG** (22.12.2026): Das Skript liest nichts aus dem Gerät (kein `navigator`, keine Sichtbarkeit des Tabs) und
speichert dort nichts. Auslesen per Skript gilt als Zugriff auf das Endgerät und bräuchte eine Einwilligung (DSK,
Orientierungshilfe Digitale Dienste, Rn. 24 und 78). Neue Meldungen dürfen nur festhalten, was auf der eigenen Seite
geschieht.

**Nie darin:** getippter Text Zeichen für Zeichen, Kennwörter, Dateien, versteckte Felder, Zahlungs- und Einmalcode-Felder
und alles in einem Element mit `data-nicht-protokollieren`.

**„ohne_inhalte“** lässt außerdem weg: Werte von Feldern (es steht nur die Zahl der Zeichen oder der wievielte Eintrag
einer Auswahl), Text von Links, Tabellenzeilen und Flächen (bei Links steht die Adresse, bei fremden nur der Rechner, bei
`mailto:` und `tel:` nur die Art), Text von Meldungsfenstern und
Werte hinter `?` in der Adresse. Beschriftungen von Knöpfen und Reitern und Skriptfehler stehen weiter darin.

## Kennungen (`ids`)
```
[/m/T-81c2d40e6a/gaeste/17/] [k3x9] [U-3f9a1c07be] klick - button#speichern „Speichern“ in #gast
```
- `U-…` ist ein Konto, `gast` ein Besucher ohne Anmeldung. `T-…` ist ein Text oder ein Stück Adresse. Gleiches bekommt
  immer dieselbe Kennung (HMAC mit `SECRET_KEY`), auf jedem Server eine andere.
- Lesbar bleiben nur Beschriftungen, die als Ganzes in einer Vorlage oder einem Skript des Projekts stehen
  (`aktionslog_wortschatz.py`), feste Teile der Adresse laut `urls.py`, Nummern von Datensätzen und Fehlermeldungen des
  Browsers. Mailadressen, Telefonnummern, IBAN und Zugangsschlüssel werden überall ersetzt.
- Ersetzt wird auf dem Server (`aktionslog_kennung.py`), vor dem Schreiben. Der Klartext eines Feldes verlässt den
  Browser nicht, nur die Zahl der Zeichen.
- Jeden Tag eine Datei (`client.log.2026-12-20`), nach 14 Tagen gelöscht, höchstens 20 MB am Tag
  (`aktionslog_tagesdatei.py`). Fehler aus dem Browser stehen nicht in `error.log`.
- Das ist pseudonym, nicht anonym: Wer den Schlüssel hat, findet ein Konto wieder, und dafür gilt die DSGVO weiter.
  Kennung eines Kontos: `Kennungen.konto(benutzer)` in `manage.py shell` auf dem jeweiligen Server.

## Eigene Meldungen einer Seite
```js
(window.djbAktionslog ??= []).push({ aktion: 'zug', detail: 'Blau greift an', stufe: 'info' });
```
Stufen: `info`, `warning`, `error` (steht auch in `error.log`).
