/* JV - motore di scacchi (Web Worker): alpha-beta con tabelle di posizione.
 * La forza dipende dall'ELO scelto: profondita', tempo e probabilita' di "sbagliare".
 * L'ELO e' indicativo (non misurato contro giocatori veri). */
import { Chess } from './chess.js';

const VALORE = { p: 100, n: 320, b: 330, r: 500, q: 900, k: 0 };
// tabelle di posizione (dal punto di vista del bianco, riga 8 -> riga 1)
const PST = {
  p: [0, 0, 0, 0, 0, 0, 0, 0, 50, 50, 50, 50, 50, 50, 50, 50, 10, 10, 20, 30, 30, 20, 10, 10, 5, 5, 10, 25, 25, 10, 5, 5,
    0, 0, 0, 20, 20, 0, 0, 0, 5, -5, -10, 0, 0, -10, -5, 5, 5, 10, 10, -20, -20, 10, 10, 5, 0, 0, 0, 0, 0, 0, 0, 0],
  n: [-50, -40, -30, -30, -30, -30, -40, -50, -40, -20, 0, 0, 0, 0, -20, -40, -30, 0, 10, 15, 15, 10, 0, -30, -30, 5, 15, 20, 20, 15, 5, -30,
    -30, 0, 15, 20, 20, 15, 0, -30, -30, 5, 10, 15, 15, 10, 5, -30, -40, -20, 0, 5, 5, 0, -20, -40, -50, -40, -30, -30, -30, -30, -40, -50],
  b: [-20, -10, -10, -10, -10, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 10, 10, 5, 0, -10, -10, 5, 5, 10, 10, 5, 5, -10,
    -10, 0, 10, 10, 10, 10, 0, -10, -10, 10, 10, 10, 10, 10, 10, -10, -10, 5, 0, 0, 0, 0, 5, -10, -20, -10, -10, -10, -10, -10, -10, -20],
  r: [0, 0, 0, 0, 0, 0, 0, 0, 5, 10, 10, 10, 10, 10, 10, 5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, 0, 0, 0, 5, 5, 0, 0, 0],
  q: [-20, -10, -10, -5, -5, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 5, 5, 5, 0, -10, -5, 0, 5, 5, 5, 5, 0, -5,
    0, 0, 5, 5, 5, 5, 0, -5, -10, 5, 5, 5, 5, 5, 0, -10, -10, 0, 5, 0, 0, 0, 0, -10, -20, -10, -10, -5, -5, -10, -10, -20],
  k: [-30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20, -10, -20, -20, -20, -20, -20, -20, -10, 20, 20, 0, 0, 0, 0, 20, 20, 20, 30, 10, 0, 0, 10, 30, 20],
};

function valuta(g) { // punteggio dal punto di vista di chi muove
  const b = g.board();
  let s = 0;
  for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
    const x = b[r][c];
    if (!x) continue;
    const i = x.color === 'w' ? r * 8 + c : (7 - r) * 8 + c;
    const v = VALORE[x.type] + PST[x.type][i];
    s += x.color === 'w' ? v : -v;
  }
  return g.turn() === 'w' ? s : -s;
}

function ordina(mosse) { // prima catture e promozioni (MVV-LVA semplificato)
  return mosse.sort((a, b) => ((b.captured ? VALORE[b.captured] * 10 - VALORE[b.piece] : 0) + (b.promotion ? 800 : 0))
    - ((a.captured ? VALORE[a.captured] * 10 - VALORE[a.piece] : 0) + (a.promotion ? 800 : 0)));
}

let nodi = 0;
let scadenza = 0;
class Tempo extends Error {}

function quiete(g, alfa, beta, prof) {
  const fermo = valuta(g);
  if (fermo >= beta) return beta;
  if (fermo > alfa) alfa = fermo;
  if (prof <= 0) return alfa;
  for (const m of ordina(g.moves({ verbose: true }).filter((x) => x.captured))) {
    g.move(m);
    const v = -quiete(g, -beta, -alfa, prof - 1);
    g.undo();
    if (v >= beta) return beta;
    if (v > alfa) alfa = v;
  }
  return alfa;
}

function cerca(g, prof, alfa, beta, conQuiete) {
  if ((++nodi & 255) === 0 && Date.now() > scadenza) throw new Tempo();
  if (g.isCheckmate()) return -100000 - prof;
  if (g.isDraw()) return 0;
  if (prof === 0) return conQuiete ? quiete(g, alfa, beta, 4) : valuta(g);
  for (const m of ordina(g.moves({ verbose: true }))) {
    g.move(m);
    const v = -cerca(g, prof - 1, -beta, -alfa, conQuiete);
    g.undo();
    if (v >= beta) return beta;
    if (v > alfa) alfa = v;
  }
  return alfa;
}

// parametri per ELO (indicativi)
function livello(elo) {
  if (elo <= 400) return { prof: 1, errore: 0.40, tempo: 600, quiete: false };
  if (elo <= 600) return { prof: 1, errore: 0.22, tempo: 700, quiete: false };
  if (elo <= 800) return { prof: 2, errore: 0.15, tempo: 1000, quiete: false };
  if (elo <= 1000) return { prof: 2, errore: 0.08, tempo: 1200, quiete: false };
  if (elo <= 1200) return { prof: 2, errore: 0.03, tempo: 1500, quiete: true };
  if (elo <= 1400) return { prof: 3, errore: 0.02, tempo: 2000, quiete: true };
  if (elo <= 1600) return { prof: 3, errore: 0, tempo: 2500, quiete: true };
  if (elo <= 1800) return { prof: 4, errore: 0, tempo: 3500, quiete: true };
  return { prof: 5, errore: 0, tempo: 5000, quiete: true };
}

self.onmessage = (e) => {
  const { fen, elo } = e.data;
  const g = new Chess(fen);
  const mosse = g.moves({ verbose: true });
  if (!mosse.length) { self.postMessage({ mossa: null }); return; }
  const L = livello(elo);
  if (Math.random() < L.errore) { // mossa "umana" sbagliata, tipica di quell'ELO
    const m = mosse[Math.floor(Math.random() * mosse.length)];
    self.postMessage({ mossa: { from: m.from, to: m.to, promotion: m.promotion }, profondita: 0 });
    return;
  }
  scadenza = Date.now() + L.tempo;
  let migliore = ordina(mosse)[0];
  let raggiunta = 0;
  try {
    for (let p = 1; p <= L.prof; p++) { // approfondimento iterativo: tiene l'ultima ricerca completa
      let alfa = -Infinity, scelta = null;
      for (const m of ordina(g.moves({ verbose: true }))) {
        g.move(m);
        const v = -cerca(g, p - 1, -Infinity, -alfa, L.quiete);
        g.undo();
        if (v > alfa || scelta === null) { alfa = v; scelta = m; }
      }
      migliore = scelta; raggiunta = p;
    }
  } catch (err) { if (!(err instanceof Tempo)) throw err; }
  self.postMessage({ mossa: { from: migliore.from, to: migliore.to, promotion: migliore.promotion }, profondita: raggiunta });
};
