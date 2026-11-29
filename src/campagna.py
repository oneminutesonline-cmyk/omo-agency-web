"""Pagine della campagna Meta Spagna, dicembre 2026: /es/diagnostico/<slug>/ (una per gancio).

Unica fonte dei ganci: PIANO.md della campagna (cartella MARKETING/campagne/2026-12_puntal-meta-spagna).
Il titolo deve restare identico su immagine, annuncio e pagina: se cambia lì, cambia qui.
Regole dei testi: spagnolo di Spagna, nessun prezzo, nessun numero inventato, si promette solo la diagnosi
di 15 minuti e un sistema montato su misura. «Puntal» compare una volta sola per pagina.
Le pagine non usano cookie né memoria del browser e non caricano nulla da altri domini: parlano solo
con il servizio contatti (API), che salva il contatto e conta visite e moduli iniziati senza dati personali.
"""
import base64, hashlib, html, json, os, re, urllib.parse
from extra import EMAIL, PHONE, PHONE_TEL, WA, SLUGS

QUI = os.path.dirname(os.path.abspath(__file__))
API = "https://omo-demo-lead-omo.vercel.app"
CAL = "https://cal.com/eleonora-saccucci-aveswz/15min?ref=pagina-%s"

# etichetta, indirizzo, titolo, parola in giallo (una sola volta nel titolo), tre righe sul problema
GANCI = [
    ("g1", "documentos", "Un documento caducado te deja fuera de la obra.", "caducado", [
        "Un reconocimiento médico vencido o un curso caducado, y el trabajador no entra.",
        "Lo normal es enterarse en la puerta de la obra.",
        "Montamos a medida el sistema que avisa antes.",
    ]),
    ("g2", "modulos", "No necesitas un ERP. Necesitas tres módulos.", "tres módulos.", [
        "Un ERP entero se paga y se aprende aunque solo uses una parte.",
        "Empieza por lo que hoy te hace perder tiempo y deja el resto para cuando haga falta.",
        "Montamos a medida solo los módulos que tu empresa necesita.",
    ]),
    ("g3", "acceso-obra", "¿Quién puede entrar hoy en tu obra?", "hoy", [
        "A primera hora, con la cuadrilla en la puerta, alguien tiene que saber quién tiene los papeles en regla.",
        "Hoy eso depende de una llamada a la oficina.",
        "Montamos a medida el sistema que lo enseña de un vistazo, sin llamar a nadie.",
    ]),
    ("g4", "presupuestos", "¿Cuántos presupuestos enviaste y nunca volviste a llamar?", "nunca", [
        "El presupuesto sale, el cliente no contesta y nadie vuelve a llamar.",
        "No es dejadez: nadie lleva la cuenta.",
        "Montamos a medida el sistema que te dice a quién llamar hoy.",
    ]),
]

# valori del modulo: gli stessi del servizio contatti (PIANO.md, «I quattro ganci»)
RUOLI = [
    ("titular", "Titular o gerente"),
    ("documentos_prl", "Documentación o prevención"),
    ("encargado", "Encargado de obra"),
    ("administracion", "Administración"),
    ("otro", "Otro"),
]
LAVORATORI = [("menos_10", "Menos de 10"), ("10_100", "De 10 a 100"), ("mas_100", "Más de 100")]

