/* JV - Minigiochi (solo touch, schermo 240x282). Si apre scrivendo /gioco.
 * Contro JV: scacchi, tris, forza 4, sasso carta forbici, impiccato.
 * Da solo: memory, 2048, campo minato. */
'use strict';

const G = {
  box: () => document.getElementById('giochi'),
  area: () => document.getElementById('gioco-area'),
  titolo: (t) => { document.getElementById('gioco-titolo').textContent = t; },
  parla: (t, umoreJV = 'normale') => {
    const f = document.getElementById('gioco-jv');
    document.getElementById('gioco-frase').textContent = t;
    f.className = 'jv-mini ' + umoreJV;
  },
  record: (chiave, valore, migliore = (a, b) => a > b) => {
    let r = null;
    try { r = JSON.parse(localStorage.getItem('jv_record_' + chiave)); } catch { /* */ }
    if (valore !== undefined && (r === null || migliore(valore, r))) {
      try { localStorage.setItem('jv_record_' + chiave, JSON.stringify(valore)); } catch { /* */ }
      return { nuovo: true, record: valore };
    }
    return { nuovo: false, record: r };
  },
  suono: (n) => { try { if (typeof suono === 'function') suono(n); } catch { /* */ } },
  bip: (f1, f2, d = 0.06) => { try { nota(f1, f2, 0, d, 'square', 0.035); } catch { /* */ } },
  a_caso: (lista) => lista[Math.floor(Math.random() * lista.length)],
  el: (tag, props = {}, ...figli) => el(tag, props, ...figli),
};
let giocoAttivo = null; // funzione di pulizia del gioco corrente

// Griglie a celle FISSE e quadrate (lato intero in pixel): il contenuto (X, emoji, numeri)
// non le puo' piu' stirare. Il lato si calcola sullo spazio libero e si ricalcola se lo schermo cambia.
// riserva = spazio da lasciare per pulsanti che compaiono dopo (es. "Ancora" a fine partita).
function fissaGriglia(griglia, colonne, righe, riserva = 0) {
  function calcola() {
    if (!griglia.isConnected) { window.removeEventListener('resize', calcola); return; }
    const area = G.area();
    const st = getComputedStyle(griglia);
    const gap = parseFloat(st.columnGap) || 0;
    const pad = (parseFloat(st.paddingLeft) || 0) + (parseFloat(st.paddingRight) || 0);
    const padV = (parseFloat(st.paddingTop) || 0) + (parseFloat(st.paddingBottom) || 0);
    const gapArea = parseFloat(getComputedStyle(area).rowGap) || 0;
    const altri = [...area.children].filter((c) => c !== griglia).reduce((h, c) => h + c.offsetHeight + gapArea, 0);
    const liberoV = area.clientHeight - altri - riserva - 4 - padV - gap * (righe - 1);
    const liberoO = area.clientWidth - 2 - pad - gap * (colonne - 1);
    const cella = Math.max(14, Math.floor(Math.min(liberoO / colonne, liberoV / righe)));
    griglia.style.gridTemplateColumns = `repeat(${colonne}, ${cella}px)`;
    griglia.style.gridTemplateRows = `repeat(${righe}, ${cella}px)`;
    griglia.style.width = 'max-content';
    griglia.style.setProperty('--cella', cella + 'px');
  }
  calcola();
  window.addEventListener('resize', calcola);
}

const FRASI_VITTORIA_JV = ['Ho vinto. Come previsto.', 'Scacco al tuo orgoglio.', 'Era facile. Per me.', 'GG. Per me, soprattutto.'];
const FRASI_SCONFITTA_JV = ['Hai vinto… questa volta.', 'Ok, sei stato bravo. Non abituarti.', 'Ricontrollo i miei circuiti.'];
const FRASI_PARI = ['Pareggio. Nessuno piange.', 'Patta. Rivincita?'];

const GIOCHI = [
  { id: 'scacchi', nome: 'Scacchi', icona: '♞', tipo: 'contro JV', avvia: scacchiImposta },
  { id: 'tris', nome: 'Tris', icona: '⭕', tipo: 'contro JV', avvia: trisImposta },
  { id: 'forza4', nome: 'Forza 4', icona: '🔴', tipo: 'contro JV', avvia: forza4Imposta },
  { id: 'morra', nome: 'Sasso carta forbici', icona: '✊', tipo: 'contro JV', avvia: morra },
  { id: 'impiccato', nome: 'Impiccato', icona: '🔤', tipo: 'contro JV', avvia: impiccato },
  { id: 'memory', nome: 'Memory', icona: '🃏', tipo: 'da solo', avvia: memory },
  { id: '2048', nome: '2048', icona: '🔢', tipo: 'da solo', avvia: duemila },
  { id: 'mine', nome: 'Campo minato', icona: '💣', tipo: 'da solo', avvia: campoMinato },
];

