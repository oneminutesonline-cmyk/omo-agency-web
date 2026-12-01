# Sito OMO Agency – 1minutesonline.agency

Sito statico in tre lingue (/it/, /es/, /en/), pubblicato con GitHub Pages tramite GitHub Actions.

## Cosa succede da solo
- **Ogni lunedì alle 06:00 UTC** l'automazione "Sito OMO" scrive un nuovo articolo del blog in italiano, spagnolo e inglese. Parte da una notizia vera sull'AI nell'edilizia, sempre con la fonte citata. Se la notizia non supera i controlli (fonte verificata, non già usata, testi completi), quella settimana non pubblica nulla.
- **Post LinkedIn:** quando apri il modulo "Nuovo post LinkedIn" (tab Issues), il sito si aggiorna in un paio di minuti. Il testo originale resta com'è, le altre due lingue vengono tradotte. Il sito mostra i due post più recenti.
- **Ogni modifica** caricata su `main` ripubblica il sito.

## Pubblicare un post LinkedIn (anche da telefono, app GitHub)
Issues → New issue → **Nuovo post LinkedIn** → link, testo, fino a 3 foto, data (facoltativa) → Submit.
Solo il proprietario del repository può pubblicare così: gli issue aperti da altre persone vengono ignorati.

## Configurazione (una volta sola)
1. Settings → Pages → Source: **GitHub Actions**. Custom domain: `1minutesonline.agency`.
2. Settings → Secrets and variables → Actions → New repository secret: `ANTHROPIC_API_KEY` (chiave da console.anthropic.com).
3. Actions → Sito OMO → Run workflow (spunta "Scrivi subito il post del blog" se vuoi l'articolo subito).

## Dove stanno le cose
- `data/blog.json` – articoli del blog (IT/ES/EN)
- `data/linkedin.json` e `assets/li/` – post LinkedIn e foto
- `src/` – design, testi del sito, pagine legali, generatore
- `scripts/` – automazioni settimanali

## Prenotazione, cookie, test (ottobre 2026)
- **Call:** `BOOK_URL` / `BOOK_EMBED` / `BOOK_MIN` in `src/more.py` (evento Cal.com collegato al calendario di Ele). Per passare a 20 minuti si crea l'evento su Cal.com e si cambiano quelle tre righe.
- **Nessun servizio esterno:** caratteri (`assets/fonts`), libreria 3D (`assets/three.min.js`) e video (`assets/video`) sono ospitati sul sito. Il banner cookie gestisce solo il calendario incorporato (Cal.com); la scelta sta in `localStorage` (`omo_consent`, 12 mesi). Se si aggiunge un servizio esterno, aggiornare banner, `src/legal.py` e `CONSENT_VERSION` in `src/more.py`.
- **Test:** `python tests/test_sito.py` (richiede `PYTHONUTF8=1` su Windows).
- **Prove nel browser delle pagine «diagnóstico»:** `python tests/test_campagna.py` (serve Chrome o Edge; se mancano, la prova viene saltata e lo scrive).

## Pagine della campagna Meta (dicembre 2026): il «test di un minuto», in italiano e in spagnolo
- **Cosa sono:** quattro pagine, una per annuncio e per lingua, fuori dai motori di ricerca (`noindex`) e senza link dal resto del sito:
  `/it/diagnosi/documenti/` e `/it/diagnosi/moduli/` (Italia), `/es/diagnostico/documentos/` e `/es/diagnostico/modulos/` (Spagna). In ogni lingua la prima è il gancio g1, la seconda g2.
- **Il test:** sette schermate, una alla volta, pensate per il telefono (ognuna entra in 375×667 senza scorrere): apertura → persone in impresa → cosa fa perdere tempo (da 1 a 6 voci, senza limite) → come lo gestite oggi → ruolo → risultato con i nove moduli e il contatto → ringraziamento. Su ogni telefono il contenuto parte dall'alto, sotto il marchio: il vuoto, se c'è, resta in fondo. Il tasto «Indietro» e il tasto indietro del telefono tornano alla domanda di prima senza perdere le risposte.
- **Dove stanno:** una sola logica e un solo modello per le due lingue. In `src/campagna.py`: `LINGUE` (titoli, testi, etichette e nomi dei nove moduli, quelli del Negozio OMO, per lingua), `REGOLE` (risposta → moduli, unica fonte: la tabella del piano della campagna), `SE_TUTTE` (chi segna tutte e sei le voci accende anche l'assistente, quindi tutti e nove i moduli; in ogni altro caso l'assistente resta «si aggiunge dopo»), `moduli_accesi()` che scrive la regola una volta sola, e i valori delle risposte, uguali in tutte le lingue. Modello unico (disegno, schermate, script) in `src/campagna.html`. Le regole arrivano alla pagina come dato: nessuna IA. Il titolo di ogni pagina deve restare uguale a quello dell'annuncio.
- **Chiamate al servizio contatti** (`API` in `src/campagna.py`): `POST /api/campagna/evento` con `visita`, `test_iniciado`, `modulo_iniziato` (solo gancio ed evento); `POST /api/campagna/test` con gancio e risposte (`lavoratori`, `problemi`, `gestione`, `ruolo`) quando si arriva al risultato (una volta per visita, nessun dato personale); `POST /api/campagna` con il contatto, le risposte e la lingua. Gli errori di evento e di test non si mostrano mai; se il contatto non parte (qualunque risposta non 2xx o rete assente) il modulo resta compilato e compaiono telefono, WhatsApp ed email. Dopo l'invio compare il ringraziamento con il link a Cal.com (`?ref=pagina-<lingua>-<gancio>`, stessa scheda).
- **Regole:** nessun cookie, nessuna memoria del browser, nessun Pixel, nessuna risorsa da altri domini, nessun prezzo. La pagina ha una Content-Security-Policy con l'impronta del suo script e del suo stile: la calcola `build.py` da solo, ma nel modello devono restare un solo `<style>` e un solo `<script>`, senza stili o script scritti dentro i tag.
- **Per aggiungere una lingua o cambiare un testo:** si tocca solo `LINGUE` in `src/campagna.py` (le due lingue devono avere le stesse voci) e le frasi attese nelle prove. Se cambia il servizio contatti, la tabella del piano o si aggiunge un fornitore: aggiornare anche l'informativa in `src/legal.py` (IT, ES, EN e data). Per confrontare le regole con il file del piano: `PIANO_CAMPAGNA=<percorso di PIANO.md> python tests/test_sito.py`.
- **Schermate per la rilettura:** `python tests/test_campagna.py --foto <cartella>` (375×667 e 1280 px; le chiamate al servizio sono finte, non parte nulla).
