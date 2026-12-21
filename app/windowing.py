"""Windows game client area and optional child-window attachment."""
from telemetry import U,api,P,c,w,windowpid,foreground,focused,key
import time
from jukebox import valid_chat
getrect=api(U,'GetClientRect',w.BOOL,P,P)
toscreen=api(U,'ClientToScreen',w.BOOL,P,P)
parent=api(U,'SetParent',P,P,P)
style=api(U,'GetWindowLongW',w.LONG,P,c.c_int)
modify=api(U,'SetWindowLongW',w.LONG,P,c.c_int,w.LONG)
move=api(U,'SetWindowPos',w.BOOL,P,P,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT)
ancestor=api(U,'GetAncestor',P,P,w.UINT)
setfront=api(U,'SetForegroundWindow',w.BOOL,P)

def screen(hwnd):
    r=w.RECT()
    p=w.POINT()
    if not hwnd or not getrect(hwnd,c.byref(r)) or not toscreen(hwnd,c.byref(p)):
        return None
    return p.x,p.y,r.right,r.bottom

def game_window(pid):
    hwnd=foreground()
    if focused()==pid:
        box=screen(hwnd)
        if box and box[2]>=480 and box[3]>=320:
            return hwnd

def attach(widget,game):
    if not game:
        return False
    widget.update_idletasks()
    handle=ancestor(widget.winfo_id(),2)
    if not handle or handle==game:
        return False
    previous=style(handle,-16)
    modify(handle,-16,(previous&0x7fffffff)|0x40000000)
    c.set_last_error(0)
    old=parent(handle,game)
    if not old and c.get_last_error():
        modify(handle,-16,previous)
        return False
    widget.original_frame_style=previous
    widget.embedded_hwnd=handle
    return True

def detach(widget):
    # Only undo the parenting of a window we attached ourselves.
    hwnd=getattr(widget,'embedded_hwnd',None)
    if not hwnd:
        return True
    c.set_last_error(0)
    old=parent(hwnd,None)
    if not old and c.get_last_error():
        return False
    modify(hwnd,-16,widget.original_frame_style)
    widget.embedded_hwnd=None
    move(hwnd,-1,0,0,0,0,0x01|0x02|0x10|0x20|0x40)
    return True

def position(widget,game,x,y,width,height):
    hwnd=getattr(widget,'embedded_hwnd',None)
    if hwnd:
        move(hwnd,0,x,y,width,height,0x10|0x40)
    else:
        box=screen(game)
        left,top=box[:2] if box else (0,0)
        handle=ancestor(widget.winfo_id(),2)
        move(handle,-1,left+x,top+y,width,height,0x10|0x40)

def chat(hwnd,pid,command):
    # Only two numeric server commands. Never post text to another application.
    if not valid_chat(command):
        raise ValueError('Invalid server command')
    def guard():
        if not hwnd or foreground()!=hwnd or focused()!=pid:
            raise ValueError('Focus changed. Request canceled.')
        if any(key(k)&0x8000 for k in (16,17,18,27,91,92,0x72)):
            raise ValueError('Key held. Request canceled.')
    keyboard=api(U,'keybd_event',None,c.c_ubyte,c.c_ubyte,w.DWORD,c.c_size_t)
    scan=api(U,'MapVirtualKeyW',w.UINT,w.UINT,w.UINT)
    def press(vk):
        guard()
        sc=scan(vk,0)
        keyboard(vk,sc,0,0)
        time.sleep(.032)
        keyboard(vk,sc,2,0)
    press(32) # default TM Forever chat
    time.sleep(.18)
    guard()
    # Unicode events do not depend on the keyboard's slash key layout.
    class Keyboard(c.Structure):
        _fields_=[('vk',w.WORD),('scan',w.WORD),('flags',w.DWORD),('time',w.DWORD),('extra',c.c_size_t)]
    class Body(c.Union):
        _fields_=[('kb',Keyboard),('pad',c.c_byte*(32 if c.sizeof(P)==8 else 24))]
    class Input(c.Structure):
        _fields_=[('kind',w.DWORD),('body',Body)]
    send=api(U,'SendInput',w.UINT,w.UINT,P,c.c_int)
    for ch in command:
        guard()
        pair=(Input*2)()
        for ev,flags in zip(pair,(4,6)):
            ev.kind=1
            ev.body.kb=Keyboard(0,ord(ch),flags,0,0)
        if send(2,pair,c.sizeof(Input))!=2:
            raise ValueError('Game input unavailable')
        time.sleep(.012)
    time.sleep(.08)
    press(13)

