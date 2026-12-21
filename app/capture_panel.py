"""Local display settings only. No access to captured video or recorder settings."""
import math,time
from diagnostics import trace
from browser_panel import BG,PANEL,MINT,MUTED,WHITE,GOLD,button

def layout(cfg):
    if cfg.get('medal') or cfg.get('capture'):
        return False,cfg['borderless']
    return cfg['embed'],cfg['borderless']

def marker(deadline,now):
    remaining=deadline-now
    if remaining<=0:
        return None
    return f'SPLITFOREVER   /   CLIP TEST    {min(10,math.ceil(remaining)):02d}',min(1,remaining/10)

def start_test(h):
    import time
    h.apply()
    if not h.menu:
        h.test_until=time.monotonic()+10

def test_open_menu(h):
    h.test_until=time.monotonic()+10
    h.notice='Clip marker active • leave F3 open'
    trace.event('menu_clip_test',medal=h.medal_active)

def build(tk,h,parent):
    frame=tk.Frame(parent,bg=BG)
    def line(text,color=MUTED,size=10,bold=False):
        w=tk.Label(frame,text=text,bg=BG,fg=color,anchor='w',justify='left',wraplength=647,
                   font=('Segoe UI',size,'bold' if bold else 'normal'))
        w.pack(fill='x',pady=3)
        return w
    line('Recording clips',WHITE,15,True)
    toggle=h.checks['capture']=tk.BooleanVar(value=h.cfg.get('capture',False))
    medal=h.checks['medal']=tk.BooleanVar(value=h.cfg.get('medal',False))
    status=line('',GOLD)
    def update():
        if h.demo:
            text='Preview only. Demo settings are temporary.'
        elif medal.get() and getattr(h,'forced_float',False) is True:
            text='Floating session. Use TMLoader or Direct for Medal copies.'
        elif toggle.get()!=h.capture_active or medal.get()!=h.medal_active:
            text='Save with F3 to switch capture modes. No restart required.'
        elif h.medal_active:
            text='Live HUD floating   •   '+h.copies.status+'   •   Ctrl+F10 retries'
        elif h.capture_active:
            text='Desktop preset active. Select the game monitor in your recorder.'
        else:
            text='Standard layout. Select a preset or test the current layout.'
        status.config(text=text)
    def choose(current,other):
        if current.get():
            other.set(False)
        update()
    for text,var,other in [('Medal window capture   •   Attach copies to TMUF',medal,toggle),
                           ('Desktop capture   •   Floating panels',toggle,medal)]:
        tk.Checkbutton(frame,text=text,variable=var,command=lambda v=var,o=other:choose(v,o),
                       bg=PANEL,fg=MINT,activebackground=PANEL,activeforeground=WHITE,
                       selectcolor=BG,anchor='w',padx=8,pady=5,font=('Segoe UI',11,'bold')).pack(fill='x',pady=3)
    record=h.checks['record_menu']=tk.BooleanVar(value=h.cfg.get('record_menu',True))
    def record_changed():
        h.cfg['record_menu']=bool(record.get())
        if not h.cfg['record_menu']:
            h.copies.close_menu()
        update()
    tk.Checkbutton(frame,text='Include F3 menu in Medal clips',variable=record,command=record_changed,
                   bg=PANEL,fg=WHITE,selectcolor=BG,anchor='w',padx=8,pady=5).pack(fill='x',pady=2)
    update()
    h.refresh_capture=update
    line('Medal on Windows',WHITE,11,True)
    line('Use Game Recording. In Medal Settings → Advanced, enable Force Window Capture. '
         'If needed, try Advanced Window Capture. Use borderless TMUF, then check a short clip.')
    line('F3 keeps TMUF active for Medal. If the mouse is locked, close F3 and open with Shift+F3.',GOLD)
    line('Desktop capture includes other apps. Check your clip before sharing it on Streamable.')
    row=tk.Frame(frame,bg=BG)
    row.pack(fill='x',pady=7)
    test=button(row,'Save & show 10-second test',lambda:start_test(h))
    test.config(bg=MINT,fg=BG)
    test.pack(side='left')
    button(row,'10s test with F3 open',lambda:test_open_menu(h)).pack(side='left',padx=6)
    line('Start recording first. Both tests show a marker. The open-menu test uses the active preset.')
    return frame

