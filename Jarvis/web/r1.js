/* JARVIS - versione Rabbit R1: faccina, barra in basso, conversazioni salvate. */
'use strict';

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
const UMORI = ['normale', 'ascolto', 'felice', 'pensa', 'rosso', 'arrabbiato', 'dubbio', 'sonno', 'triste'];
let umoreBase = 'normale';
let timerUmore = null;
let ultimaAttivita = Date.now();
let occupato = false; // ascolta, pensa o parla

function umore(nome, durataMs = 0) {
  clearTimeout(timerUmore);
  UMORI.forEach((u) => faccia.classList.remove('umore-' + u));
  faccia.classList.add('umore-' + nome);
  if (durataMs) timerUmore = setTimeout(() => umore(umoreBase), durataMs);
}

function scriviStato(t, vivo = false) { stato.textContent = t; stato.classList.toggle('vivo', vivo); }

function mostra(testo, errore = false) {
  didascalia.textContent = testo;
  didascalia.classList.toggle('errore', errore);
}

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
  if (fermo > 180000) { if (!faccia.classList.contains('umore-sonno')) { umore('sonno'); scriviStato('In attesa'); } return; }
  const r = Math.random();
  if (r < 0.45) occhi.style.transform = `translate(${(Math.random() * 16 - 8).toFixed(1)}%, ${(Math.random() * 10 - 5).toFixed(1)}%)`;
  else if (r < 0.6) occhi.style.transform = '';
  else if (r < 0.68) umore('felice', 1800);
  else if (r < 0.74) umore('dubbio', 1600);
  else if (r < 0.78) umore('ascolto', 1400);
  else if (r < 0.81) umore('rosso', 1200);
}, 3500);

function sveglia() {
  ultimaAttivita = Date.now();
  if (faccia.classList.contains('umore-sonno')) { umore(umoreBase); scriviStato('Pronto'); }
}
['pointerdown', 'keydown'].forEach((e) => document.addEventListener(e, sveglia));

// "occhi rossi", "occhi verdi", "occhi bianchi", "faccia arrabbiata"...
function comandoOcchi(t) {
  const m = t.toLowerCase().match(/^(?:metti |fai )?(?:gli )?(?:occhi|faccia|faccina)\s+(rossi|rossa|verdi|verde|bianchi|bianca|normali|normale|arrabbiat[oaie]|felici|felice|tristi|triste)$/);
  if (!m) return false;
  const v = m[1];
  umoreBase = /^ross/.test(v) ? 'rosso' : /^verd/.test(v) ? 'ascolto' : /^arrabb/.test(v) ? 'arrabbiato'
    : /^felic/.test(v) ? 'felice' : /^trist/.test(v) ? 'triste' : 'normale';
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

function voceBrowser(t) {
  return new Promise((ok) => {
    if (!window.speechSynthesis) { ok(); return; }
    const u = new SpeechSynthesisUtterance(t);
    u.lang = 'it-IT'; u.pitch = 0.55; u.rate = 1.0;
    u.onend = u.onerror = () => ok();
    speechSynthesis.speak(u);
  });
}

async function parla(testo) {
  const t = perLaVoce(testo);
  if (!t) return;
  faccia.classList.add('parla');
  scriviStato('Parlo…', true);
  try {
    if (voceServer) {
      try {
        const r = await fetch('/api/voce', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ testo: t }) });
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
  }
}

function zittisci() {
  if (audioAttuale) { audioAttuale.pause(); audioAttuale.onended && audioAttuale.onended(); }
  if (window.speechSynthesis) speechSynthesis.cancel();
}

// =========================================================================
// ASCOLTO: riconoscimento del browser se c'e', altrimenti Vosk sul server (offline)
// =========================================================================
const Riconoscitore = window.SpeechRecognition || window.webkitSpeechRecognition;
let usaVosk = !Riconoscitore || memoria.leggi('jarvis_r1_vosk') === '1';
let fermaAscolto = null;

