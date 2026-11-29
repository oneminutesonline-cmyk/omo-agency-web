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

# --- campagna Meta Spagna (dicembre 2026): quattro pagine «diagnóstico» e informativa ---
# Unica fonte dei ganci: PIANO.md della campagna. Il titolo deve restare uguale su immagine, annuncio e pagina.
GANCI = {
    'documentos': ('g1', 'Un documento caducado te deja fuera de la obra.'),
    'modulos': ('g2', 'No necesitas un ERP. Necesitas tres módulos.'),
    'acceso-obra': ('g3', '¿Quién puede entrar hoy en tu obra?'),
    'presupuestos': ('g4', '¿Cuántos presupuestos enviaste y nunca volviste a llamar?'),
}
OFFERTA = 'Diagnóstico gratuito de 15 minutos: te decimos qué módulos necesita tu empresa y cuáles no.'
SERVIZIO = 'https://omo-demo-lead-omo.vercel.app'

def testo(h):
    return re.sub(r'\s+', ' ', unescape(visible(h))).strip()

def attr(tag, nome):
    m = re.search(r'\s%s="([^"]*)"' % nome, tag)
    return m.group(1) if m else None

for slug, (g, titolo) in GANCI.items():
    n = f'diagnostico/{slug}'
    f = os.path.join(SITE, 'es', 'diagnostico', slug, 'index.html')
    if not os.path.exists(f):
        check(False, f'{n}: pagina non generata')
        continue
    h = open(f, encoding='utf-8').read()
    t = testo(h)
    h1 = re.findall(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    check(len(h1) == 1, f'{n}: attesi 1 <h1>, trovati {len(h1)}')
    check(h1 and re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', '', h1[0]))).strip() == titolo, f'{n}: il titolo non è quello del piano')
    check(OFFERTA in t, f'{n}: manca l\'offerta unica')
    check('Para constructoras de 10 a 100 trabajadores' in t, f'{n}: manca la riga filtro')
    check(t.count('Puntal') == 1 and 'Puntal, el sistema por módulos de OMO Agency' in t, f'{n}: «Puntal» deve comparire una volta, nella frase prevista')
    check('Ya trabajan con nosotros' in t and 'Ediliziacrobatica · Alsina' in t, f'{n}: manca la riga di prova')
    check(re.search(r'<a [^>]*href="/es/"[^>]*>\s*Quiénes somos\s*</a>', h), f'{n}: manca il link «Quiénes somos» a /es/')
    check(re.search(r'<a [^>]*href="/es/privacidad/"', h), f'{n}: manca il link all\'informativa')
    check('<meta name="robots" content="noindex">' in h, f'{n}: manca noindex')
    check(re.search(r'<html[^>]*\slang="es"', h), f'{n}: manca lang="es"')
    # regole della campagna: niente prezzi, niente tracciamento, niente risorse da altri domini, niente memoria nel browser
    for bad in ('€', '&euro;', 'fbq', 'connect.facebook.net', 'googletagmanager', 'googleapis', 'gstatic', 'cdnjs', 'localStorage', 'sessionStorage', 'document.cookie', '{{'):
        check(bad not in h, f'{n}: contiene «{bad}»')
    for bad in ('—', '!', '¡', 'RGPD', 'GDPR', 'gratis'):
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

    # modulo
    form = re.search(r'<form\b[^>]*>.*?</form>', h, re.S)
    check(form, f'{n}: manca il modulo')
    if not form:
        continue
    fh = form.group(0)
    ftag = re.match(r'<form\b[^>]*>', fh).group(0)
    check(attr(ftag, 'data-gancio') == g, f'{n}: etichetta del gancio sbagliata nel modulo')
    check(attr(ftag, 'data-api') == SERVIZIO, f'{n}: indirizzo del servizio contatti sbagliato')
    check(attr(ftag, 'method') == 'post', f'{n}: il modulo deve essere «post» (mai dati personali nell\'indirizzo)')
    messaggi = unescape(attr(ftag, 'data-textos') or '')
    check(messaggi.startswith('{') and not any(bad in messaggi for bad in ('—', '!', '¡', '€')), f'{n}: messaggi del modulo mancanti o con caratteri non ammessi')
    inputs = re.findall(r'<input\b[^>]*>', fh)
    per_nome = {}
    for i in inputs:
        per_nome.setdefault(attr(i, 'name'), []).append(i)
    for campo, tipo in (('nome', 'text'), ('telefono', 'tel'), ('email', 'email')):
        check(len(per_nome.get(campo, [])) == 1 and attr(per_nome[campo][0], 'type') == tipo, f'{n}: campo {campo} mancante o di tipo sbagliato')
    check(sorted(attr(i, 'value') for i in per_nome.get('ruolo', [])) == ['administracion', 'documentos_prl', 'encargado', 'otro', 'titular'], f'{n}: ruolo deve avere le 5 scelte del piano')
    check(sorted(attr(i, 'value') for i in per_nome.get('lavoratori', [])) == ['10_100', 'mas_100', 'menos_10'], f'{n}: lavoratori deve avere le 3 scelte del piano')
    check(all(attr(i, 'type') == 'radio' for i in per_nome.get('ruolo', []) + per_nome.get('lavoratori', [])), f'{n}: ruolo e lavoratori devono essere scelte singole')
    cons = per_nome.get('consenso', [])
    check(len(cons) == 1 and attr(cons[0], 'type') == 'checkbox' and ' required' in cons[0] and ' checked' not in cons[0], f'{n}: consenso obbligatorio e non preselezionato')
    trap = per_nome.get('sito', [])
    check(len(trap) == 1 and attr(trap[0], 'tabindex') == '-1' and attr(trap[0], 'autocomplete') == 'off', f'{n}: manca il campo trappola')
    check(re.search(r'<div class="trampa" aria-hidden="true">(?:(?!</div>).)*name="sito"', fh, re.S) and re.search(r'\.trampa\{[^}]*position:absolute[^}]*left:-\d{4,}px', h), f'{n}: il campo trappola deve essere nascosto')
    check(set(per_nome) == {'nome', 'telefono', 'email', 'ruolo', 'lavoratori', 'consenso', 'sito'}, f'{n}: campi inattesi {sorted(set(per_nome), key=str)}')
    for i in inputs:
        check(attr(i, 'id') and re.search(r'<label\b[^>]*\sfor="%s"' % re.escape(attr(i, 'id') or '-'), fh), f'{n}: campo senza etichetta: {i}')
    check(len(re.findall(r'<legend\b', fh)) == 2, f'{n}: ruolo e lavoratori devono avere la loro <legend>')
    bottoni = re.findall(r'<button\b[^>]*>', h)
    check(len(bottoni) == 1 and attr(bottoni[0], 'type') == 'submit', f'{n}: nella pagina ci deve essere un solo tasto')
    # dopo l'invio: «Gracias» con Cal.com nella stessa scheda; se non riesce: telefono, WhatsApp, email
    cal = re.search(r'<a\b[^>]*href="https://cal\.com/eleonora-saccucci-aveswz/15min\?ref=pagina-%s"[^>]*>\s*Elegir día y hora\s*</a>' % g, h)
    check(cal and 'target=' not in cal.group(0), f'{n}: tasto «Elegir día y hora» verso Cal.com (ref=pagina-{g}), nella stessa scheda')
    check('target="_blank"' not in h, f'{n}: nessun link deve aprire un\'altra scheda (browser interno di Facebook e Instagram)')
    check(re.search(r'id="gracias"[^>]*\shidden', h) and 'Gracias' in t, f'{n}: schermata «Gracias» mancante o visibile dall\'inizio')
    check(re.search(r'id="fallo"[^>]*\shidden', h) and 'No hemos podido enviarlo. Llámanos o escríbenos:' in t, f'{n}: avviso di invio non riuscito mancante')
    check('href="tel:+34610453471"' in h and '+34 610 453 471' in t and 'href="mailto:info@omosupport.com' in h and 'href="https://wa.me/34610453471' in h, f'{n}: mancano telefono, WhatsApp o email di OMO')
    check('<noscript>' in h, f'{n}: manca l\'alternativa senza JavaScript')
    # accessibilità e tocco (revisione web-design-guidelines)
    check(re.search(r'<p\b[^>]*id="estado"[^>]*role="status"[^>]*aria-live="polite"', h), f'{n}: manca la riga di stato per i lettori di schermo')
    check('touch-action:manipulation' in h, f'{n}: manca touch-action sui comandi')
    check('outline:none' not in h and 'outline:0' not in h, f'{n}: non si toglie mai il contorno del fuoco')
    check('<div class="marca" translate="no">' in h and '<b translate="no">Ediliziacrobatica · Alsina</b>' in h, f'{n}: i nomi propri non vanno tradotti dal browser')
    check('15\xa0minutos' in unescape(h) and '10\xa0a\xa0100' in unescape(h), f'{n}: le cifre non devono andare a capo staccate dalla loro parola')

PRIV = {'it': ALL['it/privacy'], 'es': ALL['es/privacidad'], 'en': ALL['en/privacy']}
check('no guarda nada en la web' not in PRIV['es'], 'privacidad: resta «no guarda nada en la web»')
for w in ('Supabase', 'Vercel', 'Resend', 'Estados Unidos', 'Meta', 'Cal.com', 'Facebook', 'Instagram'):
    check(w in testo(PRIV['es']), f'privacidad: manca «{w}»')
for l, parole in (('it', ('Supabase', 'Vercel', 'Resend', 'Stati Uniti', 'Facebook', 'Cal.com')), ('en', ('Supabase', 'Vercel', 'Resend', 'United States', 'Facebook', 'Cal.com'))):
    for w in parole:
        check(w in testo(PRIV[l]), f'{l}/privacy: manca «{w}»')
# la cookie policy non può più dire «nessuna analisi del traffico» senza nominare il contatore delle pagine «diagnóstico»
for p, w in (('it/cookie', 'conteggio nostro delle visite'), ('es/cookies', 'recuento propio de las visitas'), ('en/cookies', 'our own count of visits')):
    check(w in testo(ALL[p]), f'{p}: manca il contatore delle pagine «diagnóstico»')
DATA_NUOVA = {'it': 'Ultimo aggiornamento: 29 novembre 2026', 'es': 'Última actualización: 29 de noviembre de 2026', 'en': 'Last updated: 29 November 2026'}
for name, h in ALL.items():
    if '/' in name:
        l = name[:2]
        check(DATA_NUOVA[l] in h, f'{name}: la data non è quella nuova')
        check('22 ottobre' not in h and '22 de octubre' not in h and '22 October' not in h, f'{name}: resta la data vecchia')
        # frasi che non si possono sostenere (regole di Ele)
        for bad in ('conforme al RGPD', 'conforme al GDPR', 'GDPR compliant', 'compliant with the GDPR', 'no salen de la UE', 'non escono dall\'UE', 'never leave the EU', 'Resend (UE)', 'Resend (EU)'):
            check(bad not in h, f'{name}: frase non ammessa «{bad}»')

print('\n'.join(fail) if fail else 'OK: tutti i controlli passati')
sys.exit(1 if fail else 0)
