"""Stage checked packages under fakeroot. Never run a package's shell installer."""
import os
import re
import subprocess
import tarfile
from pathlib import Path

files = sorted(Path("pk/slakware").glob("*/*.tgz"))
if len(files) != 83:
    raise ValueError("Expected exactly 83 verified Slackware packages")


def relative(name):
    if name.startswith("/") or ".." in name.split("/"):
        raise ValueError(f"Unexpected archive path {name}")
    return Path(name)


tree = Path("tree")
tree.mkdir()
links = {}
logs = {}
for package in files:
    with tarfile.open(package) as archive:
        for item in archive:
            relative(item.name)
            if item.issym():
                raise ValueError("This package set should have no inline symlinks")
            if item.islnk():
                relative(item.linkname)
        logs[package.stem] = "\n".join([str(package), *archive.getnames()]) + "\n"
        # Tar restores the device nodes and numeric owners in fakeroot.
        subprocess.run(["tar", "--numeric-owner", "--same-owner", "-xzpf",
                        str(package), "-C", "tree", "--exclude=install"], check=True)
        if "install/doinst.sh" in archive.getnames():
            script = archive.extractfile("install/doinst.sh").read().decode("latin1")
            script = script.replace("$LIBVER", "4.5.26")
            pattern = r"\( cd (\S+) ; ln -sf\s+(\S+) (\S+) \)"
            for directory, target, name in re.findall(pattern, script):
                if "/" in name or name in (".", ".."):
                    raise ValueError(name)
                links[relative(directory) / name] = target

os.chdir(tree)
for name, data in logs.items():
    path = Path("var/adm/packages") / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data)

# Create the deepest paths before adding any directory aliases.
for path, target in sorted(links.items(), key=lambda pair: -len(pair[0].parts)):
    if "*" in target:
        matches = list(path.parent.glob(target))
        if not matches:
            continue
        target = matches[0].name
    if path.exists() or path.is_symlink():
        continue
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(target)
