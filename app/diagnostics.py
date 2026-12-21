"""Small local diagnostic traces. No screen data, free-form messages or text input."""
import datetime as dt
import json, os, re, sys, threading, time, traceback
from pathlib import Path

VERSION='0.5.0'
RELEASE=VERSION+' Beta 8'
HOME=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'SplitForever'
LIMIT=2*1024*1024
UID=re.compile(r'[A-Za-z0-9_-]{1,64}')
def timestamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='milliseconds')

class Trace:
    def __init__(self):
        self.path=None
        self.enabled=True
        self.lock=threading.RLock()
        self.failed=False
        self.last={}
        self.start=time.monotonic()

    def begin(self,source,home=HOME):
        try:
            home.mkdir(exist_ok=True,parents=True)
            self.path=home/('setup.log' if source!='hud' else 'debug.log')
            self.source=source
            self.session=os.urandom(4).hex()
            self.last={}
            self.start=time.monotonic()
            self.failed=False
            self.event('start',version=VERSION,python='.'.join(map(str,sys.version_info[:3])),
                       bits=64 if sys.maxsize>2**32 else 32,
                       build=sys.getwindowsversion().build if os.name=='nt' else 0)
            if source=='hud':
                self.marker=home/'hud.running'
                if self.marker.exists():
                    self.event('previous_hud_stop_not_recorded')
                self.marker.write_text(self.session,encoding='ascii')
        except OSError:
            self.failed=True

    def stop(self):
        self.event('stop')
        try:
            if self.source=='hud' and self.marker.read_text(encoding='ascii')==self.session:
                self.marker.unlink()
        except (AttributeError,OSError,UnicodeError):
            pass

    def event(self,name,**data):
        if self.path is None or (not self.enabled and name not in ('start','stop','error','export')):
            return
        try:
            with self.lock:
                record=dict(utc=timestamp(),session=self.session,component=self.source,
                            ms=int((time.monotonic()-self.start)*1000),event=name,**data)
                raw=json.dumps(record,separators=(',',':'),ensure_ascii=True).encode()+b'\n'
                if self.path.exists() and self.path.stat().st_size+len(raw)>LIMIT:
                    self.path.replace(self.path.with_suffix('.log.1'))
                with self.path.open('ab') as f:
                    f.write(raw)
        except (OSError,TypeError,ValueError):
            self.failed=True

    def change(self,name,**fields):
        if self.last.get(name)!=fields:
            self.last[name]=fields
            self.event(name,**fields)

    def error(self,stage,exc):
        if not self.path:
            return
        # Never serialize exception text, URLs, command lines, locals or full paths.
        info={'stage':stage,'exception':type(exc).__name__}
        # Translate known errors into fixed categories without copying arbitrary text.
        reasons={'Port 48763':'port_busy','Config changed':'configuration_changed',
                 'Start exactly one':'game_count','Run the installed TMLoader':'missing_config',
                 'Canceled • focus':'focus_or_map_changed','No clear match':'unreadable_list',
                 'Close the old':'old_list_open','Check /list':'scan_timeout',
                 'List changed':'row_changed','Cursor moved':'cursor_moved',
                 'Focus changed':'focus_changed','Key held':'key_held',
                 'No matching TMX':'no_tmx_match','No hunting maps':'empty_profile',
                 'TMX lookup incomplete':'tmx_unavailable','Select Kacky support':'missing_extras'}
        if exc.args and isinstance(exc.args[0],str):
            for prefix,reason in reasons.items():
                if exc.args[0].startswith(prefix):
                    info['reason']=reason
                    break
        for k in ('errno','winerror','returncode','code','sqlite_errorcode'):
            val=getattr(exc,k,None)
            if type(val) is int:
                info[k]=val
        if isinstance(exc,ModuleNotFoundError) and exc.name in ('tkinter','numpy','playwright','PIL'):
            info['dependency']=exc.name
        stack=[]
        if exc.__traceback__:
            for frame,line in traceback.walk_tb(exc.__traceback__):
                filename=Path(frame.f_code.co_filename).name
                if filename in ('overlay.py','menu.py','telemetry.py','core.py','windowing.py',
                        'display_mode.py','services.py','browser_panel.py','club.py','reader.py',
                        'jukebox.py','verify.py','setup_hud.py','diagnostics.py'):
                    stack.append(filename+'@'+str(line))
        info['frames']=stack[-8:]
        self.event('error',**info)

    def hooks(self):
        previous=sys.excepthook
        thread_previous=threading.excepthook
        def crash(kind,error,tb):
            self.error('uncaught',error)
            previous(kind,error,tb)
        def thread_crash(args):
            self.error('worker',args.exc_value)
            thread_previous(args)
        sys.excepthook=crash
        threading.excepthook=thread_crash

