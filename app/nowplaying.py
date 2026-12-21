"""Optional Windows media bridge. Only the worker touches WinRT."""
import asyncio
from dataclasses import dataclass
import queue
import threading

@dataclass(frozen=True)
class Track:
    status: str = 'OFF'
    title: str = 'Music and video controls are off'
    artist: str = ''
    source: str = ''
    previous: bool = False
    action: str = ''
    next: bool = False

def clean(value):
    return ' '.join((value or '').encode('utf8','replace').decode().replace('\0',' ').split())[:240]

async def inspect_session(session):
    if session is None:
        return Track('IDLE','No active media','Start music or a video in a supported app.')
    props=await asyncio.wait_for(session.try_get_media_properties_async(),3)
    info=session.get_playback_info()
    controls=info.controls
    status={0:'CLOSED',1:'OPENING',2:'CHANGING',3:'STOPPED',4:'PLAYING',5:'PAUSED'}.get(int(info.playback_status),'MEDIA')
    action=''
    if status=='PLAYING' and controls.is_pause_enabled:
        action='pause'
    elif status in ('PAUSED','STOPPED') and controls.is_play_enabled:
        action='play'
    elif controls.is_play_pause_toggle_enabled:
        action='toggle_play_pause'
    return Track(status,clean(props.title) or 'Untitled media',
                 clean(props.artist) or clean(props.subtitle) or clean(props.album_artist),
                 session.source_app_user_model_id,controls.is_previous_enabled,action,controls.is_next_enabled)

async def dispatch(manager,shown,key,stop):
    session=manager.get_current_session()
    current=await inspect_session(session)
    if stop.is_set() or current!=shown or not session:
        return False
    method={'prev':'skip_previous' if current.previous else '',
            'toggle':current.action,'next':'skip_next' if current.next else ''}.get(key)
    if not method:
        return False
    return await asyncio.wait_for(getattr(session,'try_'+method+'_async')(),3)

class Player:
    def __init__(self,demo=False):
        self.lock=threading.Lock()
        self.demo=demo
        self.stop=None
        self.state=Track()
        self.pending=queue.Queue(1)
        self.index=0

    def set_enabled(self,on):
        with self.lock:
            self._enable(on)

    def _enable(self,on):
        if on==(self.stop is not None):
            return
        if self.stop:
            self.stop.set()
        self.stop=None
        self.state=Track()
        self.pending=queue.Queue(1)
        if on:
            self.stop=threading.Event()
            if self.demo:
                self.sample(True)
            else:
                self.state=Track('CONNECTING','Checking Windows media…')
                threading.Thread(target=self.worker,args=(self.stop,self.pending),daemon=True).start()

    def sample(self,playing):
        title,artist=[('Night drive','Demo music'),('Kacky highlights','Demo video')][self.index]
        self.state=Track('PLAYING' if playing else 'PAUSED',title,artist,'demo',True,'pause' if playing else 'play',True)

    def command(self,key,shown):
        if not self.stop or shown!=self.state or key not in ('toggle','prev','next'):
            return
        if self.demo:
            if key!='toggle':
                self.index=1-self.index
            self.sample(key!='toggle' or shown.status!='PLAYING')
            return
        try:
            self.pending.put_nowait((shown,key))
        except queue.Full:
            pass

    def publish(self,stop,state):
        # A disabled or superseded worker must never restore a previous title.
        with self.lock:
            if self.stop is stop and not stop.is_set():
                self.state=state

    def worker(self,stop,pending):
        initialized=False
        try:
            import ctypes
            base=ctypes.WinDLL('combase')
            initialized=base.RoInitialize(1) in (0,1)
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
            asyncio.run(self.poll(Manager,stop,pending))
        except ImportError:
            self.publish(stop,Track('SETUP','Setup.cmd → Music support','Close the HUD first, then relaunch it.'))
        except Exception:
            self.publish(stop,Track('UNAVAILABLE','Windows media unavailable','Switch off and on to retry.'))
        finally:
            if initialized:
                base.RoUninitialize()

    async def poll(self,Manager,stop,pending):
        manager=None
        while not stop.is_set():
            try:
                if manager is None:
                    manager=await asyncio.wait_for(Manager.request_async(),4)
                state=await inspect_session(manager.get_current_session())
                self.publish(stop,state)
                for _ in range(10):
                    if stop.is_set():
                        return
                    try:
                        shown,key=pending.get_nowait()
                    except queue.Empty:
                        await asyncio.sleep(.1)
                        continue
                    await dispatch(manager,shown,key,stop)
                    await asyncio.sleep(.15)
                    break
            except Exception:
                manager=None
                self.publish(stop,Track('UNAVAILABLE','Windows media unavailable','Retrying…'))
                await asyncio.sleep(3)
