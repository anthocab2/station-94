import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import time, ctypes, queue, struct, threading, zlib
import tkinter as tk
from tkinter import messagebox

HOME = Path(__file__).resolve().parent
START = dt.datetime(1994, 9, 28, 9, 0)
CAPACITY = 500 * 1024 * 1024
DISK = 'estacion94.raw'
CLOCK = 'reloj.txt'


def read_clock(folder):
    path = folder / CLOCK
    if not path.exists():
        return START
    value = dt.datetime.fromisoformat(path.read_text(encoding='ascii').strip())
    if value.tzinfo is not None or value < START:
        raise ValueError('Check the virtual clock file.')
    return value


def store_clock(folder, instant, elapsed):
    aux = folder / 'reloj.nuevo'
    moment = instant + dt.timedelta(seconds=max(1, int(elapsed) + 4))
    aux.write_text(moment.isoformat(timespec='seconds'), encoding='ascii')
    aux.replace(folder / CLOCK)


def command(folder, instant):
    cfg = folder / 'equipo.json'
    if not cfg.is_file():
        raise ValueError('Missing equipment configuration (equipo.json).')
    data = json.loads(cfg.read_text(encoding='utf-8-sig'))
    if data != {'distribucion': 'Ubuntu-24.04', 'arranque': 'station94', 'pantalla': 'local'}:
        raise ValueError('Unexpected configuration in equipo.json.')
    exe = Path(os.environ['SystemRoot']) / 'System32' / 'wsl.exe'
    if not exe.is_file():
        raise ValueError('WSL was not found.')
    return [str(exe), '-d', data['distribucion'], '--exec', '/bin/bash','-c',
            'exec "$HOME/.local/share/estacion94vm/encender" "$1"', 'station94',
            instant.isoformat(timespec='seconds')]


def lock_session(folder):
    handle = (folder / 'sesion.lock').open('a+b')
    try:
        if os.name == 'nt':
            import msvcrt
            if handle.tell() == 0:
                handle.write(b'0')
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        handle.close()
        raise
    return handle


# QEMU owns all guest pixels. Only mouse and keyboard events travel back.
def receive(stream, queue):
    try:
        while header := stream.read(13):
            new, x, y, w, h, size = struct.unpack('<B4HI', header)
            if not (0 < w <= 2048 and 0 < h <= 1536 and size <= 10000000):
                raise ValueError('Unexpected VGA frame')
            rgb = zlib.decompress(stream.read(size))
            if len(rgb) == w*h*3 and x+w <= 800 and y+h <= 600:
                queue.put((new,x,y,w,h,b'P6\n%d %d\n255\n' % (w,h) + rgb))
    except (OSError, zlib.error, struct.error, ValueError):
        queue.put(None)

def transmit(pipe, pending):
    try:
        while (msg := pending.get()) is not None:
            pipe.write(msg.encode('ascii'))
            pipe.flush()
    except OSError:
        pass

PLAIN = {c:(j+i,shift) for j,normal,upper in (
    (2,'1234567890-=','!@#$%^&*()_+'), (16,'qwertyuiop[]','QWERTYUIOP{}'),
    (30,"asdfghjkl;'\x60",'ASDFGHJKL:"~'), (43,'\\zxcvbnm,./','|ZXCVBNM<>?'),
    (57,' ','')
    ) for shift, chars in enumerate((normal,upper)) for i,c in enumerate(chars)}

def encode_paste(text):
    text=text.replace('\r\n','\n').replace('\r','\n').expandtabs(4)
    if not 1 <= len(text) <= 8192:
        raise ValueError('Enter between 1 and 8,192 characters.')
    if any(ch!='\n' and not 32<=ord(ch)<=126 for ch in text):
        raise ValueError('Use plain ASCII. Replace curly quotes, accents and control characters.')
    # Detect dropped keyboard events, including Shift and punctuation.
    total=0
    for ch in text:
        total=(total*31 + ord(ch)) % 65521
    return '%04x%04x%s'%(len(text),total,text.encode('ascii').hex())


