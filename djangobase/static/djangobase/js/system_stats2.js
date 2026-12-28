/* SystemStatsLeiste2 - Ressourcenleiste 2: wie Leiste 1, dazu an zweiter Stelle der Prozess,
   der die Grafikkarte am meisten belegt, mit Prozent. Ein Klick zeigt die Tabelle aller Prozesse
   (gpu_prozesstabelle.js).
   ==========================================================================
   Edgar 25.12.2026: „An zweiter Stelle sollte der aktuelle Prozess erscheinen, mit Prozentanzahl …
   Bei Klick soll eine Liste erscheinen mit den restlichen Prozessen auf der GPU … Die Maximalbreite
   soll aber nicht größer sein als die der anderen Ressourcenanzeigen. Nur bei Klick, wo die Liste
   erscheint, kann die Liste breiter sein.“

   Gewählt wird im Projekt mit DJANGOBASE["ressourcenleiste"] = 2; nur dann liefert der Endpunkt
   `gpu_prozesse` (djangobase/gpu_prozesse.py, nvidia-smi pmon). Leiste 1 (system_stats.js) bleibt.

       import { SystemStatsLeiste2 } from "{% fassungspfad 'djangobase/js/system_stats2.js' %}";
       SystemStatsLeiste2.binden('mein-ziel');
   ========================================================================== */

import { SystemStatsLeiste } from './system_stats.js';
import { GpuProzessTabelle } from './gpu_prozesstabelle.js';

export class SystemStatsLeiste2 extends SystemStatsLeiste {
  static CSS2 = `
.ss-pill.ss-proz { cursor:pointer; min-width:0 }
.ss-pill.ss-proz:focus-visible { outline:1px solid var(--accent) }
.ss-pill.ss-proz .ss-proz-name { min-width:0; flex:1 1 auto; overflow:hidden; text-overflow:ellipsis;
  white-space:nowrap; text-transform:none; letter-spacing:0; font-size:.68rem }
.ss-pill.ss-proz .ss-num, .ss-pill.ss-proz .ss-icon { flex:none }
.ss-pill.ss-proz .ss-bar { display:none }
.ss-liste { position:fixed; z-index:1080; min-width:16rem; max-width:96vw; max-height:60vh;
  overflow:auto; background:var(--db-bg, #0d1117); border-radius:.5rem;
  border:1px solid rgba(var(--fg-rgb, 224,232,240),.25);
  box-shadow:0 .5rem 1.5rem rgba(0,0,0,.45); padding:.4rem .5rem; font-size:.78rem;
  color:rgba(var(--fg-rgb, 224,232,240),.9) }
.ss-liste[hidden], .ss-liste [hidden] { display:none }
.ss-liste .ss-liste-kopf { font-size:.62rem; text-transform:uppercase; letter-spacing:.04em; font-weight:700;
  color:rgba(var(--fg-rgb, 224,232,240),.5); margin:0 0 .3rem }
.ss-liste table { border-collapse:collapse }
.ss-liste th, .ss-liste td { box-sizing:border-box; padding:.18rem .35rem; text-align:left;
  vertical-align:top }
.ss-liste th { font-size:.66rem; font-weight:600; white-space:normal;
  color:rgba(var(--fg-rgb, 224,232,240),.6); border-bottom:1px solid rgba(var(--fg-rgb, 224,232,240),.25) }
.ss-liste td { overflow-wrap:anywhere; font-variant-numeric:tabular-nums }
.ss-liste tbody tr + tr td { border-top:1px solid rgba(var(--fg-rgb, 224,232,240),.08) }
.ss-liste th.num, .ss-liste td.num { text-align:right }
.ss-liste td.num { white-space:nowrap }
.ss-liste .ss-liste-leer { color:rgba(var(--fg-rgb, 224,232,240),.6) }
`;

  static _prozesse = null;