function apriGiochi() {
  G.box().hidden = false;
  menuGiochi();
}
function chiudiGioco() { if (giocoAttivo) { giocoAttivo(); giocoAttivo = null; } }
function chiudiGiochi() { chiudiGioco(); G.box().hidden = true; }
function menuGiochi() {
  chiudiGioco();
  G.titolo('Giochi');
  G.parla('A cosa giochiamo?', 'felice');
  document.getElementById('btn-giochi-indietro').onclick = chiudiGiochi;
  G.area().replaceChildren(G.el('div', { class: 'lista-giochi' }, ...GIOCHI.map((g) => G.el('button', {
    class: 'voce-gioco', onclick: () => { document.getElementById('btn-giochi-indietro').onclick = menuGiochi; g.avvia(); },
  }, G.el('span', { class: 'icona-gioco' }, g.icona), G.el('b', {}, g.nome), G.el('small', {}, g.tipo)))));
}

// scelta tra bottoni (difficolta', colore...)
function scelte(etichetta, opzioni, iniziale, onCambia) {
  const riga = G.el('div', { class: 'g-opzione' }, G.el('span', {}, etichetta));
  const gruppo = G.el('div', { class: 'scelte' });
  opzioni.forEach(([v, t]) => {
    const b = G.el('button', { 'data-v': v, onclick: () => { gruppo.querySelectorAll('button').forEach((x) => x.classList.toggle('si', x === b)); onCambia(v); G.bip(900, 1100); } }, t);
    if (v === iniziale) b.classList.add('si');
    gruppo.append(b);
  });
  riga.append(gruppo);
  return riga;
}
const DIFFICOLTA = [['facile', 'Facile'], ['medio', 'Medio'], ['difficile', 'Difficile']];

// =============================== SCACCHI ===============================
const PEZZI = { k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟' };
let ChessCls = null;
async function caricaScacchi() {
  if (!ChessCls) ChessCls = (await import('/web/chess.js')).Chess;
  return ChessCls;
}

function scacchiImposta() {
  G.titolo('Scacchi');
  G.parla('Scegli quanto devo essere forte.', 'normale');
  let elo = 1000;
  let colore = 'w';
  const eloTesto = G.el('b', { class: 'elo' }, String(elo));
  const cambia = (d) => { elo = Math.max(400, Math.min(2000, elo + d)); eloTesto.textContent = elo; G.bip(800 + elo / 4, 900 + elo / 4); };
  G.area().replaceChildren(
    G.el('div', { class: 'g-imposta' },
      G.el('p', { class: 'g-nota' }, 'ELO di JV (indicativo)'),
      G.el('div', { class: 'stepper' }, G.el('button', { onclick: () => cambia(-200) }, '−'), eloTesto, G.el('button', { onclick: () => cambia(200) }, '+')),
      G.el('p', { class: 'g-nota' }, '400 principiante · 1000 club · 1600 forte · 2000 esperto'),
      scelte('Tu giochi con', [['w', 'Bianco'], ['b', 'Nero'], ['?', 'Casuale']], 'w', (v) => { colore = v; }),
      G.el('button', { class: 'g-via', onclick: () => scacchiPartita(elo, colore === '?' ? G.a_caso(['w', 'b']) : colore) }, 'Inizia la partita')));
}

async function scacchiPartita(elo, mioColore) {
  const Chess = await caricaScacchi();
  const g = new Chess();
  let motore = new Worker('/web/r1_scacchi_motore.js', { type: 'module' });
  let selezionata = null;
  let possibili = [];
  let ultima = null;
  let pensa = false;
  giocoAttivo = () => motore.terminate();
  G.titolo(`Scacchi · JV ${elo}`);
  const scacchiera = G.el('div', { class: 'scacchiera' });
  const stato = G.el('div', { class: 'g-stato' });
  const barra = G.el('div', { class: 'g-barra' },
    G.el('button', { onclick: () => { if (pensa || g.history().length < 2) return; g.undo(); if (g.turn() !== mioColore) g.undo(); selezionata = null; disegna(); G.parla('Mossa annullata. Ti concedo anche questa.', 'dubbio'); } }, '↶ Annulla'),
    G.el('button', { onclick: () => { G.parla(G.a_caso(FRASI_VITTORIA_JV), 'felice'); fine('Hai abbandonato.'); } }, '🏳 Abbandona'),
    G.el('button', { onclick: () => scacchiImposta() }, '↻ Nuova'));
  G.area().replaceChildren(stato, scacchiera, barra);
  fissaGriglia(scacchiera, 8, 8);

  G.parla(mioColore === 'w' ? 'Muovi tu, col bianco.' : 'Inizio io. Preparati.', 'normale');

  function casa(r, c) { // r,c sullo schermo -> nome casa
    const file = mioColore === 'w' ? c : 7 - c;
    const rank = mioColore === 'w' ? 8 - r : r + 1;
    return 'abcdefgh'[file] + rank;
  }
  function disegna() {
    const b = g.board();
    const celle = [];
    for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
      const nome = casa(r, c);
      const fi = nome.charCodeAt(0) - 97, ra = 8 - Number(nome[1]);
      const p = b[ra][fi];
      const cls = ['casa', (fi + ra) % 2 ? 'scura' : 'chiara'];
      if (selezionata === nome) cls.push('sel');
      if (possibili.includes(nome)) cls.push(p ? 'presa' : 'meta');
      if (ultima && (ultima.from === nome || ultima.to === nome)) cls.push('ultima');
      if (p && p.type === 'k' && p.color === g.turn() && g.inCheck()) cls.push('scacco');
      celle.push(G.el('div', { class: cls.join(' '), 'data-c': nome },
        p ? G.el('span', { class: 'pezzo ' + (p.color === 'w' ? 'bianco' : 'nero') }, PEZZI[p.type]) : ''));
    }
    scacchiera.replaceChildren(...celle);
    stato.textContent = pensa ? 'JV pensa…' : g.isGameOver() ? '' : g.turn() === mioColore ? (g.inCheck() ? 'Tocca a te: sei sotto scacco!' : 'Tocca a te') : '';
  }
  scacchiera.addEventListener('click', (e) => {
    const d = e.target.closest('.casa');
    if (!d || pensa || g.isGameOver() || g.turn() !== mioColore) return;
    const nome = d.dataset.c;
    if (selezionata && possibili.includes(nome)) { // muovi (promozione: sempre a donna)
      ultima = g.move({ from: selezionata, to: nome, promotion: 'q' });
      selezionata = null; possibili = [];
      G.bip(500, 400, 0.05);
      disegna();
      if (!controllaFine()) turnoJV();
      return;
    }
    const p = g.get(nome);
    if (p && p.color === mioColore) {
      selezionata = nome;
      possibili = g.moves({ square: nome, verbose: true }).map((m) => m.to);
      G.bip(900, 1000, 0.03);
    } else { selezionata = null; possibili = []; }
    disegna();
  });
  function turnoJV() {
    pensa = true; disegna();
    G.parla('Fammi pensare…', 'pensa');
    motore.onmessage = (e) => {
      pensa = false;
      if (!e.data.mossa) { disegna(); controllaFine(); return; }
      const prima = g.moves({ verbose: true }).find((m) => m.from === e.data.mossa.from && m.to === e.data.mossa.to);
      ultima = g.move(e.data.mossa);
      G.bip(420, 330, 0.06);
      disegna();
      if (!controllaFine()) {
        if (g.inCheck()) G.parla(G.a_caso(['Scacco.', 'Scacco. Attento al re.', 'Scacco! Hehe.']), 'arrabbiato');
        else if (prima && prima.captured) G.parla(G.a_caso(['Grazie per il pezzo.', 'Me lo prendo, grazie.', 'Gnam.']), 'felice');
        else G.parla(G.a_caso(['Tocca a te.', 'Vediamo cosa fai.', 'La tua mossa.', 'Pensa bene.']), 'normale');
      }
    };
    motore.postMessage({ fen: g.fen(), elo });
  }
  function controllaFine() {
    if (!g.isGameOver()) return false;
    if (g.isCheckmate()) {
      const vinceJV = g.turn() === mioColore;
      G.parla(vinceJV ? 'Scacco matto. ' + G.a_caso(FRASI_VITTORIA_JV) : 'Scacco matto… ' + G.a_caso(FRASI_SCONFITTA_JV), vinceJV ? 'felice' : 'triste');
      fine(vinceJV ? 'Ha vinto JV' : 'Hai vinto!');
      if (!vinceJV) G.record('scacchi_elo', elo);
    } else { G.parla(G.a_caso(FRASI_PARI), 'dubbio'); fine('Patta'); }
    return true;
  }
  function fine(t) { pensa = false; stato.textContent = t; motore.terminate(); motore = { terminate() {} }; G.suono('balla'); }
  disegna();
  if (mioColore === 'b') turnoJV();
}

