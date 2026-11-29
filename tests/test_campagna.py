"""Prove di comportamento delle pagine «diagnóstico» in un browser vero (python tests/test_campagna.py).

Apre le pagine generate con Chrome senza finestra, larghe come un telefono (375 px).
Le chiamate al servizio contatti NON partono mai: `fetch` viene sostituito nella pagina da una finta che
registra le chiamate e risponde come deciso dalla prova (200, 400, 429, 500, rete assente, risposta che non
arriva). In più l'indirizzo del servizio viene cambiato in uno che non risponde, così nemmeno un errore
della prova può scrivere nel servizio vero.

Schermate per la rilettura:  python tests/test_campagna.py --foto <cartella>
Se Chrome o Edge non ci sono, la prova viene saltata (esce con 0 e lo scrive).
"""
import http.server, json, os, re, subprocess, sys, tempfile, threading, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from html import escape, unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, '_site')
SERVIZIO = 'https://omo-demo-lead-omo.vercel.app'
MORTO = 'http://127.0.0.1:9'  # porta «discard»: nessuno risponde
BROWSER = [r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
           '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
           '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
PAGINE = {'g1': 'documentos', 'g2': 'modulos', 'g3': 'acceso-obra', 'g4': 'presupuestos'}

# Finta di fetch: registra ogni chiamata e risponde secondo il modo scelto.
FINTA = """<script>(function(){
  var modo = %s;
  window.__chiamate = [];
  window.fetch = function(u, o){
    window.__chiamate.push({u: String(u), metodo: o && o.method, tipo: o && o.headers && o.headers['Content-Type'], corpo: o && o.body ? JSON.parse(o.body) : null});
    if (String(u).indexOf('/api/campagna/evento') > -1) return Promise.resolve({ok: true, status: 200, json: function(){ return Promise.resolve({ok: true}); }});
    if (modo === 'rete') return Promise.reject(new TypeError('Failed to fetch'));
    if (modo === 'attesa') return new Promise(function(){});
    var s = Number(modo);
    return Promise.resolve({ok: s >= 200 && s < 300, status: s, json: function(){ return Promise.resolve(s === 200 ? {ok: true, id: 'prova'} : {ok: false}); }});
  };
})();</script>"""

# Dati inventati. Il telefono è scritto «come viene» apposta.
COMPILA = """
  function metti(id, v){ var e = document.getElementById(id); e.focus(); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }
  function scegli(id){ var e = document.getElementById(id); e.checked = true; e.dispatchEvent(new Event('change', {bubbles: true})); }
  function compila(){ metti('f-nome', 'Marta Prueba'); metti('f-telefono', '+34 600 00 00 00'); scegli('f-ruolo-encargado'); scegli('f-lav-10_100'); scegli('f-consenso'); }
  var tasto = document.querySelector('#dx button[type=submit]');
"""
AZIONI = {
    'carica': '',
    'vuoto': 'tasto.click();',
    'campo': "metti('f-nome', 'Marta Prueba'); metti('f-telefono', '612 34'); metti('f-email', 'marta@'); tasto.click();",
    'invia': 'compila(); tasto.click(); tasto.click(); document.getElementById("dx").requestSubmit();',
}
FINE = """<script>(function(){%s
  %s
  (document.fonts && document.fonts.ready || Promise.resolve()).then(function(){ setTimeout(function(){
    function visibile(id){ var e = document.getElementById(id); return !!e && !e.hidden && e.getClientRects().length > 0; }
    var r = {
      chiamate: window.__chiamate, modulo: visibile('dx'), grazie: visibile('gracias'), fallito: visibile('fallo'),
      tasto: {spento: tasto.disabled, testo: tasto.textContent.trim()},
      errori: [].map.call(document.querySelectorAll('#dx .error'), function(e){ return e.textContent.trim() ? e.id : ''; }).filter(String),
      nonValidi: [].map.call(document.querySelectorAll('#dx [aria-invalid=true]'), function(e){ return e.id; }),
      fuoco: document.activeElement && document.activeElement.id,
      valori: {nome: document.getElementById('f-nome').value, telefono: document.getElementById('f-telefono').value, consenso: document.getElementById('f-consenso').checked},
      pista: (document.getElementById('falloPista') || {}).textContent || '',
      stato: (document.getElementById('estado') || {}).textContent || '',
      largo: document.documentElement.scrollWidth > window.innerWidth
    };
    var p = document.createElement('pre'); p.id = '__esito'; p.hidden = true; p.textContent = JSON.stringify(r); document.body.appendChild(p);
    /* nelle schermate: come la vede chi tocca lo schermo, senza il contorno del fuoco su «Gracias» e sull'avviso */
    if (/[?&]foto=1/.test(location.search) && /^(gracias|fallo)$/.test(r.fuoco || '')) document.activeElement.blur();
  }, 400); });
})();</script>"""

# Chrome senza finestra non scende sotto i 500 px di larghezza: la pagina si apre dentro una cornice larga quanto serve
# (375 px = telefono). La cornice copia l'esito della prova nel proprio documento, che è quello che Chrome stampa.
CORNICE = """<!doctype html><html lang="it"><head><meta charset="utf-8"><title>prova</title></head>
<body style="margin:0;background:#1C2226"><iframe id="m" src="%s" style="display:block;border:0;width:%dpx;height:%dpx"></iframe>
<script>var m=document.getElementById('m'),giri=0;m.addEventListener('load',function guarda(){
  var d=m.contentDocument,e=d.getElementById('__esito');
  if(!e&&++giri<40){setTimeout(guarda,100);return;}  /* aspetta l'esito della prova, al massimo 4 secondi */
  var p=document.createElement('pre');p.id='__esito_cornice';p.hidden=true;
  p.textContent=JSON.stringify({esito:e?JSON.parse(e.textContent):null,js:d.documentElement.classList.contains('js'),alto:d.documentElement.scrollHeight});
  document.body.appendChild(p);});</script></body></html>"""


class Mano(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def manda(self, dati, tipo):
        self.send_response(200)
        self.send_header('Content-Type', tipo + ('; charset=utf-8' if tipo.startswith('text/') else ''))
        self.send_header('Content-Length', str(len(dati)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(dati)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == '/__cornice':
            self.manda((CORNICE % (escape(q['u'][0], quote=True), int(q['w'][0]), int(q['h'][0]))).encode('utf-8'), 'text/html')
            return
        f = os.path.normpath(os.path.join(SITE, urllib.parse.unquote(u.path).lstrip('/')))
        if os.path.isdir(f):
            f = os.path.join(f, 'index.html')
        if not f.startswith(SITE + os.sep) or not os.path.isfile(f):  # mai file fuori da _site
            self.send_error(404)
            return
        dati = open(f, 'rb').read()
        if f.endswith('.html') and 'prova' in q:
            h = dati.decode('utf-8').replace(SERVIZIO, MORTO)
            if 'senzafont' in q:  # caratteri del sito non arrivati e nessun carattere stretto installato (telefono Android): resta quello generico, più largo
                h = re.sub(r'@font-face\s*\{[^}]*\}', '', h).replace("'Arial Narrow',Impact,", '')
            if q['prova'][0] != 'csp':  # «csp»: pagina com'è (solo l'indirizzo cambiato), per provare che lo script parte con la sua regola
                h = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', h)
                h = h.replace('<head>', '<head>' + FINTA % json.dumps(q.get('modo', ['200'])[0]), 1)
                h = h.replace('</body>', FINE % (COMPILA, AZIONI[q['prova'][0]]) + '</body>', 1)
            dati = h.encode('utf-8')
        self.manda(dati, self.guess_type(f))


def chrome(browser, args, url):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profilo:
        return subprocess.run([browser, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
                               '--force-device-scale-factor=1', '--virtual-time-budget=8000', f'--user-data-dir={profilo}'] + args + [url],
                              capture_output=True, timeout=120).stdout.decode('utf-8', 'replace')


def cornice(base, gancio, prova, modo, largo, alto, extra=''):
    u = f'/es/diagnostico/{PAGINE[gancio]}/?prova={prova}&modo={modo}{extra}'
    return f'{base}/__cornice?w={largo}&h={alto}&u=' + urllib.parse.quote(u, safe='')


def esito(browser, base, gancio, prova, modo='200', largo=375, extra=''):
    """Apre la pagina in una cornice larga `largo`: restituisce {'esito': …, 'js': …, 'alto': …}, o None se non risponde."""
    for _ in range(3):  # con più Chrome aperti insieme ogni tanto uno non risponde: si riprova
        dom = chrome(browser, ['--dump-dom', '--window-size=1300,900'], cornice(base, gancio, prova, modo, largo, 900, extra))
        m = re.search(r'<pre id="__esito_cornice"[^>]*>(.*?)</pre>', dom, re.S)
        if m:
            return json.loads(unescape(m.group(1)))
    return None


def prove(browser, base):
    fail = []

    def check(ok, msg):
        if not ok:
            fail.append(msg)

    casi = [('g1', 'carica', '200'), ('g1', 'vuoto', '200'), ('g1', 'campo', '200'), ('g1', 'invia', '200'), ('g1', 'invia', 'attesa'),
            ('g1', 'invia', 'rete'), ('g1', 'invia', '400'), ('g1', 'invia', '429'), ('g1', 'invia', '500'), ('g3', 'invia', '200')]
    with ThreadPoolExecutor(4) as ex:
        R = dict(zip(casi, ex.map(lambda c: esito(browser, base, *c), casi)))
        csp = ex.submit(esito, browser, base, 'g1', 'csp').result()
        altre = {(g, w, x): ex.submit(esito, browser, base, g, 'carica', '200', w, x) for g in PAGINE for w, x in ((320, ''), (1280, ''), (320, '&senzafont=1'), (375, '&senzafont=1'))}
        altre = {k: v.result() for k, v in altre.items()}
    for c, r in R.items():
        check(r and r['esito'], f'{c}: la pagina non ha dato esito')
    if fail:
        return fail
    R = {c: r['esito'] for c, r in R.items()}
    lead = lambda r: [c for c in r['chiamate'] if c['u'].endswith('/api/campagna')]
    eventi = lambda r: [c['corpo'] for c in r['chiamate'] if c['u'].endswith('/api/campagna/evento')]

    r = R[('g1', 'carica', '200')]
    check(eventi(r) == [{'gancio': 'g1', 'evento': 'visita'}] and not lead(r), f'al caricamento deve partire solo «visita»: {r["chiamate"]}')
    check(r['modulo'] and not r['grazie'] and not r['fallito'] and not r['errori'], 'stato iniziale: solo il modulo, senza errori')
    check(not r['tasto']['spento'] and r['tasto']['testo'] == 'Pedir el diagnóstico', f'tasto iniziale: {r["tasto"]}')
    check(not r['largo'], 'a 375 px la pagina scorre in orizzontale')
    for (g, w, x), a in altre.items():
        check(a and a['esito'] and not a['esito']['largo'], f'{g}: a {w} px{" senza i caratteri del sito" if x else ""} la pagina scorre in orizzontale o non risponde')

    r = R[('g1', 'vuoto', '200')]
    check(not lead(r), 'modulo vuoto: non deve partire nessun contatto')
    check(r['errori'] == ['e-nome', 'e-telefono', 'e-ruolo', 'e-lavoratori', 'e-consenso'], f'modulo vuoto: errori {r["errori"]}')
    check(r['fuoco'] == 'f-nome' and 'f-nome' in r['nonValidi'], f'modulo vuoto: il fuoco va al primo campo sbagliato ({r["fuoco"]})')
    check(r['modulo'] and not r['grazie'] and not r['tasto']['spento'], 'modulo vuoto: resta il modulo, tasto attivo')
    check(r['stato'] == 'Revisa los campos marcados.', f'modulo vuoto: chi usa un lettore di schermo deve sentire che ci sono errori ({r["stato"]!r})')

    r = R[('g1', 'campo', '200')]
    check(not lead(r) and 'e-telefono' in r['errori'] and 'e-email' in r['errori'] and 'e-nome' not in r['errori'], f'telefono corto ed email sbagliata: errori {r["errori"]}')
    check(r['fuoco'] == 'f-telefono', f'errore di campo: fuoco su {r["fuoco"]}')
    check(eventi(r) == [{'gancio': 'g1', 'evento': 'visita'}, {'gancio': 'g1', 'evento': 'modulo_iniziato'}], f'«modulo_iniziato» una volta sola: {eventi(r)}')

    r = R[('g1', 'invia', '200')]
    check(len(lead(r)) == 1, f'doppio tocco: deve partire un solo contatto, partiti {len(lead(r))}')
    if lead(r):
        c = lead(r)[0]
        check(c['metodo'] == 'POST' and c['tipo'] == 'application/json' and c['u'] == MORTO + '/api/campagna', f'chiamata sbagliata: {c}')
        check(c['corpo'] == {'nome': 'Marta Prueba', 'telefono': '+34 600 00 00 00', 'ruolo': 'encargado', 'lavoratori': '10_100', 'gancio': 'g1',
                             'origine': 'pagina', 'lingua': 'es', 'consenso': True}, f'dati inviati: {c["corpo"]}')
    check(eventi(r) == [{'gancio': 'g1', 'evento': 'visita'}, {'gancio': 'g1', 'evento': 'modulo_iniziato'}], f'eventi: {eventi(r)}')
    check(r['grazie'] and not r['modulo'] and not r['fallito'], 'dopo l\'invio riuscito: solo «Gracias»')
    check(r['fuoco'] == 'gracias', f'dopo l\'invio il fuoco va a «Gracias» ({r["fuoco"]})')

    r = R[('g3', 'invia', '200')]
    check(len(lead(r)) == 1 and lead(r)[0]['corpo']['gancio'] == 'g3' and eventi(r)[0] == {'gancio': 'g3', 'evento': 'visita'}, 'g3: gancio sbagliato nelle chiamate')

    r = R[('g1', 'invia', 'attesa')]
    check(len(lead(r)) == 1 and r['tasto'] == {'spento': True, 'testo': 'Enviando…'}, f'invio in corso: tasto {r["tasto"]}, contatti {len(lead(r))}')
    check(r['modulo'] and not r['grazie'] and not r['fallito'], 'invio in corso: resta il modulo')
    check(r['stato'] == 'Enviando…', f'invio in corso: lo stato va annunciato ({r["stato"]!r})')

    for modo in ('rete', '400', '429', '500'):
        r = R[('g1', 'invia', modo)]
        check(len(lead(r)) == 1, f'{modo}: un solo tentativo, partiti {len(lead(r))}')
        check(r['fallito'] and r['modulo'] and not r['grazie'], f'{modo}: deve comparire l\'avviso e restare il modulo')
        check(r['valori'] == {'nome': 'Marta Prueba', 'telefono': '+34 600 00 00 00', 'consenso': True}, f'{modo}: il modulo ha perso i dati: {r["valori"]}')
        check(r['tasto'] == {'spento': False, 'testo': 'Pedir el diagnóstico'}, f'{modo}: il tasto deve tornare attivo: {r["tasto"]}')
        check(r['fuoco'] == 'fallo', f'{modo}: il fuoco va all\'avviso ({r["fuoco"]})')
    check(R[('g1', 'invia', '400')]['pista'] and R[('g1', 'invia', '429')]['pista'] and not R[('g1', 'invia', 'rete')]['pista'], 'la riga di aiuto compare solo per 400 e 429')

    # pagina com'è, con la sua Content-Security-Policy: lo script deve partire (classe «js» sul documento)
    check(csp and csp['js'], 'con la Content-Security-Policy lo script della pagina non parte')
    return fail


FOTO = [  # (nome file, gancio, prova, modo)
    ('g1_inicio', 'g1', 'carica', '200'), ('g2_inicio', 'g2', 'carica', '200'), ('g3_inicio', 'g3', 'carica', '200'), ('g4_inicio', 'g4', 'carica', '200'),
    ('g1_error_campo', 'g1', 'campo', '200'), ('g1_enviando', 'g1', 'invia', 'attesa'), ('g1_gracias', 'g1', 'invia', '200'), ('g1_no_enviado', 'g1', 'invia', 'rete'),
]


def foto(browser, base, cartella):
    os.makedirs(cartella, exist_ok=True)

    def scatta(l):
        n, g, p, m, w = l
        png = os.path.join(cartella, f'{n}_{w}.png')
        alto = (esito(browser, base, g, p, m, w) or {}).get('alto') or 2400  # altezza vera della pagina in quello stato
        chrome(browser, [f'--screenshot={png}', f'--window-size={w},{alto}'], cornice(base, g, p, m, w, alto, '&foto=1'))
        return png
    with ThreadPoolExecutor(4) as ex:
        for png in ex.map(scatta, [(n, g, p, m, w) for n, g, p, m in FOTO for w in (375, 1280)]):
            print('fatto' if os.path.exists(png) else 'MANCA', os.path.basename(png))


def main():
    browser = next((p for p in BROWSER if os.path.exists(p)), None)
    if not browser:
        print('SALTATO: non trovo Chrome né Edge, prove nel browser non eseguite')
        return 0
    subprocess.run([sys.executable, os.path.join(ROOT, 'src', 'build.py')], check=True, env=dict(os.environ, PYTHONUTF8='1'), stdout=subprocess.DEVNULL)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Mano)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]
    try:
        if len(sys.argv) > 2 and sys.argv[1] == '--foto':
            foto(browser, base, sys.argv[2])
            return 0
        fail = prove(browser, base)
    finally:
        srv.shutdown()
    print('\n'.join(fail) if fail else 'OK: comportamento delle pagine verificato nel browser')
    return 1 if fail else 0


if __name__ == '__main__':
    sys.exit(main())