def next_page(hwnd,pid,box):
    """Click only the already-recognized forward control in TMUF."""
    x,y,width,height=box
    point=(x+round(width*1387/2048),y+round(height*607/857))
    pos=api(U,'SetCursorPos',w.BOOL,c.c_int,c.c_int)
    mouse=api(U,'mouse_event',None,w.DWORD,w.DWORD,w.DWORD,w.DWORD,c.c_size_t)
    at=api(U,'WindowFromPoint',P,w.POINT)
    def verify():
        if (foreground()!=hwnd or focused()!=pid or screen(hwnd)!=box or
                at(w.POINT(*point))!=hwnd or key(27)&0x8000 or key(1)&0x8000):
            raise ValueError('Forward click canceled')
    verify()
    if not pos(*point):
        raise ValueError('Cursor unavailable')
    time.sleep(.075)
    verify()
    cur=w.POINT()
    if not api(U,'GetCursorPos',w.BOOL,P)(c.byref(cur)) or abs(cur.x-point[0])+abs(cur.y-point[1])>4:
        raise ValueError('Cursor moved • queue canceled')
    mouse(2,0,0,0,0)
    time.sleep(.045)
    mouse(4,0,0,0,0)

from display_mode import Window,border_style,EDGES
class MonitorInfo(c.Structure):
    _fields_=[('size',w.DWORD),('bounds',w.RECT),('work',w.RECT),('flags',w.DWORD)]

class Placement(c.Structure):
    _fields_=[('length',w.UINT),('flags',w.UINT),('show',w.UINT),
              ('minimum',w.POINT),('maximum',w.POINT),('normal',w.RECT)]

monitor=api(U,'MonitorFromWindow',P,P,w.DWORD)
monitor_info=api(U,'GetMonitorInfoW',w.BOOL,P,P)
window_rect=api(U,'GetWindowRect',w.BOOL,P,P)
get_placement=api(U,'GetWindowPlacement',w.BOOL,P,P)
set_placement=api(U,'SetWindowPlacement',w.BOOL,P,P)
minimized=api(U,'IsIconic',w.BOOL,P)
maximized=api(U,'IsZoomed',w.BOOL,P)
show_window=api(U,'ShowWindow',w.BOOL,P,c.c_int)
class_name=api(U,'GetClassNameW',c.c_int,P,w.LPWSTR,c.c_int)
notify_state=api(c.WinDLL('shell32'),'SHQueryUserNotificationState',c.c_long,P)

def bounds(r):
    return r.left,r.top,r.right-r.left,r.bottom-r.top

def set_flags(h,index,flags):
    c.set_last_error(0)
    result=modify(h,index,c.c_int32(flags).value)
    if not result and c.get_last_error():
        raise c.WinError(c.get_last_error())

