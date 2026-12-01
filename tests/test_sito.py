"""Controlli deterministici sul sito generato (python tests/test_sito.py).
Costruisce il sito e verifica: nessun servizio esterno caricato, italiano senza pezzi spagnoli,
prenotazione e banner presenti in ogni lingua, tutti gli asset locali esistono."""
import os, re, subprocess, sys
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, '_site')
env = dict(os.environ, PYTHONUTF8='1')
subprocess.run([sys.executable, os.path.join(ROOT, 'src', 'build.py')], check=True, env=env, stdout=subprocess.DEVNULL)

def page(path):
    return open(os.path.join(SITE, path), encoding='utf-8').read()

def visible(html):
    html = re.sub(r'<script.*?</script>|<style.*?</style>', '', html, flags=re.S)
    return re.sub(r'<[^>]+>', ' ', html)

HOME = {l: page(f'{l}/index.html') for l in ('it', 'es', 'en')}
LEGAL = ['it/privacy', 'it/cookie', 'it/note-legali', 'es/privacidad', 'es/cookies', 'es/aviso-legal', 'en/privacy', 'en/cookies', 'en/legal-notice']
ALL = dict(HOME, **{p: page(p + '/index.html') for p in LEGAL})
fail = []
def check(ok, msg):
    if not ok: fail.append(msg)

for name, h in ALL.items():
    # GDPR: nessuna risorsa caricata da terzi (i link <a> verso altri siti sono ammessi)
    for m in re.finditer(r'(?:src|href)="(https?://[^"]+)"', h):
        tag = h[max(0, m.start() - 12):m.start()]
        if '<a ' in h[m.start() - 60:m.start()] or tag.rstrip().endswith('<a'):
            continue
        if m.group(1).startswith(('https://1minutesonline.agency', 'https://cal.com/')):
            continue
        if re.search(r'rel="(canonical|alternate)"', h[m.start() - 80:m.start() + 5]):
            continue
        check(False, f'{name}: risorsa esterna {m.group(1)}')
    for bad in ('googleapis', 'gstatic', 'cdnjs'):
        check(bad not in h, f'{name}: {bad}')
    check('{{' not in h, f'{name}: segnaposto non risolto')

for l, h in HOME.items():
    check('cal.com/eleonora-saccucci-aveswz/15min' in h, f'{l}: manca il link di prenotazione')
    check(not re.search(r'<iframe[^>]*\ssrc=', h), f'{l}: iframe con src (deve partire solo dopo il consenso)')
    check('id="ck"' in h and 'id="ckAccept"' in h and 'id="ckReject"' in h, f'{l}: manca il banner cookie')
    check('id="ckOpen"' in h, f'{l}: manca "gestisci cookie" nel footer')
    check('id="sticky"' in h, f'{l}: manca la barra mobile')
    check('id="inizia"' in h, f'{l}: manca la sezione come iniziare')
    check(h.index('class="hero-ctas"') < h.index('id="metodo"'), f'{l}: la call non e\' nel hero')
check('id="video"' in HOME['it'] and 'id="video"' in HOME['es'], 'video IT/ES mancanti')
# video di novembre 2026: ogni lingua mostra solo i video che esistono davvero, e nessun file vecchio resta
for l, n in (('it', 6), ('es', 9)):
    check(len(re.findall(r'<video ', HOME[l])) == n, f'{l}: attesi {n} video, trovati {len(re.findall(r"<video ", HOME[l]))}')
    check('/assets/video/cantiere-fermo-%s.mp4' % l in HOME[l], f'{l}: manca il video principale')
check(not any(re.fullmatch(r'(30|d\d)-(it|es)\.(mp4|jpg)', f) for f in os.listdir(os.path.join(ROOT, 'assets', 'video'))), 'video vecchi ancora presenti')

it = visible(HOME['it'])
for w in ('Obralia', 'Nalanda', 'eCordina', 'andamio', 'Calle ', 'Reforma', 'Rehabilit', 'Presupuesto', 'Aprobado', 'En obra'):
    check(w not in it, f'it: parola spagnola "{w}"')
for w in ('DURC', 'DUVRI', 'POS', 'patente a crediti', 'Cassa Edile', 'fondi interprofessionali'):
    check(w in it, f'it: manca "{w}"')
