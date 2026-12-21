"""Moveable pedal and steering panel. Physical fallback never enters the ledger."""
import input_panel,time

KEYS={'↑':38,'↓':40,'UP':38,'DOWN':40,'←':37,'→':39,'LEFT':37,'RIGHT':39,
      'SPACE':32,'SHIFT':16,'CTRL':17,'ALT':18,'ENTER':13,'NUM0':96,'NUM1':97,
      'NUM2':98,'NUM3':99,'NUM4':100,'NUM5':101,'NUM6':102,'NUM7':103,'NUM8':104,'NUM9':105}
KEYS.update({k:ord(k) for k in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'})

def pedals(sample,cfg,pressed,triggers,active):
    mode=cfg.get('pedals','Auto')
    if not active or mode=='Game':
        return sample
    left,right,gas,brake,axis=sample or (False,False,False,False,0)
    def check(name):
        vk=KEYS.get(cfg[name].strip().upper())
        return bool(vk and pressed(vk))
    if mode=='Triggers':
        pair=triggers()
        if pair is None:
            return sample
        gas,brake=pair
    else:
        g,b=check('gas'),check('brake')
        if mode=='Keyboard':
            gas,brake=g,b
        else:
            gas,brake=gas or g,brake or b
    return left,right,gas,brake,axis

def steering(sample,cfg,pressed,stick,active):
    """Merge display-only steering after pedals. Never modify a telemetry frame."""
    mode=cfg.get('steering','Auto')
    if not active or mode=='Smooth':
        return sample
    left,right,gas,brake,axis=sample or (False,False,False,False,0)
    if mode=='Stick':
        value=stick()
        if value is None:
            return sample
        return False,False,gas,brake,value
    # Older configs used arbitrary display captions. Unrecognized captions
    # continue to use the arrow keys without overwriting the user's labels.
    lkey=KEYS.get(cfg.get('left','').strip().upper(),37)
    rkey=KEYS.get(cfg.get('right','').strip().upper(),39)
    ldown,rdown=bool(pressed(lkey)),bool(pressed(rkey))
    if mode=='Keyboard' or ldown or rdown:
        return ldown,rdown,gas,brake,0
    return sample

def stick_axis(raw):
    # Raw horizontal XInput travel, with a small neutral band for stick drift.
    if abs(raw)<=2048:
        return 0
    return round(65536*raw/(32768 if raw<0 else 32767))

def bounds(cfg,box):
    bx,by,bw,bh=box
    scale=max(.5,min(2.5,cfg['keyscale']/100))
    w,h=round(176*scale),round(139*scale)
    x=max(0,min(bw-w,cfg['keyx'] if cfg.get('keyx') is not None else bw-w-32))
    y=max(0,min(bh-h,cfg['keyy'] if cfg.get('keyy') is not None else bh-h-64))
    return bx+x,by+y,w,h,scale

class Panel:
    def __init__(self,h,tk):
        self.h=h
        self.window=w=tk.Toplevel(h.root)
        w.withdraw()
        w.overrideredirect(True)
        w.attributes('-topmost',True)
        self.attached=False
        self.attempted=None
        self.transparent=bg='#010203'
        self.canvas=tk.Canvas(w,bg=bg,highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        if not h.demo:
            w.attributes('-transparentcolor',bg)
        self.canvas.bind('<Button-1>',self.grab)
        self.canvas.bind('<B1-Motion>',self.drag)
        self.canvas.bind('<ButtonRelease-1>',lambda e:h.save())
        self.current=self.last=self.interactive=None
        self.visible=False
        self.scale=1
        self.origin=(0,0)

    def grab(self,e):
        self.origin=e.x,e.y

    def drag(self,e):
        if self.h.menu or self.h.demo:
            box=self.box()
            if box:
                self.h.cfg.update(keyx=e.x_root-self.origin[0]-box[0],
                                  keyy=e.y_root-self.origin[1]-box[1])
                self.position(box)

    def box(self):
        if self.h.demo:
            return 0,0,self.h.root.winfo_screenwidth(),self.h.root.winfo_screenheight()
        if self.h.host:
            import windowing
            return windowing.screen(self.h.host)

    def position(self,box):
        layout=bounds(self.h.cfg,box)
        if layout!=self.current:
            x,y,w,h,self.scale=layout
            if self.attached:
                import windowing
                windowing.position(self.window,self.h.host,x-box[0],y-box[1],w,h)
            else:
                if not self.h.demo and (x<0 or y<0):
                    import windowing
                    windowing.position(self.window,self.h.host,x-box[0],y-box[1],w,h)
                else:
                    self.window.geometry(f'{w}x{h}+{x}+{y}')
            self.current=layout
            self.last=None

    def hide(self):
        if self.visible:
            if self.attached:
                import windowing
                windowing.show_window(self.window.embedded_hwnd,0)
            else:
                self.window.withdraw()
            self.current=None
            self.visible=False
            self.interactive=None

    def read_sample(self,frame):
        h=self.h
        cfg=h.cfg
        editing=bool(h.menu)
        sample=frame.inputs if frame and frame.drive else None
        if not h.demo and frame and frame.drive and not editing:
            import windowing
            focused=windowing.focused()==h.game.pid
            def pressed(vk):
                return windowing.key(vk)&0x8000
            sample=pedals(sample,cfg,pressed,windowing.trigger_pair,focused)
            sample=steering(sample,cfg,pressed,windowing.stick_position,focused)
        return sample

    def update(self,active,frame):
        h=self.h
        cfg=h.cfg
        if not active or not cfg['showkeys'] or cfg.get('dock_inputs') or h.juking:
            self.hide()
            return
        box=self.box()
        if not box or min(box[2:])<100:
            self.hide()
            return
        self.position(box)
        if self.visible and not self.attached and self.window.state() in ('withdrawn','iconic'):
            self.visible=False
            self.interactive=None
        if not self.visible:
            if self.attached:
                import windowing
                windowing.show_window(self.window.embedded_hwnd,4)
            else:
                self.window.deiconify()
                self.window.update_idletasks()
            self.visible=True
            if h.menu:
                h.menu.lift()
        if (not h.demo and not h.menu and (getattr(h,'medal_active',False) or getattr(h,'capture_active',False))
                and (self.interactive is not False or time.monotonic()>=getattr(self,'pin_after',0))):
            self.pin_after=time.monotonic()+.25
            import windowing
            x,y,w,height,_=self.current
            windowing.position(self.window,h.host,x-box[0],y-box[1],w,height)
        editing=bool(h.menu)
        if self.interactive!=editing:
            h.clickthrough(not editing,self.window)
            self.interactive=editing
        sample=self.read_sample(frame)
        colors=tuple(cfg.get('colors',{}).values())
        if not h.demo and self.transparent in colors:
            self.transparent=next(f'#{i:06x}' for i in range(1,32) if f'#{i:06x}' not in colors)
            self.canvas.configure(bg=self.transparent)
            self.window.attributes('-transparentcolor',self.transparent)
        state=(sample,colors,cfg['steering'],cfg['keylabels'],cfg['gas'],cfg['brake'],cfg['left'],cfg['right'])
        if self.last==state:
            return
        self.last=state
        self.draw(self.canvas,sample)

    def draw(self,c,sample):
        s,cfg=self.scale,self.h.cfg
        c.delete('all')
        if getattr(self.h,'medal_active',False):
            from capture_panel import Frame
            c=self.capture_frame=Frame(c)
        def rect(x,y,r,b,col):
            c.create_rectangle((x-80)*s,(y-156)*s,(r-80)*s,(b-156)*s,fill=col,outline='')
        def put(x,y,text,size,col,anchor,face):
            c.create_text((x-80)*s,(y-156)*s,text=text,anchor=anchor,fill=col,
                          font=(face,-max(6,round(size*s)),'bold'))
        input_panel.draw(rect,put,sample,cfg)
