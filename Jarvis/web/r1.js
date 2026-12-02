/* JARVIS - versione Rabbit R1: faccina, barra in basso, conversazioni salvate. */
'use strict';

// altezza vera dello schermo (il browser del Rabbit R1 non conosce "100dvh": senza questo la pagina si schiaccia in alto)
function misuraAltezza() {
  const h = (window.visualViewport && window.visualViewport.height) || window.innerHeight || document.documentElement.clientHeight;
  if (h > 100) document.documentElement.style.setProperty('--alt', Math.round(h) + 'px');
}
misuraAltezza();
window.addEventListener('resize', misuraAltezza);
window.addEventListener('orientationchange', () => setTimeout(misuraAltezza, 300));
if (window.visualViewport) window.visualViewport.addEventListener('resize', misuraAltezza);
setTimeout(misuraAltezza, 500); setTimeout(misuraAltezza, 1500);

const $ = (s) => document.querySelector(s);
const faccia = $('#faccia');
const occhi = $('#occhi');
const didascalia = $('#didascalia');
const stato = $('#stato');
const campo = $('#testo');

function el(tag, props = {}, ...figli) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') n.className = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v);
  }
  for (const f of figli) if (f !== null && f !== undefined && f !== false) n.append(f instanceof Node ? f : String(f));
  return n;
}

async function api(url, dati, grezzo) {
  const opzioni = dati === undefined ? {} : grezzo ? { method: 'POST', body: dati }
    : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(dati) };
  const r = await fetch(url, opzioni);
  if (r.status === 401) { location.href = '/accesso'; throw new Error('Accesso richiesto'); }
  let corpo = {};
  try { corpo = await r.json(); } catch { /* vuota */ }
  if (!r.ok) throw new Error(corpo.errore || `Errore ${r.status}`);
  return corpo;
}

const memoria = {
  leggi(k) { try { return localStorage.getItem(k); } catch { return null; } },
  scrivi(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* niente */ } },
};

// =========================================================================
// FACCINA: occhi bianchi, verdi, rossi, arrabbiati, felici, dubbiosi, assonnati
// =========================================================================
const UMORI = ['normale', 'ascolto', 'felice', 'pensa', 'rosso', 'arrabbiato', 'dubbio', 'sonno', 'triste', 'azzurro'];
let umoreBase = 'normale';
let occhiScelti = false; // colore scelto da te con 'occhi ...'
let timerUmore = null;
let ultimaAttivita = Date.now();
let occupato = false; // ascolta, pensa o parla

let umoreAttuale = 'normale';
let irritazione = 0; // sale quando sbagli o lo tocchi troppo, scende col tempo

// spontaneo = espressione passeggera di quando si annoia: non cambia il suo stato d'animo
function umore(nome, durataMs = 0, spontaneo = false) {
  clearTimeout(timerUmore);
  if (!spontaneo) umoreAttuale = nome;
  UMORI.forEach((u) => faccia.classList.remove('umore-' + u));
  faccia.classList.add('umore-' + nome);
  if (durataMs) timerUmore = setTimeout(() => umore(umoreBase, 0, spontaneo), durataMs);
}

function scriviStato(t, vivo = false) { stato.textContent = t; stato.classList.toggle('vivo', vivo); }

let animScorri = null;
function mostra(testo, errore = false) {
  cancelAnimationFrame(animScorri);
  didascalia.textContent = testo;
  didascalia.classList.toggle('errore', errore);
  didascalia.scrollTop = 0;
  scorriPiano();
}

// frase corta che non ci sta: scorre piano piano verso l'alto per farla leggere
function scorriPiano() {
  const inizio = performance.now() + 1400; // prima lascia leggere l'inizio
  const velocita = 11; // pixel al secondo
  let ultimo = null;
  const passo = (t) => {
    const max = didascalia.scrollHeight - didascalia.clientHeight;
    if (max <= 1) return;
    if (t >= inizio) {
      if (ultimo !== null) didascalia.scrollTop = Math.min(max, didascalia.scrollTop + velocita * (t - ultimo) / 1000);
      ultimo = t;
      if (didascalia.scrollTop >= max - 0.5) return;
    }
    animScorri = requestAnimationFrame(passo);
  };
  animScorri = requestAnimationFrame(passo);
}
didascalia.addEventListener('pointerdown', () => cancelAnimationFrame(animScorri));

// risposte lunghe, calcoli, formule, elenchi: JV va nell'angolo (come in videochiamata)
// e il testo occupa tutto lo schermo, come una conversazione
const app = document.getElementById('app');
function eLunga(testo) {
  const parole = testo.trim().split(/\s+/).length;
  return parole > 30 || /\n/.test(testo.trim()) || /[=^√×÷∫∑]|\d\s*[+\-*/:]\s*\d|\[\d+\]/.test(testo);
}
let ultimaDomanda = '';
function apriChiamata(domanda, testo, errore) {
  $('#lungo-domanda').textContent = domanda;
  $('#lungo-domanda').hidden = !domanda;
  const t = $('#lungo-testo');
  t.textContent = testo;
  t.classList.toggle('errore', errore);
  app.classList.add('chiamata');
  $('#lungo').scrollTop = 0;
  requestAnimationFrame(() => posizionaPip(angoloPip, false)); // nell'ultimo angolo dove l'avevi messo
}
function chiudiChiamata() {
  app.classList.remove('chiamata');
  faccia.style.left = faccia.style.top = faccia.style.right = faccia.style.bottom = '';
  faccia.classList.remove('trascina', 'aggancia');
}

// Riquadro di JV trascinabile col dito (come la videochiamata di WhatsApp):
// lo sposti dove non copre il testo e quando lo lasci si aggancia all'angolo piu' vicino.
// Un tocco senza trascinare riporta la faccia grande.
let angoloPip = (() => { try { return localStorage.getItem('jv_angolo_pip') || 'alto-destra'; } catch { return 'alto-destra'; } })();
function posizionaPip(angolo, animato) {
  const margine = 6;
  const r = { width: faccia.offsetWidth, height: faccia.offsetHeight }; // senza l'animazione di ingresso
  // area VISIBILE (sul Rabbit R1 innerHeight puo' essere sbagliato: uso anche l'altezza misurata)
  const altezzaVista = Math.min(window.innerHeight || 9999, document.documentElement.clientHeight || 9999,
    parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--alt')) || 9999);
  const larghezzaVista = Math.min(window.innerWidth || 9999, document.documentElement.clientWidth || 9999);
  const alto = $('.testa').getBoundingClientRect().bottom + 4;
  const barraTop = Math.min($('#barra').getBoundingClientRect().top, altezzaVista);
  const basso = Math.max(alto, barraTop - r.height - 6);
  const x = angolo.endsWith('sinistra') ? margine : Math.max(margine, larghezzaVista - r.width - margine);
  let y = angolo.startsWith('alto') ? alto : basso;
  y = Math.max(0, Math.min(y, altezzaVista - r.height - margine)); // mai fuori dallo schermo
  faccia.classList.toggle('aggancia', !!animato);
  faccia.style.right = 'auto'; faccia.style.bottom = 'auto';
  faccia.style.left = x + 'px'; faccia.style.top = y + 'px';
  // il testo lascia libero lo spazio dove sta il riquadro
  const spazio = r.height + 8 + 'px';
  $('#lungo').style.paddingTop = angolo.startsWith('alto') ? spazio : '6px';
  $('#lungo').style.paddingBottom = angolo.startsWith('basso') ? spazio : '10px';
}
let trascina = null;
faccia.addEventListener('pointerdown', (e) => {
  if (!app.classList.contains('chiamata')) return;
  const r = faccia.getBoundingClientRect();
  trascina = { id: e.pointerId, dx: e.clientX - r.left, dy: e.clientY - r.top, x0: e.clientX, y0: e.clientY, mosso: false };
  faccia.setPointerCapture(e.pointerId);
  faccia.classList.add('trascina'); faccia.classList.remove('aggancia');
});
faccia.addEventListener('pointermove', (e) => {
  if (!trascina || e.pointerId !== trascina.id) return;
  if (Math.hypot(e.clientX - trascina.x0, e.clientY - trascina.y0) > 5) trascina.mosso = true;
  if (!trascina.mosso) return;
  const r = faccia.getBoundingClientRect();
  const H = Math.min(window.innerHeight || 9999, document.documentElement.clientHeight || 9999);
  const W = Math.min(window.innerWidth || 9999, document.documentElement.clientWidth || 9999);
  const x = Math.min(W - r.width, Math.max(0, e.clientX - trascina.dx));
  const y = Math.min(H - r.height, Math.max(0, e.clientY - trascina.dy));
  faccia.style.right = 'auto'; faccia.style.bottom = 'auto';
  faccia.style.left = x + 'px'; faccia.style.top = y + 'px';
});
function finisciTrascina(e) {
  if (!trascina || e.pointerId !== trascina.id) return;
  const mosso = trascina.mosso;
  trascina = null;
  faccia.classList.remove('trascina');
  if (!mosso) { chiudiChiamata(); return; } // semplice tocco: faccia grande
  const r = faccia.getBoundingClientRect();
  const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  const H = Math.min(window.innerHeight || 9999, document.documentElement.clientHeight || 9999);
  const W = Math.min(window.innerWidth || 9999, document.documentElement.clientWidth || 9999);
  angoloPip = (cy < H / 2 ? 'alto' : 'basso') + '-' + (cx < W / 2 ? 'sinistra' : 'destra');
  try { localStorage.setItem('jv_angolo_pip', angoloPip); } catch { /* */ }
  posizionaPip(angoloPip, true);
}
faccia.addEventListener('pointerup', finisciTrascina);
faccia.addEventListener('pointercancel', finisciTrascina);
function mostraRisposta(domanda, testo, errore) {
  if (eLunga(testo)) { apriChiamata(domanda, testo, errore); mostra(testo, errore); }
  else { chiudiChiamata(); mostra(testo, errore); }
}

// =========================================================================
// SUONI DA ROBOTTINO (bip generati dal browser, nessun file)
// =========================================================================
let ctxAudio = null;
function audio() {
  if (!ctxAudio) { try { ctxAudio = new (window.AudioContext || window.webkitAudioContext)(); } catch { return null; } }
  if (ctxAudio.state === 'suspended') ctxAudio.resume();
  return ctxAudio;
}
function nota(f1, f2, inizio, durata, forma = 'square', volume = 0.06) {
  const c = audio();
  if (!c) return;
  const t = c.currentTime + inizio;
  const o = c.createOscillator();
  const g = c.createGain();
  o.type = forma;
  o.frequency.setValueAtTime(f1, t);
  o.frequency.exponentialRampToValueAtTime(f2, t + durata);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(volume, t + 0.02);
  g.gain.exponentialRampToValueAtTime(0.0001, t + durata);
  o.connect(g); g.connect(c.destination);
  o.start(t); o.stop(t + durata + 0.02);
}
const SUONI = {
  felice: () => { nota(700, 1100, 0, 0.09); nota(1100, 1600, 0.1, 0.12); },
  carezza: () => { for (let i = 0; i < 5; i++) nota(900 + i * 60, 1300 + i * 80, i * 0.07, 0.06, 'sine', 0.05); },
  arrabbiato: () => { nota(220, 150, 0, 0.18, 'sawtooth', 0.05); nota(200, 120, 0.2, 0.25, 'sawtooth', 0.05); },
  ascolto: () => nota(600, 1200, 0, 0.12, 'sine', 0.06),
  dubbio: () => { nota(500, 700, 0, 0.1, 'triangle'); nota(700, 450, 0.12, 0.14, 'triangle'); },
  sonno: () => { nota(800, 300, 0, 0.6, 'sine', 0.05); },
  sveglia: () => { nota(300, 900, 0, 0.25, 'sine', 0.05); nota(900, 1400, 0.26, 0.1); },
  balla: () => [523, 659, 784, 659, 880, 784, 659, 1046].forEach((f, i) => nota(f, f * 1.01, i * 0.16, 0.13, 'square', 0.045)),
};
function suono(nome) { try { SUONI[nome] && SUONI[nome](); } catch { /* audio non disponibile */ } }

// sbatte le palpebre ogni tanto
(function palpebre() {
  setTimeout(() => {
    if (!faccia.classList.contains('umore-sonno')) {
      occhi.classList.add('palpebre');
      setTimeout(() => occhi.classList.remove('palpebre'), 140);
      if (Math.random() < 0.2) setTimeout(() => { occhi.classList.add('palpebre'); setTimeout(() => occhi.classList.remove('palpebre'), 120); }, 300);
    }
    palpebre();
  }, 2200 + Math.random() * 4500);
}());

// quando non fa niente si guarda intorno, cambia espressione ogni tanto e alla fine si addormenta
setInterval(() => {
  if (occupato) return;
  const fermo = Date.now() - ultimaAttivita;
  if (fermo > 120000) {
    if (!faccia.classList.contains('umore-sonno')) {
      occhi.classList.add('sbadiglio'); suono('sonno'); mostra('Ahhh… vado in pausa.');
      setTimeout(() => { occhi.classList.remove('sbadiglio'); umore('sonno'); scriviStato('In pausa'); }, 1600);
    }
    return;
  }
  if (irritazione > 0 && Math.random() < 0.12) { irritazione--; if (irritazione < 2 && umoreBase === 'rosso' && !occhiScelti) { umoreBase = 'normale'; umore('normale'); } }
  const r = Math.random();
  if (r < 0.015 && irritazione === 0) { balla(false); return; }
  if (r < 0.45) { sguardo.x = Math.random() * 16 - 8; sguardo.y = Math.random() * 10 - 5; }
  else if (r < 0.6) { sguardo.x = 0; sguardo.y = 0; }
  else if (r < 0.68) umore('felice', 1800, true);
  else if (r < 0.74) umore('dubbio', 1600, true);
  else if (r < 0.78) umore('ascolto', 1400, true);
  else if (r < 0.81) umore('rosso', 1200, true);
}, 3500);

// micro-movimenti: piccoli scatti dello sguardo (saccadi) intorno al punto in cui guarda,
// come gli occhi veri e i robottini da scrivania. Si sommano al dondolio continuo del CSS.
const sguardo = { x: 0, y: 0 };
(function saccadi() {
  if (!occhi.classList.contains('balla')) {
    const j = faccia.classList.contains('umore-sonno') ? 0.6 : 2.4; // da assonnato si muove pochissimo
    const x = sguardo.x + (Math.random() * 2 - 1) * j;
    const y = sguardo.y + (Math.random() * 2 - 1) * j * 0.7;
    occhi.style.transform = `translate(${x.toFixed(1)}%, ${y.toFixed(1)}%)`;
  }
  setTimeout(saccadi, 700 + Math.random() * 2300);
}());

function sveglia() {
  ultimaAttivita = Date.now();
  if (faccia.classList.contains('umore-sonno')) {
    umore(umoreBase); scriviStato('Pronto'); suono('sveglia');
    mostra(['Eccomi.', 'Sveglio. Più o meno.', 'Che c’è?', 'Sono qui.'][Math.floor(Math.random() * 4)]);
    return true;
  }
  return false;
}
['pointerdown', 'keydown'].forEach((e) => document.addEventListener(e, () => { audio(); }, { once: true }));
document.addEventListener('keydown', sveglia);

// balletto (comando "balla" o, raramente, da solo)
function balla(conVoce) {
  occhi.classList.add('balla');
  umore('felice', 2600);
  suono('balla');
  mostra('La la la ♪');
  setTimeout(() => occhi.classList.remove('balla'), 2600);
  if (conVoce) setTimeout(() => parla('La la la.'), 1400);
}

// carezze: toccalo sulla faccia (se esageri si arrabbia)
let tocchi = [];
let offesoFino = 0; // dopo essersi arrabbiato resta offeso per un po'
faccia.addEventListener('pointerdown', (e) => {
  if (app.classList.contains('chiamata')) return; // in videochiamata il riquadro si trascina (vedi sotto)
  if (e.target === didascalia) return;
  if (sveglia()) return;
  if (occupato) return;
  const adesso = Date.now();
  if (adesso < offesoFino) {
    umore('arrabbiato', 2000); suono('arrabbiato');
    mostra(['Ho detto basta.', 'Non ti parlo.', 'Offeso. Riprova tra un po’.'][Math.floor(Math.random() * 3)], true);
    offesoFino = adesso + 6000;
    return;
  }
  tocchi = tocchi.filter((t) => adesso - t < 4000);
  tocchi.push(adesso);
  const n = tocchi.length;
  if (n <= 3) {
    umore('felice', 1800); suono('carezza');
    mostra(['Hehe.', 'Mi piace.', 'Ancora.', 'Bzzz… piacevole.', 'Ok, sei perdonato. Per ora.'][Math.floor(Math.random() * 5)]);
  } else if (n <= 6) {
    umore('dubbio', 1800); suono('dubbio'); mostra(['Ok, basta.', 'Calma.', 'Mi stai consumando lo schermo.'][n % 3]);
  } else {
    irritazione = Math.min(5, irritazione + 1);
    umore('arrabbiato', 3000); suono('arrabbiato');
    mostra(['Smettila di toccarmi, coglione.', 'Giù le mani, pirla.', 'Ancora un tocco e ti cambio la password.'][Math.floor(Math.random() * 3)], true);
    tocchi = [];
    offesoFino = adesso + 8000;
  }
});

// "occhi rossi", "occhi verdi", "occhi bianchi", "faccia arrabbiata"...
function comandoOcchi(t) {
  const basso = t.toLowerCase().trim();
  if (/^(balla|fai un balletto|balletto|canta|fammi un balletto)\b/.test(basso)) { balla(true); return true; }
  const m = basso.match(/^(?:metti |fai )?(?:gli )?(?:occhi|faccia|faccina)\s+(rossi|rossa|verdi|verde|bianchi|bianca|normali|normale|arrabbiat[oaie]|felici|felice|tristi|triste|azzurri|azzurra|blu)$/);
  if (!m) return false;
  const v = m[1];
  umoreBase = /^ross/.test(v) ? 'rosso' : /^verd/.test(v) ? 'ascolto' : /^arrabb/.test(v) ? 'arrabbiato'
    : /^felic/.test(v) ? 'felice' : /^trist/.test(v) ? 'triste' : /^(azzurr|blu)/.test(v) ? 'azzurro' : 'normale';
  occhiScelti = umoreBase !== 'normale';
  memoria.scrivi('jarvis_r1_occhi', umoreBase);
  umore(umoreBase);
  mostra('Fatto.');
  return true;
}

// =========================================================================
// VOCE (Piper sul server, un po' robotica; se manca, la voce del browser)
// =========================================================================
function perLaVoce(testo) {
  let t = String(testo);
  if (t.startsWith('(Ollama')) {
    const m = t.match(/\[1\][^\n]*\n([\s\S]*?)(\n\[2\]|$)/);
    t = 'Ecco cosa dicono le mie fonti. ' + (m ? m[1] : '');
  }
  t = t.replace(/\[\d+\]/g, '').replace(/https?:\/\/\S+/g, '').replace(/\s+/g, ' ').trim();
  return t.length > 700 ? (t.slice(0, 700).replace(/[^.!?]*$/, '') || t.slice(0, 700)) : t;
}

let audioAttuale = null;
let voceServer = true;
let iaServer = false; // il server ha un'IA (Ollama o Gemini)?

function voceBrowser(t) {
  return new Promise((ok) => {
    if (!window.speechSynthesis) { ok(); return; }
    const u = new SpeechSynthesisUtterance(t);
    u.lang = 'it-IT'; u.pitch = 1.6; u.rate = 1.05; // piccolo robot: voce acuta
    u.onend = u.onerror = () => ok();
    speechSynthesis.speak(u);
  });
}

// le frasi vanno in coda: il verso del meme e la risposta non si sovrappongono
let codaVoce = Promise.resolve();
let generazioneVoce = 0; // zittisci() annulla anche le frasi in coda
// quanto e' arrabbiato mentre parla (0-3): la voce diventa piu' robotica e con interferenze
function livelloRabbia() {
  const arrabbiato = umoreAttuale === 'arrabbiato' || umoreAttuale === 'rosso';
  if (irritazione >= 5) return 3;
  if (irritazione >= 3) return arrabbiato ? 3 : 2;
  if (arrabbiato) return irritazione >= 2 ? 2 : 1;
  return 0;
}

function parla(testo) {
  const g = generazioneVoce;
  const rabbia = livelloRabbia(); // calcolata adesso, non quando arriva il turno
  codaVoce = codaVoce.then(() => (g === generazioneVoce ? parlaSubito(testo, rabbia) : null)).catch(() => {});
  return codaVoce;
}

let parlando = false;
const ICONA_VOCE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 10v4M10 7v10M14 9v6M18 10v4"/></svg>';
const ICONA_STOP = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor"/></svg>';
function aggiornaStop() { // come su Claude: mentre risponde il tasto diventa "stop"
  const b = $('#btn-voce');
  const stop = parlando && !modoVoce;
  b.classList.toggle('stop', stop);
  b.innerHTML = stop ? ICONA_STOP : ICONA_VOCE;
  b.setAttribute('aria-label', stop ? 'Ferma' : 'Conversazione a voce');
}

async function parlaSubito(testo, rabbia = 0) {
  const t = perLaVoce(testo);
  if (!t) return;
  ultimaAttivita = Date.now();
  if (faccia.classList.contains('umore-sonno')) { umore(umoreBase); scriviStato('Pronto'); } // apre gli occhi e parla
  parlando = true; aggiornaStop();
  faccia.classList.add('parla');
  faccia.dataset.interferenza = rabbia || '';
  scriviStato('Parlo…', true);
  try {
    if (voceServer) {
      try {
        const r = await fetch('/api/voce', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ testo: t, stile: 'r1', rabbia }) });
        if (!r.ok) throw new Error('voce server assente');
        const url = URL.createObjectURL(await r.blob());
        await new Promise((ok) => {
          audioAttuale = new Audio(url);
          audioAttuale.onended = audioAttuale.onerror = () => { URL.revokeObjectURL(url); ok(); };
          audioAttuale.play().catch(() => ok());
        });
        return;
      } catch { voceServer = false; }
    }
    await voceBrowser(t);
  } finally {
    audioAttuale = null;
    faccia.classList.remove('parla');
    faccia.dataset.interferenza = '';
    parlando = false; aggiornaStop();
  }
}

