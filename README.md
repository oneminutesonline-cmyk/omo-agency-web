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

## Pagine della campagna Meta Spagna (dicembre 2026)
- **Cosa sono:** quattro pagine in spagnolo, una per annuncio, fuori dai motori di ricerca (`noindex`) e senza link dal resto del sito:
  `/es/diagnostico/documentos/` (g1), `/es/diagnostico/modulos/` (g2), `/es/diagnostico/acceso-obra/` (g3), `/es/diagnostico/presupuestos/` (g4).
- **Dove stanno:** ganci, titoli e testi in `src/campagna.py`; modello unico (disegno, modulo, script) in `src/campagna.html`. Il titolo di ogni pagina deve restare uguale a quello dell'immagine e dell'annuncio.
- **Cosa fanno:** il modulo manda il contatto al servizio contatti (`API` in `src/campagna.py`: `POST /api/campagna`); la pagina conta visite e moduli iniziati con `POST /api/campagna/evento` (solo gancio ed evento, nessun dato personale). Dopo l'invio compare «Gracias» con il link a Cal.com (`?ref=pagina-<gancio>`, stessa scheda). Se l'invio non riesce il modulo resta compilato e compaiono telefono, WhatsApp ed email.
- **Regole:** nessun cookie, nessuna memoria del browser, nessun Pixel, nessuna risorsa da altri domini, nessun prezzo. La pagina ha una Content-Security-Policy con l'impronta del suo script e del suo stile: la calcola `build.py` da solo, ma nel modello devono restare un solo `<style>` e un solo `<script>`, senza stili o script scritti dentro i tag.
- **Se cambia il servizio contatti o si aggiunge un fornitore:** aggiornare `API`, l'informativa in `src/legal.py` (IT, ES, EN e data) e le prove.
- **Schermate per la rilettura:** `python tests/test_campagna.py --foto <cartella>` (375 px e 1280 px; le chiamate al servizio sono finte, non parte nulla).