function ascoltaBrowser() {
  return new Promise((ok, ko) => {
    const r = new Riconoscitore();
    r.lang = 'it-IT'; r.interimResults = true; r.continuous = false; r.maxAlternatives = 1;
    let finale = '';
    r.onresult = (ev) => {
      let parziale = '';
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        if (ev.results[i].isFinal) finale += ev.results[i][0].transcript;
        else parziale += ev.results[i][0].transcript;
      }
      campo.value = (finale + parziale).trim();
    };
    r.onerror = (ev) => {
      if (ev.error === 'no-speech' || ev.error === 'aborted') return;
      ko(new Error(ev.error));
    };
    r.onend = () => ok(finale.trim());
    fermaAscolto = () => r.stop();
    r.start();
  });
}

async function ascoltaVosk() {
  const flusso = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const sorgente = ctx.createMediaStreamSource(flusso);
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  const pezzi = [];
  const inizio = Date.now();
  let parlato = false;
  let ultimoSuono = Date.now();
  await new Promise((fine) => {
    fermaAscolto = fine;
    proc.onaudioprocess = (e) => {
      const x = e.inputBuffer.getChannelData(0);
      pezzi.push(new Float32Array(x));
      let somma = 0;
      for (let i = 0; i < x.length; i++) somma += x[i] * x[i];
      const rms = Math.sqrt(somma / x.length);
      if (rms > 0.02) { parlato = true; ultimoSuono = Date.now(); }
      const ora = Date.now();
      if ((parlato && ora - ultimoSuono > 1300) || ora - inizio > 12000 || (!parlato && ora - inizio > 6000)) fine();
    };
    sorgente.connect(proc); proc.connect(ctx.destination);
  });
  proc.disconnect(); sorgente.disconnect(); flusso.getTracks().forEach((t) => t.stop());
  const frequenza = ctx.sampleRate;
  ctx.close();
  if (!parlato) return '';
  // da Float32 alla frequenza del microfono a PCM 16 bit, 16 kHz
  const tutti = new Float32Array(pezzi.reduce((n, p) => n + p.length, 0));
  let pos = 0;
  for (const p of pezzi) { tutti.set(p, pos); pos += p.length; }
  const passo = frequenza / 16000;
  const pcm = new Int16Array(Math.floor(tutti.length / passo));
  for (let i = 0; i < pcm.length; i++) {
    const v = Math.max(-1, Math.min(1, tutti[Math.floor(i * passo)]));
    pcm[i] = v < 0 ? v * 0x8000 : v * 0x7fff;
  }
  scriviStato('Trascrivo…', true);
  const r = await api('/api/trascrivi', pcm.buffer, true);
  return (r.testo || '').trim();
}

async function ascolta() {
  zittisci();
  occupato = true;
  umore('ascolto');
  scriviStato('In ascolto…', true);
  campo.value = '';
  try {
    if (!usaVosk) {
      try { return await ascoltaBrowser(); } catch (e) {
        if (!/not-allowed/.test(e.message)) { usaVosk = true; memoria.scrivi('jarvis_r1_vosk', '1'); } else throw e;
      }
    }
    return await ascoltaVosk();
  } finally {
    fermaAscolto = null;
    umore(umoreBase);
    scriviStato('Pronto');
  }
}

// =========================================================================
// INVIO DEI COMANDI E CONVERSAZIONE
// =========================================================================
let idConversazione = memoria.leggi('jarvis_r1_conv');

function umorePerEsito(esito, testo) {
  if (esito === 'errore_utente') return umore('arrabbiato', 4500);
  if (esito === 'errore') return umore('rosso', 3500);
  if (esito === 'incerto' || esito === 'sconosciuto' || /^Dati insufficienti/.test(testo)) return umore('dubbio', 3500);
  return umore('felice', 2200);
}

