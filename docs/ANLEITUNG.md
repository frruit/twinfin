# Twinfin: zweiter VPN-Kanal für einzelne Programme

[English version](../README.md)

Der ganze Rechner läuft über ein VPN, einzelne Programme laufen gleichzeitig über ein anderes:

```
Rechner ──── Haupt-VPN ─────────────► Server A
   │
   └─ Firefox ── zweiter Tunnel ────► Server B
```

Den zweiten Tunnel baut [vopono](https://github.com/jamesmcm/vopono) in einem abgeschotteten
Netzwerk auf („Netzwerk-Namespace“). Twinfin richtet das ein und zeigt es in der Leiste:

| Symbol | Bedeutung |
|---|---|
| Grau | getrennt |
| Gelb | verbunden, aber kein Programm nutzt den Kanal |
| Grün | verbunden und in Benutzung |
| Rot mit `!` | Problem: keine Verbindung, falsche IP, oder ein Programm läuft am Kanal vorbei |

## Einrichten

Du brauchst ein Arch- oder Ubuntu-basiertes System mit systemd, einen Desktop mit Tray-Symbolen und
eine **WireGuard-Datei** deines VPN-Anbieters (oft unter „Manuelle Einrichtung“). Das Haupt-VPN ist
freiwillig: Nutze wie gewohnt die App deines Anbieters oder gar keins.

**1. WireGuard-Datei ablegen.** Darin steht dein privater Schlüssel, gib sie nicht weiter. Nimm für
jeden Rechner eine eigene Datei.

```sh
mkdir -p ~/.config/twinfin
mv ~/Downloads/DEINE-DATEI.conf ~/.config/twinfin/tunnel.conf
chmod 600 ~/.config/twinfin/tunnel.conf
```

**2. Installieren.** Das Skript installiert auch vopono und Qt für Python, falls sie fehlen. Dafür
für eine Routing-Regel und bei neueren Ubuntu-Versionen für eine AppArmor-Ausnahme fragt es nach
deinem Passwort.

```sh
git clone https://github.com/frruit/twinfin.git ~/.local/share/twinfin
cd ~/.local/share/twinfin
./install.sh ~/.config/twinfin/tunnel.conf
```

**3. Ausprobieren.** Das öffnet ein eigenes Firefox-Fenster über den Kanal. Die Seite zeigt die IP
des zweiten Tunnels, dein normaler Browser weiterhin die erste.

```sh
twinfin tray &
twinfin run -- firefox --new-instance --profile "$(mktemp -d)" https://www.whatismyip.com
```

Wird `twinfin` nicht gefunden, einmal ab- und wieder anmelden. Ab der nächsten Anmeldung startet das
Symbol von selbst.

## Programme dauerhaft umleiten

```sh
twinfin add firefox       # das App-Menü startet es ab jetzt über den Kanal
twinfin remove firefox    # wieder normal
```

Beende das Programm vor dem ersten Start ganz. Sonst öffnet es eventuell nur ein neues Fenster in
der Kopie, die schon außerhalb läuft.

| Befehl | Wirkung |
|---|---|
| `twinfin` | Status anzeigen |
| `twinfin list` | Programme, die zum Kanal gehören |
| `twinfin run -- BEFEHL` | Befehl einmalig über den Kanal starten |
| `twinfin open` / `close` | Tunnel ohne Programm offen halten / nicht mehr |
| `twinfin setup DATEI.conf` | andere WireGuard-Datei nutzen, zum Beispiel für einen anderen Standort |
| `twinfin update` | neueste Version holen; das Menü meldet, wenn es eine gibt |

**vopono ist schon eingerichtet?** Gib den Namen an, den du bei `--custom-netns-name` verwendest:
`./install.sh DATEI.conf --channel NAME`. Eigene Menüeinträge überschreibt `twinfin add` nur mit
`--force`, und `twinfin remove` stellt sie dann wieder her.

## Gut zu wissen

- **Rot, obwohl richtig gestartet?** Manche Programme laufen unter einem anderen Namen als ihr
  Starter. Den Namen findest du mit `ps -e`. Danach `twinfin remove NAME` und
  `twinfin add NAME --process PROZESSNAME`.
- **`twinfin add` gilt für das App-Menü und für Links**, nicht für Autostart oder das Terminal.
- **Flatpak- und Snap-Programme** werden nicht unterstützt. In manchen Ubuntu-Versionen ist Firefox
  ein Snap.
- **Lecks:** vopono sperrt im Namespace jeden Weg außer dem Tunnel. Ein Programm, das außerhalb
  gestartet wurde, meldet Twinfin nur, es blockiert es nicht.
- **Kontakt nach außen:** Twinfin fragt deine öffentliche IP bei `ipinfo.io` ab: beim Start, alle
  fünf Minuten und bei Änderungen. Einen anderen Dienst wählst du mit `--check URL`. Einmal am Tag
  sucht es in diesem Repository nach Updates.

## Entfernen

```sh
twinfin uninstall
rm -rf ~/.local/share/twinfin
```

Das stellt die ursprünglichen Starter wieder her und entfernt Routing-Regel und AppArmor-Ausnahme. Deine
WireGuard-Datei bleibt in `~/.config/twinfin`, und vopono bleibt installiert. Entfernen kannst du es
mit `sudo pacman -Rns vopono-bin` oder `sudo apt remove vopono`.
