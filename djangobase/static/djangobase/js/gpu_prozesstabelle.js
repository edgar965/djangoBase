/* GpuProzessTabelle - die Tabelle der Prozesse auf der Grafikkarte, die ein Klick auf die
   Prozess-Anzeige der Ressourcenleiste 2 öffnet (system_stats2.js).
   ==========================================================================
   Edgar 25.12.2026 zum Tooltip, der die ganze Befehlszeile als Fließtext zeigte: „Das sollte eine
   Liste sein … Ein Kauderwelsch. Mach eine Tabelle, die man auseinanderziehen kann mit den Spalten
   ‚Prozent der Belastung‘ …“ Darum eine Zeile je Prozess, die Befehlszeile geteilt in Programm und
   Argumente, und ziehbare, gemerkte Spaltenbreiten über TabellenBreiten (tabellen_breiten.js, der
   Griff braucht css/tabellen.css). Die Tabelle wird einmal gebaut; jeder Abruf ersetzt nur die
   Zeilen, damit ein laufendes Ziehen nicht abreißt.

   Ohne Spalte VRAM: Unter Windows (WDDM) meldet nvidia-smi je Prozess 0 MB (gemessen 25.12.2026
   auf Eds11-Buero), die Spalte war immer leer. Den Speicher der ganzen Karte zeigt die Leiste.
   ========================================================================== */

import { TabellenBreiten } from './tabellen_breiten.js';

export class GpuProzessTabelle {
  /** Je Spalte: Schlüssel der gemerkten Breite, Überschrift, Startbreite in px, Zahl rechtsbündig. */
  static SPALTEN = [
    { k: 'prozent', titel: 'Prozent der Belastung', px: 90, num: true },
    { k: 'name', titel: 'Prozess', px: 160, num: false },
    { k: 'pid', titel: 'PID', px: 70, num: true },
    // 260 px: Platz für „A:\consequenter\python\Scripts\python.exe“ in einer Zeile (210 brach um, 25.12.2026).
    { k: 'programm', titel: 'Programm', px: 260, num: false },
    { k: 'argumente', titel: 'Argumente', px: 360, num: false },
  ];

  /** Baut Überschrift, Hinweiszeile und Tabelle in ``kasten``. */
  constructor(kasten) {
    kasten.innerHTML = '<div class="ss-liste-kopf">Prozesse auf der GPU, nach Belastung</div>'
      + '<div class="ss-liste-leer" hidden></div>';
    this.leer = kasten.querySelector('.ss-liste-leer');
    const tabelle = document.createElement('table');
    const kopf = GpuProzessTabelle.SPALTEN
      .map((s) => `<th data-key="${s.k}"${s.num ? ' class="num"' : ''}>${s.titel}</th>`).join('');
    tabelle.innerHTML = `<thead><tr>${kopf}</tr></thead><tbody></tbody>`;
    kasten.appendChild(tabelle);
    this.tabelle = tabelle;
    const vorgaben = Object.fromEntries(GpuProzessTabelle.SPALTEN.map((s) => [s.k, s.px]));
    // Kein class="sortable" und kein data-sort-key: sonst bände tabellen_auto.js sie ein zweites Mal.
    new TabellenBreiten([tabelle], 'djangobase-gpu-prozesse', vorgaben).binden();
  }

  /** ``prozesse`` wie vom Endpunkt, nach Last absteigend: ``[{pid, name, befehl, prozent}]`` oder null. */
  fuellen(prozesse) {
    let hinweis = '';
    if (!prozesse) hinweis = 'Keine Prozessliste verfügbar.';
    else if (!prozesse.length) hinweis = 'Kein Prozess rechnet auf der GPU.';
    this.leer.textContent = hinweis;
    this.leer.hidden = !hinweis;
    this.tabelle.hidden = Boolean(hinweis);
    if (hinweis) return;
    const m = GpuProzessTabelle.text;
    this.tabelle.tBodies[0].innerHTML = prozesse.map((p) => {
      const [programm, argumente] = GpuProzessTabelle.aufteilen(p.befehl);
      return `<tr><td class="num">${m(String(p.prozent).replace('.', ','))} %</td>`
        + `<td>${m(p.name)}</td><td class="num">${m(p.pid)}</td>`
        + `<td>${m(programm)}</td><td>${m(argumente)}</td></tr>`;
    }).join('');
  }

  /** Befehlszeile in Programm und Argumente; ein Programmpfad mit Leerzeichen steht in Anführungszeichen. */
  static aufteilen(befehl) {
    const s = String(befehl || '').trim();
    const ende = s.startsWith('"') ? s.indexOf('"', 1) + 1 : s.indexOf(' ');
    if (ende <= 0) return [s.replaceAll('"', ''), ''];
    return [s.slice(0, ende).replaceAll('"', ''), s.slice(ende).trim()];
  }

  /** Namen und Befehlszeilen kommen vom Rechner, nicht vom Projekt: vor dem Einsetzen maskieren. */
  static text(s) {
    const ersatz = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
    return String(s).replace(/[&<>"']/g, (c) => ersatz[c]);
  }
}