trace=Trace()

class Samples:
    def __init__(self,log=trace):
        self.log=log
        self.next_drive=0
        self.next_keys=0
        self.last_state=None
        self.last_input=None
        self.next_window=0

    def update(self,h,now,focused,client):
        f=h.f
        ledger=h.ledger
        if now>=self.next_window:
            self.next_window=now+1
            snap=h.mode.last
            self.log.change('display',detected=bool(h.host),focused=focused,
                    client=list(client) if client else None,embedded=h.embedded,
                    borderless=getattr(h,'use_borderless',h.cfg['borderless']),status=h.mode.status,
                    window=list(snap.rect) if snap else None,monitor=list(snap.target) if snap else None,
                    exclusive=snap.exclusive if snap else None,alt_enter_attempted=h.mode.attempted)
            self.log.change('presence',status=h.presence.status)
        phase=('no_race' if not f else 'finished' if f.finished else 'paused' if not f.drive
               else 'countdown' if f.clock<0 else 'driving')
        state=(ledger.epoch,ledger.uid,phase,f.resp if f else None)
        if state!=self.last_state or now>=self.next_drive:
            self.next_drive=now+(2 if f else 15)
            self.last_state=state
            self.log.event('race',visit=ledger.epoch,phase=phase,
                uid=ledger.uid if ledger.uid and UID.fullmatch(ledger.uid) else None,
                online=f.online if f else None,clock_ms=f.clock if f else None,
                left_ms=f.left if f else None,run_respawns=f.resp if f else None,
                session_ms_resp=list(ledger.session.get(ledger.uid,ledger.pending)),
                total_ms_resp=list(ledger.total) if ledger.uid else None,
                active_ms=ledger.active,gear=f.gear if f else None,rpm=f.rpm if f else None,
                read_stage=getattr(h.game,'stage','unknown'))
        # Only game-reported actions. Never poll physical keys for diagnostics.
        active=bool(f and focused and f.drive and not h.menu and not h.juking)
        keys=f.inputs if active else None
        if keys!=self.last_input and now>=self.next_keys:
            self.next_keys=now+.20
            self.last_input=keys
            if keys is not None:
                left,right,gas,brake,axis=keys
                self.log.event('controls',left=left,right=right,gas=gas,brake=brake,steer=axis)
            else:
                self.log.event('controls_inactive')
        self.log.change('controls_available',available=bool(f and f.inputs is not None))

def export(home=HOME):
    # Only previously structured diagnostic records, never the settings or error.log.
    records=[]
    with trace.lock:
        for name in ('setup.log.1','setup.log','debug.log.1','debug.log'):
            path=home/name
            if not path.is_file():
                continue
            with path.open('rb') as f:
                for line in f:
                    try:
                        obj=json.loads(line)
                        if (isinstance(obj,dict) and isinstance(obj.get('utc'),str)
                                and 'session' in obj and 'event' in obj):
                            records.append((obj['utc'],line.rstrip()+b'\n'))
                    except (UnicodeError,ValueError):
                        pass
    if not records:
        raise FileNotFoundError('No SplitForever diagnostics yet. Start the updated HUD first.')
    target=home/'Reports'/dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    target.mkdir(parents=True)
    out=target/'debug.log'
    with out.open('xb') as f:
        for _,raw in sorted(records,key=lambda pair:pair[0]):
            f.write(raw)
    return out

def reveal(path):
    if os.name=='nt':
        os.startfile(str(path.parent))

if __name__=='__main__':
    try:
        path=export()
        print('Your local diagnostic report:',path)
        reveal(path)
    except OSError as exc:
        sys.exit(str(exc))
