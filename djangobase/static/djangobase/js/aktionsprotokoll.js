/**
 * Aktionsprotokoll — jede Bedienung im Browser ins Serverprotokoll (`logs/client.log`), auf jeder Seite.
 *
 * Edgar, 21.12.2026: „Mache Logging … zum Beispiel bei 3D-Tools: Da ist alles in Logs, was der User macht. Alles im Log
 * auf dem Server.“ Vorlage ist `aktionsprotokoll.js` aus 3DTools (12.10.2026). Eingehängt von
 * `aktionslog_middleware.py`; ohne sie lädt keine Seite dieses Modul. Beschreibung: `doku/aktionslog.md`. Mit
 * `"aktionslog": "ohne_inhalte"` fehlt, was in Feldern, Links, Zeilen und Meldungsfenstern steht (Personendaten). Mit
 * `"ids"` ebenso, und was als „Text“ oder ⟦Adresse⟧ hinausgeht, ersetzt der Server durch Kennungen.
 *
 *   seite_offen / seite_verlassen   Adresse; Browser und Version ergänzt der Server aus dem Kopf `User-Agent`
 *   klick / rechtsklick             Knopf, Link, Feld oder Fläche; `GESPERRT` bei gesperrtem Knopf
 *   aenderung                       Auswahl, Häkchen, Schieber, Textfeld nach dem Verlassen, mit dem neuen Wert
 *   taste                           nur Enter, Escape, Entf, F-Tasten und Strg/Alt-Kürzel, nie getippter Text
 *   absenden                        ein Formular
 *   alert / confirm / prompt        der gezeigte Text, bei confirm und prompt die Antwort
 *   js_fehler / js_ablehnung / lade_fehler
 *   adresse                         `#`-Wechsel
 *
 * § 25 TDDDG (22.12.2026, Orientierungshilfe Digitale Dienste der DSK, Rn. 24 und 78): Das Modul liest keine
 * Eigenschaften des Geräts oder Browsers aus (kein `navigator`, keine Sichtbarkeit) und speichert dort nichts.
 *
 * Eigene Meldungen einer Seite: `(window.djbAktionslog ??= []).push({ aktion, detail, stufe })`. Das geht auch, bevor
 * dieses Modul geladen ist. Nie protokolliert werden Kennwörter, Dateien, Zahlungs- und Einmalcode-Felder und alles in
 * einem Element mit `data-nicht-protokollieren`.
 */

const SKRIPT = document.querySelector('script[data-djb-aktionslog]');
// Das unveränderte fetch: Die Testaufzeichnung ersetzt es und schriebe sonst diese Meldungen mit auf.
const holen = window.fetch.bind(window);

/** Sammelt Meldungen und schickt sie im Paket; ist der Server weg, bleiben sie liegen und kommen nach. */
class Versand {
  static TAKT_MS = 1000;
  static PAUSE_MS = 3000;
  static HOECHSTENS = 500;
  static JE_PAKET = 100;

  constructor(ziel, kopf) {
    Object.assign(this, { ziel, kopf });
    this.puffer = [];
    this.uhr = null;
    this.unterwegs = false;
    this.verworfen = 0;
    this.ausfallSeit = null;
  }

  merken(aktion, detail, stufe) {
    this.puffer.push({ aktion, detail, stufe, zeit: performance.now() });
    if (this.puffer.length > Versand.HOECHSTENS) {
      this.puffer.shift();
      this.verworfen += 1;
    }
    this.stellen(Versand.TAKT_MS);
  }

  stellen(ms) {
    if (this.uhr === null) this.uhr = setTimeout(() => this.senden(), ms);
  }

  rumpf(eintraege) {
    const jetzt = performance.now();
    return JSON.stringify({
      ...this.kopf,
      eintraege: eintraege.map(({ zeit, ...rest }) => ({ ...rest, alter_ms: Math.round(jetzt - zeit) })),
    });
  }