class Frame:
    """Remember the final visible shapes, including text clipped by the live canvas."""
    def __init__(self,canvas):
        self.canvas=canvas
        self.items=[]
        self.labels={}

    def create_rectangle(self,*coords,**options):
        self.items.append(('rectangle',coords,options))
        return self.canvas.create_rectangle(*coords,**options)

    def create_text(self,*coords,**options):
        self.items.append(('text',coords,options))
        tag=self.canvas.create_text(*coords,**options)
        self.labels[tag]=options
        return tag

    def itemconfigure(self,tag,**options):
        self.labels[tag].update(options)
        self.canvas.itemconfigure(tag,**options)

    def bbox(self,tag):
        return self.canvas.bbox(tag)


class Retained:
    """Keep Tk items alive across frames. Avoid erasing a complete capture surface."""
    def __init__(self,canvas):
        self.canvas=canvas
        self.items=[]
        self.box=None

    def present(self,frame):
        c=self.canvas
        i=0
        while i<min(len(self.items),len(frame.items)):
            tag,old=self.items[i]
            kind,coords,options=frame.items[i]
            if kind!=old[0]:
                break
            if coords!=old[1]:
                c.coords(tag,*coords)
            if options!=old[2]:
                c.itemconfigure(tag,**{k:v for k,v in options.items() if old[2].get(k)!=v})
            self.items[i]=(tag,frame.items[i])
            i+=1
        # If the stacking order changes, create the replacement before removing the old tail.
        new=[]
        for item in frame.items[i:]:
            kind,coords,options=item
            make=c.create_text if kind=='text' else c.create_rectangle
            new.append((make(*coords,**options),item))
        for tag,_ in self.items[i:]:
            c.delete(tag)
        self.items[i:]=new


