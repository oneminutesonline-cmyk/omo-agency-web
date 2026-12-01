"""Pagine della campagna Meta, una per annuncio e per lingua, ognuna con il «test di un minuto»:
/it/diagnosi/<slug>/ (Italia) e /es/diagnostico/<slug>/ (Spagna). Una sola logica e un solo modello per le due lingue.

Unica fonte di ganci e regole: PIANO.md della campagna (cartella MARKETING/campagne/2026-12_puntal-meta-spagna),
«Variante del 30/11/2026» e «Aggiunta dell'1/12/2026». Il titolo deve restare identico su immagine o video,
annuncio e pagina: se cambia lì, cambia qui.

Il test: apertura → persone in impresa → cosa fa perdere tempo (da 1 a 6 voci, senza limite) → come lo gestite oggi →
ruolo → risultato con i nove moduli e il contatto → ringraziamento. Le regole risposta → moduli sono fisse (REGOLE e
SE_TUTTE, scritte una volta sola in moduli_accesi): nessuna IA.
Regole dei testi: lingua nativa e diretta, nessun prezzo, nessun numero inventato, si promette solo la diagnosi
di 15 minuti e un sistema costruito su misura. «Puntal» compare una volta sola per pagina. In Italia non si
nominano le piattaforme spagnole di controllo dei documenti, né norme o scadenze precise.
Le pagine non usano cookie né memoria del browser e non caricano nulla da altri domini: parlano solo
con il servizio contatti (API), che salva contatto e risposte del test e conta visite, test e moduli iniziati.
"""
import base64, hashlib, html, itertools, json, os, re, urllib.parse
from extra import EMAIL, PHONE, PHONE_TEL, WA, SLUGS

QUI = os.path.dirname(os.path.abspath(__file__))
API = "https://omo-demo-lead-omo.vercel.app"
CAL = "https://cal.com/eleonora-saccucci-aveswz/15min?ref=pagina-%s-%s"  # lingua, gancio: così le prenotazioni si distinguono

# Regole fisse risposta → moduli che si accendono (tabella del piano). Si possono segnare da una a sei voci.
REGOLE = {
    "documentos": ["A"],
    "presupuestos": ["H", "B"],
    "facturas": ["C"],
    "planificacion": ["D", "E"],
    "subcontratas": ["G"],
    "gastos": ["F"],
}
# «C'è chi ha bisogno di tutto»: chi segna TUTTE le voci accende anche l'assistente, quindi tutti e nove i moduli.
# In ogni altro caso il modulo X resta spento, con la scritta «si aggiunge dopo».
SE_TUTTE = "X"
# Valori delle risposte: gli stessi del servizio contatti, uguali in tutte le lingue. Cambiano solo le etichette.
LAVORATORI = ["menos_10", "10_100", "mas_100"]
GESTIONE = ["excel_whatsapp", "programa", "papel", "varias"]
RUOLI = ["titular", "documentos_prl", "encargado", "administracion", "otro"]
LETTERE = ["A", "B", "H", "C", "D", "E", "G", "F", "X"]  # ordine dei nove moduli nel Negozio OMO


def moduli_accesi(risposte):
    """La regola, scritta una volta sola: dalle voci segnate ai moduli accesi, nell'ordine del Negozio OMO.
    Lo script della pagina fa lo stesso conto con gli stessi dati (REGOLE e SE_TUTTE arrivano alla pagina)."""
    accesi = {m for r in risposte for m in REGOLE[r]}
    if set(risposte) == set(REGOLE):
        accesi.add(SE_TUTTE)
    return [m for m in LETTERE if m in accesi]

