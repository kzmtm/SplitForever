import palette
import capture_panel
from diagnostics import VERSION,RELEASE
from kacky_wheel import Wheel
import tkinter as tk
from browser_panel import Maps,button,BG,PANEL,WHITE,MINT,MUTED,GOLD

def medal_menu_click(h,m,event):
    # Mouse navigation can leave TMUF active. Text editing needs normal keyboard focus.
    if h.menu is not m or not h.medal_active:
        return
    import windowing as win
    entry=event.widget.winfo_class() in ('Entry','TEntry','Text','Spinbox')
    if entry:
        win.menu_focus(m,True)
        event.widget.focus_set()
        h.menu_typing=True
    elif h.menu_typing:
        h.menu_typing=False
        if win.menu_focus(m) and h.host and h.mode.desktop.owned(h.host):
            win.setfront(h.host)

def bounds(h,m):
    if h.game and h.host:
        import windowing as win
        box=win.screen(h.host)
        if box and box[2]>=480 and box[3]>=320:
            return box
    return 0,0,m.winfo_screenwidth(),m.winfo_screenheight()

def fit(box,saved):
    # Offsets follow the game window across monitors. Never save automatic clamps.
    _,_,sw,sh=box
    if not isinstance(saved,(tuple,list)) or len(saved)!=4 or not all(type(i) is int for i in saved):
        w,h=min(sw,920),min(sh,680)
        return (sw-w)//2,(sh-h)//2,w,h
    x,y,w,h=saved
    w,h=min(sw,max(500,w)),min(sh,max(350,h))
    return min(max(0,x),sw-w),min(max(0,y),sh-h),w,h

def position(m,box,rect):
    x,y,w,h=rect
    m.geometry(f'{w}x{h}+{box[0]+x}+{box[1]+y}')

def drag_bindings(h,m,handle,grip,setting='menu_rect'):
    def reset(event=None):
        h.cfg.pop(setting,None)
        box=bounds(h,m)
        position(m,box,fit(box,None))
        h.save()
    def connect(widget,resize):
        start=None
        def begin(e):
            nonlocal start
            box=bounds(h,m)
            start=(e.x_root,e.y_root,box,m.winfo_x()-box[0],m.winfo_y()-box[1],
                   m.winfo_width(),m.winfo_height())
        def move(e):
            if not start:
                return
            a,b,box,x,y,w,height=start
            dx,dy=e.x_root-a,e.y_root-b
            if resize:
                w=min(box[2]-x,w+dx)
                height=min(box[3]-y,height+dy)
            else:
                x+=dx
                y+=dy
            rect=fit(box,(x,y,w,height))
            position(m,box,rect)
            h.cfg[setting]=list(rect)
        def finish(e):
            nonlocal start
            start=None
            h.save()
        widget.bind('<ButtonPress-1>',begin)
        widget.bind('<B1-Motion>',move)
        widget.bind('<ButtonRelease-1>',finish)
    connect(handle,False)
    connect(grip,True)
    handle.bind('<Double-Button-1>',reset)
    return reset

