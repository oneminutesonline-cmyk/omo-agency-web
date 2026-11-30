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

## Pagine della campagna Meta Spagna (dicembre 2026): il «test de un minuto»
- **Cosa sono:** due pagine in spagnolo, una per video, fuori dai motori di ricerca (`noindex`) e senza link dal resto del sito:
  `/es/diagnostico/documentos/` (g1) e `/es/diagnostico/modulos/` (g2).
- **Il test:** sei schermate, una alla volta, pensate per il telefono (ognuna entra in 375×667 senza scorrere): apertura → persone in impresa → cosa fa perdere tempo (da 1 a 3) → ruolo → risultato con i nove moduli e il contatto → gracias. Il tasto «Atrás» e il tasto indietro del telefono tornano alla domanda di prima senza perdere le risposte.
- **Dove stanno:** ganci, testi, nomi dei nove moduli (`MODULI`, quelli del Negozio OMO) e regole risposta → moduli (`REGOLE`, unica fonte: la tabella del piano della campagna) in `src/campagna.py`; modello unico (disegno, schermate, script) in `src/campagna.html`. Le regole arrivano alla pagina come dato: nessuna IA. Il titolo di ogni pagina deve restare uguale a quello del video e dell'annuncio.
- **Chiamate al servizio contatti** (`API` in `src/campagna.py`): `POST /api/campagna/evento` con `visita`, `test_iniciado`, `modulo_iniziato` (solo gancio ed evento); `POST /api/campagna/test` con gancio e risposte quando si arriva al risultato (una volta per visita, nessun dato personale); `POST /api/campagna` con il contatto e le risposte. Gli errori di evento e di test non si mostrano mai; se il contatto non parte (qualunque risposta non 2xx o rete assente) il modulo resta compilato e compaiono telefono, WhatsApp ed email. Dopo l'invio compare «Gracias» con il link a Cal.com (`?ref=pagina-<gancio>`, stessa scheda).
- **Regole:** nessun cookie, nessuna memoria del browser, nessun Pixel, nessuna risorsa da altri domini, nessun prezzo. La pagina ha una Content-Security-Policy con l'impronta del suo script e del suo stile: la calcola `build.py` da solo, ma nel modello devono restare un solo `<style>` e un solo `<script>`, senza stili o script scritti dentro i tag.
- **Se cambia il servizio contatti, la tabella del piano o si aggiunge un fornitore:** aggiornare `src/campagna.py`, l'informativa in `src/legal.py` (IT, ES, EN e data) e le prove. Per confrontare le regole con il file del piano: `PIANO_CAMPAGNA=<percorso di PIANO.md> python tests/test_sito.py`.
- **Schermate per la rilettura:** `python tests/test_campagna.py --foto <cartella>` (375×667 e 1280 px; le chiamate al servizio sono finte, non parte nulla).
