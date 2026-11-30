"""Pagine della campagna Meta Spagna: /es/diagnostico/<slug>/, una per video, ognuna con il «test de un minuto».

Unica fonte di ganci e regole: PIANO.md della campagna (cartella MARKETING/campagne/2026-12_puntal-meta-spagna),
«Variante del 30/11/2026». Il titolo deve restare identico su video, annuncio e pagina: se cambia lì, cambia qui.

Il test: apertura → persone in impresa → cosa fa perdere tempo (da 1 a 3) → ruolo → risultato con i nove moduli
e il contatto → gracias. Le regole risposta → moduli sono fisse (REGOLE, qui sotto): nessuna IA.
Regole dei testi: spagnolo di Spagna, nessun prezzo, nessun numero inventato, si promette solo la diagnosi
di 15 minuti e un sistema montato su misura. «Puntal» compare una volta sola per pagina.
Le pagine non usano cookie né memoria del browser e non caricano nulla da altri domini: parlano solo
con il servizio contatti (API), che salva contatto e risposte del test e conta visite, test e moduli iniziati.
"""
import base64, hashlib, html, itertools, json, os, re, urllib.parse
from extra import EMAIL, PHONE, PHONE_TEL, WA, SLUGS

QUI = os.path.dirname(os.path.abspath(__file__))
API = "https://omo-demo-lead-omo.vercel.app"
CAL = "https://cal.com/eleonora-saccucci-aveswz/15min?ref=pagina-%s"

# etichetta, indirizzo, titolo, parola in giallo (una sola volta nel titolo), due righe sotto il titolo
GANCI = [
    ("g1", "documentos", "Un documento caducado te deja fuera de la obra.", "caducado", [
        "Un reconocimiento médico vencido o un curso caducado, y el trabajador no entra.",
        "Lo normal es enterarse en la puerta de la obra.",
    ]),
    ("g2", "modulos", "No necesitas un ERP. Necesitas tres módulos.", "tres módulos.", [
        "Un ERP entero se paga y se aprende aunque solo uses una parte.",
        "Empieza por lo que hoy te hace perder tiempo. El resto, cuando haga falta.",
    ]),
]

# I nove moduli, con i nomi spagnoli già pubblicati nella pagina iniziale del Negozio OMO
# (omo-demo/apps/negozio-omo/src/lib/home-copy.js) e nello stesso ordine. Non si inventano nomi.
MODULI = [
    ("A", "Trabajadores y seguridad"), ("B", "Clientes"), ("H", "Presupuestos"),
    ("C", "Facturación"), ("D", "Obras y planificación"), ("E", "Obra"),
    ("G", "Subcontratas"), ("F", "Gastos y proveedores"), ("X", "Asistente y avisos"),
]
# Regole fisse risposta → moduli che si accendono (tabella del piano). Il modulo X non si accende mai da solo.
REGOLE = {
    "documentos": ["A"],
    "presupuestos": ["H", "B"],
    "facturas": ["C"],
    "planificacion": ["D", "E"],
    "subcontratas": ["G"],
    "gastos": ["F"],
}

# valori delle risposte: gli stessi del servizio contatti
LAVORATORI = [("menos_10", "Menos de 10"), ("10_100", "De 10 a 100"), ("mas_100", "Más de 100")]
PROBLEMI = [
    ("documentos", "Documentos y cursos que caducan"),
    ("presupuestos", "Presupuestos"),
    ("facturas", "Facturas"),
    ("planificacion", "Planificación de las obras"),
    ("subcontratas", "Subcontratas"),
    ("gastos", "Gastos y proveedores"),
]
RUOLI = [
    ("titular", "Titular o gerente"),
    ("documentos_prl", "Documentación o prevención"),
    ("encargado", "Encargado de obra"),
    ("administracion", "Administración"),
    ("otro", "Otro"),
]
MASSIMO_SCELTE = 3
assert [v for v, _ in PROBLEMI] == list(REGOLE), "le scelte del passo 2 sono le risposte della tabella, nello stesso ordine"
assert all(m in dict(MODULI) and m != "X" for ms in REGOLE.values() for m in ms), "le regole accendono solo moduli esistenti, mai l'assistente"

