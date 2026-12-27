# Twinfin

<img src="twinfin.svg" width="96" align="right" alt="Two shark fins above a wave">

**A second VPN channel for single apps on Linux, next to the VPN that covers your whole computer.**

Deutsche Anleitung: [docs/ANLEITUNG.md](docs/ANLEITUNG.md)

```
computer ──── main VPN ─────────────► server A
   │
   └─ Firefox ── second tunnel ─────► server B
```

[vopono](https://github.com/jamesmcm/vopono) opens the second tunnel in a separate network
namespace that only selected apps can use. Twinfin sets this up and shows it in the tray:

| Icon | Meaning |
|---|---|
| Grey | disconnected |
| Yellow | connected, but no app uses it |
| Green | connected and in use |
| Red with `!` | problem: no connection, wrong address, or an app runs outside the channel |

The menu shows the public address of both connections, the apps in the channel and the data used.

## Set up

You need an Arch-based or Ubuntu-based system with systemd, a desktop with tray icons, and a
**WireGuard file** from any VPN provider that offers them (often under "manual setup"). The main VPN
is optional: use your provider's app as usual, or none at all.

**1. Store the WireGuard file.** It contains your private key, so keep it to yourself. Use a
separate file for each computer.

```sh
mkdir -p ~/.config/twinfin
mv ~/Downloads/YOUR-FILE.conf ~/.config/twinfin/tunnel.conf
chmod 600 ~/.config/twinfin/tunnel.conf
```

**2. Install.** The script also installs vopono and Qt for Python if they are missing. It asks for
your password for that, for one routing rule and, on newer Ubuntu versions, for an AppArmor exception.

```sh
git clone https://github.com/frruit/twinfin.git ~/.local/share/twinfin
cd ~/.local/share/twinfin
./install.sh ~/.config/twinfin/tunnel.conf
```

**3. Try it.** This opens a separate Firefox window through the channel. The page shows the address
of the second tunnel, your normal browser still shows the first one.

```sh
twinfin tray &
twinfin run -- firefox --new-instance --profile "$(mktemp -d)" https://www.whatismyip.com
```

If `twinfin` is not found, log out and in once. From the next login on the icon starts by itself.

## Always start an app through the channel

```sh
twinfin add firefox       # from now on the app menu starts it through the channel
twinfin remove firefox    # back to normal
```

Close the app completely before its first start, otherwise it may only open a new window in the copy
that is already running outside.

| Command | What it does |
|---|---|
| `twinfin` | show status (`--json` for scripts) |
| `twinfin list` | apps that belong to the channel |
| `twinfin run -- CMD` | start a command through the channel once |
| `twinfin open` / `close` | keep the tunnel open without an app / stop doing so |
| `twinfin setup FILE.conf` | use another WireGuard file, for example for another location |
| `twinfin update` | get the newest version; the menu tells you when there is one |

**vopono is already set up?** Pass the name you use with `--custom-netns-name`:
`./install.sh FILE.conf --channel NAME`. `twinfin add` never overwrites your own menu entries unless
you add `--force`, and then `twinfin remove` restores them.

## Good to know

- **Red although you started it correctly?** Some apps use another process name than their launcher.
  Find it with `ps -e`, then `twinfin remove APP` and `twinfin add APP --process NAME`.
- **`twinfin add` covers the app menu and links**, not autostart entries or calls in the terminal.
- **Flatpak and Snap apps** are not supported. On some Ubuntu versions Firefox is a Snap.
- **Leaks:** vopono blocks every way out of the namespace except the tunnel. An app started outside
  is only reported, not blocked.
- **Outside contacts:** Twinfin asks `ipinfo.io` for your public address at start, every five
  minutes and when something changes. Choose another service with `--check URL`. Once a day it looks
  for updates in this repository.

## How it works

1. `twinfin add` copies the app's `.desktop` file to `~/.local/share/applications` and puts
   `twinfin run --` in front of its command. The copy hides the original.
2. `twinfin run` calls `vopono exec`. All apps share one namespace and one tunnel.
3. The service `twinfin-route.service` adds `ip rule add iif <channel>_d lookup main`. Without it,
   the second tunnel would run *inside* the main VPN.
4. Newer Ubuntu versions only let `wg` read files in `/etc/wireguard`. One line in
   `/etc/apparmor.d/local/wg` lets it read the temporary file vopono creates
   ([vopono issue 317](https://github.com/jamesmcm/vopono/issues/317)).
5. The tray icon compares `/proc/<pid>/ns/net` of your processes with the namespace.

## Uninstall

```sh
twinfin uninstall
rm -rf ~/.local/share/twinfin
```

This restores the original app entries and removes the routing rule and the AppArmor exception. Your WireGuard file stays in
`~/.config/twinfin`, and vopono stays installed: `sudo pacman -Rns vopono-bin` or
`sudo apt remove vopono`.

## Alternatives

- [vopono-gui](https://github.com/jamesmcm/vopono): simple launcher window from the vopono project
- [InterMux](https://github.com/Rishi-Bhati/intermux): far more features, can also split Wi-Fi and
  Ethernet

## Development

```sh
python3 -m unittest discover tests
tests/check_private.sh     # no keys, home folders, mail or public IP addresses in the repository
```

Written together with an AI assistant (Claude). Not affiliated with vopono. License: [MIT](LICENSE)