TESTI = {
    "filtro": "Para constructoras de 10 a 100 trabajadores",
    "prova_testo": "Ya trabajan con nosotros:",
    "prova_clienti": "Ediliziacrobatica · Alsina",
    "oferta": "Diagnóstico gratuito de 15 minutos: te decimos qué módulos necesita tu empresa y cuáles no.",
    "l_nombre": "Nombre",
    "l_contacto_ayuda": "Teléfono o correo: con uno de los dos basta.",
    "l_telefono": "Teléfono",
    "l_email": "Correo electrónico",
    "l_papel": "¿Cuál es tu papel en la empresa?",
    "l_trabajadores": "¿Cuántos trabajadores tiene la empresa?",
    "l_trampa": "No rellenes este campo",
    "l_consenso": "Acepto que OMO Agency (CM Digital S.R.L.S.) use estos datos para contactarme sobre el diagnóstico.",
    "l_privacidad": "Política de privacidad",
    "l_quienes": "Quiénes somos",
    "boton": "Pedir el diagnóstico",
    "despues": "Te llamamos o te escribimos en un día laborable para acordar el diagnóstico: una videollamada de 15 minutos con Eleonora, de OMO Agency. Sin compromiso.",
    "fallo_titulo": "No hemos podido enviarlo. Llámanos o escríbenos:",
    "fallo_sigue": "Lo que has escrito sigue en el formulario. Puedes volver a intentarlo.",
    "sinjs": "Este formulario necesita JavaScript. Llámanos o escríbenos:",
    "gracias_titulo": "Gracias.",
    "gracias_texto": "Te llamamos o te escribimos en un día laborable.",
    "gracias_reserva": "Si prefieres elegir tú el día y la hora, resérvalo ahora.",
    "gracias_boton": "Elegir día y hora",
    "gracias_nota": "La reserva se hace en Cal.com, un servicio externo de calendario.",
    "nota_puntal": "Puntal, el sistema por módulos de OMO Agency, no se compra hecho: lo montamos a medida para cada empresa, empezando por lo que hoy le hace perder tiempo.",
    "razon": "OMO Agency es la marca de CM Digital S.R.L.S.",
}

# messaggi usati dallo script della pagina (errori di campo e stati del tasto)
MESSAGGI = {
    "boton": TESTI["boton"],
    "enviando": "Enviando…",
    "revisa": "Revisa los campos marcados.",
    "nombre": "Escribe tu nombre.",
    "nombreEnlace": "Escribe solo tu nombre, sin enlaces.",
    "contacto": "Déjanos un teléfono o un correo para poder llamarte o escribirte.",
    "telefono": "Revisa el teléfono: tiene que tener al menos 9 cifras.",
    "email": "Revisa el correo: le falta algo, por ejemplo la arroba o el dominio.",
    "papel": "Elige tu papel en la empresa.",
    "trabajadores": "Elige cuántos trabajadores tiene la empresa.",
    "consentimiento": "Marca la casilla para que podamos contactarte.",
    "p400": "Revisa los datos del formulario y vuelve a intentarlo.",
    "p429": "Se han hecho demasiados envíos seguidos. Espera un minuto y vuelve a intentarlo.",
}


def unito(testo):
    """Spazi che non vanno a capo: una cifra non resta mai sola in fondo alla riga, i nomi propri non si spezzano."""
    for a in ("15 minutos", "10 a 100", "9 cifras", "OMO Agency", "CM Digital S.R.L.S."):
        testo = testo.replace(a, a.replace(" ", "\u00a0"))
    return testo


def titolo_html(titolo, parola):
    """Titolo con la parola chiave in giallo, come sulle immagini (creativita/genera.py)."""
    if titolo.count(parola) != 1:
        raise ValueError(f"«{parola}» deve comparire una volta sola in «{titolo}»")
    prima, dopo = titolo.split(parola)
    fatto = f"{html.escape(prima)}<b>{html.escape(parola)}</b>{html.escape(dopo)}"
    return fatto.replace("¿", '<span class="alza">¿</span>')


def scelte_html(nome, prefisso, scelte):
    return "\n".join(
        '          <div class="opcion"><input type="radio" id="%s-%s" name="%s" value="%s"><label for="%s-%s">%s</label></div>'
        % (prefisso, v, nome, v, prefisso, v, html.escape(t)) for v, t in scelte)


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
    v = {k: html.escape(unito(t)) for k, t in TESTI.items()}
    v.update({
        "fontcss": fontcss,
        "gancio": gancio,
        "api": API,
        "titolo_testo": html.escape(titolo),
        "titolo_html": titolo_html(titolo, parola),
        "descrizione": html.escape(unito(TESTI["filtro"] + ". " + TESTI["oferta"])),
        "righe_html": "\n".join("      <p>%s</p>" % html.escape(unito(r)) for r in righe),
        "ruoli_html": scelte_html("ruolo", "f-ruolo", RUOLI),
        "lavoratori_html": scelte_html("lavoratori", "f-lav", LAVORATORI),
        "textos_json": html.escape(json.dumps({k: unito(t) for k, t in MESSAGGI.items()}, ensure_ascii=False), quote=True),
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
    """Scrive le quattro pagine in <out>/es/diagnostico/<slug>/index.html. Restituisce gli indirizzi."""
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
