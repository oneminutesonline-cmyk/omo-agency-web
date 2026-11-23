# Ottobre 2026: call da 15 minuti, offerta d'ingresso, video, cookie banner.
# Si aggiunge a extra.X (stesse chiavi {{x:...}} del template).
from extra import X

# Evento Cal.com gia' esistente (Google Meet, collegato al calendario di Ele).
# Per passare a 20 minuti: creare l'evento da 20 min su Cal.com e cambiare qui BOOK_URL/BOOK_EMBED/BOOK_MIN.
BOOK_URL = "https://cal.com/eleonora-saccucci-aveswz/15min?ref=sito"
BOOK_EMBED = "https://cal.com/eleonora-saccucci-aveswz/15min?ref=sito&layout=month_view"
BOOK_MIN = 15
CONSENT_VERSION = 1  # se cambia, il banner riappare a tutti

X.update({
 "hero_stat2_n": {"it": "15 min", "es": "15 min", "en": "15 min"},
 "hero_micro": {"it": "Gratis, senza impegno, nessun modulo da compilare.", "es": "Gratis, sin compromiso, sin formularios.", "en": "Free, no strings attached, no form to fill in."},
 "hero_wa": {"it": "Preferisci scrivere? WhatsApp", "es": "¿Prefieres escribir? WhatsApp", "en": "Prefer to write? WhatsApp"},
 "book_cta": {"it": "Prenota 15 minuti gratis", "es": "Reserva 15 minutos gratis", "en": "Book 15 minutes, free"},
 "book_h3": {"it": "Scegli giorno e ora", "es": "Elige día y hora", "en": "Pick a day and time"},
 "book_note": {
  "it": "Videocall su Google Meet. Scegli un orario nel calendario e ricevi subito la conferma. Nessun modulo da compilare.",
  "es": "Videollamada en Google Meet. Elige un horario en el calendario y recibe la confirmación al instante. Sin formularios.",
  "en": "Video call on Google Meet. Pick a slot in the calendar and get an instant confirmation. No form to fill in."},
 "book_embed_btn": {"it": "Mostra il calendario qui", "es": "Mostrar el calendario aquí", "en": "Show the calendar here"},
 "book_embed_note": {
  "it": "Il calendario è un servizio esterno (Cal.com): se lo carichi, Cal.com riceve il tuo indirizzo IP e può usare propri cookie tecnici.",
  "es": "El calendario es un servicio externo (Cal.com): si lo cargas, Cal.com recibe tu dirección IP y puede usar cookies técnicas propias.",
  "en": "The calendar is an external service (Cal.com): if you load it, Cal.com receives your IP address and may use its own technical cookies."},
 "form_h3": {"it": "Preferisci scriverci?", "es": "¿Prefieres escribirnos?", "en": "Prefer to write to us?"},
 "sticky_book": {"it": "Prenota 15 min", "es": "Reserva 15 min", "en": "Book 15 min"},
 "sticky_wa": {"it": "Scrivici su WhatsApp", "es": "Escríbenos por WhatsApp", "en": "Message us on WhatsApp"},
 "tab_cae": {"it": "Idoneità", "es": "CAE", "en": "CAE"},
 "calc_street": {"it": "Via Roma 45", "es": "Calle Mayor 45", "en": "High Street 45"},
 "foot_brand": {"it": "OMO Agency, il sito è 1minutesonline.agency", "es": "OMO Agency, la web es 1minutesonline.agency", "en": "OMO Agency, this site is 1minutesonline.agency"},

 # ---- come iniziare
 "start_tag": {"it": "Come iniziare", "es": "Cómo empezar", "en": "How to start"},
 "start_h2": {"it": "Tre modi per iniziare, dal più leggero", "es": "Tres formas de empezar, de la más ligera", "en": "Three ways to start, lightest first"},
 "start_sub": {
  "it": "Non devi comprare un sistema al buio. Si parte da una conversazione e si sale solo se ha senso.",
  "es": "No tienes que comprar un sistema a ciegas. Se empieza con una conversación y se avanza solo si tiene sentido.",
  "en": "You don't have to buy a system blind. We start with a conversation and go further only if it makes sense."},
 "start1_t": {"it": "Diagnosi gratuita", "es": "Diagnóstico gratuito", "en": "Free diagnosis"},
 "start1_m": {"it": "15 min, online, gratis", "es": "15 min, online, gratis", "en": "15 min, online, free"},
 "start1_d": {
  "it": "Una call su Google Meet. Ci racconti cosa gestite a mano oggi e ti diciamo, senza impegno, da dove ha senso partire.",
  "es": "Una llamada en Google Meet. Nos cuentas qué gestionáis hoy a mano y te decimos, sin compromiso, por dónde tiene sentido empezar.",
  "en": "A Google Meet call. You tell us what you handle by hand today and we tell you, no strings attached, where it makes sense to start."},
 "start1_c": {"it": "Prenota 15 min", "es": "Reserva 15 min", "en": "Book 15 min"},
 "start2_t": {"it": "Audit in 2 settimane", "es": "Auditoría en 2 semanas", "en": "2-week audit"},
 "start2_m": {"it": "2 settimane, costo definito prima di iniziare", "es": "2 semanas, coste definido antes de empezar", "en": "2 weeks, cost agreed before we start"},
 "start2_d": {
  "it": "Analizziamo processi, documenti e strumenti con la direzione e le persone chiave. Ricevi la mappa di ciò che gestite a mano, le priorità per risparmio atteso e un piano con tempi e costi.",
  "es": "Analizamos procesos, documentos y herramientas con la dirección y las personas clave. Recibes el mapa de lo que gestionáis a mano, las prioridades según el ahorro esperado y un plan con plazos y costes.",
  "en": "We analyse processes, documents and tools with management and key people. You get a map of what you handle by hand, priorities by expected savings and a plan with timing and costs."},
 "start2_c": {"it": "Parlane in call", "es": "Hablemos en la llamada", "en": "Talk it through on a call"},
 "start3_t": {"it": "Formazione AI finanziata", "es": "Formación en IA financiada", "en": "Funded AI training"},
 "start3_m": {"it": "Per aziende italiane", "es": "Para empresas italianas", "en": "For Italian companies"},
 "start3_d": {
  "it": "Formazione e discovery sull'AI per il tuo personale. Può essere finanziata con fondi interprofessionali o bandi pubblici: verifichiamo insieme se rientri, caso per caso.",
  "es": "Formación y discovery de IA para tu personal. Puede financiarse con fondos interprofesionales o convocatorias públicas: verificamos juntos si encajas, caso por caso.",
  "en": "AI training and discovery for your staff. It can be funded through interprofessional funds or public grants: we check together whether you qualify, case by case."},
 "start3_c": {"it": "Verifica se rientri", "es": "Comprueba si encajas", "en": "Check if you qualify"},

 # ---- video
 "vid_tag": {"it": "Guardalo in azione", "es": "Míralo en acción", "en": "See it in action"},
 "vid_h2": {"it": "Un video per ogni problema dell'impresa", "es": "Un vídeo para cada problema de la empresa", "en": "One video for every problem a company has"},
 "vid_demos": {"it": "Gli altri video", "es": "Los demás vídeos", "en": "More videos"},
 "vid_cantiere_fermo": {"it": "Operaio fermo davanti al cantiere", "es": "Trabajador parado en la obra", "en": "Worker stopped at the job site"},
 "vid_quattro_cose": {"it": "Quattro cose in un solo sistema", "es": "Cuatro cosas en un solo sistema", "en": "Four things in one system"},
 "vid_commerciali": {"it": "Per i commerciali", "es": "Para comerciales", "en": "For sales teams"},
 "vid_semaforo": {"it": "Documenti degli operai, col semaforo", "es": "Documentos de trabajadores, con semáforo", "en": "Worker documents, with a traffic light"},
 "vid_subappaltatori": {"it": "Subappaltatori in regola", "es": "Subcontratas en regla", "en": "Compliant subcontractors"},
 "vid_commessa": {"it": "La commessa in tempo reale", "es": "La obra en tiempo real", "en": "The job in real time"},
 "vid_preventivi": {"it": "Preventivi veloci", "es": "Presupuestos rápidos", "en": "Fast quotes"},
 "vid_partner": {"it": "Per chi accompagna le imprese", "es": "Para quien acompaña a las empresas", "en": "For those who support companies"},
 "vid_metodo": {"it": "Il metodo in sei passi", "es": "El método en seis pasos", "en": "The six-step method"},

 # ---- cookie banner
 "ck_title": {"it": "La tua privacy", "es": "Tu privacidad", "en": "Your privacy"},
 "ck_text": {
  "it": "Questo sito non usa cookie di profilazione né statistiche. Ricorda solo la tua scelta. I contenuti esterni, come il calendario di prenotazione, si caricano solo se acconsenti.",
  "es": "Esta web no usa cookies de perfilado ni de analítica. Solo recuerda tu elección. Los contenidos externos, como el calendario de reservas, solo se cargan si lo aceptas.",
  "en": "This site uses no profiling or analytics cookies. It only remembers your choice. External content, such as the booking calendar, loads only if you agree."},
 "ck_accept": {"it": "Accetta", "es": "Aceptar", "en": "Accept"},
 "ck_reject": {"it": "Rifiuta", "es": "Rechazar", "en": "Reject"},
 "ck_custom": {"it": "Personalizza", "es": "Personalizar", "en": "Customise"},
 "ck_save": {"it": "Salva la scelta", "es": "Guardar la elección", "en": "Save choice"},
 "ck_more": {"it": "Cookie policy", "es": "Política de cookies", "en": "Cookie policy"},
 "ck_nec_t": {"it": "Necessari", "es": "Necesarias", "en": "Necessary"},
 "ck_nec_d": {
  "it": "Ricordano la tua scelta su questo banner. Non possono essere disattivati.",
  "es": "Recuerdan tu elección en este aviso. No se pueden desactivar.",
  "en": "They remember your choice on this banner. They cannot be switched off."},
 "ck_ext_t": {"it": "Contenuti esterni", "es": "Contenidos externos", "en": "External content"},
 "ck_ext_d": {
  "it": "Il calendario di prenotazione Cal.com incorporato nella pagina. Se disattivato, il pulsante di prenotazione apre Cal.com in un'altra scheda.",
  "es": "El calendario de reservas de Cal.com incrustado en la página. Si lo desactivas, el botón de reserva abre Cal.com en otra pestaña.",
  "en": "The Cal.com booking calendar embedded in the page. If off, the booking button opens Cal.com in a new tab."},
 "ck_manage": {"it": "Gestisci cookie", "es": "Gestionar cookies", "en": "Manage cookies"},
 "ck_close": {"it": "Chiudi", "es": "Cerrar", "en": "Close"},
})