  async senden() {
    this.uhr = null;
    if (this.unterwegs || !this.puffer.length) return;
    this.unterwegs = true;
    const paket = this.puffer.slice(0, Versand.JE_PAKET);
    try {
      await holen(this.ziel, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: this.rumpf(paket) });
      // Eine Antwort mit Fehlerstatus heißt: Der Server ist da. Nicht noch einmal schicken.
      this.puffer = this.puffer.filter((e) => !paket.includes(e));
      this.wiederDa();
    } catch {
      this.ausfallSeit ??= performance.now();
    }
    this.unterwegs = false;
    if (this.puffer.length) this.stellen(this.ausfallSeit === null ? 0 : Versand.PAUSE_MS);
  }

  wiederDa() {
    if (this.ausfallSeit === null) return;
    const sekunden = Math.round((performance.now() - this.ausfallSeit) / 1000);
    const verworfen = this.verworfen ? `, ${this.verworfen} Meldungen verworfen` : '';
    this.ausfallSeit = null;
    this.verworfen = 0;
    this.merken('verbindung_unterbrochen', `Server ${sekunden} s nicht erreichbar${verworfen}`, 'warning');
  }

  /** Die Seite geht zu: `keepalive` überlebt das, fasst aber nur 64 KB. */
  letzte() {
    const paket = this.puffer.splice(0, this.puffer.length).slice(-Versand.JE_PAKET);
    if (!paket.length) return;
    holen(this.ziel, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: this.rumpf(paket), keepalive: true })
      .catch(() => {});
  }
}

export class Aktionsprotokoll {
  static INTERAKTIV = 'button, a[href], [role="tab"], [role="button"], summary, select, input, textarea, label, [data-aktion]';
  static GEHEIM = 'input[type=password], input[type=file], input[type=hidden], [autocomplete^="cc-"], [autocomplete*="password"], [autocomplete="one-time-code"], [data-nicht-protokollieren], [data-nicht-protokollieren] *';
  // Deren Beschriftung steht auch ohne Inhalte im Protokoll.
  static KNOPF = 'button, [role="tab"], [role="button"], summary';
  static TEXT_MAX = 60;
  static WERT_MAX = 80;
  static SPAET_MS = 300;

  constructor(ziel, inhalte = true, ids = false) {
    Object.assign(this, { inhalte, ids });
    // Mehrere Tabs derselben Seite: Jeder hat seine Kennung.
    const tab = Math.random().toString(36).slice(2, 6);
    this.versand = new Versand(ziel, { seite: location.pathname, tab });
  }

  melden(aktion, detail = '', stufe = 'info') {
    this.versand.merken(aktion, String(detail), stufe);
  }

  anmelden() {
    // Browser und Version ergänzt der Server aus dem Kopf der Anfrage (`Aktionslog.browser`), nicht dieses Skript.
    this.melden('seite_offen', this.adresse());
    // Erfassungsphase: Die Bedienung steht im Protokoll, auch wenn ein Zuhörer weiter unten sie schluckt.
    const hoeren = (art, tun, wo = document) => wo.addEventListener(art, (e) => this.sicher(tun, e), true);
    hoeren('click', this.klick);
    hoeren('contextmenu', this.rechtsklick);
    hoeren('change', this.aenderung);
    hoeren('keydown', this.taste);
    hoeren('submit', this.absenden);
    hoeren('hashchange', () => this.melden('adresse', this.adresse()), window);
    hoeren('error', this.fehler, window);
    hoeren('unhandledrejection', (e) => this.melden('js_ablehnung', this.fehlertext(e.reason, e.reason?.message || e.reason), 'error'), window);
    window.addEventListener('pagehide', () => {
      this.melden('seite_verlassen', this.pfad(location.href));
      this.versand.letzte();
    });
    this.dialoge();
    this.eigeneMeldungen();
  }

  /** Ein Fehler im Protokoll darf die Bedienung nicht stören. */
  sicher(tun, ereignis) {
    try {
      tun.call(this, ereignis);
    } catch (fehler) {
      console.debug('Aktionsprotokoll:', fehler);
    }
  }

