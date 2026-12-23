#!/bin/bash
# Run as a regular user under fakeroot, once in a fresh WSL working directory.
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
test -n "$FAKEROOTKEY"
umask 022
python3 -I "$root/tools/stage.py"
(
cd tree
cp -p etc/inittab etc/inittab.orig
cp -p etc/rc.d/rc.0 etc/rc.d/rc.0.orig
cp etc/ngroup etc/group
sed 's/^root::/root:*:/' etc/npasswd > etc/passwd
echo 'student::1000:100:Student:/home/student:/bin/bash' >> etc/passwd
ln -s /usr/lib/zoneinfo/UTC var/lib/zoneinfo/localtime
ln -s /usr/lib/zoneinfo/UTC etc/localtime
ln -sf ps2aux dev/mouse
mkdir -p home/student/Taller usr/local/lib/python usr/local/bin proc
cp ../pk/slakinst/README.v2 usr/doc/Slackware-2.0.0
cp -r ../python usr/src/python-1.0.3
cp usr/src/python-1.0.3/Lib/{,tkinter/}*.py usr/local/lib/python/
chmod 644 usr/local/lib/python/*.py
install -m 755 "$root/guest/build-python" usr/src/python-1.0.3/build-python
chown -R 1000:100 usr/src/python-1.0.3 home/student
cat > etc/lilo.conf <<'EOF'
boot = /dev/hda
install = /boot/boot.b
map = /boot/map
delay = 12
image = /vmlinuz
 label = Linux
 root = /dev/hda1
 read-only
EOF
cat > etc/fstab <<'EOF'
/dev/hda1 / ext2 defaults 1 1
/dev/hda2 none swap defaults 0 0
none /proc proc defaults 0 0
EOF
cat > etc/inittab <<'EOF'
id:5:initdefault:
si:S:sysinit:/etc/rc.d/e94
ca::ctrlaltdel:/sbin/shutdown -r now
c1:5:once:/etc/rc.d/sesion
c2:5:respawn:/sbin/agetty 38400 tty2
EOF
install -m 755 "$root/guest/init" etc/rc.d/e94
install -m 755 "$root/guest/shutdown" etc/rc.d/rc.0
install -m 755 "$root/guest/bootstrap" etc/rc.d/sesion
install -m 644 "$root/guest/Xconfig" var/X11/lib/X11/Xconfig
chmod 700 root
chmod 1777 tmp tmp/.X11-unix
)
export E2FSPROGS_FAKE_TIME=780735000
find tree -newermt '1994-09-27 UTC' -exec touch -h -d '1994-09-27 UTC' {} +
truncate -s 489701376 root.ext2
mke2fs -F -q -t ext2 -b 1024 -I 128 -N 32768 -m 3 -O none -r 0 -d tree root.ext2 478224
as --32 "$root/tools/mbr.s" -o mbr.o
ld -m elf_i386 -Ttext 0x7c00 --oformat binary mbr.o -o mbr
python3 -I "$root/tools/disk.py" bootstrap.raw
