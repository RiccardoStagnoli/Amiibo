/* JV - Facce da meme (disegnate da zero in stile JV, non le immagini originali).
 * Ogni meme: disegno SVG, frasi (anche citazioni di film famosi), suono e quando usarlo. */
'use strict';

const BIANCO = '#f4f6f8';
const NERO = '#141414';

const MEME = {
  // "This is Fine" (cane nella stanza in fiamme, fumetto di KC Green, 2013): tutto va a fuoco ma "va tutto bene"
  fine: {
    nome: 'Questo va bene',
    svg: `<g class="m-fiamme">
        <path d="M0 140 L0 112 Q8 88 16 106 Q22 78 34 104 Q42 74 52 108 Q60 86 68 110 L72 140Z" fill="#ff7a1a"/>
        <path d="M128 140 L132 110 Q140 84 150 106 Q158 72 170 104 Q178 80 186 102 Q194 86 200 100 L200 140Z" fill="#ff7a1a"/>
        <path d="M6 140 Q12 112 20 124 Q28 100 38 124 Q46 106 56 128 L60 140Z" fill="#ffd23a"/>
        <path d="M140 140 Q148 116 156 126 Q164 100 174 124 Q182 108 194 128 L196 140Z" fill="#ffd23a"/></g>
      <circle cx="74" cy="62" r="20" fill="${BIANCO}"/><circle cx="80" cy="64" r="9" fill="${NERO}"/>
      <circle cx="124" cy="60" r="22" fill="${BIANCO}"/><circle cx="131" cy="62" r="10" fill="${NERO}"/>
      <path d="M86 96 Q100 106 114 94" stroke="${BIANCO}" stroke-width="4" fill="none" stroke-linecap="round"/>
      <rect x="150" y="84" width="20" height="22" rx="3" fill="#f3c98b"/>
      <path d="M170 89 q9 0 9 7 q0 7 -9 7" stroke="#f3c98b" stroke-width="3.5" fill="none"/>
      <g class="m-fumetto"><rect x="108" y="6" width="88" height="26" rx="13" fill="${BIANCO}"/>
      <text x="152" y="24" font-size="12.5" text-anchor="middle" fill="${NERO}" font-family="'Comic Sans MS', 'Comic Neue', sans-serif">Va tutto bene</text></g>`,
    frasi: ['Va tutto bene.', 'Tutto sotto controllo. Più o meno.', 'Houston, abbiamo un problema. Ma va tutto bene.'],
    suono: 'dubbio',
  },
  // Criceto triste / "Hamster with big eyes" (TikTok 2023-24): occhioni lucidi, violino triste, "sono solo un piccolo..."
  criceto: {
    nome: 'Criceto triste',
    svg: `<g class="m-trema">
        <circle cx="68" cy="68" r="30" fill="#060606" stroke="#3a3a3a" stroke-width="2"/>
        <circle cx="132" cy="68" r="30" fill="#060606" stroke="#3a3a3a" stroke-width="2"/>
        <circle cx="57" cy="56" r="9" fill="#fff"/><circle cx="78" cy="82" r="4" fill="#fff" opacity=".8"/>
        <circle cx="121" cy="56" r="9" fill="#fff"/><circle cx="142" cy="82" r="4" fill="#fff" opacity=".8"/>
        <path d="M62 98 Q100 104 138 98" stroke="#8fd3ff" stroke-width="3" fill="none" opacity=".7"/></g>
      <path class="m-lacrima" d="M56 104 q-5 11 0 15 q5 -4 0 -15z" fill="#8fd3ff"/>
      <path class="m-lacrima m-ritardo" d="M144 104 q-5 11 0 15 q5 -4 0 -15z" fill="#8fd3ff"/>
      <path d="M94 116 q6 -5 12 0" stroke="#bbb" stroke-width="3" fill="none" stroke-linecap="round"/>
      <g transform="translate(168 22) rotate(18)"><path d="M0 0 L-17 -10 L-17 10Z M0 0 L17 -10 L17 10Z" fill="#ff9fd0"/><circle r="5" fill="#ff5fae"/></g>`,
    frasi: ['Sono solo un piccolo robot…', 'Perché sei così cattivo con me?', 'Ok. Vado a piangere in un angolo della RAM.'],
    suono: 'violino',
  },
  // Risata con i dentoni ("Smiling Buck Tooth Emoji", 2018, virale dal 2023): ridere di qualcosa di stupido
  risata: {
    nome: 'Risata con i dentoni',
    svg: `<g class="m-arcobaleno" fill="none" stroke-width="5">
        <path d="M10 70 A90 70 0 0 1 190 70" stroke="#ff4b4b"/><path d="M18 70 A82 62 0 0 1 182 70" stroke="#ffa53a"/>
        <path d="M26 70 A74 54 0 0 1 174 70" stroke="#ffe14a"/><path d="M34 70 A66 46 0 0 1 166 70" stroke="#4fd46a"/>
        <path d="M42 70 A58 38 0 0 1 158 70" stroke="#4aa8ff"/><path d="M50 70 A50 30 0 0 1 150 70" stroke="#9a6bff"/></g>
      <g class="m-salta">
        <path d="M52 56 q15 -18 30 0" stroke="${BIANCO}" stroke-width="6" fill="none" stroke-linecap="round"/>
        <path d="M118 56 q15 -18 30 0" stroke="${BIANCO}" stroke-width="6" fill="none" stroke-linecap="round"/>
        <path d="M62 72 Q100 146 138 72 Z" fill="#1d0f0f" stroke="${BIANCO}" stroke-width="4" stroke-linejoin="round"/>
        <rect x="88" y="73" width="11" height="17" rx="2" fill="#fff"/><rect x="101" y="73" width="11" height="17" rx="2" fill="#fff"/>
        <path d="M84 118 Q100 106 116 118 Q100 126 84 118Z" fill="#ff8a9a"/></g>`,
    frasi: ['Ahahahah! Scusa, non ce la faccio.', 'Ahahah. Questa la salvo nei ricordi.', 'Ahahah! Nemmeno Fantozzi.'],
    suono: 'risata',
  },
  // Faccia schifata in stile anime (sopracciglia aggrottate, smorfia): disgusto, rifiuto
  schifo: {
    nome: 'Faccia schifata',
    svg: `<g stroke="${BIANCO}" stroke-linecap="round" fill="none">
        <path d="M26 42 Q60 28 92 52" stroke-width="10"/><path d="M174 42 Q140 28 108 52" stroke-width="10"/>
        <path d="M38 60 L84 66" stroke-width="5"/><path d="M162 60 L116 66" stroke-width="5"/>
        <path d="M44 70 L74 72" stroke-width="3"/><path d="M156 70 L126 72" stroke-width="3"/>
        <path d="M96 40 L98 56 M104 40 L102 56" stroke-width="3"/>
        <path d="M101 64 L95 90 Q100 96 110 92" stroke-width="4"/></g>
      <path d="M68 114 Q100 100 132 114 Q100 122 68 114Z" fill="${BIANCO}"/>
      <path d="M84 132 Q100 126 116 132" stroke="${BIANCO}" stroke-width="5" fill="none" stroke-linecap="round"/>`,
    frasi: ['È una cagata pazzesca.', 'Che schifo. Ripigliati.', 'Ma anche no.'],
    suono: 'arrabbiato',
  },
  // Awesome Face (faccina gialla con il sorrisone, 2008): epico, vittoria
  epico: {
    nome: 'Awesome face',
    svg: `<circle cx="100" cy="74" r="66" fill="#f2c94c" stroke="${NERO}" stroke-width="4"/>
      <ellipse cx="72" cy="54" rx="17" ry="19" fill="#fff" stroke="${NERO}" stroke-width="3"/>
      <ellipse cx="128" cy="54" rx="17" ry="19" fill="#fff" stroke="${NERO}" stroke-width="3"/>
      <circle cx="78" cy="46" r="7" fill="${NERO}"/><circle cx="134" cy="46" r="7" fill="${NERO}"/>
      <path d="M50 80 H150 Q146 128 100 128 Q54 128 50 80Z" fill="#8a3a8c" stroke="${NERO}" stroke-width="4" stroke-linejoin="round"/>
      <path d="M78 127 Q100 104 122 127Z" fill="#f7a8ef"/>`,
    frasi: ['Epico.', 'Sono il re del mondo!', 'Io sono Iron Man. Più o meno.'],
    suono: 'felice',
  },
  // Faccia strizzata (reazione virale: occhi chiusi stretti e labbra arricciate): "che cringe"
  strizzata: {
    nome: 'Faccia strizzata',
    svg: `<g class="m-scuoti" stroke="${BIANCO}" stroke-linecap="round" stroke-linejoin="round" fill="none">
        <path d="M60 20 Q100 12 140 20" stroke-width="3"/><path d="M68 30 Q100 23 132 30" stroke-width="3"/>
        <path d="M44 46 L82 60 L44 72" stroke-width="7"/><path d="M156 46 L118 60 L156 72" stroke-width="7"/>
        <path d="M88 76 L94 84 M112 76 L106 84" stroke-width="3"/>
        <ellipse cx="100" cy="110" rx="20" ry="9" stroke-width="6"/></g>`,
    frasi: ['Mmmh… no.', 'Ma che hai scritto? Sembra una tastiera calpestata.', 'Cringe. Livello massimo.'],
    suono: 'dubbio',
  },
  // Sopracciglio alzato / "sus" (stile 🤨 ed eyebrow raise): sospetto
  sus: {
    nome: 'Sopracciglio sospetto',
    svg: `<g class="m-inclina">
        <path d="M40 30 Q64 12 90 30" stroke="${BIANCO}" stroke-width="7" fill="none" stroke-linecap="round"/>
        <path d="M110 48 L162 42" stroke="${BIANCO}" stroke-width="7" fill="none" stroke-linecap="round"/>
        <path d="M44 54 Q66 38 90 54 Q66 66 44 54Z" fill="${BIANCO}"/>
        <path d="M112 60 Q136 50 160 60 Q136 67 112 60Z" fill="${BIANCO}"/>
        <circle cx="80" cy="54" r="6" fill="${NERO}"/><circle cx="150" cy="60" r="4.5" fill="${NERO}"/>
        <path d="M78 110 Q110 114 136 96" stroke="${BIANCO}" stroke-width="5" fill="none" stroke-linecap="round"/></g>`,
    frasi: ['Mh. Sospetto.', 'Elementare, Watson. O forse no.', 'Non mi convinci.'],
    suono: 'dubbio',
  },
  // "???" (reazione confusa con i punti interrogativi intorno, 2014): non ho capito niente
  confuso: {
    nome: 'Punti interrogativi',
    svg: `<g class="m-inclina">
        <rect x="58" y="40" width="30" height="40" rx="8" fill="${BIANCO}"/><rect x="112" y="40" width="30" height="40" rx="8" fill="${BIANCO}"/>
        <path d="M70 104 Q100 122 130 102" stroke="${BIANCO}" stroke-width="5" fill="none" stroke-linecap="round"/></g>
      <g font-family="system-ui, sans-serif" font-weight="800" fill="${BIANCO}">
        <text class="m-dondola" x="8" y="118" font-size="24">???</text>
        <text class="m-dondola m-ritardo" x="148" y="34" font-size="24">???</text></g>`,
    frasi: ['???', 'Non ho capito niente. Ma con stile.', 'Io sono Groot.'],
    suono: 'dubbio',
  },

  // ---------------- seconda serie (dagli sticker) ----------------
  // Among Us: "riunione d'emergenza", qualcuno e' "sus" (sospetto di mentire)
  amongus: {
    nome: 'Riunione d\'emergenza',
    svg: `<rect class="m-lampeggia" x="0" y="0" width="200" height="140" rx="14" fill="#d92b2b"/>
      <g transform="translate(100 78)"><path d="M-34 52 V-14 Q-34 -46 0 -46 Q34 -46 34 -14 V52 H10 V34 H-10 V52Z" fill="#c51111" stroke="${NERO}" stroke-width="4"/>
      <rect x="-44" y="-12" width="12" height="36" rx="5" fill="#8a0c0c" stroke="${NERO}" stroke-width="3"/>
      <rect x="-12" y="-30" width="46" height="24" rx="12" fill="#9fd8ef" stroke="${NERO}" stroke-width="4"/>
      <rect x="0" y="-26" width="20" height="7" rx="3.5" fill="#fff" opacity=".8"/></g>
      <text x="100" y="22" font-size="15" font-weight="800" text-anchor="middle" fill="#fff" font-family="system-ui, sans-serif">EMERGENZA</text>`,
    frasi: ['Riunione d\'emergenza. Qualcuno qui è sus.', 'Sus. Molto sus.', 'Ti ho visto ventare. Ammettilo.'],
    suono: 'allarme', verso: 'Sus.',
  },
  // "Dramatic chipmunk" (marmotta che si gira, 2007): momento drammatico, dun dun duuun
  drammatico: {
    nome: 'Momento drammatico',
    svg: `<g class="m-zoom"><rect x="56" y="38" width="30" height="40" rx="8" fill="${BIANCO}"/><rect x="114" y="38" width="30" height="40" rx="8" fill="${BIANCO}"/>
      <circle cx="74" cy="60" r="8" fill="${NERO}"/><circle cx="132" cy="60" r="8" fill="${NERO}"/>
      <path d="M50 28 L90 36 M150 28 L110 36" stroke="${BIANCO}" stroke-width="6" stroke-linecap="round"/></g>
      <text x="100" y="124" font-size="20" font-weight="800" text-anchor="middle" fill="${BIANCO}" font-family="Georgia, serif" font-style="italic">dun dun duuun</text>`,
    frasi: ['Dun dun duuun.', 'Colpo di scena.', 'Momento drammatico.'],
    suono: 'drammatico',
  },
  // Sopracciglio alzato + "vine boom" (il colpo di basso dei video): "davvero?"
  boom: {
    nome: 'Sopracciglio + boom',
    svg: `<g class="m-boom"><path d="M44 30 Q66 6 92 26" stroke="${BIANCO}" stroke-width="8" fill="none" stroke-linecap="round"/>
      <path d="M110 44 L160 44" stroke="${BIANCO}" stroke-width="8" stroke-linecap="round"/>
      <rect x="54" y="40" width="32" height="42" rx="8" fill="${BIANCO}"/><rect x="118" y="54" width="32" height="26" rx="8" fill="${BIANCO}"/>
      <path d="M80 112 Q110 116 132 104" stroke="${BIANCO}" stroke-width="5" fill="none" stroke-linecap="round"/></g>`,
    frasi: ['Ah sì? Davvero?', 'Interessante. Molto interessante.', 'Ripetilo, se hai il coraggio.'],
    suono: 'vineboom',
  },
  // "Huh?" (il gatto con la bocca aperta che fa "huh"): confusione totale
  huh: {
    nome: 'Gatto Huh',
    svg: `<path d="M44 46 L58 6 L82 34 M156 46 L142 6 L118 34" fill="${BIANCO}" stroke="${BIANCO}" stroke-width="4" stroke-linejoin="round"/>
      <path d="M50 30 L58 14 L70 30 M150 30 L142 14 L130 30" fill="#ffb3c7"/>
      <circle cx="74" cy="62" r="13" fill="${BIANCO}"/><circle cx="126" cy="62" r="13" fill="${BIANCO}"/>
      <circle cx="74" cy="62" r="6" fill="${NERO}"/><circle cx="126" cy="62" r="6" fill="${NERO}"/>
      <path d="M96 80 L104 80 L100 86Z" fill="#ffb3c7"/>
      <ellipse class="m-huh" cx="100" cy="108" rx="14" ry="18" fill="#2a0f14" stroke="${BIANCO}" stroke-width="3"/>`,
    frasi: ['Huh?', 'Huh? Ripeti in una lingua umana.'],
    suono: 'huh', verso: 'Huh?',
  },
  // Spider-Man "No" (la posa con la scritta No): rifiuto secco
  no: {
    nome: 'No',
    svg: `<path d="M56 56 L88 64 M144 56 L112 64" stroke="${BIANCO}" stroke-width="8" stroke-linecap="round"/>
      <rect x="58" y="62" width="30" height="14" rx="6" fill="${BIANCO}"/><rect x="112" y="62" width="30" height="14" rx="6" fill="${BIANCO}"/>
      <g class="m-no"><path d="M150 96 l20 -22 m-20 22 l26 -8 m-26 8 l24 6" stroke="${BIANCO}" stroke-width="5" stroke-linecap="round"/></g>
      <text x="100" y="124" font-size="30" font-weight="800" text-anchor="middle" fill="${BIANCO}" font-family="system-ui, sans-serif">No</text>`,
    frasi: ['No.', 'No. Semplicemente no.'],
    suono: 'secco', verso: 'No.',
  },
  // Esultanza "Siuuu" (la celebrazione del calciatore): vittoria
  siuuu: {
    nome: 'Siuuu',
    svg: `<g class="m-salta"><path d="M56 56 q16 -20 32 0 M112 56 q16 -20 32 0" stroke="${BIANCO}" stroke-width="7" fill="none" stroke-linecap="round"/>
      <path d="M70 80 Q100 112 130 80Z" fill="${BIANCO}"/></g>
      <text class="m-zoom" x="100" y="130" font-size="26" font-weight="900" text-anchor="middle" fill="#ffd23a" font-family="system-ui, sans-serif" font-style="italic">SIUUU</text>`,
    frasi: ['Siuuu!', 'Missione compiuta. Siuuu!'],
    suono: 'siuuu', verso: 'Siuuuu!',
  },
  // Pingu "Noot noot" (il pinguino che fa il becco a trombetta): saluto
  noot: {
    nome: 'Noot noot',
    svg: `<rect x="56" y="34" width="28" height="36" rx="8" fill="${BIANCO}"/><rect x="116" y="34" width="28" height="36" rx="8" fill="${BIANCO}"/>
      <g class="m-noot"><path d="M76 86 Q100 78 124 86 L144 112 Q100 104 56 112Z" fill="#ff8a1f" stroke="${NERO}" stroke-width="3"/>
      <ellipse cx="100" cy="112" rx="44" ry="8" fill="#2a1408"/></g>
      <text x="168" y="40" font-size="13" font-weight="800" text-anchor="middle" fill="${BIANCO}" font-family="system-ui, sans-serif">noot</text>`,
    frasi: ['Noot noot!'],
    suono: 'noot', verso: 'Noot noot!',
  },
  // Pinguini di Madagascar: "Kowalski, analisi"
  kowalski: {
    nome: 'Kowalski, analisi',
    svg: `<rect x="56" y="36" width="30" height="40" rx="8" fill="${BIANCO}"/><rect x="114" y="36" width="30" height="40" rx="8" fill="${BIANCO}"/>
      <rect class="m-scansione" x="40" y="30" width="120" height="4" fill="#4ff3e6" opacity=".85"/>
      <g transform="translate(70 88)"><rect width="60" height="44" rx="4" fill="#c9a46b" stroke="${NERO}" stroke-width="3"/>
      <rect x="20" y="-5" width="20" height="9" rx="2" fill="#777"/>
      <path d="M8 14 H52 M8 24 H44 M8 34 H48" stroke="${NERO}" stroke-width="3"/></g>`,
    frasi: ['Kowalski, analisi.', 'Analisi in corso.'],
    suono: 'tastiera', verso: 'Kowalski, analisi.',
  },
  // "Oof" (il suono del personaggio a blocchi che cade): piccolo disastro
  oof: {
    nome: 'Oof',
    svg: `<g class="m-cade"><rect x="50" y="20" width="100" height="84" rx="10" fill="#f5cd30" stroke="${NERO}" stroke-width="4"/>
      <path d="M68 46 l14 14 m0 -14 l-14 14 M118 46 l14 14 m0 -14 l-14 14" stroke="${NERO}" stroke-width="6" stroke-linecap="round"/>
      <path d="M84 88 Q100 78 116 88" stroke="${NERO}" stroke-width="5" fill="none" stroke-linecap="round"/></g>
      <text x="100" y="132" font-size="22" font-weight="900" text-anchor="middle" fill="${BIANCO}" font-family="system-ui, sans-serif">OOF</text>`,
    frasi: ['Oof.', 'Oof. Qualcosa è caduto.'],
    suono: 'oof', verso: 'Oof.',
  },
  // "Ah shit, here we go again" (il protagonista di un famoso gioco di strada): di nuovo lo stesso errore
  ciRisiamo: {
    nome: 'Ci risiamo',
    svg: `<rect x="54" y="52" width="34" height="20" rx="8" fill="${BIANCO}"/><rect x="112" y="52" width="34" height="20" rx="8" fill="${BIANCO}"/>
      <path d="M50 46 L92 52 M150 46 L108 52" stroke="${BIANCO}" stroke-width="6" stroke-linecap="round"/>
      <path d="M78 104 Q100 96 122 104" stroke="${BIANCO}" stroke-width="5" fill="none" stroke-linecap="round"/>
      <text x="100" y="132" font-size="13" text-anchor="middle" fill="${BIANCO}" font-family="Georgia, serif" font-style="italic">ah merda, ci risiamo</text>`,
    frasi: ['Ah merda, ci risiamo.', 'Ci risiamo.'],
    suono: 'sospiro', verso: 'Ah merda, ci risiamo.',
  },
  // Gatto che urla: esasperazione massima
  urlo: {
    nome: 'Gatto che urla',
    svg: `<g class="m-scuoti"><path d="M46 44 L58 8 L80 34 M154 44 L142 8 L120 34" fill="${BIANCO}" stroke="${BIANCO}" stroke-width="4" stroke-linejoin="round"/>
      <path d="M56 50 L86 58 M144 50 L114 58" stroke="${BIANCO}" stroke-width="7" stroke-linecap="round"/>
      <path d="M62 82 Q100 150 138 82 Q100 70 62 82Z" fill="#2a0f14" stroke="${BIANCO}" stroke-width="4"/>
      <path d="M70 84 l6 12 l6 -10 M118 84 l6 10 l6 -12" fill="#fff"/></g>`,
    frasi: ['AAAAAAH!', 'Basta, sto urlando dentro. Anche fuori.'],
    suono: 'urlo',
  },
  // Occhiata di lato (chihuahua / "side eye"): "certo, come no"
  sideeye: {
    nome: 'Occhiata di lato',
    svg: `<path d="M52 52 Q72 40 92 52 Q72 62 52 52Z" fill="${BIANCO}"/><path d="M108 52 Q128 40 148 52 Q128 62 108 52Z" fill="${BIANCO}"/>
      <circle class="m-occhiata" cx="86" cy="52" r="5" fill="${NERO}"/><circle class="m-occhiata" cx="142" cy="52" r="5" fill="${NERO}"/>
      <path d="M52 42 L92 44 M108 44 L148 42" stroke="${BIANCO}" stroke-width="6" stroke-linecap="round"/>
      <path d="M84 104 H118" stroke="${BIANCO}" stroke-width="5" stroke-linecap="round"/>`,
    frasi: ['Certo. Come no.', 'Ah sì? Ti credo. Non ti credo.', 'Mh-mh.'],
    suono: 'dubbio',
  },
  // Gatto che balla "happy happy happy": musica
  gattoballa: {
    nome: 'Gatto che balla',
    svg: `<g class="m-balla"><path d="M52 44 L60 14 L78 36 M148 44 L140 14 L122 36" fill="${BIANCO}" stroke="${BIANCO}" stroke-width="4" stroke-linejoin="round"/>
      <path d="M60 64 q12 -14 24 0 M116 64 q12 -14 24 0" stroke="${BIANCO}" stroke-width="7" fill="none" stroke-linecap="round"/>
      <path d="M86 86 q7 8 14 0 q7 8 14 0" stroke="${BIANCO}" stroke-width="4" fill="none" stroke-linecap="round"/></g>
      <text class="m-dondola" x="22" y="40" font-size="22" fill="${BIANCO}">♪</text><text class="m-dondola m-ritardo" x="170" y="64" font-size="22" fill="${BIANCO}">♫</text>`,
    frasi: ['Happy happy happy.', 'Si balla.'],
    suono: 'happy',
  },
  // Gatto calmo davanti all'esplosione: distruzione fatta con stile
  esplosione: {
    nome: 'Esplosione',
    svg: `<g class="m-esplodi"><circle cx="100" cy="70" r="66" fill="#ff7a1a" opacity=".85"/><circle cx="100" cy="70" r="46" fill="#ffd23a"/>
      <circle cx="100" cy="70" r="24" fill="#fff6c9"/></g>
      <rect x="64" y="56" width="26" height="12" rx="5" fill="${NERO}"/><rect x="110" y="56" width="26" height="12" rx="5" fill="${NERO}"/>
      <path d="M86 98 H114" stroke="${NERO}" stroke-width="5" stroke-linecap="round"/>`,
    frasi: ['Fatto. Con stile.', 'Boom. Sparito tutto.'],
    suono: 'esplosione',
  },
  // ----- nuovi meme (2026): disegnati da zero in stile JV, ispirati al CONCETTO del meme, non alle immagini -----
  // Scheletro che batte sullo scudo: carica, pronti alla battaglia
  scheletro: {
    nome: 'Scheletro con lo scudo',
    svg: `<path d="M56 22 Q100 -2 144 22 Q160 52 142 80 L134 96 H66 L58 80 Q40 52 56 22Z" fill="${BIANCO}"/>
      <ellipse cx="80" cy="52" rx="14" ry="16" fill="${NERO}"/><ellipse cx="120" cy="52" rx="14" ry="16" fill="${NERO}"/>
      <circle class="m-brilla" cx="82" cy="54" r="3.5" fill="#ff4b2b"/><circle class="m-brilla" cx="122" cy="54" r="3.5" fill="#ff4b2b"/>
      <path d="M100 66 l-6 11 h12z" fill="${NERO}"/>
      <rect x="70" y="90" width="60" height="16" rx="3" fill="${BIANCO}"/>
      <path d="M80 90v16M90 90v16M100 90v16M110 90v16M120 90v16" stroke="${NERO}" stroke-width="2.5"/>
      <circle cx="172" cy="104" r="26" fill="#7b5a34" stroke="#c9a46a" stroke-width="5"/><circle cx="172" cy="104" r="6" fill="#c9a46a"/>
      <g class="m-colpo"><path d="M132 128 L158 96" stroke="${BIANCO}" stroke-width="7" stroke-linecap="round"/>
      <circle cx="160" cy="94" r="5.5" fill="${BIANCO}"/></g>`,
    frasi: ['Tum. Tum. Tum. Pronto alla battaglia.', 'Che la sfida abbia inizio.', 'Si combatte. Scudo pronto.'],
    suono: 'clang',
  },
  // Cavallo che suona la tromba ("mettila come sveglia"): svegliarsi, allarme rumoroso
  tromba: {
    nome: 'Sveglia a tromba',
    svg: `<rect x="44" y="34" width="28" height="36" rx="10" fill="${BIANCO}"/><rect x="86" y="34" width="28" height="36" rx="10" fill="${BIANCO}"/>
      <path d="M44 46 H72 M86 46 H114" stroke="${NERO}" stroke-width="5"/>
      <g class="m-scuoti"><path d="M88 96 L162 116" stroke="#d8a93a" stroke-width="7" stroke-linecap="round"/>
      <circle cx="90" cy="96" r="6" fill="#e8b84a"/>
      <path d="M158 102 Q196 104 198 138 Q178 124 152 130Z" fill="#e8b84a" stroke="#b98a22" stroke-width="2"/>
      <path d="M120 100 v10 M130 103 v10" stroke="#b98a22" stroke-width="3"/></g>
      <g class="m-brilla"><path d="M176 92 q10 -10 4 -22 M186 98 q16 -10 10 -30" stroke="${BIANCO}" stroke-width="3" fill="none" stroke-linecap="round"/></g>`,
    frasi: ['SVEGLIAAA!', 'Mettila come suoneria della sveglia.', 'Buongiorno. Con delicatezza.'],
    suono: 'tromba',
  },
  // Triangolo verde con le scarpe rosse che cammina: me ne vado, camminando
  triangolo: {
    nome: 'Triangolo con le scarpe',
    svg: `<g class="m-cammina"><path d="M100 10 L150 102 H50Z" fill="#a6d64a" stroke="#7fb02c" stroke-width="3" stroke-linejoin="round"/>
      <ellipse cx="88" cy="66" rx="7" ry="9" fill="${BIANCO}"/><ellipse cx="112" cy="66" rx="7" ry="9" fill="${BIANCO}"/>
      <circle cx="89" cy="68" r="3.5" fill="${NERO}"/><circle cx="113" cy="68" r="3.5" fill="${NERO}"/>
      <path d="M88 84 Q100 92 112 84" stroke="${NERO}" stroke-width="3" fill="none" stroke-linecap="round"/>
      <g class="m-passo"><path d="M86 102 V122" stroke="${NERO}" stroke-width="4"/><ellipse cx="82" cy="125" rx="13" ry="6" fill="#e0282e"/></g>
      <g class="m-passo m-ritardo"><path d="M114 102 V122" stroke="${NERO}" stroke-width="4"/><ellipse cx="118" cy="125" rx="13" ry="6" fill="#e0282e"/></g></g>`,
    frasi: ['Io me ne vado. Camminando.', 'Ciao. Cammino via con stile.', 'Vado. Scarpe rosse, zero rimpianti.'],
    suono: 'passi',
  },
  // Cavallo seduto su una bottiglia: assurdo, equilibrio impossibile
  bottiglia: {
    nome: 'Equilibrio sulla bottiglia',
    svg: `<path d="M92 140 V116 Q92 108 97 104 V92 H103 V104 Q108 108 108 116 V140Z" fill="#2f6b3a" stroke="#4f9a5e" stroke-width="2"/>
      <g class="m-inclina"><rect x="58" y="22" width="84" height="66" rx="22" fill="#8a5a3a"/>
      <rect x="72" y="38" width="18" height="24" rx="7" fill="${BIANCO}"/><rect x="110" y="38" width="18" height="24" rx="7" fill="${BIANCO}"/>
      <path d="M90 74 H110" stroke="${BIANCO}" stroke-width="4" stroke-linecap="round"/>
      <path d="M64 82 L30 104 M136 82 L170 104" stroke="#8a5a3a" stroke-width="9" stroke-linecap="round"/>
      <path d="M26 106 h10 M164 106 h10" stroke="${NERO}" stroke-width="6" stroke-linecap="round"/></g>`,
    frasi: ['Non chiedermi come. Funziona e basta.', 'Equilibrio perfetto. Non toccare niente.', 'Fisica? Mai sentita.'],
    suono: 'vetro',
  },
  // Gatto nero con un sorriso umano: sorriso forzato, inquietante
  sorriso: {
    nome: 'Sorriso forzato',
    svg: `<path d="M48 40 L58 8 L80 30 M152 40 L142 8 L120 30" fill="${NERO}" stroke="${BIANCO}" stroke-width="3" stroke-linejoin="round"/>
      <circle cx="76" cy="54" r="9" fill="${BIANCO}"/><circle cx="124" cy="54" r="9" fill="${BIANCO}"/>
      <circle class="m-occhiata" cx="78" cy="55" r="3.5" fill="${NERO}"/><circle class="m-occhiata" cx="126" cy="55" r="3.5" fill="${NERO}"/>
      <g class="m-pulsa"><path d="M54 86 Q100 128 146 86 Q100 98 54 86Z" fill="#fffdf2" stroke="${BIANCO}" stroke-width="3"/>
      <path d="M68 90 v14 M80 93 v18 M92 95 v20 M104 95 v20 M116 94 v18 M128 91 v14" stroke="#b9b3a0" stroke-width="2"/></g>`,
    frasi: ['Sto sorridendo. Non chiedere.', 'Sorriso di cortesia attivato.', ':) Tutto ok. Davvero.'],
    suono: 'ding',
  },
  // Cane a occhi chiusi al tramonto: pace, finalmente finito
  sereno: {
    nome: 'Pace al tramonto',
    svg: `<path class="m-brilla" d="M58 118 A42 42 0 0 1 142 118Z" fill="#ff9a3c" opacity=".45"/>
      <path d="M72 118 A28 28 0 0 1 128 118Z" fill="#ffc46b"/><path d="M30 118 H170" stroke="#ff9a3c" stroke-width="3" stroke-linecap="round"/>
      <path d="M60 126 H140 M80 133 H120" stroke="#ff9a3c" stroke-width="2" stroke-linecap="round" opacity=".5"/>
      <path d="M50 46 Q66 58 82 46 M118 46 Q134 58 150 46" stroke="${BIANCO}" stroke-width="6" fill="none" stroke-linecap="round"/>
      <path d="M88 72 Q100 80 112 72" stroke="${BIANCO}" stroke-width="4" fill="none" stroke-linecap="round"/>
      <path class="m-deriva" d="M20 24 q10 -6 20 0 M160 18 q10 -6 20 0" stroke="${BIANCO}" stroke-width="2" fill="none" opacity=".6"/>`,
    frasi: ['Ahh. Pace.', 'Finalmente. Che silenzio.', 'Missione compiuta. Ora mi godo il tramonto.'],
    suono: 'calmo',
  },
  // Nonno arrabbiato con la tecnologia
  nonno: {
    nome: 'Nonno arrabbiato',
    svg: `<g class="m-scuoti"><path d="M46 44 L90 54 M154 44 L110 54" stroke="${BIANCO}" stroke-width="7" stroke-linecap="round"/>
      <circle cx="72" cy="64" r="16" fill="none" stroke="#c9d3dc" stroke-width="3"/><circle cx="128" cy="64" r="16" fill="none" stroke="#c9d3dc" stroke-width="3"/>
      <path d="M88 64 H112" stroke="#c9d3dc" stroke-width="3"/>
      <circle cx="74" cy="66" r="6" fill="${BIANCO}"/><circle cx="126" cy="66" r="6" fill="${BIANCO}"/>
      <path d="M52 92 Q100 150 148 92 Q130 104 100 104 Q70 104 52 92Z" fill="#e9edf0"/>
      <ellipse cx="100" cy="104" rx="16" ry="11" fill="#2a0f14"/></g>
      <text class="m-lampeggia" x="166" y="40" font-size="26" font-weight="900" fill="#ff4b2b">!!</text>`,
    frasi: ['Maledetta tecnologia!', 'Ai miei tempi i computer funzionavano!', 'Io questo coso lo butto dalla finestra!'],
    suono: 'brontolio',
  },
  // Scoiattolo che fissa da vicino: ti sto guardando
  scoiattolo: {
    nome: 'Sguardo fisso',
    svg: `<g class="m-avvicina"><ellipse cx="100" cy="66" rx="46" ry="42" fill="${BIANCO}"/>
      <circle cx="108" cy="68" r="24" fill="${NERO}"/><circle cx="116" cy="58" r="7" fill="${BIANCO}"/>
      <path d="M50 30 Q100 6 150 30" stroke="${BIANCO}" stroke-width="5" fill="none" stroke-linecap="round"/></g>`,
    frasi: ['...', 'Ti sto guardando.', 'Non dico niente. Ti fisso e basta.'],
    suono: 'suspense',
  },
  // Cavallo intervistato col microfono: nessun commento
  intervista: {
    nome: 'Nessun commento',
    svg: `<rect x="52" y="34" width="30" height="40" rx="11" fill="${BIANCO}"/><rect x="118" y="34" width="30" height="40" rx="11" fill="${BIANCO}"/>
      <path d="M86 98 H114" stroke="${BIANCO}" stroke-width="5" stroke-linecap="round"/>
      <g class="m-dondola"><path d="M150 140 L128 104" stroke="#3a3a3a" stroke-width="7" stroke-linecap="round"/>
      <circle cx="124" cy="96" r="15" fill="#e0282e"/><path d="M114 92 h20 M114 99 h20" stroke="#ff8a7a" stroke-width="2"/></g>`,
    frasi: ['Nessun commento.', 'Domanda successiva, grazie.', 'Parlerò solo in presenza del mio avvocato.'],
    suono: 'microfono',
  },
  // Salto della pozzanghera tipo "obby" di Roblox: ce l'hai fatta per un pelo
  parkour: {
    nome: 'Per un pelo',
    svg: `<ellipse cx="100" cy="126" rx="60" ry="11" fill="#5fa9d6" opacity=".8"/>
      <g class="m-salto"><rect x="76" y="44" width="48" height="40" rx="12" fill="#2b2b2b" stroke="${BIANCO}" stroke-width="3"/>
      <rect x="86" y="54" width="9" height="13" rx="3" fill="${BIANCO}"/><rect x="105" y="54" width="9" height="13" rx="3" fill="${BIANCO}"/></g>
      <path d="M150 20 Q176 60 142 100" stroke="#e0282e" stroke-width="6" fill="none" stroke-linecap="round"/>
      <path d="M134 92 L142 104 L154 94" stroke="#e0282e" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      <g class="m-pulsa"><circle cx="34" cy="40" r="22" fill="none" stroke="#e0282e" stroke-width="4"/>
      <path d="M22 46 l8 -6 l8 4 l8 -8" stroke="#3ddc97" stroke-width="5" fill="none" stroke-linecap="round"/></g>`,
    frasi: ['Per un pelo.', 'Livello superato. Di un millimetro.', 'Salvato all\'ultimo secondo.'],
    suono: 'boing',
  },
  // Orso che corre verso la telecamera: scappa!
  orso: {
    nome: 'Scappa!',
    svg: `<g class="m-carica"><circle cx="64" cy="34" r="14" fill="#6b4a2e"/><circle cx="136" cy="34" r="14" fill="#6b4a2e"/>
      <ellipse cx="100" cy="72" rx="56" ry="48" fill="#7a5434"/>
      <circle cx="80" cy="62" r="7" fill="${BIANCO}"/><circle cx="120" cy="62" r="7" fill="${BIANCO}"/>
      <ellipse cx="100" cy="88" rx="20" ry="14" fill="#a87a52"/><ellipse cx="100" cy="82" rx="7" ry="5" fill="${NERO}"/></g>
      <text class="m-lampeggia" x="100" y="136" font-size="18" font-weight="900" text-anchor="middle" fill="${BIANCO}">CORRI!</text>`,
    frasi: ['SCAPPA!', 'Corri. Adesso. Non voltarti.', 'Sta arrivando. Ognuno per sé.'],
    suono: 'galoppo',
  },
  // Urlo disperato "AUGH" (verso famoso dei cartoni): crollo emotivo
  augh: {
    nome: 'AUGH',
    svg: `<g class="m-trema"><path d="M54 44 Q70 54 86 44 M114 44 Q130 54 146 44" stroke="${BIANCO}" stroke-width="7" fill="none" stroke-linecap="round"/>
      <path d="M78 66 Q100 58 122 66 L116 132 Q100 140 84 132Z" fill="#2a0f14" stroke="${BIANCO}" stroke-width="4"/>
      <path d="M84 72 h32" stroke="#fff" stroke-width="5" stroke-linecap="round"/></g>`,
    frasi: ['AUGH.', 'Ecco. Mi sono rotto. Emotivamente.', 'Non ce la faccio più.'],
    suono: 'augh',
  },
  // Due che guardano il portatile da vicino: fammi vedere...
  sbirciata: {
    nome: 'Fammi vedere',
    svg: `<rect x="40" y="88" width="120" height="44" rx="5" fill="#3b4250"/><rect x="48" y="94" width="104" height="32" rx="3" fill="#9fd3ff" opacity=".85"/>
      <path class="m-scansione" d="M52 98 H148" stroke="#ffffff" stroke-width="2" opacity=".7"/>
      <g class="m-inclina"><rect x="44" y="40" width="14" height="18" rx="5" fill="${BIANCO}"/><rect x="66" y="40" width="14" height="18" rx="5" fill="${BIANCO}"/>
      <rect x="120" y="34" width="14" height="18" rx="5" fill="${BIANCO}"/><rect x="142" y="34" width="14" height="18" rx="5" fill="${BIANCO}"/>
      <path d="M42 32 L60 36 M120 26 L136 30" stroke="${BIANCO}" stroke-width="4" stroke-linecap="round"/></g>`,
    frasi: ['Fammi vedere... mh.', 'Controllo. Con molta attenzione.', 'Interessante. Molto interessante.'],
    suono: 'tastieraPiano',
  },
};


