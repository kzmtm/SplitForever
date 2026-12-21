"""User-selectable racing colors, independent of menu contrast."""
import re
from browser_panel import BG,PANEL,MINT,MUTED,WHITE,GOLD,button

DEFAULTS=dict(gas=MINT,brake=MINT,left=MINT,right=MINT,idle='#929b98',ink='#0e1d24',
              background=BG,panel=PANEL,text=WHITE,accent=MINT,muted=MUTED,warning=GOLD)
NAMES=('Gas','Brake','Left','Right','Idle keys','Key text',
       'Background','Stat cards','Main text','Accent','Small text','Alerts')

def parse(value):
    match=re.fullmatch(r'#?([A-Fa-f0-9]{6})',str(value).strip())
    return '#'+match[1].lower() if match else None

def load(saved):
    if not isinstance(saved,dict):
        saved={}
    return {k:parse(saved.get(k)) or v for k,v in DEFAULTS.items()}

def contrast(hexcode):
    r,g,b=bytes.fromhex(hexcode[1:])
    return '#101923' if 299*r+587*g+114*b>145000 else '#ffffff'

def build(tk,h,parent,back):
    page=tk.Frame(parent,bg=BG)
    bar=tk.Frame(page,bg=BG)
    bar.pack(fill='x')
    button(bar,'← Settings',back).pack(side='left')
    tk.Label(bar,text='HUD COLORS',fg=MINT,bg=BG,font=('Segoe UI',12,'bold')).pack(side='left',padx=15)
    colors=h.cfg['colors']
    initial=colors.copy()
    swatches={}
    preview=tk.Canvas(page,width=646,height=85,bg=BG,highlightthickness=0)
    preview.pack(pady=8)
    selected=['gas']
    code=tk.StringVar(value=colors['gas'])
    def refresh():
        for key,w in swatches.items():
            w.configure(bg=colors[key],fg=contrast(colors[key]),relief='sunken' if selected[0]==key else 'flat')
        c=preview
        c.delete('all')
        c.configure(bg=colors['background'])
        c.create_rectangle(12,8,306,77,fill=colors['panel'],outline='')
        for i,(txt,k,size) in enumerate([('SESSION','muted',9),('00:24:31','text',16),('18 respawns','accent',10)]):
            c.create_text(26,21+21*i,text=txt,anchor='w',fill=colors[k],font=('Segoe UI',size,'bold'))
        c.create_text(252,42,text='START',fill=colors['warning'],font=('Segoe UI',10,'bold'))
        for i,(key,label) in enumerate(zip(('gas','brake','left','right','idle'),('↑','↓','←','→','—'))):
            x=336+i*60
            c.create_rectangle(x,17,x+50,68,fill=colors[key],outline='')
            c.create_text(x+25,42,text=label,font=('Segoe UI',15,'bold'),fill=colors['ink'])
        code.set(colors[selected[0]])
        status.config(text='Editing '+dict(zip(DEFAULTS,NAMES))[selected[0]])
    def select(key):
        selected[0]=key
        refresh()
    def apply_color(value):
        color=parse(value)
        if not color:
            status.config(text='Use six hex digits, like #34D399')
            return
        colors[selected[0]]=color
        refresh()
    def picker():
        from tkinter.colorchooser import askcolor
        value=askcolor(color=colors[selected[0]],parent=h.menu,title='Choose HUD color')[1]
        if value:
            apply_color(value)
    def restore(values):
        colors.update(values)
        refresh()
    button(bar,'Defaults',lambda:restore(DEFAULTS)).pack(side='right')
    button(bar,'Undo changes',lambda:restore(initial)).pack(side='right',padx=6)
    grid=tk.Frame(page,bg=BG)
    grid.pack(fill='x')
    for i,(key,name) in enumerate(zip(DEFAULTS,NAMES)):
        w=button(grid,name,lambda k=key:select(k))
        w.configure(bd=1,pady=5)
        w.grid(row=i//4,column=i%4,sticky='ew',padx=3,pady=3)
        grid.columnconfigure(i%4,weight=1,uniform='color')
        swatches[key]=w
    actions=tk.Frame(page,bg=BG)
    actions.pack(fill='x',pady=10)
    status=tk.Label(actions,bg=BG,fg=WHITE,anchor='w',font=('Segoe UI',10))
    status.pack(side='left',expand=True,fill='x')
    box=tk.Entry(actions,textvariable=code,width=10,bg=PANEL,fg=WHITE,insertbackground=WHITE,
                 relief='flat',font=('Consolas',12))
    box.pack(side='left',ipady=5)
    box.bind('<Return>',lambda e:apply_color(code.get()))
    button(actions,'Apply hex',lambda:apply_color(code.get())).pack(side='left',padx=6)
    button(actions,'Pick color…',picker).pack(side='left')
    tk.Label(page,text='Select a swatch, then pick a color or apply a hex code. F3 saves your palette.',
             bg=BG,fg=MUTED,font=('Segoe UI',10)).pack(anchor='w')
    refresh()
    return page
