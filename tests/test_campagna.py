"""Prove di comportamento del «test de un minuto» in un browser vero (python tests/test_campagna.py).

Apre le due pagine generate con Chrome senza finestra, in una cornice grande come un telefono stretto (375×667).
Le chiamate al servizio contatti NON partono mai: `fetch` viene sostituito nella pagina da una finta che
registra le chiamate e risponde come deciso dalla prova (200, 400, 429, 500, 502, rete assente, risposta che
non arriva; eventi e test che falliscono). In più l'indirizzo del servizio viene cambiato in uno che non
risponde, così nemmeno un errore della prova può scrivere nel servizio vero.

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
PAGINE = {'g1': 'documentos', 'g2': 'modulos'}
TELEFONO = (375, 667)  # il caso stretto: ogni schermata deve starci senza scorrere

# Finta di fetch: registra ogni chiamata e risponde secondo il modo scelto.
FINTA = """<script>(function(){
  var modo = %s, eventi = %s;
  window.__chiamate = [];
  function risposta(s){ return {ok: s >= 200 && s < 300, status: s, json: function(){ return Promise.resolve(s === 200 ? {ok: true, id: 'prova'} : {ok: false}); }}; }
  window.fetch = function(u, o){
    u = String(u);
    window.__chiamate.push({u: u, metodo: o && o.method, tipo: o && o.headers && o.headers['Content-Type'], corpo: o && o.body ? JSON.parse(o.body) : null});
    if (/\\/api\\/campagna\\/(evento|test)$/.test(u)) return eventi === 'rotti' ? Promise.reject(new TypeError('Failed to fetch')) : Promise.resolve(risposta(eventi === '500' ? 500 : 200));
    if (modo === 'rete') return Promise.reject(new TypeError('Failed to fetch'));
    if (modo === 'attesa') return new Promise(function(){});
    return Promise.resolve(risposta(Number(modo)));
  };
})();</script>"""

# Chi «tocca» la pagina. Dati inventati; il telefono è scritto «come viene» apposta.
GUIDA = """<script>(async function(){
  var nombre = %s, en_foto = %s;
  var $ = function(s){ return document.querySelector(s); };
  var espera = function(ms){ return new Promise(function(r){ setTimeout(r, ms); }); };
  function visible(e){ return !!e && !e.hidden && e.getClientRects().length > 0; }
  function toca(sel){ var e = $(sel); if (!e) throw new Error('manca ' + sel); e.click(); return espera(120); }
  function elige(grupo, valor){ return toca('[data-grupo="' + grupo + '"][data-valor="' + valor + '"]'); }
  function metti(id, v){ var e = document.getElementById(id); e.focus(); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }
  function marca(id){ var e = document.getElementById(id); e.checked = true; e.dispatchEvent(new Event('change', {bubbles: true})); }
  function foto(){
    var m = $('main'), t = $('#dx button[type=submit]'), txt = function(s){ var e = $(s); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : ''; };
    return {
      paso: m.getAttribute('data-paso'), h1: $('h1').getClientRects().length > 0,
      pantallas: [].filter.call(document.querySelectorAll('.pantalla'), visible).map(function(e){ return e.id; }),
      fuoco: document.activeElement && document.activeElement.id,
      alto: Math.ceil(m.getBoundingClientRect().height), ventana: window.innerHeight,
      largo: document.documentElement.scrollWidth > window.innerWidth,
      progreso: visible($('#paso')) ? txt('#paso') : '', atras: visible($('#atras')),
      pulsados: [].map.call(document.querySelectorAll('.opcion[aria-pressed=true]'), function(e){ return e.getAttribute('data-grupo') + ':' + e.getAttribute('data-valor'); }),
      aviso: txt('#avisoProblemas'), resultado: txt('#t-resultado'),
      modulos: [].map.call(document.querySelectorAll('#modulos li'), function(e){ return e.getAttribute('data-modulo') + ':' + e.getAttribute('data-estado'); }),
      textoModulos: txt('#modulos'),
      tasto: {spento: t.disabled, testo: t.textContent.trim()},
      errori: [].map.call(document.querySelectorAll('#dx .error'), function(e){ return e.textContent.trim() ? e.id : ''; }).filter(String),
      textoErrori: [].map.call(document.querySelectorAll('#dx .error'), function(e){ return e.textContent.trim(); }).filter(String),
      nonValidi: [].map.call(document.querySelectorAll('#dx [aria-invalid=true]'), function(e){ return e.id; }),
      fallito: visible($('#fallo')), pista: txt('#falloPista'), stato: txt('#estado'),
      valori: {nome: $('#f-nome').value, contacto: $('#f-contacto').value, consenso: $('#f-consenso').checked}
    };
  }
  async function hastaResultado(problemas){
    await toca('#empezar'); await elige('lavoratori', '10_100');
    for (var i = 0; i < problemas.length; i++) await elige('problemi', problemas[i]);
    await toca('#seguir'); await elige('ruolo', 'encargado');
  }
  function rellena(contacto){ metti('f-nome', 'Marta Prueba'); metti('f-contacto', contacto || '+34 600 00 00 00'); marca('f-consenso'); }
  async function envia(){ var t = $('#dx button[type=submit]'); t.click(); t.click(); $('#dx').requestSubmit(); await espera(400); }
  var pasos = {}, r = {pasos: pasos};
  var GUIONES = {
    carica: async function(){},
    camino: async function(){
      pasos.inicio = foto();
      await toca('#empezar'); pasos.personas = foto();
      await elige('lavoratori', '10_100'); pasos.problemas0 = foto();
      await elige('problemi', 'planificacion'); await elige('problemi', 'documentos'); await elige('problemi', 'presupuestos'); pasos.problemas3 = foto();
      await elige('problemi', 'facturas'); pasos.problemas4 = foto();
      await toca('#seguir'); pasos.papel = foto();
      await elige('ruolo', 'encargado'); pasos.resultado = foto();
      await toca('#atras'); await espera(200); pasos.vuelta_papel = foto();
      await toca('#atras'); await espera(200); pasos.vuelta_problemas = foto();
      await toca('#atras'); await espera(200); pasos.vuelta_personas = foto();
      await toca('#atras'); await espera(200); pasos.vuelta_inicio = foto();
      await toca('#empezar'); await elige('lavoratori', '10_100'); await toca('#seguir'); await elige('ruolo', 'encargado'); pasos.resultado2 = foto();
      rellena(); await envia();
    },
    cambia: async function(){   /* rifà il test con altre risposte: il risultato cambia, il test si conta una volta sola */
      await hastaResultado(['documentos']); pasos.primero = foto();
      await toca('#atras'); await espera(200); await toca('#atras'); await espera(200);
      await elige('problemi', 'documentos'); await elige('problemi', 'gastos'); await elige('problemi', 'subcontratas');
      await toca('#seguir'); await elige('ruolo', 'titular'); pasos.segundo = foto();
      rellena('marta.prueba@example.com'); await envia();
    },
    ninguna: async function(){ await toca('#empezar'); await elige('lavoratori', 'menos_10'); await toca('#seguir'); },
    historial: async function(){   /* il tasto «indietro» del telefono: un passo indietro, risposte intatte */
      await toca('#empezar'); await elige('lavoratori', 'mas_100'); await elige('problemi', 'gastos'); await toca('#seguir'); pasos.papel = foto();
      history.back(); await espera(300); pasos.problemas = foto();
      history.back(); await espera(300); pasos.personas = foto();
    },
    vuoto: async function(){ await hastaResultado(['documentos']); $('#dx button[type=submit]').click(); await espera(200); },
    campo: async function(){
      await hastaResultado(['documentos']);
      metti('f-nome', 'Marta Prueba'); metti('f-contacto', '612 34'); marca('f-consenso'); $('#dx button[type=submit]').click(); await espera(200); pasos.telefono = foto();
      metti('f-contacto', 'marta@'); $('#dx button[type=submit]').click(); await espera(200);
    },
    invia: async function(){ await hastaResultado(['documentos', 'presupuestos']); pasos.resultado = foto(); rellena(); await envia(); },
    ver_inicio: async function(){},
    ver_personas: async function(){ await toca('#empezar'); },
    ver_problemas: async function(){ await toca('#empezar'); await elige('lavoratori', '10_100'); await elige('problemi', 'documentos'); await elige('problemi', 'presupuestos'); },
    ver_cuarta: async function(){ await toca('#empezar'); await elige('lavoratori', '10_100'); await elige('problemi', 'documentos'); await elige('problemi', 'presupuestos'); await elige('problemi', 'facturas'); await elige('problemi', 'gastos'); },
    ver_papel: async function(){ await toca('#empezar'); await elige('lavoratori', '10_100'); await elige('problemi', 'documentos'); await elige('problemi', 'presupuestos'); await toca('#seguir'); },
    ver_resultado: async function(){ await hastaResultado(['documentos', 'presupuestos']); },
    ver_error: async function(){ await hastaResultado(['documentos', 'presupuestos']); metti('f-contacto', '612 34'); $('#dx button[type=submit]').click(); await espera(200); },
    ver_no_enviado: async function(){ await hastaResultado(['documentos', 'presupuestos']); rellena(); await envia(); },
    ver_gracias: async function(){ await hastaResultado(['documentos', 'presupuestos']); rellena(); await envia(); }
  };
  try {
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
    await espera(150);
    await GUIONES[nombre]();
    await espera(350);
  } catch (e) { r.errore = String(e && e.stack || e); }
  r.fin = foto(); r.chiamate = window.__chiamate;
  /* nelle schermate: come la vede chi tocca lo schermo, senza il contorno del fuoco su titoli e avvisi */
  if (en_foto && /^(t-|fallo$)/.test(r.fin.fuoco || '')) document.activeElement.blur();
  var p = document.createElement('pre'); p.id = '__esito'; p.hidden = true; p.textContent = JSON.stringify(r); document.body.appendChild(p);
})();</script>"""

# Chrome senza finestra non scende sotto i 500 px di larghezza: la pagina si apre dentro una cornice grande quanto serve.
# La cornice copia l'esito della prova nel proprio documento, che è quello che Chrome stampa.
CORNICE = """<!doctype html><html lang="it"><head><meta charset="utf-8"><title>prova</title></head>
<body style="margin:0;background:#1C2226"><iframe id="m" src="%s" style="display:block;border:0;width:%dpx;height:%dpx"></iframe>
<script>var m=document.getElementById('m'),giri=0;m.addEventListener('load',function guarda(){
  var d=m.contentDocument,e=d.getElementById('__esito');
  if(!e&&++giri<%d){setTimeout(guarda,100);return;}  /* aspetta l'esito della prova */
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
            giri = 20 if 'prova=csp' in q['u'][0] else 110  # «csp» non dà mai esito: basta sapere che lo script è partito
            self.manda((CORNICE % (escape(q['u'][0], quote=True), int(q['w'][0]), int(q['h'][0]), giri)).encode('utf-8'), 'text/html')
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
                h = h.replace('<head>', '<head>' + FINTA % (json.dumps(q.get('modo', ['200'])[0]), json.dumps(q.get('eventi', [''])[0])), 1)
                h = h.replace('</body>', GUIDA % (json.dumps(q['prova'][0]), 'true' if 'foto' in q else 'false') + '</body>', 1)
            dati = h.encode('utf-8')
        self.manda(dati, self.guess_type(f))


def chrome(browser, args, url):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profilo:
        try:
            return subprocess.run([browser, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
                                   '--force-device-scale-factor=1', '--virtual-time-budget=15000', f'--user-data-dir={profilo}'] + args + [url],
                                  capture_output=True, timeout=90).stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired:  # pagina che non finisce mai (per esempio se esce dalla cornice): vale come «nessun esito»
            return ''


def cornice(base, gancio, prova, modo, largo, alto, extra=''):
    u = f'/es/diagnostico/{PAGINE[gancio]}/?prova={prova}&modo={modo}{extra}'
    return f'{base}/__cornice?w={largo}&h={alto}&u=' + urllib.parse.quote(u, safe='')


def esito(browser, base, gancio, prova, modo='200', largo=TELEFONO[0], alto=TELEFONO[1], extra=''):
    """Apre la pagina in una cornice `largo`×`alto`: restituisce {'esito': …, 'js': …, 'alto': …}, o None se non risponde."""
    for _ in range(3):  # con più Chrome aperti insieme ogni tanto uno non risponde: si riprova
        dom = chrome(browser, ['--dump-dom', '--window-size=1300,900'], cornice(base, gancio, prova, modo, largo, alto, extra))
        m = re.search(r'<pre id="__esito_cornice"[^>]*>(.*?)</pre>', dom, re.S)
        if m:
            return json.loads(unescape(m.group(1)))
    return None


def prove(browser, base):
    fail = []

    def check(ok, msg):
        if not ok:
            fail.append(msg)

    MODI_FALLITI = ('rete', '400', '429', '500', '502')
    casi = {
        'carica': ('g1', 'carica'), 'camino': ('g1', 'camino'), 'cambia': ('g2', 'cambia'), 'ninguna': ('g1', 'ninguna'), 'historial': ('g1', 'historial'),
        'vuoto': ('g1', 'vuoto'), 'campo': ('g1', 'campo'), 'attesa': ('g1', 'invia', 'attesa'),
        'eventi_rotti': ('g1', 'invia', '200', TELEFONO[0], TELEFONO[1], '&eventi=rotti'), 'eventi_500': ('g1', 'invia', '200', TELEFONO[0], TELEFONO[1], '&eventi=500'),
        'g2_camino': ('g2', 'camino'),
    }
    casi.update({'fallito_' + m: ('g1', 'invia', m) for m in MODI_FALLITI})
    larghezze = {(g, w, x): (g, 'ver_resultado', '200', w, 900, x) for g in PAGINE for w, x in ((320, ''), (1280, ''), (320, '&senzafont=1'), (375, '&senzafont=1'))}
    with ThreadPoolExecutor(4) as ex:
        R = dict(zip(casi, ex.map(lambda c: esito(browser, base, *c), casi.values())))
        L = dict(zip(larghezze, ex.map(lambda c: esito(browser, base, *c), larghezze.values())))
        csp = ex.submit(esito, browser, base, 'g1', 'csp').result()
    for c, r in R.items():
        check(r and r['esito'], f'{c}: la pagina non ha dato esito')
        check(not (r and r['esito'] and r['esito'].get('errore')), f'{c}: la prova si è fermata: {r and r["esito"] and r["esito"].get("errore")}')
    if fail:
        return fail
    R = {c: r['esito'] for c, r in R.items()}
    via = lambda r, fine: [c for c in r['chiamate'] if c['u'] == MORTO + fine]
    lead = lambda r: via(r, '/api/campagna')
    test = lambda r: [c['corpo'] for c in via(r, '/api/campagna/test')]
    eventi = lambda r: [c['corpo'] for c in via(r, '/api/campagna/evento')]
    ev = lambda g, *nomi: [{'gancio': g, 'evento': n} for n in nomi]

    # --- caricamento
    r = R['carica']
    check(eventi(r) == ev('g1', 'visita') and not lead(r) and not test(r), f'al caricamento deve partire solo «visita»: {r["chiamate"]}')
    f = r['fin']
    check(f['paso'] == '0' and f['pantallas'] == ['s-inicio'] and not f['atras'] and not f['progreso'], f'all\'inizio si vede solo l\'apertura: {f["pantallas"]}, passo {f["paso"]}')
    check(f['fuoco'] != 't-inicio', 'al caricamento il fuoco non si sposta')

    # --- tutto il percorso, con ritorno indietro
    r, p = R['camino'], R['camino']['pasos']
    for nome, s in list(p.items()) + [('fin', r['fin'])] + [('g2 ' + k, v) for k, v in R['g2_camino']['pasos'].items()]:
        check(s['alto'] <= s['ventana'] and s['ventana'] == TELEFONO[1], f'«{nome}»: su un telefono {TELEFONO[0]}×{TELEFONO[1]} la schermata è alta {s["alto"]} px, bisogna scorrere')
        check(not s['largo'], f'«{nome}»: la pagina scorre in orizzontale')
        check(len(s['pantallas']) == 1, f'«{nome}»: si deve vedere una schermata alla volta, non {s["pantallas"]}')
        check(s['h1'], f'«{nome}»: il titolo della pagina deve restare per i lettori di schermo anche quando non si vede')
    attesi = [('personas', '1', 's-personas', 't-personas', 'Pregunta 1 de 3'), ('problemas0', '2', 's-problemas', 't-problemas', 'Pregunta 2 de 3'),
              ('papel', '3', 's-papel', 't-papel', 'Pregunta 3 de 3'), ('resultado', '4', 's-resultado', 't-resultado', 'Resultado')]
    for nome, paso, schermata, titolo, progresso in attesi:
        s = p[nome]
        check((s['paso'], s['pantallas'], s['fuoco'], s['progreso'], s['atras']) == (paso, [schermata], titolo, progresso, True),
              f'«{nome}»: atteso passo {paso}, {schermata}, fuoco su {titolo}, «{progresso}»; trovato {s["paso"]}, {s["pantallas"]}, {s["fuoco"]}, «{s["progreso"]}»')
    tre = ['lavoratori:10_100', 'problemi:documentos', 'problemi:presupuestos', 'problemi:planificacion']
    check(p['problemas0']['pulsados'] == ['lavoratori:10_100'] and not p['problemas0']['aviso'], f'passo 2 appena aperto: {p["problemas0"]["pulsados"]}')
    check(p['problemas3']['pulsados'] == tre and not p['problemas3']['aviso'], f'tre scelte: {p["problemas3"]["pulsados"]}, avviso «{p["problemas3"]["aviso"]}»')
    check(p['problemas4']['pulsados'] == tre and p['problemas4']['aviso'].startswith('Elige hasta tres') and p['problemas4']['paso'] == '2',
          f'quarta scelta: non si seleziona e compare «Elige hasta tres»; trovato {p["problemas4"]["pulsados"]}, «{p["problemas4"]["aviso"]}»')
    s = p['resultado']
    check(s['resultado'] == 'Tu empresa necesita cinco módulos, no los nueve.', f'frase del risultato: «{s["resultado"]}»')
    check(s['modulos'] == ['A:si', 'B:si', 'H:si', 'C:no', 'D:si', 'E:si', 'G:no', 'F:no', 'X:luego'], f'moduli accesi: {s["modulos"]}')
    check(s['textoModulos'].count('por ahora no') == 3 and s['textoModulos'].count('se añade después') == 1, f'moduli spenti: «{s["textoModulos"]}»')
    quattro = tre + ['ruolo:encargado']
    for nome, paso, titolo in (('vuelta_papel', '3', 't-papel'), ('vuelta_problemas', '2', 't-problemas'), ('vuelta_personas', '1', 't-personas'), ('vuelta_inicio', '0', 't-inicio')):
        s = p[nome]
        check(s['paso'] == paso and s['fuoco'] == titolo, f'«{nome}»: atteso passo {paso} con fuoco su {titolo}, trovato {s["paso"]} e {s["fuoco"]}')
        check(s['pulsados'] == quattro, f'«{nome}»: tornando indietro le risposte si sono perse: {s["pulsados"]}')
    check(not p['vuelta_inicio']['atras'] and p['vuelta_inicio']['pantallas'] == ['s-inicio'], 'tornati all\'apertura: niente tasto indietro')
    check(p['resultado2']['paso'] == '4' and p['resultado2']['modulos'] == p['resultado']['modulos'], 'rifatto il percorso: stesso risultato')
    check(eventi(r) == ev('g1', 'visita', 'test_iniciado', 'modulo_iniziato'), f'eventi (ognuno una volta sola): {eventi(r)}')
    corpo_test = {'gancio': 'g1', 'lavoratori': '10_100', 'ruolo': 'encargado', 'problemi': ['documentos', 'presupuestos', 'planificacion']}
    check(test(r) == [corpo_test], f'il test finito si manda una volta sola per visita, anche rifacendolo: {test(r)}')
    check(len(lead(r)) == 1, f'doppio tocco: deve partire un solo contatto, partiti {len(lead(r))}')
    if lead(r):
        c = lead(r)[0]
        check(c['metodo'] == 'POST' and c['tipo'] == 'application/json', f'chiamata sbagliata: {c}')
        check(c['corpo'] == {'nome': 'Marta Prueba', 'telefono': '+34 600 00 00 00', 'ruolo': 'encargado', 'lavoratori': '10_100', 'gancio': 'g1', 'origine': 'pagina',
                             'lingua': 'es', 'consenso': True, 'problemi': ['documentos', 'presupuestos', 'planificacion']}, f'dati inviati: {c["corpo"]}')
    f = r['fin']
    check((f['paso'], f['pantallas'], f['fuoco'], f['atras']) == ('5', ['s-gracias'], 't-gracias', False), f'dopo l\'invio riuscito: solo «Gracias» ({f["pantallas"]}, fuoco {f["fuoco"]})')
    check(all(c['u'].startswith(MORTO + '/api/campagna') for c in r['chiamate']), 'chiamata a un indirizzo non previsto')

    # --- rifare il test con altre risposte (pagina g2, contatto con il correo)
    r, p = R['cambia'], R['cambia']['pasos']
    check(p['primero']['resultado'] == 'Tu empresa necesita un módulo, no los nueve.' and p['primero']['modulos'][0] == 'A:si', f'un solo modulo: «{p["primero"]["resultado"]}»')
    check(p['segundo']['resultado'] == 'Tu empresa necesita dos módulos, no los nueve.' and [m for m in p['segundo']['modulos'] if m.endswith(':si')] == ['G:si', 'F:si'],
          f'risposte cambiate: «{p["segundo"]["resultado"]}», {p["segundo"]["modulos"]}')
    check(test(r) == [{'gancio': 'g2', 'lavoratori': '10_100', 'ruolo': 'encargado', 'problemi': ['documentos']}], f'g2: il test si conta una volta sola, con le prime risposte: {test(r)}')
    check(len(lead(r)) == 1 and lead(r)[0]['corpo'] == {'nome': 'Marta Prueba', 'email': 'marta.prueba@example.com', 'ruolo': 'titular', 'lavoratori': '10_100', 'gancio': 'g2',
                                                         'origine': 'pagina', 'lingua': 'es', 'consenso': True, 'problemi': ['subcontratas', 'gastos']},
          f'g2: il contatto porta le risposte ultime e il correo: {[c["corpo"] for c in lead(r)]}')
    check(eventi(r)[0] == {'gancio': 'g2', 'evento': 'visita'} and r['fin']['pantallas'] == ['s-gracias'], 'g2: gancio sbagliato o percorso non finito')

    # --- nessuna scelta al passo 2
    f = R['ninguna']['fin']
    check(f['paso'] == '2' and f['aviso'] == 'Marca al menos una.' and not test(R['ninguna']), f'senza scelte non si va avanti: passo {f["paso"]}, «{f["aviso"]}»')

    # --- tasto «indietro» del telefono
    p = R['historial']['pasos']
    check(p['papel']['paso'] == '3' and p['problemas']['paso'] == '2' and p['personas']['paso'] == '1', f'indietro del telefono: passi {p["papel"]["paso"]}, {p["problemas"]["paso"]}, {p["personas"]["paso"]}')
    check(p['personas']['pulsados'] == ['lavoratori:mas_100', 'problemi:gastos'] and p['personas']['fuoco'] == 't-personas', f'indietro del telefono: risposte {p["personas"]["pulsados"]}')

    # --- contatto: errori di campo
    r, f = R['vuoto'], R['vuoto']['fin']
    check(not lead(r), 'contatto vuoto: non deve partire nessun contatto')
    check(f['errori'] == ['e-nome', 'e-contacto', 'e-consenso'] and f['fuoco'] == 'f-nome' and 'f-nome' in f['nonValidi'], f'contatto vuoto: errori {f["errori"]}, fuoco {f["fuoco"]}')
    check(f['stato'] == 'Revisa los campos marcados.' and f['paso'] == '4' and not f['tasto']['spento'], f'contatto vuoto: stato «{f["stato"]}»')
    check(eventi(r) == ev('g1', 'visita', 'test_iniciado'), f'toccare solo il tasto non conta come modulo iniziato: {eventi(r)}')
    r = R['campo']
    check(not lead(r), 'telefono corto o correo sbagliato: non parte nulla')
    check(r['pasos']['telefono']['errori'] == ['e-contacto'] and 'teléfono' in r['pasos']['telefono']['textoErrori'][0] and r['pasos']['telefono']['fuoco'] == 'f-contacto',
          f'telefono corto: {r["pasos"]["telefono"]["textoErrori"]}')
    check(r['fin']['errori'] == ['e-contacto'] and 'correo' in r['fin']['textoErrori'][0], f'correo sbagliato: {r["fin"]["textoErrori"]}')
    check(eventi(r) == ev('g1', 'visita', 'test_iniciado', 'modulo_iniziato'), f'«modulo_iniziato» una volta sola: {eventi(r)}')

    # --- invio in corso, invio non riuscito
    r, f = R['attesa'], R['attesa']['fin']
    check(len(lead(r)) == 1 and f['tasto'] == {'spento': True, 'testo': 'Enviando…'} and f['stato'] == 'Enviando…', f'invio in corso: tasto {f["tasto"]}, stato «{f["stato"]}»')
    check(f['paso'] == '4' and not f['fallito'], 'invio in corso: resta il risultato')
    check(R['attesa']['pasos']['resultado']['resultado'] == 'Tu empresa necesita tres módulos, no los nueve.', 'documentos + presupuestos = tre moduli')
    for modo in MODI_FALLITI:
        r, f = R['fallito_' + modo], R['fallito_' + modo]['fin']
        check(len(lead(r)) == 1, f'{modo}: un solo tentativo, partiti {len(lead(r))}')
        check(f['fallito'] and f['paso'] == '4' and f['pantallas'] == ['s-resultado'], f'{modo}: deve comparire l\'avviso e restare il risultato')
        check(f['valori'] == {'nome': 'Marta Prueba', 'contacto': '+34 600 00 00 00', 'consenso': True}, f'{modo}: il modulo ha perso i dati: {f["valori"]}')
        check(f['tasto'] == {'spento': False, 'testo': 'Pedir el diagnóstico'} and f['fuoco'] == 'fallo', f'{modo}: tasto {f["tasto"]}, fuoco {f["fuoco"]}')
    check(R['fallito_400']['fin']['pista'] and R['fallito_429']['fin']['pista'] and not R['fallito_rete']['fin']['pista'] and not R['fallito_502']['fin']['pista'], 'la riga di aiuto compare solo per 400 e 429')

    # --- eventi e test che falliscono: l'utente non vede nulla e arriva in fondo
    for nome in ('eventi_rotti', 'eventi_500'):
        r = R[nome]
        s = r['pasos']['resultado']
        check(s['paso'] == '4' and not s['fallito'] and not s['errori'] and not s['aviso'] and not s['stato'], f'{nome}: un errore di evento o di test non si mostra mai')
        check(r['fin']['pantallas'] == ['s-gracias'] and len(lead(r)) == 1 and len(test(r)) == 1, f'{nome}: il percorso deve finire lo stesso ({r["fin"]["pantallas"]})')

    # --- larghezze e caratteri di riserva; pagina com'è, con la sua Content-Security-Policy
    for (g, w, x), a in L.items():
        check(a and a['esito'] and not a['esito']['fin']['largo'] and a['esito']['fin']['paso'] == '4', f'{g}: a {w} px{" senza i caratteri del sito" if x else ""} la pagina scorre in orizzontale o non risponde')
    check(csp and csp['js'], 'con la Content-Security-Policy lo script della pagina non parte')
    return fail


FOTO = [  # (nome file, gancio, prova, modo)
    ('g1_1_inicio', 'g1', 'ver_inicio', '200'), ('g1_2_personas', 'g1', 'ver_personas', '200'), ('g1_3_problemas', 'g1', 'ver_problemas', '200'),
    ('g1_3b_problemas_cuarta', 'g1', 'ver_cuarta', '200'), ('g1_4_papel', 'g1', 'ver_papel', '200'), ('g1_5_resultado', 'g1', 'ver_resultado', '200'),
    ('g1_5b_resultado_error', 'g1', 'ver_error', '200'), ('g1_5c_resultado_no_enviado', 'g1', 'ver_no_enviado', 'rete'), ('g1_6_gracias', 'g1', 'ver_gracias', '200'),
    ('g2_1_inicio', 'g2', 'ver_inicio', '200'), ('g2_5_resultado', 'g2', 'ver_resultado', '200'),
]


def foto(browser, base, cartella):
    os.makedirs(cartella, exist_ok=True)

    def scatta(l):
        n, g, p, m, w = l
        png = os.path.join(cartella, f'{n}_{w}.png')
        if w == TELEFONO[0]:
            alto = TELEFONO[1]  # quello che si vede su un telefono stretto, senza scorrere
            if p in ('ver_error', 'ver_no_enviado'):  # con errori o avvisi la schermata si allunga: la si mostra intera
                alto = max(alto, (((esito(browser, base, g, p, m, w, alto) or {}).get('esito') or {}).get('fin') or {}).get('alto') or alto)
        else:
            alto = max(800, (esito(browser, base, g, p, m, w, 800) or {}).get('alto') or 800)
        chrome(browser, [f'--screenshot={png}', f'--window-size={w},{alto}'], cornice(base, g, p, m, w, alto, '&foto=1'))
        return png
    with ThreadPoolExecutor(4) as ex:
        for png in ex.map(scatta, [(n, g, p, m, w) for n, g, p, m in FOTO for w in (TELEFONO[0], 1280)]):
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