# Tutto ciò che cambia con la lingua. I nomi dei nove moduli sono quelli già pubblicati nella pagina iniziale del
# Negozio OMO (omo-demo/apps/negozio-omo/src/lib/home-copy.js, blocchi «it» ed «es»): non si inventano.
LINGUE = {
    "es": {
        "base": "/es/diagnostico/",
        "inicio": "/es/",
        "ganci": {
            "g1": ("documentos", "Un documento caducado te deja fuera de la obra.", "caducado", [
                "Un reconocimiento médico vencido o un curso caducado, y el trabajador no entra.",
                "Lo normal es enterarse en la puerta de la obra.",
            ]),
            "g2": ("modulos", "No necesitas un ERP. Necesitas tres módulos.", "tres módulos.", [
                "Un ERP entero se paga y se aprende aunque solo uses una parte.",
                "Empieza por lo que hoy te hace perder tiempo. El resto, cuando haga falta.",
            ]),
        },
        "moduli": ["Trabajadores y seguridad", "Clientes", "Presupuestos", "Facturación", "Obras y planificación", "Obra",
                   "Subcontratas", "Gastos y proveedores", "Asistente y avisos"],
        "lavoratori": ["Menos de 10", "De 10 a 100", "Más de 100"],
        "problemi": ["Documentos y cursos que caducan", "Presupuestos", "Facturas", "Planificación de las obras", "Subcontratas", "Gastos y proveedores"],
        "gestione": ["Excel y WhatsApp", "Un programa de gestión", "Papel y carpetas", "Varias herramientas sueltas"],
        "ruoli": ["Titular o gerente", "Documentación o prevención", "Encargado de obra", "Administración", "Otro"],
        "unite": ("15 minutos", "10 a 100", "9 cifras", "OMO Agency", "CM Digital S.R.L.S."),
        "descrizione": "Para constructoras de 10 a 100 trabajadores. Test de un minuto: ves qué módulos necesita tu empresa y cuáles no.",
        "richiesta": "Hola, quiero el diagnóstico gratuito de 15 minutos. (Ref. %s)",
        "oggetto": "Diagnóstico gratuito de 15 minutos (Ref. %s)",
        "testi": {
            "filtro": "Para constructoras de 10 a 100 trabajadores",
            "prova_testo": "Ya trabajan con nosotros:",
            "prova_clienti": "Ediliziacrobatica · Alsina",
            "empezar": "Hacer el test de un minuto",
            "empezar_nota": "Cuatro preguntas y ves qué módulos necesita tu empresa y cuáles no.",
            "l_atras": "Atrás",
            "p_personas": "¿Cuántas personas trabajan en tu empresa?",
            "p_problemas": "¿Qué te hace perder más tiempo hoy?",
            "p_problemas_pista": "Marca todo lo que os hace perder tiempo.",
            "seguir": "Siguiente",
            "p_gestion": "¿Cómo lo lleváis hoy?",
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
        },
        # messaggi usati dallo script della pagina (avanzamento, risultato, errori di campo, stati del tasto)
        "messaggi": {
            "pregunta": "Pregunta",
            "paso": "{n} de 4",
            "resultado": "Resultado",
            "alMenosUna": "Marca al menos una.",
            # frase del risultato secondo quanti moduli si accendono (da 0 a 9): prima, parola in giallo, dopo.
            # Fino a quattro si dice «no los nueve»; da cinque in su non più; con tutti e nove la frase è la sua.
            "resultados": [["", "", ""]]
                          + [["Tu empresa necesita ", m, ", no los nueve."] for m in ("un módulo", "dos módulos", "tres módulos", "cuatro módulos")]
                          + [["Tu empresa necesita ", m, "."] for m in ("cinco módulos", "seis módulos", "siete módulos", "ocho módulos")]
                          + [["Tu empresa necesita ", "los nueve", " módulos."]],
            "loNecesitas": ", lo necesitas",
            "porAhoraNo": ", por ahora no",
            "seAnade": ", se añade después",
            "boton": "Pedir el diagnóstico",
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
        },
    },
    "it": {
        "base": "/it/diagnosi/",
        "inicio": "/it/",
        "ganci": {
            "g1": ("documenti", "Un documento scaduto ti lascia fuori dal cantiere.", "scaduto", [
                "Basta una visita medica o un corso sulla sicurezza scaduti, e l'operaio non entra.",
                "Di solito lo scopri al cancello del cantiere.",
            ]),
            "g2": ("moduli", "Non ti serve un gestionale intero. Ti servono tre moduli.", "tre moduli.", [
                "Un gestionale intero lo paghi e lo impari tutto, anche se ne usi una parte.",
                "Parti da quello che oggi ti fa perdere tempo. Il resto, quando serve.",
            ]),
        },
        "moduli": ["Lavoratori e sicurezza", "Clienti", "Preventivi", "Fatturazione", "Cantieri e planning", "Cantiere",
                   "Subappaltatori", "Spese e fornitori", "Assistente e avvisi"],
        "lavoratori": ["Meno di 10", "Da 10 a 100", "Più di 100"],
        "problemi": ["Documenti e corsi che scadono", "Preventivi", "Fatture", "Pianificazione dei cantieri", "Subappaltatori", "Spese e fornitori"],
        "gestione": ["Excel e WhatsApp", "Un gestionale", "Carta e faldoni", "Più strumenti scollegati"],
        "ruoli": ["Titolare o direttore", "Documenti o sicurezza", "Capocantiere", "Amministrazione", "Altro"],
        "unite": ("15 minuti", "10 a 100", "9 cifre", "OMO Agency", "CM Digital S.R.L.S."),
        "descrizione": "Per imprese edili da 10 a 100 dipendenti. Test di un minuto: vedi quali moduli servono alla tua impresa e quali no.",
        "richiesta": "Ciao, vorrei la diagnosi gratuita di 15 minuti. (Rif. %s)",
        "oggetto": "Diagnosi gratuita di 15 minuti (Rif. %s)",
        "testi": {
            "filtro": "Per imprese edili da 10 a 100 dipendenti",
            "prova_testo": "Lavorano già con noi:",
            "prova_clienti": "Ediliziacrobatica · Alsina",
            "empezar": "Fai il test di un minuto",
            "empezar_nota": "Quattro domande e vedi quali moduli servono alla tua impresa e quali no.",
            "l_atras": "Indietro",
            "p_personas": "Quante persone lavorano nella tua impresa?",
            "p_problemas": "Che cosa ti fa perdere più tempo oggi?",
            "p_problemas_pista": "Segna tutto quello che vi fa perdere tempo.",
            "seguir": "Avanti",
            "p_gestion": "Come lo gestite oggi?",
            "p_papel": "Qual è il tuo ruolo?",
            "l_modulos": "I nove moduli",
            "por_ahora_no": "per ora no",
            "se_anade": "si aggiunge dopo",
            "oferta": "Lo vediamo insieme? Diagnosi gratuita di 15 minuti",
            "l_nombre": "Nome",
            "l_contacto": "Telefono o email",
            "l_trampa": "Non compilare questo campo",
            "l_consenso": "Accetto che OMO Agency (CM Digital S.R.L.S.) usi questi dati per contattarmi sulla diagnosi.",
            "l_privacidad": "Informativa privacy",
            "l_quienes": "Chi siamo",
            "boton": "Chiedi la diagnosi",
            "fallo_titulo": "Non siamo riusciti a inviarlo. Chiamaci o scrivici:",
            "fallo_sigue": "Quello che hai scritto è ancora qui. Puoi riprovare.",
            "sinjs": "Questo test ha bisogno di JavaScript. Chiamaci o scrivici:",
            "gracias_titulo": "Grazie.",
            "gracias_texto": "Ti chiamiamo o ti scriviamo entro un giorno lavorativo.",
            "gracias_reserva": "Se preferisci scegliere tu il giorno e l'ora, prenota adesso.",
            "gracias_boton": "Scegli giorno e ora",
            "gracias_nota": "La prenotazione si fa su Cal.com, un servizio esterno di calendario.",
            "nota_puntal": "Puntal, il sistema a moduli di OMO Agency, non si compra già fatto: lo costruiamo su misura per ogni impresa, partendo da quello che oggi le fa perdere tempo.",
            "razon": "OMO Agency è il marchio di CM Digital S.R.L.S.",
        },
        "messaggi": {
            "pregunta": "Domanda",
            "paso": "{n} di 4",
            "resultado": "Risultato",
            "alMenosUna": "Segnane almeno una.",
            "resultados": [["", "", ""], ["Ti serve ", "un modulo", ", non tutti e nove."]]
                          + [["Ti servono ", m, ", non tutti e nove."] for m in ("due moduli", "tre moduli", "quattro moduli")]
                          + [["Alla tua impresa servono ", m, "."] for m in ("cinque moduli", "sei moduli", "sette moduli", "otto moduli")]
                          + [["Alla tua impresa servono ", "tutti e nove", " i moduli."]],
            "loNecesitas": ", ti serve",
            "porAhoraNo": ", per ora no",
            "seAnade": ", si aggiunge dopo",
            "boton": "Chiedi la diagnosi",
            "enviando": "Invio in corso…",
            "revisa": "Controlla i campi segnati.",
            "nombre": "Scrivi il tuo nome.",
            "nombreEnlace": "Scrivi solo il tuo nome, senza link.",
            "contacto": "Lasciaci un telefono o un'email per poterti chiamare o scrivere.",
            "telefono": "Controlla il telefono: servono almeno 9 cifre.",
            "email": "Controlla l'email: manca qualcosa, per esempio la chiocciola o il dominio.",
            "consentimiento": "Spunta la casella per poterti contattare.",
            "p400": "Controlla i dati e riprova.",
            "p429": "Troppi invii di seguito. Aspetta un minuto e riprova.",
        },
    },
}
for _l, _d in LINGUE.items():  # le tabelle per lingua diventano coppie (valore o lettera, etichetta)
    _d["privacy"] = "/%s/%s" % (_l, SLUGS[_l]["privacy"])
    for _chiave, _valori in (("moduli", LETTERE), ("lavoratori", LAVORATORI), ("problemi", list(REGOLE)), ("gestione", GESTIONE), ("ruoli", RUOLI)):
        assert len(_d[_chiave]) == len(_valori), (_l, _chiave)
        _d[_chiave] = list(zip(_valori, _d[_chiave]))
    assert _d["messaggi"]["boton"] == _d["testi"]["boton"], _l
    assert set(_d["testi"]) == set(LINGUE["es"]["testi"]) and set(_d["messaggi"]) == set(LINGUE["es"]["messaggi"]), "le due lingue hanno gli stessi testi: " + _l