# Dati dimostrativi nei mockup delle piattaforme: nell'italiano non devono parlare spagnolo.
MOCK = {
 "it": {
  "gest": [("Rifacimento facciata, Frosinone", "€ 42.300", "Approvato", "ok"), ("Ponteggio copertura, Cassino", "€ 18.900", "In revisione", "wait"),
           ("Impermeabilizzazione, Sora", "€ 27.150", "Preventivo", "wait"), ("Ristrutturazione, Latina", "€ 64.700", "In cantiere", "ok")],
  "hub": ["Edil Rossi S.r.l.", "Impianti Bianchi", "Cartongessi Nord S.r.l.", "Elettricisti Conti"],
  "cae": ["DURC", "POS e DUVRI", "Patente a crediti", "Cassa Edile"]},
 "es": {
  "gest": [("Reforma fachada, Sant Cugat", "€ 42.300", "Aprobado", "ok"), ("Andamio cubierta, Badalona", "€ 18.900", "En revisión", "wait"),
           ("Impermeabilización, Terrassa", "€ 27.150", "Presupuesto", "wait"), ("Rehabilitación, L'Hospitalet", "€ 64.700", "En obra", "ok")],
  "hub": ["Estructuras Martí S.L.", "Instalaciones Roig", "Pladur Nord S.L.", "Electricistas Vidal"],
  "cae": ["Obralia", "Nalanda", "eCordina", "Civit"]},
 "en": {
  "gest": [("Facade refurbishment, Sant Cugat", "€ 42,300", "Approved", "ok"), ("Roof scaffolding, Badalona", "€ 18,900", "Under review", "wait"),
           ("Waterproofing, Terrassa", "€ 27,150", "Quote", "wait"), ("Refurbishment, L'Hospitalet", "€ 64,700", "On site", "ok")],
  "hub": ["Estructuras Martí S.L.", "Instalaciones Roig", "Pladur Nord S.L.", "Electricistas Vidal"],
  "cae": ["Obralia", "Nalanda", "eCordina", "Civit"]},
}
# Il video di presentazione esiste solo in italiano e spagnolo.
VIDEO_LANGS = ("it", "es")

