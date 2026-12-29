# Expertball

[English](README.md) · **Italiano**

Configuratore per la trackball **Kensington Expert Mouse** su Linux: pulsanti, coppie di
pulsanti, puntatore e ghiera, con un'interfaccia grafica in inglese e in italiano. Prende spunto
da KensingtonWorks, che non esiste per Linux.

![Finestra di Expertball: il disegno della trackball e l'azione assegnata ai due pulsanti in alto](docs/screenshot.it.png)

> [!NOTE]
> **Questo progetto è vibecoded**: codice, test e documentazione sono stati scritti da
> un'intelligenza artificiale (Claude) su indicazioni di una persona. Il programma legge i
> dispositivi di input e simula mouse e tastiera: dai un'occhiata al codice prima di
> installarlo.

Progetto indipendente, non affiliato a Kensington. Kensington, Expert Mouse e KensingtonWorks
sono marchi dei rispettivi proprietari.

## Funzioni

- **Pulsanti:** un'azione a scelta per ciascuno dei 4 pulsanti e per 4 coppie premute
  insieme. Clic, doppio clic, blocco trascinamento, scorciatoie, testi pronti, programmi,
  siti, comandi multimediali.
- **Puntatore:** velocità, accelerazione, modalità lenta di precisione, movimento su un solo
  asse, scorrimento con la sfera.
- **Ghiera:** velocità, direzione e inerzia; scorrimento verticale o orizzontale, zoom, volume.
- **Profili** diversi per applicazione, importazione ed esportazione.

## Dispositivi

| Modello | ID |
|---|---|
| Expert Mouse con cavo | `047d:1020` |
| Expert Mouse Wireless, ricevitore USB | `047d:8018` |
| Expert Mouse Wireless, Bluetooth | `047d:8019` |

Viene accettato anche ogni altro dispositivo Kensington con «Expert» nel nome.

## Installazione

Servono Python 3.10 o successivo, python-evdev e PyQt6. Lo script installa i due pacchetti con
apt, dnf, pacman o zypper, se mancano.

```bash
git clone https://github.com/SpiritedCranberry229/expertball.git
```

```bash
sudo ./expertball/install.sh
```

Esci e rientra nella sessione, poi apri **Expertball** dal menu. L'app si apre in inglese: per
passare all'italiano scegli *General → Language / Lingua → Italiano*.

Pacchetti facoltativi: `xclip` (X11) o `wl-clipboard` (Wayland) per inserire testi; `xprop` per
i profili per applicazione su X11; le traduzioni di Qt (su Debian `qt6-translations-l10n`) per avere
in italiano anche i pulsanti standard delle finestre di dialogo, come «Sì» e «No».

Se usi già input-remapper o un programma simile sulla stessa trackball, disattivalo: solo uno
alla volta può controllare il dispositivo.

### Avvio automatico

Il servizio usa l'autostart XDG, letto da GNOME, KDE, XFCE e altri desktop. I window manager
leggeri di solito lo ignorano: in quel caso avvia tu il servizio.

Su Debian e derivate, con X11, aggiungi a `~/.xsessionrc`:

```sh
(
    sleep 5
    /usr/local/bin/expertball quit
    sleep 1
    exec /usr/local/bin/expertball daemon
) >"$HOME/.expertball.log" 2>&1 &
```

Con `startx` e un `~/.xinitrc` personale, metti le stesse righe lì, prima dell'`exec` finale.
Con Sway o Hyprland, avvia `expertball daemon` dalla configurazione del compositor.

## Uso

Scegli un pulsante nel disegno e assegna l'azione. I cerchi «1+2» riguardano due pulsanti
premuti insieme. Le modifiche si salvano e si applicano subito, e il servizio resta attivo anche
a finestra chiusa.

| Comando | Effetto |
|---|---|
| `expertball` | apre la finestra |
| `expertball status` | mostra lo stato del servizio |
| `expertball pause` / `resume` | sospende / riprende |
| `expertball reload` | rilegge la configurazione |
| `expertball quit` | chiude il servizio |
| `expertball daemon` | avvia il servizio nel terminale |

La configurazione è in `~/.config/expertball/config.json`.

## Problemi comuni

- **Pulsanti scambiati:** *Generale → Riconosci i pulsanti…*
- **«Senza permesso di lettura» o errore su `/dev/uinput`:** esegui `install.sh`, poi esci e
  rientra nella sessione.
- **Il servizio non parte da solo:** vedi [Avvio automatico](#avvio-automatico).
- **Altro:** esegui `expertball quit`, poi `expertball daemon` in un terminale e leggi i messaggi.

Se il servizio si chiude o si blocca, la trackball torna al comportamento standard.

## Limiti

- I profili per applicazione sono previsti per X11, Sway e Hyprland. Con GNOME e KDE su Wayland
  vale solo il profilo generale.
- I testi passano dagli appunti: un'immagine presente negli appunti va persa.
- Testi e comandi sono salvati in chiaro: non usarli per le password.
- La regola udev permette ai programmi dell'utente collegato di simulare tastiera e mouse
  tramite `/dev/uinput`. È necessaria al funzionamento, ma è un permesso ampio.
- Il servizio è stato provato con dispositivi simulati su un kernel Ubuntu, la finestra su X11.
  Wayland e Bluetooth non sono ancora stati provati.

## Disinstallazione

```bash
sudo ./expertball/uninstall.sh
```

La configurazione personale resta al suo posto.

## Sviluppo

| File | Contenuto |
|---|---|
| `expertball/engine.py` | tutta la logica, senza I/O |
| `expertball/daemon.py` | lettura evdev, scrittura uinput, socket di controllo |
| `expertball/gui.py` | finestra PyQt6 |
| `expertball/windows.py` | finestra attiva su X11, Sway e Hyprland |
| `expertball/i18n.py` | traduzioni: i testi inglesi fanno da chiave |
| `expertball/config.py` | valori predefiniti, validazione, salvataggio |

```bash
python3 -m pytest tests
```

## Licenza

Il codice di Expertball è distribuito con [licenza MIT](LICENSE). PyQt6, usato
dall'interfaccia e installato a parte, ha una licenza propria (GPL 3 o commerciale).