check('4 persone' not in it, 'it: "4 persone" ancora presente')

# asset locali referenziati devono esistere
for name, h in HOME.items():
    for ref in set(re.findall(r'(?:src|href)="(/assets/[^"]+)"', h)):
        check(os.path.exists(os.path.join(SITE, ref.lstrip('/'))), f'{name}: asset mancante {ref}')

# --- campagna Meta (variante del 30/11/2026 e aggiunta dell'1/12): quattro pagine con il test di un minuto, in italiano e in spagnolo ---
# Unica fonte di ganci e regole: PIANO.md della campagna. Il titolo resta uguale su immagine o video, annuncio e pagina.
import json, urllib.parse
sys.path.insert(0, os.path.join(ROOT, 'src'))
import campagna

SERVIZIO = 'https://omo-demo-lead-omo.vercel.app'
# tabella risposta → moduli, copiata dal piano
REGOLE_PIANO = {'documentos': ['A'], 'presupuestos': ['H', 'B'], 'facturas': ['C'], 'planificacion': ['D', 'E'], 'subcontratas': ['G'], 'gastos': ['F']}
LAVORATORI = ['menos_10', '10_100', 'mas_100']
GESTIONE = ['excel_whatsapp', 'programa', 'papel', 'varias']
RUOLI = ['titular', 'documentos_prl', 'encargado', 'administracion', 'otro']
# Per lingua: indirizzi, titoli degli annunci, nomi dei nove moduli (pagina iniziale del Negozio OMO,
# omo-demo/apps/negozio-omo/src/lib/home-copy.js, stesso ordine) e le frasi fisse del piano.
ATTESO = {
    'es': {
        'pagine': {'es/diagnostico/documentos': ('g1', 'Un documento caducado te deja fuera de la obra.'),
                   'es/diagnostico/modulos': ('g2', 'No necesitas un ERP. Necesitas tres módulos.')},
        'moduli': [('A', 'Trabajadores y seguridad'), ('B', 'Clientes'), ('H', 'Presupuestos'), ('C', 'Facturación'), ('D', 'Obras y planificación'),
                   ('E', 'Obra'), ('G', 'Subcontratas'), ('F', 'Gastos y proveedores'), ('X', 'Asistente y avisos')],
        'filtro': 'Para constructoras de 10 a 100 trabajadores', 'prova': ('Ya trabajan con nosotros', 'Ediliziacrobatica · Alsina'),
        'puntal': 'Puntal, el sistema por módulos de OMO Agency', 'chi': ('/es/', 'Quiénes somos'), 'privacy': '/es/privacidad/',
        'apri': 'Hacer el test de un minuto', 'quattro': 'Cuatro preguntas',
        'domande': ['¿Cuántas personas trabajan en tu empresa?', '¿Qué te hace perder más tiempo hoy?', '¿Cómo lo lleváis hoy?', '¿Cuál es tu papel?'],
        'gestione': ['Excel y WhatsApp', 'Un programa de gestión', 'Papel y carpetas', 'Varias herramientas sueltas'],
        'offerta': '¿Lo vemos juntos? Diagnóstico gratuito de 15 minutos', 'grazie': 'Gracias', 'no': 'por ahora no', 'dopo': 'se añade después',
        'messaggi': ('no los nueve', '{n} de 4', 'siete módulos'), 'nove': ['Tu empresa necesita ', 'los nueve', ' módulos.'], 'segna': 'Marca todo lo que os hace perder tiempo.', 'cal': 'Elegir día y hora', 'fallito': 'No hemos podido enviarlo. Llámanos o escríbenos:',
        'unite': ('15\xa0minutos', '10\xa0a\xa0100'), 'vietate': ('RGPD', 'GDPR', 'gratis'),
    },
    'it': {
        'pagine': {'it/diagnosi/documenti': ('g1', 'Un documento scaduto ti lascia fuori dal cantiere.'),
                   'it/diagnosi/moduli': ('g2', 'Non ti serve un gestionale intero. Ti servono tre moduli.')},
        'moduli': [('A', 'Lavoratori e sicurezza'), ('B', 'Clienti'), ('H', 'Preventivi'), ('C', 'Fatturazione'), ('D', 'Cantieri e planning'),
                   ('E', 'Cantiere'), ('G', 'Subappaltatori'), ('F', 'Spese e fornitori'), ('X', 'Assistente e avvisi')],
        'filtro': 'Per imprese edili da 10 a 100 dipendenti', 'prova': ('Lavorano già con noi', 'Ediliziacrobatica · Alsina'),
        'puntal': 'Puntal, il sistema a moduli di OMO Agency', 'chi': ('/it/', 'Chi siamo'), 'privacy': '/it/privacy/',
        'apri': 'Fai il test di un minuto', 'quattro': 'Quattro domande',
        'domande': ['Quante persone lavorano nella tua impresa?', 'Che cosa ti fa perdere più tempo oggi?', 'Come lo gestite oggi?', 'Qual è il tuo ruolo?'],
        'gestione': ['Excel e WhatsApp', 'Un gestionale', 'Carta e faldoni', 'Più strumenti scollegati'],
        'offerta': 'Lo vediamo insieme? Diagnosi gratuita di 15 minuti', 'grazie': 'Grazie', 'no': 'per ora no', 'dopo': 'si aggiunge dopo',
        'messaggi': ('non tutti e nove', '{n} di 4', 'sette moduli'), 'nove': ['Alla tua impresa servono ', 'tutti e nove', ' i moduli.'], 'segna': 'Segna tutto quello che vi fa perdere tempo.', 'cal': 'Scegli giorno e ora', 'fallito': 'Non siamo riusciti a inviarlo. Chiamaci o scrivici:',
        'unite': ('15\xa0minuti', '10\xa0a\xa0100'), 'vietate': ('RGPD', 'GDPR', 'gratis', 'CAE', 'Obralia', 'Nalanda', 'D.Lgs', 'decreto', "'"),  # l'apostrofo è quello tipografico (’)
    },
}

