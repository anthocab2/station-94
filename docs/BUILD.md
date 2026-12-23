# Build Station 94 on Windows

The Windows launcher and the blue editor are included. You supply a historical CD image and build a private disk. Once installed, you only need the Windows launcher. This guide assumes an existing WSL 2 distribution named `Ubuntu-24.04` and a regular Linux user. The scripts refuse to replace an existing installation.

## 1. Prepare the host

Use **Windows x64**, **Python 3.12 for Windows** with the Python launcher and Tcl/Tk, and **WSL 2** with **Ubuntu 24.04**. Keep the project in a writable Windows folder. Use the supplied ZIP or a checkout that respects `.gitattributes`. Shell and guest scripts require LF line endings.

In PowerShell, from the project directory, check the host.

```powershell
wsl.exe --list --verbose
py -3.12 -c "import tkinter, sys; print(sys.version, tkinter.TkVersion)"
py -3.12 -I tests/test_station.py -v
wsl.exe -d Ubuntu-24.04
```

Inside Ubuntu, install missing packages through your normal package manager. This step uses administrator privileges **inside Ubuntu**. The build itself runs under your regular account.

```bash
sudo apt update
sudo apt install python3 python3-gi dbus-daemon qemu-system-x86 qemu-system-gui \
  seabios binutils e2fsprogs fakeroot util-linux 7zip ca-certificates
qemu-system-i386 -display help | grep dbus
```

Use a QEMU build with the D-Bus display backend. Leave a few GiB free in the Linux filesystem for the CD contents, extracted sources, intermediate images and final disk. Keep WSL's default home directory on its Linux filesystem.

## 2. Supply the media

Obtain [InfoMagic Linux Developer’s Resource, June 1994, disc 1](https://archive.org/details/cdrom-ldr-0694) subject to the archive's access terms and each component's licensing. The expected file is [ldr_0694_disc1.iso](https://archive.org/download/cdrom-ldr-0694/ldr_0694_disc1.iso), 668,346,368 bytes. Check its SHA-256 before using it.

```text
072db9f05ceb014ee739d93ba825e289d3ac30270a4cddda1f7f69e2cb4f857b
```

The builder checks that hash before extracting an ISO. You can also supply a directory containing the extracted disc with the `slakware` and `slakinst` directories intact. Both routes require the 84 file hashes in [slackware.sha256](../tools/slackware.sha256).

## 3. Choose a build method

**Windows setup window.** Open **Prepare Station 94.pyw** with Python 3.12. Click **Check requirements**. Choose **Build from ISO** or **Build from folder**, then wait for the completion message. The window runs the same unprivileged script as the terminal method. It leaves existing installations alone. The host downloads the three source archives listed below.

**Ubuntu terminal.** Use this method for an offline build with a local archive cache or to see the full command line.

From the project root, use the path to your copy of disc 1. The example assumes the ISO is in your WSL home folder.

```bash
bash tools/build.sh "$HOME/ldr_0694_disc1.iso"
```

The host retrieves three pinned Python archives. The guest has no network adapter during the build or normal use. For an offline build, provide the optional second directory containing the following three files. All digests are pinned in [prepare.py](../tools/prepare.py).

| Local name | Source |
| --- | --- |
| `aug01.tar.gz` | [CPython on August 1](https://codeload.github.com/python/cpython/tar.gz/46f24027f4e7) |
| `aug30.tar.gz` | [CPython on August 30](https://codeload.github.com/python/cpython/tar.gz/9717991b782be14666ace8d52a799f5164356508) |
| `python1.0.1.tar.gz` | [Python 1.0.1](https://www.python.org/ftp/python/src/python1.0.1.tar.gz) |

```bash
bash tools/build.sh "$HOME/disc1" "$HOME/station94-sources"
```

Choose one build command. The first, headless boot compiles the two Python executables using Slackware's own GCC, checks imports as the student account and installs LILO. This can take several minutes. Some old tar archives report a single zero block, and modern ext2 tools warn about 128-byte inodes. Check for the final `Disk installed` message. On failure, preserve the diagnostics in the printed build directory.

## 4. Power on

Back in Windows, double-click **Start Station 94.cmd**, then **Power on**. You can also open **host/station.pyw** with Python 3.12's `pythonw.exe`. Keep the application folder in place. At the blue editor, select **Examples → 04 Wireframe cube** and press **F5**. Close the cube, then press **Enter** to return.

## Storage and recovery

- The installed disk lives at `~/.local/share/estacion94vm/estacion94.raw` in Ubuntu. Never attach a physical disk or mount your personal directories inside this guest.
- The launcher keeps its virtual clock in `host/reloj.txt` and writes startup diagnostics to `host/ultimo-arranque.log`. The first interactive boot starts on September 28, 1994.
- Use **Power off** in the editor and wait for **Ready to power on** before closing the launcher. Back up the disk and clock together only while the PC is off. Keep backups private. Never commit a disk or a working directory.
- The build directory is independent of the installed disk after a successful build. It contains third-party files and intermediate disks. Keep it private.
- If the screen fails to open, check the WSL distribution name, Python/Tk installation and the D-Bus backend. If a hash changes, stop and verify the source before proceeding. The launcher has no update service.
