#!/bin/bash
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 || $EUID == 0 ]]; then
    echo "Run as a regular WSL user. Usage: bash tools/build.sh <disc1.iso|extracted-dir> [python-cache]" >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
media=$(realpath -e "$1")
args=()
if [[ $# == 2 ]]; then args+=(--cache "$(realpath -e "$2")"); fi
umask 077
target="$HOME/.local/share/estacion94vm"
if [[ -e "$target" || -L "$target" ]]; then
    echo "An installation already exists at $target. Leaving it untouched." >&2
    exit 1
fi
work=$(mktemp -d "$HOME/station94-build.XXXXXXXX")
echo "Build files will stay in $work"
cd "$work"
python3 -I "$root/tools/prepare.py" "$media" "${args[@]}"
fakeroot -- bash "$root/tools/assemble.sh"
if [[ $(od -An -tx1 -j510 -N2 bootstrap.raw | tr -d " ") != 55aa ]]; then echo "Missing boot signature" >&2; exit 1; fi
echo "Building Python in the offline guest. The first boot shuts down automatically."
qemu-system-i386 -audiodev none,id=silent -machine isapc -accel tcg -cpu 486 -smp 1 -m 16M \
    -vga cirrus -display none -nic none -serial none -parallel none -monitor none \
    -boot order=c -drive if=ide,index=0,format=raw,file=bootstrap.raw \
    -rtc base=1994-09-27T09:00:00,clock=rt -no-reboot
python3 -I "$root/tools/upgrade.py" bootstrap.raw ready.raw --clock 1994-09-28T09:00:00 --bootstrap
mkdir -p "$(dirname "$target")"
mkdir -m 700 "$target"
install -m 700 "$root/host/boot" "$target/encender"
install -m 600 "$root/host/display.py" "$target/pantalla.py"
sed "s/@USER@/$(id -un)/g" "$root/host/bus.conf" > "$target/privado.conf"
mv -T ready.raw "$target/estacion94.raw"
echo "Disk installed. Open Start Station 94.cmd from Windows."