function zittisci() {
  generazioneVoce++;
  if (audioAttuale) { audioAttuale.pause(); audioAttuale.onended && audioAttuale.onended(); }
  if (window.speechSynthesis) speechSynthesis.cancel();
}

// =========================================================================
// ASCOLTO: riconoscimento del browser se c'e', altrimenti Vosk sul server (offline)
// =========================================================================
const Riconoscitore = window.SpeechRecognition || window.webkitSpeechRecognition;
try { localStorage.removeItem('jarvis_r1_vosk'); } catch { /* vecchia scelta "per sempre": ora si riprova ogni volta */ }
// se il riconoscimento del browser non funziona (rete, Edge, permessi del servizio) si usa quello del PC (Vosk)
// solo fino a quando la pagina resta aperta: alla prossima apertura si riprova quello del browser
let usaVosk = !Riconoscitore || sessionStorage.getItem('jv_usa_vosk') === '1';
let motoreAscolto = '';
let fermaAscolto = null;
const ERRORI_MIC = {
  'not-allowed': 'Microfono bloccato: clicca sul lucchetto vicino all\'indirizzo → Microfono → Consenti, poi ricarica la pagina. '
    + 'Su Windows controlla anche Impostazioni → Privacy e sicurezza → Microfono → "Consenti alle app desktop".',
  NotAllowedError: 'Microfono bloccato: clicca sul lucchetto vicino all\'indirizzo → Microfono → Consenti, poi ricarica la pagina.',
  NotFoundError: 'Nessun microfono trovato: collegalo o sceglilo in Impostazioni di Windows → Sistema → Audio → Input.',
  NotReadableError: 'Il microfono è usato da un\'altra app (es. la finestra "JARVIS - Ascolto", Discord, Teams): chiudila e riprova.',
  'audio-capture': 'Il browser non riesce a usare il microfono: controlla che sia collegato e scelto in Windows.',
};
const spiegaErroreMic = (e) => ERRORI_MIC[e.name] || ERRORI_MIC[e.message] || ('Microfono: ' + (e.message || e.name));

// Ascolta TUTTA la frase: resta in ascolto anche nelle piccole pause e si ferma solo dopo
// ~1,8 secondi di silenzio (o quando tocchi di nuovo il microfono). Mentre parli il testo compare nella barra.
const SILENZIO_FINE_MS = 1800;
function ascoltaBrowser() {
  return new Promise((ok, ko) => {
    const r = new Riconoscitore();
    r.lang = 'it-IT'; r.interimResults = true; r.continuous = true; r.maxAlternatives = 1;
    const finali = [];
    let parziale = '';
    let timer = null;
    let chiuso = false;
    let sentito = false;
    const testo = () => (finali.join(' ') + ' ' + parziale).replace(/\s+/g, ' ').trim();
    const ferma = () => { clearTimeout(timer); try { r.stop(); } catch { /* gia' fermo */ } };
    const silenzio = (ms) => { clearTimeout(timer); timer = setTimeout(ferma, ms); };
    r.onresult = (ev) => {
      sentito = true;
      parziale = '';
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        if (ev.results[i].isFinal) finali[i] = ev.results[i][0].transcript.trim();
        else parziale += ev.results[i][0].transcript;
      }
      campo.value = testo();
      aggiornaBarra();
      silenzio(SILENZIO_FINE_MS); // ogni parola nuova rimanda la fine
    };
    r.onerror = (ev) => {
      if (ev.error === 'no-speech' || ev.error === 'aborted') return;
      chiuso = true; clearTimeout(timer); ko(new Error(ev.error));
    };
    r.onend = () => { if (!chiuso) { chiuso = true; clearTimeout(timer); ok(testo()); } };
    fermaAscolto = ferma;
    try { r.start(); } catch (e) { chiuso = true; ko(e); return; }
    silenzio(8000); // se non dici niente per 8 secondi, smette
    // alcuni browser (Edge, Chrome senza rete) "ascoltano" ma non restituiscono mai niente: dopo 9 s senza parole
    // e con il microfono che sente voce, passo al riconoscimento del PC
    setTimeout(() => { if (!sentito && !chiuso && livelloMic > 0.03) { chiuso = true; ferma(); ko(new Error('nessun-risultato')); } }, 9000);
  });
}

let livelloMic = 0; // volume del microfono (0..1), per la barretta e per capire se stai parlando
let piccoMic = 0;   // volume massimo durante l'ultimo ascolto
function pcm16k(pezzi, frequenza) {
  const tutti = new Float32Array(pezzi.reduce((n, p) => n + p.length, 0));
  let pos = 0;
  for (const p of pezzi) { tutti.set(p, pos); pos += p.length; }
  const passo = frequenza / 16000;
  const pcm = new Int16Array(Math.floor(tutti.length / passo));
  for (let i = 0; i < pcm.length; i++) { // media dei campioni (filtro semplice): audio piu' pulito per Vosk
    const a = Math.floor(i * passo), b = Math.max(a + 1, Math.floor((i + 1) * passo));
    let somma = 0;
    for (let j = a; j < b && j < tutti.length; j++) somma += tutti[j];
    const v = Math.max(-1, Math.min(1, somma / (b - a)));
    pcm[i] = v < 0 ? v * 0x8000 : v * 0x7fff;
  }
  return pcm;
}
async function ascoltaVosk() {
  const flusso = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const sorgente = ctx.createMediaStreamSource(flusso);
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  const pezzi = [];
  const inizio = Date.now();
  let parlato = false;
  let ultimoSuono = Date.now();
  let ultimoInvio = 0;
  let inViaggio = false;
  // mentre parli, ogni 1,5 s mando quello che hai detto finora: le parole compaiono nella barra
  const anteprima = async () => {
    if (inViaggio || !parlato) return;
    inViaggio = true;
    try {
      const r = await api('/api/trascrivi', pcm16k(pezzi, ctx.sampleRate).buffer, true);
      if (r.testo && fermaAscolto) { campo.value = r.testo; aggiornaBarra(); }
    } catch { /* l'anteprima e' facoltativa */ } finally { inViaggio = false; }
  };
  await new Promise((fine) => {
    fermaAscolto = fine;
    proc.onaudioprocess = (e) => {
      const x = e.inputBuffer.getChannelData(0);
      pezzi.push(new Float32Array(x));
      let somma = 0;
      for (let i = 0; i < x.length; i++) somma += x[i] * x[i];
      livelloMic = Math.sqrt(somma / x.length);
      if (livelloMic > 0.015) { parlato = true; ultimoSuono = Date.now(); }
      const ora = Date.now();
      if (parlato && ora - ultimoInvio > 1500) { ultimoInvio = ora; anteprima(); }
      if ((parlato && ora - ultimoSuono > 1600) || ora - inizio > 25000 || (!parlato && ora - inizio > 8000)) fine();
    };
    sorgente.connect(proc); proc.connect(ctx.destination);
  });
  proc.disconnect(); sorgente.disconnect(); flusso.getTracks().forEach((t) => t.stop());
  const frequenza = ctx.sampleRate;
  ctx.close();
  livelloMic = 0;
  if (!parlato) return '';
  scriviStato('Trascrivo…', true);
  const r = await api('/api/trascrivi', pcm16k(pezzi, frequenza).buffer, true);
  if (r.errore) throw new Error(r.errore);
  return (r.testo || '').trim();
}

// misura il volume del microfono in sottofondo mentre ascolta il browser (serve a capire se il browser "dorme")
async function misuraLivello(durataMs) {
  try {
    const flusso = await navigator.mediaDevices.getUserMedia({ audio: true });
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const an = ctx.createAnalyser();
    ctx.createMediaStreamSource(flusso).connect(an);
    const buf = new Float32Array(an.fftSize);
    const fine = Date.now() + durataMs;
    while (Date.now() < fine && (fermaAscolto || Date.now() < fine - durataMs + 1500)) {
      an.getFloatTimeDomainData(buf);
      livelloMic = Math.sqrt(buf.reduce((s, v) => s + v * v, 0) / buf.length);
      piccoMic = Math.max(piccoMic, livelloMic);
      await new Promise((ok) => setTimeout(ok, 120));
    }
    flusso.getTracks().forEach((t) => t.stop()); ctx.close();
  } catch { /* solo misura */ }
}

// ---- Rabbit R1: riconoscimento vocale del dispositivo (CreationVoiceHandler) ----
let attesaR1 = null;
const gestorePrecedente = window.onPluginMessage;
window.onPluginMessage = (dati) => {
  try {
    const d = typeof dati === 'string' ? JSON.parse(dati) : dati;
    if (d && d.type === 'sttEnded' && attesaR1) { const fine = attesaR1; attesaR1 = null; fine(String(d.transcript || '').trim()); return; }
  } catch { /* messaggio non nostro */ }
  if (typeof gestorePrecedente === 'function') gestorePrecedente(dati);
};
function ascoltaR1() {
  return new Promise((ok) => {
    attesaR1 = ok;
    window.CreationVoiceHandler.postMessage('start');
    fermaAscolto = () => { try { window.CreationVoiceHandler.postMessage('stop'); } catch { /* */ } };
    setTimeout(() => { if (attesaR1 === ok) { fermaAscolto(); setTimeout(() => { if (attesaR1 === ok) { attesaR1 = null; ok(''); } }, 2500); } }, 15000);
  });
}

async function ascolta() {
  zittisci();
  occupato = true;
  nascondiMeme();
  umore('ascolto');
  suono('ascolto');
  scriviStato('In ascolto…', true);
  campo.value = ''; aggiornaBarra();
  try {
    if (typeof window.CreationVoiceHandler !== 'undefined') { motoreAscolto = 'Rabbit R1'; return await ascoltaR1(); }
    if (!usaVosk) {
      try {
        motoreAscolto = 'browser';
        piccoMic = 0;
        misuraLivello(10000);
        const t0 = Date.now();
        const t = await ascoltaBrowser();
        if (t) return t;
        // il browser non ha restituito parole: se il microfono sentiva voce (o ha smesso subito) il browser non funziona qui
        if (piccoMic > 0.02 || Date.now() - t0 < 2500) throw new Error(piccoMic > 0.02 ? 'nessuna parola riconosciuta' : 'si è fermato subito');
        return t;
      } catch (e) {
        if (/not-allowed/.test(e.message)) throw e;
        // rete, servizio non disponibile, Edge che non risponde...: passo al riconoscimento del PC (Vosk), offline
        usaVosk = true;
        try { sessionStorage.setItem('jv_usa_vosk', '1'); } catch { /* */ }
        mostra('Il riconoscimento del browser non va (' + e.message + '): uso quello del PC. Ripeti pure.');
        await new Promise((ok) => setTimeout(ok, 900));
      }
    }
    motoreAscolto = 'PC (Vosk)';
    scriviStato('In ascolto (PC)…', true);
    return await ascoltaVosk();
  } finally {
    fermaAscolto = null;
    umore(umoreBase);
    scriviStato('Pronto');
  }
}