  /** `window.djbAktionslog`: Was schon darin liegt, geht hinaus; ab jetzt schickt `push` gleich. */
  eigeneMeldungen() {
    const push = (...meldungen) => {
      for (const m of meldungen) this.melden(m.aktion, this.ids && m.detail ? this.zitat(m.detail) : m.detail, m.stufe);
      return 0;
    };
    push(...(window.djbAktionslog || []));
    window.djbAktionslog = { push };
  }

  // --- Beschreiben

  adresse() {
    if (this.inhalte) return location.host + location.pathname + location.search + location.hash;
    const namen = [...new URLSearchParams(location.search).keys()];
    return location.host + this.pfad(location.href) + (namen.length ? `?${namen.map((n) => `${n}=…`).join('&')}` : '');
  }

  /** Eigene Seiten: der Pfad. Fremde: nur der Rechner. `mailto:` und `tel:`: nur die Art, dahinter steht eine Person. */
  pfad(adresse) {
    if (!URL.canParse(adresse, location.href)) return '?';
    const url = new URL(adresse, location.href);
    if (!/^https?:$/.test(url.protocol)) return `${url.protocol}…`;
    if (url.origin !== location.origin) return url.host;
    return this.ids ? `⟦${url.pathname}⟧` : url.pathname;
  }

  /** Mit Kennungen prüft der Server, was zwischen „ und “ steht. */
  zitat(text) {
    return `„${String(text).replace(/[„“⟦⟧]/g, "'")}“`;
  }

  /** Meldungen des Browsers bleiben lesbar; in selbst geworfenen kann ein Name stehen. */
  fehlertext(fehler, meldung) {
    const text = String(meldung).slice(0, 300);
    const vomBrowser = [TypeError, ReferenceError, RangeError].some((art) => fehler instanceof art) || text === 'Script error.';
    return !this.ids || vomBrowser ? text : `${fehler?.name ?? 'Fehler'} ${this.zitat(text)}`;
  }

  /** Der Text eines Meldungsfensters; ohne Inhalte nur seine Länge. */
  meldungstext(text) {
    if (this.ids) return this.zitat(text.slice(0, 200));
    return this.inhalte ? JSON.stringify(text.slice(0, 200)) : `(${text.length} Zeichen)`;
  }

  /** `button#spiel-neu „Neue Partie“ in #kopf` */
  beschreiben(el) {
    const eingabe = el.matches('input, select, textarea');
    const art = el.tagName.toLowerCase() + (eingabe && el.type ? `:${el.type}` : '');
    const name = el.id ? `#${el.id}` : (el.getAttribute('name') ? `[name=${el.getAttribute('name')}]` : '');
    const zeigbar = ([, v]) => this.inhalte || /^\d{0,9}$/.test(v);
    const daten = Object.entries(el.dataset || {}).filter(zeigbar).slice(0, 3).map(([k, v]) => ` ${k}=${String(v).slice(0, 30)}`).join('');
    let roh = '';
    if (eingabe) roh = el.getAttribute('aria-label') || el.closest('label')?.[this.inhalte ? 'textContent' : 'title'] || el.title || el.placeholder;
    else if (this.inhalte || el.matches(Aktionsprotokoll.KNOPF)) roh = el.textContent;
    const text = (roh || '').replace(/\s+/g, ' ').trim().slice(0, Aktionsprotokoll.TEXT_MAX);
    const eltern = el.id ? null : el.parentElement?.closest('[id]');
    const ziel = !this.inhalte && el.matches('a[href]') ? ` → ${this.pfad(el.getAttribute('href'))}` : '';
    return `${art}${name}${daten}${text ? ` ${this.zitat(text)}` : ''}${ziel}${eltern ? ` in #${eltern.id}` : ''}`;
  }

