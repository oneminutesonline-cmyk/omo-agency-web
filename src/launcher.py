# Novembre 2026: su telefono la home e' un menu di pulsanti grandi; ogni pulsante apre la sua sezione a tutto schermo.
# Nessuno scorre in fondo alla pagina: si tocca. Su schermo largo la pagina resta quella di sempre.
import html
from extra import X
import agenti  # noqa: F401  (registra le stringhe della sezione agenti)

X.update({
 "lc_title": {"it": "Cosa vuoi vedere?", "es": "¿Qué quieres ver?", "en": "What do you want to see?"},
 "proof_l": {"it": "Caso reale", "es": "Caso real", "en": "Real case"},
 "proof_cta": {"it": "Leggi il caso", "es": "Lee el caso", "en": "Read the case"},
 "lc_back": {"it": "Indietro", "es": "Atrás", "en": "Back"},
 "lc_close": {"it": "Chiudi", "es": "Cerrar", "en": "Close"},
 "lc_demo": {"it": "Guarda la demo", "es": "Mira la demo", "en": "Watch the demo"},
 "lc_demo_h": {"it": "In 30 secondi", "es": "En 30 segundos", "en": "In 30 seconds"},
 "lc_metodo": {"it": "Come lavoriamo", "es": "Cómo trabajamos", "en": "How we work"},
 "lc_metodo_h": {"it": "Da cinque processi a un sistema", "es": "De cinco procesos a un sistema", "en": "From five processes to one system"},
 "lc_agenti": {"it": "Agenti AI", "es": "Agentes IA", "en": "AI agents"},
 "lc_agenti_h": {"it": "Costruisci il tuo ufficio", "es": "Construye tu oficina", "en": "Build your office"},
 "lc_servizi": {"it": "Servizi", "es": "Servicios", "en": "Services"},
 "lc_servizi_h": {"it": "6 servizi, un solo sistema", "es": "6 servicios, un solo sistema", "en": "6 services, one system"},
 "lc_piatt": {"it": "Le app", "es": "Las apps", "en": "The apps"},
 "lc_piatt_h": {"it": "Provale subito", "es": "Pruébalas ya", "en": "Try them now"},
 "lc_clienti": {"it": "Clienti", "es": "Clientes", "en": "Clients"},
 "lc_clienti_h": {"it": "Casi e numeri", "es": "Casos y números", "en": "Cases and numbers"},
 "lc_chi": {"it": "Chi siamo", "es": "Quiénes somos", "en": "About us"},
 "lc_chi_h": {"it": "Le persone di OMO", "es": "Las personas de OMO", "en": "The people at OMO"},
 "lc_blog": {"it": "Novità", "es": "Novedades", "en": "News"},
 "lc_blog_h": {"it": "Dal blog e da LinkedIn", "es": "Del blog y de LinkedIn", "en": "From the blog and LinkedIn"},
 "lc_quiz": {"it": "Fa per te?", "es": "¿Es para ti?", "en": "Is it for you?"},
 "lc_quiz_h": {"it": "Quiz rapido", "es": "Quiz rápido", "en": "Quick quiz"},
 "lc_calc": {"it": "Calcola il risparmio", "es": "Calcula el ahorro", "en": "Calculate your savings"},
 "lc_calc_h": {"it": "Metti i tuoi numeri, vedi la cifra", "es": "Pon tus números y mira la cifra", "en": "Enter your numbers, see the figure"},
})

# (chiave, sezioni che si aprono, serve il video, classi). Ordine per intenzione d'acquisto:
# prima la prova (demo), poi i numeri (risparmio), poi il resto.
TILES = [
 ("demo", ["video"], True, "wide hot"),
 ("calc", ["calcolatore"], False, "wide money"),
 ("metodo", ["metodo", "prima-dopo", "inizia"], False, ""),
 ("agenti", ["agenti"], False, ""),
 ("servizi", ["servizi"], False, ""),
 ("piatt", ["piattaforme"], False, ""),
 ("clienti", ["numeri", "clienti"], False, ""),
 ("chi", ["chi-siamo", "team", "dove"], False, ""),
 ("blog", ["blog"], False, ""),
 ("quiz", ["quiz"], False, ""),
]

def launcher_html(lang, has_video):
    out = []
    for k, targets, needs_video, cls in TILES:
        if needs_video and not has_video:
            continue
        label = X["lc_" + k][lang]
        out.append('<button type="button" class="tile %s" data-targets="%s" data-title="%s"><span class="t-l">%s</span><span class="t-h">%s</span><span class="t-a" aria-hidden="true"></span></button>'
                   % (cls, ",".join(targets), html.escape(label), html.escape(label), html.escape(X["lc_" + k + "_h"][lang])))
    return "".join(out)