class Monitor:
    def __init__(self, equipo):
        self.pc = equipo
        self.box = tk.Frame(equipo.window, bg='#161f32')
        self.photo = tk.PhotoImage(width=800,height=600)
        self.view = tk.Canvas(self.box, width=800, height=600, bg='black',
                              bd=0, highlightthickness=0, cursor='none',takefocus=1)
        self.view.create_image(0,0,image=self.photo,anchor='nw')
        self.view.pack(padx=5,pady=(5,0))
        bar = tk.Frame(self.box, bg='#161f32')
        bar.pack(fill='x')
        self.lamps = []
        for color in ('#5ffbea','#ffda64','#fb846c'):
            lamp = tk.Frame(bar,bg=color,width=7,height=13)
            lamp.pack(side='left',padx=(4,0))
            self.lamps.append(lamp)
        self.info=tk.Label(bar, anchor='w', fg='#dceaff', bg='#161f32',
                           font=('Consolas',-16,'bold'),padx=9,pady=5)
        self.info.pack(side='left')
        tk.Label(bar,text='486  •  16 MB',fg='#81ebdc',bg='#161f32',
                 font=('Consolas',-15,'bold'),padx=12).pack(side='right')
        self.busy=False
        self.popup=None
        self.paste_btn=tk.Button(bar,text='Paste code...',command=self.paste_dialog,
            bg='#aedcff',fg='#001451',bd=2,font=('Consolas',-15,'bold'),padx=7,takefocus=0)
        self.paste_btn.pack(side='right',padx=8,pady=3)
        self.view.bind('<Motion>',self.motion)
        self.view.bind('<Enter>',self.enter)
        self.view.bind('<Leave>',self.leave)
        self.view.bind('<ButtonPress>',lambda e:self.button(e,1))
        self.view.bind('<ButtonRelease>',lambda e:self.button(e,0))
        self.view.bind('<FocusOut>',self.release)
        self.view.bind('<KeyPress>',self.down)
        self.view.bind('<KeyRelease>',self.up)
        self.active = False
        self.pos = None
        self.held = {}
        self.shift=False
        self.buttons = set()
        self.ready = False

    def start(self, proc):
        self.active = True
        self.ready = self.graph = False
        self.pos = self.size = None
        self.photo.blank()
        self.info.config(text='Booting from the virtual hard disk...')
        self.inbox = queue.Queue(maxsize=60)
        self.outbox = queue.SimpleQueue()
        threading.Thread(target=receive,args=(proc.stdout,self.inbox),daemon=True).start()
        threading.Thread(target=transmit,args=(proc.stdin,self.outbox),daemon=True).start()
        self.paint()

    def paint(self):
        if not self.active: return
        until = time.monotonic()+.016
        while time.monotonic()<until:
            try: packet=self.inbox.get_nowait()
            except queue.Empty: break
            if packet is None:
                self.info.config(text='Display interrupted. Check ultimo-arranque.log.')
                continue
            new,x,y,w,h,raw=packet
            if not self.ready:
                self.ready=True
                self.pc.case.pack_forget()
                self.pc.note.pack_forget()
                self.box.pack()
                self.pc.place(810,648)
                self.view.focus_set()
            if x==0 and y==0 and w==720 and h<=400 and self.graph and not any(raw[16:4096]):
                self.photo.blank()
                self.graph=False
                self.info.config(text='Waiting for Linux to shut down...')
            if x==0 and y==0 and (w,h) in ((640,480),(640,400),(720,400),(800,600)) and self.size!=(w,h):
                self.photo.blank()
                self.size=w,h
                self.pos=None
                if w==800:
                    self.graph=True
                    self.help()
                    self.view.after(2550,self.align)
                elif self.graph:
                    self.info.config(text='Waiting for Linux to shut down...')
            self.photo.tk.call(str(self.photo),'put',raw,'-format','ppm','-to',x,y)
        self.box.after(10,self.paint)

    def paste_dialog(self):
        if self.busy or not self.active or not self.graph: return
        if self.popup and self.popup.winfo_exists():
            self.popup.lift()
            return
        win = self.popup = tk.Toplevel(self.pc.window)
        win.title("Station 94   /   Paste code")
        win.transient(self.pc.window)
        win.configure(bg='#e2e4dc', padx=14, pady=12)
        win.geometry('+%d+%d'%(self.view.winfo_rootx()+70,self.view.winfo_rooty()+80))
        tk.Label(win,text='Paste trusted Python 1.x code here with Ctrl+V.',
                 bg='#e2e4dc',fg='#001451',font=('Consolas',-18,'bold')).pack(anchor='w')
        tk.Label(win,text='Replaces selected text or inserts at the cursor. Review before running.',
                 bg='#e2e4dc',fg='#202941',font=('Segoe UI',-14)).pack(anchor='w',pady=(2,9))
        area=tk.Text(win,width=66,height=14,wrap='none',font=('Consolas',-16),padx=10,pady=8,
                     bg='#001678',fg='white',insertbackground='#ffff72',undo=True)
        area.pack(fill='both',expand=True)
        status=tk.Label(win,text='Up to 8,192 ASCII characters. Tabs become spaces.',bg='#e2e4dc',
                        fg='#072450',font=('Segoe UI',-14))
        status.pack(anchor='w',pady=4)
        def dismiss():
            win.destroy()
            self.popup=None
            self.view.focus_set()
        def submit():
            try:
                message = encode_paste(area.get('1.0','end-1c'))
            except ValueError as exc:
                status.config(text=str(exc),fg='#962005')
                return
            dismiss()
            self.begin_paste(message)
        tk.Button(win,command=submit,text='Send to editor',bg='#acf3cf',bd=3,
                  font=('Segoe UI',-15,'bold'),padx=10).pack(side='right')
        tk.Button(win,text='Cancel',command=dismiss,bd=2,font=('Segoe UI',-15)).pack(side='left')
        win.protocol('WM_DELETE_WINDOW',dismiss)
        win.bind('<Escape>',lambda e:dismiss())
        win.grab_set()
        area.focus_set()

    def tap(self,code):
        self.send('K %d 1\nK %d 0'%(code,code))

    def receiving(self):
        # The colored strip is only present in the Workshop's F9 dialog.
        for x in (230,405,575):
            r,g,b=self.photo.get(x,356)
            if r<230 or g>25 or b<230: return False
        return True

    def begin_paste(self,msg):
        if self.busy or not self.graph or not self.active: return
        self.release(None)
        self.view.focus_set()
        self.busy=True
        self.cancel=threading.Event()
        self.paste_btn.config(state='disabled')
        self.info.config(text='Waiting for the blue editor...')
        self.tap(67)
        self.box.after(350,lambda:self.wait_paste(msg,20))

    def wait_paste(self,msg,retries):
        if not self.busy or not self.active: return
        if self.cancel.is_set():
            self.finish_paste(True)
        elif not self.receiving():
            if retries:
                self.box.after(80,lambda:self.wait_paste(msg,retries-1))
            else:
                self.finish_paste(True,'Click inside the blue editor and try again.')
        else:
            self.done=threading.Event()
            self.sent=0
            threading.Thread(target=self.push_keys,args=(msg,self.outbox,self.cancel,self.done),
                             daemon=True).start()
            self.track(len(msg))

    def push_keys(self,msg,outbox,cancel,done):
        # Hex only. A paste cannot send Enter or a shell command.
        try:
            for pos,ch in enumerate(msg):
                if cancel.is_set(): break
                scancode=PLAIN[ch][0]
                outbox.put('K %d 1\nK %d 0\n'%(scancode,scancode))
                self.sent=pos+1
                time.sleep(.0025)
        finally:
            done.set()

    def track(self,size):
        if not self.active or not self.busy: return
        if self.done.is_set():
            self.finish_paste(self.cancel.is_set())
            return
        if not self.receiving(): self.cancel.set()
        self.info.config(text='Sending code   %d%%     Esc cancels'%(100*self.sent//size))
        self.box.after(100,lambda:self.track(size))

    def finish_paste(self,aborted,hint=None):
        if not self.active or not self.busy: return
        if aborted:
            if self.receiving(): self.tap(1)
        else:
            self.tap(68)
        self.busy=False
        self.paste_btn.config(state='normal')
        self.info.config(text=hint or ('Paste cancelled.' if aborted else 'Check the editor status. F2 saves.'))
        self.box.after(3300,self.help)

    def help(self):
        if self.busy or not self.graph: return
        self.info.config(text='F1 Help    F2 Save    F5 Run    F12 Align mouse')

    def retire(self):
        if self.busy: self.cancel.set()
        if self.popup and self.popup.winfo_exists(): self.popup.destroy()
        self.popup=None
        self.busy=False
        self.paste_btn.config(state='normal')
        self.active=False
        self.outbox.put(None)
        self.held.clear()
        self.shift=False
        self.buttons.clear()
        self.box.pack_forget()
        self.pc.case.pack(padx=14,pady=14)
        self.pc.note.pack(pady=(0,12))
        self.pc.place(590,355)
        self.pc.power.focus_set()

    def send(self,msg):
        if self.active: self.outbox.put(msg+'\n')

    def enter(self,event):
        self.pos=None
        self.motion(event)

    def align(self):
        if self.active and self.graph and not self.buttons:
            self.pos=None
            x,y=self.view.winfo_pointerxy()
            x-=self.view.winfo_rootx()
            y-=self.view.winfo_rooty()
            if 0<=x<800 and 0<=y<600:
                self.move(x,y)
            else:
                self.send('M 818 618')

    def motion(self,event):
        self.move(event.x,event.y)

    def move(self,xx,yy):
        if not self.active or not self.graph or self.busy: return
        x=max(0,min(799,xx))
        y=max(0,min(599,yy))
        if self.pos is None:
            self.send('M -818 -618')
            self.pos=(0,0)
        if (x,y)!=self.pos:
            self.send('M %d %d'%(x-self.pos[0],y-self.pos[1]))
        self.pos=x,y

    def leave(self,event):
        if not self.buttons:
            if self.pos is not None:
                self.send('M %d %d'%(799-self.pos[0],599-self.pos[1]))
            self.pos=None

    def button(self,event,on):
        if self.busy or event.num not in (1,2,3):return
        n=event.num-1
        if on:
            self.view.focus_set()
            self.motion(event)
            self.buttons.add(n)
        else:
            self.buttons.discard(n)
        self.send('B %d %d'%(n,on))
        if not on and not (0<=event.x<800 and 0<=event.y<600):
            self.leave(event)

    def down(self,e):
        vk=e.keycode
        if self.busy:
            if vk==27: self.cancel.set()
            return 'break'
        if vk==86 and (e.state & 5)==5:
            self.release(None)
            self.paste_dialog()
            return 'break'
        if vk==123:
            self.align()
            return 'break'
        if vk in (16,160,161,20,91,92): return 'break'
        if vk in self.held: return 'break'
        if e.char in PLAIN and not (e.state & 4 and not e.state & 0x20000):
            code,shift=PLAIN[e.char]
        else:
            raw=ctypes.windll.user32.MapVirtualKeyW(vk,4)
            if not raw: return 'break'
            code=(128 if raw>>8==224 else 0) | (raw&127)
            shift=e.state&1
        if self.shift!=bool(shift):
            self.shift=bool(shift)
            self.send('K 42 %d'%self.shift)
        self.send('K %d 1'%code)
        self.held[vk]=(code,shift)
        return 'break'

    def keyup(self,vk):
        if vk in self.held:
            code,shift=self.held.pop(vk)
            self.send('K %d 0'%code)
            if self.shift and not any(s for c,s in self.held.values()):
                self.send('K 42 0')
                self.shift=False

    def up(self,e):
        self.keyup(e.keycode)
        return 'break'

    def release(self,e):
        for vk in list(self.held): self.keyup(vk)
        for n in self.buttons: self.send('B %d 0'%n)
        self.buttons.clear()
        self.pos=None

class Equipo:
    def __init__(self, window, folder):
        self.window = window
        self.folder = folder
        self.proc = None
        window.title('Station 94')
        self.place(590,355)
        if (folder / 'estacion.ico').is_file():
            window.iconbitmap(str(folder / 'estacion.ico'))
        window.resizable(False, False)
        window.configure(bg='#343d46')
        window.protocol('WM_DELETE_WINDOW', self.close)
        case = tk.Frame(window, bg='#cbc5b5', relief='raised', bd=6, padx=20, pady=16)
        self.case=case
        case.pack(padx=14, pady=14)
        panel = tk.Canvas(case, bg='#001451', width=486, height=186, highlightthickness=0,
                          bd=6, relief='sunken')
        panel.pack()
        self.panel = panel
        for y in range(7, 192, 4):
            panel.create_line(6, y, 492, y, fill='#071c60')
        self.stripes=[]
        for x, c in [(32,'#41c5a7'),(52,'#ffc454'),(72,'#f2745c')]:
            self.stripes.append(panel.create_polygon(x,34,x+15,34,x+9,53,x-6,53,fill=c))
        panel.create_text(28, 84, anchor='w', text='STATION 94', fill='#efffff',
                          font=('Consolas', 25, 'bold'))
        panel.create_text(28, 121, anchor='w', text='486    /    16 MB    /    Linux 1.0.9',
                          font=('Consolas', 12), fill='#8ef7fc')
        self.status = panel.create_text(28, 159, anchor='w', text='Ready to power on',
                                        font=('Consolas', 11), fill='#f7ce79')
        row = tk.Frame(case, bg='#cbc5b5')
        row.pack(fill='x', pady=(16, 0))
        tk.Label(row,text='S–94',padx=10,pady=3,relief='sunken',fg='#f5edd5',
                 bg='#343d46',font=('Consolas',14,'bold')).pack(side='left')
        self.power = tk.Button(row, text='Power on', width=13, height=1, command=self.start,
                               bg='#e6e2d4', fg='#1a262e', bd=4, font=('Arial', 12, 'bold'))
        self.power.pack(side='right')
        self.led = tk.Label(row, bg='#51584f',width=2,relief='sunken',bd=2,font=('Arial',6))
        self.led.pack(side='right',padx=14)
        self.note = tk.Label(window, text='September 1994    /    Python workshop    /    Offline',
                             fg='#f4efdf',bg='#343d46',font=('Arial',10))
        self.note.pack(pady=(0,12))
        self.screen=Monitor(self)
        window.bind('<Return>', lambda _: self.start())
        self.animate(0)

    def place(self,w,h):
        x=max(0,(self.window.winfo_screenwidth()-w)//2)
        y=max(0,(self.window.winfo_screenheight()-h-60)//2)
        self.window.geometry('+%d+%d'%(x,y))

    def animate(self,tick):
        palette=('#51f3cd','#ffe069','#fc836a')
        if not self.screen.ready or self.proc is None:
            for j,tag in enumerate(self.stripes):
                self.panel.itemconfigure(tag,fill='white' if tick%14==j else palette[j])
            if self.proc is not None:
                self.say('Starting' + '.'*(tick%4))
        else:
            for j,lamp in enumerate(self.screen.lamps):
                lamp.config(bg='#ffffff' if tick%18==j else palette[j])
        self.window.after(155,self.animate,tick+1)

    def say(self, message):
        self.panel.itemconfigure(self.status, text=message)

    def start(self):
        if self.proc is not None:
            return
        try:
            self.origin = read_clock(self.folder)
            args = command(self.folder, self.origin)
            self.since = time.monotonic()
            with (self.folder / 'ultimo-arranque.log').open('wb') as log:
                self.proc = subprocess.Popen(args, cwd=self.folder, stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=log, shell=False,
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            self.say('Could not start the PC')
            messagebox.showerror('Station 94', str(exc), parent=self.window)
            return
        self.power.config(text='Running', state='disabled')
        self.led.config(bg='#4af293')
        self.say('Starting…')
        self.screen.start(self.proc)
        self.window.after(650, self.watch)

    def watch(self):
        exitcode = self.proc.poll()
        if exitcode is None:
            self.window.after(650, self.watch)
            return
        self.screen.retire()
        self.proc = None
        self.power.config(text='Power on', state='normal')
        self.led.config(bg='#51584f')
        elapsed = time.monotonic() - self.since
        self.window.deiconify()
        self.window.lift()
        self.say('Ready to power on')
        if exitcode != 0 or elapsed < 4:
            self.say('Boot failed')
            messagebox.showwarning('Station 94', 'Check ultimo-arranque.log before continuing.',
                                   parent=self.window)
        try:
            store_clock(self.folder, self.origin, elapsed)
        except (OSError, ValueError, OverflowError) as exc:
            messagebox.showwarning('Virtual clock',str(exc),parent=self.window)

    def close(self):
        if self.proc is not None:
            self.say('Power off inside Linux first')
            self.screen.info.config(text='Save with F2 and choose Power off inside Linux.')
            self.window.after(5500,self.screen.help)
            return
        self.window.destroy()


def main():
    ctypes.windll.user32.SetProcessDPIAware()
    window = tk.Tk()
    window.withdraw()
    try:
        lock = lock_session(HOME)
    except OSError:
        messagebox.showerror('Station 94', 'Already open, or the app folder is not writable.',
                             parent=window)
        window.destroy()
        return
    try:
        Equipo(window, HOME)
        window.deiconify()
        window.mainloop()
    finally:
        lock.close()


if __name__ == '__main__':
    main()