def testo(h):
    return re.sub(r'\s+', ' ', unescape(visible(h))).strip()

def attr(tag, nome):
    m = re.search(r'\s%s="([^"]*)"' % nome, tag)
    return m.group(1) if m else None

check(campagna.REGOLE == REGOLE_PIANO and list(campagna.REGOLE) == list(REGOLE_PIANO), 'campagna.py: la tabella risposta → moduli non coincide con quella del piano')
check(all('X' not in m for m in campagna.REGOLE.values()), 'campagna.py: nessuna singola risposta accende il modulo X (assistente)')
# «c'è chi ha bisogno di tutto»: solo chi segna tutte e sei le voci accende anche l'assistente, quindi tutti e nove i moduli
import itertools
VOCI = list(REGOLE_PIANO)
check(getattr(campagna, 'SE_TUTTE', None) == 'X', 'campagna.py: la regola «tutte le voci → assistente» deve stare accanto alla tabella')
if hasattr(campagna, 'moduli_accesi'):
    check(campagna.moduli_accesi(VOCI) == ['A', 'B', 'H', 'C', 'D', 'E', 'G', 'F', 'X'], f'campagna.py: sei voci → nove moduli, trovati {campagna.moduli_accesi(VOCI)}')
    check(campagna.moduli_accesi(list(reversed(VOCI))) == campagna.moduli_accesi(VOCI), 'campagna.py: l\'ordine delle risposte non cambia il risultato')
    for k in range(1, 6):
        for scelte in itertools.combinations(VOCI, k):
            accesi = campagna.moduli_accesi(list(scelte))
            check('X' not in accesi and sorted(accesi) == sorted({m for v in scelte for m in REGOLE_PIANO[v]}), f'campagna.py: con {scelte} l\'assistente resta spento e si accendono solo i moduli della tabella: {accesi}')
    check(campagna.moduli_accesi(VOCI[1:]) == ['B', 'H', 'C', 'D', 'E', 'G', 'F'], f'campagna.py: cinque voci → sette moduli: {campagna.moduli_accesi(VOCI[1:])}')
else:
    check(False, 'campagna.py: manca moduli_accesi(risposte), la regola scritta una volta sola')
check(set(campagna.LINGUE) == set(ATTESO), f'campagna.py: le lingue delle pagine sono italiano e spagnolo, trovate {sorted(campagna.LINGUE)}')
for l in ATTESO:
    check(l in campagna.LINGUE and list(campagna.LINGUE[l]['moduli']) == ATTESO[l]['moduli'], f'campagna.py ({l}): i nove moduli non sono quelli del Negozio OMO, nello stesso ordine')