// =========================================================================
// MEME: quando usarli (solo nei momenti adatti, non a ogni risposta)
// =========================================================================
let erroriDiFila = 0;
let erroriSistema = 0;
let okDiFila = 0;
const RX_INSULTO_A_JV = /\b(sei|che) (proprio )?(stupid|scem|inutil|idiot|cretin|deficient|rott|lent)\w*|fai schifo|fai cagare|ti odio|robot (inutile|stupido|di merda)|vaffanculo|stai zitt/i;
const RX_COMPLIMENTO = /^(bravo|bravissimo|grande|sei (un )?grande|sei forte|sei il migliore|complimenti|ottimo lavoro|grazie mille|ti voglio bene)\b/i;
const RX_CRINGE = /\b(ti amo|sei bellissim\w*|sposami|baciami|amore mio)\b/i;
const RX_BARZELLETTA = /\b(barzelletta|fammi ridere|fai ridere|fammi un meme|un meme|meme a caso)\b/i;
const NOMI_MEME = [
  [/questo va bene|va tutto bene|this is fine|fuoco|fiamme/, 'fine'], [/criceto|triste/, 'criceto'],
  [/risata|dentoni|ridi/, 'risata'], [/schif/, 'schifo'], [/epico|awesome/, 'epico'],
  [/strizzat|cringe/, 'strizzata'], [/among|emergenza|impostore/, 'amongus'], [/sus|sospett/, 'sus'],
  [/\?\?\?|confus|punti interrogativi/, 'confuso'], [/drammatic|dun/, 'drammatico'], [/boom|sopracciglio/, 'boom'],
  [/huh/, 'huh'], [/^no$|spider/, 'no'], [/siu/, 'siuuu'], [/noot|pingu/, 'noot'], [/kowalski|pinguini|analisi/, 'kowalski'],
  [/oof|roblox/, 'oof'], [/risiamo|here we go/, 'ciRisiamo'], [/urlo|urla/, 'urlo'], [/side|occhiata/, 'sideeye'],
  [/balla|happy/, 'gattoballa'], [/esplo/, 'esplosione'],
  [/scheletr|scudo|battaglia/, 'scheletro'], [/tromba|sveglia|cavallo/, 'tromba'], [/triangol|scarpe|cammin/, 'triangolo'],
  [/bottiglia|equilibrio/, 'bottiglia'], [/sorris|denti|gatto nero/, 'sorriso'], [/pace|tramonto|seren|cane/, 'sereno'],
  [/nonno|vecchio|arrabbiat/, 'nonno'], [/scoiattol|fiss|sguardo/, 'scoiattolo'], [/intervist|microfono|commento/, 'intervista'],
  [/parkour|pelo|obby|salt|pozzanghera/, 'parkour'], [/orso|scapp|corri/, 'orso'], [/augh|plankton|disperat/, 'augh'],
  [/sbirci|portatile|laptop|fammi vedere/, 'sbirciata'],
];
const RX_SALUTO = /^(ciao|ehi|hey|ehilà|buongiorno|buonasera|bella)( jv| jarvis)?[!.]*$/i;
const RX_SCUSA_SOSPETTA = /\b(ho finito i compiti|non sono stato io|non è colpa mia|giuro|fidati|non ho fatto niente)\b/i;
const RX_RIMANDO = /^(dopo|più tardi|lo faccio dopo|domani lo faccio|non ho voglia|ora no|adesso no)[.!]*$/i;
const RX_DAVVERO = /^(sei sicuro|davvero|ma va|non ci credo|seriamente|sul serio)\??[!.]*$/i;
const RX_CONGEDO = /^(me ne vado|io vado|vado via|vado a (dormire|letto|studiare|mangiare)|buonanotte|a dopo|ci vediamo|ci sentiamo|bye|addio)( jv| jarvis)?[!.]*$/i;
const RX_SVEGLIA = /^(sveglia|svegliati|sei sveglio\??|buongiorno jv|mi sono svegliato|sono sveglio)[!.?]*$/i;
const RX_SFIDA = /^(sfida|sfidami|combattiamo|battaglia|ti sfido|andiamo|forza|carica|let'?s go)[!.]*$/i;
const RX_FINITO = /^(ho finito( tutto| i compiti)?|finalmente|che pace|finito|fatto tutto|missione compiuta)[!.]*$/i;
const RX_SCAPPA = /^(scappa|scappiamo|corri|arriva (il prof|la prof|mia madre|mio padre|mamma|papà|papa))[!.]*$/i;
const RX_SORRIDI = /^(sorridi|fai un sorriso|fammi un sorriso|sorriso)[!.]*$/i;
let ultimoErrore = '';
const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));

function eTastieraCalpestata(t) {
  const x = t.toLowerCase().replace(/[^a-z]/g, '');
  return x.length >= 5 && !/\s/.test(t.trim()) && (!/[aeiou]/.test(x) || /(asdf|qwer|zxcv|hjkl|sdfg|wert|xcvb)/.test(x));
}

async function reazioneMeme(chiave, aVoce, frase) {
  const f = frase || fraseMeme(chiave);
  const m = mostraMeme(chiave); // se il meme ha un "verso" (Siuuu, Huh...) lo dice da solo
  mostra(f);
  if (aVoce && !(m && m.verso)) await parla(f);
  else await codaVoce;
}

