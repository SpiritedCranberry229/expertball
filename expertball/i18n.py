"""Translations. English texts are the keys; other languages map them."""

LANGUAGES = {"en": "English", "it": "Italiano"}

ITALIAN = {
    "All applications": "Tutte le applicazioni",
    "{what}: unknown type {value!r}": "{what}: tipo sconosciuto {value!r}",
    "{what}: expected an object": "{what}: atteso un oggetto",
    "{what}: expected a number": "{what}: atteso un numero",
    "{what}: invalid value {value!r}": "{what}: valore non valido {value!r}",
    "{what}: expected text": "{what}: atteso un testo",
    "{what}: invalid key list": "{what}: elenco di tasti non valido",
    "invalid JSON: {error}": "JSON non valido: {error}",
    "profile": "profilo",
    "configuration": "configurazione",
    "calibration": "calibrazione",
    "profile: invalid application list": "profilo: elenco delle applicazioni non valido",
    "profile name": "nome del profilo",
    "pointer speed": "velocità del puntatore",
    "acceleration": "accelerazione",
    "slowdown": "rallentamento",
    "ring": "ghiera",
    "ring speed": "velocità della ghiera",
    "inertia": "inerzia",
    "invalid calibration": "calibrazione non valida",
    "at least one profile is required": "serve almeno un profilo",
    "language": "lingua",
    "active window tracking unavailable:":
        "rilevamento della finestra attiva non disponibile:",
    "finished": "terminato",
    "connected:": "collegato:",
    "disconnected:": "scollegato:",
    "cannot create the virtual device:": "impossibile creare il dispositivo virtuale:",
    "check that the udev rules are installed, then log out and back in":
        "controlla che le regole udev siano installate e rientra nella sessione",
    "configuration ignored:": "configurazione ignorata:",
    "expertball: the service is already running":
        "expertball: il servizio è già in esecuzione",
    "could not start:": "avvio non riuscito:",
    "text snippets need wl-clipboard (Wayland) or xclip (X11)":
        "per i testi serve wl-clipboard (Wayland) o xclip (X11)",
    "could not insert the text:": "inserimento del testo non riuscito:",
    "unknown command": "comando sconosciuto",
    "the service closed the connection": "il servizio ha chiuso la connessione",
    "expertball: cannot reach the service ({error})":
        "expertball: servizio non raggiungibile ({error})",
    "Configuration tool for the Kensington Expert Mouse":
        "Configuratore per Kensington Expert Mouse",
    "gui (default), daemon, or a command for the service":
        "gui (predefinito), daemon, oppure un comando per il servizio",
    "top left": "in alto a sinistra",
    "top right": "in alto a destra",
    "bottom left": "in basso a sinistra",
    "bottom right": "in basso a destra",
    "top two": "i due in alto",
    "bottom two": "i due in basso",
    "left two": "i due a sinistra",
    "right two": "i due a destra",
    "None": "Nessuna",
    "Low": "Bassa",
    "Medium": "Media",
    "High": "Alta",
    "Shift": "Maiusc",
    "Pressed together: {buttons}": "Pressione insieme: {buttons}",
    "Button: {position}": "Pulsante {position}",
    "Trackball buttons": "Pulsanti della trackball",
    "Click here and press a key": "Fai clic qui e premi un tasto",
    "Action": "Azione",
    "Tick the modifiers, then press the main key. Letters follow their position on the "
    "keyboard.":
        "Spunta i modificatori, poi premi il tasto principale. Le lettere seguono la posizione "
        "sulla tastiera.",
    "Text to insert": "Testo da inserire",
    "Paste with Ctrl + Shift + V (terminals)": "Incolla con Ctrl + Maiusc + V (terminali)",
    "The text goes through the clipboard, which is then restored if it held text. It is stored "
    "unencrypted: do not use it for passwords.":
        "Il testo passa dagli appunti, che poi vengono ripristinati se contenevano testo. È "
        "salvato in chiaro: non usarlo per le password.",
    "https://… or ~/Documents": "https://… oppure ~/Documenti",
    "The first click holds the left button down; the second one, or a left click, releases it.":
        "Il primo clic tiene premuto il pulsante sinistro; il secondo, o un clic sinistro, lo "
        "rilascia.",
    "Sends {keys}.": "Invia {keys}.",
    "Only while held down": "Solo mentre tengo premuto",
    "Switch on and off with each press": "Attiva e disattiva a ogni pressione",
    "Identify buttons": "Riconoscimento dei pulsanti",
    "Press the <b>{position}</b> button ({number} of 4). Press Esc to cancel.":
        "Premi il pulsante <b>{position}</b> ({number} di 4). Esc per annullare.",
    "This button has already been identified. ":
        "Questo pulsante è già stato riconosciuto. ",
    "Profile": "Profilo",
    "Settings for": "Impostazioni per",
    "Add application…": "Aggiungi applicazione…",
    "Remove": "Rimuovi",
    "Buttons": "Pulsanti",
    "Pointer": "Puntatore",
    "Ring": "Ghiera",
    "General": "Generale",
    "Choose a button in the picture. The “1+2” circles assign an action to two buttons pressed "
    "together.":
        "Scegli un pulsante nel disegno. I cerchi «1+2» assegnano un'azione alla pressione di "
        "due pulsanti insieme.",
    "Pointer speed": "Velocità del puntatore",
    "Speed": "Velocità",
    "Acceleration": "Accelerazione",
    "Reduced speed": "Velocità ridotta",
    "“Slow pointer”": "«Puntatore lento»",
    "These settings add to the desktop's own. To use only this acceleration, turn off the one "
    "in your mouse settings.":
        "Questi valori si aggiungono a quelli del desktop. Per usare solo questa "
        "accelerazione, disattiva quella nelle impostazioni del mouse.",
    "Function": "Funzione",
    "Ring speed": "Velocità della ghiera",
    "Inertia": "Inerzia",
    "Off": "Disattivata",
    "Reverse the scrolling direction": "Inverti la direzione di scorrimento",
    "Two-button press window": "Tempo per la pressione doppia",
    "Identify buttons…": "Riconosci i pulsanti…",
    "If the buttons are mixed up": "Se i pulsanti sono scambiati",
    "Configuration": "Configurazione",
    "Import…": "Importa…",
    "Export…": "Esporta…",
    "Reset…": "Ripristina…",
    "Cannot read the configuration": "Configurazione non leggibile",
    "{error}\n\nThe defaults are shown. The file stays as it is until you change a "
    "setting:\n{path}":
        "{error}\n\nSono mostrati i valori predefiniti. Il file resta com'è finché non "
        "modifichi un'impostazione:\n{path}",
    "Could not save": "Salvataggio non riuscito",
    "Could not import": "Importazione non riuscita",
    "Could not export": "Esportazione non riuscita",
    "Application profiles": "Profili per applicazione",
    "This session offers no way to know which window is active, so application profiles will "
    "not switch on.\n\nThey work on X11, Sway and Hyprland.":
        "In questa sessione non è possibile sapere quale finestra è attiva, quindi i profili "
        "per applicazione non si attiveranno.\n\nFunzionano su X11, Sway e Hyprland.",
    "Add application": "Aggiungi applicazione",
    "Application (choose a recently used one or type the window class; * matches any text):":
        "Applicazione (scegli tra quelle usate di recente o scrivi la classe della finestra; * "
        "vale per qualsiasi testo):",
    "Remove profile": "Rimuovi profilo",
    "Remove the settings for “{name}”?": "Rimuovere le impostazioni per «{name}»?",
    "Import": "Importa",
    "Replace the current configuration?\n\nA configuration can contain commands to run: only "
    "import files you trust.":
        "Sostituire la configurazione attuale?\n\nUna configurazione può contenere comandi da "
        "eseguire: importa solo file di cui ti fidi.",
    "Export": "Esporta",
    "Reset": "Ripristina",
    "Go back to the default settings? Application profiles will be deleted too.":
        "Tornare alle impostazioni predefinite? Verranno eliminati anche i profili delle "
        "applicazioni.",
    "Start service": "Avvia il servizio",
    "Resume": "Riprendi",
    "Pause": "Sospendi",
    "The service is not running: settings have no effect.":
        "Il servizio non è in esecuzione: le impostazioni non hanno effetto.",
    "The service ignored the configuration: {error}":
        "Configurazione ignorata dal servizio: {error}",
    "Paused: the trackball is using its standard behaviour.":
        "Sospeso: la trackball usa il comportamento standard.",
    "Connected: {devices}": "Collegato: {devices}",
    "Trackball found, but without permission to read it. Install the udev rules (install.sh) "
    "and reconnect the device.":
        "Trackball trovata, ma senza permesso di lettura. Installa le regole udev (install.sh) "
        "e ricollega il dispositivo.",
    "No Expert Mouse found: plug it in or pair it over Bluetooth.":
        "Nessun Expert Mouse trovato: collegalo o accoppialo via Bluetooth.",
    "Service not started": "Servizio non avviato",
    "The service stopped right away. Usually it cannot access /dev/uinput: run install.sh, "
    "then log out and back in.\n\nFor details, run “expertball daemon” in a terminal.":
        "Il servizio si è chiuso subito. Di solito manca l'accesso a /dev/uinput: esegui "
        "install.sh, poi esci e rientra nella sessione.\n\nPer i dettagli esegui «expertball "
        "daemon» in un terminale.",
    "Left click": "Clic sinistro",
    "Right click": "Clic destro",
    "Middle click": "Clic centrale",
    "Page back": "Pagina indietro",
    "Page forward": "Pagina avanti",
    "Double click": "Doppio clic",
    "Drag lock": "Blocco trascinamento",
    "Pointer and scrolling": "Puntatore e scorrimento",
    "Slow pointer": "Puntatore lento",
    "Single-axis movement": "Movimento su un solo asse",
    "Scroll with the ball": "Scorri con la sfera",
    "Change ring function": "Cambia funzione della ghiera",
    "Scroll up": "Scorri su",
    "Scroll down": "Scorri giù",
    "Scroll left": "Scorri a sinistra",
    "Scroll right": "Scorri a destra",
    "Editing": "Modifica",
    "Copy": "Copia",
    "Cut": "Taglia",
    "Paste": "Incolla",
    "Undo": "Annulla",
    "Select all": "Seleziona tutto",
    "Save": "Salva",
    "Find": "Trova",
    "Enter": "Invio",
    "Delete": "Canc",
    "Windows and tabs": "Finestre e schede",
    "Next window": "Finestra successiva",
    "Close window": "Chiudi finestra",
    "Super key (overview or menu)": "Tasto Super (panoramica o menu)",
    "New tab": "Nuova scheda",
    "Close tab": "Chiudi scheda",
    "Next tab": "Scheda successiva",
    "Screenshot": "Cattura schermo",
    "Mute": "Muto",
    "Play / pause": "Riproduci / pausa",
    "Next track": "Brano successivo",
    "Previous track": "Brano precedente",
    "Custom": "Personalizzate",
    "Keyboard shortcut…": "Scorciatoia da tastiera…",
    "Insert text…": "Inserisci un testo…",
    "Open a file, folder or website…": "Apri file, cartella o sito…",
    "Run a command…": "Esegui un comando…",
    "Other": "Altro",
    "No action": "Nessuna azione",
    "Vertical scrolling": "Scorrimento verticale",
    "Horizontal scrolling": "Scorrimento orizzontale",
    "Zoom (Ctrl + scrolling)": "Zoom (Ctrl + scorrimento)",
    "Empty shortcut": "Scorciatoia vuota",
    "Ring: {mode}": "Ghiera: {mode}",
    "Right Ctrl": "Ctrl dx",
    "Right Shift": "Maiusc dx",
    "Right Super": "Super dx",
    "Space": "Spazio",
    "PgUp": "Pag ↑",
    "PgDn": "Pag ↓",
    "Home": "Inizio",
    "End": "Fine",
    "Del": "Canc",
}

CATALOGUES = {"it": ITALIAN}
_current = {}


def set_language(code):
    global _current
    _current = CATALOGUES.get(code, {})


def _(text):
    return _current.get(text, text)