# lingua, gancio, indirizzo della pagina
PAGINE = [(l, g, LINGUE[l]["base"] + LINGUE[l]["ganci"][g][0] + "/") for l in ("es", "it") for g in ("g1", "g2")]

assert all(m in LETTERE and m != SE_TUTTE for ms in REGOLE.values() for m in ms), "nessuna risposta, da sola, accende l'assistente"
assert moduli_accesi(list(REGOLE)) == LETTERE, "con tutte le voci si accendono tutti e nove i moduli"
# la frase del risultato deve esistere per ogni numero di moduli che si può accendere
POSSIBILI = {len(moduli_accesi(list(c))) for k in range(1, len(REGOLE) + 1) for c in itertools.combinations(REGOLE, k)}
assert all(len(d["messaggi"]["resultados"]) > max(POSSIBILI) and all(d["messaggi"]["resultados"][n][1] for n in POSSIBILI) for d in LINGUE.values())


def unito(testo, parole):
    """Tipografia dei testi: spazi che non vanno a capo (una cifra non resta mai sola in fondo alla riga,
    i nomi propri non si spezzano) e apostrofo tipografico al posto di quello dritto."""
    for a in parole:
        testo = testo.replace(a, a.replace(" ", " "))
    return testo.replace("'", "’")


def titolo_html(titolo, parola):
    """Titolo con la parola chiave in giallo, come sulle immagini e nei video."""
    if titolo.count(parola) != 1:
        raise ValueError(f"«{parola}» deve comparire una volta sola in «{titolo}»")
    prima, dopo = titolo.split(parola)
    fatto = f"{html.escape(prima)}<b>{html.escape(parola)}</b>{html.escape(dopo)}"
    return fatto.replace("¿", '<span class="alza">¿</span>')


