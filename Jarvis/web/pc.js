/* JV per PC: usa la stessa logica della versione Rabbit R1 (r1.js, r1_meme.js, r1_giochi.js: non modificati)
 * e cambia solo come si mostrano le cose: JV sempre visibile da un lato, la chat (come Claude) dall'altro. */
'use strict';

const chatBox = document.getElementById('chat');
const vuota = document.getElementById('chat-vuota');
let ultimaRispostaServer = null;

function scorriChat() { chatBox.scrollTop = chatBox.scrollHeight; }
function togliVuota() { if (vuota) vuota.hidden = true; }

function aggiungiMio(testo, immagine) {
  togliVuota();
  const bolla = el('div', { class: 'bolla', title: 'Clic per modificare e rimandare' }, testo, immagine ? el('img', { src: immagine, alt: 'Foto mandata a JV' }) : null);
  bolla.addEventListener('click', () => { campo.value = testo.replace(/^📷 /, ''); aggiornaBarra(); campo.focus(); });
  chatBox.append(el('div', { class: 'm-io' }, bolla));
  scorriChat();
}

const ICONE_FILE = { pdf: 'PDF', docx: 'DOC', xlsx: 'XLS', txt: 'TXT', csv: 'CSV', json: 'JSON', html: 'HTML', py: 'PY', md: 'MD' };
function aggiungiJV(testo, errore = false, file = null, domanda = '') {
  togliVuota();
  const corpo = el('div', { class: 'corpo' }, el('div', { class: 'testo' }, testo));
  if (file && file.immagine) corpo.append(el('a', { href: file.url, target: '_blank' }, el('img', { class: 'immagine-creata', src: file.url, alt: file.nome })));
  else if (file) {
    corpo.append(el('a', { class: 'file-creato', href: file.url, download: file.nome },
      el('span', { class: 'ico' }, ICONE_FILE[file.tipo] || file.tipo.toUpperCase().slice(0, 4)),
      el('span', {}, el('b', {}, file.nome), el('small', {}, `${Math.max(1, Math.round(file.byte / 1024))} KB · clic per scaricare`))));
  }
  const azioni = el('div', { class: 'azioni' });
  const copia = el('button', { onclick: async () => {
    try { await navigator.clipboard.writeText(testo); copia.textContent = 'Copiato ✓'; } catch { copia.textContent = 'Non copiato'; }
    setTimeout(() => { copia.textContent = 'Copia'; }, 1500);
  } }, 'Copia');
  azioni.append(copia);
  if (domanda) azioni.append(el('button', { onclick: () => invia(domanda, false) }, 'Riprova'));
  corpo.append(azioni);
  chatBox.append(el('div', { class: 'm-jv' + (errore ? ' errore' : '') }, el('div', { class: 'avatar' }, el('i'), el('i')), corpo));
  scorriChat();
}

// ---- si aggancia alla logica di JV senza cambiarla ----
const apiDiJV = api;
api = async function (url, dati, grezzo) {
  if (url === '/api/comando' && dati && !grezzo) { aggiungiMio(ultimaDomanda || dati.testo); ultimaRispostaServer = null; }
  if (url === '/api/foto/analizza' && dati) {
    aggiungiMio(dati.azione === 'domanda' ? '📷 ' + dati.testo : ({ scritta: '📷 Leggi la scritta', esercizio: '📷 Risolvi l\'esercizio', descrivi: '📷 Cos\'è?' }[dati.azione] || '📷 Foto'), dati.immagine);
    ultimaRispostaServer = null;
  }
  const r = await apiDiJV(url, dati, grezzo);
  if (url === '/api/comando' || url === '/api/foto/analizza') ultimaRispostaServer = r;
  return r;
};
// la risposta va nella chat; sotto JV resta una frase corta
mostraRisposta = function (domanda, testo, errore) {
  const r = ultimaRispostaServer;
  ultimaRispostaServer = null;
  aggiungiJV(testo, errore, r && r.file, domanda);
  if (r && Array.isArray(r.altri_file)) r.altri_file.forEach((f) => aggiungiJV('📎 ' + (f.titolo || f.nome), false, f, ''));
  const breve = testo.length > 140 || /\n/.test(testo) ? (testo.split(/(?<=[.!?])\s|\n/)[0].slice(0, 120) + ' …') : testo;
  mostra(breve, errore);
};
apriChiamata = function () {}; // su PC JV non si rimpicciolisce mai
const memeLocaleDiJV = memeLocale;
memeLocale = async function (testo, aVoce) {
  const prima = document.querySelectorAll('.m-jv').length;
  const gestito = await memeLocaleDiJV(testo, aVoce);
  if (gestito && document.querySelectorAll('.m-jv').length === prima) { aggiungiMio(testo); aggiungiJV(didascalia.textContent); }
  return gestito;
};