// ================================ TRIS ================================
function trisImposta() {
  G.titolo('Tris'); G.parla('Tris. Scegli quanto devo impegnarmi.');
  let diff = 'medio';
  let primo = 'tu';
  G.area().replaceChildren(G.el('div', { class: 'g-imposta' },
    scelte('Difficoltà', [['facile', 'Facile'], ['medio', 'Medio'], ['difficile', 'Imbattibile']], diff, (v) => { diff = v; }),
    scelte('Inizia', [['tu', 'Tu (X)'], ['jv', 'JV']], primo, (v) => { primo = v; }),
    G.el('button', { class: 'g-via', onclick: () => trisPartita(diff, primo) }, 'Gioca')));
}
const LINEE = [[0, 1, 2], [3, 4, 5], [6, 7, 8], [0, 3, 6], [1, 4, 7], [2, 5, 8], [0, 4, 8], [2, 4, 6]];
function vincitoreTris(t) {
  for (const [a, b, c] of LINEE) if (t[a] && t[a] === t[b] && t[a] === t[c]) return { chi: t[a], linea: [a, b, c] };
  return t.every(Boolean) ? { chi: 'pari' } : null;
}
function minimaxTris(t, giocatore) {
  const v = vincitoreTris(t);
  if (v) return { punti: v.chi === 'O' ? 10 : v.chi === 'X' ? -10 : 0 };
  const mosse = [];
  t.forEach((x, i) => {
    if (x) return;
    t[i] = giocatore;
    mosse.push({ i, punti: minimaxTris(t, giocatore === 'O' ? 'X' : 'O').punti });
    t[i] = null;
  });
  return mosse.reduce((m, x) => ((giocatore === 'O' ? x.punti > m.punti : x.punti < m.punti) ? x : m));
}
function trisPartita(diff, primo) {
  const t = Array(9).fill(null);
  let fine = false;
  const griglia = G.el('div', { class: 'tris' });
  const stato = G.el('div', { class: 'g-stato' });
  G.area().replaceChildren(stato, griglia, G.el('div', { class: 'g-barra' }, G.el('button', { onclick: () => trisPartita(diff, primo) }, '↻ Rivincita'), G.el('button', { onclick: trisImposta }, '⚙ Opzioni')));
  fissaGriglia(griglia, 3, 3);
  function disegna(linea = []) {
    griglia.replaceChildren(...t.map((x, i) => G.el('button', { class: 'cella-tris' + (linea.includes(i) ? ' vince' : '') + (x ? ' ' + x : ''), 'data-i': i }, x === 'X' ? '✕' : x === 'O' ? '◯' : '')));
  }
  function controlla() {
    const v = vincitoreTris(t);
    if (!v) return false;
    fine = true;
    disegna(v.linea || []);
    if (v.chi === 'X') { stato.textContent = 'Hai vinto!'; G.parla(G.a_caso(FRASI_SCONFITTA_JV), 'triste'); G.suono('balla'); }
    else if (v.chi === 'O') { stato.textContent = 'Ha vinto JV'; G.parla(G.a_caso(FRASI_VITTORIA_JV), 'felice'); G.suono('felice'); }
    else { stato.textContent = 'Pareggio'; G.parla(G.a_caso(FRASI_PARI), 'dubbio'); }
    return true;
  }
  function mossaJV() {
    const libere = t.map((x, i) => (x ? null : i)).filter((x) => x !== null);
    const casuale = diff === 'facile' ? 0.6 : diff === 'medio' ? 0.25 : 0;
    const i = Math.random() < casuale ? G.a_caso(libere) : minimaxTris(t, 'O').i;
    t[i] = 'O'; G.bip(500, 420);
    disegna();
    if (!controlla()) { stato.textContent = 'Tocca a te'; G.parla(G.a_caso(['Tocca a te.', 'Prova a battermi.', 'Hmm.']), 'normale'); }
  }
  griglia.addEventListener('click', (e) => {
    const b = e.target.closest('.cella-tris');
    if (!b || fine || t[b.dataset.i]) return;
    t[b.dataset.i] = 'X'; G.bip(800, 900);
    disegna();
    if (!controlla()) { stato.textContent = 'JV pensa…'; setTimeout(mossaJV, 450); }
  });
  disegna();
  stato.textContent = primo === 'tu' ? 'Tocca a te (✕)' : 'JV pensa…';
  if (primo === 'jv') setTimeout(mossaJV, 500);
}