def tab_rows(width,sizes):
    # Find the fewest balanced rows that can display every label.
    n=len(sizes)
    for rows in range(1,n+1):
        groups=[list(range(i*n//rows,(i+1)*n//rows)) for i in range(rows)]
        if all(sum(sizes[j] for j in group)<=width for group in groups):
            return groups
    return [[i] for i in range(n)]

def navigation(bar,items):
    buttons=[]
    for title,command in items:
        b=button(bar,title,command)
        b.configure(font=('Segoe UI',-14,'bold'),padx=9,pady=6,
                    activebackground=MINT,activeforeground=BG,cursor='hand2')
        buttons.append(b)
    def arrange(event):
        sizes=[b.winfo_reqwidth()+4 for b in buttons]
        groups=tab_rows(event.width,sizes)
        for row,group in enumerate(groups):
            extra=max(0,event.width-sum(sizes[i] for i in group))
            x=0
            for j,i in enumerate(group):
                width=sizes[i]+extra*(j+1)//len(group)-extra*j//len(group)
                buttons[i].place(x=x+2,y=34*row,width=width-4,height=31)
                x+=width
        height=len(groups)*34
        if bar.winfo_height()!=height:
            bar.configure(height=height)
    bar.bind('<Configure>',arrange)
    bar.buttons=buttons
    return buttons

def viewport(m):
    # Only scroll the page. Tabs and the save/resize controls stay reachable.
    frame=tk.Frame(m,bg=BG)
    frame.pack(fill='both',expand=True,pady=4)
    frame.grid_propagate(False)
    frame.columnconfigure(0,weight=1)
    frame.rowconfigure(0,weight=1)
    canvas=tk.Canvas(frame,bg=BG,highlightthickness=0,width=100,height=100)
    canvas.grid(row=0,column=0,sticky='nsew')
    vertical=tk.Scrollbar(frame,command=canvas.yview)
    horizontal=tk.Scrollbar(frame,orient='horizontal',command=canvas.xview)
    canvas.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
    last=None
    def layout(event=None):
        nonlocal last
        if not canvas.find_all():
            return
        view=canvas.find_all()[0]
        page=canvas.nametowidget(canvas.itemcget(view,'window'))
        w,h=page.winfo_reqwidth(),page.winfo_reqheight()
        sw,sh=frame.winfo_width(),frame.winfo_height()
        key=(view,w,h,sw,sh)
        if key==last:
            return
        last=key
        vx,vy=vertical.winfo_reqwidth(),horizontal.winfo_reqheight()
        need_y=h>sh
        need_x=w>sw-(vx if need_y else 0)
        need_y=h>sh-(vy if need_x else 0)
        need_x=w>sw-(vx if need_y else 0)
        if need_y:
            vertical.grid(row=0,column=1,sticky='ns')
        else:
            vertical.grid_remove()
        if need_x:
            horizontal.grid(row=1,column=0,sticky='ew')
        else:
            horizontal.grid_remove()
        w=max(w,sw-(vx if need_y else 0))
        h=max(h,sh-(vy if need_x else 0))
        canvas.itemconfigure(view,width=0 if need_x else w,height=0 if need_y else h)
        canvas.configure(scrollregion=(0,0,w,h))
    frame.bind('<Configure>',layout)
    canvas.bind('<<FitPage>>',layout)
    observed=set()
    def show(page):
        if page not in observed:
            observed.add(page)
            page.bind('<Configure>',layout,add='+')
            # A filter expanding inside a fixed-size page may not resize the page.
            for child in page.winfo_children():
                child.bind('<Configure>',layout,add='+')
        canvas.delete('all')
        canvas.create_window(0,0,anchor='nw',window=page)
        canvas.xview_moveto(0)
        canvas.yview_moveto(0)
        canvas.after_idle(layout)
    def scroll(event):
        if event.widget.winfo_class() in ('Canvas','Scale','Listbox') and event.widget!=canvas:
            return
        method=canvas.xview_scroll if event.state & 1 else canvas.yview_scroll
        method(-1 if event.delta>0 else 1,'units')
    m.bind('<MouseWheel>',scroll)
    return canvas,show

def place_menu(h,m):
    # Keep the settings window on the desktop even when the HUD is a game child.
    # Finish sizing it before mapping it so it appears once at the right location.
    box=bounds(h,m)
    if h.game and h.host:
        import windowing as win
    rect=m.f3_rect() if 'f3_rect' in vars(m) else fit(box,getattr(h,'cfg',{}).get('menu_rect'))
    passive=bool(h.game and h.host and getattr(h,'medal_active',False) and not getattr(h,'keyboard_menu',False))
    if passive:
        m.withdraw()
    position(m,box,rect)
    m.update_idletasks()
    if passive:
        win.menu_focus(m)
    m.deiconify()
    if passive and win.menu_focus(m):
        h.menu_typing=False
        if 'medal_binding' not in vars(m):
            m.medal_binding=m.bind('<ButtonPress-1>',lambda event:medal_menu_click(h,m,event),add='+')
        if win.focused()!=h.game.pid and h.mode.desktop.owned(h.host):
            import os
            if win.focused()==os.getpid():
                win.setfront(h.host)
    else:
        m.lift()
        m.focus_set()

def menu_visibility(h,active,now):
    # Ignore momentary foreground gaps when Windows switches between TMUF and Tk.
    if active:
        h.menu_away=None
        if h.menu_hidden:
            h.menu_hidden=False
            h.menu.deiconify()
    elif h.menu_away is None:
        h.menu_away=now
    elif not h.menu_hidden and now-h.menu_away>=.2:
        h.menu_hidden=True
        h.menu.withdraw()

def update_fields(h,uid,replay,status):
    if 'profile_status' in vars(h):
        pid=h.player()
        text=h.profile_messages.get(pid,'Enter your numeric Hunting ID and click Load stats.')
        if text!=h.last_profile_text:
            h.profile_status.config(text=text)
            h.last_profile_text=text
    values=(uid,bool(replay),status)
    old=h.menu_values
    if old==values:
        return
    if old is None or old[0]!=uid:
        h.maplabel.config(text='UID   '+(uid or 'Waiting for map identification'))
    if old is None or old[1]!=bool(replay):
        h.replaybtn.config(state='normal' if replay else 'disabled')
    if old is None or old[2]!=status:
        h.status.config(text=status)
    h.menu_values=values

def open_menu(h):
    m=h.menu=tk.Toplevel(h.root)
    m.withdraw()
    h.menu_values=h.menu_away=None
    h.menu_hidden=False
    m.overrideredirect(True)
    m.configure(bg=BG,padx=14,pady=10)
    m.attributes('-topmost',True)
    m.protocol('WM_DELETE_WINDOW',h.apply)
    m.bind('<Escape>',lambda e:h.apply())
    title_row=tk.Frame(m,bg=BG)

    handle=tk.Label(title_row,text='⠿   SPLITFOREVER   /   '+RELEASE+'     ·     Drag to move',fg=MINT,bg=BG,
                    anchor='w',font=('Segoe UI',-15,'bold'),cursor='fleur')
    strip=tk.Frame(m,bg=BG)
    strip.pack(fill='x')
    switch=button(strip,'Window',lambda:change_mode())
    switch.configure(fg=MINT,font=('Segoe UI',-13,'bold'),pady=5,padx=7)
    switch.pack(side='right',padx=(5,0),anchor='n')
    bar=tk.Frame(strip,bg=BG,height=34)
    bar.pack(fill='x',expand=True)
    bottom=tk.Frame(m,bg=BG)
    bottom.pack(side='bottom',fill='x')
    grip=tk.Canvas(bottom,width=26,height=30,bg=BG,highlightthickness=0,cursor='bottom_right_corner')
    grip.pack(side='right',padx=(6,0))
    for i in (6,12,18):
        grip.create_line(23-i,26,23,26-i,fill=MINT,width=2)
    reset=drag_bindings(h,m,handle,grip)
    center=button(title_row,'Reset window',reset)
    center.configure(font=('Segoe UI',-12,'bold'),pady=3)
    center.pack(side='right')
    handle.pack(side='left',fill='x',expand=True)
    def footer(label,fn):
        b=button(bottom,label,fn)
        b.configure(font=('Segoe UI',-13,'bold'),padx=6)
        b.pack(side='right',padx=2)
        return b
    footer('Save & close   F3',h.apply)
    footer('Show both panels',h.show_panels)
    def toggle_inputs():
        h.toggle_inputs()
        dock.config(text=dock_text())
    def dock_text():
        return 'Separate inputs' if h.cfg.get('dock_inputs') and h.cfg['showkeys'] else 'Dock inputs'
    dock=footer(dock_text(),toggle_inputs)
    h.status=tk.Label(m,fg=MINT,bg=BG,anchor='w',font=('Segoe UI',-12))
    h.status.pack(side='bottom',fill='x')
    body,show=viewport(m)
    settings=tk.Frame(body,bg=BG)
    tracks=tk.Frame(body,bg=BG)
    def row():
        f=tk.Frame(settings,bg=BG)
        f.pack(fill='x',pady=2)
        return f
    def label(text):
        v=tk.Label(settings,text=text,anchor='w',bg=BG,fg=MUTED,font=('Segoe UI',10))
        v.pack(fill='x',pady=1)
        return v
    h.checks={}
    h.checks['borderless']=tk.BooleanVar(value=h.cfg['borderless'])
    tk.Checkbutton(settings,text='Borderless fullscreen on launch     •     Ctrl + F11 to toggle',variable=h.checks['borderless'],
                   bg=BG,fg=MINT,activebackground=BG,activeforeground=WHITE,selectcolor=PANEL,
                   anchor='w',font=('Segoe UI',10,'bold')).pack(fill='x')
    def scale(v):
        h.cfg['scale']=int(v)
        h.geometry()
    slider=h.stats_slider=tk.Scale(settings,from_=70,to=185,orient='horizontal',resolution=5,command=scale,
                    bg=BG,fg=WHITE,troughcolor=PANEL,highlightthickness=0)
    slider.set(h.cfg['scale'])
    slider.pack(fill='x')
    h.maplabel=label('')
    h.maplabel.configure(fg=GOLD)
    r=row()
    def add(text,fn):
        b=button(r,text,fn)
        b.pack(side='left',padx=2,fill='x',expand=True)
        return b
    add('Select GBX',h.choose)
    add('Link Kacky UID',h.link_kacky)
    add('Find on TMX',h.lookup)
    h.replaybtn=add('TMX replays',lambda:h.replay and __import__('webbrowser').open(h.replay))
    add('3D viewer',lambda:__import__('webbrowser').open('https://3d.gbx.tools/view/replay'))
    h.inputs={}
    def field(k,txt,width):
        tk.Label(r,text=txt,fg=WHITE,bg=BG,font=('Segoe UI',10)).pack(side='left',padx=5)
        ent=tk.Entry(r,bg=PANEL,fg=MINT,insertbackground=WHITE,relief='flat',font=('Consolas',11),width=width)
        ent.private_capture=k in ('pid','app')
        ent.insert(0,h.cfg[k])
        ent.pack(side='left',fill='x',expand=True,ipady=4)
        h.inputs[k]=ent
    r=row()
    field('pid','Kacky player ID',10)
    add('Load stats',h.loadkk)
    add('Open profile',h.openkk)
    h.profile_status=label('')
    h.last_profile_text=None
    import cloud_sync
    r=row()
    field('app','Discord application ID',20)
    tk.Label(r,text='Blank disables sharing',bg=BG,fg=MUTED).pack(side='right',padx=5)
    r=row()
    for k,txt in [('left','Left'),('right','Right'),('gas','Gas'),('brake','Brake')]:
        field(k,txt,5)
    h.checks['keylabels']=tk.BooleanVar(value=h.cfg.get('keylabels',False))
    tk.Checkbutton(r,text='Key labels',variable=h.checks['keylabels'],bg=BG,fg=WHITE,
                   selectcolor=PANEL,activebackground=BG,activeforeground=MINT).pack(side='left')
    def cycle_mode():
        modes=('Auto','Keyboard','Smooth','Stick')
        current=h.cfg.get('steering','Auto')
        h.cfg['steering']=modes[(modes.index(current)+1)%len(modes)] if current in modes else 'Auto'
        mode_btn.config(text='Steering · '+h.cfg['steering'])
    mode_btn=button(r,'Steering · '+h.cfg['steering'],cycle_mode)
    mode_btn.config(width=18,padx=2,pady=3)
    mode_btn.pack(side='left',padx=3)
    for pairs in [
        [('showkeys','Display inputs'),('embed','Embed in TMUF window (restart HUD)')],
        [('tmx','Auto-lookup current UID on TMX'),('autoKK','Refresh profile on Kacky maps')],
        [('restarts','Include full restarts'),('oneclick','Click map name to request queue')],
        [('send','Send chat commands (Space)'),('autoqueue','Auto-send verified /jukebox row')]]:
        r=row()
        for k,txt in pairs:
            v=h.checks[k]=tk.BooleanVar(value=h.cfg[k])
            tk.Checkbutton(r,text=txt,variable=v,bg=BG,fg=WHITE,selectcolor=PANEL,anchor='w',
                           activebackground=BG,activeforeground=MINT,width=36).pack(side='left')
    def refresh_inputs(*args):
        h.cfg['showkeys']=bool(h.checks['showkeys'].get())
        dock.config(text=dock_text())
    h.checks['showkeys'].trace_add('write',refresh_inputs)
    r=row()
    h.checks['diagnostics']=tk.BooleanVar(value=h.cfg['diagnostics'])
    tk.Checkbutton(r,text='Diagnostics',variable=h.checks['diagnostics'],bg=BG,fg=MUTED,selectcolor=PANEL).pack(side='left')
    h.checks['autoLink']=tk.BooleanVar(value=h.cfg.get('autoLink',True))
    tk.Checkbutton(r,text='Auto-link maps',variable=h.checks['autoLink'],bg=BG,fg=WHITE,selectcolor=PANEL).pack(side='left')
    add('Export log',h.export_log)
    add('Close HUD',h.quit)
    colors=palette.build(tk,h,body,lambda:tab(False))
    layout=tk.Frame(body,bg=BG)
    def note(text,color=MUTED):
        tk.Label(layout,text=text,anchor='w',justify='left',wraplength=635,bg=BG,fg=color,
                 font=('Segoe UI',10)).pack(fill='x',pady=3)
    note('Use Dock inputs to draw keys below the stats and music, or Separate inputs to drag them independently.',MINT)
    h.checks['showstats']=tk.BooleanVar(value=h.cfg['showstats'])
    def visibility():
        for k in ('showstats','showkeys'):
            h.cfg[k]=bool(h.checks[k].get())
        h.geometry()
    for k,title in [('showstats','Playtime and race stats'),('showkeys','Display inputs')]:
        tk.Checkbutton(layout,text=title,variable=h.checks[k],command=visibility,
                       bg=BG,fg=WHITE,selectcolor=PANEL,anchor='w',activebackground=BG,
                       activeforeground=MINT).pack(fill='x')
    def keysize(value):
        h.cfg['keyscale']=int(value)
    size=h.keys_slider=tk.Scale(layout,label='Input size (%)',from_=50,to=250,resolution=5,orient='horizontal',
                  command=keysize,bg=BG,fg=WHITE,troughcolor=PANEL,highlightthickness=0)
    size.set(h.cfg['keyscale'])
    size.pack(fill='x')
    def reset_inputs():
        h.cfg.update(keyx=None,keyy=None,keyscale=100)
        size.set(100)
    button(layout,'Reset to bottom right',reset_inputs).pack(anchor='w',pady=4)
    note('Gas and brake source',MINT)
    source=tk.StringVar(value=h.cfg['pedals'])
    h.checks['pedals']=source
    options=tk.Frame(layout,bg=BG)
    options.pack(fill='x')
    for choice in ('Auto','Keyboard','Game','Triggers'):
        tk.Radiobutton(options,text=choice,value=choice,variable=source,bg=BG,fg=WHITE,
                       selectcolor=PANEL,activebackground=BG,activeforeground=MINT).pack(side='left',padx=5)
    note('Auto combines TMUF actions and the Gas / Brake keys in Settings. Use ↑ and ↓ or single letters like W and S. Keyboard uses only those keys. Game uses only TMUF data.')
    note('Triggers uses RT and LT. Set Steering in Settings to Auto for arrows and game inputs, Keyboard for keys only, Smooth for the game axis or Stick for XInput.')
    note('Save and close F3 before testing the keys in a race.',GOLD)
    def build_tracks():
        for child in tracks.winfo_children():
            child.destroy()
        if h.map_window:
            tk.Label(tracks,text='Kacky maps is in its own window',font=('Segoe UI',13,'bold'),
                     bg=BG,fg=MINT).pack(pady=18)
            button(tracks,'Bring to front',lambda:h.map_window.lift()).pack(pady=4)
            button(tracks,'Dock here',lambda:dock_maps(h)).pack(pady=4)
        else:
            row=tk.Frame(tracks,bg=BG)
            row.pack(fill='x',pady=(0,5))
            button(row,'↗  Eject maps',lambda:eject_maps(h)).pack(side='right')
            tk.Label(row,text='KACKY MAPS',fg=MINT,bg=BG,font=('Segoe UI',-13,'bold')).pack(side='left')
            mount_maps(h,tracks,body)
        body.after_idle(body.event_generate,'<<FitPage>>')
    m.build_tracks=build_tracks
    build_tracks()
    music=tk.Frame(body,bg=BG)
    h.checks['media']=tk.BooleanVar(value=h.cfg['media'])
    def enable():
        h.cfg['media']=bool(h.checks['media'].get())
        h.music.set_enabled(h.cfg['media'])
        h.geometry()
        refresh()
    tk.Checkbutton(music,text='Show music and video on the HUD',variable=h.checks['media'],
                   command=enable,bg=BG,fg=MINT,activeforeground=WHITE,activebackground=BG,
                   selectcolor=PANEL,font=('Segoe UI',11,'bold')).pack(anchor='w',pady=12)
    card=tk.Frame(music,bg=PANEL,padx=18,pady=16)
    card.pack(fill='x')
    def line(size,color):
        widget=tk.Label(card,anchor='w',justify='left',bg=PANEL,fg=color,wraplength=610,font=('Segoe UI',size,'bold'))
        widget.pack(fill='x',pady=2)
        return widget
    status,title,artist=line(10,MINT),line(15,WHITE),line(11,MUTED)
    controls=tk.Frame(music,bg=BG)
    controls.pack(pady=15)
    shown=None
    def control(text,key):
        widget=button(controls,text,lambda:h.music.command(key,shown))
        widget.configure(width=13,disabledforeground='#778797')
        widget.pack(side='left',padx=5)
        return widget
    prev=control('Previous','prev')
    toggle=control('Play / Pause','toggle')
    nxt=control('Next','next')
    def refresh():
        nonlocal shown
        track=h.music.state
        if shown==track:
            return
        shown=track
        status.config(text=track.status)
        title.config(text=track.title[:110]+('…' if len(track.title)>110 else ''))
        artist.config(text=track.artist[:90])
        toggle.config(text={'pause':'Pause','play':'Play'}.get(track.action,'Play / Pause'))
        for widget,allowed in ((prev,track.previous),(toggle,track.action),(nxt,track.next)):
            widget.config(state='normal' if allowed else 'disabled')
    h.refresh_music=refresh
    refresh()
    for text in ('Uses the current Windows media session. Available buttons depend on the player.',
                 'Viewers can see titles on the HUD. SplitForever keeps them out of Discord and logs.',
                 'First use  •  Close the HUD, select Music support in Setup.cmd and relaunch the updated HUD.'):
        tk.Label(music,text=text,bg=BG,fg=MUTED,font=('Segoe UI',10)).pack(pady=2)
    capture=capture_panel.build(tk,h,body)
    wheel=tk.Frame(body,bg=BG)
    h.wheel=Wheel(h,wheel)
    cloud=tk.Frame(body,bg=BG)
    pages={False:settings,'layout':layout,'colors':colors,True:tracks,'wheel':wheel,
           'music':music,'capture':capture,'cloud':cloud}
    titles=['Settings','Layout & inputs','Colors','Kacky maps','Wheel','Music','Capture','Cloud']
    m.top_mode=bool(h.cfg.get('top_menu',True))
    m.current_page=None
    m.pinned=False
    m.hover_job=None
    m.leave_job=None
    def rect():
        box=bounds(h,m)
        if not m.top_mode:
            return fit(box,h.cfg.get('menu_rect'))
        w=min(box[2],1060)
        sizes=[b.winfo_reqwidth()+4 for b in buttons]
        rows=len(tab_rows(w-28-switch.winfo_reqwidth()-5,sizes))
        height=20+34*rows
        if m.current_page is not None:
            height+=min(610,max(220,pages[m.current_page].winfo_reqheight()+100))
        return (box[2]-w)//2,0,w,min(box[3],height)
    m.f3_rect=rect
    m.recordable_f3=True
    def size():
        position(m,bounds(h,m),rect())
    def cancel(which):
        job=getattr(m,which)
        if job:
            m.after_cancel(job)
            setattr(m,which,None)
    def tab(key,pin=True):
        cancel('hover_job')
        cancel('leave_job')
        if not m.top_mode and key is None:
            key=False
        if m.current_page=='wheel' and key!='wheel':
            h.wheel.cancel()
        same=m.current_page==key
        m.current_page=key
        m.pinned=pin and key is not None
        h.onwheel=key=='wheel'
        h.onmaps=key is True
        for k,b in zip(pages,buttons):
            b.configure(bg=MINT if key==k else PANEL,fg=BG if key==k else WHITE)
        if key is not None and not same:
            if key=='cloud' and not cloud.winfo_children():
                cloud_sync.panel(h,cloud)
            show(pages[key])
            if key=='capture':
                h.refresh_capture()
            if h.onwheel or (h.onmaps and not h.map_window):
                if h.onmaps:
                    h.load_inventory()
                    h.maps.refresh(True)
                if h.player() and h.player() not in h.profile_messages and not h.demo:
                    h.loadkk()
                if h.onwheel:
                    h.wheel.refresh()
        if m.top_mode:
            size()
            m.after_idle(size)
    m.select_page=tab
    def click(key):
        tab(None if m.top_mode and m.pinned and m.current_page==key else key)
    def hover(key):
        cancel('hover_job')
        cancel('leave_job')
        if m.top_mode and not m.pinned and key!=m.current_page:
            m.hover_job=m.after(170,lambda:tab(key,False))
    def leave(event):
        if event.widget is m and m.top_mode and not m.pinned:
            cancel('leave_job')
            m.leave_job=m.after(260,lambda:tab(None,False))
    def pin(event):
        if m.top_mode and event.widget not in buttons and m.current_page is not None:
            m.pinned=True
            cancel('leave_job')
    def mode():
        if m.top_mode:
            title_row.pack_forget()
            grip.pack_forget()
        else:
            title_row.pack(before=strip,fill='x',pady=(0,6))
            grip.pack(before=bottom.winfo_children()[1],side='right',padx=(6,0))
        switch.config(text='Window' if m.top_mode else 'Top bar')
    def change_mode():
        m.top_mode=not m.top_mode
        h.cfg['top_menu']=m.top_mode
        mode()
        tab(None if m.top_mode else (m.current_page or False))
        size()
        h.save()
    buttons=navigation(bar,[(label,lambda k=k:click(k)) for label,k in zip(titles,pages)])
    for key,b in zip(pages,buttons):
        b.bind('<Enter>',lambda e,k=key:hover(k))
        b.bind('<Leave>',lambda e:cancel('hover_job'))
    m.bind('<Enter>',lambda e:cancel('leave_job'))
    m.bind('<Leave>',leave)
    body.bind('<ButtonPress-1>',pin,add='+')
    mode()
    tab(None if m.top_mode else h.onmaps)
    place_menu(h,m)
    m.bind('<ButtonPress-1>',pin,add='+')

def unmount_maps(h):
    view=h.maps
    if view.ticket:
        view.frame.after_cancel(view.ticket)
        view.ticket=None
    h.map_selection=(view.pid,view.uid,view.expanded,view.list.yview()[0])

def mount_maps(h,parent,canvas):
    inner=tk.Frame(parent,bg=BG)
    inner.pack(fill='both',expand=True)
    view=h.maps=Maps(h,inner)
    for event in ('<Map>','<Unmap>'):
        view.form.bind(event,lambda e:canvas.after_idle(canvas.event_generate,'<<FitPage>>'))
    saved=getattr(h,'map_selection',None)
    if saved and saved[0]==view.pid:
        _,uid,expanded,offset=saved
        if expanded:
            view.toggle_filters()
        if any(row['uid']==uid for row in view.rows):
            view.show(uid)
        inner.after_idle(view.list.yview_moveto,offset)

def eject_maps(h):
    if h.map_window:
        h.map_window.lift()
        return
    unmount_maps(h)
    w=h.map_window=tk.Toplevel(h.root)
    w.withdraw()
    w.overrideredirect(True)
    w.configure(bg=BG,padx=10,pady=8)
    w.attributes('-topmost',True)
    title=tk.Frame(w,bg=BG)
    title.pack(fill='x')
    button(title,'Close',lambda:dock_maps(h,False)).pack(side='right')
    button(title,'Dock in F3',lambda:dock_maps(h)).pack(side='right',padx=5)
    handle=tk.Label(title,text='⠿   KACKY MAPS    ·    Drag to move',fg=MINT,bg=BG,
                    font=('Segoe UI',-14,'bold'),anchor='w',cursor='fleur')
    handle.pack(side='left',fill='x',expand=True)
    footer=tk.Frame(w,bg=BG)
    footer.pack(side='bottom',fill='x')
    grip=tk.Canvas(footer,width=26,height=28,highlightthickness=0,bg=BG,cursor='bottom_right_corner')
    grip.pack(side='right')
    for i in (6,12,18):
        grip.create_line(23-i,26,23,26-i,fill=MINT,width=2)
    w.note=tk.Label(footer,text='F3 opens settings independently',bg=BG,fg=MUTED,anchor='w')
    w.note.pack(fill='x',expand=True)
    drag_bindings(h,w,handle,grip,'maps_rect')
    canvas,show=viewport(w)
    page=tk.Frame(canvas,bg=BG)
    mount_maps(h,page,canvas)
    show(page)
    box=bounds(h,w)
    default=((box[2]-920)//2,max(80,(box[3]-600)//2),920,min(600,box[3]-80))
    position(w,box,fit(box,h.cfg.get('maps_rect',default)))
    w.protocol('WM_DELETE_WINDOW',lambda:dock_maps(h,False))
    w.bind('<Escape>',lambda e:dock_maps(h,False))
    h.menu.build_tracks()
    h.menu.select_page(None)
    w.update_idletasks()
    w.deiconify()
    w.lift()
    w.focus_set()

def dock_maps(h,reopen=True):
    if not h.map_window:
        return
    unmount_maps(h)
    h.map_window.destroy()
    h.map_window=None
    if h.menu:
        h.menu.build_tracks()
    elif reopen:
        h.toggle()
    if h.menu:
        if reopen:
            h.menu.select_page(True)
            h.menu.lift()
        elif h.menu.current_page is True:
            h.menu.select_page(None)
    h.save()
