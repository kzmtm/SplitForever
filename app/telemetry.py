"""Windows read-only TM Forever telemetry. No game code or input modifications."""
import ctypes as c
import struct
from core import Frame,identity,controls
from ctypes import wintypes as w

K=c.WinDLL('kernel32',use_last_error=True)
U=c.WinDLL('user32',use_last_error=True)
P=c.c_void_p
def api(lib,name,ret,*args):
    fn=getattr(lib,name)
    fn.argtypes=args
    fn.restype=ret
    return fn

openproc=api(K,'OpenProcess',P,w.DWORD,w.BOOL,w.DWORD)
rpm=api(K,'ReadProcessMemory',w.BOOL,P,P,P,c.c_size_t,P)
close=api(K,'CloseHandle',w.BOOL,P)
wait=api(K,'WaitForSingleObject',w.DWORD,P,w.DWORD)
snapshot=api(K,'CreateToolhelp32Snapshot',P,w.DWORD,w.DWORD)
first=api(K,'Module32FirstW',w.BOOL,P,P)
foreground=api(U,'GetForegroundWindow',P)
windowpid=api(U,'GetWindowThreadProcessId',w.DWORD,P,P)
key=api(U,'GetAsyncKeyState',c.c_short,c.c_int)

class Module(c.Structure):
    _fields_=[('size',w.DWORD),('rest',w.DWORD*4),('base',P),('length',w.DWORD),
              ('handle',P),('name',w.WCHAR*256),('path',w.WCHAR*260)]

def focused():
    pid=w.DWORD()
    windowpid(foreground(),c.byref(pid))
    return pid.value

class Game:
    def __init__(self,pid):
        self.pid=pid
        snap=snapshot(0x18,pid)
        mod=Module()
        mod.size=c.sizeof(mod)
        try:
            if not first(snap,c.byref(mod)) or mod.name.lower()!='tmforever.exe':
                raise OSError('Cannot find TMForever.exe for this PID. Try 64-bit Python.')
            self.base=mod.base
        finally:
            close(snap)
        self.h=openproc(0x101010,0,pid) or openproc(0x100010,0,pid)
        if not self.h:
            raise OSError('TMForever is not readable. Run both programs as the same user.')
    def exit_code(self):
        code=w.DWORD()
        fn=api(K,'GetExitCodeProcess',w.BOOL,P,P)
        return f'0x{code.value:08X}' if fn(self.h,c.byref(code)) else None
    def alive(self):
        return wait(self.h,0)==258
    def read(self,p,n):
        if not p or not 65536<=p<0xffff0000 or not 0<n<=131072:
            raise ValueError
        b=c.create_string_buffer(n)
        if not rpm(self.h,p,b,n,None):
            raise ValueError
        return b.raw
    def u(self,p):
        return int.from_bytes(self.read(p,4),'little')
    def i(self,p):
        return int.from_bytes(self.read(p,4),'little',signed=True)
    def title(self,ch):
        n,p=struct.unpack('<II',self.read(ch+0x108,8))
        if not 1<=n<=256:
            raise ValueError
        return self.read(p,n*2).decode('utf-16le').rstrip('\0')
    def detect(self,ch,name):
        self.uid_conflict=False
        # Optional live challenge header. Only examine string fields of this challenge.
        try:
            buf=self.read(ch,0x500)
        except ValueError:
            return None
        candidates=set()
        for off in range(0,len(buf)-7,4):
            n,p=struct.unpack_from('<II',buf,off)
            if not 64<=n<=65535 or p<65536:
                continue
            try:
                head=self.read(p,64)
                wide=head[1::2]==bytes(32)
                if b'<header' not in head.replace(b'\0',b''):
                    continue
                data=self.read(p,n*(2 if wide else 1))
                if wide:
                    data=data.decode('utf-16le').encode()
                uid=identity(data,name)
                if uid:
                    candidates.add(uid)
            except ValueError:
                pass
        self.uid_conflict=len(candidates)>1
        return candidates.pop() if len(candidates)==1 else None
    def frame(self):
        self.stage='player'
        for delta in (0,0x1660):
            try:
                b=self.base+delta
                slot=self.u(b+0x9560cc)
                player=self.u(self.u(slot)+0x1c)
                state=self.u(player+0x124)
                if state not in (512,1024,32768):
                    continue
                self.stage='race'
                app=self.u(b+0x968c44)
                race=self.u(app+0x454)
                try:
                    tm=self.u(b+0x972eb8)
                except ValueError:
                    tm=app
                # Some game builds use the main game app as the challenge owner.
                self.stage='challenge'
                for owner in dict.fromkeys([tm,app]):
                    try:
                        ch=self.u(owner+0x198)
                        name=self.title(ch)
                        if name and all(ord(x)>=32 for x in name):
                            break
                    except ValueError:
                        pass
                else:
                    continue
                self.stage='clock'
                ms=self.i(player+0x2b0)
                count=self.i(race+0x340)
                if count<0 or count>10000000 or ms>86400000:
                    continue
                finish=state==1024 or self.u(player+0x33c)==1
                drive=not finish
                if state==32768:
                    playing=self.u(b+0x967524)==200
                    drive=drive and playing
                    finish=finish and playing
                keys=None
                if drive:
                    try:
                        addr=self.u(player+0x38c)+8
                        keys=controls(*(self.u(addr+12*i) for i in range(5)))
                    except ValueError:
                        pass
                left=0
                gear,rev=-1,0
                try:
                    if state==32768:
                        left=self.i(self.u(race+0x518)+0xc8)
                        if not 0<left<=86400000:
                            left=0
                    car=self.u(slot+4)
                    gear=self.i(car+0x5c8)
                    rev=int(struct.unpack('<f',self.read(car+0x5b8,4))[0])
                except (ValueError,OverflowError):
                    pass
                if ch!=self.u(owner+0x198) or race!=self.u(app+0x454) or self.u(player+0x124)!=state:
                    return None
                self.stage='alternate' if delta else 'primary'
                return Frame((ch,race),name,ms,count,left,drive,gear,rev,finish,state==32768,keys)
            except ValueError:
                continue
        return None
