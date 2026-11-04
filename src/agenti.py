# Novembre 2026: sezione "Agenti AI" (secondo ufficio online), sviluppata con Giovanni Liguori.
# Si aggiunge a extra.X (chiavi {{x:ag_...}}) ed espone AG_JS per i dati dell'ufficio 3D.
from extra import X

GIOVANNI_URL = "https://giovanniliguori.it/agenti-ai"

X.update({
 "nav_agenti": {"it": "Agenti AI", "es": "Agentes IA", "en": "AI agents"},
 "ag_tag": {"it": "Agenti AI per le imprese", "es": "Agentes de IA para empresas", "en": "AI agents for businesses"},
 "ag_h2": {"it": "Il tuo secondo ufficio online", "es": "Tu segunda oficina en línea", "en": "Your second office, online"},
 "ag_sub": {
  "it": "Scegli i compiti da affidare e guarda nascere i tuoi agenti. Ognuno prepara il lavoro di un reparto e ti porta sulla scrivania solo le decisioni.",
  "es": "Elige las tareas que quieres delegar y mira cómo nacen tus agentes. Cada uno prepara el trabajo de un departamento y solo te lleva a la mesa las decisiones.",
  "en": "Pick the tasks to hand over and watch your agents appear. Each one prepares a department's work and brings only the decisions to your desk."},
 "ag_aria": {
  "it": "Ufficio digitale in 3D: ogni compito acceso porta un agente alla sua postazione.",
  "es": "Oficina digital en 3D: cada tarea activada lleva un agente a su puesto.",
  "en": "3D digital office: every task you switch on brings an agent to its desk."},
 "ag_count": {"it": "agenti al lavoro", "es": "agentes trabajando", "en": "agents at work"},
 "ag_you": {"it": "La tua scrivania", "es": "Tu mesa", "en": "Your desk"},
 "ag_hint": {
  "it": "Accendi e spegni i compiti: ogni agente nasce sulla sua postazione.",
  "es": "Activa y desactiva las tareas: cada agente nace en su puesto.",
  "en": "Switch tasks on and off: each agent appears at its own desk."},
 "ag_tip": {"it": "Trascina per ruotare, tocca un reparto", "es": "Arrastra para girar, toca un departamento", "en": "Drag to rotate, tap a department"},
 "ag_rules_h": {"it": "Tu resti al comando", "es": "Tú sigues al mando", "en": "You stay in charge"},
 "ag_r1_h": {"it": "Cosa legge", "es": "Qué lee", "en": "What it reads"},
 "ag_r1_p": {
  "it": "Ogni agente ha un elenco chiaro delle fonti che può consultare, e nessuna altra.",
  "es": "Cada agente tiene una lista clara de las fuentes que puede consultar, y ninguna más.",
  "en": "Each agent has a clear list of the sources it may read, and no others."},
 "ag_r2_h": {"it": "Cosa prepara", "es": "Qué prepara", "en": "What it prepares"},
 "ag_r2_p": {
  "it": "Bozze, abbinamenti, riepiloghi. Niente parte verso clienti o fornitori senza il tuo ok.",
  "es": "Borradores, conciliaciones, resúmenes. Nada sale hacia clientes o proveedores sin tu visto bueno.",
  "en": "Drafts, matches, summaries. Nothing goes out to customers or suppliers without your approval."},
 "ag_r3_h": {"it": "Quando si ferma", "es": "Cuándo se detiene", "en": "When it stops"},
 "ag_r3_p": {
  "it": "Se un dato non torna o il caso è dubbio, l'agente si ferma e lo porta sulla tua scrivania.",
  "es": "Si un dato no cuadra o el caso es dudoso, el agente se detiene y lo lleva a tu mesa.",
  "en": "If a figure does not add up or a case is unclear, the agent stops and brings it to your desk."},
 "ag_cta": {"it": "Costruiamolo insieme", "es": "Construyámoslo juntos", "en": "Let's build it together"},
 "ag_with": {
  "it": 'Un percorso sviluppato insieme a <a href="%s" target="_blank" rel="noopener">Giovanni Liguori</a>.' % GIOVANNI_URL,
  "es": 'Un proyecto desarrollado junto con <a href="%s" target="_blank" rel="noopener">Giovanni Liguori</a>.' % GIOVANNI_URL,
  "en": 'A programme developed together with <a href="%s" target="_blank" rel="noopener">Giovanni Liguori</a>.' % GIOVANNI_URL},
})