// ---------------- METEO: JV diventa il tempo che fa (stessi occhi, stessa anima) ----------------
const METEO = {
  sole: { nome: 'Sole', durata: 7000, suono: 'uccellini',
    svg: `<g class="m-ruota" stroke="#ffd23a" stroke-width="7" stroke-linecap="round">
        ${[...Array(12)].map((_, i) => { const a = i * Math.PI / 6; return `<line x1="${100 + Math.cos(a) * 50}" y1="${70 + Math.sin(a) * 50}" x2="${100 + Math.cos(a) * 64}" y2="${70 + Math.sin(a) * 64}"/>`; }).join('')}</g>
      <circle class="m-pulsa" cx="100" cy="70" r="42" fill="#ffd23a"/><circle cx="100" cy="70" r="42" fill="#ffb000" opacity=".25"/>
      <g class=""><rect x="82" y="58" width="12" height="16" rx="4" fill="${NERO}"/><rect x="106" y="58" width="12" height="16" rx="4" fill="${NERO}"/></g><path d="M86 86 Q100 98 114 86" stroke="${NERO}" stroke-width="4" fill="none" stroke-linecap="round"/>
      <circle cx="78" cy="84" r="5" fill="#ff8a5c" opacity=".7"/><circle cx="122" cy="84" r="5" fill="#ff8a5c" opacity=".7"/>` },
  luna: { nome: 'Notte serena', durata: 7000, suono: 'grilli',
    svg: `<g fill="#fff8d6"><circle class="m-brilla" cx="30" cy="30" r="2.5"/><circle class="m-brilla m-ritardo" cx="170" cy="22" r="2"/><circle class="m-brilla" cx="160" cy="110" r="2.5"/><circle class="m-brilla m-ritardo" cx="40" cy="112" r="2"/></g>
      <circle cx="100" cy="70" r="44" fill="#f3e9b8"/><circle cx="122" cy="58" r="40" fill="#262624"/>
      <path d="M72 70 q6 5 12 0 M92 76 q6 5 12 0" stroke="${NERO}" stroke-width="3.5" fill="none" stroke-linecap="round"/>
      <text class="m-dondola" x="128" y="96" font-size="13" fill="#f3e9b8" font-family="system-ui">z z</text>` },
  parziale: { nome: 'Sole e nuvole', durata: 7000, suono: 'vento',
    svg: `<g transform="translate(36 -18)"><g class="m-ruota" stroke="#ffd23a" stroke-width="6" stroke-linecap="round">
        ${[...Array(10)].map((_, i) => { const a = i * Math.PI / 5; return `<line x1="${100 + Math.cos(a) * 34}" y1="${70 + Math.sin(a) * 34}" x2="${100 + Math.cos(a) * 45}" y2="${70 + Math.sin(a) * 45}"/>`; }).join('')}</g>
        <circle cx="100" cy="70" r="28" fill="#ffd23a"/></g>
      <g class="m-deriva"><g transform="translate(0 14)" fill="#eef2f6"><circle cx="70" cy="70" r="26"/><circle cx="100" cy="56" r="34"/><circle cx="133" cy="72" r="24"/><rect x="48" y="68" width="108" height="30" rx="15"/></g><g class=""><rect x="82" y="76" width="12" height="16" rx="4" fill="${NERO}"/><rect x="106" y="76" width="12" height="16" rx="4" fill="${NERO}"/></g><path d="M90 98 Q100 104 110 98" stroke="${NERO}" stroke-width="3.5" fill="none" stroke-linecap="round"/></g>` },
  nuvole: { nome: 'Nuvoloso', durata: 7000, suono: 'vento',
    svg: `<g class="m-deriva-lenta" opacity=".55"><g transform="translate(-50 -30) scale(.6)" fill="#9aa4ae"><circle cx="70" cy="70" r="26"/><circle cx="100" cy="56" r="34"/><circle cx="133" cy="72" r="24"/><rect x="48" y="68" width="108" height="30" rx="15"/></g></g>
      <g class="m-deriva"><g transform="translate(0 6)" fill="#cfd6dd"><circle cx="70" cy="70" r="26"/><circle cx="100" cy="56" r="34"/><circle cx="133" cy="72" r="24"/><rect x="48" y="68" width="108" height="30" rx="15"/></g><g class=""><rect x="82" y="70" width="12" height="16" rx="4" fill="${NERO}"/><rect x="106" y="70" width="12" height="16" rx="4" fill="${NERO}"/></g><path d="M90 92 H110" stroke="${NERO}" stroke-width="3.5" stroke-linecap="round"/></g>` },
  pioggia: { nome: 'Pioggia', durata: 7000, suono: 'pioggia',
    svg: `<g stroke="#7fb8ff" stroke-width="3" stroke-linecap="round">
        ${[...Array(9)].map((_, i) => `<line class="m-goccia" style="animation-delay:${(i * 0.17).toFixed(2)}s" x1="${58 + i * 11}" y1="100" x2="${55 + i * 11}" y2="110"/>`).join('')}</g>
      <g class="m-deriva"><g transform="translate(0 -6)" fill="#8c97a3"><circle cx="70" cy="70" r="26"/><circle cx="100" cy="56" r="34"/><circle cx="133" cy="72" r="24"/><rect x="48" y="68" width="108" height="30" rx="15"/></g><path d="M80 52 l14 6 M120 52 l-14 6" stroke="${NERO}" stroke-width="3" stroke-linecap="round"/><g class=""><rect x="82" y="60" width="12" height="16" rx="4" fill="${NERO}"/><rect x="106" y="60" width="12" height="16" rx="4" fill="${NERO}"/></g><path d="M90 86 Q100 78 110 86" stroke="${NERO}" stroke-width="3.5" fill="none" stroke-linecap="round"/></g>` },
  temporale: { nome: 'Temporale', durata: 7000, suono: 'temporale',
    svg: `<polygon class="m-fulmine" points="104,86 90,112 101,112 92,136 118,104 106,104 116,86" fill="#ffe14a"/>
      <g stroke="#7fb8ff" stroke-width="3" stroke-linecap="round">
        ${[...Array(6)].map((_, i) => `<line class="m-goccia" style="animation-delay:${(i * 0.21).toFixed(2)}s" x1="${52 + i * 20}" y1="100" x2="${48 + i * 20}" y2="112"/>`).join('')}</g>
      <g class="m-scuoti-piano"><g transform="translate(0 -8)" fill="#4b525b"><circle cx="70" cy="70" r="26"/><circle cx="100" cy="56" r="34"/><circle cx="133" cy="72" r="24"/><rect x="48" y="68" width="108" height="30" rx="15"/></g><path d="M78 50 l16 8 M122 50 l-16 8" stroke="#ff4b2b" stroke-width="4" stroke-linecap="round"/><g class=""><rect x="82" y="60" width="12" height="16" rx="4" fill="#ff4b2b"/><rect x="106" y="60" width="12" height="16" rx="4" fill="#ff4b2b"/></g></g>` },
  neve: { nome: 'Neve', durata: 7000, suono: 'campanelli',
    svg: `<g fill="#fff">${[...Array(10)].map((_, i) => `<circle class="m-fiocco" style="animation-delay:${(i * 0.3).toFixed(1)}s" cx="${50 + (i * 37) % 110}" cy="98" r="${2 + (i % 3)}"/>`).join('')}</g>
      <g class="m-deriva"><g transform="translate(0 -6)" fill="#e9eef3"><circle cx="70" cy="70" r="26"/><circle cx="100" cy="56" r="34"/><circle cx="133" cy="72" r="24"/><rect x="48" y="68" width="108" height="30" rx="15"/></g><g class=""><rect x="82" y="60" width="12" height="16" rx="4" fill="${NERO}"/><rect x="106" y="60" width="12" height="16" rx="4" fill="${NERO}"/></g><ellipse cx="100" cy="84" rx="5" ry="4" fill="${NERO}"/></g>
      <g class="m-ruota-piano" transform="translate(164 30)" stroke="#bfe3ff" stroke-width="2.5" stroke-linecap="round"><path d="M0 -12 V12 M-10 -6 L10 6 M-10 6 L10 -6"/></g>` },
  nebbia: { nome: 'Nebbia', durata: 7000, suono: 'vento',
    svg: `<g class=""><rect x="82" y="52" width="12" height="16" rx="4" fill="${BIANCO}"/><rect x="106" y="52" width="12" height="16" rx="4" fill="${BIANCO}"/></g>
      <g stroke="#b9c0c7" stroke-width="9" stroke-linecap="round" opacity=".75">
        <line class="m-banco" x1="20" y1="66" x2="140" y2="66"/><line class="m-banco m-ritardo" x1="60" y1="84" x2="185" y2="84"/>
        <line class="m-banco" x1="10" y1="102" x2="120" y2="102"/><line class="m-banco m-ritardo" x1="70" y1="48" x2="180" y2="48"/></g>` },
};