// =============================== FORZA 4 ===============================
function forza4Imposta() {
  G.titolo('Forza 4'); G.parla('Quattro in fila. Facile a dirsi.');
  let diff = 'medio';
  G.area().replaceChildren(G.el('div', { class: 'g-imposta' },
    scelte('Difficoltà', DIFFICOLTA, diff, (v) => { diff = v; }),
    G.el('p', { class: 'g-nota' }, 'Tocca una colonna per far cadere il gettone.'),
    G.el('button', { class: 'g-via', onclick: () => forza4Partita(diff) }, 'Gioca')));
}
const R4 = 6, C4 = 7;
function vince4(b, p) {
  for (let r = 0; r < R4; r++) for (let c = 0; c < C4; c++) {
    if (b[r][c] !== p) continue;
    for (const [dr, dc] of [[0, 1], [1, 0], [1, 1], [1, -1]]) {
      const cel = [[r, c]];
      for (let k = 1; k < 4; k++) { const rr = r + dr * k, cc = c + dc * k; if (rr < 0 || rr >= R4 || cc < 0 || cc >= C4 || b[rr][cc] !== p) break; cel.push([rr, cc]); }
      if (cel.length === 4) return cel;
    }
  }
  return null;
}
function cadi(b, c) { for (let r = R4 - 1; r >= 0; r--) if (!b[r][c]) return r; return -1; }
function punteggio4(b) { // euristica: finestre da 4 con pezzi di un solo colore
  let s = 0;
  const fin = (celle) => { const g = celle.filter((x) => x === 2).length, u = celle.filter((x) => x === 1).length; if (g && u) return 0; return g === 3 ? 6 : g === 2 ? 2 : u === 3 ? -7 : u === 2 ? -2 : 0; };
  for (let r = 0; r < R4; r++) for (let c = 0; c < C4; c++) for (const [dr, dc] of [[0, 1], [1, 0], [1, 1], [1, -1]]) {
    const cel = [];
    for (let k = 0; k < 4; k++) { const rr = r + dr * k, cc = c + dc * k; if (rr < 0 || rr >= R4 || cc < 0 || cc >= C4) break; cel.push(b[rr][cc]); }
    if (cel.length === 4) s += fin(cel);
  }
  for (let r = 0; r < R4; r++) if (b[r][3] === 2) s += 3; // il centro conta
  return s;
}
function minimax4(b, prof, alfa, beta, max) {
  if (vince4(b, 2)) return [null, 100000 + prof];
  if (vince4(b, 1)) return [null, -100000 - prof];
  const libere = [3, 2, 4, 1, 5, 0, 6].filter((c) => !b[0][c]);
  if (!libere.length) return [null, 0];
  if (prof === 0) return [null, punteggio4(b)];
  let migliore = [libere[0], max ? -Infinity : Infinity];
  for (const c of libere) {
    const r = cadi(b, c);
    b[r][c] = max ? 2 : 1;
    const v = minimax4(b, prof - 1, alfa, beta, !max)[1];
    b[r][c] = 0;
    if (max ? v > migliore[1] : v < migliore[1]) migliore = [c, v];
    if (max) alfa = Math.max(alfa, v); else beta = Math.min(beta, v);
    if (alfa >= beta) break;
  }
  return migliore;
}
function forza4Partita(diff) {
  const b = Array.from({ length: R4 }, () => Array(C4).fill(0));
  let fine = false;
  const griglia = G.el('div', { class: 'forza4' });
  const stato = G.el('div', { class: 'g-stato' }, 'Tocca a te (🔴)');
  G.area().replaceChildren(stato, griglia, G.el('div', { class: 'g-barra' }, G.el('button', { onclick: () => forza4Partita(diff) }, '↻ Rivincita'), G.el('button', { onclick: forza4Imposta }, '⚙ Opzioni')));
  fissaGriglia(griglia, C4, R4);
  function disegna(vincenti = []) {
    const celle = [];
    for (let r = 0; r < R4; r++) for (let c = 0; c < C4; c++) {
      const v = vincenti.some(([a, d]) => a === r && d === c);
      celle.push(G.el('div', { class: 'buco' + (b[r][c] === 1 ? ' tuo' : b[r][c] === 2 ? ' jv' : '') + (v ? ' vince' : ''), 'data-c': c }));
    }
    griglia.replaceChildren(...celle);
  }
  function esito() {
    const t = vince4(b, 1), j = vince4(b, 2);
    if (t) { fine = true; disegna(t); stato.textContent = 'Hai vinto!'; G.parla(G.a_caso(FRASI_SCONFITTA_JV), 'triste'); G.suono('balla'); return true; }
    if (j) { fine = true; disegna(j); stato.textContent = 'Ha vinto JV'; G.parla(G.a_caso(FRASI_VITTORIA_JV), 'felice'); G.suono('felice'); return true; }
    if (b[0].every(Boolean)) { fine = true; stato.textContent = 'Pareggio'; G.parla(G.a_caso(FRASI_PARI), 'dubbio'); return true; }
    return false;
  }
  griglia.addEventListener('click', (e) => {
    const d = e.target.closest('.buco');
    if (!d || fine || stato.textContent.startsWith('JV')) return;
    const c = Number(d.dataset.c), r = cadi(b, c);
    if (r < 0) return;
    b[r][c] = 1; G.bip(700, 500); disegna();
    if (esito()) return;
    stato.textContent = 'JV pensa…'; G.parla('Hmm…', 'pensa');
    setTimeout(() => {
      const prof = { facile: 1, medio: 3, difficile: 6 }[diff];
      const libere = [0, 1, 2, 3, 4, 5, 6].filter((x) => !b[0][x]);
      const cj = diff === 'facile' && Math.random() < 0.4 ? G.a_caso(libere) : minimax4(b, prof, -Infinity, Infinity, true)[0];
      b[cadi(b, cj)][cj] = 2; G.bip(420, 300); disegna();
      if (!esito()) { stato.textContent = 'Tocca a te (🔴)'; G.parla(G.a_caso(['Tocca a te.', 'Occhio alla diagonale.', 'Vediamo.']), 'normale'); }
    }, 350);
  });
  disegna();
}