def scelte_html(gruppo, scelte, unisci):
    return "\n".join(
        '        <button type="button" class="opcion" data-grupo="%s" data-valor="%s" aria-pressed="false">%s</button>'
        % (gruppo, v, html.escape(unisci(t))) for v, t in scelte)


def moduli_html(moduli, testi):
    """I nove moduli spenti; lo script accende quelli che derivano dalle risposte. L'assistente resta «si aggiunge dopo»."""
    righe = []
    for lettera, nome in moduli:
        dopo = lettera == "X"
        righe.append('        <li data-modulo="%s" data-estado="%s">%s<span class="oculto">, %s</span></li>' % (
            lettera, "luego" if dopo else "no", html.escape(nome), html.escape(testi["se_anade" if dopo else "por_ahora_no"])))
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


def pagina(modello, fontcss, lingua, gancio):
    L = LINGUE[lingua]
    _, titolo, parola, righe = L["ganci"][gancio]
    unisci = lambda t: unito(t, L["unite"])
    domanda = lambda t: html.escape(unisci(t)).replace("¿", '<span class="alza">¿</span>')  # in maiuscolo il «¿» va alzato
    rif = "%s-%s" % (lingua, gancio)  # nei messaggi già scritti: da quale pagina arriva la persona
    messaggi = {k: [[unisci(x) for x in frase] for frase in t] if isinstance(t, list) else unisci(t) for k, t in L["messaggi"].items()}
    v = {k: html.escape(unisci(t)) for k, t in L["testi"].items()}
    v.update({
        "fontcss": fontcss,
        "lingua": lingua,
        "gancio": gancio,
        "api": API,
        "titolo_testo": html.escape(titolo),
        "titolo_html": titolo_html(titolo, parola),
        "h1_clase": ' class="largo"' if len(titolo) > 50 else "",  # i titoli lunghi scendono di corpo per stare nella prima schermata
        "descrizione": html.escape(unisci(L["descrizione"])),
        "righe_html": "\n".join("      <p>%s</p>" % html.escape(unisci(r)) for r in righe),
        "p_personas": domanda(L["testi"]["p_personas"]),
        "p_problemas": domanda(L["testi"]["p_problemas"]),
        "p_gestion": domanda(L["testi"]["p_gestion"]),
        "p_papel": domanda(L["testi"]["p_papel"]),
        "lavoratori_html": scelte_html("lavoratori", L["lavoratori"], unisci),
        "problemi_html": scelte_html("problemi", L["problemi"], unisci),
        "gestione_html": scelte_html("gestione", L["gestione"], unisci),
        "ruoli_html": scelte_html("ruolo", L["ruoli"], unisci),
        "moduli_html": moduli_html(L["moduli"], L["testi"]),
        "textos_json": html.escape(json.dumps(messaggi, ensure_ascii=False), quote=True),
        "reglas_json": html.escape(json.dumps(REGOLE), quote=True),
        "todas": SE_TUTTE,
        "inicio": L["inicio"],
        "privacidad": L["privacy"],
        "cal_href": html.escape(CAL % (lingua, gancio)),
        "tel": PHONE, "tel_href": PHONE_TEL, "email": EMAIL,
        "wa_href": "https://wa.me/%s?text=%s" % (WA, urllib.parse.quote(L["richiesta"] % rif)),
        "mail_href": "mailto:%s?subject=%s" % (EMAIL, urllib.parse.quote(L["oggetto"] % rif)),
    })
    out = re.sub(r"\{\{(?!csp\}\})([a-z0-9_]+)\}\}", lambda m: v[m.group(1)], modello)
    out = out.replace("{{csp}}", csp(out))
    assert "{{" not in out, re.findall(r"\{\{[^}]+\}\}", out)
    return out


def build_campagna(out):
    """Scrive le pagine in <out>/<indirizzo>/index.html. Restituisce gli indirizzi."""
    modello = open(os.path.join(QUI, "campagna.html"), encoding="utf-8").read()
    fontcss = open(os.path.join(QUI, "fonts.css"), encoding="utf-8").read().replace(chr(10), "").replace("  ", " ")
    for lingua, gancio, indirizzo in PAGINE:
        cartella = os.path.join(out, *indirizzo.strip("/").split("/"))
        os.makedirs(cartella, exist_ok=True)
        # «newline» fisso: l'impronta dello script nella regola di sicurezza si calcola sul testo con «\n»
        with open(os.path.join(cartella, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(pagina(modello, fontcss, lingua, gancio))
    return [p[2] for p in PAGINE]