  wert(el) {
    if (el.matches(Aktionsprotokoll.GEHEIM)) return '…';
    if (el.type === 'checkbox' || el.type === 'radio') return String(el.checked);
    if (!this.inhalte) return el.tagName === 'SELECT' ? `Eintrag ${el.selectedIndex + 1} von ${el.options.length}` : `(${el.value.length} Zeichen)`;
    if (el.tagName === 'SELECT') return JSON.stringify(el.selectedOptions[0]?.textContent.trim().slice(0, Aktionsprotokoll.WERT_MAX) ?? '');
    return JSON.stringify(String(el.value).slice(0, Aktionsprotokoll.WERT_MAX));
  }

  /** Das bedienbare Element unter dem Zeiger, sonst eines mit Daten (Feld eines Bretts), sonst das getroffene selbst. */
  ziel(e) {
    if (!(e.target instanceof Element)) return null;
    const daten = [];
    for (let el = e.target; el && daten.length < 4; el = el.parentElement) if (Object.keys(el.dataset || {}).length) daten.push(el);
    const el = e.target.closest(Aktionsprotokoll.INTERAKTIV) || daten[0] || e.target;
    return el.closest('[data-nicht-protokollieren]') ? null : el;
  }

  // --- Ereignisse

  klick(e) {
    const el = this.ziel(e);
    if (!el) return;
    const spaet = Math.round(performance.now() - e.timeStamp);
    const rest = [el.disabled && 'GESPERRT', !e.isTrusted && 'per Skript', spaet >= Aktionsprotokoll.SPAET_MS && `${spaet} ms verzögert`];
    this.melden('klick', [this.beschreiben(el), ...rest.filter(Boolean)].join(' · '));
  }

  rechtsklick(e) {
    const el = this.ziel(e);
    if (el) this.melden('rechtsklick', this.beschreiben(el));
  }

  aenderung(e) {
    if (e.target instanceof Element && e.target.matches('input, select, textarea')) {
      this.melden('aenderung', `${this.beschreiben(e.target)} = ${this.wert(e.target)}`);
    }
  }

  taste(e) {
    if (e.repeat || ['Shift', 'Control', 'Alt', 'Meta', 'AltGraph'].includes(e.key)) return;
    const kuerzel = (e.ctrlKey || e.altKey || e.metaKey) && !e.getModifierState('AltGraph');
    if (!kuerzel && !['Enter', 'Escape', 'Delete'].includes(e.key) && !/^F\d+$/.test(e.key)) return;
    const tasten = [e.ctrlKey && 'Strg', e.altKey && 'Alt', e.metaKey && 'Meta', e.shiftKey && 'Umschalt', e.key].filter(Boolean).join('+');
    this.melden('taste', `${tasten} auf ${e.target instanceof Element ? this.beschreiben(e.target) : 'Seite'}`);
  }

  absenden(e) {
    if (e.target instanceof Element) this.melden('absenden', `${this.beschreiben(e.target)} → ${this.inhalte ? e.target.getAttribute('action') || location.pathname : this.pfad(e.target.getAttribute('action') || location.href)}`);
  }

  /** Auch Skripte und Stile, die nicht ankamen; ein Ladefehler steigt nicht auf, darum die Erfassungsphase. */
  fehler(e) {
    if (e.target && e.target !== window) {
      const quelle = String(e.target.src || e.target.href || '');
      this.melden('lade_fehler', quelle && !this.inhalte ? this.pfad(quelle) : (quelle || e.target.tagName).slice(-160), 'error');
    } else this.melden('js_fehler', `${this.fehlertext(e.error, e.message)} @ ${String(e.filename || '').split('/').pop()}:${e.lineno}`, 'error');
  }

  dialoge() {
    for (const name of ['alert', 'confirm', 'prompt']) {
      const original = window[name].bind(window);
      window[name] = (...args) => {
        const text = this.meldungstext(String(args[0] ?? ''));
        const antwort = original(...args);
        this.melden(name, name === 'alert' ? text : `${text} → ${name === 'prompt' && antwort !== null ? 'Eingabe' : antwort}`);
        return antwort;
      };
    }
  }
}

if (SKRIPT) new Aktionsprotokoll(SKRIPT.dataset.djbAktionslog, SKRIPT.dataset.djbInhalte !== 'nein', SKRIPT.dataset.djbIds === 'ja').anmelden();
