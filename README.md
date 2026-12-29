# Expertball

**English** · [Italiano](README.it.md)

A configuration tool for the **Kensington Expert Mouse** trackball on Linux: buttons, two-button
presses, pointer and scroll ring, with a graphical interface in English and Italian. It is
inspired by KensingtonWorks, which is not available for Linux.

![The Expertball window: a picture of the trackball and the action assigned to the top two buttons](docs/screenshot.png)

> [!NOTE]
> **This project is vibecoded**: the code, tests and documentation were written by an AI
> (Claude) under a person's direction. The program reads input devices and simulates a mouse
> and keyboard, so take a look at the code before installing it.

This is an independent project, not affiliated with Kensington. Kensington, Expert Mouse and
KensingtonWorks are trademarks of their respective owners.

## Features

- **Buttons:** choose an action for each of the 4 buttons and for 4 pairs pressed together.
  Clicks, double click, drag lock, shortcuts, text snippets, programs, websites, media keys.
- **Pointer:** speed, acceleration, slow precision mode, single-axis movement, scrolling with
  the ball.
- **Ring:** speed, direction and inertia; vertical or horizontal scrolling, zoom, volume.
- **Profiles** for each application, with import and export.

## Devices

| Model | ID |
|---|---|
| Expert Mouse, wired | `047d:1020` |
| Expert Mouse Wireless, USB receiver | `047d:8018` |
| Expert Mouse Wireless, Bluetooth | `047d:8019` |

Any other Kensington device with “Expert” in its name is accepted too.

## Installation

You need Python 3.10 or later, python-evdev and PyQt6. If the two packages are missing, the
script installs them with apt, dnf, pacman or zypper.

```bash
git clone https://github.com/SpiritedCranberry229/expertball.git
```

```bash
sudo ./expertball/install.sh
```

Log out and back in, then open **Expertball** from the menu. To change the language, go to
*General → Language / Lingua*.

Optional packages: `xclip` (X11) or `wl-clipboard` (Wayland) to insert text snippets; `xprop` for
application profiles on X11.

If you already use input-remapper or a similar program on the same trackball, turn it off: only
one program at a time can control the device.

### Starting automatically

The service uses XDG autostart, which GNOME, KDE, XFCE and other desktops read. Lightweight window
managers usually ignore it, so there you need to start the service yourself.

On Debian and its derivatives, with X11, add this to `~/.xsessionrc`:

```sh
(
    sleep 5
    /usr/local/bin/expertball quit
    sleep 1
    exec /usr/local/bin/expertball daemon
) >"$HOME/.expertball.log" 2>&1 &
```

If you use `startx` with your own `~/.xinitrc`, put the same lines there, before the final `exec`.
On Sway or Hyprland, start `expertball daemon` from the compositor's configuration.

## Usage

Choose a button in the picture and assign an action. The “1+2” circles stand for two buttons
pressed together. Changes are saved and applied right away, and the service keeps running after
you close the window.

| Command | Effect |
|---|---|
| `expertball` | opens the window |
| `expertball status` | shows the state of the service |
| `expertball pause` / `resume` | pauses / resumes |
| `expertball reload` | reads the configuration again |
| `expertball quit` | stops the service |
| `expertball daemon` | runs the service in the terminal |

The configuration is in `~/.config/expertball/config.json`.

## Troubleshooting

- **The buttons are mixed up:** *General → Identify buttons…*
- **“Without permission to read it”, or an error about `/dev/uinput`:** run `install.sh`, then
  log out and back in.
- **The service does not start by itself:** see [Starting automatically](#starting-automatically).
- **Anything else:** run `expertball quit`, then `expertball daemon` in a terminal, and read the
  messages.

If the service stops or crashes, the trackball goes back to its standard behaviour.

## Limitations

- Application profiles are meant for X11, Sway and Hyprland. On GNOME and KDE with Wayland, only
  the general profile applies.
- Text snippets go through the clipboard: an image held in the clipboard is lost.
- Snippets and commands are stored unencrypted: do not use them for passwords.
- The udev rule lets programs run by the logged-in user simulate a keyboard and mouse through
  `/dev/uinput`. Expertball needs it, but it is a broad permission.
- The service was tested with simulated devices on an Ubuntu kernel, and the window on X11.
  Wayland and Bluetooth have not been tested yet.

## Uninstalling

```bash
sudo ./expertball/uninstall.sh
```

Your personal configuration is kept.

## Development

| File | Contents |
|---|---|
| `expertball/engine.py` | all the logic, with no I/O |
| `expertball/daemon.py` | evdev input, uinput output, control socket |
| `expertball/gui.py` | PyQt6 window |
| `expertball/windows.py` | active window on X11, Sway and Hyprland |
| `expertball/i18n.py` | translations: English texts are the keys |
| `expertball/config.py` | defaults, validation, saving |

```bash
python3 -m pytest tests
```

## License

Expertball's code is released under the [MIT License](LICENSE). PyQt6, which the interface uses and
which is installed separately, has its own license (GPL 3 or commercial).
