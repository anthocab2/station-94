# Station 94

**What could you build with 16 MiB of RAM and a 486?**

Power on a September 1994 Linux PC from Windows. Write Python in a blue editor, run it on the emulated processor and keep your work on a 500 MiB hard drive. The first program takes seven lines. By the fourth, you're rotating a wireframe cube.

![A wireframe cube rotating in Tkinter on the Station 94 desktop](assets/cube.gif)

[Build your PC](docs/BUILD.md) · [Browse the five programs](examples/) · [How it works](docs/INSIDE.md) · [Test results](docs/TESTS.md)

## Try it in a minute

After the [one-time build](docs/BUILD.md), double-click **Start Station 94.cmd** in Windows and select **Power on**. Wait for LILO, Linux and the blue Python Workshop.

1. Press **F5** in `hello.py`. Try predicting both results before they appear.
2. Press **Enter** to return. Choose **Examples → 04 Wireframe cube**, then press **F5**.
3. Click **Pause**, **Color**, **Reverse** and **Resume**. Then click **Close** and press **Enter**. Change `step = 0.04` to `step = 0.08` near the top and press **F5**. See how the spin changes.
4. When you finish, choose **Power off** and wait for the Windows panel to say **Ready to power on**.

**Experiment without losing the original.** F5 saves and runs your code. If you edit one of the five examples, the Workshop automatically saves a numbered copy such as `cube_1.py`. Press **F3** to make a copy immediately. **Ctrl+Z** and **Ctrl+Y** undo and redo edits. Enter continues the indentation of your current line and adds four spaces after a colon.

| The blue editor | The example shelf |
| --- | --- |
| ![Workshop with the first seven lines of Python](assets/editor.png) | ![Five examples in the Workshop menu](assets/menu.png) |

## Five small experiments

| Program | What to try |
| --- | --- |
| 01 · [Hello and division](examples/hello.py) | Compare `7 / 2` and `7.0 / 2`. Python 1 returns `3` and `3.5`. |
| 02 · [Write a journal](examples/journal.py) | Save a note. Power off, boot again and press Enter at the prompt to read it back. |
| 03 · [Inspect your PC](examples/machine.py) | Read the kernel version, available memory and disk usage from the running guest. |
| 04 · [Wireframe cube](examples/cube.py) | Watch eight vertices become twelve green lines. Try Pause, Reverse and Color. Change the tilt near the top of the file. |
| 05 · [Orbit lab](examples/orbit.py) | Pause a planet and its moon. Change `angle*7` to `angle*3` and compare their motion. |

| Orbit lab | Inside the running PC |
| --- | --- |
| ![Orbit lab drawing a planet and its moon](assets/orbit.png) | ![Slackware reporting Linux 1.0.9 and i486](assets/machine.png) |

## Bring in a snippet from Windows

Copy the code in Windows. In Station 94, choose **New**, type a short file name, then click inside the blue editor. Select **Paste code…** below the screen or press **Ctrl+Shift+V**. Paste into the preview with **Ctrl+V**, review the text and choose **Send to editor**. Wait for the insertion message. Press **F5** when you're ready to run it.

The transfer accepts up to 8,192 ASCII characters after expanding tabs. Use straight quotes and paste code without Markdown fences. **Esc** cancels a transfer. The editor has its own copy, cut and paste buffer. Windows sends reviewed text in one direction through the emulated keyboard. The guest cannot read the Windows clipboard or copy back to it.

## What 1994 feels like

- **One 486-class CPU, 16 MiB RAM, 500 MiB IDE disk and 800 × 600 graphics.** The kernel reserves some RAM. The root partition shares the disk with swap. QEMU uses software emulation, so speed depends on the host.
- **Slackware 2.0.0, Linux 1.0.9, XFree86 2.1.1 and FVWM.** Try **Tools → Terminal** and type `uname -a`, `free` or `df /`. Type `exit` to return.
- **A reconstructed Python 1.0.3 with early Tkinter.** Try `print "Hello"` and `raw_input()`. Python 3 syntax, pip and modern libraries are outside this environment. [See the reconstruction notes](docs/INSIDE.md#python-provenance).
- **A persistent, offline machine.** Work lives in `~/Taller`. The virtual date starts in September 1994. No network adapter, shared host directories or port forwarding. Run only trusted practice code.
- **Modern conveniences.** The Windows power panel, blue Workshop editor, five examples and manual paste tool were built for this project. The programs run inside Linux.

## Before downloading

This is a source project for Windows with WSL 2. A fresh installation requires the historical media, a working QEMU installation and a [one-time local build](docs/BUILD.md). The optional **Prepare Station 94.pyw** window checks your Ubuntu environment and accepts a disc image or an extracted folder. The repository excludes the operating system disc, prebuilt virtual disks, personal files and third-party runtimes. Original software and media retain their respective licensing terms.