TESTI = {
    "filtro": "Para constructoras de 10 a 100 trabajadores",
    "prova_testo": "Ya trabajan con nosotros:",
    "prova_clienti": "Ediliziacrobatica · Alsina",
    "empezar": "Hacer el test de un minuto",
    "empezar_nota": "Tres preguntas y ves qué módulos necesita tu empresa y cuáles no.",
    "l_atras": "Atrás",
    "p_personas": "¿Cuántas personas trabajan en tu empresa?",
    "p_problemas": "¿Qué te hace perder más tiempo hoy?",
    "p_problemas_pista": "Marca una, dos o tres.",
    "seguir": "Siguiente",
    "p_papel": "¿Cuál es tu papel?",
    "l_modulos": "Los nueve módulos",
    "por_ahora_no": "por ahora no",
    "se_anade": "se añade después",
    "oferta": "¿Lo vemos juntos? Diagnóstico gratuito de 15 minutos",
    "l_nombre": "Nombre",
    "l_contacto": "Teléfono o correo",
    "l_trampa": "No rellenes este campo",
    "l_consenso": "Acepto que OMO Agency (CM Digital S.R.L.S.) use estos datos para contactarme sobre el diagnóstico.",
    "l_privacidad": "Política de privacidad",
    "l_quienes": "Quiénes somos",
    "boton": "Pedir el diagnóstico",
    "fallo_titulo": "No hemos podido enviarlo. Llámanos o escríbenos:",
    "fallo_sigue": "Lo que has escrito sigue aquí. Puedes volver a intentarlo.",
    "sinjs": "Este test necesita JavaScript. Llámanos o escríbenos:",
    "gracias_titulo": "Gracias.",
    "gracias_texto": "Te llamamos o te escribimos en un día laborable.",
    "gracias_reserva": "Si prefieres elegir tú el día y la hora, resérvalo ahora.",
    "gracias_boton": "Elegir día y hora",
    "gracias_nota": "La reserva se hace en Cal.com, un servicio externo de calendario.",
    "nota_puntal": "Puntal, el sistema por módulos de OMO Agency, no se compra hecho: lo montamos a medida para cada empresa, empezando por lo que hoy le hace perder tiempo.",
    "razon": "OMO Agency es la marca de CM Digital S.R.L.S.",
}

# messaggi usati dallo script della pagina (avanzamento, risultato, errori di campo, stati del tasto)
MESSAGGI = {
    "pregunta": "Pregunta",
    "paso": "{n} de 3",
    "resultado": "Resultado",
    "alMenosUna": "Marca al menos una.",
    "hastaTres": "Elige hasta tres. Para marcar otra, quita antes una.",
    "resultadoAntes": "Tu empresa necesita ",
    "numeros": ["", "un módulo", "dos módulos", "tres módulos", "cuatro módulos", "cinco módulos"],
    "resultadoDespues": ", no los nueve.",
    "loNecesitas": ", lo necesitas",
    "porAhoraNo": ", " + TESTI["por_ahora_no"],
    "boton": TESTI["boton"],
    "enviando": "Enviando…",
    "revisa": "Revisa los campos marcados.",
    "nombre": "Escribe tu nombre.",
    "nombreEnlace": "Escribe solo tu nombre, sin enlaces.",
    "contacto": "Déjanos un teléfono o un correo para poder llamarte o escribirte.",
    "telefono": "Revisa el teléfono: tiene que tener al menos 9 cifras.",
    "email": "Revisa el correo: le falta algo, por ejemplo la arroba o el dominio.",
    "consentimiento": "Marca la casilla para que podamos contactarte.",
    "p400": "Revisa los datos y vuelve a intentarlo.",
    "p429": "Se han hecho demasiados envíos seguidos. Espera un minuto y vuelve a intentarlo.",
}
# con tre risposte si accendono al massimo cinque moduli: la frase del risultato deve avere la parola per ogni caso
MASSIMO_ACCESI = max(len({m for p in terna for m in REGOLE[p]}) for terna in itertools.combinations(REGOLE, MASSIMO_SCELTE))
assert len(MESSAGGI["numeros"]) > MASSIMO_ACCESI


def unito(testo):
    """Spazi che non vanno a capo: una cifra non resta mai sola in fondo alla riga, i nomi propri non si spezzano."""
    for a in ("15 minutos", "10 a 100", "9 cifras", "OMO Agency", "CM Digital S.R.L.S."):
        testo = testo.replace(a, a.replace(" ", " "))
    return testo


def titolo_html(titolo, parola):
    """Titolo con la parola chiave in giallo, come sulle immagini e nei video."""
    if titolo.count(parola) != 1:
        raise ValueError(f"«{parola}» deve comparire una volta sola in «{titolo}»")
    prima, dopo = titolo.split(parola)
    fatto = f"{html.escape(prima)}<b>{html.escape(parola)}</b>{html.escape(dopo)}"
    return fatto.replace("¿", '<span class="alza">¿</span>')


def domanda_html(testo):
    return html.escape(unito(testo)).replace("¿", '<span class="alza">¿</span>')