// ========================== SASSO CARTA FORBICI ==========================
function morra() {
  G.titolo('Sasso carta forbici');
  const segni = { sasso: '✊', carta: '✋', forbici: '✌️' };
  const batte = { sasso: 'forbici', carta: 'sasso', forbici: 'carta' };
  const storia = [];
  let tu = 0, jv = 0;
  const punti = G.el('div', { class: 'g-stato grande' }, 'Tu 0 – 0 JV');
  const scontro = G.el('div', { class: 'scontro' }, '❔ vs ❔');
  const scegli = (mia) => {
    // JV "impara": nota cosa giochi dopo ogni tua mossa e prova a prevederlo
    let sua = G.a_caso(Object.keys(segni));
    if (storia.length >= 3 && Math.random() < 0.65) {
      const dopo = {};
      for (let i = 1; i < storia.length; i++) if (storia[i - 1] === storia[storia.length - 1]) dopo[storia[i]] = (dopo[storia[i]] || 0) + 1;
      const previsto = Object.entries(dopo).sort((a, b) => b[1] - a[1])[0];
      if (previsto) sua = Object.keys(batte).find((k) => batte[k] === previsto[0]);
    }
    storia.push(mia);
    scontro.textContent = `${segni[mia]} vs ${segni[sua]}`;
    if (mia === sua) G.parla('Pari. Ti leggo nel pensiero?', 'dubbio');
    else if (batte[mia] === sua) { tu++; G.parla(G.a_caso(['Fortuna.', 'Grrr.', 'Questa non conta.']), 'arrabbiato'); G.bip(900, 1300); }
    else { jv++; G.parla(G.a_caso(['Prevedibile.', 'Ti ho letto.', 'Hehe.']), 'felice'); G.bip(400, 250); }
    punti.textContent = `Tu ${tu} – ${jv} JV`;
    if (tu === 3 || jv === 3) {
      punti.textContent += tu === 3 ? ' · Hai vinto!' : ' · Vince JV';
      G.parla(tu === 3 ? G.a_caso(FRASI_SCONFITTA_JV) : G.a_caso(FRASI_VITTORIA_JV), tu === 3 ? 'triste' : 'felice');
      tu = 0; jv = 0;
    }
  };
  G.parla('Al meglio di 5. Attento: imparo come giochi.', 'normale');
  G.area().replaceChildren(punti, scontro, G.el('div', { class: 'mani' }, ...Object.entries(segni).map(([k, s]) => G.el('button', { onclick: () => scegli(k) }, s))));
}