// ---- conversazioni: si aprono direttamente nella chat ----
async function caricaInChat(id) {
  try {
    const c = await api('/api/conversazioni/' + encodeURIComponent(id));
    chatBox.querySelectorAll('.m-io, .m-jv').forEach((x) => x.remove());
    let domanda = '';
    for (const m of c.messaggi) {
      if (m.ruolo === 'io') { domanda = m.testo; aggiungiMio(m.testo); } else aggiungiJV(m.testo, m.esito === 'errore' || m.esito === 'errore_utente', null, domanda);
    }
    idConversazione = c.id; memoria.scrivi('jarvis_r1_conv', c.id);
    mostraSuggerimenti(false);
  } catch { /* conversazione sparita */ }
}
apriConversazione = async function (id) { $('#menu').hidden = true; sfondo(false); await caricaInChat(id); };
$('#btn-nuova').addEventListener('click', () => {
  chatBox.querySelectorAll('.m-io, .m-jv').forEach((x) => x.remove());
  if (vuota) vuota.hidden = false;
  sfondo(false);
});

// ---- sposta JV a destra o a sinistra ----
function applicaLato() { app.classList.toggle('destra', prefLocali.lato === 'destra'); }
$('#btn-scambia').addEventListener('click', () => {
  prefLocali.lato = prefLocali.lato === 'destra' ? 'sinistra' : 'destra';
  salvaLocali(); applicaLato(); segnaScelte(); suono('clic');
});

// ---- impostazioni: quelle del R1 + quelle del PC ----
const sezionePC = el('div', {},
  el('h3', {}, 'Computer'),
  el('div', { class: 'opzione' }, el('span', {}, 'JV sta a'), el('div', { class: 'scelte', 'data-locale': 'lato' },
    el('button', { 'data-v': 'sinistra' }, 'Sinistra'), el('button', { 'data-v': 'destra' }, 'Destra'))),
  el('div', { class: 'opzione' }, el('span', {}, '"Jarvis attivazione"'), el('div', { class: 'scelte', 'data-locale': 'ascolto' },
    el('button', { 'data-v': 'spento' }, 'Spento'), el('button', { 'data-v': 'acceso' }, 'Sempre in ascolto'))),
  el('p', { class: 'nota-imp' }, 'Con l\'ascolto acceso, dici "Jarvis attivazione" e JV ti ascolta (Chrome o Edge, pagina aperta). Il riconoscimento vocale del browser manda l\'audio ai server di Google/Microsoft.'),
  el('a', { class: 'nuova link-pannello', href: '/whatsapp-qr', target: '_blank' }, '🟢 Collega WhatsApp (QR code)'),
  el('a', { class: 'nuova link-pannello', href: '/pannello' }, '🧰 Pannello avanzato: collegare WhatsApp (QR), Teams, Google, Msi, GitHub, compiti, documenti'),
  el('a', { class: 'nuova link-pannello', href: '/r1' }, '📱 Apri la versione per Rabbit R1'));
document.querySelector('#impostazioni .imp-corpo').prepend(sezionePC);
$('#impostazioni').addEventListener('click', (e) => {
  const g = e.target.closest('.scelte');
  if (!g) return;
  if (g.dataset.locale === 'lato') applicaLato();
  if (g.dataset.locale === 'ascolto') impostaAttivazione(prefLocali.ascolto === 'acceso');
});
$('#btn-apri-imp').addEventListener('click', () => { $('#btn-impostazioni').click(); sfondo(true); });