check([p[2].strip('/') for p in campagna.PAGINE] == [p for l in ('es', 'it') for p in ATTESO[l]['pagine']],
      f'campagna.py: le pagine sono quattro, due per lingua: {[p[2] for p in campagna.PAGINE]}')
# confronto con il file del piano, quando lo si indica: PIANO_CAMPAGNA=<percorso di PIANO.md>
if os.environ.get('PIANO_CAMPAGNA'):
    piano = open(os.environ['PIANO_CAMPAGNA'], encoding='utf-8').read()
    tabella = piano.split('Regole fisse risposta', 1)[1].split('Il modulo X', 1)[0]
    letta = {m.group(1): re.findall(r'(?:^|, )([A-Z]) ', m.group(2)) for m in re.finditer(r'^\| `(\w+)` \| (.+?) \|$', tabella, re.M)}
    check(letta == campagna.REGOLE, f'la tabella risposta → moduli di PIANO.md è diversa da quella di campagna.py: {letta}')
    check(all(f'`{v}`' in piano for v in GESTIONE), 'PIANO.md: i valori della quarta domanda non sono quelli delle pagine')
for vecchia in ('es/diagnostico/acceso-obra', 'es/diagnostico/presupuestos', 'it/diagnosi/accesso-cantiere', 'it/diagnosi/preventivi'):
    check(not os.path.exists(os.path.join(SITE, *vecchia.split('/'))), f'{vecchia}: questa pagina non si genera')