// =============================== IMPICCATO ===============================
const PAROLE = ('motore pistone frizione carburatore candela marmitta forcella pneumatico catena ingranaggio volante ' +
  'telefono computer tastiera montagna lago fiume ombrello biblioteca matematica geometria equazione triangolo ' +
  'astronauta pianeta galassia telescopio vulcano terremoto dinosauro elefante giraffa coccodrillo pinguino ' +
  'cioccolato pizzeria spaghetti gelato formaggio panettone calcio pallavolo bicicletta motocicletta autostrada ' +
  'chitarra batteria pianoforte microfono videogioco robot circuito batteria lampadina frigorifero lavatrice ' +
  'scuola compiti interrogazione professore lavagna quaderno zaino calcolatrice dizionario vocabolario').split(' ');
function impiccato() {
  G.titolo('Impiccato');
  const parola = G.a_caso(PAROLE).toUpperCase();
  const prese = new Set();
  let errori = 0;
  const MAX = 6;
  const disegno = G.el('div', { class: 'forca' });
  const scritta = G.el('div', { class: 'parola' });
  const tastiera = G.el('div', { class: 'lettere' });
  function aggiorna() {
    disegno.innerHTML = `<svg viewBox="0 0 100 60"><path d="M10 56 H50 M22 56 V6 H62 V12" stroke="currentColor" stroke-width="3" fill="none"/>
      ${errori > 0 ? '<rect x="54" y="12" width="16" height="13" rx="3" fill="none" stroke="currentColor" stroke-width="2.5"/>' : ''}
      ${errori > 1 ? '<rect x="57" y="16" width="3" height="4" fill="currentColor"/><rect x="64" y="16" width="3" height="4" fill="currentColor"/>' : ''}
      ${errori > 2 ? '<line x1="62" y1="25" x2="62" y2="42" stroke="currentColor" stroke-width="2.5"/>' : ''}
      ${errori > 3 ? '<line x1="62" y1="30" x2="53" y2="36" stroke="currentColor" stroke-width="2.5"/>' : ''}
      ${errori > 4 ? '<line x1="62" y1="30" x2="71" y2="36" stroke="currentColor" stroke-width="2.5"/>' : ''}
      ${errori > 5 ? '<path d="M62 42 L55 53 M62 42 L69 53" stroke="currentColor" stroke-width="2.5"/>' : ''}</svg>`;
    scritta.textContent = [...parola].map((l) => (prese.has(l) ? l : '_')).join(' ');
  }
  function fine(vinto) {
    tastiera.querySelectorAll('button').forEach((b) => { b.disabled = true; });
    scritta.textContent = [...parola].join(' ');
    G.parla(vinto ? 'Indovinata. ' + G.a_caso(FRASI_SCONFITTA_JV) : `Era «${parola.toLowerCase()}». ` + G.a_caso(FRASI_VITTORIA_JV), vinto ? 'triste' : 'felice');
    tastiera.after(G.el('div', { class: 'g-barra' }, G.el('button', { onclick: impiccato }, '↻ Altra parola')));
  }
  'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('').forEach((l) => tastiera.append(G.el('button', {
    onclick: (e) => {
      e.target.disabled = true;
      if (parola.includes(l)) { prese.add(l); e.target.classList.add('ok'); G.bip(900, 1200); G.parla(G.a_caso(['Mh, giusta.', 'Ok, c\'è.', 'Fortunato.']), 'dubbio'); }
      else { errori++; e.target.classList.add('no'); G.bip(300, 200); G.parla(G.a_caso(['No.', 'Sbagliato. Hehe.', 'Un altro pezzo di omino.']), 'felice'); }
      aggiorna();
      if ([...parola].every((x) => prese.has(x))) fine(true);
      else if (errori >= MAX) fine(false);
    },
  }, l)));
  G.parla(`Ho pensato una parola di ${parola.length} lettere.`, 'normale');
  G.area().replaceChildren(disegno, scritta, tastiera);
  aggiorna();
}

