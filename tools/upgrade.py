"""Install the Workshop on a *new copy* of an offline Station 94 base disk."""
import argparse
import datetime as dt
from pathlib import Path
import hashlib
import os, re, shutil, struct, subprocess, tempfile

PROJECT = Path(__file__).resolve().parents[1]
START, LENGTH = 2016*512, 478224*1024
EXAMPLES = ('hello', 'journal', 'machine', 'cube', 'orbit')

def stock_cube(name, existing):
    digest = 'f8bc1299ed2573af2e6fd25553dd284e38aedba44c3d7da10bd38006e1d55fb1'
    return name == 'examples/cube.py' and hashlib.sha256(existing).hexdigest() == digest


def check_image(path):
    if not path.is_file() or path.stat().st_size != 500*1024**2:
        raise ValueError('Expected a Station 94 raw disk of 500 MiB')
    with path.open('rb') as f:
        mbr=f.read(512)
    if (mbr[510:]!=b'\x55\xaa' or mbr[450]!=0x83 or
        struct.unpack_from('<II',mbr,454)!=(START//512,LENGTH//512)):
        raise ValueError('Unsupported partition layout')

def debug(fs, cmd):
    result=subprocess.run(['debugfs','-R',cmd,str(fs)],stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,check=True)
    return result.stdout

def build(src, dst, clock, bootstrap=False):
    check_image(src)
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(dst)
    when=dt.datetime.fromisoformat(clock).strftime('%Y%m%d%H%M%S')
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        tmp=Path(tmp).resolve()
        fs=tmp/'part'
        subprocess.run(['dd','if='+str(src.resolve()),'of='+str(fs),'bs=1024','skip=1008',
                        'count=478224','conv=sparse','status=none'],check=True)
        def verify():
            subprocess.run(['e2fsck','-fn',str(fs)],check=True)
        verify()
        if bootstrap:
            if not debug(fs,'stat /var/adm/built').startswith(b'Inode:'):
                print(debug(fs,'cat /var/adm/build-python')[-1000:].decode('ascii','replace'))
                print(debug(fs,'cat /var/adm/lilo')[-800:].decode('ascii','replace'))
                raise RuntimeError('The Python or LILO bootstrap failed. Keep the build directory for diagnosis.')
            with src.open('rb') as disk:
                if b'LILO' not in disk.read(512):
                    raise RuntimeError('No LILO signature in the boot sector')
        accounts=debug(fs,'cat /etc/passwd').decode('latin1').splitlines()
        account,= [row.split(':') for row in accounts if row.split(':')[2:3]==['1000']]
        user,home=account[0],account[5]
        if not re.fullmatch('[a-z][a-z0-9_]*',user) or home!='/home/'+user:
            raise ValueError('Unsupported guest home')
        for path in ('/usr/local/bin/tkpython','/usr/local/bin/python',home+'/Taller','/etc/rc.d/sesion'):
            if not debug(fs,'stat '+path).startswith(b'Inode:'):
                raise ValueError('Missing Station 94 prerequisite '+path)
        files={}
        for name,target in [('start','inicio'),('tools','taller'),('menu','programas'),
                            ('run','probar'),('workshop.tcl','azul.tcl'),
                            ('desktop','escritorio'),('guide.txt','guide.txt')]:
            files['/usr/local/bin/'+target]='guest/'+name
        files.update({'/etc/rc.d/sesion':'guest/session',home+'/.fvwmrc':'guest/fvwmrc',
                      '/etc/rc.d/e94':'guest/init','/etc/rc.d/rc.0':'guest/shutdown',
                      home+'/.bashrc':'guest/bashrc'})
        for stem in EXAMPLES:
            path=home+'/Taller/'+stem+'.py'
            files[path]='examples/'+stem+'.py'
        cmds=['set_current_time '+when]
        expected={}
        for i,(path,name) in enumerate(files.items()):
            source=(PROJECT/name).read_text(encoding='utf-8-sig')
            data=source.replace('@USER@',user).replace('@HOME@',home).encode('ascii')
            exists=debug(fs,'stat '+path).startswith(b'Inode:')
            if exists and name.startswith('examples/'):
                existing = debug(fs, 'cat ' + path)
                # Only migrate the exact, previous factory cube. Never replace user edits.
                if existing == data:
                    continue
                if not stock_cube(name, existing):
                    print('Keeping existing program:', path)
                    continue
            if exists:
                cmds.append('rm '+path)
            (tmp/str(i)).write_bytes(data)
            cmds.append('write '+str(i)+' '+path)
            mode='0100755' if data.startswith(b'#!') else '0100644'
            cmds.append('sif '+path+' mode '+mode)
            if path.startswith(home+'/'):
                cmds.extend(['sif '+path+' uid 1000','sif '+path+' gid '+str(int(account[3]))])
            for key in ['mtime','atime','ctime']:
                cmds.append('sif '+path+' '+key+' '+when)
            expected[path]=data
        (tmp/'commands').write_text('\n'.join(cmds)+'\n')
        subprocess.run(['debugfs','-w','-f','commands','part'],cwd=tmp,
                       stdout=subprocess.DEVNULL,check=True)
        for path,data in expected.items():
            if debug(fs,'cat '+path)!=data: raise ValueError('Readback failed for '+path)
        verify()
        raw=tmp/'staged.raw'
        subprocess.run(['cp','--sparse=always',src,raw],check=True)
        with raw.open('r+b') as output, fs.open('rb') as part:
            output.seek(START)
            shutil.copyfileobj(part,output,1024*1024)
            output.flush()
            os.fsync(output.fileno())
        subprocess.run(['fallocate','-d',raw],check=False)
        check_image(raw)
        raw.chmod(0o600)
        os.link(raw,dst)
        print('Verified new disk:',dst)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--clock',required=True,help='ISO time from the matching virtual clock')
    parser.add_argument('--bootstrap',action='store_true',help='Require successful Python and LILO installation')
    args=parser.parse_args()
    build(args.source,args.destination,args.clock,args.bootstrap)