// frasi gestite da JV senza disturbare il server
async function memeLocale(testo, aVoce) {
  const t = testo.toLowerCase().trim();
  if (/^(prova|testa|controlla) (il )?microfono$/.test(t)) { await provaMicrofono(); return true; }
  if (/^(intrattienimi|intrattenimi|fammi divertire|divertimi|fammi compagnia|fai il comico|show|raccontami (delle |qualche |un po' di )?barzellette|fammi ridere tanto)[.!]*$/.test(t)) {
    intrattieni(aVoce); return true;
  }
  if (/^(idee|apri (le )?idee|miglioramenti|apri (i )?miglioramenti)$/.test(t)) { apriIdee(); return true; }
  if (/^\/?(spotify|apri spotify|le mie playlist|playlist|apri le (mie )?playlist|musica|metti (la |un po' di )?musica)[.!]*$/.test(t)) { apriSpotify(); return true; }
  const waApri = t.match(/^(?:apri|mostra|fammi vedere|vai su|entra in|scorri)\s+(?:i messaggi di |la chat (?:di|con) |chat (?:di|con) |whatsapp(?: di| con)? )?(.*)$/);
  if (/^(apri |mostra |vai su |entra in )?(whatsapp|chat whatsapp|le chat|i messaggi whatsapp|la chat di whatsapp)$/.test(t)) { apriWhatsapp(); return true; }
  if (waApri && /^(apri|mostra|fammi vedere|scorri)\s+(i messaggi di|la chat (di|con)|chat (di|con)|whatsapp (di|con))\s+/.test(t)) { apriWhatsapp(waApri[1]); return true; }
  if (/^(misure|dimensioni|misura) (dello |del )?schermo$/.test(t)) { // per adattare JV allo schermo vero del dispositivo
    const vv = window.visualViewport;
    const dvh = (() => { try { return CSS.supports('height', '100dvh'); } catch { return false; } })();
    mostraRisposta('misure schermo', '📏 Misure dello schermo\n'
      + `Finestra: ${window.innerWidth} × ${window.innerHeight}\n`
      + `Pagina: ${document.documentElement.clientWidth} × ${document.documentElement.clientHeight}\n`
      + (vv ? `Area visibile: ${Math.round(vv.width)} × ${Math.round(vv.height)}\n` : 'Area visibile: non disponibile\n')
      + `Schermo: ${screen.width} × ${screen.height}\nPixel per punto: ${window.devicePixelRatio}\n`
      + `Altezza usata da JV: ${getComputedStyle(document.documentElement).getPropertyValue('--alt') || 'non calcolata'}\n`
      + `Supporta dvh: ${dvh ? 'sì' : 'no'}\nBrowser: ${navigator.userAgent.slice(0, 120)}`, false);
    return true;
  }
  if (/^(mostra|fammi vedere|fai vedere)?\s*(tutti )?i meme$/.test(t)) {
    for (const k of Object.keys(MEME)) {
      mostraMeme(k, 2300); mostra(`${MEME[k].nome}: ${fraseMeme(k)}`);
      await pausa(2500);
    }
    nascondiMeme(); mostra('Fine dello spettacolo.');
    return true;
  }
  const m = t.match(/^(?:fai |fammi )?(?:il |la )?meme (.+)$/);
  if (m) {
    const trovato = NOMI_MEME.find(([rx]) => rx.test(m[1]));
    if (trovato) { await reazioneMeme(trovato[1], aVoce); return true; }
  }
  if (RX_BARZELLETTA.test(t)) {
    const k = Object.keys(MEME)[Math.floor(Math.random() * Object.keys(MEME).length)];
    await reazioneMeme(k, aVoce);
    return true;
  }
  if (prefServer.meme === 'mai') return false; // con i meme spenti restano solo i comandi espliciti
  // con l'IA attiva gli insulti li capisce lei (e si arrabbia a modo suo); senza, criceto triste
  if (RX_INSULTO_A_JV.test(t) && !iaServer) { await reazioneMeme('criceto', aVoce); return true; }
  if (RX_SALUTO.test(t)) { await reazioneMeme('noot', aVoce, 'Noot noot! Ciao.'); return true; }
  if (RX_SCUSA_SOSPETTA.test(t)) { await reazioneMeme(Math.random() < 0.6 ? 'amongus' : 'sus', aVoce); return true; }
  if (RX_RIMANDO.test(t)) { await reazioneMeme('sideeye', aVoce); return true; }
  if (RX_DAVVERO.test(t)) { await reazioneMeme(Math.random() < 0.6 ? 'boom' : 'scoiattolo', aVoce); return true; }
  if (RX_CONGEDO.test(t)) { await reazioneMeme('triangolo', aVoce); return true; }
  if (RX_SVEGLIA.test(t)) { await reazioneMeme('tromba', aVoce); return true; }
  if (RX_SFIDA.test(t)) { await reazioneMeme('scheletro', aVoce); return true; }
  if (RX_FINITO.test(t)) { await reazioneMeme('sereno', aVoce); return true; }
  if (RX_SCAPPA.test(t)) { await reazioneMeme('orso', aVoce); return true; }
  if (RX_SORRIDI.test(t)) { await reazioneMeme('sorriso', aVoce); return true; }
  if (RX_CRINGE.test(t)) { await reazioneMeme('strizzata', aVoce, 'Cringe. Livello massimo.'); return true; }
  if (RX_COMPLIMENTO.test(t)) { await reazioneMeme('epico', aVoce); return true; }
  if (eTastieraCalpestata(testo)) { await reazioneMeme('strizzata', aVoce, 'Ma che hai scritto? Sembra una tastiera calpestata.'); return true; }
  return false;
}

// meme mentre pensa: comandi lunghi (riepilogo, compiti, guide...)
function memeMentrePensa(comando) {
  if (prefServer.meme === 'mai') return null;
  if (/\b(leggi|leggimi|controlla|mostra)\b.*\b(posta|email|mail|messaggi|whatsapp|chat)\b/i.test(comando) && Math.random() < 0.45) return 'sbirciata';
  return /\b(analizza|riepilogo|rapporto|controlla (i )?compiti|scansiona|guida|pulizia|novit)/i.test(comando) && Math.random() < 0.5
    ? 'kowalski' : null;
}

// meme in reazione alla risposta del server
function memePerRisposta(r, comando) {
  const freq = prefServer.meme;
  if (freq === 'mai') return null;
  const caso = Math.random() * (freq === 'spesso' ? 0.55 : 1); // "spesso": soglie raggiunte piu' facilmente
  const testo = r.testo || '';
  if (r.esito === 'errore_utente') {
    erroriDiFila++; okDiFila = 0;
    const stesso = comando.trim().toLowerCase() === ultimoErrore;
    ultimoErrore = comando.trim().toLowerCase();
    if (stesso) return 'ciRisiamo';                      // stesso errore ripetuto
    if (irritazione >= 5) return caso < 0.4 ? 'urlo' : caso < 0.7 ? 'augh' : 'schifo';
    if (erroriDiFila >= 4) return caso < 0.35 ? 'risata' : caso < 0.6 ? 'schifo' : caso < 0.8 ? 'urlo' : null;
    if (erroriDiFila === 3) return caso < 0.45 ? 'risata' : caso < 0.7 ? 'sideeye' : null;
    if (erroriDiFila === 2) return caso < 0.35 ? 'strizzata' : null;
    return null;
  }
  ultimoErrore = '';
  if (r.esito === 'errore') {
    erroriSistema++; okDiFila = 0;
    if (/offline|spent|non collegat|non avviat/i.test(testo)) return 'oof';
    if (erroriSistema >= 3) return caso < 0.5 ? 'nonno' : 'augh';
    return erroriSistema >= 2 || /non raggiungibile|non disponibile/i.test(testo) ? 'fine' : (caso < 0.25 ? 'oof' : null);
  }
  if (/\b(non posso|non lo faccio|rifiut|serve .*conferm|scrivi .*confermo|prima (devi|mostra|fammi))/i.test(testo)) return 'no';
  if (r.esito === 'sconosciuto') return caso < 0.4 ? 'confuso' : caso < 0.75 ? 'huh' : null;
  if (r.esito === 'incerto' || /^Dati insufficienti/.test(testo)) return caso < 0.3 ? 'sus' : caso < 0.45 ? 'boom' : caso < 0.6 ? 'scoiattolo' : null;
  const dopoTantiErrori = erroriDiFila >= 2;
  erroriDiFila = 0; erroriSistema = 0; okDiFila++;
  if (dopoTantiErrori) return caso < 0.7 ? 'parkour' : null;              // ce l'hai fatta, per un pelo
  if (/\b(che ne pensi|cosa ne pensi|la tua opinione|il tuo parere)\b/i.test(comando)) return caso < 0.35 ? 'intervista' : null;
  if (/manda esercizio/i.test(comando) && /inviat|mandat/i.test(testo)) return 'siuuu';
  if (/\b(svuota|elimina|cancella|pulisci)\b/i.test(comando)) return caso < 0.7 ? 'esplosione' : null;
  if (/\b(spotify|riproduci|metti (su )?(la |una )?(canzone|musica|playlist)|play)\b/i.test(comando)) return caso < 0.6 ? 'gattoballa' : null;
  if (/\b(verifica|interrogazione|compito in classe)\b/i.test(testo) && /\b(nuov|domani|oggi)/i.test(testo)) return caso < 0.4 ? 'drammatico' : caso < 0.7 ? 'orso' : null;
  if (/\b(sveglia|svegliami|timer)\b/i.test(comando)) return caso < 0.5 ? 'tromba' : null;
  if (/\b(segna|fatto|completat|finit)\w*/i.test(comando) && /\b(compit|eserciz|promemoria)\w*/i.test(comando)) return caso < 0.5 ? 'sereno' : null;
  if (okDiFila % 6 === 0) return caso < 0.4 ? 'epico' : caso < 0.6 ? 'siuuu' : null;
  return null;
}

// =========================================================================
// INVIO DEI COMANDI E CONVERSAZIONE
// =========================================================================
let idConversazione = memoria.leggi('jarvis_r1_conv');

function umorePerEsito(esito, testo) {
  if (esito === 'errore_utente') {
    irritazione = Math.min(5, irritazione + 1);
    if (irritazione >= 3 && !occhiScelti) umoreBase = 'rosso'; // resta con gli occhi rossi finche' non si calma
    suono('arrabbiato');
    return umore('arrabbiato', 4500);
  }
  if (esito === 'errore') { suono('dubbio'); return umore('rosso', 3500); }
  if (esito === 'incerto' || esito === 'sconosciuto' || /^Dati insufficienti/.test(testo)) { suono('dubbio'); return umore('dubbio', 3500); }
  if (irritazione > 0 && Math.random() < 0.5) irritazione--; // un comando giusto lo calma un po'
  suono('felice');
  return umore('felice', 2200);
}

// ---- coda: se JV sta ancora lavorando, le domande nuove aspettano il loro turno ----
const coda = [];
let lavorando = false;
function aggiornaCoda() {
  const box = $('#coda');
  box.hidden = coda.length === 0;
  if (coda.length) $('#coda-testo').textContent = `In coda (${coda.length}): ` + coda.map((c) => `«${c.testo}»`).join(' · ');
}
$('#btn-svuota-coda').addEventListener('click', () => { coda.length = 0; aggiornaCoda(); });

async function invia(testo, aVoce, foto = null) {
  testo = (testo || '').trim();
  if (!testo) return;
  if (/^\/?(gioco|giochi|giochiamo|gioca|giocare|minigiochi)$/i.test(testo) ||
      /^(fai|fammi|facciamo|giochiamo|voglio giocare|vuoi giocare|gioca|giochiamo a)\b.*\b(scacchi|tris|forza ?4|memory|2048|campo minato|impiccato|sasso carta forbici|una partita|a qualcosa)\b/i.test(testo)) { // sezione giochi
    campo.value = ''; aggiornaBarra(); chiudiChiamata(); apriGiochi(); return;
  }
  if (lavorando) { coda.push({ testo, aVoce, foto }); campo.value = ''; aggiornaBarra(); aggiornaCoda(); suono('ascolto'); return; }
  lavorando = true;
  try {
    await eseguiRichiesta(testo, aVoce, foto);
    while (coda.length) {
      const prossima = coda.shift();
      aggiornaCoda();
      await eseguiRichiesta(prossima.testo, prossima.aVoce, prossima.foto);
    }
  } finally { lavorando = false; aggiornaCoda(); }
}

async function eseguiRichiesta(testo, aVoce, foto = null) {
  if (typeof fermaShow === 'function') fermaShow(); // scrivi qualcosa: lo show si ferma
  mostraSuggerimenti(false);
  if (!foto) ultimaDomanda = testo;
  ultimaAttivita = Date.now();
  if (comandoOcchi(testo)) { campo.value = ''; aggiornaBarra(); if (aVoce && !occhi.classList.contains('balla')) await parla('Fatto.'); return; }
  nascondiMeme();
  chiudiChiamata();
  campo.value = ''; aggiornaBarra();
  if (!foto && await memeLocale(testo, aVoce)) return;
  occupato = true;
  campo.value = ''; aggiornaBarra();
  mostra(testo);
  const umorePrima = faccia.classList.contains('umore-sonno') ? 'sonno' : umoreAttuale;
  umore('pensa');
  const memePensa = memeMentrePensa(testo);
  if (memePensa) mostraMeme(memePensa, 2600, umorePrima);
  scriviStato('Penso…', true);
  // cartella info: JV annuncia prima che la sta usando
  if (!foto && /\b(cartella|file|documenti)\s+(\"|«)?info\b|\b(usando|usa|secondo|cerca|controlla|guarda|prendi|prendendo|pesca|recupera)\s+(da |dalla |in |nella |la )?info\b/i.test(testo)) {
    scriviStato('Cerco nella cartella info…', true);
    mostra('📁 Guardo nella cartella info…');
    if (aVoce) parla('Guardo nella cartella info.');
  }
  let r;
  try {
    const comando = /^(rapporto|novit[aà])$/i.test(testo) ? 'riepilogo' : testo;
    r = foto
      ? await api('/api/foto/analizza', { immagine: foto.foto, azione: foto.azione, testo: foto.testo || '', conversazione: idConversazione || '' })
      : await api('/api/comando', { testo: comando, conversazione: idConversazione || '', umore: umorePrima, irritazione });
    if (r.conversazione) { idConversazione = r.conversazione; memoria.scrivi('jarvis_r1_conv', idConversazione); }
  } catch (e) {
    r = { testo: e.message === 'Failed to fetch' ? 'Server non raggiungibile.' : e.message, esito: 'errore' };
  }
  const errore = r.esito === 'errore' || r.esito === 'errore_utente';
  if (!foto && !errore) notificheDaComando(testo + ' ' + (r.whatsapp ? 'whatsapp' : ''));
  if (r.whatsapp && eLunga(r.testo)) { // prima l'animazione grande, poi il testo a tutto schermo
    mostra(r.whatsapp === 'invia' ? 'Invio…' : 'Leggo WhatsApp…');
    setTimeout(() => mostraRisposta(testo, r.testo, errore), 2700);
  } else mostraRisposta(testo, r.testo, errore);
  if (r.sondaggio) mostraSondaggio(r.sondaggio);
  if (Array.isArray(r.azioni) && r.azioni.length) mostraAzioni(r.azioni, !!r.sondaggio);
  const fileScaricabili = [r.file, ...(r.altri_file || [])].filter((f) => f && f.url && !f.immagine);
  if (fileScaricabili.length && typeof aggiungiJV !== 'function') // sul PC ci sono gia' le schede dei file nella chat
    mostraAzioni(fileScaricabili.map((f) => ({ testo: '⬇️ ' + f.nome, url: f.url, nome: f.nome })), !!(r.sondaggio || (r.azioni && r.azioni.length)));
  if (Array.isArray(r.immagini) && r.immagini.length) setTimeout(() => mostraImmagini(r.immagini), r.whatsapp && eLunga(r.testo) ? 2900 : 60);
  if (Array.isArray(r.audio) && r.audio.length) setTimeout(() => mostraAudio(r.audio), r.whatsapp && eLunga(r.testo) ? 3000 : 120);
  umorePerEsito(r.esito, r.testo);
  if (r.whatsapp) mostraSpeciale(r.whatsapp === 'invia' ? 'wa_invia' : 'wa_leggi'); // JV diventa una nuvoletta di chat
  else if (r.meteo && r.meteo.tipo) mostraMeteo(r.meteo.tipo); // JV diventa il sole, la nuvola, la pioggia...
  else {
    // l'IA puo' scegliere lei il meme adatto all'argomento (se i meme non sono spenti)
    const meme = r.meme && MEME[r.meme] && prefServer.meme !== 'mai' ? r.meme : memePerRisposta(r, testo);
    if (meme) mostraMeme(meme, 4200, umorePrima);
  }
  // e l'emozione: offeso, contento, triste, dubbioso...
  if (r.emozione && r.esito !== 'errore_utente') {
    const mappa = { felice: 'felice', arrabbiato: 'arrabbiato', triste: 'triste', dubbio: 'dubbio', normale: umoreBase };
    if (r.emozione === 'arrabbiato') { irritazione = Math.min(5, irritazione + 1); suono('arrabbiato'); }
    umore(mappa[r.emozione] || umoreBase, 4000);
  }
  scriviStato('Pronto');
  // domanda a voce -> risposta a voce; domanda scritta -> risposta scritta
  if (aVoce || prefServer.voce_sempre) await parla(r.testo);
  occupato = false;
}

// ----------------------------- barra -----------------------------
let allegato = null;
let fotoPerDomanda = null; // foto scattata/scelta con "❓ Chiedi": va insieme al prossimo messaggio

$('#barra').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (allegato) { await caricaAllegato(); return; }
  const t = campo.value;
  campo.value = ''; aggiornaBarra();
  if (fotoPerDomanda && t.trim()) {
    const foto = fotoPerDomanda;
    fotoPerDomanda = null; campo.placeholder = 'Scrivi a JV';
    await invia('📷 ' + t.trim(), false, { azione: 'domanda', foto, testo: t.trim() });
    return;
  }
  await invia(t, false);
});

// come su Claude: appena scrivi qualcosa il tasto arancio diventa la freccia per inviare
function aggiornaBarra() {
  const pieno = campo.value.trim().length > 0 || !!allegato;
  $('#btn-invia').hidden = !pieno;
  $('#btn-voce').hidden = pieno;
}
campo.addEventListener('input', aggiornaBarra);

$('#btn-mic').addEventListener('click', async () => {
  if (fermaAscolto) { fermaAscolto(); return; }
  if (modoVoce) fermaModoVoce();
  const b = $('#btn-mic');
  b.classList.add('attivo');
  const prima = campo.value.trim();
  campo.placeholder = '🎤 Parla: scrivo quello che dici…';
  try {
    const t = await ascolta();
    if (t) {
      campo.value = (prima ? prima + ' ' : '') + t; // dettatura: il testo resta nella barra, lo correggi e premi invio
      aggiornaBarra();
      campo.focus();
      mostra('Scritto. Controlla e premi invio (↑).');
    } else {
      campo.value = prima; aggiornaBarra();
      mostra('Non ho sentito parole. Parla più vicino al microfono e riprova.');
    }
  } catch (e) {
    campo.value = prima; aggiornaBarra();
    mostra(spiegaErroreMic(e), true);
    umore('rosso', 2500);
  } finally { b.classList.remove('attivo'); occupato = false; campo.placeholder = 'Scrivi a JV'; }
});

// prova del microfono (Impostazioni o "prova microfono"): dice cosa non va
document.getElementById('btn-prova-mic')?.addEventListener('click', () => { document.getElementById('impostazioni').hidden = true; provaMicrofono(); });
async function provaMicrofono() {
  const righe = [];
  righe.push('Riconoscimento del browser: ' + (Riconoscitore ? 'presente' : 'assente (uso quello del PC)'));
  righe.push('Pagina sicura (serve per il microfono): ' + (window.isSecureContext ? 'sì' : 'NO: apri JV da http://localhost:8080 sul PC'));
  try {
    const flusso = await navigator.mediaDevices.getUserMedia({ audio: true });
    righe.push('Permesso microfono: sì (' + (flusso.getAudioTracks()[0].label || 'microfono') + ')');
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const an = ctx.createAnalyser();
    ctx.createMediaStreamSource(flusso).connect(an);
    const buf = new Float32Array(an.fftSize);
    let massimo = 0;
    mostra('🎤 Prova: parla per 3 secondi…');
    const fine = Date.now() + 3000;
    while (Date.now() < fine) {
      an.getFloatTimeDomainData(buf);
      const v = Math.sqrt(buf.reduce((s, x) => s + x * x, 0) / buf.length);
      massimo = Math.max(massimo, v);
      mostra('🎤 Prova: parla per 3 secondi… ' + '▮'.repeat(Math.min(20, Math.round(v * 200))));
      await new Promise((ok) => setTimeout(ok, 100));
    }
    flusso.getTracks().forEach((t) => t.stop()); ctx.close();
    righe.push('Volume sentito: ' + (massimo > 0.03 ? 'ok' : massimo > 0.005 ? 'basso (alza il volume del microfono in Windows)' : 'NIENTE: il microfono non riceve suono'));
  } catch (e) { righe.push('Permesso microfono: ' + spiegaErroreMic(e)); }
  try {
    const r = await api('/api/trascrivi', new Int16Array(16000).buffer, true);
    righe.push('Riconoscimento del PC (Vosk): ' + (r.errore ? 'NON disponibile – ' + r.errore : 'pronto'));
  } catch (e) { righe.push('Riconoscimento del PC (Vosk): NON disponibile – ' + e.message); }
  righe.push('Motore usato adesso: ' + (usaVosk ? 'PC (Vosk)' : 'browser'));
  mostraRisposta('prova microfono', '🎤 Prova del microfono\n' + righe.join('\n'), false);
}

// tasto blu: conversazione a voce continua (come la modalita' vocale di ChatGPT)
let modoVoce = false;
// conversazione a voce ben visibile: barra colorata, scritta sopra, tasto rosso che pulsa
function segnaModoVoce(attivo, testo = '') {
  document.getElementById('app').classList.toggle('modo-voce', attivo);
  const b = document.getElementById('banner-voce');
  if (b) { b.hidden = !attivo; b.textContent = testo || '🎙️ Conversazione a voce attiva: parla pure · tocca il tasto rosso o di\' "basta" per chiudere'; }
  campo.placeholder = attivo ? '🎙️ Ti ascolto… parla pure' : 'Scrivi a JV';
  $('#btn-voce').classList.toggle('attivo', attivo);
  $('#btn-voce').setAttribute('aria-label', attivo ? 'Chiudi la conversazione a voce' : 'Conversazione a voce');
}
function fermaModoVoce() {
  modoVoce = false;
  segnaModoVoce(false);
  if (fermaAscolto) fermaAscolto();
  zittisci();
}
$('#btn-voce').addEventListener('click', async () => {
  if (parlando && !modoVoce) { zittisci(); return; } // tasto stop
  if (modoVoce) { fermaModoVoce(); mostra('Conversazione a voce chiusa.'); return; }
  if (fermaAscolto) fermaAscolto(); // se stava dettando col microfono
  modoVoce = true;
  segnaModoVoce(true);
  mostra('Conversazione a voce: parla pure, ti rispondo a voce.');
  let vuote = 0;
  await parla('Dimmi.');
  while (modoVoce) {
    let t = '';
    segnaModoVoce(true, '🎙️ Ti ascolto… (tocca il tasto rosso o di\' "basta" per chiudere)');
    try { t = await ascolta(); } catch (e) {
      mostra(/not-allowed|Permission|NotAllowed/i.test(e.message) ? 'Microfono non permesso: consentilo nelle impostazioni del browser (icona del lucchetto).' : 'Microfono: ' + e.message, true);
      break;
    }
    if (!modoVoce) break;
    if (!t) { if (++vuote >= 4) { mostra('Non ti sento da un po\': chiudo la conversazione a voce.'); break; } continue; }
    vuote = 0;
    campo.value = ''; aggiornaBarra();
    if (/^(basta|grazie|stop|fine|chiudi|ciao ciao|a dopo)\b/i.test(t)) { mostra(t); await parla('Va bene, a dopo.'); break; }
    segnaModoVoce(true, '💭 Ci penso e ti rispondo…');
    await invia(t, true);
  }
  occupato = false;
  fermaModoVoce();
});

// tasto +: fotocamera oppure foto/video dal dispositivo
$('#btn-allega').addEventListener('click', () => { $('#menu-allega').hidden = !$('#menu-allega').hidden; });
$('#btn-galleria').addEventListener('click', () => { $('#menu-allega').hidden = true; apriGalleriaJV(); });
$('#btn-fotocamera').addEventListener('click', () => { $('#menu-allega').hidden = true; apriCamera(); });
document.addEventListener('pointerdown', (e) => {
  if (!$('#menu-allega').hidden && !e.target.closest('#menu-allega, #btn-allega')) $('#menu-allega').hidden = true;
});
$('#file').addEventListener('change', async (e) => {
  const scelto = e.target.files[0] || null;
  if (scelto && scelto.type.startsWith('image/')) { // foto dalla galleria: JV la guarda come quelle scattate
    $('#file').value = '';
    await apriFotoDaGalleria(scelto);
    return;
  }
  allegato = scelto;
  aggiornaBarra();
  if (!allegato) return;
  mostra(`Allegato: ${allegato.name}. Scrivi una descrizione (almeno 2 parole) e premi invio.`);
  campo.placeholder = 'Descrivi la foto o il video';
  campo.focus();
});
async function caricaAllegato() {
  const fd = new FormData();
  fd.append('file', allegato);
  fd.append('descrizione', campo.value.trim());
  umore('pensa'); scriviStato('Carico…', true);
  try {
    await api('/api/media', fd, true);
    mostra('Salvato. Ritrovalo con "cerca foto ' + campo.value.trim().split(/\s+/)[0] + '".');
    umore('felice', 2000);
    allegato = null; campo.value = ''; aggiornaBarra(); campo.placeholder = 'Scrivi a JV'; $('#file').value = ''; aggiornaBarra();
  } catch (err) {
    mostra(err.message, true); umore('arrabbiato', 3000);
  } finally { scriviStato('Pronto'); }
}

// =========================================================================
// MENU IN ALTO A SINISTRA: VECCHIE CONVERSAZIONI
// =========================================================================
const quando = (iso) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const oggi = new Date();
  return d.toDateString() === oggi.toDateString()
    ? d.toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' })
    : d.toLocaleDateString('it-IT', { day: 'numeric', month: 'short' });
};

async function apriMenu() {
  $('#menu').hidden = false;
  const lista = $('#lista-conv');
  lista.replaceChildren(el('p', { class: 'vuoto' }, 'Carico…'));
  try {
    const conv = await api('/api/conversazioni');
    if (!conv.length) { lista.replaceChildren(el('p', { class: 'vuoto' }, 'Nessuna conversazione salvata.')); return; }
    tutteConv = conv;
    lista.replaceChildren(...conv.map((c) => el('button', {
      class: 'voce-conv' + (c.id === idConversazione ? ' attuale' : ''), onclick: () => apriConversazione(c.id),
    }, el('b', {}, c.titolo), el('small', {}, `${quando(c.aggiornata)} · ${Math.ceil(c.messaggi / 2)} domande`))));
  } catch (e) { lista.replaceChildren(el('p', { class: 'vuoto' }, e.message)); }
}

let convAperta = null;
async function apriConversazione(id) {
  try {
    const c = await api('/api/conversazioni/' + encodeURIComponent(id));
    convAperta = c.id;
    $('#titolo-storico').textContent = c.titolo;
    $('#messaggi').replaceChildren(...c.messaggi.map((m) => el('div', {
      class: `msg ${m.ruolo}` + (m.esito === 'errore' || m.esito === 'errore_utente' ? ' errore' : ''),
    }, m.testo, el('small', {}, quando(m.ora)))));
    $('#storico').hidden = false;
    $('#menu').hidden = true;
    const box = $('#messaggi'); box.scrollTop = box.scrollHeight;
  } catch (e) { mostra(e.message, true); }
}

$('#btn-menu').addEventListener('click', apriMenu);
$('#btn-chiudi-menu').addEventListener('click', () => { $('#menu').hidden = true; });
$('#btn-nuova').addEventListener('click', () => {
  idConversazione = null; memoria.scrivi('jarvis_r1_conv', null);
  $('#menu').hidden = true; mostra('Nuova conversazione.'); umore('felice', 1500);
  chiudiChiamata(); mostraSuggerimenti(true);
});
$('#btn-indietro').addEventListener('click', () => { $('#storico').hidden = true; apriMenu(); });
$('#btn-continua').addEventListener('click', () => {
  idConversazione = convAperta; memoria.scrivi('jarvis_r1_conv', convAperta);
  $('#storico').hidden = true;
  const ultimo = [...$('#messaggi').querySelectorAll('.msg.jarvis')].pop();
  mostra(ultimo ? ultimo.firstChild.textContent : 'Continua pure.');
});
$('#btn-elimina').addEventListener('click', async () => {
  if (!window.confirm('Eliminare questa conversazione?')) return;
  await api(`/api/conversazioni/${encodeURIComponent(convAperta)}/elimina`, {});
  if (idConversazione === convAperta) { idConversazione = null; memoria.scrivi('jarvis_r1_conv', null); }
  $('#storico').hidden = true; apriMenu();
});
didascalia.addEventListener('click', () => { if (idConversazione) apriConversazione(idConversazione); });

// =========================================================================
// FOTOCAMERA (quella del Rabbit R1, o del telefono/PC)
// =========================================================================
let flussoCamera = null;
let verso = 'environment';
let fotoScattata = null; // dataURL JPEG
const cameraAperta = () => !$('#camera').hidden;

async function apriCamera() {
  daGalleria = false;
  $('#camera-azioni [data-azione=rifai]').textContent = 'Rifai';
  $('#camera').hidden = false;
  $('#camera-foto').hidden = true; $('#camera-video').hidden = false;
  $('#camera-scatto').hidden = false; $('#camera-azioni').hidden = true;
  $('#camera-stato').textContent = 'Fotocamera';
  try {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) throw new Error('non disponibile');
    flussoCamera = await navigator.mediaDevices.getUserMedia({ video: { facingMode: verso }, audio: false });
    $('#camera-video').srcObject = flussoCamera;
  } catch (e) {
    // niente accesso diretto: si usa la fotocamera del sistema tramite il selettore di file
    chiudiCamera();
    const f = $('#file');
    f.setAttribute('capture', 'environment'); f.accept = 'image/*';
    f.click();
    setTimeout(() => { f.removeAttribute('capture'); f.accept = 'image/*,video/*'; }, 1000);
  }
}
// foto scelta dalla galleria: ridimensionata (max 1280 px) e mostrata con le stesse azioni della fotocamera
let daGalleria = false;
async function apriFotoDaGalleria(file) {
  const caricaImg = (src) => new Promise((ok, ko) => { const i = new Image(); i.onload = () => ok(i); i.onerror = ko; i.src = src; });
  const url = URL.createObjectURL(file);
  let img = null;
  try { img = await caricaImg(url); } catch { /* il browser non conosce il formato (es. HEIC): lo converte il PC */ }
  finally { URL.revokeObjectURL(url); }
  if (!img) {
    mostra('Converto la foto…');
    try {
      const r = await api('/api/foto/converti', file, true);
      img = await caricaImg(r.immagine);
    } catch (e) { mostra('Non riesco ad aprire questa foto: ' + e.message, true); return; }
  }
  try {
    const tela = $('#camera-tela');
    const scala = Math.min(1, 1280 / Math.max(img.naturalWidth, img.naturalHeight));
    tela.width = Math.round(img.naturalWidth * scala); tela.height = Math.round(img.naturalHeight * scala);
    tela.getContext('2d').drawImage(img, 0, 0, tela.width, tela.height);
    fotoScattata = tela.toDataURL('image/jpeg', 0.85);
  } catch (e) { mostra('Non riesco ad aprire questa foto: ' + e.message, true); return; }
  daGalleria = true;
  $('#camera').hidden = false;
  $('#camera-video').hidden = true;
  $('#camera-foto').src = fotoScattata; $('#camera-foto').hidden = false;
  $('#camera-scatto').hidden = true; $('#camera-azioni').hidden = false;
  $('#camera-stato').textContent = 'Foto dalla galleria: cosa ne faccio?';
  $('#camera-azioni [data-azione=rifai]').textContent = 'Un\'altra';
}

function fermaFlusso() { if (flussoCamera) { flussoCamera.getTracks().forEach((t) => t.stop()); flussoCamera = null; } }
function chiudiCamera() {
  fermaFlusso(); $('#camera').hidden = true; fotoScattata = null;
  if (typeof archivio !== 'undefined' && archivio.perFoto) { archivio.perFoto = false; $('#archivio-vista').hidden = false; }
}
function scatta() {
  const v = $('#camera-video');
  if (!v.videoWidth) return;
  const tela = $('#camera-tela');
  const lato = Math.min(1280, v.videoWidth);
  tela.width = lato; tela.height = Math.round(v.videoHeight * lato / v.videoWidth);
  tela.getContext('2d').drawImage(v, 0, 0, tela.width, tela.height);
  fotoScattata = tela.toDataURL('image/jpeg', 0.85);
  api('/api/foto_jv', { immagine: fotoScattata }).catch(() => {}); // resta nella galleria di JV
  if (typeof archivio !== 'undefined' && archivio.perFoto) { // foto per Materiale scolastico / Info
    archivio.perFoto = false;
    const fd = new FormData(); fd.append('immagine', fotoScattata);
    chiudiCamera();
    $('#archivio-vista').hidden = false;
    caricaInArchivio(fd);
    return;
  }
  nota(1800, 1200, 0, 0.05, 'square', 0.05); // "clic"
  $('#camera-foto').src = fotoScattata; $('#camera-foto').hidden = false; $('#camera-video').hidden = true;
  $('#camera-scatto').hidden = true; $('#camera-azioni').hidden = false;
  $('#camera-stato').textContent = 'Cosa ne faccio?';
  fermaFlusso();
}
$('#btn-scatta').addEventListener('click', scatta);
$('#btn-chiudi-camera').addEventListener('click', chiudiCamera);
$('#btn-gira-camera').addEventListener('click', () => { verso = verso === 'environment' ? 'user' : 'environment'; fermaFlusso(); apriCamera(); });
$('#camera-azioni').addEventListener('click', async (e) => {
  const azione = e.target.dataset && e.target.dataset.azione;
  if (!azione || !fotoScattata) return;
  if (azione === 'rifai') { if (daGalleria) { chiudiCamera(); $('#file').click(); } else apriCamera(); return; }
  const foto = fotoScattata;
  chiudiCamera();
  if (azione === 'chiedi') { // la foto resta pronta: scrivi cosa vuoi (es. "rispondi alla domanda 2 usando il libro di meccanica")
    fotoPerDomanda = foto;
    campo.placeholder = '📷 Cosa faccio con la foto?';
    mostra('Foto pronta. Scrivi cosa vuoi, es. «rispondi alla domanda 2 usando il libro di meccanica».');
    campo.focus();
    return;
  }
  if (azione === 'salva') {
    const blob = await (await fetch(foto)).blob();
    allegato = new File([blob], `foto_${Date.now()}.jpg`, { type: 'image/jpeg' });
    aggiornaBarra();
    mostra('Foto pronta. Scrivi una descrizione (almeno 2 parole) e premi la freccia.');
    campo.placeholder = 'Descrivi la foto'; campo.focus();
    return;
  }
  await invia({ scritta: '📷 Leggi la scritta', esercizio: '📷 Risolvi l\'esercizio', descrivi: '📷 Cos\'è?' }[azione], false, { azione, foto });
});

// =========================================================================
// TASTI DEL RABBIT R1: tasto laterale e rotella
// =========================================================================
let ultimoClicLaterale = 0;
window.addEventListener('sideClick', () => {
  const adesso = Date.now();
  if (adesso - ultimoClicLaterale < 400) return; // il doppio clic manda due eventi vicini
  ultimoClicLaterale = adesso;
  if (cameraAperta()) { if (!$('#camera-scatto').hidden) scatta(); return; } // fotocamera: il tasto scatta
  sveglia();
  $('#btn-voce').click(); // clic: apre/chiude la conversazione a voce
});
window.addEventListener('longPressStart', () => { sveglia(); if (!fermaAscolto) $('#btn-mic').click(); }); // tieni premuto: parla
window.addEventListener('longPressEnd', () => { if (fermaAscolto) fermaAscolto(); });
function scorri(verso) {
  sveglia();
  const aperto = !$('#wa-vista').hidden ? (!$('#wa-messaggi').hidden ? $('#wa-messaggi') : $('#wa-lista'))
    : !$('#storico').hidden ? $('#messaggi') : !$('#menu').hidden ? $('#lista-conv')
    : app.classList.contains('chiamata') ? $('#lungo') : null;
  if (aperto) aperto.scrollBy({ top: verso * 60, behavior: 'smooth' });
  else didascalia.scrollBy({ top: verso * 24, behavior: 'smooth' });
}
window.addEventListener('scrollUp', () => scorri(-1));
window.addEventListener('scrollDown', () => scorri(1));

// =========================================================================
// AVVIO
// =========================================================================
async function controllaServer() {
  const p = $('#punto-rete');
  try {
    const pr = await api('/api/profilo');
    p.className = 'punto ok';
    if (pr.voce_server === false) voceServer = false;
    iaServer = !!pr.ia;
    return pr;
  } catch { p.className = 'punto ko'; return null; }
}

async function avvioJV() {
  applicaLocali();
  try { prefServer = await api('/api/preferenze'); } catch { /* server non raggiungibile: valori base */ }
  if (!idConversazione) mostraSuggerimenti(true);
  umoreBase = memoria.leggi('jarvis_r1_occhi') || 'normale';
  occhiScelti = umoreBase !== 'normale';
  if (!UMORI.includes(umoreBase)) umoreBase = 'normale';
  umore(umoreBase);
  const pr = await controllaServer();
  const ora = new Date().getHours();
  const saluto = ora < 13 ? 'Buongiorno' : ora < 18 ? 'Buon pomeriggio' : 'Buonasera';
  mostra(pr ? `${saluto}, ${pr.nome || 'Riccardo'}.` : 'Server non raggiungibile.', !pr);
  if (!pr) umore('rosso', 3000);
  setInterval(controllaServer, 30000);
  controllaNotifiche();
  setInterval(controllaNotifiche, 30000);
  controllaAnnunci();
  setInterval(controllaAnnunci, 20000);
}

// foto ricevute su WhatsApp: JV le mostra sotto il testo (modalita' videochiamata, testo a tutto schermo)
function mostraImmagini(lista) {
  if (!app.classList.contains('chiamata')) apriChiamata('', didascalia.textContent || '', false);
  const t = $('#lungo-testo');
  lista.forEach((f) => {
    const box = document.createElement('figure');
    box.className = 'foto-wa';
    const img = document.createElement('img');
    img.src = f.url; img.alt = f.nome; img.loading = 'lazy';
    if (/^Sticker/.test(f.nome)) { img.style.maxWidth = '110px'; img.style.border = '0'; }
    img.addEventListener('click', () => window.open(f.url, '_blank'));
    const cap = document.createElement('figcaption');
    cap.textContent = f.nome + (f.didascalia ? ': ' + f.didascalia : '');
    box.append(img, cap);
    t.append(box);
  });
}

// pulsanti sotto la risposta (es. "💬 Leggi tutta la chat SIMONI")
function mostraAzioni(lista, aggiungi) {
  const c = contenitoreSondaggio();
  if (!aggiungi) c.innerHTML = '';
  c.hidden = false;
  lista.forEach((a) => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'azione'; b.textContent = a.testo;
    b.addEventListener('click', () => {
      c.hidden = true;
      if (a.apri_chat) { $('#menu').hidden = true; $('#wa-vista').hidden = false; apriChatWa(a.apri_chat); }
      if (a.proposta) apriProposta(a.proposta);
      if (a.riavvia) riavviaServer();
      if (a.ricarica) location.reload();
      if (a.url) { // scarica il file (sul Rabbit si apre nel visualizzatore)
        const l = document.createElement('a'); l.href = a.url; l.download = a.nome || ''; l.target = '_blank';
        document.body.append(l); l.click(); l.remove();
      }
    });
    c.append(b);
  });
  if (!aggiungi) {
    const chiudi = document.createElement('button');
    chiudi.textContent = '✕'; chiudi.title = 'Chiudi'; chiudi.addEventListener('click', () => { c.hidden = true; });
    c.append(chiudi);
  }
}

// vocali di WhatsApp: lettore audio sotto il testo
function lettoreAudio(f) {
  const box = document.createElement('div'); box.className = 'audio-wa';
  const t = document.createElement('div'); t.textContent = f.nome || '🎤 Vocale';
  const a = document.createElement('audio'); a.controls = true; a.preload = 'none'; a.src = f.url;
  a.addEventListener('play', () => { if (typeof zittisci === 'function') zittisci(); }); // JV smette di parlare
  box.append(t, a);
  return box;
}
function mostraAudio(lista) {
  if (!app.classList.contains('chiamata')) apriChiamata('', didascalia.textContent || '', false);
  const t = $('#lungo-testo');
  lista.forEach((f) => t.append(lettoreAudio(f)));
}

// sondaggi WhatsApp: le risposte come pulsanti; tocchi e JV vota su WhatsApp
function contenitoreSondaggio() {
  let c = document.getElementById('scelte-sondaggio');
  if (!c) {
    c = document.createElement('div');
    c.id = 'scelte-sondaggio';
    const prima = document.getElementById('banner-voce') || document.getElementById('barra');
    prima.parentNode.insertBefore(c, prima);
  }
  return c;
}
function mostraSondaggio(s) {
  if (!s || !Array.isArray(s.opzioni) || !s.opzioni.length) return;
  const c = contenitoreSondaggio();
  c.innerHTML = '';
  c.hidden = false;
  const scelte = new Set();
  const conferma = document.createElement('button');
  conferma.className = 'conferma'; conferma.textContent = '✓ Vota'; conferma.hidden = true;
  const vota = async (opzioni) => {
    c.querySelectorAll('button').forEach((b) => { b.disabled = true; });
    let r;
    try {
      if (s.diretto) { await api('/api/wa/vota', { messaggio: s.id, opzioni }); r = { testo: `🗳️ Votato «${opzioni.join(', ')}» su WhatsApp.`, esito: 'ok', whatsapp: 'invia' }; }
      else r = await api('/api/sondaggi/vota', { id: s.id, opzioni });
    } catch (e) { r = { testo: e.message, esito: 'errore' }; }
    c.hidden = true;
    mostraRisposta('', r.testo, r.esito === 'errore');
    if (r.esito !== 'errore') { umore('felice', 1500); if (r.whatsapp && typeof mostraSpeciale === 'function') mostraSpeciale('wa_invia'); }
  };
  s.opzioni.forEach((o, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = `${i + 1}. ${o}`;
    b.addEventListener('click', () => {
      if (!s.multipla) { vota([o]); return; }
      if (scelte.has(o)) scelte.delete(o); else scelte.add(o);
      b.classList.toggle('scelta', scelte.has(o));
      conferma.hidden = !scelte.size;
    });
    c.append(b);
  });
  conferma.addEventListener('click', () => vota([...scelte]));
  const chiudi = document.createElement('button');
  chiudi.textContent = '✕'; chiudi.title = 'Dopo'; chiudi.addEventListener('click', () => { c.hidden = true; });
  c.append(conferma, chiudi);
}

// avvisi che JV ti da' da solo (compiti fatti, cose messe in calendario...)
let ultimoAnnuncioJV = null;
async function controllaAnnunci() {
  let r;
  try { r = await api('/api/annunci?dopo=' + (ultimoAnnuncioJV ?? 0)); } catch { return; }
  const primaVolta = ultimoAnnuncioJV === null;
  ultimoAnnuncioJV = r.ultimo;
  if (primaVolta) { // quelli vecchi non li ripete, tranne proposte di Claude e sondaggi delle ultime 6 ore (vanno decisi)
    const recenti = r.annunci.filter((a) => a.jv && (a.proposta || a.sondaggio || a.riavvio) && Date.now() / 1000 - (a.ora || 0) < 6 * 3600);
    if (recenti.length) mostraAnnuncio(recenti[recenti.length - 1]);
    return;
  }
  for (const a of r.annunci) if (a.jv) mostraAnnuncio(a);
}
function mostraAnnuncio(a) {
  if (occupato) { setTimeout(() => mostraAnnuncio(a), 4000); return; }
  if (faccia.classList.contains('umore-sonno')) { umore(umoreBase); scriviStato('Pronto'); } // si sveglia per dirtelo
  ultimaAttivita = Date.now();
  mostraRisposta('', a.testo + (a.file ? `\n(File: ${a.file.nome} – te l'ho mandato anche su WhatsApp)` : ''), false);
  if (a.sondaggio) mostraSondaggio(a.sondaggio);
  if (a.proposta) mostraAzioni([{ testo: '🤖 Vedi la proposta di Claude', proposta: a.proposta.id }]);
  if (a.riavvio) chiediRiavvio();
  if (a.ricarica) mostraAzioni([{ testo: '🔄 Ricarica adesso', ricarica: true }]);
  if (a.file && a.file.url && !a.file.immagine) mostraAzioni([{ testo: '⬇️ ' + a.file.nome, url: a.file.url, nome: a.file.nome }], !!a.proposta);
  try { nota(988, 988, 0, 0.1, 'sine', 0.05); nota(1319, 1319, 0.1, 0.16, 'sine', 0.05); } catch { /* audio */ }
}

// =========================================================================
// NOTIFICHE: "!" in alto a destra di JV, colorato per app (a strisce se sono piu' app)
// =========================================================================
const COLORI_NOTIFICA = { gmail: '#f4f6f8', classeviva: '#ff3b30', whatsapp: '#25d366', teams: '#3b82f6' };
const NOMI_NOTIFICA = { whatsapp: 'WhatsApp', gmail: 'Gmail', classeviva: 'ClasseViva', teams: 'Teams' };
const RX_FONTE_NOTIFICA = {
  whatsapp: /whatsapp|messaggi|chat|segreteria/i, gmail: /\b(posta|mail|email|e-mail|gmail)\b/i,
  classeviva: /classeviva|registro|agenda|compiti|verific|interrogaz/i, teams: /\bteams\b|\bprof/i,
};
let notificheAttuali = { conteggi: {}, dettagli: {} };
async function controllaNotifiche() {
  try { notificheAttuali = await api('/api/notifiche'); } catch { return; }
  disegnaNotifica(notificheAttuali.conteggi || {});
}
function disegnaNotifica(c) {
  const el = $('#notifica');
  if (!el) return;
  const attive = Object.keys(COLORI_NOTIFICA).filter((k) => c[k] > 0);
  if (!attive.length) { el.hidden = true; el.dataset.fonti = ''; return; }
  const chiave = attive.map((k) => k + c[k]).join(',');
  const passo = 100 / attive.length;
  const strisce = attive.map((k, i) => `${COLORI_NOTIFICA[k]} ${(i * passo).toFixed(1)}% ${((i + 1) * passo).toFixed(1)}%`).join(', ');
  const span = el.querySelector('span');
  span.style.backgroundImage = `linear-gradient(180deg, ${strisce})`;
  el.style.setProperty('--colore-notifica', COLORI_NOTIFICA[attive[0]]);
  el.title = attive.map((k) => `${NOMI_NOTIFICA[k]}: ${c[k]}`).join(' · ');
  el.setAttribute('aria-label', 'Notifiche: ' + el.title);
  if (el.dataset.fonti !== chiave) { // qualcosa di nuovo: salta e fa "ding"
    const prima = el.dataset.fonti;
    el.dataset.fonti = chiave;
    el.hidden = false;
    el.classList.remove('nuova'); void el.offsetWidth; el.classList.add('nuova');
    if (prima !== undefined) { try { nota(1318, 1318, 0, 0.12, 'sine', 0.05); nota(1760, 1760, 0.12, 0.18, 'sine', 0.05); } catch { /* audio */ } }
  }
}
async function segnaNotificheViste(fonti) {
  const c = notificheAttuali.conteggi || {};
  fonti = (fonti || Object.keys(COLORI_NOTIFICA)).filter((f) => c[f] > 0);
  if (!fonti.length) return;
  fonti.forEach((f) => { c[f] = 0; });
  disegnaNotifica(c);
  try { await api('/api/notifiche/visto', { fonti }); } catch { /* riprovera' al prossimo controllo */ }
}
function notificheDaComando(comando) {
  const fonti = Object.keys(RX_FONTE_NOTIFICA).filter((f) => RX_FONTE_NOTIFICA[f].test(comando));
  if (fonti.length) segnaNotificheViste(fonti);
}
$('#notifica').addEventListener('click', (e) => {
  e.stopPropagation();
  const c = notificheAttuali.conteggi || {};
  const d = notificheAttuali.dettagli || {};
  const righe = Object.keys(COLORI_NOTIFICA).filter((k) => c[k] > 0)
    .map((k) => `${NOMI_NOTIFICA[k]}: ${c[k]} nuov${c[k] === 1 ? 'o' : 'i'}` + (d[k] && d[k].length ? ` (${d[k].slice(0, 3).join(', ')})` : ''));
  if (!righe.length) return;
  mostra(righe.join(' · '));
  segnaNotificheViste();
});


// =========================================================================
// IMPOSTAZIONI (tema, colori, testo, risposte, carattere, memoria)
// =========================================================================
let prefServer = { lunghezza: 'normale', stile: 'normale', insulti: 'normali', meme: 'a volte', istruzioni: '', voce_sempre: false };
const PREF_BASE = { tema: 'scuro', accento: 'arancio', testo: 'normale', animazioni: 'complete', occhi: 'normale' };
let prefLocali = (() => { try { return { ...PREF_BASE, ...JSON.parse(localStorage.getItem('jv_pref') || '{}') }; } catch { return { ...PREF_BASE }; } })();

function applicaLocali() {
  const r = document.documentElement;
  r.dataset.tema = prefLocali.tema;
  r.dataset.accento = prefLocali.accento;
  r.style.setProperty('--scala', { piccolo: 0.9, normale: 1, grande: 1.18 }[prefLocali.testo] || 1);
  r.classList.toggle('ridotte', prefLocali.animazioni === 'ridotte');
  document.querySelector('meta[name=theme-color]').content = getComputedStyle(r).getPropertyValue('--sfondo').trim() || '#262624';
}
function salvaLocali() { try { localStorage.setItem('jv_pref', JSON.stringify(prefLocali)); } catch { /* */ } }

function segnaScelte() {
  document.querySelectorAll('#impostazioni .scelte').forEach((g) => {
    const v = g.dataset.locale ? prefLocali[g.dataset.locale] : String(prefServer[g.dataset.server]);
    g.querySelectorAll('button').forEach((b) => b.classList.toggle('si', b.dataset.v === v));
  });
  $('#istruzioni').value = prefServer.istruzioni || '';
}

async function caricaFatti() {
  const box = $('#lista-fatti');
  try {
    const m = await api('/api/memoria');
    const fatti = m.fatti || [];
    box.replaceChildren(...(fatti.length ? fatti.map((f) => el('div', { class: 'fatto' }, el('span', {}, f.testo),
      el('button', { 'aria-label': 'Dimentica', onclick: async () => { await api('/api/memoria/elimina', { tipo: 'fatto', id: f.id }); caricaFatti(); } }, '✕')))
      : [el('p', { class: 'vuoto' }, 'Niente, per ora. Insegnami qualcosa qui sotto o dimmi "ricorda che...".')]));
  } catch (e) { box.replaceChildren(el('p', { class: 'vuoto' }, e.message)); }
}

$('#btn-impostazioni').addEventListener('click', async () => {
  $('#menu').hidden = true; $('#impostazioni').hidden = false;
  try { prefServer = await api('/api/preferenze'); } catch { /* restano quelle note */ }
  segnaScelte(); caricaFatti();
  $('#info-imp').textContent = 'Aspetto: vale solo su questo dispositivo. Risposte, carattere e memoria: valgono ovunque (PC, telefono, R1).';
});
$('#btn-chiudi-imp').addEventListener('click', () => { $('#impostazioni').hidden = true; });
$('#impostazioni').addEventListener('click', async (e) => {
  const b = e.target.closest('.scelte button');
  if (!b) return;
  const g = b.parentElement;
  if (g.dataset.locale) {
    prefLocali[g.dataset.locale] = b.dataset.v; salvaLocali(); applicaLocali();
    if (g.dataset.locale === 'occhi') { umoreBase = b.dataset.v; occhiScelti = umoreBase !== 'normale'; memoria.scrivi('jarvis_r1_occhi', umoreBase); umore(umoreBase); }
  } else {
    const v = b.dataset.v === 'true' ? true : b.dataset.v === 'false' ? false : b.dataset.v;
    try { prefServer = await api('/api/preferenze', { [g.dataset.server]: v }); } catch (err) { mostra(err.message, true); }
  }
  segnaScelte(); suono('clic');
});
$('#btn-salva-istruzioni').addEventListener('click', async () => {
  try { prefServer = await api('/api/preferenze', { istruzioni: $('#istruzioni').value }); $('#btn-salva-istruzioni').textContent = 'Salvate ✓'; }
  catch (err) { $('#btn-salva-istruzioni').textContent = err.message; }
  setTimeout(() => { $('#btn-salva-istruzioni').textContent = 'Salva istruzioni'; }, 1800);
});
async function aggiungiFatto() {
  const t = $('#nuovo-fatto').value.trim();
  if (!t) return;
  try { await api('/api/memoria/fatto', { testo: t }); $('#nuovo-fatto').value = ''; caricaFatti(); } catch (err) { $('#info-imp').textContent = err.message; }
}
$('#btn-nuovo-fatto').addEventListener('click', aggiungiFatto);
$('#nuovo-fatto').addEventListener('keydown', (e) => { if (e.key === 'Enter') aggiungiFatto(); });

// =========================================================================
// IN STILE CLAUDE: copia / riprova / modifica, suggerimenti, ricerca conversazioni
// =========================================================================
$('#btn-copia').addEventListener('click', async () => {
  const t = $('#lungo-testo').textContent;
  try { await navigator.clipboard.writeText(t); }
  catch { const r = document.createRange(); r.selectNodeContents($('#lungo-testo')); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); document.execCommand('copy'); }
  $('#btn-copia').textContent = 'Copiato ✓'; setTimeout(() => { $('#btn-copia').textContent = 'Copia'; }, 1500);
});
$('#btn-riprova').addEventListener('click', () => { if (ultimaDomanda) invia(ultimaDomanda, false); });
function modificaDomanda() {
  if (!ultimaDomanda) return;
  chiudiChiamata(); campo.value = ultimaDomanda; aggiornaBarra(); campo.focus();
}
$('#btn-modifica').addEventListener('click', modificaDomanda);
$('#lungo-domanda').addEventListener('click', modificaDomanda);

