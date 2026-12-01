"""Prove di comportamento del «test di un minuto» in un browser vero (python tests/test_campagna.py).

Apre le quattro pagine generate (italiano e spagnolo, g1 e g2) con Chrome senza finestra, in una cornice grande
come un telefono stretto (375×667) e, per il vuoto in alto, come due telefoni alti (390×844 e 412×915). Le chiamate al servizio contatti NON partono mai: `fetch` viene sostituito
nella pagina da una finta che registra le chiamate e risponde come deciso dalla prova (200, 400, 429, 500, 502,
rete assente, risposta che non arriva; eventi e test che falliscono). In più l'indirizzo del servizio viene
cambiato in uno che non risponde, così nemmeno un errore della prova può scrivere nel servizio vero.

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
PAGINE = {'es_g1': '/es/diagnostico/documentos/', 'es_g2': '/es/diagnostico/modulos/', 'it_g1': '/it/diagnosi/documenti/', 'it_g2': '/it/diagnosi/moduli/'}
TELEFONO = (375, 667)  # il caso stretto: ogni schermata deve starci senza scorrere
ALTI = [(390, 844), (412, 915)]  # telefoni alti: il contenuto parte dall'alto, sotto il marchio, senza vuoti in mezzo
VUOTO_IN_ALTO, VUOTO_IN_MEZZO = 24, 48  # px: quanto spazio vuoto si tollera sopra il primo blocco e tra un blocco e il successivo

# Le frasi che la pagina deve mostrare, per lingua (quelle di src/campagna.py: se cambiano lì, cambiano qui).
TXT = {
    'es': {'frase': {1: 'Tu empresa necesita un módulo, no los nueve.', 2: 'Tu empresa necesita dos módulos, no los nueve.', 3: 'Tu empresa necesita tres módulos, no los nueve.',
                     6: 'Tu empresa necesita seis módulos.', 7: 'Tu empresa necesita siete módulos.', 9: 'Tu empresa necesita los nueve módulos.'}, 'giallo9': 'los nueve',
           'domanda': 'Pregunta {n} de 4', 'risultato': 'Resultado', 'segna': 'Marca todo lo que os hace perder tiempo.', 'almeno': 'Marca al menos una.',
           'tasto': 'Pedir el diagnóstico', 'invio': 'Enviando…', 'controlla': 'Revisa los campos marcados.', 'no': 'por ahora no', 'dopo': 'se añade después',
           'telefono': 'teléfono', 'email': 'correo'},
    'it': {'frase': {1: 'Ti serve un modulo, non tutti e nove.', 2: 'Ti servono due moduli, non tutti e nove.', 3: 'Ti servono tre moduli, non tutti e nove.',
                     6: 'Alla tua impresa servono sei moduli.', 7: 'Alla tua impresa servono sette moduli.', 9: 'Alla tua impresa servono tutti e nove i moduli.'}, 'giallo9': 'tutti e nove',
           'domanda': 'Domanda {n} di 4', 'risultato': 'Risultato', 'segna': 'Segna tutto quello che vi fa perdere tempo.', 'almeno': 'Segnane almeno una.',
           'tasto': 'Chiedi la diagnosi', 'invio': 'Invio in corso…', 'controlla': 'Controlla i campi segnati.', 'no': 'per ora no', 'dopo': 'si aggiunge dopo',
           'telefono': 'telefono', 'email': 'email'},
}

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
  var nombre = %s, en_foto = %s, contacto_dado = %s;
  var $ = function(s){ return document.querySelector(s); };
  var espera = function(ms){ return new Promise(function(r){ setTimeout(r, ms); }); };
  function visible(e){ return !!e && !e.hidden && e.getClientRects().length > 0; }
  function toca(sel){ var e = $(sel); if (!e) throw new Error('manca ' + sel); e.click(); return espera(120); }
  function elige(grupo, valor){ return toca('[data-grupo="' + grupo + '"][data-valor="' + valor + '"]'); }
  function metti(id, v){ var e = document.getElementById(id); e.focus(); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }
  function marca(id){ var e = document.getElementById(id); e.checked = true; e.dispatchEvent(new Event('change', {bubbles: true})); }
  async function atras(){ await toca('#atras'); await espera(200); }
  /* blocchi che si vedono, dall'alto in basso: marchio, barra, apertura, parti della schermata. Quanto vuoto c'è sopra il primo e tra uno e l'altro */
  function vuoti(){
    var blocchi = [];
    function mette(e){ if (!visible(e)) return; var r = e.getBoundingClientRect(); if (r.height > 2) blocchi.push({su: r.top + window.scrollY, giu: r.bottom + window.scrollY}); }
    mette($('.cima')); mette($('#barra'));
    if (visible($('.intro'))) [].forEach.call($('.intro').children, mette);
    [].filter.call(document.querySelectorAll('.pantalla'), visible).forEach(function(p){ [].forEach.call(p.children, mette); });
    blocchi.sort(function(a, b){ return a.su - b.su; });
    var mezzo = 0;
    for (var i = 1; i < blocchi.length; i++) mezzo = Math.max(mezzo, blocchi[i].su - blocchi[i - 1].giu);
    return {alto: blocchi.length ? Math.round(blocchi[0].su) : -1, mezzo: Math.round(mezzo), blocchi: blocchi.length};
  }
  function foto(){
    var m = $('main'), t = $('#dx button[type=submit]'), txt = function(s){ var e = $(s); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : ''; };
    return {
      paso: m.getAttribute('data-paso'), h1: $('h1').getClientRects().length > 0,
      pantallas: [].filter.call(document.querySelectorAll('.pantalla'), visible).map(function(e){ return e.id; }),
      fuoco: document.activeElement && document.activeElement.id,
      alto: Math.ceil(m.getBoundingClientRect().height), ventana: window.innerHeight,
      largo: document.documentElement.scrollWidth > window.innerWidth,
      progreso: visible($('#paso')) ? txt('#paso') : '', atras: visible($('#atras')),
      tramos: document.querySelectorAll('#tramos .hecho').length,
      pulsados: [].map.call(document.querySelectorAll('.opcion[aria-pressed=true]'), function(e){ return e.getAttribute('data-grupo') + ':' + e.getAttribute('data-valor'); }),
      aviso: txt('#avisoProblemas'), pista: txt('#a-problemas'), resultado: txt('#t-resultado'), giallo: txt('#t-resultado b'), vuoti: vuoti(),
      leyenda: [].filter.call(document.querySelectorAll('.leyenda span'), visible).length,
      modulos: [].map.call(document.querySelectorAll('#modulos li'), function(e){ return e.getAttribute('data-modulo') + ':' + e.getAttribute('data-estado'); }),
      textoModulos: txt('#modulos'),
      rotos: [].filter.call(document.querySelectorAll('#modulos li'), function(e){ return e.scrollWidth > e.clientWidth + 1; }).map(function(e){ return e.getAttribute('data-modulo'); }),
      tasto: {spento: t.disabled, testo: t.textContent.trim()},
      errori: [].map.call(document.querySelectorAll('#dx .error'), function(e){ return e.textContent.trim() ? e.id : ''; }).filter(String),
      textoErrori: [].map.call(document.querySelectorAll('#dx .error'), function(e){ return e.textContent.trim(); }).filter(String),
      nonValidi: [].map.call(document.querySelectorAll('#dx [aria-invalid=true]'), function(e){ return e.id; }),
      fallito: visible($('#fallo')), aiuto: txt('#falloPista'), stato: txt('#estado'),
      valori: {nome: $('#f-nome').value, contacto: $('#f-contacto').value, consenso: $('#f-consenso').checked}
    };
  }
  async function hastaPapel(problemas){
    await toca('#empezar'); await elige('lavoratori', '10_100');
    for (var i = 0; i < problemas.length; i++) await elige('problemi', problemas[i]);
    await toca('#seguir'); await elige('gestione', 'excel_whatsapp');
  }
  async function hastaResultado(problemas){ await hastaPapel(problemas); await elige('ruolo', 'encargado'); }
  function rellena(contacto){ metti('f-nome', 'Marta Prueba'); metti('f-contacto', contacto || contacto_dado || '+34 600 00 00 00'); marca('f-consenso'); }
  async function envia(){ var t = $('#dx button[type=submit]'); t.click(); t.click(); $('#dx').requestSubmit(); await espera(400); }
  var pasos = {}, r = {pasos: pasos};
  async function TODAS(){ var v = ['documentos', 'presupuestos', 'facturas', 'planificacion', 'subcontratas', 'gastos']; for (var i = 0; i < v.length; i++) await elige('problemi', v[i]); }
  var GUIONES = {
    carica: async function(){},
    camino: async function(){
      pasos.inicio = foto();
      await toca('#empezar'); pasos.personas = foto();
      await elige('lavoratori', '10_100'); pasos.problemas0 = foto();
      await elige('problemi', 'planificacion'); await elige('problemi', 'documentos'); await elige('problemi', 'presupuestos'); pasos.problemas3 = foto();
      await elige('problemi', 'facturas'); pasos.problemas4 = foto();
      await toca('#seguir'); pasos.gestion = foto();
      await elige('gestione', 'excel_whatsapp'); pasos.papel = foto();
      await elige('ruolo', 'encargado'); pasos.resultado = foto();
      await atras(); pasos.vuelta_papel = foto();
      await atras(); pasos.vuelta_gestion = foto();
      await atras(); pasos.vuelta_problemas = foto();
      await atras(); pasos.vuelta_personas = foto();
      await atras(); pasos.vuelta_inicio = foto();
      await toca('#empezar'); await elige('lavoratori', '10_100'); await toca('#seguir'); await elige('gestione', 'excel_whatsapp'); await elige('ruolo', 'encargado'); pasos.resultado2 = foto();
      rellena(); await envia();
    },
    cambia: async function(){   /* rifà il test con altre risposte: il risultato cambia, il test si conta una volta sola */
      await hastaResultado(['documentos']); pasos.primero = foto();
      await atras(); await atras(); await atras();
      await elige('problemi', 'documentos'); await elige('problemi', 'gastos'); await elige('problemi', 'subcontratas');
      await toca('#seguir'); await elige('gestione', 'programa'); await elige('ruolo', 'titular'); pasos.segundo = foto();
      rellena('marta.prueba@example.com'); await envia();
    },
    ninguna: async function(){ await toca('#empezar'); await elige('lavoratori', 'menos_10'); await toca('#seguir'); },
    historial: async function(){   /* il tasto «indietro» del telefono: un passo indietro, risposte intatte */
      await toca('#empezar'); await elige('lavoratori', 'mas_100'); await elige('problemi', 'gastos'); await toca('#seguir'); await elige('gestione', 'papel'); pasos.papel = foto();
      history.back(); await espera(300); pasos.gestion = foto();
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
    cinco: async function(){   /* cinque voci su sei: sette moduli, l'assistente resta spento */
      await toca('#empezar'); await elige('lavoratori', '10_100');
      await elige('problemi', 'gastos'); await elige('problemi', 'subcontratas'); await elige('problemi', 'planificacion'); await elige('problemi', 'facturas'); await elige('problemi', 'presupuestos');
      await toca('#seguir'); await elige('gestione', 'varias'); await elige('ruolo', 'titular'); pasos.resultado = foto();
    },
    todas: async function(){   /* chi ha bisogno di tutto segna tutte e sei le voci: si accendono tutti e nove i moduli, assistente compreso */
      await toca('#empezar'); await elige('lavoratori', '10_100');
      await elige('problemi', 'gastos'); await elige('problemi', 'subcontratas'); await elige('problemi', 'planificacion'); await elige('problemi', 'facturas'); await elige('problemi', 'presupuestos'); await elige('problemi', 'documentos');
      pasos.problemas6 = foto();
      await toca('#seguir'); await elige('gestione', 'varias'); await elige('ruolo', 'titular'); pasos.resultado = foto();
      rellena(); await envia();
    },
    ver_inicio: async function(){},
    ver_personas: async function(){ await toca('#empezar'); },
    ver_problemas: async function(){ await toca('#empezar'); await elige('lavoratori', '10_100'); await elige('problemi', 'documentos'); await elige('problemi', 'presupuestos'); },
    ver_seis: async function(){ await toca('#empezar'); await elige('lavoratori', '10_100'); await TODAS(); },
    ver_nueve: async function(){ await toca('#empezar'); await elige('lavoratori', '10_100'); await TODAS(); await toca('#seguir'); await elige('gestione', 'excel_whatsapp'); await elige('ruolo', 'encargado'); },
    ver_gestion: async function(){ await toca('#empezar'); await elige('lavoratori', '10_100'); await elige('problemi', 'documentos'); await elige('problemi', 'presupuestos'); await toca('#seguir'); },
    ver_papel: async function(){ await hastaPapel(['documentos', 'presupuestos']); },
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
  /* le misure valgono solo con i caratteri del sito davvero caricati: se uno non è arrivato, la prova va ripetuta */
  r.caratteri = !document.fonts || ['900 40px "Big Shoulders Display"', '500 16px Figtree', '600 16px Figtree', '700 16px Figtree'].every(function(c){ return document.fonts.check(c); });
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
            giri = 20 if 'prova=csp' in q['u'][0] else 130  # «csp» non dà mai esito: basta sapere che lo script è partito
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
                h = h.replace('</body>', GUIDA % (json.dumps(q['prova'][0]), 'true' if 'foto' in q else 'false', json.dumps(q.get('contacto', [''])[0])) + '</body>', 1)
            dati = h.encode('utf-8')
        self.manda(dati, self.guess_type(f))


def chrome(browser, args, url):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profilo:
        try:
            return subprocess.run([browser, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
                                   '--force-device-scale-factor=1', '--virtual-time-budget=18000', f'--user-data-dir={profilo}'] + args + [url],
                                  capture_output=True, timeout=90).stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired:  # pagina che non finisce mai (per esempio se esce dalla cornice): vale come «nessun esito»
            return ''


def cornice(base, pagina, prova, modo, largo, alto, extra=''):
    u = f'{PAGINE[pagina]}?prova={prova}&modo={modo}{extra}'
    return f'{base}/__cornice?w={largo}&h={alto}&u=' + urllib.parse.quote(u, safe='')


def esito(browser, base, pagina, prova, modo='200', largo=TELEFONO[0], alto=TELEFONO[1], extra=''):
    """Apre la pagina in una cornice `largo`×`alto`: restituisce {'esito': …, 'js': …, 'alto': …}, o None se non risponde."""
    for _ in range(3):  # con più Chrome aperti insieme ogni tanto uno non risponde: si riprova
        dom = chrome(browser, ['--dump-dom', '--window-size=1300,900'], cornice(base, pagina, prova, modo, largo, alto, extra))
        m = re.search(r'<pre id="__esito_cornice"[^>]*>(.*?)</pre>', dom, re.S)
        if m:
            d = json.loads(unescape(m.group(1)))
            if d.get('esito') and d['esito'].get('caratteri') is False and 'senzafont' not in extra and _ < 2:
                continue  # un carattere del sito non è arrivato in tempo: le altezze non sarebbero quelle vere
            return d
    return None


def prove(browser, base):
    fail = []

    def check(ok, msg):
        if not ok:
            fail.append(msg)

    MODI_FALLITI = ('rete', '400', '429', '500', '502')
    TEL, CASA = TELEFONO
    casi = {('camino', p): (p, 'camino') for p in PAGINE}  # tutto il percorso, su tutte e quattro le pagine
    casi.update({('todas', p): (p, 'todas') for p in PAGINE})  # tutte e sei le voci segnate: tutti e nove i moduli
    casi.update({('cinco', p): (p, 'cinco') for p in ('it_g1', 'es_g2')})  # cinque voci: l'assistente resta spento
    # telefoni alti, niente vuoto in alto: le pagine italiane su tutte e due le misure, le spagnole sulla prima
    casi.update({('alto', p, w, a): (p, 'camino', '200', w, a) for p in PAGINE for w, a in (ALTI if p.startswith('it') else ALTI[:1])})
    casi.update({
        'carica': ('it_g1', 'carica'), 'cambia': ('es_g2', 'cambia'), 'cambia_it': ('it_g2', 'cambia'), 'ninguna': ('it_g1', 'ninguna'), 'historial': ('it_g2', 'historial'),
        'vuoto': ('it_g1', 'vuoto'), 'campo': ('it_g1', 'campo'), 'campo_es': ('es_g1', 'campo'), 'attesa': ('it_g1', 'invia', 'attesa'), 'attesa_es': ('es_g1', 'invia', 'attesa'),
        'eventi_rotti': ('es_g1', 'invia', '200', TEL, CASA, '&eventi=rotti'), 'eventi_500': ('it_g1', 'invia', '200', TEL, CASA, '&eventi=500'),
        # telefoni scritti come si scrivono in Italia e in Spagna
        'tel_it_prefisso': ('it_g1', 'invia', '200', TEL, CASA, '&contacto=' + urllib.parse.quote('+39 333 123 4567')),
        'tel_it': ('it_g1', 'invia', '200', TEL, CASA, '&contacto=' + urllib.parse.quote('333 1234567')),
        'tel_es': ('es_g1', 'invia', '200', TEL, CASA, '&contacto=' + urllib.parse.quote('612 345 678')),
    })
    casi.update({'fallito_' + m: ('it_g1', 'invia', m) for m in MODI_FALLITI})
    larghezze = {(p, w, x): (p, 'ver_resultado', '200', w, 900, x) for p in PAGINE for w, x in ((320, ''), (1280, ''), (320, '&senzafont=1'), (375, '&senzafont=1'))}
    with ThreadPoolExecutor(4) as ex:
        R = dict(zip(casi, ex.map(lambda c: esito(browser, base, *c), casi.values())))
        L = dict(zip(larghezze, ex.map(lambda c: esito(browser, base, *c), larghezze.values())))
        csp = {p: ex.submit(esito, browser, base, p, 'csp') for p in ('it_g1', 'es_g2')}
        csp = {p: v.result() for p, v in csp.items()}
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

    # --- tutto il percorso, con ritorno indietro, su ognuna delle quattro pagine
    for pagina in PAGINE:
        lingua, g = pagina.split('_')
        T, r, p = TXT[lingua], R[('camino', pagina)], R[('camino', pagina)]['pasos']
        for nome, s in list(p.items()) + [('fin', r['fin'])]:
            check(s['alto'] <= s['ventana'] and s['ventana'] == CASA, f'{pagina} «{nome}»: su un telefono {TEL}×{CASA} la schermata è alta {s["alto"]} px, bisogna scorrere')
            check(not s['largo'], f'{pagina} «{nome}»: la pagina scorre in orizzontale')
            check(len(s['pantallas']) == 1, f'{pagina} «{nome}»: si deve vedere una schermata alla volta, non {s["pantallas"]}')
            check(s['h1'], f'{pagina} «{nome}»: il titolo della pagina deve restare per i lettori di schermo anche quando non si vede')
        attesi = [('personas', '1', 's-personas', 't-personas', T['domanda'].format(n=1), 1), ('problemas0', '2', 's-problemas', 't-problemas', T['domanda'].format(n=2), 2),
                  ('gestion', '3', 's-gestion', 't-gestion', T['domanda'].format(n=3), 3), ('papel', '4', 's-papel', 't-papel', T['domanda'].format(n=4), 4),
                  ('resultado', '5', 's-resultado', 't-resultado', T['risultato'], 4)]
        for nome, paso, schermata, titolo, progresso, tratti in attesi:
            s = p[nome]
            check((s['paso'], s['pantallas'], s['fuoco'], s['progreso'], s['atras'], s['tramos']) == (paso, [schermata], titolo, progresso, True, tratti),
                  f'{pagina} «{nome}»: atteso passo {paso}, {schermata}, fuoco su {titolo}, «{progresso}», {tratti} tratti; trovato {s["paso"]}, {s["pantallas"]}, {s["fuoco"]}, «{s["progreso"]}», {s["tramos"]}')
        tre = ['lavoratori:10_100', 'problemi:documentos', 'problemi:presupuestos', 'problemi:planificacion']
        quattro = ['lavoratori:10_100', 'problemi:documentos', 'problemi:presupuestos', 'problemi:facturas', 'problemi:planificacion']
        check(p['problemas0']['pulsados'] == ['lavoratori:10_100'] and not p['problemas0']['aviso'], f'{pagina}: passo 2 appena aperto: {p["problemas0"]["pulsados"]}')
        check(p['problemas0']['pista'] == T['segna'], f'{pagina}: riga sotto la domanda: «{p["problemas0"]["pista"]}»')
        check(p['problemas3']['pulsados'] == tre and not p['problemas3']['aviso'], f'{pagina}: tre scelte: {p["problemas3"]["pulsados"]}, avviso «{p["problemas3"]["aviso"]}»')
        check(p['problemas4']['pulsados'] == quattro and not p['problemas4']['aviso'] and p['problemas4']['paso'] == '2',
              f'{pagina}: nessun limite, la quarta scelta si seleziona senza avvisi; trovato {p["problemas4"]["pulsados"]}, «{p["problemas4"]["aviso"]}»')
        s = p['resultado']
        check(s['resultado'] == T['frase'][6], f'{pagina}: frase del risultato: «{s["resultado"]}»')
        check(s['modulos'] == ['A:si', 'B:si', 'H:si', 'C:si', 'D:si', 'E:si', 'G:no', 'F:no', 'X:luego'], f'{pagina}: moduli accesi: {s["modulos"]}')
        check(s['textoModulos'].count(T['no']) == 2 and s['textoModulos'].count(T['dopo']) == 1 and s['leyenda'] == 2, f'{pagina}: moduli spenti e legenda: «{s["textoModulos"]}», {s["leyenda"]} voci di legenda')
        check(not s['rotos'], f'{pagina}: il nome di un modulo esce dalla sua casella: {s["rotos"]}')
        cinque = quattro + ['gestione:excel_whatsapp', 'ruolo:encargado']
        for nome, paso, titolo in (('vuelta_papel', '4', 't-papel'), ('vuelta_gestion', '3', 't-gestion'), ('vuelta_problemas', '2', 't-problemas'),
                                   ('vuelta_personas', '1', 't-personas'), ('vuelta_inicio', '0', 't-inicio')):
            s = p[nome]
            check(s['paso'] == paso and s['fuoco'] == titolo, f'{pagina} «{nome}»: atteso passo {paso} con fuoco su {titolo}, trovato {s["paso"]} e {s["fuoco"]}')
            check(s['pulsados'] == cinque, f'{pagina} «{nome}»: tornando indietro le risposte si sono perse: {s["pulsados"]}')
        check(not p['vuelta_inicio']['atras'] and p['vuelta_inicio']['pantallas'] == ['s-inicio'], f'{pagina}: tornati all\'apertura, niente tasto indietro')
        check(p['resultado2']['paso'] == '5' and p['resultado2']['modulos'] == p['resultado']['modulos'], f'{pagina}: rifatto il percorso, stesso risultato')
        check(eventi(r) == ev(g, 'visita', 'test_iniciado', 'modulo_iniziato'), f'{pagina}: eventi (ognuno una volta sola): {eventi(r)}')
        risposte = {'lavoratori': '10_100', 'ruolo': 'encargado', 'problemi': ['documentos', 'presupuestos', 'facturas', 'planificacion'], 'gestione': 'excel_whatsapp'}
        check(test(r) == [dict(risposte, gancio=g, lingua=lingua)], f'{pagina}: il test finito si manda una volta sola per visita, anche rifacendolo: {test(r)}')
        check(len(lead(r)) == 1, f'{pagina}: doppio tocco, deve partire un solo contatto, partiti {len(lead(r))}')
        if lead(r):
            c = lead(r)[0]
            check(c['metodo'] == 'POST' and c['tipo'] == 'application/json', f'{pagina}: chiamata sbagliata: {c}')
            check(c['corpo'] == dict(risposte, nome='Marta Prueba', telefono='+34 600 00 00 00', gancio=g, origine='pagina', lingua=lingua, consenso=True), f'{pagina}: dati inviati: {c["corpo"]}')
        f = r['fin']
        check((f['paso'], f['pantallas'], f['fuoco'], f['atras']) == ('6', ['s-gracias'], 't-gracias', False), f'{pagina}: dopo l\'invio riuscito si vede solo il ringraziamento ({f["pantallas"]}, fuoco {f["fuoco"]})')
        check(all(c['u'].startswith(MORTO + '/api/campagna') for c in r['chiamate']), f'{pagina}: chiamata a un indirizzo non previsto')

    # --- tutte e sei le voci: si accendono tutti e nove i moduli (assistente compreso), tutto ancora dentro 375×667, sei valori nel test e nel contatto
    for pagina in PAGINE:
        lingua, g = pagina.split('_')
        T, r, p = TXT[lingua], R[('todas', pagina)], R[('todas', pagina)]['pasos']
        tutte = ['documentos', 'presupuestos', 'facturas', 'planificacion', 'subcontratas', 'gastos']
        check(p['problemas6']['pulsados'] == ['lavoratori:10_100'] + ['problemi:' + v for v in tutte] and not p['problemas6']['aviso'], f'{pagina}: si devono poter segnare tutte e sei le voci: {p["problemas6"]["pulsados"]}')
        s = p['resultado']
        check(s['resultado'] == T['frase'][9] and s['giallo'] == T['giallo9'], f'{pagina}: frase del risultato con nove moduli: «{s["resultado"]}», in giallo «{s["giallo"]}»')
        check(s['modulos'] == [m + ':si' for m in 'ABHCDEGFX'] and T['no'] not in s['textoModulos'] and T['dopo'] not in s['textoModulos'], f'{pagina}: con tutte e sei le voci si accendono tutti e nove i moduli: {s["modulos"]}')
        check(s['leyenda'] == 0, f'{pagina}: con nove moduli accesi la legenda non serve, ne restano {s["leyenda"]} voci')
        for nome in ('problemas6', 'resultado'):
            check(p[nome]['alto'] <= p[nome]['ventana'] == CASA and not p[nome]['largo'], f'{pagina} «{nome}» con tutte le voci: su un telefono {TEL}×{CASA} la schermata è alta {p[nome]["alto"]} px')
        check(not s['rotos'], f'{pagina}: il nome di un modulo esce dalla sua casella: {s["rotos"]}')
        risposte = {'lavoratori': '10_100', 'ruolo': 'titular', 'problemi': tutte, 'gestione': 'varias'}
        check(test(r) == [dict(risposte, gancio=g, lingua=lingua)], f'{pagina}: il test finito porta tutte e sei le voci: {test(r)}')
        check(len(lead(r)) == 1 and lead(r)[0]['corpo'] == dict(risposte, nome='Marta Prueba', telefono='+34 600 00 00 00', gancio=g, origine='pagina', lingua=lingua, consenso=True),
              f'{pagina}: il contatto porta tutte e sei le voci: {[c["corpo"] for c in lead(r)]}')

    # --- cinque voci su sei: sette moduli, l'assistente resta «si aggiunge dopo»
    for pagina in ('it_g1', 'es_g2'):
        T, s = TXT[pagina.split('_')[0]], R[('cinco', pagina)]['pasos']['resultado']
        check(s['resultado'] == T['frase'][7], f'{pagina}: frase con sette moduli: «{s["resultado"]}»')
        check(s['modulos'] == ['A:no', 'B:si', 'H:si', 'C:si', 'D:si', 'E:si', 'G:si', 'F:si', 'X:luego'] and s['leyenda'] == 2, f'{pagina}: con cinque voci l\'assistente resta spento: {s["modulos"]}, legenda {s["leyenda"]}')
        check(s['alto'] <= s['ventana'], f'{pagina}: il risultato con sette moduli non sta nel telefono ({s["alto"]} px)')

    # --- telefoni alti: il contenuto parte dall'alto, sotto il marchio, e non restano vuoti in mezzo
    for chiave in [c for c in R if isinstance(c, tuple) and c[0] == 'alto']:
        _, pagina, w, a = chiave
        if True:
            r = R[chiave]
            for nome, s in list(r['pasos'].items()) + [('fin', r['fin'])]:
                v = s['vuoti']
                check(s['ventana'] == a and s['alto'] <= a and not s['largo'], f'{pagina} «{nome}» a {w}×{a}: la schermata non sta nel telefono ({s["alto"]} px)')
                check(0 <= v['alto'] <= VUOTO_IN_ALTO, f'{pagina} «{nome}» a {w}×{a}: sopra il primo blocco ci sono {v["alto"]} px vuoti')
                check(v['blocchi'] >= 2 and v['mezzo'] <= VUOTO_IN_MEZZO, f'{pagina} «{nome}» a {w}×{a}: tra due blocchi ci sono {v["mezzo"]} px vuoti, il contenuto non parte dall\'alto')

    # --- rifare il test con altre risposte (pagine g2, contatto con l'email)
    for nome, lingua in (('cambia', 'es'), ('cambia_it', 'it')):
        T, r, p = TXT[lingua], R[nome], R[nome]['pasos']
        check(p['primero']['resultado'] == T['frase'][1] and p['primero']['modulos'][0] == 'A:si', f'{nome}: un solo modulo: «{p["primero"]["resultado"]}»')
        check(p['segundo']['resultado'] == T['frase'][2] and [m for m in p['segundo']['modulos'] if m.endswith(':si')] == ['G:si', 'F:si'], f'{nome}: risposte cambiate: «{p["segundo"]["resultado"]}», {p["segundo"]["modulos"]}')
        check(test(r) == [{'gancio': 'g2', 'lavoratori': '10_100', 'ruolo': 'encargado', 'problemi': ['documentos'], 'gestione': 'excel_whatsapp', 'lingua': lingua}], f'{nome}: il test si conta una volta sola, con le prime risposte: {test(r)}')
        check(len(lead(r)) == 1 and lead(r)[0]['corpo'] == {'nome': 'Marta Prueba', 'email': 'marta.prueba@example.com', 'ruolo': 'titular', 'lavoratori': '10_100', 'gancio': 'g2', 'origine': 'pagina',
                                                             'lingua': lingua, 'consenso': True, 'problemi': ['subcontratas', 'gastos'], 'gestione': 'programa'},
              f'{nome}: il contatto porta le risposte ultime e l\'email: {[c["corpo"] for c in lead(r)]}')
        check(eventi(r)[0] == {'gancio': 'g2', 'evento': 'visita'} and r['fin']['pantallas'] == ['s-gracias'], f'{nome}: gancio sbagliato o percorso non finito')

    # --- nessuna scelta al passo 2
    f = R['ninguna']['fin']
    check(f['paso'] == '2' and f['aviso'] == TXT['it']['almeno'] and not test(R['ninguna']), f'senza scelte non si va avanti: passo {f["paso"]}, «{f["aviso"]}»')

    # --- tasto «indietro» del telefono
    p = R['historial']['pasos']
    check([p[k]['paso'] for k in ('papel', 'gestion', 'problemas', 'personas')] == ['4', '3', '2', '1'], f'indietro del telefono: passi {[p[k]["paso"] for k in ("papel", "gestion", "problemas", "personas")]}')
    check(p['personas']['pulsados'] == ['lavoratori:mas_100', 'problemi:gastos', 'gestione:papel'] and p['personas']['fuoco'] == 't-personas', f'indietro del telefono: risposte {p["personas"]["pulsados"]}')

    # --- contatto: errori di campo
    r, f = R['vuoto'], R['vuoto']['fin']
    check(not lead(r), 'contatto vuoto: non deve partire nessun contatto')
    check(f['errori'] == ['e-nome', 'e-contacto', 'e-consenso'] and f['fuoco'] == 'f-nome' and 'f-nome' in f['nonValidi'], f'contatto vuoto: errori {f["errori"]}, fuoco {f["fuoco"]}')
    check(f['stato'] == TXT['it']['controlla'] and f['paso'] == '5' and not f['tasto']['spento'], f'contatto vuoto: stato «{f["stato"]}»')
    check(eventi(r) == ev('g1', 'visita', 'test_iniciado'), f'toccare solo il tasto non conta come modulo iniziato: {eventi(r)}')
    for nome, lingua in (('campo', 'it'), ('campo_es', 'es')):
        r, T = R[nome], TXT[lingua]
        check(not lead(r), f'{nome}: telefono corto o email sbagliata, non parte nulla')
        check(r['pasos']['telefono']['errori'] == ['e-contacto'] and T['telefono'] in r['pasos']['telefono']['textoErrori'][0] and r['pasos']['telefono']['fuoco'] == 'f-contacto',
              f'{nome}: telefono corto: {r["pasos"]["telefono"]["textoErrori"]}')
        check(r['fin']['errori'] == ['e-contacto'] and T['email'] in r['fin']['textoErrori'][0], f'{nome}: email sbagliata: {r["fin"]["textoErrori"]}')
        check(eventi(r) == ev('g1', 'visita', 'test_iniciado', 'modulo_iniziato'), f'{nome}: «modulo_iniziato» una volta sola: {eventi(r)}')

    # --- telefoni italiani e spagnoli, scritti come vengono
    for nome, numero in (('tel_it_prefisso', '+39 333 123 4567'), ('tel_it', '333 1234567'), ('tel_es', '612 345 678')):
        r = R[nome]
        check(len(lead(r)) == 1 and lead(r)[0]['corpo'].get('telefono') == numero and r['fin']['pantallas'] == ['s-gracias'], f'{nome}: il numero «{numero}» deve essere accettato ({r["fin"]["textoErrori"]})')

    # --- invio in corso, invio non riuscito
    for nome, lingua in (('attesa', 'it'), ('attesa_es', 'es')):
        r, f, T = R[nome], R[nome]['fin'], TXT[lingua]
        check(len(lead(r)) == 1 and f['tasto'] == {'spento': True, 'testo': T['invio']} and f['stato'] == T['invio'], f'{nome}: invio in corso, tasto {f["tasto"]}, stato «{f["stato"]}»')
        check(f['paso'] == '5' and not f['fallito'], f'{nome}: invio in corso, resta il risultato')
        check(r['pasos']['resultado']['resultado'] == T['frase'][3], f'{nome}: documenti + preventivi = tre moduli ({r["pasos"]["resultado"]["resultado"]})')
    for modo in MODI_FALLITI:
        r, f = R['fallito_' + modo], R['fallito_' + modo]['fin']
        check(len(lead(r)) == 1, f'{modo}: un solo tentativo, partiti {len(lead(r))}')
        check(f['fallito'] and f['paso'] == '5' and f['pantallas'] == ['s-resultado'], f'{modo}: deve comparire l\'avviso e restare il risultato')
        check(f['valori'] == {'nome': 'Marta Prueba', 'contacto': '+34 600 00 00 00', 'consenso': True}, f'{modo}: il modulo ha perso i dati: {f["valori"]}')
        check(f['tasto'] == {'spento': False, 'testo': TXT['it']['tasto']} and f['fuoco'] == 'fallo', f'{modo}: tasto {f["tasto"]}, fuoco {f["fuoco"]}')
    check(R['fallito_400']['fin']['aiuto'] and R['fallito_429']['fin']['aiuto'] and not R['fallito_rete']['fin']['aiuto'] and not R['fallito_502']['fin']['aiuto'], 'la riga di aiuto compare solo per 400 e 429')

    # --- eventi e test che falliscono: l'utente non vede nulla e arriva in fondo
    for nome in ('eventi_rotti', 'eventi_500'):
        r = R[nome]
        s = r['pasos']['resultado']
        check(s['paso'] == '5' and not s['fallito'] and not s['errori'] and not s['aviso'] and not s['stato'], f'{nome}: un errore di evento o di test non si mostra mai')
        check(r['fin']['pantallas'] == ['s-gracias'] and len(lead(r)) == 1 and len(test(r)) == 1, f'{nome}: il percorso deve finire lo stesso ({r["fin"]["pantallas"]})')

    # --- larghezze e caratteri di riserva; pagina com'è, con la sua Content-Security-Policy
    for (p, w, x), a in L.items():
        check(a and a['esito'] and not a['esito']['fin']['largo'] and a['esito']['fin']['paso'] == '5', f'{p}: a {w} px{" senza i caratteri del sito" if x else ""} la pagina scorre in orizzontale o non risponde')
    for p, c in csp.items():
        check(c and c['js'], f'{p}: con la Content-Security-Policy lo script della pagina non parte')
    return fail


STRETTO_E_GRANDE = [TELEFONO, (1280, None)]
ANCHE_ALTO = [TELEFONO, ALTI[0], (1280, None)]
FOTO = [  # (nome file, pagina, prova, modo, misure)
    ('it_g1_1_apertura', 'it_g1', 'ver_inicio', '200', ANCHE_ALTO), ('it_g1_2_persone', 'it_g1', 'ver_personas', '200', ANCHE_ALTO), ('it_g1_3_problemi', 'it_g1', 'ver_problemas', '200', ANCHE_ALTO),
    ('it_g1_3b_problemi_tutte', 'it_g1', 'ver_seis', '200'), ('it_g1_4_gestione', 'it_g1', 'ver_gestion', '200', ANCHE_ALTO), ('it_g1_5_ruolo', 'it_g1', 'ver_papel', '200', ANCHE_ALTO),
    ('it_g1_6_risultato', 'it_g1', 'ver_resultado', '200', ANCHE_ALTO), ('it_g1_6b_risultato_errore', 'it_g1', 'ver_error', '200'),
    ('it_g1_6c_risultato_non_inviato', 'it_g1', 'ver_no_enviado', 'rete'), ('it_g1_6d_risultato_nove_moduli', 'it_g1', 'ver_nueve', '200'),
    ('it_g1_7_grazie', 'it_g1', 'ver_gracias', '200', ANCHE_ALTO),
    ('it_g2_1_apertura', 'it_g2', 'ver_inicio', '200'), ('it_g2_6_risultato', 'it_g2', 'ver_resultado', '200'),
    ('es_g1_1_apertura', 'es_g1', 'ver_inicio', '200'), ('es_g1_4_gestione', 'es_g1', 'ver_gestion', '200'), ('es_g1_6_risultato', 'es_g1', 'ver_resultado', '200'),
]


def foto(browser, base, cartella):
    os.makedirs(cartella, exist_ok=True)

    def scatta(l):
        n, g, p, m, w, alto = l
        png = os.path.join(cartella, f'{n}_{w}.png')
        if alto:  # un telefono: quello che si vede senza scorrere
            if p in ('ver_error', 'ver_no_enviado'):  # con errori o avvisi la schermata si allunga: la si mostra intera
                alto = max(alto, (((esito(browser, base, g, p, m, w, alto) or {}).get('esito') or {}).get('fin') or {}).get('alto') or alto)
        else:
            alto = max(800, (esito(browser, base, g, p, m, w, 800) or {}).get('alto') or 800)
        chrome(browser, [f'--screenshot={png}', f'--window-size={w},{alto}'], cornice(base, g, p, m, w, alto, '&foto=1'))
        return png
    with ThreadPoolExecutor(4) as ex:
        for png in ex.map(scatta, [(f[0], f[1], f[2], f[3], w, a) for f in FOTO for w, a in (f[4] if len(f) > 4 else STRETTO_E_GRANDE)]):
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
