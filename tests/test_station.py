"""Host-only checks. No QEMU, disk mounts or clipboard access."""
import datetime as dt
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
station = runpy.run_path(str(ROOT / "host/station.pyw"))
encode = station["encode_paste"]


class StationTests(unittest.TestCase):
    def test_editor_packet(self):
        text = 'if 7 / 2 == 3:\r\n\tprint "OK"\r'
        packet = encode(text)
        body = bytes.fromhex(packet[8:])
        self.assertEqual(body, b'if 7 / 2 == 3:\n    print "OK"\n')
        self.assertEqual(int(packet[:4], 16), len(body))
        checksum = 0
        for byte in body:
            checksum = (checksum * 31 + byte) % 65521
        self.assertEqual(int(packet[4:8], 16), checksum)
        self.assertRegex(packet, "^[0-9a-f]+$")

    def test_limits(self):
        self.assertEqual(len(encode("a" * 8192)), 16392)
        for value in ("", "a" * 8193, "\t" * 2049, "\x1b", "\0", "“hello”"):
            with self.assertRaises(ValueError):
                encode(value)

    def test_all_demos(self):
        scripts = sorted((ROOT / "examples").glob("*.py"))
        self.assertEqual([s.stem for s in scripts], ["cube", "hello", "journal", "machine", "orbit"])
        for script in scripts:
            buf = script.read_text(encoding="ascii")
            self.assertEqual(bytes.fromhex(encode(buf)[8:]), buf.encode("ascii"))
            self.assertIn(script.name, (ROOT / "guest/workshop.tcl").read_text())

    def test_virtual_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            start = station["read_clock"](folder)
            self.assertEqual(start, dt.datetime(1994, 9, 28, 9))
            station["store_clock"](folder, start, 10)
            self.assertGreater(station["read_clock"](folder), start)
            (folder / "reloj.txt").write_text("1980-01-01")
            with self.assertRaises(ValueError):
                station["read_clock"](folder)

    def test_editor_shortcuts(self):
        source = (ROOT / "guest/workshop.tcl").read_text()
        for binding in ("<Control-z>", "<Control-y>", "<F3>", "<F5>", "<BackSpace>"):
            self.assertIn("bind .c " + binding, source)

    def test_upgrade_preserves_modified_examples(self):
        # Only a known release file can opt into an in-place migration on a new disk.
        migration = runpy.run_path(str(ROOT / "tools/upgrade.py"))["stock_cube"]
        self.assertFalse(migration("examples/cube.py", b"print 42"))
        self.assertFalse(migration("examples/hello.py", b"print 42"))
        self.assertFalse(migration("examples/cube.py", (ROOT / "examples/cube.py").read_bytes()))

    def test_machine_profile(self):
        boot = (ROOT / "host/boot").read_text()
        for option in ("-nic none", "-monitor none", "-display dbus", "-cpu 486",
                       "-accel tcg", "-smp 1", "-m 16M", "-machine isapc", "-no-reboot"):
            self.assertIn(option, boot)
        for option in ("-virtfs", "-fsdev", "-netdev", "hostfwd=", "-vnc", "-spice"):
            self.assertNotIn(option, boot)


if __name__ == "__main__":
    unittest.main()
