/*
 * JARVIS - Servizio WhatsApp
 *
 * - Collega il tuo WhatsApp (come WhatsApp Web).
 * - Registra i messaggi in arrivo, tranne quelli delle chat ESCLUSE.
 * - Segreteria: risponde in automatico SOLO alle chat che scegli tu
 *   (o a tutte, o a nessuna: si decide dal pannello di Jarvis).
 * - Offre a Jarvis (server.py) le funzioni: elenco chat, lettura, risposta,
 *   inoltro, voto nei sondaggi, impostazioni.
 *
 * Ascolta SOLO su 127.0.0.1 (non raggiungibile da altri computer).
 *
 * ATTENZIONE: libreria NON ufficiale. Viola i termini di servizio di WhatsApp:
 * il numero puo' essere sospeso.
 */

const fs = require('fs');
const http = require('http');
const path = require('path');
const QRCode = require('qrcode');
const qrcodeTerminal = require('qrcode-terminal');
const { Client, LocalAuth, MessageMedia } = require('whatsapp-web.js');

// ----------------------------- IMPOSTAZIONI -----------------------------
const PORTA = 3010;
const NOME = 'Riccardo';
const MESSAGGIO_ASSENZA =
  `${NOME} non è al momento raggiungibile, cosa volevi dirgli? ` +
  'Scrivi il tuo messaggio (anche più messaggi o vocali) e poi invia 1 per finire il messaggio.';
const MESSAGGIO_CHIAMATA =
  `Ciao, sono Jarvis, l'assistente di ${NOME}. ${NOME} non può rispondere alla chiamata. ` +
  'Cosa volevi dirgli? Scrivi il tuo messaggio e poi invia 1 per finire il messaggio.';
const MESSAGGIO_FINE = `Grazie, messaggio registrato. Lo riferirò a ${NOME} appena possibile.`;
const TASTO_FINE = '1';
const MINUTI_INATTIVITA = 15;
const ORE_SENZA_NUOVO_AVVISO = 3;
const MAX_MESSAGGI_IN_ARCHIVIO = 3000;
// ------------------------------------------------------------------------

const CARTELLA_DATI = path.join(__dirname, '..', 'dati');
const CARTELLA_VOCALI = path.join(CARTELLA_DATI, 'vocali');
const FILE_SEGRETERIA = path.join(CARTELLA_DATI, 'messaggi_whatsapp.json');
const FILE_ARCHIVIO = path.join(CARTELLA_DATI, 'whatsapp_archivio.json');
const FILE_IMPOSTAZIONI = path.join(CARTELLA_DATI, 'impostazioni_whatsapp.json');
fs.mkdirSync(CARTELLA_VOCALI, { recursive: true });

const ora = () => new Date().toISOString();
const log = (t) => console.log(`[${new Date().toLocaleString('it-IT')}] ${t}`);

function leggiJson(file, predefinito) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return predefinito;
  }
}

function scriviJson(file, dati) {
  const tmp = file + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(dati, null, 2), 'utf8');
  fs.renameSync(tmp, file);
}

// risposta_automatica: "scelte" (solo chat_risposta_auto), "tutti" (tutte le private), "nessuno"
let impostazioni = Object.assign(
  // sondaggi_auto: nei gruppi indicati JV vota da solo appena arriva un sondaggio ("ultimo_giorno" o "ultima")
  { escluse: [], risposta_automatica: 'scelte', chat_risposta_auto: [], sondaggi_auto: [{ gruppo: '5AM', scelta: 'ultimo_giorno' }], gruppo_jarvis: 'Jarvis' },
  leggiJson(FILE_IMPOSTAZIONI, {}),
);
let segreteria = leggiJson(FILE_SEGRETERIA, []);
let archivio = leggiJson(FILE_ARCHIVIO, []);

const salvaSegreteria = () => scriviJson(FILE_SEGRETERIA, segreteria);
const salvaArchivio = () => {
  if (archivio.length > MAX_MESSAGGI_IN_ARCHIVIO) archivio = archivio.slice(-MAX_MESSAGGI_IN_ARCHIVIO);
  scriviJson(FILE_ARCHIVIO, archivio);
};

