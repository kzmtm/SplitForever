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

def place_menu(h,m):
    # Keep the settings window on the desktop even when the HUD is a game child.
    # Finish sizing it before mapping it so it appears once at the right location.
    width,height=704,536
    box=None
    if h.game and h.host:
        import windowing as win
        box=win.screen(h.host)
    if box:
        x=box[0]+max(0,(box[2]-width)//2)
        y=box[1]+max(0,(box[3]-height)//2)
    else:
        x=max(0,(m.winfo_screenwidth()-width)//2)
        y=45
    passive=bool(h.game and h.host and getattr(h,'medal_active',False) and not getattr(h,'keyboard_menu',False))
    if passive:
        m.withdraw()
    m.geometry(f'{width}x{height}+{x}+{y}')
    m.update_idletasks()
    if passive:
        win.menu_focus(m)
    m.deiconify()
    if passive and win.menu_focus(m):
        h.menu_typing=False
        m.bind('<ButtonPress-1>',lambda event:medal_menu_click(h,m,event))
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
    if getattr(h,'medal_active',False):
        m.withdraw()
    h.menu_values=h.menu_away=None
    h.menu_hidden=False
    m.overrideredirect(True)
    m.configure(bg=BG,padx=14,pady=10)
    m.attributes('-topmost',True)
    m.protocol('WM_DELETE_WINDOW',h.apply)
    m.bind('<Escape>',lambda e:h.apply())
    bar=tk.Frame(m,bg=BG)
    bar.pack(fill='x')
    tk.Label(bar,text='SPLIT  /  FOREVER  '+RELEASE,fg=MINT,bg=BG,font=('Segoe UI',10,'bold')).pack(side='left',padx=6)
    bottom=tk.Frame(m,bg=BG)
    bottom.pack(side='bottom',fill='x')
    button(bottom,'Save & close   F3',h.apply).pack(side='right')
    button(bottom,'Show both panels',h.show_panels).pack(side='right',padx=5)
    def toggle_inputs():
        h.toggle_inputs()
        dock.config(text=dock_text())
    def dock_text():
        return 'Separate inputs' if h.cfg.get('dock_inputs') and h.cfg['showkeys'] else 'Dock inputs'
    dock=button(bottom,dock_text(),toggle_inputs)
    dock.pack(side='right',padx=2)
    h.status=tk.Label(bottom,fg=MINT,bg=BG,anchor='w',justify='left',wraplength=245,font=('Segoe UI',9))
    h.status.pack(fill='x',expand=True,side='left')
    settings=tk.Frame(m,bg=BG)
    tracks=tk.Frame(m,bg=BG)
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
        ent.insert(0,h.cfg[k])
        ent.pack(side='left',fill='x',expand=True,ipady=4)
        h.inputs[k]=ent
    r=row()
    field('pid','Kacky player ID',10)
    add('Load stats',h.loadkk)
    add('Open profile',h.openkk)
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
    add('Layout & inputs',lambda:tab('layout'))
    add('Colors',lambda:tab('colors'))
    colors=palette.build(tk,h,m,lambda:tab(False))
    layout=tk.Frame(m,bg=BG)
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
    h.maps=Maps(h,tracks)
    music=tk.Frame(m,bg=BG)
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
    capture=capture_panel.build(tk,h,m)
    wheel=tk.Frame(m,bg=BG)
    h.wheel=Wheel(h,wheel)
    def tab(maps):
        h.wheel.cancel()
        colors.pack_forget()
        layout.pack_forget()
        capture.pack_forget()
        wheel.pack_forget()
        h.onwheel=maps=='wheel'
        settings.pack_forget()
        tracks.pack_forget()
        music.pack_forget()
        (colors if maps=="colors" else layout if maps=="layout" else capture if maps=="capture" else wheel if h.onwheel else music if maps=='music' else tracks if maps else settings).pack(fill='both',expand=True,pady=6)
        if maps=='capture':
            h.refresh_capture()
        h.onmaps=maps is True
        if h.onwheel:
            if h.player() and not h.catalogue(h.player()) and not h.demo:
                h.loadkk()
            h.wheel.refresh()
        if h.onmaps:
            h.load_inventory()
            h.maps.refresh()
            if h.player() and not h.catalogue(h.player()) and not h.demo:
                h.loadkk()
    button(bar,'Capture',lambda:tab('capture')).pack(side='right',padx=2)
    button(bar,'Wheel',lambda:tab('wheel')).pack(side='right',padx=3)
    button(bar,'Music',lambda:tab('music')).pack(side='right',padx=3)
    button(bar,'Settings',lambda:tab(False)).pack(side='right',padx=3)
    button(bar,'Kacky maps',lambda:tab(True)).pack(side='right',padx=3)
    tab(h.onmaps)
    place_menu(h,m)
