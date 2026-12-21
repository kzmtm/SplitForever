import os,sys,time,threading,queue,webbrowser,json,sqlite3,traceback,re
from pathlib import Path
import diagnostics,preferences,cloud_sync
from diagnostics import trace
if __name__=='__main__' and '--demo' not in sys.argv:
    trace.begin('hud')
    trace.hooks()
import tkinter as tk
import palette,club,menu,nowplaying,input_panel,capture_panel,input_window
from display_mode import Mode
from browser_panel import Maps
from tkinter import filedialog,messagebox
from core import Ledger,Frame,identity,duration,clean
from services import Presence,activity,exchange,hunting,player_url,kk_number
HOME=Path(__file__).resolve().parent
DEMO='--demo' in sys.argv
if not DEMO:
    import windowing as win
    from telemetry import Game,focused,key,U,api,P,c,w

BG='#101923'
PANEL='#192837'
MINT='#56efbd'
WHITE='#f1f6ff'
MUTED='#a8bbcd'
GOLD='#ffd282'

from jukebox import QueueActions

class Dashboard(QueueActions):
    map_window=None
    def __init__(self,root):
        self.samples=diagnostics.Samples()
        self.root=root
        self.demo=DEMO
        self.recover='--recover' in sys.argv and not DEMO
        self.restore_held=False
        self.host=None
        self.embedded=False
        self.attach_ready=False
        self.attach_candidate=None
        self.attach_tried=None
        self.onmaps=self.onwheel=self.loading_editions=False
        self.drawn,self.editions={},{}
        self.public_maps,self.catalog_time=club.read_inventory(HOME) if not DEMO else ({},0)
        self.index_busy=False
        club.index_editions(self.public_maps,self.editions)
        self.data,self.updated,self.images,self.fins={},{},{},{}
        self.busy_image=self.busy_fins=self.juking=False
        self.flash=''
        self.until=0
        self.verify_request=None
        self.had_focus=False
        if not DEMO:
            # One HUD per game PID, including when the direct launcher is used.
            from telemetry import K
            create=api(K,'CreateMutexW',P,P,w.BOOL,w.LPCWSTR)
            c.set_last_error(0)
            self.guard=create(None,False,'Local\\SplitForever-'+str(int(sys.argv[1])))
            if not self.guard:
                raise c.WinError(c.get_last_error())
            if c.get_last_error()==183:
                trace.event('duplicate_hud')
                raise SystemExit(23)
        self.game=None if DEMO else Game(int(sys.argv[1]))
        if self.game:
            trace.event('game_detected')
        self.mode=None if DEMO else Mode(win.Desktop(self.game.pid))
        self.display_held=False
        self.display_check=0
        self.ledger=Ledger(':memory:' if DEMO else HOME/'maps.sqlite3')
        self.cfg=dict(x=30,y=130,scale=100,app='',pid='',tmx=True,autoLink=True,autoKK=False,restarts=False,
            keyscale=100,keyx=None,keyy=None,showstats=True,pedals="Auto",capture=False,media=False,diagnostics=True,borderless=True,embed=True,showkeys=True,steering="Auto",left='←',right='→',gas='↑',brake='↓',oneclick=False,send=False,autoqueue=False)
        self.path=HOME/'settings.json'
        if not DEMO:
            self.cfg.update(preferences.read(self.path))
        self.cloud=None
        if not DEMO and isinstance(self.cfg['pid'],str) and cloud_sync.PID.fullmatch(self.cfg['pid']) and (HOME/('maps-'+self.cfg['pid']+'.sqlite3')).is_file():
            cloud_sync.set_player(self,self.cfg['pid'])
        self.cfg.setdefault('medal',False)
        self.cfg.setdefault('dock_inputs',bool(self.cfg['medal']))
        self.next_save=0
        self.saved_json=None
        self.save_error=False
        self.cfg['colors']=palette.load(self.cfg.get('colors'))
        self.canvas_bg=self.cfg['colors']['background']
        self.cfg.setdefault('keylabels',any(self.cfg[k]!=v for k,v in zip(('left','right','gas','brake'),'←→↑↓')))
        trace.enabled=self.cfg['diagnostics']
        self.music=nowplaying.Player(DEMO)
        self.music.set_enabled(self.cfg['media'])
        self.saved_layout={k:self.cfg[k] for k in ('x','y','scale','embed','keyx','keyy','keyscale','showstats','showkeys')}
        if self.recover:
            self.cfg.update(x=24,y=64,scale=100,embed=False,keyscale=100,keyx=None,keyy=None,showstats=True,showkeys=True)
        self.temporary_layout={k:self.cfg[k] for k in self.saved_layout}
        self.forced_float='--floating' in sys.argv
        self.medal_active=bool(self.cfg.get('medal')) and '--floating' not in sys.argv
        self.capture_active=bool(self.cfg['capture']) and not self.medal_active
        self.use_embed,self.use_borderless=capture_panel.layout(self.cfg)
        if '--floating' in sys.argv:
            self.use_embed=False
        self.copies=capture_panel.Copies(tk)
        self.test_until=0
        if DEMO:
            self.cfg['pid']='0'
            self.data['0']={str(n):dict(uid=str(n),n=str(n),name='Kackiest Kacky #'+str(n),
                status='Unfinished' if n!=41 else 'Rank #25',wr='00:12.34',count='123',holder='Example') for n in [41,200,-200,309,-168,320]}
            self.updated['0']='Demo data'
            self.editions={1:{},2:{}}
            for i,row in enumerate(self.data['0'].values()):
                row['count']=str([20,75,76,250,36,129][i])
                self.editions[1+i%2][row['uid']]=(row['n'],row['count'])
        self.presence=Presence(os.getpid() if DEMO else self.game.pid)
        self.menu=self.f=None
        self.events=queue.Queue()
        self.profile={}
        self.profile_messages={}
        self.fetching=False
        self.next_pid=None
        self.replay=self.image=self.notice=''
        self.held=False
        self.last=self.began=time.monotonic()
        self.root.overrideredirect(True)
        self.root.attributes('-topmost',True)
        self.root.attributes('-alpha',0.94)
        self.canvas=tk.Canvas(root,bg=self.canvas_bg,highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Button-1>',self.grab)
        self.canvas.bind('<B1-Motion>',self.move)
        self.canvas.bind('<ButtonRelease-1>',lambda e:self.save())
        self.canvas.bind('<Double-Button-1>',lambda e:self.toggle())
        if DEMO:
            self.root.bind_all('<F3>',lambda e:self.toggle())
            self.root.bind_all('<Escape>',lambda e:root.destroy())
        self.keys_panel=input_window.Panel(self,tk)
        self.geometry()
        self.root.update_idletasks()
        self.clickthrough(True)
        self.tick()

    def clickthrough(self,on,widget=None):
        if DEMO:
            return
        widget=self.root if widget is None else widget
        hwnd=getattr(widget,"embedded_hwnd",None) or api(U,'GetParent',P,P)(widget.winfo_id()) or widget.winfo_id()
        style=api(U,'GetWindowLongW',w.LONG,P,c.c_int)(hwnd,-20)
        flags=(style|0x80000|0x80)
        api(U,'SetWindowLongW',w.LONG,P,c.c_int,w.LONG)(hwnd,-20,(flags|32) if on else (flags&~32))

    def stats_height(self):
        if self.cfg['showstats']:
            return 128
        return 24 if time.monotonic()<max(self.test_until,self.until) else 0

    def input_scale(self):
        if not (self.cfg.get('showkeys') and self.cfg.get('dock_inputs')):
            return 0
        return min(1.85,max(.5,self.cfg['keyscale']/100)/self.s)

    def toggle_inputs(self):
        dock=not (self.cfg['showkeys'] and self.cfg.get('dock_inputs'))
        self.cfg.update(showkeys=True,dock_inputs=dock)
        self.checks['showkeys'].set(True)
        self.keys_panel.current=self.keys_panel.last=None
        self.keys_panel.attempted=None
        self.geometry()
        self.refresh_capture()
        self.notice='Inputs on the main HUD.' if dock else 'Inputs in their own window.'
        self.save()

    def geometry(self):
        self.s=self.cfg['scale']/100
        self.stats_size=self.stats_height()
        height=self.stats_size+(68 if self.cfg['media'] else 0)
        self.dock_scale=self.input_scale()
        height+=139*self.dock_scale
        self.root.attributes('-alpha',.94 if height and not self.juking else 0.0)
        width,height=int(336*self.s),max(1,int(height*self.s))
        if self.host:
            box=win.screen(self.host)
            if box:
                x=max(0,min(self.cfg['x'],box[2]-width))
                y=max(0,min(self.cfg['y'],box[3]-height))
                self.shown_xy=(x,y)
                win.position(self.root,self.host,x,y,width,height)
                return
        x=max(0,min(self.cfg['x'],self.root.winfo_screenwidth()-width))
        y=max(0,min(self.cfg['y'],self.root.winfo_screenheight()-height))
        self.shown_xy=(x,y)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    def grab(self,e):
        self.start=(e.x_root-self.shown_xy[0],e.y_root-self.shown_xy[1])
    def move(self,e):
        if self.menu or DEMO:
            self.cfg.update(x=e.x_root-self.start[0],y=e.y_root-self.start[1])
            self.geometry()
            self.cfg['x'],self.cfg['y']=self.shown_xy
    def save(self):
        if DEMO:
            return True
        values=preferences.snapshot(self.cfg,self.recover,self.saved_layout,
                                    getattr(self,'temporary_layout',{}))
        if self.menu and hasattr(self,'checks'):
            for k in ('capture','medal','showstats','showkeys','keylabels','pedals','borderless','media','record_menu'):
                if k in self.checks:
                    values[k]=self.checks[k].get()
        data=json.dumps(values,sort_keys=True)
        if data==getattr(self,'saved_json',None) and self.path.exists() and not self.save_error:
            return True
        try:
            preferences.write(self.path,values)
        except OSError as err:
            if not getattr(self,'save_error',False):
                trace.error('save_settings',err)
            self.save_error=True
            self.notice='Settings could not be saved. Check the SplitForever folder.'
            return False
        self.saved_json=data
        self.save_error=False
        return True

    def settle_window(self,handle,now):
        # Make the floating HUD visible immediately. Delay parenting both
        # panels until the foreground game window and its size are stable.
        if not handle or now<self.mode.pause:
            self.attach_candidate=None
            self.attach_ready=False
            return
        if self.host!=handle:
            if self.embedded or self.keys_panel.attached:
                return
            self.host=handle
            self.attach_tried=None
            self.geometry()
        if not (self.use_embed or self.medal_active) or self.embedded:
            return
        box=win.screen(handle)
        if not box or min(box[2:])<320 or getattr(self.mode.last,'exclusive',False):
            self.attach_candidate=None
            self.attach_ready=False
            return
        if self.attach_candidate!=(handle,box):
            self.attach_candidate=(handle,box)
            self.stable_since=now
            self.attach_ready=False
            return
        if now-self.stable_since<1.5 or (self.menu and not self.medal_active) or self.attach_tried==handle:
            return
        if self.medal_active:
            self.attach_ready=True
            return
        self.attach_tried=handle
        self.embedded=win.attach(self.root,handle)
        self.attach_ready=self.embedded
        self.geometry()
        self.clickthrough(True)
        trace.event('attachment',embedded=self.embedded)

    def show_panels(self):
        # This remains available even when both panels have been hidden.
        self.copies.reset()
        preferences.visible_panels(self.cfg)
        self.use_embed=self.medal_active=self.capture_active=False
        self.attach_ready=False
        self.use_borderless=True
        self.display_check=0
        self.recover=False
        if self.menu:
            for k in ('showstats','showkeys','medal','capture','borderless','embed'):
                self.checks[k].set(self.cfg[k])
        saved=self.save()
        panel=self.keys_panel
        if self.embedded and win.detach(self.root):
            self.embedded=False
        if panel.attached and win.detach(panel.window):
            panel.attached=False
        panel.current=panel.last=panel.interactive=panel.attempted=None
        self.show_hud()
        self.geometry()
        if not self.embedded:
            self.root.attributes('-topmost',True)
            self.root.lift()
        if not panel.attached:
            panel.window.attributes('-topmost',True)
        self.clickthrough(not self.menu)
        if self.menu:
            self.menu.lift()
            self.refresh_capture()
        if saved:
            self.notice=('Restart TMUF to finish restoring floating panels.' if self.embedded or panel.attached
                         else 'Both panels enabled. Floating layout saved.' if not self.demo else 'Demo panels enabled.')
        trace.event('restore_panels',embedded=self.embedded,inputs_attached=panel.attached)

    def switch_capture(self):
        if self.demo:
            return
        medal=bool(self.cfg['medal']) and not self.forced_float
        desktop=bool(self.cfg['capture']) and not medal
        changed=(medal,desktop)!=(self.medal_active,self.capture_active)
        self.medal_active,self.capture_active=medal,desktop
        self.use_borderless=self.cfg['borderless']
        if not changed:
            return
        self.copies.reset()
        self.attach_ready=False
        self.attach_candidate=self.attach_tried=None
        self.use_embed=bool(self.cfg['embed'] and not (medal or desktop or self.forced_float))
        if self.embedded and not self.use_embed:
            if not win.detach(self.root):
                self.notice='Could not release HUD. Restart TMUF with the saved preset.'
                return
            self.embedded=False
        self.show_hud()
        self.geometry()
        if not self.embedded:
            self.root.attributes('-topmost',True)
            self.root.lift()
        self.keys_panel.current=self.keys_panel.last=self.keys_panel.interactive=None
        self.keys_panel.update(True,self.f)
        self.display_check=0
        trace.event('capture_switch',medal=medal,desktop=desktop)

    def retry_medal(self):
        if self.demo or not self.medal_active:
            return
        self.use_embed=False
        self.attach_ready=False
        self.attach_candidate=self.attach_tried=None
        self.copies.reset()
        self.keys_panel.current=self.keys_panel.last=None

    def restore_visibility(self,reset=False):
        self.show_hud(reset=reset)
        if not reset:
            self.geometry()
            if not self.embedded:
                self.root.attributes('-topmost',True)
                self.root.lift()
            self.keys_panel.current=self.keys_panel.last=None
            if self.menu:
                menu.place_menu(self,self.menu)
            self.popup('Refreshing Medal panels' if self.medal_active else 'HUD refreshed')
        else:
            if self.menu:
                self.checks['showstats'].set(True)
                self.checks['showkeys'].set(True)
                self.stats_slider.set(100)
                self.keys_slider.set(100)
            self.save()
        self.retry_medal()

    def show_hud(self,reset=False):
        if reset:
            self.cfg.update(x=24,y=64,scale=100)
            if 'keyscale' in self.cfg:
                self.cfg.update(keyx=None,keyy=None,keyscale=100,showstats=True,showkeys=True)
            self.root.attributes('-alpha',.94)
        if self.root.state() in ('withdrawn','iconic'):
            self.root.deiconify()
            self.root.update_idletasks()
            self.clickthrough(not self.menu)
        if reset:
            self.geometry()
            if not self.embedded:
                self.root.attributes('-topmost',True)
                self.root.lift()
            if self.menu:
                menu.place_menu(self,self.menu)
                self.menu_hidden=False
                self.menu_away=None
            self.popup('HUD restored')
            trace.event('hud_restored',embedded=self.embedded)

    def sync_visibility(self,front,now):
        active=front in (self.game.pid,os.getpid())
        if active or self.embedded:
            if front!=self.game.pid:
                self.show_hud()
        elif front and self.root.state()!='withdrawn':
            self.root.withdraw()
        if self.map_window and front:
            if active and not self.juking and not self.verify_request:
                if self.map_window.state()=='withdrawn':
                    self.map_window.deiconify()
            elif self.map_window.state()!='withdrawn':
                self.map_window.withdraw()
        if self.menu and front:
            menu.menu_visibility(self,active,now)

    def toggle(self,keyboard=False):
        if self.menu:
            self.apply()
            return
        self.keyboard_menu=keyboard
        self.clickthrough(False)
        menu.open_menu(self)

    def catalogue(self,pid):
        if pid not in self.data:
            if not re.fullmatch('[0-9]{1,10}',pid):
                return {}
            self.data[pid],self.updated[pid]=club.restore(HOME,pid) if not DEMO else ({},'')
        return self.data[pid]

    def apply(self):
        if not self.menu:
            return
        fields={k:e.get().strip() for k,e in self.inputs.items()}
        for k,pattern in [('pid','[0-9]{1,10}'),('app','[0-9]{16,21}')]:
            if fields[k] and not re.fullmatch(pattern,fields[k]):
                self.notice='Invalid numeric ID for '+k
                return
        for k in ('gas','brake','left','right'):
            fields[k]=fields[k][:7] or self.cfg[k]
        if not DEMO and fields['pid']!=self.cfg['pid']:
            cloud_sync.set_player(self,fields['pid'])
        self.cfg.update(fields)
        self.cfg.update({k:v.get() for k,v in self.checks.items()})
        self.display_check=0
        trace.enabled=self.cfg['diagnostics']
        trace.event('preferences',borderless=self.cfg['borderless'],embedded=self.cfg['embed'],inputs=self.cfg['showkeys'])
        self.ledger.restarts=self.cfg['restarts']
        if not self.save():
            return
        if not self.map_window and self.maps.ticket:
            self.maps.frame.after_cancel(self.maps.ticket)
        self.wheel.cancel()
        self.copies.close_menu()
        self.menu.destroy()
        self.menu=None
        if self.map_window:
            self.maps.refresh(True)
        self.switch_capture()
        self.geometry()
        self.clickthrough(True)
        if self.host:
            win.setfront(self.host)
        if self.cfg['autoKK'] and self.f and kk_number(self.f.name) and self.cfg['pid'] not in self.profile:
            self.loadkk()
        if self.cfg['tmx'] and self.ledger.uid and not self.replay:
            self.lookup()

    def export_log(self):
        if DEMO:
            self.notice='Use this button in a live session to export.'
            return
        try:
            trace.event('export')
            out=diagnostics.export()
            diagnostics.reveal(out)
            self.notice='Saved debug.log in the opened folder.'
        except OSError:
            self.notice='Could not open report. Open Setup.cmd → Export log.'
    def check_map(self,now):
        f,l=self.f,self.ledger
        if not self.game or not f or (l.uid and not l.estimated) or l.key!=(f.key,f.name):
            return
        pid=self.cfg['pid']
        kacky=f.online and club.official_number(f.name) is not None
        enabled=self.cfg['autoLink']
        data=self.catalogue(pid) if enabled and kacky else None
        stamp=(l.epoch,enabled,kacky,pid,id(data))
        changed=stamp!=getattr(self,'checked_map',None)
        if not changed and now-self.lastcheck<4:
            return
        self.checked_map=stamp
        self.lastcheck=now
        uid=self.game.detect(f.key[0],f.name)
        if uid:
            self.bind(l.epoch,uid)
        elif changed or getattr(self.game,'uid_conflict',False) is True:
            if enabled and getattr(self.game,'uid_conflict',False) is not True:
                uid=club.known_uid(f.name,data,l.db) if kacky else l.known_title()
            if l.estimated and l.uid!=uid:
                l.clear_estimate()
                self.replay=self.image=''
            if uid and not l.uid:
                self.bind(l.epoch,uid,'kacky-auto' if kacky else 'title-auto')
                self.notice='Title match • waiting for live UID'

    def link_kacky(self):
        if not self.f or (self.ledger.uid and not self.ledger.estimated) or not self.f.online:
            self.notice='Join an unlinked Kacky map online first.'
            return
        name=clean(self.f.name)
        n=club.number(name)
        matches=[r for r in self.catalogue(self.player()).values() if r['n']==n]
        if 'kacky' not in name.casefold() or len(matches)!=1:
            self.notice='Refresh your profile or choose the correct GBX.'
            return
        row=matches[0]
        epoch=self.ledger.epoch
        text=(f"Driving {name}\nHunting map {row['name']}\nUID {row['uid']}\n\n"
              "Confirm this exact hunting map version for this visit? A matching name alone is not proof.")
        if messagebox.askyesno('Confirm Kacky UID',text,parent=self.menu):
            current=self.game.frame()
            if current and current.online and (current.key,current.name)==self.ledger.key:
                self.bind(epoch,row['uid'],'hunting')

    def choose(self):
        if not self.f or (self.ledger.uid and not self.ledger.estimated):
            self.notice='Load an unlinked map first.'
            return
        epoch,name=self.ledger.epoch,self.f.name
        p=filedialog.askopenfilename(parent=self.menu,title='Select the exact map you are driving',
            filetypes=[('TrackMania challenge','*.Challenge.Gbx'),('GBX','*.gbx')])
        if not p:
            return
        try:
            with open(p,'rb') as stream:
                buf=stream.read(2**20)
        except OSError as e:
            self.notice=str(e)[:100]
            return
        uid=identity(buf,name) if buf.startswith(b'GBX') else None
        if not uid:
            self.notice='No matching <ident> in GBX. Check map name and version.'
            return
        if messagebox.askyesno('Link this visit?',f'{clean(name)}\nUID {uid}\n\nConfirm this exact version, including any same-name edits.',parent=self.menu):
            current=self.game.frame() if self.game else self.f
            if current and (current.key,current.name)==self.ledger.key:
                self.bind(epoch,uid,'file')

    def bind(self,epoch,uid,source='live'):
        old=self.ledger.uid
        if self.ledger.bind(epoch,uid,estimated=source in ('title-auto','kacky-auto')):
            if old and old!=uid:
                self.replay=self.image=''
            trace.event('map_linked',visit=epoch,uid=uid,method=source)
            self.notice='Saved to map UID'
            if self.cfg['tmx'] and not DEMO:
                self.lookup()
    def job(self,kind,token,fn):
        def run():
            try:
                start=time.monotonic()
                trace.event('job_start',task=kind)
                result=fn(token)
                info={'task':kind,'elapsed_ms':int((time.monotonic()-start)*1000),'found':result is not None}
                if kind=='kk':
                    info.update(maps=len(result),missing=sum(r['status']=='Unfinished' for r in result.values()),
                                records=sum('wr' in r for r in result.values()))
                elif kind=='visits':
                    info['finishes']=result
                elif kind=='image':
                    info['bytes']=len(result)
                trace.event('job_done',**info)
                self.events.put((kind,token,result,''))
            except Exception as e:
                trace.error(kind,e)
                self.events.put((kind,token,None,str(e)[:100]))
        threading.Thread(target=run,daemon=True).start()
    def lookup(self):
        uid=self.ledger.uid
        if not uid:
            self.notice='Select the map GBX first.'
        elif getattr(self,'seeking',None)!=uid:
            self.notice='Checking TMX…'
            self.seeking=uid
            self.job('tmx',uid,exchange)
    def player(self):
        return self.inputs['pid'].get().strip() if self.menu else self.cfg['pid']
    def openkk(self):
        pid=self.player()
        webbrowser.open(player_url(pid) if re.fullmatch('[0-9]{1,10}',pid) else 'https://kackiestkacky.com/hunting')
    def load_inventory(self,force=False):
        if self.demo or self.index_busy:
            return
        if force or not self.public_maps or time.time()-self.catalog_time>86400:
            self.index_busy=True
            self.job('inventory',self.public_maps,club.inventory)

    def loadkk(self):
        pid=self.player()
        if not pid:
            self.notice='Enter the player ID from your hunting profile.'
        elif DEMO:
            self.notice='Demo only'
        elif not re.fullmatch('[0-9]{1,10}',pid):
            self.notice='Invalid player ID'
        elif self.fetching:
            self.next_pid=pid if pid!=self.fetching else None
            self.notice='Profile refresh queued' if self.next_pid else 'Loading Kacky profile…'
        else:
            self.fetching=pid
            self.notice='Loading Kacky profile in Edge…'
            self.profile_messages[pid]=self.notice
            self.job('kk',pid,club.fetch)

    def poll(self):
        while not self.events.empty():
            kind,token,result,error=self.events.get()
            if kind=='inventory':
                self.index_busy=False
                if result:
                    self.public_maps=result
                    self.catalog_time=time.time()
                    club.index_editions(result,self.editions)
                    try:
                        preferences.atomic(HOME/'hunting-maps.json',json.dumps(dict(time=self.catalog_time,maps=result)).encode())
                    except OSError as exc:
                        trace.error('map_cache',exc)
                self.notice=error or f'Loaded {len(result)} public maps'
                if (self.map_window or (self.menu and self.onmaps)):
                    self.maps.refresh()
                continue
            if kind=='editions':
                self.loading_editions=False
                if result:
                    self.editions.update(result)
                self.notice=error or 'Edition records loaded'
                if (self.map_window or (self.menu and self.onmaps)) and self.maps.limits[0]:
                    self.maps.refresh(load=bool(result))
                if self.menu and self.onwheel:
                    self.wheel.refresh()
                continue
            if kind=='queue':
                self.queue_result(token,result,error)
                continue
            if kind in ('image','visits'):
                if kind=='image':
                    self.busy_image=False
                    try:
                        self.images[token]=tk.PhotoImage(data=result) if result else None
                    except tk.TclError:
                        self.images[token]=None
                    if len(self.images)>64:
                        self.images.pop(next(iter(self.images)))
                else:
                    self.busy_fins=False
                    self.fins[token]=result
                if (self.map_window or (self.menu and self.onmaps)) and self.maps.uid:
                    self.maps.render()
                    if not self.maps.ticket:
                        self.maps.fetch(self.maps.uid)
                continue
            if kind=='tmx':
                if token==getattr(self,'seeking',None):
                    self.seeking=None
                if token!=self.ledger.uid:
                    continue
                if result:
                    self.replay,self.image=result
                self.notice=error or 'TMX replay list ready'
            elif kind=='kk':
                self.fetching=False
                message=error or 'Kacky profile unavailable. Try Refresh.'
                previous=self.catalogue(token)
                if result and len(result)<len(previous):
                    result=None
                    message='Incomplete profile. Kept cached maps. Try Refresh.'
                if result:
                    self.data[token]=result
                    if token==self.cfg["pid"]:
                        self.checked_map=None
                    self.updated[token]=time.strftime('%d %b %H:%M')
                    self.profile[token]={m['n']:m['status'] for m in result.values()}
                    self.fins={k:v for k,v in self.fins.items() if k[0]!=token}
                    message=club.profile_summary(result)
                    try:
                        club.persist(HOME,token,result)
                    except OSError as exc:
                        trace.error('profile_cache',exc)
                        message+='  •  Could not save cache'
                self.profile_messages[token]=message
                if self.player()==token:
                    self.notice=message
                    if self.menu or self.map_window:
                        self.maps.refresh(True)
                if self.menu and self.onwheel:
                    self.wheel.refresh()
                queued,self.next_pid=self.next_pid,None
                if queued and queued==self.player():
                    self.loadkk()

    def tick(self):
        now=time.monotonic()
        if self.game:
            if not self.game.alive():
                trace.event('game_exit',code=self.game.exit_code())
                self.quit()
                return
            front=focused()
            shortcut=bool(key(0x11)&0x8000 and key(0x7a)&0x8000)
            if shortcut and not self.display_held and front==self.game.pid and not self.menu and not self.juking:
                self.use_borderless=not self.use_borderless
                if not (self.capture_active or self.medal_active):
                    self.cfg['borderless']=self.use_borderless
                self.display_check=0
                self.save()
                self.popup('Borderless on' if self.use_borderless else 'Borderless off')
            self.display_held=shortcut
            if not self.menu and not self.juking and now>=self.display_check:
                self.display_check=now+.25
                target=win.game_window(self.game.pid) if front==self.game.pid else None
                self.mode.tick(target,self.use_borderless,now)
                if self.host and not self.mode.desktop.owned(self.host):
                    self.host=None
                    self.embedded=False
                if self.host and target==self.host:
                    actual=win.screen(self.host)
                    if actual and actual!=getattr(self,'last_box',None):
                        self.last_box=actual
                        self.geometry()
            if front==self.game.pid:
                self.show_hud()
                handle=win.game_window(front)
                if not (self.menu and self.medal_active and self.attach_ready and self.host
                        and self.mode.desktop.owned(self.host) and self.copies.views):
                    self.settle_window(handle,now)
                if self.host and not self.embedded and not self.menu and now-getattr(self,'placed',0)>.25:
                    self.placed=now
                    self.geometry()
            elif self.medal_active and self.menu and front==os.getpid() and self.host and not self.attach_ready:
                if self.mode.desktop.owned(self.host):
                    self.settle_window(self.host,now)
            active=front in (self.game.pid,os.getpid())
            # Windows can return no foreground PID briefly between Tk and TMUF.
            # Never grant hotkey or keyboard access during this display-only grace period.
            if active:
                self.hud_until=now+.20
            elif front:
                self.hud_until=0
            hud_active=active or (not front and now<getattr(self,'hud_until',0))
            restore=bool(key(0x11)&0x8000 and key(0x79)&0x8000)
            if restore and not self.restore_held and active and not self.juking:
                self.restore_visibility(reset=bool(key(0x10)&0x8000))
            self.restore_held=restore
            down=bool(key(0x72)&0x8000)
            if down and not self.held and not self.juking and front in (self.game.pid,os.getpid()):
                self.toggle(keyboard=bool(key(0x10)&0x8000))
            self.held=down
            self.confirm_queue(now)
            # Restore the HUD first, independently of whether F3 is mapped.
            self.sync_visibility(front,now)
            self.f=self.game.frame()
            if self.f is None and self.ledger.key and now-getattr(self,'lastvalid',0)<.18:
                # A single failed read should never end a linked visit or add time.
                self.ledger.previous=None
                self.root.after(20,self.tick)
                return
            if self.f:
                self.lastvalid=now
        else:
            t=int((now-self.began)*1000)
            ms=t%17000-3000
            self.f=Frame((1,1),'Kackiest Kacky #41',ms,max(0,ms//3500),600000-t,True,3,6320,
                inputs=input_panel.demo(t))
        l=self.ledger
        epoch=l.epoch
        l.restarts=self.cfg['restarts']
        l.step(self.f,now)
        if l.epoch!=epoch:
            self.replay=self.image=self.notice=''
            if self.f:
                if DEMO:
                    self.bind(l.epoch,'DemoMap')
                if self.cfg['autoKK'] and kk_number(self.f.name) and self.cfg['pid'] not in self.profile:
                    self.loadkk()
        self.poll()
        self.check_map(now)
        if self.game and trace.enabled:
            try:
                box=win.screen(self.host) if self.host and now>=self.samples.next_window else None
                if now>=self.samples.next_window:
                    trace.change('hud_window',mapped=bool(self.root.winfo_ismapped()),
                                 state=self.root.state(),menu=bool(self.menu),recovery=self.recover)
                self.samples.update(self,now,front==self.game.pid,box)
            except Exception as exc:
                trace.error('sample',exc)
                trace.failed=True
                trace.enabled=False
        if self.menu and not DEMO and now>=self.next_save:
            self.next_save=now+.4
            self.save()
        if now-self.last>1:
            l.flush()
            if self.cloud and self.cloud.tick(now) and (self.map_window or (self.menu and self.onmaps)):
                self.maps.refresh(True)
            self.last=now
        app=self.cfg['app']
        self.presence.want=(app,activity(self.f.name,l.active,self.f.left,self.image,time.time())
                            if app and self.f and l.uid and not DEMO else None)
        self.keys_panel.update(DEMO or hud_active,self.f)
        if now-getattr(self,'painted',0)>.025:
            self.paint()
            if self.medal_active:
                self.copies.sync(self,hud_active)
                trace.change('medal_state',menu=bool(self.menu),game_focus=front==self.game.pid,
                             ready=self.attach_ready,active=hud_active,views=sorted(self.copies.views))
            self.painted=now
        self.root.after(20,self.tick)

    def paint(self):
        if self.stats_height()!=self.stats_size or self.dock_scale!=self.input_scale():
            self.geometry()
        f,l,s,cvs=self.f,self.ledger,self.s,self.canvas
        colors=self.cfg['colors']
        BG,PANEL,WHITE,MINT,MUTED,GOLD=(colors[k] for k in ('background','panel','text','accent','muted','warning'))
        if self.canvas_bg!=BG:
            cvs.configure(bg=BG)
            self.canvas_bg=BG
        cvs.delete('all')
        if self.medal_active:
            cvs=self.capture_frame=capture_panel.Frame(cvs)
        def rect(x,y,r,b,col):
            cvs.create_rectangle(x*s,y*s,r*s,b*s,fill=col,outline='')
        def put(x,y,txt,size=12,col=WHITE,anchor='w',face='Segoe UI'):
            return cvs.create_text(x*s,y*s,text=txt,anchor=anchor,fill=col,font=(face,-round(size*s),'bold'))
        if self.cfg['showstats']:
            rect(0,0,4,self.stats_size,MINT if l.uid else GOLD)
            name=clean(f.name) if f else 'Waiting for a race'
            title=put(16,19,name,15)
            remaining=duration(f.left) if f and f.left>0 else ''
            title_limit=(166 if remaining else 242)*s
            while len(name)>1 and cvs.bbox(title)[2]>title_limit:
                name=name[:-1]
                cvs.itemconfigure(title,text=name+'…')
            phase='MENU' if not f else 'PAUSED' if not f.drive else 'START' if f.clock<0 else 'LIVE'
            if remaining:
                put(249,19,remaining,11,MUTED,'e','Consolas')
            put(320,19,phase,11,MINT if phase=='LIVE' else GOLD,'e')
            rect(14,37,322,104,PANEL)
            for x,label,vals in [(24,'SESSION',l.session_values()),(181,'TOTAL ~' if l.estimated else 'TOTAL',l.total if l.uid else None)]:
                put(x,49,label,10,MUTED)
                put(x,69,duration(vals[0]) if vals else '--:--:--',21,WHITE,'w','Consolas')
                put(x,91,f'{vals[1]:,} respawns' if vals else 'Not linked',12,MINT if vals else GOLD)
            rect(165,46,166,96,BG)
            stat=self.catalogue(self.cfg['pid']).get(l.uid,{}).get('status') if f else None
            footer='F3   /   Settings' if not f else 'F3   /   Link map GBX to save' if not l.uid else stat or 'F3   /   Settings & replays'
            if l.estimated:
                footer='Title match  /  F3 to verify with GBX'
            if time.monotonic()<self.until:
                footer=self.flash
            put(16,116,footer[:49],11,GOLD if not l.uid or time.monotonic()<self.until else MUTED)
            test=capture_panel.marker(self.test_until,time.monotonic())
            if test:
                label,progress=test
                rect(10,105,326,128,BG)
                rect(14,106,322,125,MINT)
                put(168,115,label,12,BG,'center','Consolas')
                rect(14,125,14+308*progress,128,WHITE)
        elif self.stats_size:
            test=capture_panel.marker(self.test_until,time.monotonic())
            rect(0,0,336,24,MINT if test else PANEL)
            put(168,12,test[0] if test else self.flash[:49],11,BG if test else GOLD,'center')
        if self.cfg['media']:
            track=self.music.state
            y=self.stats_size
            rect(14,y,322,y+60,PANEL)
            put(24,y+12,track.status,10,MINT if track.status=='PLAYING' else GOLD)
            for line,offset,size,color in ((track.title,30,14,WHITE),(track.artist,48,11,MUTED)):
                item=put(24,y+offset,line,size,color)
                if line and cvs.bbox(item)[2]>312*s:
                    lo,hi=0,len(line)
                    while hi-lo>1:
                        mid=(lo+hi)//2
                        cvs.itemconfigure(item,text=line[:mid]+'…')
                        if cvs.bbox(item)[2]>312*s:
                            hi=mid
                        else:
                            lo=mid
                    cvs.itemconfigure(item,text=line[:lo]+'…')
        if self.dock_scale:
            factor=self.dock_scale
            top=self.stats_size+(68 if self.cfg['media'] else 0)
            def tile(x,y,r,b,color):
                rect(168+(x-168)*factor,top+(y-156)*factor,
                     168+(r-168)*factor,top+(b-156)*factor,color)
            def label_key(x,y,text,size,color,anchor,face):
                put(168+(x-168)*factor,top+(y-156)*factor,text,size*factor,color,anchor,face)
            input_panel.draw(tile,label_key,self.keys_panel.read_sample(f),self.cfg)
        if (self.map_window or (self.menu and self.onmaps)) and time.monotonic()-getattr(self,'last_render',0)>.9:
            self.last_render=time.monotonic()
            self.maps.render()
            if self.map_window:
                self.map_window.note.config(text=self.notice or 'F3 opens settings independently')
        if self.menu:
            self.refresh_music()
            status=('Logging error   •   ' if trace.failed else '')+'Discord   '+self.presence.status+'    •    '+(self.mode.status if self.mode else 'Demo')+'\n'+self.notice
            menu.update_fields(self,l.uid,self.replay,status)

    def quit(self):
        self.copies.reset()
        self.music.set_enabled(False)
        if self.mode:
            self.mode.restore()
        self.ledger.flush()
        if self.cloud:
            self.cloud.close()
        self.save()
        self.root.destroy()

if __name__=='__main__':
    if not DEMO:
        try:
            if not api(U,'SetProcessDpiAwarenessContext',w.BOOL,P)(-4):
                U.SetProcessDPIAware()
        except AttributeError:
            U.SetProcessDPIAware()
    root=tk.Tk()
    root.tk.call("tk","scaling",96/72)
    def failure(*args):
        trace.error('hud_callback',args[1])
        with (HOME/'error.log').open('a',encoding='utf8') as log:
            traceback.print_exception(*args,file=log)
        messagebox.showerror('SplitForever',str(args[1])+'\nSee error.log in '+str(HOME))
        root.destroy()
    root.report_callback_exception=failure
    try:
        hud=Dashboard(root)
        trace.event('hud_ready',embedded_requested=hud.use_embed,borderless=hud.use_borderless,capture=hud.capture_active,medal=hud.medal_active)
        try:
            root.mainloop()
        finally:
            hud.music.set_enabled(False)
            if hud.mode:
                hud.mode.restore()
    except Exception:
        failure(*sys.exc_info())
    finally:
        trace.stop()