// sfondo scuro dietro le finestre e chiusura con Esc
const velo = el('div', { class: 'sfondo-modale', hidden: true });
document.body.append(velo);
function sfondo(si) { if (velo.hidden === si) velo.hidden = !si; } // solo se cambia (niente cicli con l'osservatore)
velo.addEventListener('click', () => { ['#menu', '#impostazioni', '#storico', '#giochi', '#wa-vista', '#idee-vista', '#galleria-vista', '#proposte-vista', '#archivio-vista'].forEach((s) => { if (s === '#giochi') { if (!$('#giochi').hidden) chiudiGiochi(); } else $(s).hidden = true; }); sfondo(false); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') velo.click(); });
const FINESTRE = ['#menu', '#impostazioni', '#storico', '#giochi', '#wa-vista', '#idee-vista', '#galleria-vista', '#proposte-vista', '#archivio-vista', '#spotify-vista'];
const osservatore = new MutationObserver(() => sfondo(FINESTRE.some((x) => !$(x).hidden)));
FINESTRE.forEach((x) => osservatore.observe($(x), { attributes: true, attributeFilter: ['hidden'] }));

// ---- "Jarvis attivazione" sempre in ascolto (come Alexa) ----
let ascoltoContinuo = null;
function impostaAttivazione(acceso) {
  if (ascoltoContinuo) { const r = ascoltoContinuo; ascoltoContinuo = null; r.onend = null; try { r.abort(); } catch { /* */ } }
  if (!acceso || !Riconoscitore) return;
  const r = new Riconoscitore();
  r.lang = 'it-IT'; r.continuous = true; r.interimResults = false;
  r.onresult = (ev) => {
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const t = ev.results[i][0].transcript.toLowerCase();
      if (ev.results[i].isFinal && /\b(jarvis|giarvis|jervis|travis|jv)\b.*\battiva/.test(t) && !parlando && !fermaAscolto) {
        impostaAttivazione(false);
        suono('sveglia'); sveglia();
        $('#btn-mic').click();
        setTimeout(() => impostaAttivazione(prefLocali.ascolto === 'acceso'), 9000);
        return;
      }
    }
  };
  r.onend = () => { if (ascoltoContinuo === r) setTimeout(() => { if (ascoltoContinuo === r) try { r.start(); } catch { /* */ } }, 400); };
  try { r.start(); ascoltoContinuo = r; } catch { /* microfono non disponibile */ }
}

// ---- avvio ----
(async () => {
  prefLocali.lato = prefLocali.lato || 'sinistra';
  prefLocali.ascolto = prefLocali.ascolto || 'spento';
  applicaLato();
  if (idConversazione) await caricaInChat(idConversazione);
  if (prefLocali.ascolto === 'acceso') impostaAttivazione(true);
  campo.focus();
})();

// avvisi di JV (compiti fatti, calendario): nella chat, con il file scaricabile
mostraAnnuncio = function (a) {
  aggiungiJV(a.testo, false, a.file || null, '');
  mostra(a.testo.split('\n')[0].slice(0, 120));
  if (a.sondaggio) mostraSondaggio(a.sondaggio);
  if (a.proposta) mostraAzioni([{ testo: '🤖 Vedi la proposta di Claude', proposta: a.proposta.id }]);
  if (a.riavvio) chiediRiavvio();
  if (a.ricarica) mostraAzioni([{ testo: '🔄 Ricarica adesso', ricarica: true }]);
};

// foto ricevute su WhatsApp: nella chat, come immagini
mostraImmagini = function (lista) {
  lista.forEach((f) => aggiungiJV('📷 ' + f.nome + (f.didascalia ? ': ' + f.didascalia : ''), false, { ...f, immagine: true }, ''));
};

// vocali WhatsApp: nella chat, con il lettore
mostraAudio = function (lista) {
  lista.forEach((f) => {
    aggiungiJV(f.nome || '🎤 Vocale');
    const corpi = document.querySelectorAll('.m-jv .corpo');
    corpi[corpi.length - 1].append(lettoreAudio({ nome: '', url: f.url }));
  });
};