class Copies:
    """Only disposable views enter the game window. Never reparent the live panels."""
    def __init__(self,tk):
        self.tk=tk
        self.views={}
        self.reset()

    def drop(self,key):
        view=self.views.pop(key,None)
        if view:
            try:
                view[0].destroy()
            except Exception:
                pass

    def reset(self):
        for key in list(self.views):
            self.drop(key)
        self.menu_at=0
        self.menu_source=None
        self.host=None
        self.refresh_at=0
        self.failed=False
        self.retry_at={}
        self.refresh_misses={}
        self.status='Waiting for a stable game window'

    def view(self,h,key,box,color):
        import windowing as win
        if key in self.views and self.views[key][2]!=color:
            self.drop(key)
        if key not in self.views:
            w=self.tk.Toplevel(h.root)
            self.views[key]=(w,None,color)
            w.withdraw()
            w.overrideredirect(True)
            w.geometry('1x1+0+0')
            w.attributes('-alpha',0.0)
            if key=='inputs':
                w.attributes('-transparentcolor',color)
            c=self.tk.Canvas(w,bg=color,highlightthickness=0)
            c.pack(fill='both',expand=True)
            if key=='F3':
                win.menu_focus(w)
            w.deiconify()
            w.update_idletasks()
            if not win.attach(w,h.host):
                raise OSError('Capture copy attachment failed')
            w.attributes('-alpha',1.0 if key in ('inputs','F3') else .94)
            h.clickthrough(True,w)
            self.views[key]=(w,Retained(c),color)
        w,c,_=self.views[key]
        if c.box!=box:
            win.position(w,h.host,*box)
            c.box=box
        return c

    def close_menu(self):
        self.drop('F3')
        self.retry_at.pop('F3',None)
        self.refresh_misses.pop('F3',None)
        self.menu_at=0
        self.menu_source=None

    def menu_view(self,h,win,now,browsing):
        m=h.menu
        if not browsing or getattr(m,'recordable_f3',False) is not True or not h.cfg.get('record_menu',True):
            self.close_menu()
            return
        if self.menu_source is not m:
            self.close_menu()
            self.menu_source=m
        if now<max(self.menu_at,self.retry_at.get('F3',0)):
            return
        self.menu_at=now+.10
        try:
            from menu_copy import Replica
            game=win.screen(h.host)
            if not game or not m.winfo_viewable():
                self.drop('F3')
                return
            box=(m.winfo_rootx()-game[0],m.winfo_rooty()-game[1],
                 m.winfo_width(),m.winfo_height())
            if min(box[2:])<2:
                self.drop('F3')
                return
            view=self.view(h,'F3',box,BG)
            if not hasattr(view,'replica'):
                view.replica=Replica(view.canvas)
            view.replica.present(m)
            self.retry_at.pop('F3',None)
        except Exception as exc:
            self.drop('F3')
            self.retry_at['F3']=now+2
            trace.error('menu_copy',exc)

    def sync(self,h,active):
        if self.host!=h.host:
            self.reset()
            self.host=h.host
        browsing=bool(h.menu and not getattr(h,'menu_hidden',False))
        if not browsing and self.menu_source is not None:
            self.close_menu()
        if not h.host or h.juking or (not active and not browsing):
            for key in list(self.views):
                self.drop(key)
            return
        if not h.attach_ready and not (browsing and self.views):
            return
        # Only the recording copies can remain alive during a menu focus gap.
        # Never poll or forward any inputs while the game loses focus.
        import windowing as win
        now=time.monotonic()
        panel=h.keys_panel
        height=h.stats_size+(68 if h.cfg['media'] else 0)+139*h.dock_scale
        targets={}
        if height:
            box=(*h.shown_xy,int(336*h.s),max(1,int(height*h.s)))
            targets['HUD']=(box,h.canvas_bg,h.capture_frame)
        else:
            self.drop('HUD')
        if panel.visible and panel.current and panel.last:
            x,y,width,height,_=panel.current
            origin=win.screen(h.host)
            if origin:
                box=(x-origin[0],y-origin[1],width,height)
                targets['inputs']=(box,panel.transparent,panel.capture_frame)
        elif not browsing or not h.cfg['showkeys'] or h.cfg.get('dock_inputs'):
            self.drop('inputs')
        for key,(box,color,frame) in targets.items():
            if now<self.retry_at.get(key,0):
                continue
            try:
                self.view(h,key,box,color).present(frame)
                self.retry_at.pop(key,None)
            except Exception as exc:
                self.drop(key)
                self.retry_at[key]=now+2
                trace.error('capture_copy',exc)
        if browsing:
            self.menu_view(h,win,now,browsing)
        if browsing and now>=self.refresh_at:
            self.refresh_at=now+.10
            # Raise F3 last, including after a failed HUD/input view is rebuilt.
            for key in sorted(self.views,key=lambda name:name=='F3'):
                widget,canvas,_=self.views[key]
                try:
                    result=win.refresh_copy(widget,h.host)
                except Exception as exc:
                    result=False
                    if not self.refresh_misses.get(key):
                        trace.error('capture_refresh',exc)
                trace.change('medal_'+key,attached=result is True,menu=True)
                self.refresh_misses[key]=0 if result else self.refresh_misses.get(key,0)+1
                # One invalid query must not destroy either panel.
                if self.refresh_misses[key]>=5:
                    self.drop(key)
                    self.refresh_misses[key]=0
                    trace.event('medal_rebuild',panel=key)
        elif not browsing:
            self.refresh_at=0
            self.refresh_misses.clear()
        previous=self.status
        self.failed=bool(self.retry_at)
        self.status='Recording copies • '+(' + '.join(self.views) or 'none')
        if self.failed:
            self.status+=' • retrying'
        if self.status!=previous and browsing and getattr(h.menu,'current_page',None)=='capture':
            h.refresh_capture()