# ---- calcolatrice risparmio (2026-10-22) ----
# Costo azienda di una risorsa amministrativa a Roma: minimo CCNL Edilizia Industria, impiegato 4 livello,
# 2.095,89 EUR/mese dal 1/3/2026 (ANCE) x 13/12 (tredicesima) x 1,40 (contributi, TFR, oneri: STIMA) = ~3.180.
CALC_COST = 3180
CALC_FEE = 250
CALC_SRC = "https://ance.it/wp-content/uploads/allegati/2026-TABELLA_RETRIBUZIONI_MARZO_2026.pdf"
LOCALE = {"it": "it-IT", "es": "es-ES", "en": "en-GB"}
X.update({
 "nav_calc": {"it": "Calcolatore", "es": "Calculadora", "en": "Calculator"},
 "calc_tag": {"it": "Calcola il risparmio", "es": "Calcula el ahorro", "en": "Work out the savings"},
 "calc_h2": {"it": "Quanto costa oggi il tempo che OMO ti restituisce?", "es": "¿Cuánto cuesta hoy el tiempo que OMO te devuelve?", "en": "What does the time OMO gives back cost you today?"},
 "calc_sub": {
  "it": "Scegli i moduli e indica quante ore al giorno la tua amministrazione ci dedica oggi. Il calcolo confronta il costo di una risorsa fissa con il canone di OMO. Non è un taglio di personale: è tempo restituito alle persone.",
  "es": "Elige los módulos e indica cuántas horas al día dedica hoy tu administración. El cálculo compara el coste de un recurso fijo con la cuota de OMO. No es un recorte de plantilla: es tiempo devuelto a las personas.",
  "en": "Pick the modules and enter how many hours a day your admin team spends on them today. The calculation compares the cost of a full-time employee with OMO's fee. It is not about cutting staff: it is time given back to people."},
 "calc_mod_h": {"it": "Moduli e ore al giorno oggi", "es": "Módulos y horas al día hoy", "en": "Modules and hours per day today"},
 "calc_hub_d": {"it": "Subappaltatori e documenti per cantiere", "es": "Subcontratas y documentos por obra", "en": "Subcontractors and documents per site"},
 "calc_cae_n": {"it": "Idoneità imprese", "es": "CAE", "en": "CAE"},
 "calc_cae_d": {"it": "DURC, DUVRI, POS, patente a crediti, Cassa Edile", "es": "Obralia, Nalanda, eCordina, Civit", "en": "Obralia, Nalanda, eCordina, Civit"},
 "calc_gest_d": {"it": "Richieste, preventivi e apertura cantiere", "es": "Solicitudes, presupuestos y apertura de obra", "en": "Requests, quotes and site opening"},
 "calc_scaf_d": {"it": "Misurazione facciate e preventivo ponteggi", "es": "Medición de fachadas y presupuesto de andamios", "en": "Facade measuring and scaffolding quotes"},
 "calc_unit": {"it": "ore al giorno", "es": "horas al día", "en": "hours a day"},
 "calc_less": {"it": "Meno mezza ora", "es": "Menos media hora", "en": "Half an hour less"},
 "calc_more": {"it": "Più mezza ora", "es": "Más media hora", "en": "Half an hour more"},
 "calc_ass": {"it": "Modifica le assunzioni", "es": "Modifica las hipótesis", "en": "Edit the assumptions"},
 "calc_cost_l": {"it": "Costo mensile di una risorsa a tempo pieno (€)", "es": "Coste mensual de un recurso a jornada completa (€)", "en": "Monthly cost of a full-time employee (€)"},
 "calc_fee_l": {"it": "Canone OMO per modulo (€/mese)", "es": "Cuota de OMO por módulo (€/mes)", "en": "OMO fee per module (€/month)"},
 "calc_setup_l": {"it": "Costo di attivazione una tantum (€, facoltativo)", "es": "Coste de activación único (€, opcional)", "en": "One-off activation cost (€, optional)"},
 "calc_out_h": {"it": "Il confronto", "es": "La comparación", "en": "The comparison"},
 "calc_bar_today": {"it": "Oggi: risorsa fissa", "es": "Hoy: recurso fijo", "en": "Today: full-time employee"},
 "calc_bar_omo": {"it": "Con OMO", "es": "Con OMO", "en": "With OMO"},
 "calc_per_month": {"it": "al mese", "es": "al mes", "en": "per month"},
 "calc_k_save": {"it": "Risparmio al mese", "es": "Ahorro al mes", "en": "Saving per month"},
 "calc_k_year": {"it": "Risparmio in un anno", "es": "Ahorro en un año", "en": "Saving in a year"},
 "calc_k_ratio": {"it": "Ogni 1 € in OMO", "es": "Por cada 1 € en OMO", "en": "Per 1 € spent on OMO"},
 "calc_k_ratio_u": {"it": "di costo evitato", "es": "de coste evitado", "en": "of cost avoided"},
 "calc_k_hours": {"it": "Ore restituite al mese", "es": "Horas devueltas al mes", "en": "Hours given back per month"},
 "calc_k_fte": {"it": "Risorse a tempo pieno liberate", "es": "Recursos a jornada completa liberados", "en": "Full-time employees freed up"},
 "calc_k_pay": {"it": "Rientro dell'investimento", "es": "Recuperación de la inversión", "en": "Payback"},
 "calc_now": {"it": "subito", "es": "inmediata", "en": "immediate"},
 "calc_months": {"it": "mesi", "es": "meses", "en": "months"},
 "calc_cta": {"it": "Verifica i tuoi numeri in 15 minuti", "es": "Verifica tus números en 15 minutos", "en": "Check your numbers in 15 minutes"},
 "calc_note": {
  "it": "Esempio illustrativo, con ipotesi che puoi modificare. Il costo di una risorsa amministrativa a Roma, circa 3.180 € al mese, è una stima: minimo contrattuale di un impiegato di 4° livello del CCNL Edilizia Industria (2.095,89 € al mese dal 1° marzo 2026, fonte: <a href=\"%s\" target=\"_blank\" rel=\"noopener\">tabella ANCE</a>), più tredicesima e circa il 40% tra contributi, TFR e oneri. Le ore risparmiate dipendono dalla tua azienda e si verificano insieme nella call. Il canone è per modulo; l'attivazione non è compresa nel calcolo, a meno che tu non la inserisca.",
  "es": "Ejemplo ilustrativo, con hipótesis que puedes modificar. El coste de un recurso administrativo en Roma, unos 3.180 € al mes, es una estimación: mínimo del convenio de un empleado de nivel 4 del CCNL Edilizia Industria (2.095,89 € al mes desde el 1 de marzo de 2026, fuente: <a href=\"%s\" target=\"_blank\" rel=\"noopener\">tabla ANCE</a>), más la paga extra y aproximadamente un 40% entre cotizaciones, TFR y cargas. Las horas ahorradas dependen de tu empresa y se verifican juntos en la llamada. La cuota es por módulo; la activación no se incluye en el cálculo salvo que la introduzcas.",
  "en": "Illustrative example, with assumptions you can change. The cost of an administrative employee in Rome, about €3,180 a month, is an estimate: the contractual minimum for a level-4 clerk under the Italian construction-industry collective agreement (CCNL Edilizia Industria, €2,095.89 a month from 1 March 2026, source: <a href=\"%s\" target=\"_blank\" rel=\"noopener\">ANCE table</a>), plus the 13th-month payment and roughly 40% for social contributions, severance accrual and other costs. Hours saved depend on your company and are checked together on the call. The fee is per module; activation is not included unless you enter it."},
})
for _l in ("it", "es", "en"):
    X["calc_note"][_l] = X["calc_note"][_l].replace("%s", CALC_SRC)
