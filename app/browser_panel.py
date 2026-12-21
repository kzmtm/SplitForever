"""F3 map browser. The UID is the row identity for every asynchronous update."""
import tkinter as tk
import webbrowser,time
import club
from core import duration
BG='#101923'
PANEL='#192837'
MINT='#56efbd'
WHITE='#f1f6ff'
MUTED='#a8bbcd'
GOLD='#ffd282'

def button(parent,text,fn):
    return tk.Button(parent,text=text,command=fn,bg=PANEL,fg=WHITE,activebackground=MINT,
                     activeforeground=BG,relief='flat',bd=0,font=('Segoe UI',10,'bold'),padx=10,pady=6)

class Maps:
    def __init__(self,hud,frame):
        self.h=hud
        self.frame=frame
        self.uid=None
        self.pid=''
        self.mode='All'
        self.only_stars=False
        self.secondary='None'
        self.sort='Edition'
        self.limits=([],{})
        self.expanded=False
        self.fields={}
        self.buttons={}
        self.ticket=None
        self.offset=0
        self.query=tk.StringVar()
        bar=tk.Frame(frame,bg=BG)
        bar.pack(fill='x',pady=(0,8))
        for name in ('All','Finned','Missing','Favorites'):
            b=button(bar,{"Missing":"Unfinned","Favorites":"★ Favorites"}.get(name,name),lambda m=name:self.select(m))
            b.pack(side='left',padx=2)
            self.buttons[name]=b
        tk.Label(bar,text='Find',bg=BG,fg=MUTED).pack(side='left',padx=6)
        entry=tk.Entry(bar,textvariable=self.query,bg=PANEL,fg=WHITE,insertbackground=WHITE,width=13,
                       font=('Segoe UI',11),relief='flat')
        entry.pack(side='left',ipady=4,fill='x',expand=True)
        button(bar,'Refresh',self.reload).pack(side='right',padx=4)
        panel=tk.Frame(frame,bg=PANEL,padx=12,pady=10,width=288,height=355)
        panel.pack(side='right',fill='y',padx=(8,0))
        panel.pack_propagate(False)
        self.title=tk.Label(panel,bg=PANEL,fg=MINT,font=('Segoe UI',12,'bold'),anchor='w')
        self.title.pack(fill='x')
        self.image=tk.Label(panel,bg=BG,fg=MUTED,font=('Segoe UI',10))
        self.image.pack(fill='x',pady=7,ipady=0)
        self.detail=tk.Label(panel,bg=PANEL,fg=WHITE,justify='left',anchor='nw',font=('Segoe UI',10))
        self.detail.pack(fill='x')
        self.action=button(panel,'Queue selected map',self.queue)
        self.action.pack(side='bottom',fill='x')
        self.action.configure(bg=MINT,fg=BG)
        self.link=button(panel,'Hunting records ↗',self.records)
        self.link.pack(side='bottom',fill='x')
        left=tk.Frame(frame,bg=BG)
        left.pack(side='left',fill='both',expand=True)
        tools=tk.Frame(left,bg=BG)
        tools.pack(fill='x',pady=(0,3))
        def sort_menu(choices,action):
            control=tk.Menubutton(tools,bg=PANEL,fg=WHITE,activebackground=MINT,
                activeforeground=BG,font=('Segoe UI',9),pady=6)
            options=tk.Menu(control,tearoff=False,bg=PANEL,fg=WHITE,activebackground=MINT,activeforeground=BG)
            control.config(menu=options)
            for sort in choices:
                options.add_command(label=sort,command=lambda s=sort:action(s))
            control.pack(side='left',fill='x',expand=True,padx=(0,2))
            return control
        self.order=sort_menu(club.SORTS,self.sort_by)
        self.tie=sort_menu(['None',*club.SORTS],self.then_by)
        self.filter_btn=button(tools,'Filters',self.toggle_filters)
        self.filter_btn.pack(side='right',padx=(4,0))
        self.form=tk.Frame(left,bg=PANEL,padx=6,pady=4)
        def line(label):
            row=tk.Frame(self.form,bg=PANEL)
            row.pack(fill='x',pady=1)
            tk.Label(row,text=label,bg=PANEL,fg=WHITE,anchor='w',width=16).pack(side='left')
            return row
        def field(row,key,width):
            v=self.fields[key]=tk.StringVar()
            entry=tk.Entry(row,textvariable=v,width=width,bg=BG,fg=MINT,insertbackground=WHITE,relief='flat')
            entry.pack(side='left',fill='x',expand=True,padx=3,ipady=2)
            entry.bind('<Return>',lambda e:self.apply_filters())
        field(line('Editions  (1, 3-5)'),'editions',14)
        head=line('Blank = any')
        for label in ('Min','Max'):
            tk.Label(head,text=label,width=6,bg=PANEL,fg=MUTED).pack(side='left',expand=True)
        for key,label in club.BOUNDS.items():
            row=line(label)
            for i in ('0','1'):
                field(row,key+i,6)
        actions=tk.Frame(self.form,bg=PANEL)
        actions.pack(fill='x',pady=(3,0))
        button(actions,'Reset all',self.reset).pack(side='left')
        apply=button(actions,'Apply',self.apply_filters)
        apply.config(bg=MINT,fg=BG)
        apply.pack(side='right')
        self.count=tk.Label(left,bg=BG,fg=MUTED,anchor='w')
        self.count.pack(fill='x')
        self.list=tk.Canvas(left,bg=BG,highlightthickness=0,width=300,height=340)
        scroll=tk.Scrollbar(left,orient='vertical',command=self.list.yview)
        scroll.pack(side='right',fill='y')
        self.list.config(yscrollcommand=scroll.set)
        self.list.pack(fill='both',expand=True)
        self.list.bind('<Motion>',self.hover)
        self.list.bind('<Button-1>',self.click)
        self.list.bind('<MouseWheel>',self.wheel)
        self.list.bind('<Configure>',lambda e:self.draw())
        self.list.configure(yscrollincrement=32)
        self.rows=[]
        saved=getattr(hud,'map_view',None)
        if isinstance(saved,dict) and saved['pid']==hud.player():
            self.mode,self.sort,self.only_stars=saved['mode'],saved['sort'],saved['stars']
            self.secondary=saved.get('secondary','None')
            self.query.set(saved['query'])
            self.limits=saved['limits']
            self.fields['editions'].set(','.join(map(str,self.limits[0])))
            for k,pair in self.limits[1].items():
                for i,n in enumerate(pair):
                    self.fields[k+str(i)].set('' if n is None else str(n))
        self.query.trace_add('write',lambda *a:self.refresh())
        self.refresh(load=False)
    def toggle_filters(self):
        self.expanded=not self.expanded
        if self.expanded:
            self.form.pack(before=self.count,fill='x')
        else:
            self.form.pack_forget()
        self.filter_label()

    def filter_label(self):
        n=len(self.limits[1])+bool(self.limits[0])
        self.filter_btn.config(text='Close' if self.expanded else f'Filters ({n})' if n else 'Filters',
                               fg=MINT if n else WHITE)

    def apply_filters(self):
        try:
            limits=club.browser_limits({k:v.get() for k,v in self.fields.items()})
        except ValueError as exc:
            self.count.config(text=str(exc),fg=GOLD)
            return
        self.limits=limits
        if 'rank' in limits[1]:
            self.mode='Finned'
        if self.expanded:
            self.toggle_filters()
        self.refresh()

    def reset(self):
        self.limits=([],{})
        for v in self.fields.values():
            v.set('')
        self.mode,self.sort,self.only_stars='All','Edition',False
        self.secondary='None'
        if self.expanded:
            self.toggle_filters()
        self.query.set('')
        self.refresh()

    def reload(self):
        self.h.load_inventory(force=True)
        if self.h.player():
            self.h.loadkk()
        self.refresh()

    def then_by(self,sort):
        self.secondary=sort if sort=='None' or club.SORTS[sort][0]!=club.SORTS[self.sort][0] else 'None'
        self.refresh()

    def sort_by(self,sort):
        if self.secondary!='None' and club.SORTS[self.secondary][0]==club.SORTS[sort][0]:
            self.secondary='None'
        self.sort=sort
        if club.SORTS[sort][0]=='rank':
            self.mode='Finned'
        self.refresh()

    def select(self,mode):
        if mode=='Favorites':
            self.only_stars=not self.only_stars
        else:
            self.mode=mode
            if mode!='Finned':
                if club.SORTS[self.sort][0]=='rank':
                    self.sort='Edition'
                self.limits[1].pop('rank',None)
                for i in ('0','1'):
                    self.fields['rank'+i].set('')
        self.refresh()

    def refresh(self,keep=False,load=True):
        self.pid=self.h.player()
        data=club.combined(self.h.public_maps,self.h.catalogue(self.pid))
        club.index_editions(self.h.public_maps,self.h.editions)
        self.stars=self.h.ledger.favorites(self.pid)
        self.h.map_view=dict(pid=self.pid,mode=self.mode,sort=self.sort,secondary=self.secondary,stars=self.only_stars,
                             query=self.query.get(),limits=self.limits)
        self.order.config(text=self.sort+' ▾')
        self.tie.config(text='Then ▾' if self.secondary=='None' else '2. '+self.secondary+' ▾',
                        fg=MUTED if self.secondary=='None' else MINT)
        self.filter_label()
        missing=tuple(e for e in self.limits[0] if e not in self.h.editions)
        if data and missing and load and not self.h.loading_editions and not self.h.demo:
            self.h.loading_editions=True
            self.h.job('editions',missing,club.edition_records)
        self.rows=[] if missing else club.browser_rows(data,self.stars,self.mode,self.query.get(),
            self.only_stars,self.limits,self.h.editions,self.sort,self.h.ledger.browser_stats(),self.secondary)
        for k,b in self.buttons.items():
            active=self.only_stars if k=='Favorites' else k==self.mode
            b.configure(bg=MINT if active else PANEL,fg=BG if active else WHITE)
        if not keep:
            self.list.yview_moveto(0)
        message=f'{len(self.rows)} / {len(data)} tracks'
        if self.h.index_busy:
            message+='   •   Loading all editions…'
        elif not data:
            message='No maps yet • Refresh with Kacky support enabled'
        elif missing:
            message=('Demo editions are 1 and 2' if self.h.demo else 'Loading edition records…'
                     if self.h.loading_editions else 'Edition unavailable • check Filters and retry')
        elif self.limits[0]:
            message+='   •   KK '+','.join(map(str,self.limits[0]))
        elif not self.rows:
            message+='   •   Filters → Reset all'
        else:
            message+='   •   '+self.h.updated.get(self.pid,'')
        self.count.config(text=message,fg=MUTED if self.rows else GOLD)
        self.draw()
        selected=self.uid if keep and any(r['uid']==self.uid for r in self.rows) else None
        self.show(selected or (self.rows[0]['uid'] if self.rows else None))

    def draw(self):
        c=self.list
        c.delete('all')
        width=max(280,c.winfo_width())
        for i,row in enumerate(self.rows):
            tag='r'+str(i)
            y=32*i
            uid=row['uid']
            c.create_rectangle(0,y,width,y+31,fill=('#264456' if uid==self.uid else PANEL if i%2==0 else '#14202d'),outline='',tags=(tag,))
            c.create_text(16,y+16,text='★' if uid in self.stars else '☆',fill=GOLD if uid in self.stars else MUTED,font=('Segoe UI Symbol',14))
            key=club.SORTS[self.sort][0]
            v=row['metrics']
            metric={'ms':duration(v['ms']),'local':str(v['local'])+' local','record':row.get('wr','—'),
                    'author':row.get('author','—')[:14],'count':str(row.get('count','—'))+' fins'}.get(key)
            if metric is None:
                metric='#'+str(v['rank']) if v['rank'] else ('Unfinned' if row['status']=='Unfinished' else 'Unknown')
            c.create_text(width-82,y+16,text=metric,anchor='e',fill=MUTED,font=('Segoe UI',9))
            edition=v['edition'] or '?'
            label=f"KK {edition}   ·   #{row['n']}"
            if self.secondary!='None' and key in ('edition','unfinished','number'):
                second=club.SORTS[self.secondary][0]
                if second=='count':
                    metric=str(row.get('count','—'))+' fins'
                elif second=='ms':
                    metric=duration(v['ms'])
                elif second=='local':
                    metric=str(v['local'])+' local'
            c.create_text(34,y+16,text=label[:24],anchor='w',fill=WHITE,font=('Segoe UI',10,'bold'))
            c.create_text(width-10,y+16,text='＋ Queue',anchor='e',fill=MINT,font=('Segoe UI',9))
        c.configure(scrollregion=(0,0,width,len(self.rows)*32))
    def wheel(self,e):
        self.list.yview_scroll(-3 if e.delta>0 else 3,'units')
        self.hover(e)
    def hover(self,e):
        i=int(self.list.canvasy(e.y)//32)
        if 0<=i<len(self.rows):
            uid=self.rows[i]['uid']
            if uid!=self.uid:
                self.show(uid)
    def click(self,e):
        i=int(self.list.canvasy(e.y)//32)
        if not 0<=i<len(self.rows):
            return
        uid=self.rows[i]['uid']
        if e.x<33:
            self.h.ledger.star(self.pid,uid)
            self.refresh(True)
        else:
            self.show(uid)
            if e.x>=self.list.winfo_width()-78 or self.h.checks['oneclick'].get():
                self.queue()
    def show(self,uid):
        if self.ticket:
            self.frame.after_cancel(self.ticket)
            self.ticket=None
        for i,r in enumerate(self.rows):
            if r['uid'] in (self.uid,uid):
                self.list.itemconfigure('r'+str(i),fill='#264456' if r['uid']==uid else PANEL if i%2==0 else '#14202d')
        self.uid=uid
        self.render()
        if uid:
            self.ticket=self.frame.after(380,lambda:self.fetch(uid))
    def fetch(self,uid):
        self.ticket=None
        if self.uid!=uid or not self.frame.winfo_ismapped() or self.h.demo:
            return
        if uid not in self.h.images and not self.h.busy_image:
            self.h.busy_image=True
            self.h.job('image',uid,club.preview)
        token=(self.pid,uid)
        if self.pid and self.row()['status']!='Unfinished' and token not in self.h.fins and not self.h.busy_fins:
            self.h.busy_fins=True
            self.h.job('visits',token,club.visits)
    def row(self):
        return next((row for row in self.rows if row['uid']==self.uid),{})
    def render(self):
        r=self.row()
        img=self.h.images.get(self.uid)
        ms,local=self.h.ledger.stats(self.uid) if r else (0,0)
        fins=0 if r.get('status')=='Unfinished' else self.h.fins.get((self.pid,self.uid))
        state=(self.pid,self.uid,dict(r),img,self.uid in self.h.images,ms//1000,local,fins)
        if getattr(self,'last_detail',None)==state:
            return
        self.last_detail=state
        self.action.configure(state='normal' if r else 'disabled')
        self.link.configure(state='normal' if r else 'disabled')
        title=r.get('name','No map selected')
        if r.get('edition'):
            title=f"KK {r['edition']}    •    Map #{r['n']}"
        self.title.config(text=title[:30])
        self.image.config(image=img or '',text='' if img else ('No TMX preview' if self.uid in self.h.images else 'TMX preview' if r else ''),height=139 if img else 6)
        self.image.photo=img
        if not r:
            self.detail.config(text='Hover over a track to inspect it.\n☆  saves a favorite.')
            return
        self.detail.config(text=(
            f"WR    {r.get('wr','—')}   {r.get('holder','')[:15]}\n"
            f"Finishers    {r.get('count','—')}\n"
            f"Your playtime    {duration(ms)}\n"
            f"Hunting finishes    {fins if fins is not None else '—'}\n"
            f"Local finishes    {local}\n"+r['status']))
    def queue(self):
        if self.uid:
            self.h.queue_map(self.row())
    def records(self):
        if self.uid and not self.h.demo:
            webbrowser.open(club.BASE+'maps.php?uid='+self.uid)