// mostra JV trasformato nel meteo (usa lo stesso spazio dei meme)
function mostraMeteo(tipo) {
  const m = METEO[tipo];
  if (!m) return null;
  MEME['meteo_' + tipo] = { nome: m.nome, svg: m.svg, frasi: [m.nome], suono: m.suono };
  SOTTOFONDO['meteo_' + tipo] = [m.suono, 1500];
  return mostraMeme('meteo_' + tipo, m.durata, 'normale');
}


// ---------------- WHATSAPP: JV diventa una nuvoletta di chat verde con i suoi occhi ----------------
// (forma generica di nuvoletta, non il logo ufficiale di WhatsApp)
const VERDE_CHAT = '#25d366';
const NUVOLETTA = `<path d="M100 18 C64 18 40 40 40 68 C40 82 46 94 56 102 L50 124 L74 112 C82 116 90 118 100 118 C136 118 160 96 160 68 C160 40 136 18 100 18Z" fill="${VERDE_CHAT}"/>
  <path d="M100 24 C68 24 46 44 46 68 C46 80 51 90 60 98 L56 114 L74 105 C82 109 90 112 100 112 C132 112 154 92 154 68 C154 44 132 24 100 24Z" fill="#2be071" opacity=".55"/>`;
const SPECIALI = {
  wa_leggi: { nome: 'Leggo WhatsApp', durata: 2800, suono: 'notifica_wa', sottofondo: ['tastieraPiano', 900],
    svg: `<g class="m-pulsa">${NUVOLETTA}</g>
      <g class="m-legge"><rect x="76" y="50" width="16" height="22" rx="5" fill="#fff"/><rect x="108" y="50" width="16" height="22" rx="5" fill="#fff"/>
        <circle class="m-pupilla" cx="84" cy="62" r="4.5" fill="${NERO}"/><circle class="m-pupilla" cx="116" cy="62" r="4.5" fill="${NERO}"/></g>
      <g class="m-messaggi">
        <g class="m-msg" style="animation-delay:0s"><rect x="150" y="30" width="44" height="14" rx="7" fill="#fff"/><rect x="156" y="35" width="28" height="4" rx="2" fill="#9aa4ae"/></g>
        <g class="m-msg" style="animation-delay:.5s"><rect x="6" y="64" width="40" height="14" rx="7" fill="#dcf8c6"/><rect x="12" y="69" width="26" height="4" rx="2" fill="#7a9a6a"/></g>
        <g class="m-msg" style="animation-delay:1s"><rect x="152" y="92" width="42" height="14" rx="7" fill="#fff"/><rect x="158" y="97" width="22" height="4" rx="2" fill="#9aa4ae"/></g>
      </g>
      <circle cx="146" cy="26" r="11" fill="#ff3b30"/><text x="146" y="30.5" font-size="12" font-weight="800" text-anchor="middle" fill="#fff" font-family="system-ui">!</text>` },
  wa_invia: { nome: 'Invio su WhatsApp', durata: 2600, suono: 'invio_wa',
    svg: `<g class="m-salta">${NUVOLETTA}
        <path d="M78 64 q7 -9 14 0 M108 64 q7 -9 14 0" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round"/>
        <path d="M88 82 Q100 92 112 82" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round"/></g>
      <g class="m-vola"><path d="M150 70 L190 52 L176 92 L168 76Z" fill="#fff"/><path d="M168 76 L190 52" stroke="#c9d3dc" stroke-width="2"/></g>
      <g class="m-spunte"><path d="M64 128 l6 6 l12 -12 M76 128 l6 6 l12 -12" stroke="#34b7f1" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>` },
};
function mostraSpeciale(chiave) {
  const m = SPECIALI[chiave];
  if (!m) return null;
  MEME[chiave] = { nome: m.nome, svg: m.svg, frasi: [m.nome], suono: m.suono };
  if (m.sottofondo) SOTTOFONDO[chiave] = m.sottofondo; else delete SOTTOFONDO[chiave];
  return mostraMeme(chiave, m.durata, 'normale');
}