async function invia(testo, aVoce) {
  testo = testo.trim();
  if (!testo) return;
  ultimaAttivita = Date.now();
  if (comandoOcchi(testo)) { campo.value = ''; if (aVoce) await parla('Fatto.'); return; }
  occupato = true;
  campo.value = '';
  mostra(testo);
  umore('pensa');
  scriviStato('Penso…', true);
  let r;
  try {
    const comando = /^(rapporto|novit[aà])$/i.test(testo) ? 'riepilogo' : testo;
    r = await api('/api/comando', { testo: comando, conversazione: idConversazione || '' });
    if (r.conversazione) { idConversazione = r.conversazione; memoria.scrivi('jarvis_r1_conv', idConversazione); }
  } catch (e) {
    r = { testo: e.message === 'Failed to fetch' ? 'Server non raggiungibile.' : e.message, esito: 'errore' };
  }
  const errore = r.esito === 'errore' || r.esito === 'errore_utente';
  mostra(r.testo, errore);
  umorePerEsito(r.esito, r.testo);
  scriviStato('Pronto');
  // domanda a voce -> risposta a voce; domanda scritta -> risposta scritta
  if (aVoce) await parla(r.testo);
  occupato = false;
}

// ----------------------------- barra -----------------------------
let allegato = null;

$('#barra').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (allegato) { await caricaAllegato(); return; }
  await invia(campo.value, false);
});

$('#btn-mic').addEventListener('click', async () => {
  if (fermaAscolto) { fermaAscolto(); return; }
  if (modoVoce) fermaModoVoce();
  const b = $('#btn-mic');
  b.classList.add('attivo');
  try {
    const t = await ascolta();
    if (t) await invia(t, true);
    else mostra('Non ho sentito niente.');
  } catch (e) {
    mostra(/not-allowed|Permission|NotAllowed/i.test(e.message) ? 'Microfono non permesso: consentilo nelle impostazioni del browser.' : 'Microfono: ' + e.message, true);
    umore('rosso', 2500);
  } finally { b.classList.remove('attivo'); occupato = false; }
});

// tasto blu: conversazione a voce continua (come la modalita' vocale di ChatGPT)
let modoVoce = false;
function fermaModoVoce() {
  modoVoce = false;
  $('#btn-voce').classList.remove('attivo');
  if (fermaAscolto) fermaAscolto();
  zittisci();
}
$('#btn-voce').addEventListener('click', async () => {
  if (modoVoce) { fermaModoVoce(); mostra('Conversazione a voce chiusa.'); return; }
  modoVoce = true;
  $('#btn-voce').classList.add('attivo');
  let vuote = 0;
  await parla('Dimmi.');
  while (modoVoce) {
    let t = '';
    try { t = await ascolta(); } catch (e) { mostra('Microfono: ' + e.message, true); break; }
    if (!modoVoce) break;
    if (!t) { if (++vuote >= 2) { mostra('Non sento niente: chiudo.'); break; } continue; }
    vuote = 0;
    if (/^(basta|grazie|stop|fine|chiudi)\b/i.test(t)) { mostra(t); await parla('Va bene.'); break; }
    await invia(t, true);
  }
  occupato = false;
  fermaModoVoce();
});

// tasto +: foto o video (anche scattati al momento)
$('#btn-allega').addEventListener('click', () => $('#file').click());
$('#file').addEventListener('change', (e) => {
  allegato = e.target.files[0] || null;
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
    allegato = null; campo.value = ''; campo.placeholder = 'Scrivi a Jarvis'; $('#file').value = '';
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
// AVVIO
// =========================================================================
async function controllaServer() {
  const p = $('#punto-rete');
  try {
    const pr = await api('/api/profilo');
    p.className = 'punto ok';
    if (pr.voce_server === false) voceServer = false;
    return pr;
  } catch { p.className = 'punto ko'; return null; }
}

(async () => {
  umoreBase = memoria.leggi('jarvis_r1_occhi') || 'normale';
  if (!UMORI.includes(umoreBase)) umoreBase = 'normale';
  umore(umoreBase);
  const pr = await controllaServer();
  const ora = new Date().getHours();
  const saluto = ora < 13 ? 'Buongiorno' : ora < 18 ? 'Buon pomeriggio' : 'Buonasera';
  mostra(pr ? `${saluto}, ${pr.nome || 'Riccardo'}.` : 'Server non raggiungibile.', !pr);
  if (!pr) umore('rosso', 3000);
  setInterval(controllaServer, 30000);
})();
