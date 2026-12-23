# What was verified

The Windows installation and a separate fresh disk were tested locally. The fresh build used verified packages from an extracted disc, cached Python archives and QEMU 8.2.2 under WSL 2 with Ubuntu 24.04. The Windows tests used Python 3.12 and Tk.

| Check | Observed result |
| --- | --- |
| Boot and shutdown | Two starts from the Windows shortcut reached the blue editor. Power off returned to the panel. |
| Historical software | The guest reported Linux 1.0.9, i486 and Python 1.0.3. |
| Fresh build | The builder checked 83 packages and the disc README. Slackware compiled the console and Tk interpreters and installed LILO. The guest booted from its own IDE disk. |
| Editor | The internal cut and paste controls restored selected text. A complete 1,347-character version of the cube program was sent through the Windows preview and ran with F5. The editor adds its own final newline on save. |
| Hello | Integer division printed 3 and floating-point division printed 3.5. |
| Journal | The note `retro94` was visible on the next cold start. |
| Machine | The expanded output window showed the kernel, memory and filesystem figures without wrapping the table. |
| Cube and orbit | The cube rotated, and the orbit demo paused and resumed. The GIF records the guest display. |
| Editing a demo | The first edit saved to `hello_1.py`. F3 chose `hello_2.py` on the next boot. The original was unchanged. |
| History and indentation | Enter indented a Python block. Undo removed the last digit, redo restored it and F5 ran the two-line program. |
| Interactive cube | Pause, Color, Reverse and Resume worked in the historical Tkinter window. |
| First setup | The Windows setup window detected an existing installation and left it intact. The full fresh build used the shell script. |
| Storage | Read-only ext2 checks completed, and the existing workshop files matched their pre-upgrade hashes. |

| Python 1 arithmetic | The journal after a restart |
| --- | --- |
| ![Hello and division output](../assets/hello.png) | ![The persisted note in the journal](../assets/journal.png) |

## Repeat the checks

Run `py -3.12 -I tests/test_station.py -v` on Windows. The seven host tests cover encoding, invalid paste input, example files, virtual time, editor shortcuts, preservation of edited files and the emulation profile.

To test persistence yourself, open **Examples → Write a journal**, run it and enter a note. Return with Enter. Select **Power off**, wait for the panel and power on again. Run the journal and press Enter at the empty prompt. You should see your earlier note.

The tests used an existing Windows runtime and a local QEMU installation. Direct ISO extraction, online retrieval during a completely fresh install, and every possible Windows or WSL release were outside this test run.