function mostraSuggerimenti(si) { $('#suggerimenti').hidden = !si; }
$('#suggerimenti').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) invia(b.textContent, prefServer.voce_sempre); });

let tutteConv = [];
$('#cerca-conv').addEventListener('input', () => {
  const q = $('#cerca-conv').value.trim().toLowerCase();
  $('#lista-conv').querySelectorAll('.voce-conv').forEach((b, i) => {
    b.hidden = q && !(tutteConv[i] && tutteConv[i].titolo.toLowerCase().includes(q));
  });
});
SUONI.clic = () => nota(1200, 900, 0, 0.04, 'square', 0.03);

avvioJV();

$('#btn-menu-giochi').addEventListener('click', () => { $('#menu').hidden = true; apriGiochi(); });


// =========================================================================
// WHATSAPP DENTRO JV: elenco chat, messaggi da scorrere ("Sofia: Ciao"), foto, sondaggi da votare, risposta
// =========================================================================
const waStato = { chat: null, n: 30, chats: [] };
const esc = (t) => String(t ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
async function apriWhatsapp(nomeChat) {
  $('#menu').hidden = true;
  $('#wa-vista').hidden = false;
  $('#wa-titolo').textContent = 'WhatsApp';
  $('#wa-messaggi').hidden = true; $('#wa-scrivi').hidden = true; $('#wa-lista').hidden = false;
  $('#wa-lista').innerHTML = '<p class="vuoto">Carico le chat…</p>';
  try { waStato.chats = await api('/api/wa/chat?n=80'); } catch (e) { $('#wa-lista').innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  if (nomeChat) {
    const n = nomeChat.toLowerCase();
    const c = waStato.chats.find((x) => x.nome.toLowerCase() === n) || waStato.chats.find((x) => x.nome.toLowerCase().includes(n));
    if (c) { apriChatWa(c); return; }
  }
  $('#wa-lista').innerHTML = '';
  for (const c of waStato.chats) {
    const b = document.createElement('button');
    b.className = 'wa-chat'; b.type = 'button';
    b.innerHTML = `<b>${esc(c.nome)}${c.non_letti ? `<span>${c.non_letti}</span>` : ''}</b><small>${esc(c.ultimo || '')}</small>`;
    b.addEventListener('click', () => apriChatWa(c));
    $('#wa-lista').append(b);
  }
  if (!waStato.chats.length) $('#wa-lista').innerHTML = '<p class="vuoto">Nessuna chat.</p>';
}
async function apriChatWa(c, n = 30, tieniPosizione = false) {
  // come su WhatsApp: si parte dall'ultimo messaggio gia' visto, i non letti sono sotto da scorrere
  const nonLetti = tieniPosizione ? 0 : Math.max(0, Number(c.non_letti) || 0);
  if (nonLetti) n = Math.min(300, Math.max(n, nonLetti + 15));
  waStato.chat = c; waStato.n = n;
  $('#wa-titolo').textContent = c.nome;
  $('#wa-lista').hidden = true; $('#wa-messaggi').hidden = false; $('#wa-scrivi').hidden = false;
  const box = $('#wa-messaggi');
  const daFondo = box.scrollHeight - box.scrollTop;
  if (!tieniPosizione) box.innerHTML = '<p class="vuoto">Carico i messaggi…</p>';
  let lista;
  try { lista = await api(`/api/wa/messaggi?chat=${encodeURIComponent(c.id)}&n=${n}&foto=1`); } catch (e) { box.innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  box.innerHTML = '';
  if (lista.length >= n) {
    const piu = document.createElement('button');
    piu.className = 'wa-precedenti'; piu.type = 'button'; piu.textContent = '↑ Carica messaggi precedenti';
    piu.addEventListener('click', () => apriChatWa(c, n + 40, true));
    box.append(piu);
  }
  let giorno = '';
  let separatore = null;
  const primoNonLetto = nonLetti ? lista.length - nonLetti : -1;
  for (const [indice, m] of lista.entries()) {
    if (indice === primoNonLetto && primoNonLetto >= 0) { // la riga "N messaggi non letti", come su WhatsApp
      separatore = document.createElement('div'); separatore.className = 'wa-non-letti';
      separatore.textContent = `${nonLetti} ${nonLetti === 1 ? 'messaggio non letto' : 'messaggi non letti'}`;
      box.append(separatore);
    }
    const d = new Date(m.ora);
    const g = d.toLocaleDateString('it-IT', { weekday: 'long', day: 'numeric', month: 'long' });
    if (g !== giorno) { giorno = g; const s = document.createElement('div'); s.className = 'wa-giorno'; s.textContent = g; box.append(s); }
    const autore = m.da_me ? 'Tu' : (c.gruppo ? (m.autore || '?') : c.nome);
    const div = document.createElement('div');
    div.className = 'wa-msg' + (m.da_me ? ' mio' : '');
    const testo = String(m.testo || '').replace(/^\[(Foto|Sondaggio|Vocale|Audio)\]\s*/, '');
    div.innerHTML = `<b>${esc(autore)}:</b> ${esc(m.sondaggio ? '' : testo)}`;
    if (m.foto) {
      const img = document.createElement('img'); img.src = '/api/wa_foto/' + m.foto; img.alt = 'Foto'; img.loading = 'lazy';
      if (m.tipo === 'sticker') img.style.maxWidth = '110px';
      img.addEventListener('click', () => window.open(img.src, '_blank'));
      div.append(img);
    } else if (m.tipo === 'image' || m.tipo === 'sticker') {
      const f = document.createElement('button'); f.className = 'wa-carica-foto'; f.type = 'button'; f.textContent = '📷 Foto: tocca per vederla';
      f.addEventListener('click', async () => {
        f.textContent = 'Scarico…';
        try {
          const r = await api('/api/wa/foto?msg=' + encodeURIComponent(m.id));
          if (r.file) { const img = document.createElement('img'); img.src = '/api/wa_foto/' + r.file; f.replaceWith(img); } else f.textContent = 'Foto non disponibile';
        } catch (e) { f.textContent = 'Foto non disponibile'; }
      });
      div.append(f);
    }
    if (m.tipo === 'ptt' || m.tipo === 'audio') { // vocale: ▶ e lo ascolti
      if (m.vocale) div.append(lettoreAudio({ nome: '', url: '/vocali/' + m.vocale }));
      else {
        const v = document.createElement('button'); v.className = 'wa-carica-foto'; v.type = 'button'; v.textContent = '🎤 Vocale: tocca per ascoltarlo';
        v.addEventListener('click', async () => {
          v.textContent = 'Scarico…';
          try {
            const r = await api('/api/wa/vocale?msg=' + encodeURIComponent(m.id));
            if (r.file) { const l = lettoreAudio({ nome: '', url: '/vocali/' + r.file }); v.replaceWith(l); l.querySelector('audio').play().catch(() => {}); }
            else v.textContent = 'Vocale non disponibile';
          } catch (e) { v.textContent = 'Vocale non disponibile'; }
        });
        div.append(v);
      }
    }
    if (m.sondaggio) { // sondaggio: lo tocchi e scegli la risposta
      const s = m.sondaggio;
      const b = document.createElement('button'); b.className = 'wa-sondaggio'; b.type = 'button';
      b.textContent = `🗳️ Sondaggio: ${s.domanda} (tocca per votare)`;
      const opz = document.createElement('div'); opz.hidden = true;
      (s.opzioni || []).forEach((o) => {
        const ob = document.createElement('button'); ob.className = 'wa-opzione'; ob.type = 'button'; ob.textContent = o;
        ob.addEventListener('click', async () => {
          opz.querySelectorAll('button').forEach((x) => { x.disabled = true; });
          try {
            await api('/api/wa/vota', { messaggio: m.id, opzioni: [o] });
            ob.classList.add('votata'); b.textContent = `🗳️ ${s.domanda}: hai votato «${o}»`;
            mostra(`Votato «${o}» su WhatsApp.`);
          } catch (e) { mostra('Voto non riuscito: ' + e.message, true); opz.querySelectorAll('button').forEach((x) => { x.disabled = false; }); }
        });
        opz.append(ob);
      });
      b.addEventListener('click', () => { opz.hidden = !opz.hidden; });
      div.append(b, opz);
    }
    const t = document.createElement('time'); t.textContent = d.toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });
    div.append(t);
    box.append(div);
  }
  if (!lista.length) box.innerHTML = '<p class="vuoto">Nessun messaggio.</p>';
  if (tieniPosizione) box.scrollTop = box.scrollHeight - daFondo;
  else if (separatore) box.scrollTop = Math.max(0, separatore.offsetTop - box.offsetTop - 40); // un messaggio gia' visto sopra
  else box.scrollTop = box.scrollHeight;
  if (nonLetti) { // aprendo la chat i messaggi diventano letti, come su WhatsApp
    c.non_letti = 0;
    api('/api/wa/letta', { chat: c.id }).catch(() => {});
  }
}
$('#btn-wa-indietro').addEventListener('click', () => {
  if (!$('#wa-messaggi').hidden) apriWhatsapp(); else $('#wa-vista').hidden = true;
});
$('#btn-wa-aggiorna').addEventListener('click', () => { if (waStato.chat && !$('#wa-messaggi').hidden) apriChatWa(waStato.chat, waStato.n); else apriWhatsapp(); });
$('#btn-menu-wa').addEventListener('click', () => apriWhatsapp());
$('#wa-scrivi').addEventListener('submit', async (e) => {
  e.preventDefault();
  const t = $('#wa-testo').value.trim();
  if (!t || !waStato.chat) return;
  $('#wa-testo').value = '';
  try { await api('/api/wa/invia', { chat: waStato.chat.id, testo: t }); mostra('Inviato a ' + waStato.chat.nome + '.'); }
  catch (err) { mostra('Non inviato: ' + err.message, true); }
  apriChatWa(waStato.chat, waStato.n);
});


// =========================================================================
// IDEE E MIGLIORAMENTI (agenda delle cose da migliorare)
// =========================================================================
async function apriIdee() {
  $('#menu').hidden = true;
  $('#idee-vista').hidden = false;
  let lista = [];
  try { lista = await api('/api/idee'); } catch (e) { $('#idee-lista').innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  disegnaIdee(lista);
}
function disegnaIdee(lista) {
  const box = $('#idee-lista');
  box.innerHTML = '';
  const ordinate = [...lista.filter((x) => !x.fatto).reverse(), ...lista.filter((x) => x.fatto).reverse()];
  if (!ordinate.length) box.innerHTML = '<p class="vuoto">Nessuna idea. Scrivila qui sopra, oppure di\' a JV «idea: …».</p>';
  for (const x of ordinate) {
    const riga = document.createElement('label');
    riga.className = 'idea' + (x.fatto ? ' fatta' : '');
    const c = document.createElement('input'); c.type = 'checkbox'; c.checked = x.fatto;
    c.addEventListener('change', async () => disegnaIdee(await api('/api/idee/modifica', { id: x.id, fatto: c.checked })));
    const t = document.createElement('span');
    t.innerHTML = `${esc(x.testo)}<small>${esc(x.creata || '')}${x.inviata && !x.fatto ? ' · 🤖 mandata a Claude' : ''}</small>`;
    const del = document.createElement('button'); del.type = 'button'; del.textContent = '✕'; del.title = 'Elimina';
    del.addEventListener('click', async (e) => { e.preventDefault(); disegnaIdee(await api('/api/idee/modifica', { id: x.id, elimina: true })); });
    riga.append(c, t, del);
    box.append(riga);
  }
}
$('#btn-menu-idee').addEventListener('click', apriIdee);
$('#btn-idee-chiudi').addEventListener('click', () => { $('#idee-vista').hidden = true; });
$('#idee-nuova').addEventListener('submit', async (e) => {
  e.preventDefault();
  const t = $('#idee-testo').value.trim();
  if (!t) return;
  $('#idee-testo').value = '';
  disegnaIdee(await api('/api/idee', { testo: t }));
});

// =========================================================================
// INTRATTIENIMI: battute a raffica con i meme (tocca lo schermo o scrivi qualcosa per smettere)
// =========================================================================
let intrattenimento = null;
async function intrattieni(aVoce) {
  const id = Symbol('show');
  intrattenimento = id;
  const memeAllegri = ['risata', 'boom', 'huh', 'siuuu', 'gattoballa', 'sus', 'epico', 'noot', 'sideeye', 'scheletro', 'triangolo',
    'bottiglia', 'sorriso', 'tromba', 'parkour', 'orso', 'kowalski'].filter((k) => typeof MEME !== 'undefined' && MEME[k]);
  mostra('🎭 Show di JV! (tocca la faccia o scrivi qualcosa per fermarmi)');
  await pausa(1500);
  for (let i = 0; i < 8 && intrattenimento === id; i++) {
    let t = '';
    try { t = (await api('/api/battuta')).testo; } catch { t = 'Il mio repertorio è in manutenzione. Come la mia autostima.'; }
    if (intrattenimento !== id) break;
    const k = memeAllegri[Math.floor(Math.random() * memeAllegri.length)];
    if (k) mostraMeme(k, 4200, 'felice');
    mostra(t);
    if (typeof aggiungiJV === 'function') aggiungiJV('🎭 ' + t); // su PC anche nella chat
    if (aVoce || prefServer.voce_sempre) await parla(t);
    await pausa(Math.max(4500, t.length * 70));
  }
  if (intrattenimento === id) { nascondiMeme(); mostra('Fine dello show. Applausi, grazie.'); umore('felice', 2000); }
  intrattenimento = null;
}
const fermaShow = () => { if (intrattenimento) { intrattenimento = null; nascondiMeme(); } };
faccia.addEventListener('pointerdown', fermaShow);


// =========================================================================
// GALLERIA DI JV: le foto scattate con JV e quelle ricevute su WhatsApp (sul Rabbit la galleria del telefono non c'e')
// =========================================================================
async function apriGalleriaJV() {
  $('#galleria-vista').hidden = false;
  const g = $('#galleria-griglia');
  g.innerHTML = '<p class="vuoto">Carico le foto…</p>';
  let foto = [];
  try { foto = await api('/api/foto_jv'); } catch (e) { g.innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  g.innerHTML = '';
  if (!foto.length) { g.innerHTML = '<p class="vuoto">Nessuna foto. Scattane una con 📷 Fotocamera (restano qui), oppure 📁 in alto per quelle del dispositivo.</p>'; return; }
  for (const f of foto) {
    const b = document.createElement('button'); b.type = 'button';
    b.innerHTML = `<img src="${f.url}" alt="Foto" loading="lazy"><small>${f.fonte}</small>`;
    b.addEventListener('click', async () => {
      try {
        const blob = await (await fetch(f.url)).blob();
        $('#galleria-vista').hidden = true;
        await apriFotoDaGalleria(new File([blob], 'foto.jpg', { type: blob.type || 'image/jpeg' }));
      } catch (e) { mostra('Non riesco ad aprire questa foto: ' + e.message, true); }
    });
    g.append(b);
  }
}
$('#btn-galleria-chiudi').addEventListener('click', () => { $('#galleria-vista').hidden = true; });
$('#btn-galleria-dispositivo').addEventListener('click', () => { $('#galleria-vista').hidden = true; $('#file').click(); });

$('#btn-idee-claude').addEventListener('click', async () => {
  let r;
  try { r = await api('/api/idee/claude', {}); } catch (e) { mostra('Non riuscito: ' + e.message, true); return; }
  disegnaIdee(r.elenco);
  if (!r.quante) { mostra('Nessuna idea nuova da mandare: sono già tutte mandate o fatte.'); return; }
  try { await navigator.clipboard.writeText(r.testo); } catch { /* sul Rabbit gli appunti non ci sono: c'e' il file */ }
  $('#idee-vista').hidden = true;
  mostraRisposta('', `🤖 ${r.quante} idee pronte per Claude, salvate nel file C:\\Jarvis\\PER_CLAUDE.md.\n`
    + (r.claude || 'Ora, dal PC, apri Claude (sessione collegata alla cartella C:\\Jarvis) e scrivi: «fai le richieste in PER_CLAUDE.md».'), false);
});


// =========================================================================
// PROPOSTE DI CLAUDE: vedi cosa cambia e decidi tu (Accetta / Rifiuta / Annulla), da qualunque dispositivo
// =========================================================================
let propostaAperta = null;
async function apriProposte() {
  $('#menu').hidden = true; $('#idee-vista').hidden = true;
  $('#proposte-vista').hidden = false; $('#proposte-azioni').hidden = true; propostaAperta = null;
  $('#proposte-titolo').textContent = '🤖 Proposte di Claude';
  const box = $('#proposte-corpo');
  box.innerHTML = '<p class="vuoto">Carico…</p>';
  let lista = [];
  try { lista = await api('/api/proposte'); } catch (e) { box.innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  box.innerHTML = '';
  if (!lista.length) { box.innerHTML = '<p class="vuoto">Nessuna proposta. Manda le idee a Claude e aspetta che le prepari.</p>'; return; }
  const nomi = { da_decidere: 'da decidere', accettata: 'accettata', rifiutata: 'rifiutata', annullata: 'annullata' };
  for (const p of lista) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'proposta';
    b.innerHTML = `${esc(p.titolo || p.id)}<small><span class="stato-${p.stato}">● ${nomi[p.stato] || p.stato}</span> · ${(p.file || []).length} file</small>`;
    b.addEventListener('click', () => apriProposta(p.id));
    box.append(b);
  }
}
async function apriProposta(id) {
  $('#menu').hidden = true; $('#idee-vista').hidden = true; $('#proposte-vista').hidden = false;
  const box = $('#proposte-corpo');
  box.innerHTML = '<p class="vuoto">Carico la proposta…</p>';
  let p;
  try { p = await api('/api/proposte/' + encodeURIComponent(id)); } catch (e) { box.innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  propostaAperta = p;
  $('#proposte-titolo').textContent = p.titolo || p.id;
  box.innerHTML = `<div class="proposta-desc">${esc(p.descrizione || '')}</div>`;
  for (const m of p.modifiche || []) {
    const t = document.createElement('div'); t.className = 'diff-file';
    t.textContent = `📄 ${m.file}` + (m.nuovo ? ' (nuovo)' : m.elimina ? ' (da eliminare)' : '') + (m.aggiunte !== undefined ? `  +${m.aggiunte} −${m.tolte}` : '');
    const d = document.createElement('pre'); d.className = 'diff';
    d.innerHTML = String(m.diff || '').split('\n').map((r) => {
      const c = r.startsWith('+++') || r.startsWith('---') || r.startsWith('@@') ? 'info' : r.startsWith('+') ? 'piu' : r.startsWith('-') ? 'meno' : '';
      return `<span class="${c || 'riga'}">${esc(r) || ' '}</span>`;
    }).join('');
    box.append(t, d);
  }
  if (p.motivo) box.insertAdjacentHTML('beforeend', `<p class="vuoto">Motivo del rifiuto: ${esc(p.motivo)}</p>`);
  $('#proposte-azioni').hidden = false;
  const daDecidere = p.stato === 'da_decidere';
  $('#btn-proposta-accetta').hidden = !daDecidere; $('#btn-proposta-rifiuta').hidden = !daDecidere;
  $('#btn-proposta-annulla').hidden = p.stato !== 'accettata';
}
async function decidiProposta(azione) {
  if (!propostaAperta) return;
  let dati = {};
  if (azione === 'rifiuta') { // il motivo si scrive qui (sul Rabbit le finestre "prompt" non ci sono)
    let campoMotivo = document.getElementById('motivo-rifiuto');
    if (!campoMotivo) {
      campoMotivo = document.createElement('input');
      campoMotivo.id = 'motivo-rifiuto'; campoMotivo.placeholder = 'Perché? (Claude lo legge) – poi ❌ di nuovo';
      campoMotivo.className = 'motivo-rifiuto';
      $('#proposte-azioni').before(campoMotivo);
      campoMotivo.focus();
      return;
    }
    dati = { motivo: campoMotivo.value.trim() };
    campoMotivo.remove();
  }
  $('#proposte-azioni').querySelectorAll('button').forEach((b) => { b.disabled = true; });
  let r;
  try { r = await api(`/api/proposte/${encodeURIComponent(propostaAperta.id)}/${azione}`, dati); } catch (e) { r = { ok: false, testo: e.message }; }
  $('#proposte-azioni').querySelectorAll('button').forEach((b) => { b.disabled = false; });
  $('#proposte-vista').hidden = true;
  mostraRisposta('', (r.ok ? (azione === 'accetta' ? '✅ ' : '🗂 ') : '⚠️ ') + r.testo, !r.ok);
  if (r.ok && azione === 'accetta') umore('felice', 2500);
  if (r.riavvio) chiediRiavvio();
}

// ---- riavvio del server (riavvia_server_jarvis.bat): JV lo chiede dopo ogni modifica, decidi tu
function chiediRiavvio() {
  mostraAzioni([{ testo: '🔄 Riavvia ora', riavvia: true }, { testo: 'Più tardi' }]);
}
async function riavviaServer() {
  let r;
  try { r = await api('/api/riavvia', {}); } catch (e) { mostra('Riavvio non riuscito: ' + e.message, true); return; }
  mostra(r.testo);
  const inizio = Date.now();
  await pausa(12000); // il server si spegne e si riaccende
  while (Date.now() - inizio < 180000) {
    try { const x = await fetch('/api/annunci?dopo=0', { cache: 'no-store' }); if (x.ok || x.status === 401) { location.reload(); return; } } catch { /* ancora spento */ }
    await pausa(3000);
  }
  mostra('Jarvis non è ancora tornato: controlla le finestre nere sul PC (o avvia avvia_server_jarvis.bat).', true);
}
$('#btn-proposte-indietro').addEventListener('click', () => { if (propostaAperta) apriProposte(); else $('#proposte-vista').hidden = true; });
$('#btn-idee-proposte').addEventListener('click', apriProposte);
$('#btn-proposta-accetta').addEventListener('click', () => decidiProposta('accetta'));
$('#btn-proposta-rifiuta').addEventListener('click', () => decidiProposta('rifiuta'));
$('#btn-proposta-annulla').addEventListener('click', () => decidiProposta('annulla'));


// =========================================================================
// MATERIALE SCOLASTICO e INFO: carichi file e foto da JV e finiscono nella cartella giusta di Jarvis
// =========================================================================
const archivio = { sezione: 'scuola', dati: null, perFoto: false };
async function apriArchivio(sezione, cartella) {
  archivio.sezione = sezione;
  $('#menu').hidden = true;
  $('#archivio-vista').hidden = false;
  $('#archivio-titolo').textContent = sezione === 'scuola' ? '📚 Materiale scolastico' : 'ℹ️ Info';
  $('#archivio-riga-pagina').hidden = sezione !== 'scuola';
  let d;
  try { d = await api('/api/archivio/' + sezione); } catch (e) { $('#archivio-lista').innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  disegnaArchivio(d, cartella);
}
function disegnaArchivio(d, scelta) {
  archivio.dati = d;
  const sel = $('#archivio-cartella');
  const prima = scelta ?? sel.value;
  sel.innerHTML = d.cartelle.map((c) => `<option value="${esc(c.nome)}">${c.nome ? esc(c.nome) : 'Cartella principale'} (${c.file.length})</option>`).join('');
  if (d.cartelle.some((c) => c.nome === prima)) sel.value = prima;
  disegnaFileArchivio();
}
function disegnaFileArchivio() {
  const c = (archivio.dati.cartelle || []).find((x) => x.nome === $('#archivio-cartella').value) || { file: [] };
  const box = $('#archivio-lista');
  box.innerHTML = '';
  if (!c.file.length) {
    box.innerHTML = `<p class="vuoto">${archivio.sezione === 'scuola'
      ? 'Nessun file. Carica PDF, Word o foto del libro (con il numero di pagina): li uso per /compiti e per «usando il libro di …».'
      : 'Nessun file. Carica documenti e foto con informazioni utili: li uso quando dici «prendi da info …».'}</p>`;
    return;
  }
  for (const f of c.file) {
    const r = document.createElement('div'); r.className = 'file-archivio';
    r.innerHTML = `<span>📄 ${esc(f.nome)}<small>${f.kb} KB · ${esc(f.data)}</small></span>`;
    const x = document.createElement('button'); x.type = 'button'; x.textContent = '✕'; x.title = 'Elimina';
    x.addEventListener('click', async () => {
      try { disegnaArchivio(await api(`/api/archivio/${archivio.sezione}/elimina`, { cartella: c.nome, nome: f.nome })); } catch (e) { mostra(e.message, true); }
    });
    r.append(x); box.append(r);
  }
}
async function caricaInArchivio(fd) {
  fd.append('cartella', $('#archivio-cartella').value || '');
  fd.append('pagina', $('#archivio-pagina').value || '');
  mostra('Carico…');
  try {
    const r = await api(`/api/archivio/${archivio.sezione}/carica`, fd, true);
    disegnaArchivio(r);
    $('#archivio-pagina').value = '';
    mostra(`✅ Caricato: ${r.caricati.join(', ')}`);
  } catch (e) { mostra('Non caricato: ' + e.message, true); }
}
$('#btn-menu-scuola').addEventListener('click', () => apriArchivio('scuola'));
$('#btn-menu-info').addEventListener('click', () => apriArchivio('info'));
$('#btn-archivio-chiudi').addEventListener('click', () => { $('#archivio-vista').hidden = true; });
$('#archivio-cartella').addEventListener('change', disegnaFileArchivio);
$('#btn-archivio-file').addEventListener('click', () => $('#archivio-file').click());
$('#archivio-file').addEventListener('change', async (e) => {
  const files = [...e.target.files];
  if (!files.length) return;
  const fd = new FormData();
  files.forEach((f) => fd.append('file', f));
  e.target.value = '';
  await caricaInArchivio(fd);
});
$('#btn-archivio-foto').addEventListener('click', () => { // fotocamera di JV: funziona anche sul Rabbit
  archivio.perFoto = true;
  $('#archivio-vista').hidden = true;
  apriCamera();
  setTimeout(() => { $('#camera-stato').textContent = `Foto per ${archivio.sezione === 'scuola' ? 'Materiale scolastico' : 'Info'}: scatta`; }, 300);
});
$('#btn-archivio-nuova').addEventListener('click', async () => {
  const campoNome = document.getElementById('archivio-nuovo-nome');
  if (!campoNome) { // sul Rabbit non ci sono le finestre "prompt": scrivi il nome qui sotto e premi di nuovo ＋
    const i = document.createElement('input'); i.id = 'archivio-nuovo-nome'; i.placeholder = 'Nome nuova cartella, poi ＋';
    $('#archivio-cartella').parentNode.after(Object.assign(document.createElement('div'), { className: 'archivio-riga' }));
    $('#archivio-cartella').parentNode.nextSibling.append(i);
    i.focus(); return;
  }
  const nome = campoNome.value.trim();
  campoNome.parentNode.remove();
  if (!nome) return;
  try { disegnaArchivio(await api(`/api/archivio/${archivio.sezione}/nuova_cartella`, { nome }), nome); } catch (e) { mostra(e.message, true); }
});


// =========================================================================
// SPOTIFY: /spotify apre playlist e brani; la musica suona dentro JV (player web di Spotify, serve Premium)
// =========================================================================
const sp = { fonte: 'api', uscita: memoria.leggi('sp-uscita') || 'diretto', audio: null, giro: null, device: null, player: null, sdk: null, playlist: [], aperta: null, brani: [], altri: false,
  brano: null, pausa: true, pos: 0, durata: 0, quando: 0, testo: null, note: null };
function spAvviso(t) { const a = $('#sp-avviso'); a.hidden = !t; a.innerHTML = t || ''; }
async function apriSpotify() {
  $('#menu').hidden = true;
  $('#spotify-vista').hidden = false;
  spMostraTesto(false);
  if (sp.aperta) return;
  await spCaricaPlaylist();
}
async function spCaricaPlaylist() {
  sp.aperta = null;
  $('#sp-titolo').textContent = '🎵 Le tue playlist';
  const box = $('#sp-lista');
  box.innerHTML = '<p class="vuoto">Carico le playlist…</p>';
  let d;
  try { d = await api('/api/spotify/playlist'); } catch (e) { box.innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  sp.playlist = d.playlist || [];
  sp.fonte = d.modo || 'api';
  if (sp.fonte === 'pc') spCambiaUscita('pc', true);
  spScriviUscita();
  if (sp.fonte === 'pc') {
    spAvviso('📻 Modalità dal PC: la musica la suona l\'app Spotify sul PC e JV te la trasmette qui.'
      + (d.motivo === 'PREMIUM' || /premium|403/i.test(d.motivo || '') ? ' (Le API di Spotify vogliono il Premium.)' : d.motivo ? ` (${esc(d.motivo)})` : '')
      + (sp.playlist.length ? '' : '<br>Per vedere qui le playlist metti i loro link in <b>config.py → SPOTIFY_PLAYLIST</b>.'));
  } else {
    spAvviso(d.rifare_accesso && sp.uscita === 'diretto' ? '🔑 Per far suonare le canzoni dentro JV rifai una volta l\'accesso a Spotify dal PC: apri <b>http://127.0.0.1:8080/spotify/accedi</b>' : '');
  }
  box.innerHTML = '';
  const pc = document.createElement('button'); pc.type = 'button'; pc.className = 'sp-riga';
  pc.innerHTML = '<i class="sp-vuota">📻</i><span><b>Ascolta quello che suona sul PC</b><small>Musica dall\'app Spotify del PC, trasmessa qui</small></span>';
  pc.addEventListener('click', () => { spCambiaUscita('pc'); spDiretta(); spStatoPC(); });
  box.append(pc);
  for (const p of sp.playlist) {
    const r = document.createElement('button'); r.type = 'button'; r.className = 'sp-riga';
    r.innerHTML = (p.immagine ? `<img src="${esc(p.immagine)}" alt="" loading="lazy">` : '<i class="sp-vuota">🎵</i>')
      + `<span><b>${esc(p.nome)}</b><small>${p.brani != null ? p.brani + ' brani' : 'Playlist'}</small></span>`;
    r.addEventListener('click', () => spApriPlaylist(p));
    box.append(r);
  }
}
async function spApriPlaylist(p, aggiungi) {
  const box = $('#sp-lista');
  if (!aggiungi) { sp.aperta = p; sp.brani = []; box.innerHTML = '<p class="vuoto">Carico i brani…</p>'; $('#sp-titolo').textContent = p.nome; }
  let d;
  try { d = await api(`/api/spotify/playlist/${encodeURIComponent(p.id)}?offset=${sp.brani.length}${sp.fonte === 'pc' ? '&modo=pc' : ''}`); } catch (e) { box.innerHTML = `<p class="vuoto">${esc(e.message)}</p>`; return; }
  if (!aggiungi) box.innerHTML = '';
  box.querySelector('.sp-altri')?.remove();
  const inizio = sp.brani.length;
  sp.brani.push(...d.brani);
  d.brani.forEach((b, i) => {
    const r = document.createElement('button'); r.type = 'button'; r.className = 'sp-riga'; r.dataset.uri = b.uri;
    if (sp.brano && sp.brano.uri === b.uri) r.classList.add('attiva');
    r.innerHTML = (b.immagine ? `<img src="${esc(b.immagine)}" alt="" loading="lazy">` : '<i class="sp-vuota">♪</i>')
      + `<span><b>${esc(b.titolo)}</b><small>${esc(b.artisti)}</small></span>`;
    r.addEventListener('click', () => spSuona(inizio + i));
    box.append(r);
  });
  if (!sp.brani.length) box.innerHTML = '<p class="vuoto">Playlist vuota.</p>';
  if (d.altri) {
    const altri = document.createElement('button'); altri.type = 'button'; altri.className = 'nuova sp-altri'; altri.textContent = 'Carica altri brani';
    altri.addEventListener('click', () => spApriPlaylist(p, true));
    box.append(altri);
  }
}
function spCaricaSdk() {
  if (window.Spotify) return Promise.resolve();
  if (!sp.sdk) {
    sp.sdk = new Promise((ok, ko) => {
      window.onSpotifyWebPlaybackSDKReady = ok;
      const s = document.createElement('script'); s.src = 'https://sdk.scdn.co/spotify-player.js';
      s.onerror = () => { sp.sdk = null; ko(new Error('Non riesco a scaricare il player di Spotify (sei connesso a internet?)')); };
      document.head.append(s);
      setTimeout(() => ko(new Error('Il player di Spotify non risponde')), 20000);
    });
  }
  return sp.sdk;
}
async function spPlayer() {
  if (sp.device) return sp.device;
  await spCaricaSdk();
  if (!sp.player) {
    sp.player = new window.Spotify.Player({ name: 'JV', volume: 0.8,
      getOAuthToken: (cb) => { api('/api/spotify/token').then((d) => cb(d.token)).catch((e) => spAvviso('⚠️ ' + esc(e.message))); } });
    sp.player.addListener('player_state_changed', spStato);
    sp.player.addListener('not_ready', () => { sp.device = null; });
  }
  const pronto = new Promise((ok, ko) => {
    sp.player.addListener('ready', ({ device_id: id }) => { sp.device = id; ok(id); });
    sp.player.addListener('initialization_error', ({ message }) => ko(new Error('Questo dispositivo non riesce a suonare Spotify (' + message + ')')));
    sp.player.addListener('authentication_error', () => ko(new Error('Rifai l\'accesso a Spotify dal PC: http://127.0.0.1:8080/spotify/accedi')));
    sp.player.addListener('account_error', () => ko(new Error('Per suonare le canzoni dentro JV Spotify vuole l\'account Premium.')));
    setTimeout(() => ko(new Error('Il player di Spotify non si è avviato')), 20000);
  });
  if (!await sp.player.connect()) throw new Error('Il player di Spotify non si collega');
  return pronto;
}
async function spSuona(i) {
  const b = sp.brani[i];
  if (!b) return;
  if (sp.uscita === 'pc') { spSuonaPC(b); return; }
  spAvviso('⏳ Avvio «' + esc(b.titolo) + '»…');
  try {
    try { sp.player?.activateElement?.(); } catch { /* */ }
    const device = await spPlayer();
    try { sp.player.activateElement?.(); } catch { /* */ }
    const p = sp.aperta;
    await api('/api/spotify/suona', p && p.uri ? { device_id: device, uri: b.uri, contesto: p.uri }
      : { device_id: device, uris: sp.brani.slice(i, i + 100).map((x) => x.uri) });
    spAvviso('');
    sp.brano = b; spDisegna();
  } catch (e) {
    if (/premium|non riesce a suonare|non si è avviato|non si collega|scaricare il player/i.test(e.message)) {
      spAvviso('⚠️ ' + esc(e.message) + '<br>📻 Passo alla modalità dal PC: suona l\'app Spotify del PC e JV te la trasmette qui.');
      spCambiaUscita('pc'); spSuonaPC(b);
      return;
    }
    spAvviso('⚠️ ' + esc(e.message));
  }
}

// ---- modalità dal PC: l'app Spotify suona sul PC, JV trasmette l'audio qui (come delle cuffiette)
function spScriviUscita() {
  $('#sp-uscita').textContent = sp.uscita === 'pc' ? '📻 Dal PC' : '🎧 Qui';
}
function spCambiaUscita(u, silenzioso) {
  if (sp.fonte === 'pc') u = 'pc';
  sp.uscita = u;
  if (!silenzioso) memoria.scrivi('sp-uscita', u);
  if (u === 'pc') {
    try { sp.player?.pause?.(); } catch { /* */ }
    if (!sp.giro) sp.giro = setInterval(spStatoPC, 2000);
  } else {
    if (sp.giro) { clearInterval(sp.giro); sp.giro = null; }
    if (sp.audio) { sp.audio.pause(); sp.audio.removeAttribute('src'); sp.audio.load(); }
    spMusica(false);
  }
  spScriviUscita();
}
function spDiretta() {
  if (!sp.audio) {
    sp.audio = new Audio();
    sp.audio.preload = 'none';
    sp.audio.addEventListener('playing', () => spMusica(!sp.pausa));
    sp.audio.addEventListener('pause', () => spMusica(false));
    sp.audio.addEventListener('error', async () => {
      if (!sp.audio.getAttribute('src')) return;
      let msg = 'La diretta dal PC si è interrotta: premi ▶ per ricollegarti.';
      try { await api('/api/spotify/pc/verifica'); } catch (e) { msg = e.message; }
      spAvviso('⚠️ ' + esc(msg)); spMusica(false);
    });
  }
  if (sp.audio.paused || sp.audio.ended || !sp.audio.getAttribute('src')) {
    sp.audio.src = '/api/spotify/diretta?t=' + Date.now(); // sempre in diretta: niente ritardo accumulato
    sp.audio.play().catch(() => spAvviso('Tocca ▶ per sentire la musica qui.'));
  }
}
async function spSuonaPC(b) {
  spDiretta(); // subito, dentro il tocco: il browser lascia partire l'audio
  spAvviso('⏳ Apro «' + esc(b.titolo) + '» nell\'app Spotify del PC…');
  try {
    const r = await api('/api/spotify/pc/suona', { uri: b.uri, titolo: b.titolo });
    spAvviso(r.ok ? '' : '⚠️ ' + esc(r.avviso));
  } catch (e) { spAvviso('⚠️ ' + esc(e.message)); }
  spStatoPC();
}
async function spStatoPC() {
  if (sp.uscita !== 'pc') return;
  let s;
  try { s = await api('/api/spotify/pc/stato'); } catch { return; }
  if (!s.aperto) { sp.pausa = true; spMusica(false); if (!$('#spotify-vista').hidden && !sp.brano) spAvviso('Apri l\'app Spotify sul PC (o tocca un brano: la apro io).'); return; }
  if (!s.titolo) return;
  const chiave = 'pc:' + s.artisti + ' - ' + s.titolo;
  const trovato = sp.brani.find((x) => x.titolo === s.titolo);
  sp.brano = { uri: trovato ? trovato.uri : chiave, titolo: s.titolo, artisti: s.artisti, immagine: trovato && trovato.immagine, durata: trovato ? trovato.durata : 0 };
  sp.pausa = !s.in_riproduzione; sp.pos = (s.posizione || 0) * 1000; sp.durata = (sp.brano.durata || 0) * 1000; sp.quando = Date.now();
  spMusica(s.in_riproduzione && sp.audio && !sp.audio.paused);
  spDisegna();
}
function spStato(s) {
  if (!s || !s.track_window || !s.track_window.current_track) { spMusica(false); return; }
  const t = s.track_window.current_track;
  const img = (t.album && t.album.images) || [];
  sp.brano = { uri: t.uri, titolo: t.name, artisti: t.artists.map((a) => a.name).join(', '),
    immagine: (img[img.length - 1] || {}).url, durata: Math.round(s.duration / 1000) };
  sp.pausa = s.paused; sp.pos = s.position; sp.durata = s.duration; sp.quando = Date.now();
  spMusica(!s.paused);
  spDisegna();
}
function spDisegna() {
  const b = sp.brano;
  $('#sp-player').hidden = !b;
  if (!b) return;
  $('#sp-brano').textContent = b.titolo; $('#sp-artista').textContent = b.artisti;
  if (b.immagine) $('#sp-copertina').src = b.immagine;
  $('#sp-play').textContent = sp.pausa ? '▶' : '⏸';
  document.querySelectorAll('#sp-lista .sp-riga[data-uri]').forEach((r) => r.classList.toggle('attiva', r.dataset.uri === b.uri));
  if (sp.testo && sp.testo.uri !== b.uri && !$('#sp-testo').hidden) spCaricaTesto();
}
function spPosizione() { return sp.pausa ? sp.pos : sp.pos + (Date.now() - sp.quando); }
setInterval(() => {
  if (!sp.brano) return;
  $('#sp-avanzamento').style.width = sp.durata ? Math.min(100, spPosizione() / sp.durata * 100) + '%' : '0';
  if (sp.testo && sp.testo.righe && !$('#sp-testo').hidden) {
    const ms = spPosizione();
    let k = -1;
    sp.testo.righe.forEach((r, i) => { if (r.t <= ms) k = i; });
    if (k !== sp.testo.ora) {
      sp.testo.ora = k;
      $('#sp-testo').querySelectorAll('p').forEach((p, i) => p.classList.toggle('ora', i === k));
      $('#sp-testo').querySelectorAll('p')[k]?.scrollIntoView({ block: 'center', behavior: 'smooth' });
    }
  }
}, 500);
function spMusica(acceso) {
  faccia.classList.toggle('musica', acceso);
  if (acceso) {
    ultimaAttivita = Date.now();
    if (faccia.classList.contains('umore-sonno')) umore(umoreBase);
    if (!sp.note) sp.note = setInterval(spNota, 700);
  } else if (sp.note) { clearInterval(sp.note); sp.note = null; }
}
function spNota() {
  if (document.hidden) return;
  ultimaAttivita = Date.now(); // con la musica JV non si addormenta
  const n = document.createElement('span');
  n.className = 'nota'; n.textContent = ['♪', '♫', '♩', '♬'][Math.floor(Math.random() * 4)];
  const o = $('#occhi').getBoundingClientRect(), f = faccia.getBoundingClientRect();
  const lato = Math.random() < 0.5 ? -1 : 1;
  const x = o.left - f.left + o.width / 2 + lato * (o.width * 0.55 + Math.random() * o.width * 0.3);
  n.style.left = Math.max(4, Math.min(f.width - 40, x)) + 'px';
  n.style.top = (o.top - f.top + o.height * (0.2 + Math.random() * 0.7)) + 'px';
  n.style.setProperty('--dx', (lato * (8 + Math.random() * 26)) + 'px');
  faccia.append(n);
  setTimeout(() => n.remove(), 2500);
}
function spMostraTesto(si) {
  $('#sp-testo').hidden = !si; $('#sp-lista').hidden = si;
  $('#sp-btn-testo').style.opacity = si ? 1 : 0.7;
}
async function spCaricaTesto() {
  const b = sp.brano;
  const box = $('#sp-testo');
  if (!b) { box.textContent = 'Fai partire una canzone.'; return; }
  sp.testo = { uri: b.uri };
  box.textContent = 'Cerco il testo…';
  let d;
  try { d = await api(`/api/spotify/testo?titolo=${encodeURIComponent(b.titolo)}&artista=${encodeURIComponent(b.artisti)}&durata=${b.durata || 0}`); } catch (e) { box.textContent = e.message; return; }
  if (sp.testo.uri !== b.uri) return;
  if (d.errore) { box.textContent = d.errore; return; }
  box.innerHTML = '';
  if (d.sincronizzato) {
    const righe = [];
    for (const r of d.sincronizzato.split('\n')) {
      const m = r.match(/^\[(\d+):(\d+(?:\.\d+)?)\]\s?(.*)$/);
      if (m) righe.push({ t: (Number(m[1]) * 60 + Number(m[2])) * 1000, testo: m[3] });
    }
    sp.testo.righe = righe; sp.testo.ora = -2;
    for (const r of righe) { const p = document.createElement('p'); p.textContent = r.testo || '♪'; box.append(p); }
  } else {
    box.textContent = d.testo;
  }
}
async function spComando(azione) {
  try {
    if (sp.uscita === 'pc') {
      if (azione === 'play') spDiretta();
      await api('/api/spotify/pc/comando', { azione: azione === 'play' ? (sp.pausa ? 'play' : 'pausa') : azione });
      setTimeout(spStatoPC, 900);
      return;
    }
    if (sp.player && sp.device) {
      if (azione === 'play') await sp.player.togglePlay();
      else if (azione === 'avanti') await sp.player.nextTrack();
      else await sp.player.previousTrack();
    } else await api('/api/spotify/comando', { azione: azione === 'play' ? (sp.pausa ? 'play' : 'pausa') : azione });
  } catch (e) { spAvviso('⚠️ ' + esc(e.message)); }
}
$('#btn-menu-spotify').addEventListener('click', apriSpotify);
$('#sp-uscita').addEventListener('click', () => {
  if (sp.fonte === 'pc') { spAvviso('📻 Senza Premium la musica arriva solo dal PC.'); return; }
  spCambiaUscita(sp.uscita === 'pc' ? 'diretto' : 'pc');
  spAvviso(sp.uscita === 'pc' ? '📻 Ora la musica la suona l\'app Spotify del PC e JV te la trasmette qui.' : '🎧 Ora la musica suona direttamente qui (serve Premium).');
});
spScriviUscita();
if (sp.uscita === 'pc') sp.giro = setInterval(spStatoPC, 2000);
$('#btn-sp-indietro').addEventListener('click', () => {
  if (!$('#sp-testo').hidden) { spMostraTesto(false); return; }
  if (sp.aperta) { spCaricaPlaylist(); return; }
  $('#spotify-vista').hidden = true;
});
$('#sp-play').addEventListener('click', () => spComando('play'));
$('#sp-avanti').addEventListener('click', () => spComando('avanti'));
$('#sp-indietro').addEventListener('click', () => spComando('indietro'));
$('#sp-btn-testo').addEventListener('click', () => {
  if (!$('#sp-testo').hidden) { spMostraTesto(false); return; }
  spMostraTesto(true); spCaricaTesto();
});