// melodie extra per i meme (usano nota() di r1.js)
// rumore bianco filtrato (esplosioni, urla, colpi)
function rumore(inizio, durata, freq, tipo = 'lowpass', volume = 0.2) {
  const c = audio();
  if (!c) return;
  const n = Math.floor(c.sampleRate * durata);
  const buf = c.createBuffer(1, n, c.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n);
  const src = c.createBufferSource();
  const f = c.createBiquadFilter();
  const g = c.createGain();
  src.buffer = buf; f.type = tipo; f.frequency.value = freq; g.gain.value = volume;
  src.connect(f); f.connect(g); g.connect(c.destination);
  src.start(c.currentTime + inizio);
}
const SUONI_MEME = {
  // suoni dei meme nuovi
  clang: () => { nota(1500, 1350, 0, 0.18, 'square', 0.035); nota(2300, 2100, 0, 0.12, 'triangle', 0.03); rumore(0, 0.14, 3200, 'highpass', 0.22); nota(150, 110, 0, 0.12, 'sine', 0.35); },
  tromba: () => [233, 233, 311, 233].forEach((f, i) => { nota(f, f * 1.01, i * 0.3, 0.26, 'sawtooth', 0.09); nota(f * 2, f * 2.02, i * 0.3, 0.26, 'square', 0.03); }),
  passi: () => [0, 0.28].forEach((t, i) => { nota(i ? 1300 : 1100, i ? 1700 : 1500, t, 0.08, 'sine', 0.06); rumore(t, 0.05, 600, 'lowpass', 0.12); }),
  vetro: () => [2637, 3136, 2349].forEach((f, i) => nota(f, f, i * 0.22, 0.35, 'sine', 0.04)),
  ding: () => { nota(1760, 1755, 0, 1.0, 'sine', 0.05); nota(1765, 1760, 0, 1.0, 'sine', 0.04); },
  calmo: () => [262, 330, 392, 523].forEach((f) => nota(f, f, 0, 1.8, 'sine', 0.035)),
  brontolio: () => { rumore(0, 0.9, 260, 'lowpass', 0.3); nota(110, 90, 0, 0.8, 'sawtooth', 0.05); nota(140, 100, 0.25, 0.5, 'sawtooth', 0.04); },
  suspense: () => { nota(55, 52, 0, 1.4, 'sine', 0.3); nota(1975, 1980, 0.1, 1.2, 'sine', 0.015); },
  microfono: () => { nota(2900, 3300, 0, 0.5, 'sine', 0.025); rumore(0.1, 1.0, 1100, 'bandpass', 0.07); },
  boing: () => { nota(180, 720, 0, 0.32, 'sine', 0.12); nota(140, 70, 0.5, 0.12, 'sine', 0.35); },
  galoppo: () => { [0, 0.16, 0.32, 0.48].forEach((t) => nota(80, 45, t, 0.1, 'sine', 0.4)); rumore(0.55, 0.7, 300, 'lowpass', 0.35); },
  augh: () => { nota(620, 160, 0, 1.1, 'sawtooth', 0.06); rumore(0, 1.0, 900, 'bandpass', 0.12); },
  violino: () => [659, 622, 587, 523, 494].forEach((f, i) => nota(f, f * 0.985, i * 0.32, 0.36, 'sawtooth', 0.025)),
  risata: () => [0, 1, 2, 3, 4].forEach((i) => nota(900 - i * 40, 700 - i * 40, i * 0.11, 0.09, 'square', 0.05)),
  allarme: () => [0, 1, 2, 3].forEach((i) => { nota(520, 820, i * 0.36, 0.17, 'square', 0.05); nota(820, 520, i * 0.36 + 0.17, 0.17, 'square', 0.05); }),
  drammatico: () => { nota(196, 196, 0, 0.28, 'sawtooth', 0.06); nota(185, 185, 0.32, 0.28, 'sawtooth', 0.06); nota(147, 140, 0.66, 1.0, 'sawtooth', 0.07); },
  vineboom: () => { nota(90, 38, 0, 0.9, 'sine', 0.5); rumore(0, 0.25, 180, 'lowpass', 0.35); },
  huh: () => nota(300, 520, 0, 0.35, 'triangle', 0.06),
  secco: () => { nota(180, 120, 0, 0.12, 'square', 0.06); rumore(0, 0.08, 900, 'bandpass', 0.15); },
  siuuu: () => { rumore(0, 1.2, 1200, 'bandpass', 0.06); nota(400, 900, 0, 1.0, 'triangle', 0.05); },
  noot: () => [0, 0.32].forEach((t) => { nota(392, 400, t, 0.24, 'square', 0.06); nota(196, 200, t, 0.24, 'sawtooth', 0.03); }),
  tastiera: () => { for (let i = 0; i < 10; i++) nota(1500 + Math.random() * 900, 1400, i * 0.07, 0.03, 'square', 0.025); },
  oof: () => nota(260, 140, 0, 0.22, 'square', 0.06),
  sospiro: () => { rumore(0, 0.7, 700, 'lowpass', 0.08); nota(330, 220, 0.1, 0.5, 'sine', 0.04); },
  urlo: () => { rumore(0, 0.9, 1600, 'bandpass', 0.25); nota(900, 1100, 0, 0.9, 'sawtooth', 0.04); },
  happy: () => [523, 659, 523, 659, 784, 659, 784, 1046].forEach((f, i) => nota(f, f, i * 0.13, 0.1, 'square', 0.04)),
  esplosione: () => { rumore(0, 1.4, 400, 'lowpass', 0.45); nota(70, 30, 0, 1.0, 'sine', 0.4); },
  // ---- sottofondi (in loop finche' il meme e' sullo schermo, piu' bassi) ----
  fuoco: () => { for (let i = 0; i < 6; i++) rumore(Math.random() * 0.8, 0.05 + Math.random() * 0.06, 2500, 'highpass', 0.12); rumore(0, 0.9, 300, 'lowpass', 0.1); },
  violinoPiano: () => [659, 622, 587, 523].forEach((f, i) => nota(f, f * 0.985, i * 0.4, 0.42, 'sawtooth', 0.035)),
  risatine: () => [0, 1, 2].forEach((i) => nota(1000 - i * 60, 780 - i * 60, i * 0.12, 0.08, 'square', 0.05)),
  battito: () => { nota(70, 45, 0, 0.18, 'sine', 0.45); nota(70, 45, 0.25, 0.18, 'sine', 0.4); },
  allarmePiano: () => [0, 1].forEach((i) => { nota(520, 820, i * 0.36, 0.17, 'square', 0.04); nota(820, 520, i * 0.36 + 0.17, 0.17, 'square', 0.04); }),
  tastieraPiano: () => { for (let i = 0; i < 8; i++) nota(1500 + Math.random() * 900, 1400, i * 0.09, 0.03, 'square', 0.03); },
  ritmo: () => [523, 659, 784, 659].forEach((f, i) => { nota(f, f, i * 0.2, 0.12, 'square', 0.05); nota(110, 60, i * 0.2, 0.1, 'sine', 0.3); }),
  tamburi: () => { nota(110, 55, 0, 0.3, 'sine', 0.45); nota(110, 55, 0.5, 0.3, 'sine', 0.45); },
  folla: () => rumore(0, 1.5, 1000, 'bandpass', 0.09),
  grilli: () => [0, 0.15, 0.3].forEach((t) => nota(4200, 4300, t, 0.05, 'sine', 0.03)),
  uccellini: () => { for (let i = 0; i < 3; i++) { const t = Math.random() * 1.2; nota(2400 + Math.random() * 900, 3600, t, 0.07, 'sine', 0.06); nota(3600, 2600, t + 0.09, 0.06, 'sine', 0.05); } },
  vento: () => rumore(0, 1.6, 500 + Math.random() * 300, 'bandpass', 0.14),
  pioggia: () => { rumore(0, 1.6, 3500, 'highpass', 0.12); for (let i = 0; i < 6; i++) rumore(Math.random() * 1.4, 0.02, 5000, 'highpass', 0.15); },
  temporale: () => { rumore(0, 1.6, 3500, 'highpass', 0.12); if (Math.random() < 0.55) { rumore(0.2, 1.3, 140, 'lowpass', 0.5); nota(60, 35, 0.2, 1.1, 'sine', 0.3); } },
  notifica_wa: () => { nota(1318, 1318, 0, 0.09, 'sine', 0.12); nota(1760, 1760, 0.11, 0.14, 'sine', 0.12); },
  invio_wa: () => { rumore(0, 0.35, 2500, 'bandpass', 0.12); nota(900, 1800, 0, 0.22, 'sine', 0.06); nota(1568, 1568, 0.35, 0.07, 'sine', 0.08); },
  campanelli: () => [1568, 2093, 1760].forEach((f, i) => nota(f, f, i * 0.35 + Math.random() * 0.1, 0.5, 'sine', 0.045)),
};