const eGruppo = (id) => id.endsWith('@g.us');
const eDaIgnorare = (id) =>
  id === 'status@broadcast' || id.endsWith('@broadcast') || id.endsWith('@newsletter');
const eEsclusa = (id) => impostazioni.escluse.includes(id);

function rispostaAutoAttiva(chatId) {
  if (eGruppo(chatId) || eEsclusa(chatId)) return false;
  if (impostazioni.risposta_automatica === 'tutti') return true;
  if (impostazioni.risposta_automatica === 'scelte') return impostazioni.chat_risposta_auto.includes(chatId);
  return false;
}

// ------------------------------- WHATSAPP -------------------------------
let qrAttuale = null;
let pronto = false;

// Browser: quello scaricato da npm install; se manca, Chrome o Edge gia' installati su Windows.
function browserDiSistema() {
  const candidati = [
    process.env.PROGRAMFILES && path.join(process.env.PROGRAMFILES, 'Google', 'Chrome', 'Application', 'chrome.exe'),
    process.env['PROGRAMFILES(X86)'] && path.join(process.env['PROGRAMFILES(X86)'], 'Google', 'Chrome', 'Application', 'chrome.exe'),
    process.env.LOCALAPPDATA && path.join(process.env.LOCALAPPDATA, 'Google', 'Chrome', 'Application', 'chrome.exe'),
    process.env['PROGRAMFILES(X86)'] && path.join(process.env['PROGRAMFILES(X86)'], 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    process.env.PROGRAMFILES && path.join(process.env.PROGRAMFILES, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
  ].filter(Boolean);
  return candidati.find((f) => fs.existsSync(f));
}
let opzioniBrowser = { headless: true, args: ['--no-sandbox'] };
try {
  const interno = require('puppeteer').executablePath();
  if (!interno || !fs.existsSync(interno)) throw new Error('browser interno assente');
} catch {
  const sistema = browserDiSistema();
  if (sistema) {
    log('Browser interno non trovato: uso ' + sistema);
    opzioniBrowser = { ...opzioniBrowser, executablePath: sistema };
  }
}

const client = new Client({
  authStrategy: new LocalAuth({ dataPath: path.join(__dirname, 'sessione') }),
  puppeteer: opzioniBrowser,
});
client.on('loading_screen', (perc) => log(`Caricamento WhatsApp: ${perc}%`));
client.on('authenticated', () => log('Accesso riuscito, sincronizzazione in corso...'));

// Il QR viene mostrato in 3 posti: in questa finestra, nel pannello (Impostazioni o
// http://localhost:8080/whatsapp-qr) e come immagine dati/whatsapp_qr.png (aperta da sola su Windows).
const FILE_QR = path.join(CARTELLA_DATI, 'whatsapp_qr.png');
let erroreAvvio = '';
let qrAperto = false;
client.on('qr', async (qr) => {
  qrAttuale = qr;
  pronto = false;
  erroreAvvio = '';
  console.log('\nInquadra il QR (anche dal pannello di Jarvis: Impostazioni, oppure http://localhost:8080/whatsapp-qr):');
  console.log('WhatsApp > Impostazioni > Dispositivi collegati > Collega un dispositivo\n');
  qrcodeTerminal.generate(qr, { small: true });
  try {
    await QRCode.toFile(FILE_QR, qr, { width: 420, margin: 3 });
    console.log('Il QR e\' anche qui come immagine: ' + FILE_QR + ' (si aggiorna da solo ogni ~20 secondi)');
    if (process.platform === 'win32' && !qrAperto) { // la prima volta lo apre a schermo
      qrAperto = true;
      require('child_process').exec(`start "" "${FILE_QR}"`);
    }
  } catch (e) { log('QR come immagine non salvato: ' + e.message); }
});
client.on('ready', () => {
  qrAttuale = null;
  try { fs.unlinkSync(FILE_QR); } catch { /* gia' tolto */ }
  pronto = true;
  log('WhatsApp collegato. Servizio ATTIVO: lascia aperta questa finestra.');
});
client.on('auth_failure', (m) => log('Accesso non riuscito: ' + m));
client.on('disconnected', (m) => {
  log('WhatsApp disconnesso: ' + m);
  process.exit(1); // il file .bat lo riavvia
});

async function nomeDi(id) {
  try {
    const c = await client.getContactById(id);
    return c.name || c.pushname || c.number || id;
  } catch {
    return id;
  }
}

async function salvaVocale(msg) {
  try {
    const media = await msg.downloadMedia();
    if (media && media.data) {
      const nome = `${Date.now()}_${msg.id.id}.ogg`;
      fs.writeFileSync(path.join(CARTELLA_VOCALI, nome), Buffer.from(media.data, 'base64'));
      return nome;
    }
  } catch (e) {
    log('Vocale non scaricabile: ' + e.message);
  }
  return null;
}

const ETICHETTE = {
  image: 'Foto', video: 'Video', document: 'Documento', sticker: 'Sticker',
  location: 'Posizione', vcard: 'Contatto', ptt: 'Vocale', audio: 'Audio',
  ciphertext: 'Messaggio non ancora arrivato: aprilo sul telefono', revoked: 'Messaggio eliminato', gif: 'GIF',
};

function descriviTesto(msg) {
  if (msg.type === 'chat') return msg.body;
  if (msg.type === 'poll_creation') return `[Sondaggio] ${msg.pollName || msg.body}`;
  const e = ETICHETTE[msg.type] || msg.type;
  return msg.body ? `[${e}] ${msg.body}` : `[${e}]`;
}

function sondaggioDi(msg) {
  if (msg.type !== 'poll_creation') return null;
  return {
    domanda: msg.pollName || msg.body,
    opzioni: (msg.pollOptions || []).map((o) => o.name),
    multipla: Boolean(msg.allowMultipleAnswers),
  };
}

// ---- Segreteria ----
const registrazioneAperta = (chatId) =>
  segreteria.find((r) => r.chat === chatId && r.stato === 'in corso');

function ultimoAvviso(chatId) {
  const l = segreteria.filter((r) => r.chat === chatId && r.avviso_inviato);
  return l.length ? new Date(l[l.length - 1].inizio) : null;
}

function chiudi(reg, motivo) {
  reg.stato = 'completato';
  reg.fine = ora();
  reg.chiuso_con = motivo;
  salvaSegreteria();
  log(`Segreteria: messaggio di ${reg.contatto} chiuso (${motivo}).`);
}

async function gestisciSegreteria(msg, nomeContatto, contenuto) {
  const testo = (msg.body || '').trim();
  let reg = registrazioneAperta(msg.from);

  if (reg && msg.type === 'chat' && testo === TASTO_FINE) {
    chiudi(reg, 'tasto 1');
    await client.sendMessage(msg.from, MESSAGGIO_FINE);
    return;
  }
  if (!reg) {
    const ultimo = ultimoAvviso(msg.from);
    const avvisa = !ultimo || Date.now() - ultimo.getTime() > ORE_SENZA_NUOVO_AVVISO * 3600e3;
    if (msg.type === 'chat' && testo === TASTO_FINE && !avvisa) return;
    reg = {
      id: `${Date.now()}_${msg.id.id}`,
      chat: msg.from,
      contatto: nomeContatto,
      inizio: ora(),
      ultimo_messaggio: ora(),
      fine: null,
      stato: 'in corso',
      chiuso_con: null,
      avviso_inviato: avvisa,
      origine: 'messaggio',
      contenuti: [],
    };
    segreteria.push(reg);
    if (avvisa) await client.sendMessage(msg.from, MESSAGGIO_ASSENZA);
  }
  reg.contenuti.push({ ora: ora(), contenuto });
  reg.ultimo_messaggio = ora();
  salvaSegreteria();
}

// ---------------- voto automatico nei sondaggi (es. gruppo 5AM: sempre l'ultimo giorno) ----------------
const GIORNI_SETT = ['domenica', 'lunedi', 'martedi', 'mercoledi', 'giovedi', 'venerdi', 'sabato'];
const MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre'];
function dataDiOpzione(testo, oggi = new Date()) {
  const t = testo.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const base = new Date(oggi.getFullYear(), oggi.getMonth(), oggi.getDate());
  let m = t.match(/\b(\d{1,2})\s*[\/.-]\s*(\d{1,2})(?:\s*[\/.-]\s*(\d{2,4}))?\b/);
  if (m) {
    let anno = m[3] ? Number(m[3].length === 2 ? '20' + m[3] : m[3]) : base.getFullYear();
    let d = new Date(anno, Number(m[2]) - 1, Number(m[1]));
    if (!m[3] && d < base - 60 * 86400000) d = new Date(anno + 1, Number(m[2]) - 1, Number(m[1]));
    if (!isNaN(d)) return d;
  }
  m = t.match(new RegExp('\\b(\\d{1,2})\\s+(' + MESI.join('|') + ')'));
  if (m) {
    let d = new Date(base.getFullYear(), MESI.indexOf(m[2]), Number(m[1]));
    if (d < base - 60 * 86400000) d = new Date(base.getFullYear() + 1, MESI.indexOf(m[2]), Number(m[1]));
    return d;
  }
  if (/\bdopodomani\b/.test(t)) return new Date(base.getTime() + 2 * 86400000);
  if (/\bdomani\b/.test(t)) return new Date(base.getTime() + 86400000);
  if (/\boggi\b/.test(t)) return base;
  const g = GIORNI_SETT.findIndex((x) => new RegExp('\\b' + x.slice(0, 3) + '(' + x.slice(3) + ')?\\.?(?![a-z])').test(t));
  if (g >= 0) {
    let diff = (g - base.getDay() + 7) % 7;
    if (/prossim/.test(t)) diff += diff === 0 ? 7 : 0;
    return new Date(base.getTime() + diff * 86400000);
  }
  return null;
}
function sceltaSondaggio(opzioni, regola) {
  if (!opzioni.length) return null;
  if (regola === 'ultimo_giorno') {
    // con date vere (5/12, "5 dicembre") vince la piu' lontana; con solo i nomi dei giorni, l'ultimo dell'elenco
    const conData = opzioni.filter((o) => /\d/.test(o)).map((o) => ({ o, d: dataDiOpzione(o) })).filter((x) => x.d);
    if (conData.length) return conData.reduce((a, b) => (b.d >= a.d ? b : a)).o;
    const giorni = opzioni.filter((o) => dataDiOpzione(o));
    if (giorni.length) return giorni[giorni.length - 1];
  }
  return opzioni[opzioni.length - 1]; // altrimenti l'ultima opzione
}
async function votoAutomatico(msg, nomeChat) {
  let votoFatto = false;
  const regola = (impostazioni.sondaggi_auto || []).find((r) =>
    new RegExp('(^|[^a-z0-9])' + r.gruppo.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '([^a-z0-9]|$)', 'i').test(nomeChat || ''));
  if (!regola) return false;
  const opzioni = (msg.pollOptions || []).map((o) => o.name);
  const scelta = sceltaSondaggio(opzioni, regola.scelta);
  if (!scelta) return false;
  await msg.vote([scelta]);
  log(`Sondaggio in ${nomeChat}: votato "${scelta}"`);
  try { // registro delle azioni automatiche di JV (lo legge l'IA per rispondere a "hai votato?")
    fs.appendFileSync(path.join(CARTELLA_DATI, 'azioni_jv.jsonl'), JSON.stringify({ ora: new Date().toISOString(), tipo: 'whatsapp',
      dettaglio: `votato «${scelta}» nel sondaggio «${msg.pollName || msg.body}» del gruppo ${nomeChat}` }) + '\n');
  } catch { /* facoltativo */ }
  votoFatto = true;
  try {
    await client.sendMessage((await chatDiJarvis()),
      `🗳️ Sondaggio «${msg.pollName || msg.body}» nel gruppo ${nomeChat}: ho votato «${scelta}».`);
  } catch { /* avviso facoltativo */ }
  return votoFatto;
}

// dove Jarvis manda file e avvisi: il gruppo WhatsApp "Jarvis" (se esiste), altrimenti la chat "Tu"
let cacheGruppo = { id: null, ora: 0 };
async function chatDiJarvis() {
  const nome = String(impostazioni.gruppo_jarvis || 'Jarvis').trim().toLowerCase();
  if (cacheGruppo.id && Date.now() - cacheGruppo.ora < 10 * 60 * 1000) return cacheGruppo.id;
  try {
    const g = (await client.getChats()).find((c) => c.isGroup && (c.name || '').trim().toLowerCase() === nome);
    cacheGruppo = { id: g ? g.id._serialized : null, ora: Date.now() };
  } catch { cacheGruppo = { id: null, ora: Date.now() }; }
  return cacheGruppo.id || client.info.wid._serialized;
}

// sondaggi da proporre a Riccardo (li legge Jarvis: dati/sondaggi_in_attesa.json)
const FILE_SONDAGGI = path.join(CARTELLA_DATI, 'sondaggi_in_attesa.json');
function sondaggioDaProporre(msg, nomeChat, autore, gruppo) {
  try {
    const lista = leggiJson(FILE_SONDAGGI, []);
    lista.push({ id: msg.id._serialized, chat: msg.from, chat_nome: nomeChat, autore: gruppo ? autore : nomeChat,
      domanda: msg.pollName || msg.body, opzioni: (msg.pollOptions || []).map((o) => o.name),
      multipla: Boolean(msg.allowMultipleAnswers), ora: ora() });
    scriviJson(FILE_SONDAGGI, lista.slice(-30));
  } catch (e) { log('Sondaggio non salvato: ' + e.message); }
}

client.on('message', async (msg) => {
  try {
    if (msg.fromMe || eDaIgnorare(msg.from) || eEsclusa(msg.from)) return;

    const gruppo = eGruppo(msg.from);
    const nomeChat = gruppo ? (await msg.getChat()).name : await nomeDi(msg.from);
    const autore = gruppo ? await nomeDi(msg.author || msg.from) : nomeChat;

    let vocale = null;
    if (msg.hasMedia && (msg.type === 'ptt' || msg.type === 'audio')) vocale = await salvaVocale(msg);
    let foto = null;
    if (msg.hasMedia && ['image', 'sticker'].includes(msg.type)) foto = await fotoDaOggetto(msg); // subito: poi JV te la mostra

    archivio.push({
      id: msg.id._serialized,
      chat: msg.from,
      chat_nome: nomeChat,
      gruppo,
      autore,
      ora: ora(),
      tipo: msg.type,
      testo: descriviTesto(msg),
      vocale,
      foto,
      sondaggio: sondaggioDi(msg),
    });
    salvaArchivio();

    if (msg.type === 'poll_creation') {
      let votato = false;
      if (gruppo) {
        try { votato = await votoAutomatico(msg, nomeChat); } catch (e) { log('Voto automatico non riuscito: ' + e.message); }
      }
      // gli altri sondaggi: JV ti propone le risposte e vota quella che scegli tu
      if (!votato) sondaggioDaProporre(msg, nomeChat, autore, gruppo);
    }

    if (rispostaAutoAttiva(msg.from)) {
      const contenuto = vocale ? { vocale } : descriviTesto(msg);
      await gestisciSegreteria(msg, nomeChat, contenuto);
    }
  } catch (e) {
    log('Errore messaggio: ' + e.message);
  }
});

client.on('call', async (chiamata) => {
  try {
    if (chiamata.fromMe || chiamata.isGroup || !rispostaAutoAttiva(chiamata.from)) return;
    await chiamata.reject();
    if (!registrazioneAperta(chiamata.from)) {
      segreteria.push({
        id: `${Date.now()}_chiamata`,
        chat: chiamata.from,
        contatto: await nomeDi(chiamata.from),
        inizio: ora(),
        ultimo_messaggio: ora(),
        fine: null,
        stato: 'in corso',
        chiuso_con: null,
        avviso_inviato: true,
        origine: chiamata.isVideo ? 'videochiamata WhatsApp rifiutata' : 'chiamata WhatsApp rifiutata',
        contenuti: [],
      });
      salvaSegreteria();
    }
    await client.sendMessage(chiamata.from, MESSAGGIO_CHIAMATA);
    log('Chiamata WhatsApp rifiutata da ' + chiamata.from);
  } catch (e) {
    log('Errore chiamata: ' + e.message);
  }
});

setInterval(() => {
  const limite = Date.now() - MINUTI_INATTIVITA * 60e3;
  segreteria
    .filter((r) => r.stato === 'in corso' && new Date(r.ultimo_messaggio).getTime() < limite)
    .forEach((r) => chiudi(r, 'inattività'));
}, 60e3);

// --------------------------------- API ----------------------------------
function rispondi(res, codice, dati) {
  res.writeHead(codice, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(dati));
}

function corpo(req) {
  return new Promise((ok, ko) => {
    let d = '';
    req.on('data', (c) => {
      d += c;
      if (d.length > 1e6) req.destroy();
    });
    req.on('end', () => {
      try {
        ok(d ? JSON.parse(d) : {});
      } catch (e) {
        ko(e);
      }
    });
  });
}

// vocali e audio: se non erano stati salvati all'arrivo, li scarico quando li chiedi (per ascoltarli su JV)
async function vocaleDaOggetto(m) {
  if (!m || !m.hasMedia || !['ptt', 'audio'].includes(m.type)) return null;
  const base = nomeFoto(m.id._serialized);
  const gia = fs.readdirSync(CARTELLA_VOCALI).find((n) => n.startsWith(base + '.'));
  if (gia) return gia;
  try {
    const media = await m.downloadMedia();
    if (!media || !media.data) return null;
    const est = /mpeg|mp3/.test(media.mimetype || '') ? 'mp3' : /mp4|m4a|aac/.test(media.mimetype || '') ? 'm4a' : 'ogg';
    const nome = `${base}.${est}`;
    fs.writeFileSync(path.join(CARTELLA_VOCALI, nome), Buffer.from(media.data, 'base64'));
    return nome;
  } catch (e) { log('Vocale non scaricabile: ' + e.message); return null; }
}

async function serializzaMessaggio(m, conFoto = false) {
  const salvato = archivio.find((a) => a.id === m.id._serialized);
  let vocale = salvato?.vocale || null;
  if (!vocale && conFoto && ['ptt', 'audio'].includes(m.type)) vocale = await vocaleDaOggetto(m);
  let foto = ['image', 'sticker'].includes(m.type) ? (salvato?.foto || fotoGiaSalvata(m.id._serialized)) : null;
  if (!foto && conFoto && ['image', 'sticker'].includes(m.type)) foto = await fotoDaOggetto(m);
  return {
    id: m.id._serialized,
    da_me: m.fromMe,
    autore: m.fromMe ? 'Tu' : salvato?.autore || (m.author ? await nomeDi(m.author) : null),
    ora: new Date(m.timestamp * 1000).toISOString(),
    tipo: m.type,
    testo: descriviTesto(m),
    vocale,
    sondaggio: sondaggioDi(m),
    ha_media: Boolean(m.hasMedia),
    foto: foto || null,
  };
}

// foto dei messaggi: scaricate solo quando servono (quando chiedi i messaggi a JV) e tenute in dati/whatsapp_foto
const CARTELLA_FOTO = path.join(CARTELLA_DATI, 'whatsapp_foto');
const ESTENSIONI = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif' };
const nomeFoto = (id) => String(id).replace(/[^A-Za-z0-9]/g, '').slice(-40);
function fotoGiaSalvata(id) {
  fs.mkdirSync(CARTELLA_FOTO, { recursive: true });
  const base = nomeFoto(id);
  return fs.readdirSync(CARTELLA_FOTO).find((n) => n.startsWith(base + '.')) || null;
}
async function fotoDelMessaggio(id) {
  const gia = fotoGiaSalvata(id);
  if (gia) return gia;
  const m = await client.getMessageById(id);
  return m ? fotoDaOggetto(m) : null;
}
// scarica la foto partendo dal messaggio stesso (piu' affidabile che cercarlo per id)
async function fotoDaOggetto(m) {
  if (!m || !m.hasMedia || !['image', 'sticker'].includes(m.type)) return null;
  const gia = fotoGiaSalvata(m.id._serialized);
  if (gia) return gia;
  const base = nomeFoto(m.id._serialized);
  let media = null;
  try { media = await m.downloadMedia(); } catch (e) { log('Foto non scaricabile: ' + e.message); }
  if (!media || !media.data) return null;
  const est = ESTENSIONI[media.mimetype] || 'jpg';
  const dati = Buffer.from(media.data, 'base64');
  if (dati.length > 12 * 1024 * 1024) return null;
  const nome = `${base}.${est}`;
  fs.writeFileSync(path.join(CARTELLA_FOTO, nome), dati);
  return nome;
}

const rotte = {
  'GET /vocale': async (_b, q) => {
    const m = await client.getMessageById(q.get('msg'));
    return { file: m ? await vocaleDaOggetto(m) : null };
  },
  // riavvio chiesto da Jarvis dopo una proposta accettata (la finestra lo fa ripartire da sola)
  'POST /esci': async () => { setTimeout(() => process.exit(0), 500); return { ok: true }; },
  'GET /foto': async (_b, q) => ({ file: await fotoDelMessaggio(q.get('msg')) }),

  'GET /stato': async () => ({
    pronto,
    qr: qrAttuale ? await QRCode.toDataURL(qrAttuale, { width: 360, margin: 2 }) : null,
    errore: erroreAvvio || null,
  }),

  'GET /impostazioni': async () => impostazioni,

  'POST /impostazioni': async (b) => {
    const modi = ['scelte', 'tutti', 'nessuno'];
    if (Array.isArray(b.escluse)) impostazioni.escluse = b.escluse.map(String);
    if (Array.isArray(b.chat_risposta_auto)) impostazioni.chat_risposta_auto = b.chat_risposta_auto.map(String);
    if (modi.includes(b.risposta_automatica)) impostazioni.risposta_automatica = b.risposta_automatica;
    scriviJson(FILE_IMPOSTAZIONI, impostazioni);
    return impostazioni;
  },

  'GET /chat': async (_b, q) => {
    const tutte = await client.getChats();
    const mostraEscluse = q.get('escluse') === '1';
    return tutte
      .filter((c) => !eDaIgnorare(c.id._serialized))
      .filter((c) => mostraEscluse || !eEsclusa(c.id._serialized))
      .slice(0, Number(q.get('n')) || 60)
      .map((c) => ({
        id: c.id._serialized,
        nome: c.name || c.id.user,
        gruppo: c.isGroup,
        non_letti: c.unreadCount,
        ultimo: c.lastMessage ? descriviTesto(c.lastMessage) : '',
        ora: c.timestamp ? new Date(c.timestamp * 1000).toISOString() : null,
        esclusa: eEsclusa(c.id._serialized),
        risposta_auto: rispostaAutoAttiva(c.id._serialized),
      }));
  },

  'GET /messaggi': async (_b, q) => {
    const id = q.get('chat');
    if (eEsclusa(id)) throw new Error('Chat esclusa');
    const chat = await client.getChatById(id);
    const lista = await chat.fetchMessages({ limit: Math.min(Number(q.get('n')) || 40, 300) });
    const conFoto = q.get('foto') === '1';
    // le foto si scaricano solo per gli ultimi 30 messaggi (le piu' vecchie: quando scorri fin li')
    return Promise.all(lista.map((m, i) => serializzaMessaggio(m, conFoto && i >= lista.length - 30)));
  },

  'POST /invia': async (b) => {
    if (!b.chat || !b.testo) throw new Error('Servono chat e testo');
    const opzioni = b.cita ? { quotedMessageId: b.cita } : {};
    await client.sendMessage(b.chat, String(b.testo), opzioni);
    return { ok: true };
  },

  // Messaggio a se stessi (chat "Tu" di WhatsApp): usato per promemoria e riepilogo.
  // Foto/video della galleria di Jarvis (cartella dati/media) inviati in una chat.
  'POST /invia_media': async (b) => {
    if (!b.chat || !/^\d+\.[a-z0-9]+$/.test(b.file || '')) throw new Error('Servono chat e file validi');
    const percorso = path.join(CARTELLA_DATI, 'media', b.file);
    if (!fs.existsSync(percorso)) throw new Error('File non trovato');
    const media = MessageMedia.fromFilePath(percorso);
    const grande = fs.statSync(percorso).size > 16 * 1024 * 1024; // oltre 16 MB: come documento
    await client.sendMessage(b.chat, media, { caption: b.didascalia || '', sendMediaAsDocument: grande });
    return { ok: true, come_documento: grande };
  },

  // file creato da Jarvis (dati/creati: compiti in Word/PDF...) mandato nella chat "Tu"
  'POST /invia_file_a_me': async (b) => {
    const nome = path.basename(String(b.file || ''));
    const percorso = path.join(CARTELLA_DATI, 'creati', nome);
    if (!nome || !fs.existsSync(percorso)) throw new Error('File non trovato');
    const media = MessageMedia.fromFilePath(percorso);
    await client.sendMessage((await chatDiJarvis()), media, { caption: b.didascalia || '', sendMediaAsDocument: true });
    return { ok: true };
  },

  'POST /invia_a_me': async (b) => {
    if (!b.testo) throw new Error('Testo mancante');
    await client.sendMessage((await chatDiJarvis()), String(b.testo));
    return { ok: true };
  },

  'POST /inoltra': async (b) => {
    const m = await client.getMessageById(b.messaggio);
    if (!m) throw new Error('Messaggio non trovato');
    for (const dest of b.destinazioni || []) await m.forward(dest);
    return { ok: true, inoltrati: (b.destinazioni || []).length };
  },

  'POST /vota': async (b) => {
    const m = await client.getMessageById(b.messaggio);
    if (!m || m.type !== 'poll_creation') throw new Error('Sondaggio non trovato');
    const valide = (m.pollOptions || []).map((o) => o.name);
    const scelte = (b.opzioni || []).filter((o) => valide.includes(o));
    if (!scelte.length) throw new Error('Nessuna opzione valida');
    await m.vote(scelte);
    return { ok: true, votate: scelte };
  },

  'POST /letta': async (b) => {
    await client.sendSeen(b.chat);
    return { ok: true };
  },
};

http
  .createServer(async (req, res) => {
    const url = new URL(req.url, 'http://localhost');
    const rotta = rotte[`${req.method} ${url.pathname}`];
    if (!rotta) return rispondi(res, 404, { errore: 'Funzione inesistente' });
    if (url.pathname !== '/stato' && !pronto)
      return rispondi(res, 503, { errore: 'WhatsApp non ancora collegato' });
    try {
      const b = req.method === 'POST' ? await corpo(req) : {};
      rispondi(res, 200, await rotta(b, url.searchParams));
    } catch (e) {
      rispondi(res, 400, { errore: String(e.message || e) });
    }
  })
  .on('error', (e) => {
    if (e.code === 'EADDRINUSE') {
      log(`Il servizio WhatsApp e' gia' aperto in un'altra finestra (porta ${PORTA} occupata).`);
      log('Usa quella, oppure chiudi TUTTE le finestre JARVIS e riavvia avvia_server_jarvis.bat.');
    } else log('Errore del servizio: ' + e.message);
    setTimeout(() => process.exit(1), 15000);
  })
  .listen(PORTA, '127.0.0.1', () => log(`API WhatsApp su http://127.0.0.1:${PORTA}`));

log('Avvio del servizio WhatsApp (fino a 1-2 minuti la prima volta)...');
client.initialize().catch((e) => {
  log('ERRORE all\'avvio di WhatsApp: ' + (e && e.message ? e.message : e));
  const m = String(e && e.message);
  erroreAvvio = m;
  if (/Could not find|executable|Failed to launch|ENOENT/i.test(m)) {
    erroreAvvio = 'Browser mancante: rilancia installa_whatsapp.bat (serve spazio su disco) oppure installa Google Chrome.';
  } else if (/lock|already running|in use/i.test(m)) {
    erroreAvvio = 'Un altro servizio WhatsApp e\' gia\' aperto: chiudi tutte le finestre JARVIS e riavvia.';
  } else if (/ERR_INTERNET|ERR_NAME|ERR_CONNECTION|ERR_TUNNEL|net::/i.test(m)) {
    erroreAvvio = 'Non raggiungo web.whatsapp.com: controlla la connessione a internet.';
  }
  log('Causa probabile: ' + erroreAvvio);
  setTimeout(() => process.exit(1), 8000); // lascia il tempo al pannello di mostrarlo; il .bat lo riavvia
});
