"""Controlli deterministici sul sito generato (python tests/test_sito.py).
Costruisce il sito e verifica: nessun servizio esterno caricato, italiano senza pezzi spagnoli,
prenotazione e banner presenti in ogni lingua, tutti gli asset locali esistono."""
import os, re, subprocess, sys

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

print('\n'.join(fail) if fail else 'OK: tutti i controlli passati')
sys.exit(1 if fail else 0)
