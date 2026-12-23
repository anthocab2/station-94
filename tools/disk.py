"""Write the temporary bootstrap loader and two partitions to a new file."""
from pathlib import Path
import shutil
import struct
import sys

SECTOR = 512
DISK_END = 1024000
ROOT_START = 2016
SWAP_START = 958464


def chs(sector):
    cylinder = sector // 1008
    return bytes([sector // 63 % 16, 1 + sector % 63 + (cylinder >> 8) * 64, cylinder % 256])


def entry(kind, start, end):
    active = 0x80 if kind == 0x83 else 0
    return struct.pack("<B3sB3sII", active, chs(start), kind, chs(end - 1), start, end - start)


kernel = bytearray(Path("tree/vmlinuz").read_bytes())
loader = Path("mbr").read_bytes()
if len(kernel) >= 0x70000 or kernel[510:512] != b"\x55\xaa" or len(loader) > 446:
    raise ValueError("Unexpected kernel or bootstrap format")
if Path("root.ext2").stat().st_size != (SWAP_START - ROOT_START) * SECTOR:
    raise ValueError("Wrong root filesystem size")
# Select /dev/hda1 only in the one-time loader's copy. LILO uses the original /vmlinuz.
kernel[508:510] = b"\x01\x03"
table = entry(0x83, ROOT_START, SWAP_START) + entry(0x82, SWAP_START, DISK_END)
with open(sys.argv[1], "xb") as disk:
    disk.truncate(DISK_END * SECTOR)
    disk.write(loader.ljust(446, b"\0") + table.ljust(64, b"\0") + b"\x55\xaa" + kernel)
    disk.seek(ROOT_START * SECTOR)
    with open("root.ext2", "rb") as partition:
        shutil.copyfileobj(partition, disk)
    disk.seek(SWAP_START * SECTOR)
    disk.write(bytes([254]) + b"\xff" * 1023 + bytes(3062) + b"SWAP-SPACE")
