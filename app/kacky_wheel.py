"""F3 wheel. All selections are scoped to a hunting profile and exact map UID."""
import math,random,re,time
import tkinter as tk
import club
from browser_panel import button,BG,PANEL,MINT,WHITE,MUTED,GOLD

filters=club.filters

def eligible(data,limits,records,excluded):
    low,high,editions=limits
    pool=[]
    unknown=0
    for row in club.filtered(data,set(),'Missing',''):
        uid=row['uid']
        if uid in excluded:
            continue
        if editions:
            hits=[e for e in editions if uid in records[e] and records[e][uid][0]==row['n']]
            if not hits:
                continue
            row=dict(row,edition=hits[0],count=row.get('count') or records[hits[0]][uid][1])
        val=str(row.get('count','')).strip().replace(',','').replace('\u202f','')
        if low is not None or high is not None:
            if not re.fullmatch('[0-9]+',val):
                unknown+=1
                continue
            if (low is not None and int(val)<low) or (high is not None and int(val)>high):
                continue
        pool.append(row)
    return pool,unknown

def pointer(angle,size):
    return math.floor(((90-angle)%360)*size/360)%size

def target(angle,index,size):
    center=90-(index+.5)*360/size
    return angle+1440+(center-angle)%360

class Wheel:
    def __init__(self,h,frame):
        self.h,self.frame=h,frame
        self.ticket=None
        self.angle=0
        self.winner=None
        self.pool=[]
        self.pid=''
        self.missing=[]
        left=tk.Frame(frame,bg=BG)
        left.pack(side='left',fill='y',padx=(0,10))
        self.canvas=tk.Canvas(left,width=332,height=332,bg=BG,highlightthickness=0)
        self.canvas.pack()
        self.summary=tk.Label(left,bg=BG,fg=MUTED,font=('Segoe UI',10),wraplength=325)
        self.summary.pack(pady=4)
        panel=tk.Frame(frame,bg=PANEL,padx=14,pady=9)
        panel.pack(side='right',fill='both',expand=True)
        def line():
            row=tk.Frame(panel,bg=PANEL)
            row.pack(fill='x',pady=3)
            return row
        def label(parent,text,color=WHITE,size=10):
            return tk.Label(parent,text=text,bg=PANEL,fg=color,anchor='w',justify='left',
                            font=('Segoe UI',size,'bold'),wraplength=282)
        row=line()
        label(row,'NO-FIN WHEEL',MINT,12).pack(side='left')
        button(row,'Refresh',self.reload).pack(side='right')
        self.fields=[]
        saved=h.cfg.get('wheel',{})
        for key,title in [('min','Minimum finishers'),('max','Maximum finishers'),('editions','Editions')]:
            row=line()
            label(row,title).pack(side='left')
            var=tk.StringVar(value=saved.get(key,''))
            self.fields.append((key,var))
            tk.Entry(row,textvariable=var,width=13,bg=BG,fg=MINT,insertbackground=WHITE,
                     relief='flat',font=('Consolas',11)).pack(side='right',ipady=3)
        label(panel,'Blank = any   •   Editions like 1, 3-5',MUTED,9).pack(fill='x')
        row=line()
        self.once=tk.BooleanVar(value=saved.get('once',True))
        tk.Checkbutton(row,text='No repeats',variable=self.once,command=self.refresh,
                       fg=WHITE,bg=PANEL,selectcolor=BG,activebackground=PANEL,
                       activeforeground=MINT).pack(side='left')
        button(row,'Reset draws',self.reset).pack(side='right')
        self.spin=button(panel,'Spin',self.start)
        self.spin.config(bg=MINT,fg=BG)
        self.spin.pack(fill='x',pady=5)
        self.result=label(panel,'',GOLD,11)
        self.result.pack(fill='x')
        self.action=button(panel,'Queue winner',self.queue)
        self.action.pack(side='bottom',fill='x',pady=3)
        for _,var in self.fields:
            var.trace_add('write',lambda *_:self.refresh())

    def cancel(self):
        if self.ticket is not None:
            self.frame.after_cancel(self.ticket)
            self.ticket=None

    def reload(self):
        if self.h.demo:
            self.refresh()
            return
        if not self.h.loading_editions:
            self.h.editions.clear()
            self.h.loadkk()
            self.refresh()

    def reset(self):
        self.h.drawn.pop(self.h.player(),None)
        self.refresh()

    def refresh(self):
        self.cancel()
        h=self.h
        self.pid=h.player()
        self.winner=None
        self.action.config(state='disabled')
        self.spin.config(state='disabled',text='Spin')
        self.pool=[]
        self.missing=[]
        self.summary.config(text='')
        self.draw()
        values={k:v.get() for k,v in self.fields}
        try:
            limits=filters(*values.values())
        except ValueError as exc:
            self.result.config(text=str(exc))
            return
        h.cfg['wheel']=dict(values,once=bool(self.once.get()))
        data=h.catalogue(self.pid)
        if getattr(h,'fetching',False) or h.loading_editions:
            self.result.config(text='Loading hunting data…')
            return
        if not data:
            self.result.config(text='Enter your Kacky ID in Settings, then press Refresh.')
            return
        self.missing=[e for e in limits[2] if e not in h.editions]
        if self.missing:
            if h.demo:
                self.result.config(text='Demo editions are 1 and 2.')
                return
            self.spin.config(state='normal',text='Load selected editions')
            self.result.config(text='Load edition records to build the wheel.')
            return
        excluded=h.drawn.get(self.pid,set()) if self.once.get() else set()
        self.pool,unknown=eligible(data,limits,h.editions,excluded)
        count=len(self.pool)
        self.summary.config(text=f'{count} eligible   •   '+h.updated.get(self.pid,'')+
                            (f'\n{unknown} without counts skipped' if unknown else ''))
        self.result.config(text='Each map has an equal chance.' if count else
            'No matches. Check filters, reset draws or refresh records.')
        if count:
            self.spin.config(state='normal')
        self.draw()

    def start(self):
        if self.ticket is not None:
            return
        self.refresh()
        if self.missing and not self.h.demo:
            self.h.loading_editions=True
            self.h.job('editions',tuple(self.missing),club.edition_records)
            self.refresh()
            return
        if not self.pool:
            return
        self.spin.config(state='disabled')
        self.result.config(text='Spinning…')
        index=random.randrange(len(self.pool))
        start=self.angle
        end=target(start,index,len(self.pool))
        began=time.monotonic()
        def frame():
            self.ticket=None
            phase=min(1,(time.monotonic()-began)/2.9)
            self.angle=(start+(end-start)*(1-(1-phase)**4))%360
            self.draw()
            if phase<1:
                self.ticket=self.frame.after(30,frame)
                return
            self.winner=row=self.pool[index]
            self.h.drawn.setdefault(self.pid,set()).add(row['uid'])
            suffix='   •   KK '+str(row['edition']) if 'edition' in row else ''
            self.result.config(text=f"Winner   #{row['n']}{suffix}\n{row.get('count','?')} finishers")
            self.spin.config(state='normal',text='Spin again')
            self.action.config(state='normal')
        frame()

    def queue(self):
        if self.winner and self.pid==self.h.player():
            row=self.h.catalogue(self.pid).get(self.winner['uid'])
            if row and row['status']=='Unfinished' and row['n']==self.winner['n']:
                self.h.queue_map(row)
                return
        self.refresh()

    def draw(self):
        c=self.canvas
        c.delete('all')
        n=len(self.pool)
        colors=['#187c72','#365c99','#77488a','#a74b51','#975e21','#276782']
        c.create_oval(9,9,323,323,outline='#365065',width=3,fill=PANEL)
        if n==1:
            c.create_oval(14,14,318,318,outline='',fill=colors[0])
        if n:
            step=360/n
            active=pointer(self.angle,n)
            stride=math.ceil(n/14)
            for i,r in enumerate(self.pool):
                start=self.angle+i*step
                if n>1:
                    c.create_arc(14,14,318,318,start=start,extent=step,fill=colors[i%6],
                                 outline=BG if n<85 else '',width=1)
            for i in range(active,active+n,stride):
                if i!=active and active+n-i<stride:
                    break
                rad=math.radians(self.angle+(i+.5)*step)
                c.create_text(166+115*math.cos(rad),166-115*math.sin(rad),
                              text='#'+self.pool[i%n]['n'],fill=WHITE,font=('Segoe UI',10,'bold'))
        c.create_oval(96,96,236,236,fill=BG,outline=PANEL,width=4)
        c.create_text(166,144,text='NO FINS',fill=MUTED,font=('Segoe UI',9,'bold'))
        c.create_text(166,178,text='#'+self.pool[active]['n'] if n else '—',fill=MINT,font=('Segoe UI',22,'bold'))
        c.create_polygon(151,4,181,4,166,34,fill=GOLD,outline=BG,width=2)
