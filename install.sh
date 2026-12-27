#!/bin/sh
# Installs what Twinfin needs, then Twinfin itself. Safe to run again.
# Usage: ./install.sh [WIREGUARD.conf] [--channel NAME] [--check URL]
set -eu
cd "$(dirname "$0")"

VOPONO=1.0.2
VOPONO_SHA256=9249ca58db008d5b25fe63fd3190b653cefa486e9c56cf94e5c2b6c9ae017356
SUDO=sudo
[ "$(id -u)" -eq 0 ] && SUDO=

have() { command -v "$1" >/dev/null 2>&1; }
have_qt() { /usr/bin/python3 -c 'import PySide6.QtWidgets' 2>/dev/null ||
            /usr/bin/python3 -c 'import PyQt6.QtWidgets' 2>/dev/null; }

if have pacman; then
    $SUDO pacman -S --needed curl git iproute2 iptables wireguard-tools libnotify
    have_qt || $SUDO pacman -S --needed pyside6
    if ! have vopono; then
        if have paru; then paru -S vopono-bin
        elif have yay; then yay -S vopono-bin
        else echo "Please install vopono-bin from the AUR, then run this again."; exit 1; fi
    fi
elif have apt-get; then
    $SUDO apt-get update
    $SUDO apt-get install -y curl git iproute2 iptables wireguard-tools libnotify-bin
    have_qt || $SUDO apt-get install -y python3-pyqt6
    if ! have vopono; then
        [ "$(dpkg --print-architecture)" = amd64 ] || {
            echo "Please install vopono yourself: https://github.com/jamesmcm/vopono/releases"; exit 1; }
        tmp=$(mktemp -d)
        trap 'rm -rf "$tmp"' EXIT
        curl -fL -o "$tmp/vopono.deb" \
            "https://github.com/jamesmcm/vopono/releases/download/$VOPONO/vopono_${VOPONO}_amd64.deb"
        echo "$VOPONO_SHA256  $tmp/vopono.deb" | sha256sum -c -
        chmod 755 "$tmp"
        $SUDO apt-get install -y "$tmp/vopono.deb"
    fi
else
    echo "Unknown distribution. Needed: vopono, curl, git, iproute2, iptables,"
    echo "wireguard-tools, and PySide6 or PyQt6. Then run: ./twinfin install"
    exit 1
fi

[ $# -eq 0 ] || ./twinfin setup "$@"

# vopono's daemon starts apps without asking for a password each time
if [ -d /run/systemd/system ]; then
    if [ ! -e /usr/lib/systemd/system/vopono.service ] && [ ! -e /etc/systemd/system/vopono.service ]; then
        echo "vopono.service is missing, see the vopono user guide."
    elif ! systemctl is-active --quiet vopono; then
        $SUDO systemctl enable --now vopono
    fi
    ./twinfin install
else
    ./twinfin install --no-root
fi