for lingua, A in ATTESO.items():
  for n, (g, titolo) in A['pagine'].items():
    f = os.path.join(SITE, *n.split('/'), 'index.html')
    if not os.path.exists(f):
        check(False, f'{n}: pagina non generata')
        continue
    h = open(f, encoding='utf-8').read()
    t = testo(h)
    h1 = re.findall(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    check(len(h1) == 1, f'{n}: attesi 1 <h1>, trovati {len(h1)}')
    check(h1 and re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', '', h1[0]))).strip() == titolo, f'{n}: il titolo non è quello del piano')
    check(A['filtro'] in t, f'{n}: manca la riga filtro')
    check(t.count('Puntal') == 1 and A['puntal'] in t, f'{n}: «Puntal» deve comparire una volta, nella frase prevista')
    check(all(x in t for x in A['prova']), f'{n}: manca la riga di prova')
    check(re.search(r'<a [^>]*href="%s"[^>]*>\s*%s\s*</a>' % A['chi'], h), f'{n}: manca il link «{A["chi"][1]}» a {A["chi"][0]}')
    check(re.search(r'<a [^>]*href="%s"' % A['privacy'], h), f'{n}: manca il link all\'informativa')
    check('<meta name="robots" content="noindex">' in h, f'{n}: manca noindex')
    check(re.search(r'<html[^>]*\slang="%s"' % lingua, h), f'{n}: manca lang="{lingua}"')
    altra = ATTESO['it' if lingua == 'es' else 'es']
    check(not any(x in t for x in (altra['apri'], altra['offerta'], altra['filtro'], altra['fallito'])) and not any(x in t for _, x in altra['moduli'] if x not in dict(A['moduli']).values()),
          f'{n}: nella pagina sono rimasti testi dell\'altra lingua')
    # regole della campagna: niente prezzi, niente tracciamento, niente risorse da altri domini, niente memoria nel browser
    for bad in ('€', '&euro;', 'fbq', 'connect.facebook.net', 'googletagmanager', 'googleapis', 'gstatic', 'cdnjs', 'localStorage', 'sessionStorage', 'document.cookie', '{{'):
        check(bad not in h, f'{n}: contiene «{bad}»')
    for bad in ('—', '!', '¡') + A['vietate']:
        check(bad not in t, f'{n}: nel testo compare «{bad}»')
    check(not re.search(r'<script[^>]*\ssrc=', h), f'{n}: script esterno al documento')
    check(not re.search(r'<(?:iframe|video|audio|object|embed)\b', h), f'{n}: contenuto incorporato')
    for tag in re.findall(r'<(?:link|img|source)\b[^>]*>', h):
        ref = attr(tag, 'href') or attr(tag, 'src') or ''
        check(ref.startswith('/') and not ref.startswith('//'), f'{n}: risorsa non servita dal sito: {ref}')
        check(os.path.exists(os.path.join(SITE, ref.lstrip('/'))), f'{n}: risorsa mancante {ref}')
    for ref in re.findall(r'url\(([^)]+)\)', h):
        ref = ref.strip('\'"')
        check(ref.startswith('/assets/') and os.path.exists(os.path.join(SITE, ref.lstrip('/'))), f'{n}: url() non servito dal sito: {ref}')
    # tutti gli indirizzi esterni scritti nella pagina: solo quelli previsti
    for u in set(re.findall(r'https?://[^\s"\'<>)]+', h)):
        check(u.startswith((SERVIZIO, 'https://cal.com/eleonora-saccucci-aveswz/15min?ref=pagina-', 'https://wa.me/34610453471')), f'{n}: indirizzo esterno non previsto {u}')
    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', h)
    check(csp and "default-src 'none'" in csp.group(1) and f'connect-src {SERVIZIO}' in csp.group(1) and "'unsafe-inline'" not in csp.group(1), f'{n}: manca la Content-Security-Policy stretta')
    check(not re.search(r'<[a-z][^>]*\sstyle="', h), f'{n}: nessuno stile scritto dentro i tag (la Content-Security-Policy lo bloccherebbe)')

    # il test: dati della pagina
    mtag = re.search(r'<main\b[^>]*\bid="test"[^>]*>', h)
    check(mtag, f'{n}: manca il test')
    if not mtag:
        continue
    mtag = mtag.group(0)
    check(attr(mtag, 'data-gancio') == g and attr(mtag, 'data-lingua') == lingua, f'{n}: gancio o lingua sbagliati nei dati della pagina')
    check(attr(mtag, 'data-api') == SERVIZIO, f'{n}: indirizzo del servizio contatti sbagliato')
    check(attr(mtag, 'data-paso') == '0', f'{n}: il test deve partire dalla schermata di apertura')
    messaggi = unescape(attr(mtag, 'data-textos') or '')
    check(messaggi.startswith('{') and not any(bad in messaggi for bad in ('—', '!', '¡', '€', "'")), f'{n}: messaggi del test mancanti o con caratteri non ammessi')
    check(all(x in messaggi for x in A['messaggi']), f'{n}: nei messaggi mancano {[x for x in A["messaggi"] if x not in messaggi]}')
    # nessun limite alle scelte della domanda a risposta multipla: da una a sei voci, quindi fino a otto moduli accesi
    check(not re.search(r'hasta tres|massimo tre|una, dos o tres|una, due o tre', messaggi + t), f'{n}: resta un testo che parla del limite di tre scelte')
    try:
        frasi = json.loads(messaggi)['resultados']
    except (ValueError, KeyError):
        frasi = []
    check(len(frasi) == 10 and all(len(x) == 3 and x[1] for x in frasi[1:]), f'{n}: serve una frase del risultato per ogni caso, da uno a nove moduli')
    check(all(x[2].startswith(',') for x in frasi[1:5]) and all(x[2] == '.' for x in frasi[5:9]), f'{n}: «non tutti e nove» si dice solo fino a quattro moduli')
    check(frasi[9:] == [A['nove']], f'{n}: frase con tutti e nove i moduli: {frasi[9:]}')
    check(attr(mtag, 'data-todas') == 'X', f'{n}: alla pagina deve arrivare la regola «tutte e sei le voci accendono anche l\'assistente»')
    try:
        regole = json.loads(unescape(attr(mtag, 'data-reglas') or ''))
    except ValueError:
        regole = None
    check(regole == campagna.REGOLE, f'{n}: le regole arrivate alla pagina non sono quelle di campagna.py')

    # sette schermate, una alla volta: all'inizio si vede solo l'apertura
    schermate = re.findall(r'<section\b[^>]*class="pantalla"[^>]*>', h)
    check([attr(s, 'id') for s in schermate] == ['s-inicio', 's-personas', 's-problemas', 's-gestion', 's-papel', 's-resultado', 's-gracias'], f'{n}: attese sette schermate, trovate {[attr(s, "id") for s in schermate]}')
    check(all((' hidden' in s) == (attr(s, 'id') != 's-inicio') for s in schermate), f'{n}: all\'inizio si deve vedere solo l\'apertura')
    for tid in ('t-inicio', 't-personas', 't-problemas', 't-gestion', 't-papel', 't-resultado', 't-gracias'):
        tt = re.search(r'<h[12]\b[^>]*\bid="%s"[^>]*>' % tid, h)
        check(tt and attr(tt.group(0), 'tabindex') == '-1', f'{n}: il titolo {tid} deve poter ricevere il fuoco')
    domande = [re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', '', x))).strip() for x in re.findall(r'<h2 class="pregunta"[^>]*>(.*?)</h2>', h, re.S)]
    check(domande == A['domande'], f'{n}: le quattro domande non sono quelle previste: {domande}')
    for frase in (A['apri'], A['quattro'], A['segna'], A['offerta'], A['grazie'], A['no'], A['dopo']):
        check(frase in t, f'{n}: manca «{frase}»')
    bottoni = re.findall(r'<button\b[^>]*>', h)
    check(bottoni and all(attr(b, 'type') in ('button', 'submit') for b in bottoni), f'{n}: ogni tasto dichiara il suo tipo')
    check(re.search(r'<button\b[^>]*\bid="empezar"[^>]*>\s*%s\s*</button>' % re.escape(A['apri']), h), f'{n}: manca il tasto di apertura')
    check(re.search(r'<button\b[^>]*\bid="atras"[^>]*>', h) and re.search(r'\bid="paso"', h), f'{n}: mancano il tasto per tornare indietro o l\'avanzamento')
    scelte = {}
    for b in bottoni:
        if attr(b, 'class') == 'opcion':
            scelte.setdefault(attr(b, 'data-grupo'), []).append(attr(b, 'data-valor'))
            check(attr(b, 'type') == 'button' and attr(b, 'aria-pressed') == 'false', f'{n}: scelta senza stato dichiarato: {b}')
    check(scelte == {'lavoratori': LAVORATORI, 'problemi': list(REGOLE_PIANO), 'gestione': GESTIONE, 'ruolo': RUOLI}, f'{n}: le scelte del test non sono quelle del piano: {scelte}')
    etichette = [re.sub(r'\s+', ' ', unescape(x)).strip() for x in re.findall(r'<button\b[^>]*data-grupo="gestione"[^>]*>(.*?)</button>', h, re.S)]
    check(etichette == A['gestione'], f'{n}: le risposte della quarta domanda non sono quelle previste: {etichette}')
    check(re.search(r'<p\b[^>]*id="avisoProblemas"[^>]*role="status"', h), f'{n}: manca la riga che avvisa se non si segna nulla')
    check(len(re.findall(r'<span></span>', re.search(r'id="tramos"[^>]*>(.*?)</div>', h, re.S).group(1))) == 4, f'{n}: l\'avanzamento ha quattro tratti, uno per domanda')

    # risultato: i nove moduli del Negozio OMO, l'assistente mai acceso
    lista = re.search(r'<ul\b[^>]*\bid="modulos"[^>]*>(.*?)</ul>', h, re.S)
    voci = re.findall(r'<li\b([^>]*)>(.*?)</li>', lista.group(1), re.S) if lista else []
    nomi = [(attr(a, 'data-modulo'), re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', c))).strip()) for a, c in voci]
    check([m for m, _ in nomi] == [m for m, _ in A['moduli']] and all(x.startswith(nome) for (_, x), (_, nome) in zip(nomi, A['moduli'])), f'{n}: i nove moduli non sono quelli del Negozio OMO: {nomi}')
    check(voci and attr(voci[-1][0], 'data-estado') == 'luego' and A['dopo'] in nomi[-1][1], f'{n}: l\'assistente deve comparire come «{A["dopo"]}»')

    # contatto: nome, telefono o email, consenso; le altre risposte arrivano dal test
    form = re.search(r'<form\b[^>]*>.*?</form>', h, re.S)
    check(form, f'{n}: manca il modulo del contatto')
    if not form:
        continue
    fh = form.group(0)
    ftag = re.match(r'<form\b[^>]*>', fh).group(0)
    check(attr(ftag, 'id') == 'dx' and attr(ftag, 'method') == 'post', f'{n}: il modulo deve essere «post» (mai dati personali nell\'indirizzo)')
    inputs = re.findall(r'<input\b[^>]*>', fh)
    per_nome = {}
    for i in inputs:
        per_nome.setdefault(attr(i, 'name'), []).append(i)
    check(set(per_nome) == {'nome', 'contacto', 'consenso', 'sito'} and len(inputs) == 4, f'{n}: campi inattesi nel contatto {sorted(per_nome, key=str)}')
    check(all(attr(per_nome[c][0], 'type') == 'text' for c in ('nome', 'contacto') if c in per_nome), f'{n}: nome e «telefono o email» sono campi di testo')
    cons = per_nome.get('consenso', [])
    check(len(cons) == 1 and attr(cons[0], 'type') == 'checkbox' and ' required' in cons[0] and ' checked' not in cons[0], f'{n}: consenso obbligatorio e non preselezionato')
    trap = per_nome.get('sito', [])
    check(len(trap) == 1 and attr(trap[0], 'tabindex') == '-1' and attr(trap[0], 'autocomplete') == 'off', f'{n}: manca il campo trappola')
    check(re.search(r'<div class="trampa" aria-hidden="true">(?:(?!</div>).)*name="sito"', fh, re.S) and re.search(r'\.trampa\{[^}]*position:absolute[^}]*left:-\d{4,}px', h), f'{n}: il campo trappola deve essere nascosto')
    for i in inputs:
        check(attr(i, 'id') and re.search(r'<label\b[^>]*\sfor="%s"' % re.escape(attr(i, 'id') or '-'), fh), f'{n}: campo senza etichetta: {i}')
    check(len(re.findall(r'<button\b[^>]*type="submit"', h)) == 1 and len(re.findall(r'<button\b[^>]*type="submit"', fh)) == 1, f'{n}: un solo tasto di invio, dentro il modulo')
    # dopo l'invio: ringraziamento con Cal.com nella stessa scheda, con lingua e gancio nel riferimento; se non riesce: telefono, WhatsApp, email
    cal = re.search(r'<a\b[^>]*href="https://cal\.com/eleonora-saccucci-aveswz/15min\?ref=pagina-%s-%s"[^>]*>\s*%s\s*</a>' % (lingua, g, re.escape(A['cal'])), h)
    check(cal and 'target=' not in cal.group(0), f'{n}: tasto «{A["cal"]}» verso Cal.com (ref=pagina-{lingua}-{g}), nella stessa scheda')
    check('target="_blank"' not in h, f'{n}: nessun link deve aprire un\'altra scheda (browser interno di Facebook e Instagram)')
    check(re.search(r'id="fallo"[^>]*\shidden', h) and A['fallito'] in t, f'{n}: avviso di invio non riuscito mancante')
    check('href="tel:+34610453471"' in h and '+34 610 453 471' in t and 'href="mailto:info@omosupport.com' in h and 'href="https://wa.me/34610453471' in h, f'{n}: mancano telefono, WhatsApp o email di OMO')
    check(f'{lingua}-{g}' in urllib.parse.unquote(re.search(r'href="(https://wa\.me/[^"]+)"', h).group(1)) and f'{lingua}-{g}' in urllib.parse.unquote(re.search(r'href="(mailto:[^"]+)"', h).group(1)),
          f'{n}: i messaggi già scritti di WhatsApp ed email devono dire lingua e gancio')
    check('<noscript>' in h, f'{n}: manca l\'alternativa senza JavaScript')
    # accessibilità e tocco (revisione web-design-guidelines)
    check(re.search(r'<p\b[^>]*id="estado"[^>]*role="status"[^>]*aria-live="polite"', h), f'{n}: manca la riga di stato per i lettori di schermo')
    check('touch-action:manipulation' in h, f'{n}: manca touch-action sui comandi')
    check('outline:none' not in h and 'outline:0' not in h, f'{n}: non si toglie mai il contorno del fuoco')
    check('translate="no">Ediliziacrobatica · Alsina</b>' in h and re.search(r'class="marca" translate="no"', h), f'{n}: i nomi propri non vanno tradotti dal browser')
    check(all(x in unescape(h) for x in A['unite']), f'{n}: le cifre non devono andare a capo staccate dalla loro parola')
    check(('animation' not in h and 'transition' not in h) or 'prefers-reduced-motion' in h, f'{n}: il movimento deve rispettare «prefers-reduced-motion»')
    check(all(re.fullmatch(r'(?:(?:from|to|\d+%)\{(?:opacity|transform):[^;{}]+\})+', k) for k in re.findall(r'@keyframes \w+\{((?:[^{}]*\{[^{}]*\})*)\}', h)), f'{n}: le animazioni muovono solo opacità e trasformazioni')

PRIV = {'it': ALL['it/privacy'], 'es': ALL['es/privacidad'], 'en': ALL['en/privacy']}
check('no guarda nada en la web' not in PRIV['es'], 'privacidad: resta «no guarda nada en la web»')
for w in ('Supabase', 'Vercel', 'Resend', 'Estados Unidos', 'Meta', 'Cal.com', 'Facebook', 'Instagram'):
    check(w in testo(PRIV['es']), f'privacidad: manca «{w}»')
for l, parole in (('it', ('Supabase', 'Vercel', 'Resend', 'Stati Uniti', 'Facebook', 'Cal.com')), ('en', ('Supabase', 'Vercel', 'Resend', 'United States', 'Facebook', 'Cal.com'))):
    for w in parole:
        check(w in testo(PRIV[l]), f'{l}/privacy: manca «{w}»')
# le risposte del test (quattro, dall'1/12) si salvano senza dati che identificano; se si lascia il contatto, lo accompagnano
for l, parole in (('es', ('Respuestas del test', 'test de cuatro preguntas', 'cómo lo lleváis hoy', 'esas cuatro respuestas', 'sin ningún dato que te identifique', 'esas respuestas lo acompañan')),
                  ('it', ('Risposte del test', 'test di quattro domande', 'come lo gestite oggi', 'quelle quattro risposte', 'senza alcun dato che ti identifichi', 'quelle risposte lo accompagnano')),
                  ('en', ('Test answers', 'four-question test', 'how you manage it today', 'those four answers', 'nothing that identifies you', 'those answers go with it'))):
    for w in parole:
        check(w in testo(PRIV[l]), f'{l}/privacy: manca «{w}»')
    for w in ('tres preguntas', 'tres respuestas', 'tre domande', 'tre risposte', 'three-question', 'three answers'):
        check(w not in testo(PRIV[l]), f'{l}/privacy: resta «{w}»')
# le pagine della diagnosi ora sono anche in italiano: nessun testo legale può più dire che sono solo in spagnolo
for p in ('it/privacy', 'it/cookie', 'en/privacy', 'en/cookies'):
    check(not re.search(r'che sono in spagnolo|\(in spagnolo\)|which are in Spanish|\(in Spanish\)', testo(ALL[p])), f'{p}: dice ancora che le pagine della diagnosi sono solo in spagnolo')
# la cookie policy non può più dire «nessuna analisi del traffico» senza nominare il contatore delle pagine «diagnóstico»
for p, w in (('it/cookie', 'conteggio nostro delle visite'), ('es/cookies', 'recuento propio de las visitas'), ('en/cookies', 'our own count of visits')):
    check(w in testo(ALL[p]), f'{p}: manca il contatore delle pagine «diagnóstico»')
DATA_NUOVA = {'it': 'Ultimo aggiornamento: 1 dicembre 2026', 'es': 'Última actualización: 1 de diciembre de 2026', 'en': 'Last updated: 1 December 2026'}
for name, h in ALL.items():
    if '/' in name:
        l = name[:2]
        check(DATA_NUOVA[l] in h, f'{name}: la data non è quella nuova')
        check(not re.search(r'22 ottobre|22 de octubre|22 October|29 novembre|29 de noviembre|29 November|30 novembre|30 de noviembre|30 November', h), f'{name}: resta una data vecchia')
        # frasi che non si possono sostenere (regole di Ele)
        for bad in ('conforme al RGPD', 'conforme al GDPR', 'GDPR compliant', 'compliant with the GDPR', 'no salen de la UE', 'non escono dall\'UE', 'never leave the EU', 'Resend (UE)', 'Resend (EU)'):
            check(bad not in h, f'{name}: frase non ammessa «{bad}»')

print('\n'.join(fail) if fail else 'OK: tutti i controlli passati')
sys.exit(1 if fail else 0)