// ================================ MEMORY ================================
function memory() {
  G.titolo('Memory');
  const simboli = ['🚀', '🎸', '🍕', '⚽', '🐱', '🌋', '🏍️', '🎮'];
  const carte = [...simboli, ...simboli].sort(() => Math.random() - 0.5);
  const girate = [];
  const trovate = new Set();
  let mosse = 0;
  let blocca = false;
  const inizio = Date.now();
  const stato = G.el('div', { class: 'g-stato' }, 'Trova le coppie');
  const griglia = G.el('div', { class: 'memory' });
  const disegna = () => griglia.replaceChildren(...carte.map((s, i) => G.el('button', { class: 'carta' + (girate.includes(i) || trovate.has(i) ? ' su' : '') + (trovate.has(i) ? ' fatta' : ''), 'data-i': i }, girate.includes(i) || trovate.has(i) ? s : '')));
  griglia.addEventListener('click', (e) => {
    const b = e.target.closest('.carta');
    if (!b || blocca) return;
    const i = Number(b.dataset.i);
    if (girate.includes(i) || trovate.has(i)) return;
    girate.push(i); G.bip(700, 800, 0.03); disegna();
    if (girate.length < 2) return;
    mosse++;
    const [a, c] = girate;
    if (carte[a] === carte[c]) {
      trovate.add(a); trovate.add(c); girate.length = 0; G.bip(900, 1400); disegna();
      if (trovate.size === carte.length) {
        const sec = Math.round((Date.now() - inizio) / 1000);
        const r = G.record('memory', mosse, (x, y) => x < y);
        stato.textContent = `Finito in ${mosse} mosse, ${sec} s` + (r.nuovo ? ' · Nuovo record!' : ` · Record: ${r.record}`);
        G.parla(mosse <= 12 ? 'Memoria da elefante. Quasi come la mia.' : 'Finito. Un pesce rosso ci avrebbe messo uguale.', mosse <= 12 ? 'felice' : 'dubbio');
        griglia.after(G.el('div', { class: 'g-barra' }, G.el('button', { onclick: memory }, '↻ Ancora')));
      } else stato.textContent = `Mosse: ${mosse}`;
    } else {
      blocca = true; stato.textContent = `Mosse: ${mosse}`;
      setTimeout(() => { girate.length = 0; blocca = false; disegna(); }, 750);
    }
  });
  G.parla('Gira due carte alla volta.', 'normale');
  G.area().replaceChildren(stato, griglia);
  fissaGriglia(griglia, 4, 4, 28);
  disegna();
}

// ================================= 2048 =================================
function duemila() {
  G.titolo('2048');
  let t = Array(16).fill(0);
  let punti = 0;
  const stato = G.el('div', { class: 'g-stato' });
  const griglia = G.el('div', { class: 'g2048' });
  const nuovo = () => { const v = t.map((x, i) => (x ? null : i)).filter((x) => x !== null); if (v.length) t[G.a_caso(v)] = Math.random() < 0.9 ? 2 : 4; };
  const disegna = () => {
    griglia.replaceChildren(...t.map((x) => G.el('div', { class: 'tessera v' + Math.min(x, 4096) }, x || '')));
    stato.textContent = `Punti: ${punti} · Record: ${G.record('2048').record || 0}`;
  };
  function scorri(dir) { // dir: 'su','giu','sx','dx'
    let mosso = false;
    for (let k = 0; k < 4; k++) {
      const idx = [0, 1, 2, 3].map((j) => (dir === 'sx' ? k * 4 + j : dir === 'dx' ? k * 4 + 3 - j : dir === 'su' ? j * 4 + k : (3 - j) * 4 + k));
      const riga = idx.map((i) => t[i]).filter(Boolean);
      for (let j = 0; j < riga.length - 1; j++) if (riga[j] === riga[j + 1]) { riga[j] *= 2; punti += riga[j]; riga.splice(j + 1, 1); }
      while (riga.length < 4) riga.push(0);
      idx.forEach((i, j) => { if (t[i] !== riga[j]) mosso = true; t[i] = riga[j]; });
    }
    if (!mosso) return;
    nuovo(); G.bip(500, 650, 0.03);
    G.record('2048', punti);
    disegna();
    const bloccato = !t.includes(0) && ![0, 1, 2, 3].some((r) => [0, 1, 2].some((c) => t[r * 4 + c] === t[r * 4 + c + 1] || t[c * 4 + r] === t[(c + 1) * 4 + r]));
    if (t.includes(2048)) G.parla('2048! Ok, sono impressionato.', 'felice');
    else if (bloccato) { G.parla(`Fine: ${punti} punti. ` + (punti > 2000 ? 'Non male.' : 'Si può fare di meglio.'), 'dubbio'); griglia.after(G.el('div', { class: 'g-barra' }, G.el('button', { onclick: duemila }, '↻ Ancora'))); }
  }
  // scorrimento col dito (niente frecce sul R1); anche la rotella sposta su/giu'
  let inizio = null;
  griglia.addEventListener('pointerdown', (e) => { inizio = [e.clientX, e.clientY]; griglia.setPointerCapture(e.pointerId); });
  griglia.addEventListener('pointerup', (e) => {
    if (!inizio) return;
    const dx = e.clientX - inizio[0], dy = e.clientY - inizio[1];
    inizio = null;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 18) return;
    scorri(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'dx' : 'sx') : (dy > 0 ? 'giu' : 'su'));
  });
  const ruota = (d) => () => { if (!G.box().hidden && griglia.isConnected) scorri(d); };
  const su = ruota('su'), giu = ruota('giu');
  window.addEventListener('scrollUp', su); window.addEventListener('scrollDown', giu);
  giocoAttivo = () => { window.removeEventListener('scrollUp', su); window.removeEventListener('scrollDown', giu); };
  nuovo(); nuovo();
  G.parla('Trascina il dito sulla griglia per spostare i numeri.', 'normale');
  G.area().replaceChildren(stato, griglia);
  fissaGriglia(griglia, 4, 4, 28);
  disegna();
}