def scelte_html(gruppo, scelte):
    return "\n".join(
        '        <button type="button" class="opcion" data-grupo="%s" data-valor="%s" aria-pressed="false">%s</button>'
        % (gruppo, v, html.escape(unito(t))) for v, t in scelte)


def moduli_html():
    """I nove moduli spenti; lo script accende quelli che derivano dalle risposte. L'assistente resta «se añade después»."""
    righe = []
    for lettera, nome in MODULI:
        dopo = lettera == "X"
        righe.append('        <li data-modulo="%s" data-estado="%s">%s<span class="oculto">, %s</span></li>' % (
            lettera, "luego" if dopo else "no", html.escape(nome), html.escape(TESTI["se_anade" if dopo else "por_ahora_no"])))
    return "\n".join(righe)


def sha256(testo):
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(testo.encode("utf-8")).digest()).decode()


def csp(pagina):
    """Regola stretta: gira solo lo script di questa pagina e si parla solo con il servizio contatti."""
    stile = re.findall(r"<style>(.*?)</style>", pagina, re.S)
    script = re.findall(r"<script>(.*?)</script>", pagina, re.S)
    assert len(stile) == 1 and len(script) == 1, "la pagina deve avere un solo <style> e un solo <script>"
    return "; ".join([
        "default-src 'none'", "script-src " + sha256(script[0]), "style-src " + sha256(stile[0]),
        "font-src 'self'", "img-src 'self'", "connect-src " + API, "base-uri 'none'", "form-action 'none'",
    ])


def pagina(modello, fontcss, gancio, titolo, parola, righe):
    richiesta = "Hola, quiero el diagnóstico gratuito de 15 minutos. (Ref. %s)" % gancio
    messaggi = {k: [unito(x) for x in t] if isinstance(t, list) else unito(t) for k, t in MESSAGGI.items()}
    v = {k: html.escape(unito(t)) for k, t in TESTI.items()}
    v.update({
        "fontcss": fontcss,
        "gancio": gancio,
        "api": API,
        "titolo_testo": html.escape(titolo),
        "titolo_html": titolo_html(titolo, parola),
        "descrizione": html.escape(unito(TESTI["filtro"] + ". Test de un minuto: ves qué módulos necesita tu empresa y cuáles no.")),
        "righe_html": "\n".join("      <p>%s</p>" % html.escape(unito(r)) for r in righe),
        "p_personas": domanda_html(TESTI["p_personas"]),
        "p_problemas": domanda_html(TESTI["p_problemas"]),
        "p_papel": domanda_html(TESTI["p_papel"]),
        "lavoratori_html": scelte_html("lavoratori", LAVORATORI),
        "problemi_html": scelte_html("problemi", PROBLEMI),
        "ruoli_html": scelte_html("ruolo", RUOLI),
        "moduli_html": moduli_html(),
        "textos_json": html.escape(json.dumps(messaggi, ensure_ascii=False), quote=True),
        "reglas_json": html.escape(json.dumps(REGOLE), quote=True),
        "privacidad": "/es/" + SLUGS["es"]["privacy"],
        "cal_href": html.escape(CAL % gancio),
        "tel": PHONE, "tel_href": PHONE_TEL, "email": EMAIL,
        "wa_href": "https://wa.me/%s?text=%s" % (WA, urllib.parse.quote(richiesta)),
        "mail_href": "mailto:%s?subject=%s" % (EMAIL, urllib.parse.quote("Diagnóstico gratuito de 15 minutos (Ref. %s)" % gancio)),
    })
    out = re.sub(r"\{\{(?!csp\}\})([a-z0-9_]+)\}\}", lambda m: v[m.group(1)], modello)
    out = out.replace("{{csp}}", csp(out))
    assert "{{" not in out, re.findall(r"\{\{[^}]+\}\}", out)
    return out


def build_campagna(out):
    """Scrive le pagine in <out>/es/diagnostico/<slug>/index.html. Restituisce gli indirizzi."""
    modello = open(os.path.join(QUI, "campagna.html"), encoding="utf-8").read()
    fontcss = open(os.path.join(QUI, "fonts.css"), encoding="utf-8").read().replace(chr(10), "").replace("  ", " ")
    fatte = []
    for gancio, slug, titolo, parola, righe in GANCI:
        cartella = os.path.join(out, "es", "diagnostico", slug)
        os.makedirs(cartella, exist_ok=True)
        # «newline» fisso: l'impronta dello script nella regola di sicurezza si calcola sul testo con «\n»
        with open(os.path.join(cartella, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(pagina(modello, fontcss, gancio, titolo, parola, righe))
        fatte.append("/es/diagnostico/%s/" % slug)
    return fatte
