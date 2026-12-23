# Inside Station 94

The Windows window displays the pixels produced by the guest's VGA adapter. After the bootloader hands control to Linux, the kernel mounts an ext2 filesystem, starts the desktop and opens a Tcl/Tk editor. Pressing F5 launches a real guest process in xterm.

## Follow one frame

1. [cube.py](../examples/cube.py) defines eight points and twelve edges. It rotates each point in the XZ plane, tilts it, then applies a perspective scale of `405.0 / (5 + z)`. Distant points get smaller.
2. Tkinter hands the line coordinates to Tk. The program asks for the next frame after 40 ms. This is a timer request, so the actual frame rate depends on the machine.
3. XFree86 draws the window on the emulated Cirrus display. FVWM supplies the window frame and desktop menu.
4. [display.py](../host/display.py) receives QEMU's local D-Bus display updates. It compresses pixel rectangles for the Windows process over a pipe. The [launcher](../host/station.pyw) displays the rectangles and returns keyboard and mouse events.
5. In [orbit.py](../examples/orbit.py), the moon's angle is a multiple of the planet's angle. This draws circular paths with trigonometry. It makes no attempt to simulate gravitational forces.

## A local computer

The [boot profile](../host/boot) uses QEMU TCG, an ISA PC, one 486-class CPU, 16 MiB of RAM and a 500 MiB IDE disk. The root partition begins at sector 2016 and occupies 478,224 KiB. The rest includes the boot area and Linux swap. The emulated PC has no network adapter. D-Bus stays local to the host. No guest folder mounts, port forwarding, remote desktop or clipboard synchronization are configured.

The launcher starts its own virtual clock and records elapsed time after shutdown. It leaves the Windows clock alone. The **Power off** command ends the desktop session, syncs the disk and requests a guest reboot. QEMU exits on that request. Wait for the Windows panel to return before closing it.

Legacy Linux and emulation have security limitations. Use trusted programs and practice data. Never store passwords or sensitive work inside the guest.

## Python provenance

The interpreter is a **reconstruction of Python 1.0.3**. Its source tree starts at [CPython 46f2402 from August 1, 1994](https://github.com/python/cpython/tree/46f24027f4e77070dd31c2ceedc2efe66e1bd530). That tree reports patch level 3. To recover pieces missing from the imported history, [prepare.py](../tools/prepare.py) uses the C sources in Objects, Parser and Python, the Parser headers and two compatible Include headers from [9717991 on August 30](https://github.com/python/cpython/tree/9717991b782be14666ace8d52a799f5164356508). The version template comes from [Python 1.0.1](https://www.python.org/ftp/python/src/python1.0.1.tar.gz).

This combination may contain changes made after July. The reported build date is the guest clock at compile time. No claim of a byte-identical July release is made.

[build-python](../guest/build-python) compiles a console interpreter and a second executable with the original Tkinter extension. Both builds use the guest's compiler. Graphics examples detect the console interpreter and restart in `tkpython`. The old code uses `from Tkinter import *`, positional configuration dictionaries and `Pack.config`.

## The editor

The blue Workshop uses Tcl 7.3 and Tk 3.6. The editor keeps up to twelve undo steps in memory for buffers of up to 16,000 characters. Opening a file starts a fresh history. The five example filenames receive special treatment. The first save of a changed example picks an unused numbered filename in the same directory. Further saves update that copy. The safeguard applies inside the Workshop. Terminal programs can still write to any file the guest user owns.

## Copy and paste

The editor keeps selections in its own buffer for Ctrl+C, Ctrl+X and Ctrl+V. The Windows preview supports an explicit, one-way import. It normalizes line endings and tabs, validates ASCII and encodes the length, a rolling checksum and the text as hexadecimal keystrokes. F9 opens the receiving pane. The launcher looks for its visual indicator before sending. F10 finishes the transfer. The editor checks the payload before inserting it and leaves execution to the user.

The indicator assumes the default editor position in an 800 × 600 desktop. If the transfer times out, return to the blue editor, close any pop-up, restore its position and try again. Avoid moving windows during transfer. The checksum detects ordinary input errors. It provides no security guarantee.

## Source map

| Directory | Purpose |
| --- | --- |
| [host](../host/) | Windows power panel, virtual clock, display transport and QEMU settings |
| [guest](../guest/) | Guest startup, shutdown, desktop, blue editor, guide and compiler bootstrap |
| [examples](../examples/) | Editable programs that run under the historical interpreter |
| [tools](../tools/) | Verified media selection, disk creation and offline updates on new copies |
| [tests](../tests/) | Local launcher checks without starting a VM |

Some internal file names, including `Taller`, `encender` and `reloj.txt`, preserve compatibility with the earlier Spanish edition. The user-facing Workshop is in English.
