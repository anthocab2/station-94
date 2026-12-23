"""Private QEMU display listener. Accept keyboard and mouse events only."""
import os, socket, struct, subprocess, sys, threading, time, zlib
from gi.repository import Gio, GLib

IF = 'org.qemu.Display1.'
ROOT = '/org/qemu/Display1/'
CON = ROOT + 'Console_0'
spec = {'Scanout':'u u u u ay','Update':'i i i i u u ay','Disable':'','MouseSet':'i i i','CursorDefine':'i i i i ay'}
xml = '<node><interface name="'+IF+'Listener">'
for k,v in spec.items():
    xml += '<method name="'+k+'">'+''.join('<arg type="'+t+'" direction="in"/>' for t in v.split())+'</method>'
xml += '<property name="Interfaces" type="as" access="read"/></interface></node>'
info = Gio.DBusNodeInfo.new_for_xml(xml)
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
loop = GLib.MainLoop()
def message(s):
    print(s,file=sys.stderr,flush=True)

lastsize = None
def receive(conn, sender, path, iface, method, params, call):
    global lastsize
    if method in ('Scanout','Update'):
        vals = [params.get_child_value(j).unpack() for j in range(params.n_children()-1)]
        x,y,w,h,pitch,fmt = [0,0]+vals if method=='Scanout' else vals
        raw = params.get_child_value(len(vals)).get_data_as_bytes().get_data()
        if method=='Scanout' and lastsize!=(w,h):
            lastsize=w,h
            message('VGA %dx%d, format %08x' % (w,h,fmt))
        if w>0 and h>0 and w<=2048 and h<=1536 and pitch>=w*4 and len(raw)>=pitch*(h-1)+w*4:
            if pitch!=w*4: raw=b''.join(raw[j*pitch:j*pitch+w*4] for j in range(h))
            raw=raw[:w*h*4]
            rgb=bytearray(w*h*3)
            rgb[0::3]=raw[2::4]; rgb[1::3]=raw[1::4]; rgb[2::3]=raw[::4]
            block = zlib.compress(rgb,1)
            try:
                sys.stdout.buffer.write(struct.pack('<B4HI',method=='Scanout',x,y,w,h,len(block))+block)
                sys.stdout.buffer.flush()
            except BrokenPipeError:
                pass
    call.return_value(None)

def connect():
    global peer
    local, remote=socket.socketpair()
    fds=Gio.UnixFDList.new()
    fds.append(remote.fileno())
    bus.call_with_unix_fd_list_sync('org.qemu',CON,IF+'Console','RegisterListener',GLib.Variant('(h)',(0,)),None,0,5000,fds,None)
    remote.close()
    s = Gio.UnixConnection(socket=Gio.Socket.new_from_fd(local.detach()))
    flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.DELAY_MESSAGE_PROCESSING
    peer = Gio.DBusConnection.new_sync(s, None, flags, None, None)
    peer.set_exit_on_close(False)
    peer.register_object(ROOT+'Listener',info.interfaces[0],receive,lambda *a: GLib.Variant('as',[]),None)
    peer.start_message_processing()
    message('Local display connected.')

def event(device,action,kind,*values):
    bus.call('org.qemu',CON,IF+device,action,GLib.Variant(kind,values),None,0,2000,None,None)
def lines():
    remain = b''
    while data := os.read(0, 8192):
        parts = (remain+data).split(b'\n')
        remain = parts.pop()
        yield from parts
def keys():
    for line in lines():
        try:
            mode,*v=line.split()
            v=[int(k) for k in v]
            if mode==b'M' and len(v)==2 and max(map(abs,v))<=2048:
                dx,dy=v
                while dx or dy:
                    a,b=[max(-320,min(320,d)) for d in (dx,dy)]
                    event('Mouse','RelMotion','(ii)',a,b)
                    dx-=a
                    dy-=b
                    if max(abs(a),abs(b))>=210: time.sleep(.012)
            elif mode in (b'K',b'B') and len(v)==2 and 0<=v[0]<(256 if mode==b'K' else 3):
                event('Keyboard' if mode==b'K' else 'Mouse','Press' if v[1] else 'Release','(u)',v[0])
        except (ValueError,GLib.Error): continue

def poll():
    if qemu.poll()!=None:
        loop.quit()
        return False
    return True

assert len(sys.argv)>2
qemu=subprocess.Popen(sys.argv[1:],stdin=subprocess.DEVNULL,stdout=sys.stderr)
for attempt in range(200):
    if qemu.poll()!=None: sys.exit(qemu.returncode or 1)
    try:
        present=bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','NameHasOwner',GLib.Variant('(s)',('org.qemu',)),None,0,1000,None)[0]
        if present:
            connect()
            break
    except GLib.Error as exc:
        if attempt%20==0: message(str(exc))
    time.sleep(.025)
else: raise RuntimeError('No display')
threading.Thread(target=keys,daemon=True).start()
GLib.timeout_add(100,poll)
loop.run()
sys.exit(qemu.wait())
