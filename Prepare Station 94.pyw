"""Optional Windows front end for the unprivileged WSL disk builder."""
import os
from pathlib import Path
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, ttk

ROOT = Path(__file__).resolve().parent
DISTRIBUTION = "Ubuntu-24.04"
PRECHECK = r'''
set -eu
[ "$(id -u)" != 0 ] || { echo "Use a regular Ubuntu account."; exit 2; }
if [ -e "$HOME/.local/share/estacion94vm" ]; then
  echo "An installation already exists. Nothing will be replaced."
  exit 3
fi
for app in python3 dbus-run-session fakeroot qemu-system-i386 mke2fs debugfs e2fsck as ld; do
  command -v "$app" >/dev/null || { echo "Missing in Ubuntu: $app"; exit 2; }
done
python3 -I -c "from gi.repository import Gio, GLib; import hashlib; assert hasattr(hashlib, 'file_digest')"
qemu-system-i386 -display help | grep -q dbus || { echo "QEMU needs the D-Bus display backend."; exit 2; }
echo "Ubuntu and the emulation tools are ready."
'''
BUILD = r'''
set -eu
cd "$(wslpath -a -u "$1")"
media=$(wslpath -a -u "$2")
if [ -f "$media" ]; then
  command -v 7zz >/dev/null || command -v 7z >/dev/null || { echo "Install 7zip in Ubuntu."; exit 2; }
fi
export PYTHONUNBUFFERED=1
exec bash tools/build.sh "$media"
'''


def command(script, *values):
    exe = Path(os.environ["SystemRoot"]) / "System32/wsl.exe"
    return [str(exe), "-d", DISTRIBUTION, "--exec", "/bin/bash", "-c",
            script, "station94", *map(str, values)]


def worker(events, media):
    try:
        commands = [command(PRECHECK)]
        if media:
            commands.append(command(BUILD, ROOT, media))
        for args in commands:
            with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW) as proc:
                for raw in proc.stdout:
                    events.put(raw.replace(b"\0", b"").decode("utf-8", "replace").strip())
                if proc.wait():
                    events.put(False)
                    return
        events.put(True)
    except OSError as exc:
        events.put(str(exc))
        events.put(False)


class Setup:
    def __init__(self, root):
        self.root = root
        self.busy = False
        self.events = queue.Queue()
        root.title("Station 94   /   First setup")
        root.iconbitmap(str(ROOT / "host/estacion.ico"))
        root.resizable(False, False)
        root.configure(bg="#112544", padx=23, pady=18)
        root.protocol("WM_DELETE_WINDOW", self.close)
        for line, size, color in [
            ("STATION 94   /   FIRST SETUP", 18, "#6df8d5"),
            ("Build a private 500 MiB disk from Slackware 2.0.0.", 12, "white"),
            ("Requires WSL 2 and Ubuntu 24.04. See docs/BUILD.md for packages.", 10, "white"),
            ("The host downloads three Python archives. The guest stays offline.", 10, "white")]:
            tk.Label(root, text=line, bg="#112544", fg=color, font=("Segoe UI", size)).pack(anchor="w")
        self.log = tk.Text(root, width=74, height=12, font=("Consolas", 10), wrap="word",
                           bg="#06152e", fg="#f9f4d9", padx=9, pady=9, state="disabled")
        self.log.pack(pady=(14, 8))
        self.bar = ttk.Progressbar(root, mode="indeterminate")
        self.bar.pack(fill="x", pady=(0, 10))
        self.buttons = []
        for title, callback in [("Check requirements", lambda: self.run(None)),
                                ("Build from ISO...", lambda: self.select(True)),
                                ("Build from folder...", lambda: self.select(False))]:
            button = tk.Button(root, text=title, command=callback, bg="#b9edff", padx=10, pady=4)
            button.pack(side="left", padx=3)
            self.buttons.append(button)
        self.write("Start with Check requirements, then select disc 1 or its extracted folder.")
        self.write("An existing installation is always left in place.")

    def write(self, line):
        self.log.config(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def select(self, iso):
        path = (filedialog.askopenfilename(filetypes=[("Disc 1", "*.iso")]) if iso
                else filedialog.askdirectory(mustexist=True))
        if path:
            self.run(path)

    def run(self, media):
        if self.busy:
            return
        self.busy = True
        self.write("Checking Ubuntu..." if not media else "Checking prerequisites for " + media)
        for button in self.buttons:
            button.config(state="disabled")
        self.bar.start()
        threading.Thread(target=worker, args=(self.events, media), daemon=True).start()
        self.root.after(100, self.poll, media)

    def poll(self, media):
        while not self.events.empty():
            item = self.events.get()
            if isinstance(item, str):
                if item:
                    self.write(item)
                continue
            self.busy = False
            self.bar.stop()
            for button in self.buttons:
                button.config(state="normal")
            if item and media:
                self.write("Ready. Open Start Station 94.cmd and press Power on.")
            elif not item:
                self.write("Stopped. Check the message above and docs/BUILD.md.")
            return
        self.root.after(120, self.poll, media)

    def close(self):
        if self.busy:
            self.write("Wait for the current step to finish before closing this window.")
        else:
            self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    Setup(window)
    window.mainloop()