class Desktop:
    def __init__(self,pid):
        self.pid=pid
        self.placement=None

    def owned(self,h):
        pid=w.DWORD()
        return bool(h and windowpid(h,c.byref(pid)) and pid.value==self.pid)

    def inspect(self,h):
        if not self.owned(h) or foreground()!=h or minimized(h):
            return None
        name=c.create_unicode_buffer(256)
        if not class_name(h,name,256) or name.value=='#32770':
            return None
        info=MonitorInfo()
        info.size=c.sizeof(info)
        rect=w.RECT()
        if not monitor_info(monitor(h,2),c.byref(info)) or not window_rect(h,c.byref(rect)):
            return None
        st=style(h,-16)&0xffffffff
        ex=style(h,-20)&0xffffffff
        if not st or st&0x40000000 or ex&0x80:
            return None
        state=c.c_int()
        exclusive=notify_state(c.byref(state))==0 and state.value==3
        return Window(h,bounds(rect),bounds(info.bounds),st,ex,exclusive,bool(maximized(h)))

    def toggle(self,h):
        # Batch the shortcut to avoid leaving a modifier down between frames.
        if any(key(v)&0x8000 for v in (13,16,17,18,91,92)):
            return False
        class Kbd(c.Structure):
            _fields_=[('vk',w.WORD),('scan',w.WORD),('flags',w.DWORD),('time',w.DWORD),('extra',c.c_size_t)]
        class Body(c.Union):
            _fields_=[('kb',Kbd),('padding',c.c_byte*(32 if c.sizeof(P)==8 else 24))]
        class Input(c.Structure):
            _fields_=[('kind',w.DWORD),('body',Body)]
        events=(Input*4)()
        for ev,(vk,sc,flag) in zip(events,[(18,56,0),(13,28,0),(13,28,2),(18,56,2)]):
            ev.kind=1
            ev.body.kb=Kbd(vk,sc,flag,0,0)
        send=api(U,'SendInput',w.UINT,w.UINT,P,c.c_int)
        if foreground()!=h or not self.owned(h):
            return False
        sent=send(4,events,c.sizeof(Input))
        if sent!=4:
            if sent:
                send(2,c.byref(events,2*c.sizeof(Input)),c.sizeof(Input))
            raise OSError('Alt+Enter was not delivered')
        return True

    def fill(self,s):
        h=s.hwnd
        if not self.owned(h) or foreground()!=h:
            raise OSError('TMUF lost focus')
        if not self.placement or self.placement[0]!=h:
            placement=Placement()
            placement.length=c.sizeof(placement)
            if not get_placement(h,c.byref(placement)):
                raise c.WinError(c.get_last_error())
            self.placement=(h,placement)
        if s.maximized:
            show_window(h,9)
        set_flags(h,-16,border_style(style(h,-16)&0xffffffff))
        set_flags(h,-20,(style(h,-20)&0xffffffff)&~EDGES)
        # No resolution changes, topmost flag, focus grabs or taskbar edits.
        if not move(h,0,*s.target,0x34):
            raise c.WinError(c.get_last_error())

    def restore(self,s):
        h=s.hwnd
        if not self.owned(h):
            self.placement=None
            return
        if self.placement and self.placement[0]==h:
            set_flags(h,-16,s.style&~0x21000000)
            set_flags(h,-20,s.exstyle)
            if not move(h,0,*s.rect,0x34):
                raise c.WinError(c.get_last_error())
            if s.maximized and not set_placement(h,c.byref(self.placement[1])):
                raise c.WinError(c.get_last_error())
        self.placement=None

# Optional XInput display sources.
def controller_state():
    if not hasattr(controller_state,'read'):
        controller_state.read=None
        for lib in ('xinput1_4','xinput9_1_0'):
            try:
                controller_state.read=api(c.WinDLL(lib),'XInputGetState',w.DWORD,w.DWORD,P)
                break
            except (OSError,AttributeError):
                continue
    if controller_state.read:
        state=(c.c_ubyte*16)()
        for index in range(4):
            if controller_state.read(index,c.byref(state))==0:
                return state
    return None

def trigger_pair():
    state=controller_state()
    return (state[7]>30,state[6]>30) if state is not None else None

def stick_position():
    from input_window import stick_axis
    state=controller_state()
    if state is None:
        return None
    return stick_axis(int.from_bytes(bytes(state[8:10]),'little',signed=True))

# Only change styles on SplitForever's own settings window.
def menu_focus(widget,typing=False):
    import os
    hwnd=ancestor(widget.winfo_id(),2)
    pid=w.DWORD()
    if not hwnd or not windowpid(hwnd,c.byref(pid)) or pid.value!=os.getpid():
        return False
    flags=style(hwnd,-20)
    no_activate=0x08000000
    flags|=0x80  # Keep F3 a tool window, out of the application switcher.
    try:
        set_flags(hwnd,-20,flags & ~no_activate if typing else flags | no_activate)
    except OSError:
        return False
    if typing:
        setfront(hwnd)
    else:
        move(hwnd,-1,0,0,0,0,0x01|0x02|0x10)
    return True

redraw=api(U,'RedrawWindow',w.BOOL,P,P,P,w.UINT)
visible=api(U,'IsWindowVisible',w.BOOL,P)

is_child=api(U,'IsChild',w.BOOL,P,P)
is_window=api(U,'IsWindow',w.BOOL,P)

def refresh_copy(widget,host):
    # Check the actual descendant relationship, including Tk wrapper windows.
    hwnd=getattr(widget,'embedded_hwnd',None)
    if not hwnd or hwnd==host or not is_window(hwnd):
        return None
    if not is_child(host,hwnd) or minimized(host):
        return False
    # Refresh child stacking without resizing, moving, or taking input focus.
    if not move(hwnd,0,0,0,0,0,0x01|0x02|0x10|0x40):
        return False
    return bool(redraw(hwnd,None,None,0x0001|0x0020|0x0080|0x0100))
