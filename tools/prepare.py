"""Collect verified inputs in a fresh build directory. Run under WSL."""
import argparse
import hashlib
import shutil
import subprocess
import tarfile
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ISO_HASH = "072db9f05ceb014ee739d93ba825e289d3ac30270a4cddda1f7f69e2cb4f857b"
GITHUB = "https://codeload.github.com/python/cpython/tar.gz/"
SOURCES = {
    "aug01.tar.gz": (GITHUB + "46f24027f4e7",
                     "dd0cf6aa23fa5316fb9ec36052cbfd45d8bb95210834f39b2828126b76aaa795"),
    "aug30.tar.gz": (GITHUB + "9717991b782be14666ace8d52a799f5164356508",
                     "2f656cd25f929e1655cc29e5c63d8f77979c6ee16822d7a38ad6eef233712ed0"),
    "python1.0.1.tar.gz": ("https://www.python.org/ftp/python/src/python1.0.1.tar.gz",
                           "1ce4167d0a297a6f9cc74f9b8da53ff359d872c18bf10e98563c7ba4a5f9893b"),
}


def verify(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}. Received {actual}")


def packages(media):
    if media.is_file():
        verify(media, ISO_HASH)
        tool = shutil.which("7zz") or shutil.which("7z")
        if not tool:
            raise SystemExit("Install 7zip in WSL to read the ISO.")
        subprocess.run([tool, "x", "-oiso", str(media.resolve())], check=True)
        media = Path("iso")
    # A copy of the extracted disc works too. Check each package either way.
    index = {}
    for path in media.rglob("*"):
        if path.is_file():
            index.setdefault(path.name.lower().split(";")[0], []).append(path)
    for line in (HERE / "slackware.sha256").read_text().splitlines():
        expected, name = line.split()
        matches = index.get(Path(name).name.lower(), [])
        match = next((p for p in matches if p.as_posix().lower().split(";")[0].endswith("/" + name.lower())), None)
        if match is None:
            raise FileNotFoundError(name)
        dst = Path("pk") / name
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(match, dst)
        verify(dst, expected)
    print("Verified 83 Slackware packages and the release notes.")


def python_sources(cache):
    for name, (url, digest) in SOURCES.items():
        archive = Path(name)
        if cache:
            shutil.copyfile(cache / name, archive)
        else:
            print("Fetching", url, flush=True)
            with urlopen(url, timeout=90) as response, archive.open("xb") as f:
                shutil.copyfileobj(response, f)
        verify(archive, digest)
    for name, target in [("aug01.tar.gz", "python"), ("aug30.tar.gz", "later")]:
        Path(target).mkdir()
        subprocess.run(["tar", "xzf", name, "--strip-components=1", "-C", target], check=True)
    base = Path("python")
    with tarfile.open("python1.0.1.tar.gz") as archive:
        version = archive.extractfile("python-1.0.1/Python/version.c").read()
        (base / "Python/version.c").write_bytes(version)
    for pattern in ("Objects/*.c", "Parser/*.c", "Parser/*.h", "Python/*.c"):
        for path in Path("later").glob(pattern):
            shutil.copyfile(path, base / path.relative_to("later"))
    # These two later declarations need the earlier tree's linkage convention.
    for header in ["object.h", "classobject.h"]:
        data = (Path("later/Include") / header).read_bytes()
        (base / "Include" / header).write_bytes(data.replace(b"extern DL_IMPORT ", b"extern "))
    shutil.copyfile(base / "Parser/tokenizer.h", base / "Include/tokenizer.h")
    (base / "Include/config.h").rename(base / "Include/config.h.orig")
    setup = (base / "Modules/Setup.in").read_bytes().splitlines(True)
    excluded = (b"audioop ", b"imageop ", b"rgbimg ", b"crypt ", b"socket ")
    (base / "Modules/Setup").write_bytes(b"".join(x for x in setup if not x.startswith(excluded)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    packages(args.media.resolve())
    python_sources(args.cache)