// sottofondo di ogni meme: [suono, ogni quanti ms] (suoni rifatti da zero, nessun audio originale)
const SOTTOFONDO = {
  fine: ['fuoco', 900], criceto: ['violinoPiano', 1700], risata: ['risatine', 900], schifo: ['grilli', 1200],
  epico: ['folla', 1500], strizzata: ['grilli', 1200], sus: ['battito', 1100], confuso: ['grilli', 1000],
  amongus: ['allarmePiano', 800], drammatico: ['tamburi', 1100], boom: ['grilli', 1300], huh: ['grilli', 1000],
  siuuu: ['folla', 1500], kowalski: ['tastieraPiano', 800], ciRisiamo: ['grilli', 1200], sideeye: ['battito', 1300],
  gattoballa: ['ritmo', 800], esplosione: ['fuoco', 900], urlo: ['battito', 700],
  scheletro: ['clang', 520], tromba: ['tromba', 1400], triangolo: ['passi', 560], bottiglia: ['vetro', 1300],
  sorriso: ['ding', 1500], sereno: ['calmo', 1900], nonno: ['brontolio', 1000], scoiattolo: ['suspense', 1500],
  intervista: ['microfono', 1300], orso: ['galoppo', 700], augh: ['battito', 900], sbirciata: ['tastieraPiano', 900],
};
let timerSottofondo = null;