  static binden(zielId) {
    // Eine Adresse, die das Template hier setzt, gilt auch für den Abruf der Grundklasse (_holen fragt dort).
    if (Object.hasOwn(this, 'URL')) SystemStatsLeiste.URL = this.URL;
    const el = super.binden(zielId);
    if (!el) return el;
    this._stil2Setzen();
    const gpu = el.querySelector('.ss-pill[data-k="gpu"]');
    const pill = document.createElement('span');
    pill.className = 'ss-pill ss-proz';
    pill.dataset.k = 'proz';
    pill.tabIndex = 0;
    pill.setAttribute('role', 'button');
    pill.setAttribute('aria-haspopup', 'true');
    pill.dataset.tip = 'Prozess mit der größten Last auf der Grafikkarte – Klick: Tabelle aller Prozesse';
    pill.innerHTML = '<span class="ss-icon"><i class="bi bi-activity"></i></span>'
      + '<span class="ss-label ss-proz-name">–</span>'
      + '<span class="ss-bar"><span class="ss-fill"></span></span>'
      + '<span class="ss-num">–</span>';
    gpu.after(pill);
    const liste = document.createElement('div');
    liste.className = 'ss-liste';
    liste.hidden = true;
    document.body.appendChild(liste);
    this._liste = liste;
    this._tabelle = new GpuProzessTabelle(liste);
    pill.addEventListener('click', (e) => { e.stopPropagation(); this._listeUmschalten(); });
    pill.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this._listeUmschalten(); }
    });
    // Wer eine Spalte zieht und außerhalb loslässt, löst einen Klick auf dem gemeinsamen Vorfahren aus
    // (body); der darf die Tabelle nicht schließen. Darum zählt, wo die Maus gedrückt wurde.
    let druckInListe = false;
    document.addEventListener('mousedown', (e) => { druckInListe = liste.contains(e.target); }, true);
    document.addEventListener('click', (e) => {
      if (!druckInListe && !liste.contains(e.target)) this._listeZu();
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') this._listeZu(); });
    window.addEventListener('resize', () => this._listeZu());
    return el;
  }

  static _stil2Setzen() {
    if (document.getElementById('sysstats2-css')) return;
    const s = document.createElement('style');
    s.id = 'sysstats2-css';
    s.textContent = this.CSS2;
    document.head.appendChild(s);
  }

  /** Nach jedem Abruf (Haken der Grundklasse): Pill an zweiter Stelle und, wenn offen, die Liste. */
  static _weitere(d) {
    const pill = this._ziel && this._ziel.querySelector('.ss-pill[data-k="proz"]');
    if (!pill) return;
    const gpu = this._ziel.querySelector('.ss-pill[data-k="gpu"]');
    pill.hidden = Boolean(gpu && gpu.hidden);
    // Genau so breit wie die GPU-Anzeige daneben (gleicher Aufbau: Zeichen, Text, Balken, Zahl). Fest statt nur
    // begrenzt: Bei „frei“ wäre sie sonst schmaler, und die Kopfzeile spränge (siehe _breiteHalten).
    if (gpu && gpu.offsetWidth) pill.style.width = gpu.offsetWidth + 'px';
    const p = d.gpu_prozesse;
    this._prozesse = Array.isArray(p) ? p : null;
    const name = pill.querySelector('.ss-proz-name');
    if (!this._prozesse) {
      name.textContent = '–';
      this._setzen('proz', null, '–', 'Keine Prozessliste: nvidia-smi pmon liefert nichts, '
        + 'oder das Projekt hat nicht DJANGOBASE["ressourcenleiste"] = 2');
    } else if (!this._prozesse.length) {
      name.textContent = 'frei';
      this._setzen('proz', 0, '0 %', 'Kein Prozess rechnet auf der Grafikkarte');
    } else {
      const erster = this._prozesse[0];
      // Die Pill ist so schmal wie die GPU-Anzeige (25.12.2026: Platz für 3 Zeichen neben dem Balken, „ei…“).
      // Darum dort ohne Balken (die Last zeigt die GPU-Pill daneben) und ohne „.py“; der volle Name steht im
      // Tooltip, die Befehlszeile nur in der Tabelle (Edgar 25.12.2026: im Tooltip „ein Kauderwelsch“).
      name.textContent = erster.name.replace(/\.py\b/, '');
      const n = this._prozesse.length;
      this._setzen('proz', erster.prozent, Math.round(erster.prozent) + ' %',
        `${erster.name} (PID ${erster.pid}): ${erster.prozent} % Belastung der Rechenwerke`
        + `\nKlick: Tabelle ${n === 1 ? 'des Prozesses' : `aller ${n} Prozesse`} auf der Karte`);
    }
    if (!this._liste.hidden) this._listeFuellen();
    this._tipps();
  }

  static _ausfall() {
    super._ausfall();
    this._tipps();
  }

  /** Im dunklen Theme keine Tooltips des Browsers (title), sondern data-tip; das Projekt zeigt sie
   *  (consequenter: labor/js/tooltip.js). Die Grundklasse setzt title, darum hier umhängen. */
  static _tipps() {
    if (!this._ziel) return;
    const offen = this._liste && !this._liste.hidden;
    this._ziel.querySelectorAll('.ss-pill[title]').forEach((p) => {
      // Solange die Liste offen ist, ruht der Tooltip der Prozess-Pill; er läge sonst über der Liste.
      if (offen && p.dataset.k === 'proz') p.dataset.tipRuht = p.title;
      else p.dataset.tip = p.title;
      p.removeAttribute('title');
    });
  }

  /** Tooltip der Prozess-Pill ab- oder wieder anschalten. Das mouseout vor dem Entfernen schließt
   *  einen gerade gezeigten Tooltip; jede Tooltip-Bibliothek, die auf mouseout hört, versteht das. */
  static _tippRuhen(an) {
    const pill = this._ziel && this._ziel.querySelector('.ss-pill[data-k="proz"]');
    if (!pill) return;
    if (an && pill.dataset.tip !== undefined) {
      pill.dispatchEvent(new MouseEvent('mouseout', { bubbles: true, relatedTarget: null }));
      pill.dataset.tipRuht = pill.dataset.tip;
      delete pill.dataset.tip;
    } else if (!an && pill.dataset.tipRuht !== undefined) {
      pill.dataset.tip = pill.dataset.tipRuht;
      delete pill.dataset.tipRuht;
    }
  }

  static _listeUmschalten() {
    if (this._liste.hidden) {
      this._listeFuellen();
      this._liste.hidden = false;
      this._listeSetzen();
      this._tippRuhen(true);
    } else {
      this._listeZu();
    }
  }

  static _listeZu() {
    if (!this._liste) return;
    this._liste.hidden = true;
    this._tippRuhen(false);
  }

  /** Unter die Pill, am rechten Rand des Fensters gehalten. */
  static _listeSetzen() {
    const pill = this._ziel.querySelector('.ss-pill[data-k="proz"]');
    const r = pill.getBoundingClientRect();
    const breite = this._liste.offsetWidth;
    this._liste.style.top = (r.bottom + 4) + 'px';
    this._liste.style.left = Math.max(4, Math.min(r.left, window.innerWidth - breite - 4)) + 'px';
  }

  /** Alle Prozesse, auch der in der Pill: Nur in der Tabelle steht seine Befehlszeile. */
  static _listeFuellen() {
    this._tabelle.fuellen(this._prozesse);
  }
}