# (reparto, [(compito, cosa fa, quando ti chiama)])
_ZONES = {
 "it": [
  ("Segreteria", [("Posta in arrivo", "Legge la posta, la smista e prepara le risposte standard.", "una richiesta non è chiara o riguarda più persone."),
                  ("Appuntamenti", "Propone orari, conferma e sposta gli appuntamenti in agenda.", "due impegni si sovrappongono."),
                  ("WhatsApp clienti", "Risponde alle domande ricorrenti e raccoglie i dati mancanti.", "il cliente è irritato o chiede una deroga.")]),
  ("Amministrazione", [("Fatture", "Controlla le fatture ricevute contro ordini e preventivi.", "gli importi non coincidono."),
                       ("Solleciti", "Prepara i solleciti di pagamento in base alle scadenze.", "il cliente è strategico o c'è già una trattativa."),
                       ("Riconciliazione", "Abbina i pagamenti in banca alle fatture aperte.", "un pagamento non trova la sua fattura.")]),
  ("Commerciale", [("Preventivi", "Prepara il preventivo da foto, appunti e listino.", "manca una misura o un dato per il prezzo."),
                   ("Nuovi contatti", "Raccoglie le richieste in arrivo e le qualifica.", "il contatto sembra importante e merita una chiamata."),
                   ("Follow-up", "Ricorda ai clienti i preventivi aperti con un messaggio su misura.", "il cliente risponde con dubbi o obiezioni.")]),
  ("Operativo", [("Ordini fornitori", "Prepara gli ordini quando le scorte scendono sotto soglia.", "il prezzo o i tempi cambiano rispetto al solito."),
                 ("Scadenze documenti", "Tiene d'occhio scadenze, rinnovi e documenti da consegnare.", "un documento manca o è scaduto."),
                 ("Report settimanale", "Raccoglie i numeri della settimana in un riepilogo.", "un indicatore si muove fuori dalla norma.")]),
 ],
 "es": [
  ("Secretaría", [("Correo entrante", "Lee el correo, lo clasifica y prepara las respuestas estándar.", "una solicitud no está clara o afecta a varias personas."),
                  ("Citas", "Propone horarios, confirma y cambia las citas de la agenda.", "dos compromisos se solapan."),
                  ("WhatsApp de clientes", "Responde a las preguntas habituales y recoge los datos que faltan.", "el cliente está molesto o pide una excepción.")]),
  ("Administración", [("Facturas", "Compara las facturas recibidas con pedidos y presupuestos.", "los importes no coinciden."),
                      ("Recordatorios de pago", "Prepara los recordatorios de pago según los vencimientos.", "el cliente es estratégico o ya hay una negociación."),
                      ("Conciliación", "Casa los pagos del banco con las facturas abiertas.", "un pago no encuentra su factura.")]),
  ("Comercial", [("Presupuestos", "Prepara el presupuesto a partir de fotos, notas y tarifas.", "falta una medida o un dato para el precio."),
                 ("Contactos nuevos", "Recoge las solicitudes que llegan y las clasifica.", "el contacto parece importante y merece una llamada."),
                 ("Seguimiento", "Recuerda a los clientes los presupuestos abiertos con un mensaje a medida.", "el cliente responde con dudas u objeciones.")]),
  ("Operaciones", [("Pedidos a proveedores", "Prepara los pedidos cuando el stock baja del mínimo.", "el precio o los plazos cambian respecto a lo habitual."),
                   ("Vencimiento de documentos", "Vigila vencimientos, renovaciones y documentos por entregar.", "falta un documento o está caducado."),
                   ("Informe semanal", "Reúne las cifras de la semana en un resumen.", "un indicador se sale de lo normal.")]),
 ],
 "en": [
  ("Front office", [("Incoming mail", "Reads the mail, sorts it and drafts the standard replies.", "a request is unclear or involves several people."),
                    ("Appointments", "Suggests times, confirms and reschedules appointments in the calendar.", "two commitments overlap."),
                    ("Customer WhatsApp", "Answers the usual questions and collects missing details.", "the customer is upset or asks for an exception.")]),
  ("Accounts", [("Invoices", "Checks received invoices against orders and quotes.", "the amounts do not match."),
                ("Payment reminders", "Drafts payment reminders based on due dates.", "the customer is strategic or a negotiation is under way."),
                ("Reconciliation", "Matches bank payments to open invoices.", "a payment cannot find its invoice.")]),
  ("Sales", [("Quotes", "Drafts the quote from photos, notes and the price list.", "a measurement or a price input is missing."),
             ("New leads", "Collects incoming enquiries and qualifies them.", "the lead looks important and deserves a call."),
             ("Follow-up", "Reminds customers of open quotes with a tailored message.", "the customer replies with doubts or objections.")]),
  ("Operations", [("Supplier orders", "Drafts orders when stock falls below the minimum.", "the price or lead time changes from the usual."),
                  ("Document deadlines", "Keeps track of expiries, renewals and documents to submit.", "a document is missing or expired."),
                  ("Weekly report", "Gathers the week's figures into one summary.", "an indicator moves outside the normal range.")]),
 ],
}

_UI = {
 "it": {"agent": "Agente", "off": "spento", "offText": "Questo compito torna alla scrivania di una persona.", "calls": "Ti chiama quando", "nogl": "La vista 3D non si è caricata su questo dispositivo. Gli interruttori qui sotto funzionano lo stesso."},
 "es": {"agent": "Agente", "off": "apagado", "offText": "Esta tarea vuelve a la mesa de una persona.", "calls": "Te avisa cuando", "nogl": "La vista 3D no se ha cargado en este dispositivo. Los interruptores de abajo funcionan igualmente."},
 "en": {"agent": "Agent", "off": "off", "offText": "This task goes back to a person's desk.", "calls": "Calls you when", "nogl": "The 3D view did not load on this device. The switches below still work."},
}

def ag_js(lang):
    return {"zones": [{"name": n, "tasks": [{"n": a, "d": b, "s": c} for a, b, c in ts]} for n, ts in _ZONES[lang]],
            "you": X["ag_you"][lang], **_UI[lang]}