// colore della faccia del meme = stato d'animo che JV aveva PRIMA del meme
const COLORI_UMORE = {
  normale: BIANCO, dubbio: BIANCO, pensa: BIANCO,
  ascolto: '#3dff6e', felice: '#3dff6e',
  rosso: '#ff4b2b', arrabbiato: '#ff4b2b',
  triste: '#7fb2ff', azzurro: '#4ff3e6', sonno: '#9aa0a8',
};

let timerMeme = null;
function mostraMeme(chiave, durataMs = 3600, umoreDiPrima = null) {
  const m = MEME[chiave];
  if (!m) return null;
  const nomeUmore = umoreDiPrima || (typeof umoreAttuale !== 'undefined' ? umoreAttuale : 'normale');
  let colore = COLORI_UMORE[nomeUmore] || BIANCO;
  if (colore === BIANCO) colore = getComputedStyle(document.documentElement).getPropertyValue('--bianco').trim() || BIANCO; // tema chiaro: tratti scuri
  const strato = document.getElementById('meme');
  // i tratti della faccia (occhi, bocca, sopracciglia, scritte) prendono il colore dell'umore;
  // gli oggetti del meme (fiamme, fiocco, arcobaleno...) restano dei loro colori
  strato.innerHTML = `<svg viewBox="0 0 200 140" aria-label="${m.nome}" role="img">${m.svg.split(BIANCO).join(colore)}</svg>`;
  strato.style.setProperty('--colore-meme', colore);
  strato.dataset.umore = nomeUmore;
  strato.hidden = false;
  document.getElementById('occhi').hidden = true;
  try { (SUONI_MEME[m.suono] || (() => suono(m.suono)))(); } catch { /* audio */ }
  // il "verso" del meme (Siuuu, Noot noot, Huh, Oof...) detto con la voce da robottino
  if (m.verso && typeof parla === 'function') setTimeout(() => parla(m.verso), 250);
  clearInterval(timerSottofondo);
  const sf = SOTTOFONDO[chiave];
  if (sf && SUONI_MEME[sf[0]]) {
    timerSottofondo = setInterval(() => { try { SUONI_MEME[sf[0]](); } catch { /* audio */ } }, sf[1]);
  }
  clearTimeout(timerMeme);
  timerMeme = setTimeout(nascondiMeme, durataMs);
  return m;
}
function nascondiMeme() {
  clearTimeout(timerMeme);
  clearInterval(timerSottofondo);
  const strato = document.getElementById('meme');
  if (strato) { strato.hidden = true; strato.innerHTML = ''; }
  const o = document.getElementById('occhi');
  if (o) o.hidden = false;
}
const fraseMeme = (chiave) => { const f = MEME[chiave].frasi; return f[Math.floor(Math.random() * f.length)]; };