// ============================= CAMPO MINATO =============================
function campoMinato() {
  G.titolo('Campo minato');
  const N = 8, MINE = 10;
  const mine = new Set();
  while (mine.size < MINE) mine.add(Math.floor(Math.random() * N * N));
  const aperte = new Set(), bandiere = new Set();
  let modoBandiera = false, fine = false, primo = true;
  const inizio = Date.now();
  const vicini = (i) => { const r = Math.floor(i / N), c = i % N, v = []; for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { const rr = r + a, cc = c + b; if ((a || b) && rr >= 0 && rr < N && cc >= 0 && cc < N) v.push(rr * N + cc); } return v; };
  const conta = (i) => vicini(i).filter((v) => mine.has(v)).length;
  const stato = G.el('div', { class: 'g-stato' });
  const griglia = G.el('div', { class: 'mine' });
  const btnBandiera = G.el('button', { class: 'bandiera', onclick: () => { modoBandiera = !modoBandiera; btnBandiera.classList.toggle('si', modoBandiera); btnBandiera.textContent = modoBandiera ? '🚩 Bandierine: SÌ' : '🚩 Bandierine: no'; } }, '🚩 Bandierine: no');
  function apri(i) {
    if (aperte.has(i) || bandiere.has(i)) return;
    aperte.add(i);
    if (conta(i) === 0 && !mine.has(i)) vicini(i).forEach(apri);
  }
  function disegna() {
    griglia.replaceChildren(...Array.from({ length: N * N }, (_, i) => {
      const a = aperte.has(i) || (fine && mine.has(i));
      const n = conta(i);
      return G.el('button', { class: 'cm' + (a ? ' aperta' : '') + (a && mine.has(i) ? ' mina' : '') + (a && !mine.has(i) && n ? ' n' + n : ''), 'data-i': i },
        a ? (mine.has(i) ? '💣' : n || '') : bandiere.has(i) ? '🚩' : '');
    }));
    stato.textContent = fine ? stato.textContent : `Mine: ${MINE - bandiere.size}`;
  }
  griglia.addEventListener('click', (e) => {
    const b = e.target.closest('.cm');
    if (!b || fine) return;
    const i = Number(b.dataset.i);
    if (modoBandiera) { if (!aperte.has(i)) { bandiere.has(i) ? bandiere.delete(i) : bandiere.add(i); G.bip(600, 700, 0.03); } disegna(); return; }
    if (primo && mine.has(i)) { mine.delete(i); let x; do { x = Math.floor(Math.random() * N * N); } while (x === i || mine.has(x)); mine.add(x); } // la prima non esplode mai
    primo = false;
    if (mine.has(i)) {
      fine = true; aperte.add(i); stato.textContent = 'BOOM!'; G.parla(G.a_caso(['Boom. Ti avevo avvisato?', 'Esploso. Riprova.', 'Ops.']), 'felice');
      try { mostraMeme('esplosione', 2200); } catch { /* */ }
      disegna(); btnBandiera.replaceWith(G.el('div', { class: 'g-barra' }, G.el('button', { onclick: campoMinato }, '↻ Ancora'))); return;
    }
    apri(i); G.bip(800, 900, 0.02);
    if (aperte.size === N * N - MINE) {
      fine = true;
      const sec = Math.round((Date.now() - inizio) / 1000);
      const r = G.record('mine', sec, (x, y) => x < y);
      stato.textContent = `Vinto in ${sec} s` + (r.nuovo ? ' · Record!' : ` · Record: ${r.record} s`);
      G.parla('Tutte trovate. Artificiere approvato.', 'felice');
      btnBandiera.replaceWith(G.el('div', { class: 'g-barra' }, G.el('button', { onclick: campoMinato }, '↻ Ancora')));
    }
    disegna();
  });
  G.parla('Tocca per scoprire. Attiva le bandierine per segnare le mine.', 'normale');
  G.area().replaceChildren(stato, griglia, btnBandiera);
  fissaGriglia(griglia, N, N); // a fine partita "Ancora" prende il posto del tasto bandierine
  disegna();
}
