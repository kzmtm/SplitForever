"""Single entry point for SplitForever setup and maintenance."""
import os,sys,queue,subprocess,threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog,messagebox,ttk
from tkinter.scrolledtext import ScrolledText
from diagnostics import VERSION,RELEASE
from setup_hud import configure,URL

ROOT=Path(__file__).resolve().parent
LOCAL=Path(os.getenv('LOCALAPPDATA',Path.home()))
BG='#0e1722'
CARD='#1b2b3d'
INK='#eef6ff'
DIM='#b1c3d6'
MINT='#65ebbf'
MODES={
 'loader':('TMLoader','Close TMUF and TMLoader before setup.'),
 'direct':('Direct','Attach to one running game with the mod unchecked.'),
 'floating':('Floating','Use a separate window with the game running.'),
 'core':('Install only','Update the HUD without starting a game or server.')}
TOOLS={'recover':('Recover HUD',['setup_hud.py','--direct','--floating','--recover']),
       'demo':('Preview demo',['overlay.py','--demo']),
       'log':('Export log',['diagnostics.py']),
       'tests':('Run tests',['-m','unittest','-v'])}

def plan(mode,extras=False,music=False,cfg=''):
    if mode in TOOLS:
        return [TOOLS[mode]]
    jobs=[]
    if extras:
        jobs.append(('Kacky support',['setup_hud.py','--extras']))
    if music:
        jobs.append(('Music support',['setup_hud.py','--media']))
    args={'core':['--core'],'loader':['--config',str(cfg)],'direct':['--direct'],
          'floating':['--direct','--floating']}[mode]
    return jobs+[(MODES[mode][0],['setup_hud.py',*args])]

def loader_files(cfg):
    cfg=Path(cfg).resolve()
    if cfg.name.lower()!='config.yaml' or not cfg.is_file():
        raise ValueError('Select the config.yaml used by TMLoader.')
    exe=cfg.with_name('TMLoader.exe')
    if not exe.is_file():
        raise ValueError('No TMLoader.exe beside this config.yaml. Finish setup and browse to the config in your TMLoader folder.')
    raw=cfg.read_text(encoding='utf-8-sig')
    if configure(raw)!=raw:
        raise ValueError('The local server entry disappeared. Close TMLoader, finish this session and retry setup.')
    return cfg,exe

def launch_loader(cfg):
    cfg,exe=loader_files(cfg)
    import csv
    task=Path(os.environ['SystemRoot'])/'System32'/'tasklist.exe'
    report=subprocess.check_output([task,'/FI','IMAGENAME eq TMLoader.exe','/FO','CSV','/NH'],
        timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if any(r and r[0].lower()=='tmloader.exe' for r in csv.reader(report.decode(errors='replace').splitlines())):
        raise ValueError('TMLoader is already running. Close it completely, then click Open TMLoader again.')
    env=os.environ.copy()
    env['NO_PROXY']=','.join(filter(None,[env.get('NO_PROXY'),'127.0.0.1','localhost']))
    subprocess.Popen([str(exe)],cwd=cfg.parent,env=env)

def run(jobs,events):
    try:
        for i,(name,args) in enumerate(jobs,1):
            events.put(('step',f'{i} / {len(jobs)}    {name}'))
            feed='--config' in args
            cmd=[sys.executable,'-E','-s','-u','-X','utf8',*args]
            with subprocess.Popen(cmd,cwd=ROOT,stdin=subprocess.PIPE if feed else subprocess.DEVNULL,
                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace',
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as child:
                for line in child.stdout:
                    if feed and line.strip()=='SF_FEED_READY':
                        events.put(('ready',child.stdin))
                    elif feed and line.strip()=='SF_INDEX_SENT':
                        events.put(('feed','Release list sent   •   Launcher '+('0.1.1' if '--legacy' in args else VERSION)))
                    elif feed and line.startswith('SF_PACKAGE_SENT '):
                        events.put(('feed','Package sent   •   '+line.split()[1]))
                    else:
                        events.put(('log',line))
                if child.wait():
                    events.put(('error',name+' failed. Review the last lines below, then go back to retry.'))
                    return
        events.put(('done','Completed successfully.'))
    except Exception as exc:
        events.put(('error',str(exc)))

class Wizard:
    def __init__(self,root):
        self.root=root
        root.title('SplitForever Setup  •  '+RELEASE)
        root.configure(bg=BG)
        root.tk.call('tk','scaling',96/72)
        root.geometry('740x620')
        root.minsize(700,590)
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.busy=False
        self.pipe=None
        self.mode=tk.StringVar(value='loader')
        self.extras=tk.BooleanVar(value=True)
        self.music=tk.BooleanVar(value=True)
        self.restore_panels=tk.BooleanVar(value=False)
        self.legacy=tk.BooleanVar(value=False)
        self.cfg=tk.StringVar(value=str(LOCAL/'TMLoader'/'config.yaml'))
        self.events=queue.Queue()
        self.page=tk.Frame(root,bg=BG)
        self.page.pack(fill='both',expand=True,padx=28,pady=18)
        self.home()
        root.after(75,self.poll)

    def label(self,parent,text,size=11,color=DIM,bold=False):
        return tk.Label(parent,text=text,fg=color,bg=parent['bg'],anchor='w',justify='left',
                        wraplength=610,font=('Segoe UI',size,'bold' if bold else 'normal'))
    def button(self,parent,text,cmd,primary=False):
        return tk.Button(parent,text=text,command=cmd,bg=MINT if primary else CARD,
                         fg=BG if primary else INK,activebackground=INK,activeforeground=BG,
                         relief='flat',bd=0,padx=16,pady=8,cursor='hand2',font=('Segoe UI',10,'bold'))
    def row(self,bg=BG):
        f=tk.Frame(self.page,bg=bg)
        f.pack(fill='x',pady=3)
        return f
    def header(self,num,title):
        for widget in self.page.winfo_children():
            widget.destroy()
        self.label(self.page,'SPLIT  /  FOREVER     '+RELEASE+'                              '+num,10,MINT,True).pack(fill='x')
        self.label(self.page,title,22,INK,True).pack(fill='x',pady=(6,12))
        self.footer=tk.Frame(self.page,bg=BG)
        self.footer.pack(side='bottom',fill='x',pady=6)
    def home(self):
        self.header('01    /    START','How do you want to use SplitForever?')
        for key,(title,hint) in MODES.items():
            row=self.row(CARD)
            tk.Radiobutton(row,text=title,value=key,variable=self.mode,bg=CARD,fg=INK,
                           activebackground=CARD,activeforeground=MINT,selectcolor=BG,
                           font=('Segoe UI',11,'bold'),width=13,anchor='w',pady=11).pack(side='left',padx=8)
            tip=self.label(row,hint,10)
            tip.pack(side='left',fill='x',expand=True)
            tip.bind('<Button-1>',lambda e,k=key:self.mode.set(k))
        self.label(self.page,'TOOLS',10,MINT,True).pack(fill='x',pady=(17,4))
        row=self.row()
        for key,(title,args) in TOOLS.items():
            self.button(row,title,lambda k=key:self.start(plan(k))).pack(side='left',padx=(0,9))
        self.button(self.footer,'Exit',self.close).pack(side='left')
        self.button(self.footer,'Next   →',self.options,True).pack(side='right')

    def options(self):
        mode=self.mode.get()
        self.header('02    /    COMPONENTS',MODES[mode][0]+'   ·   Install or update')
        self.label(self.page,'HUD included    •    Existing map statistics, favorites and settings are kept.',11,INK).pack(fill='x',pady=4)
        for var,label in [(self.extras,'Kacky support     /     map browser and jukebox reader'),
                          (self.music,'Music support     /     playback controls in F3')]:
            tk.Checkbutton(self.page,text=label,variable=var,bg=CARD,fg=INK,anchor='w',padx=10,pady=9,
                           activebackground=CARD,activeforeground=MINT,selectcolor=BG,
                           font=('Segoe UI',11,'bold')).pack(fill='x',pady=3)
        self.label(self.page,'Missing packages download from PyPI. Clear both for offline setup.',10).pack(fill='x',pady=3)
        tk.Checkbutton(self.page,text='Restore both overlays   /   Floating panels, borderless game, Medal preset off',
                       variable=self.restore_panels,bg=CARD,fg=MINT,anchor='w',padx=10,pady=6,
                       activebackground=CARD,activeforeground=INK,selectcolor=BG,
                       font=('Segoe UI',10,'bold')).pack(fill='x',pady=3)
        if mode=='loader':
            self.label(self.page,'TMLoader configuration',11,MINT,True).pack(fill='x')
            row=self.row()
            tk.Entry(row,textvariable=self.cfg,bg=CARD,fg=INK,insertbackground=INK,relief='flat',
                     font=('Segoe UI',10)).pack(side='left',fill='x',expand=True,ipady=8,padx=(0,8))
            self.button(row,'Browse…',self.browse).pack(side='right')
            tk.Checkbutton(self.page,text='Use the 0.1.1 compatibility listing (same Beta 8 HUD)',
                           variable=self.legacy,bg=BG,fg=INK,selectcolor=CARD,anchor='w',
                           font=('Segoe UI',10)).pack(fill='x')
            note='Close TMUF and TMLoader. Setup temporarily adds '+URL+' to this config. Use Open TMLoader when ready and keep setup open.'
        else:
            note=MODES[mode][1]+' Close any older HUD before continuing.'
        self.label(self.page,note,11,INK).pack(fill='x',pady=6)
        self.button(self.footer,'←   Back',self.home).pack(side='left')
        self.button(self.footer,'Install' if mode=='core' else 'Install and start',self.confirm,True).pack(side='right')
    def browse(self):
        path=filedialog.askopenfilename(title='Select TMLoader config.yaml',filetypes=[('TMLoader','config.yaml')])
        if path:
            self.cfg.set(path)
    def confirm(self):
        path=Path(self.cfg.get().strip().strip('"'))
        if self.mode.get()=='loader' and (path.name.lower()!='config.yaml' or not path.is_file()):
            messagebox.showerror('Configuration missing','Run TMLoader once and close it. Select its config.yaml with Browse.')
            return
        jobs=plan(self.mode.get(),self.extras.get(),self.music.get(),path)
        if self.mode.get()=='loader' and self.legacy.get():
            jobs[-1][1].append('--legacy')
        if self.restore_panels.get():
            jobs[-1][1].append('--restore-panels')
        self.start(jobs)
    def start(self,jobs):
        if '--recover' in jobs[0][1] and not messagebox.askokcancel('Recover HUD',
                'Start one TMUF client with SplitForever unchecked in TMLoader. Close the old HUD. '
                'This updates the HUD and opens a floating copy at the top left for this session. '
                'Your saved layout and stats are kept. Continue?'):
            return
        self.busy=True
        self.header('03    /    PROGRESS',jobs[-1][0])
        self.status=self.label(self.page,'Starting…',12,MINT,True)
        self.status.pack(fill='x')
        self.bar=ttk.Progressbar(self.page,mode='indeterminate')
        self.bar.pack(fill='x',pady=10)
        self.bar.start()
        self.info=self.label(self.page,'Keep this wizard open. For Direct, Floating or Demo, close the HUD to return here.',10)
        self.info.pack(fill='x',pady=(0,8))
        self.log=ScrolledText(self.page,bg=CARD,fg=INK,font=('Consolas',10),wrap='word',
                              state='disabled',relief='flat',padx=10,pady=8,height=9)
        self.log.pack(fill='both',expand=True)
        threading.Thread(target=run,args=(jobs,self.events),daemon=True).start()
    def open_loader(self):
        if not self.pipe:
            return
        try:
            cfg=Path(self.cfg.get().strip().strip('"'))
            _,exe=loader_files(cfg)
            if not messagebox.askokcancel('Open TMLoader','Start this copy of TMLoader?\n'+str(exe)):
                return
            launch_loader(cfg)
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            messagebox.showerror('TMLoader',str(exc))
            return
        self.info.config(text='Waiting for TMLoader to fetch the list. Keep setup open while playing.')
        self.root.after(15000,lambda session=self.pipe:self.check_request(session))

    def check_request(self,session):
        if self.pipe is not session or self.requested:
            return
        try:
            loader_files(self.cfg.get().strip().strip('"'))
            hint='Local check passed, but no list download yet. Check the loader update log and confirm that it uses the config shown below.'
        except (OSError,ValueError) as exc:
            hint=str(exc)
        self.info.config(text=hint)

    def poll(self):
        for _ in range(120):
            try:
                kind,data=self.events.get_nowait()
            except queue.Empty:
                break
            if kind=='log':
                self.log.config(state='normal')
                self.log.insert('end',data)
                self.log.see('end')
                self.log.config(state='disabled')
            elif kind=='step':
                self.status.config(text=data)
            elif kind=='ready':
                self.pipe=data
                self.requested=False
                self.button(self.footer,'Open TMLoader',self.open_loader,True).pack(side='left')
                self.bar.stop()
                self.status.config(text='Ready   •   Open TMLoader now. Waiting for the release list request…')
                self.info.config(text='Keep this window open while playing. Close TMUF and TMLoader before clicking Finish session.')
                self.finish=self.button(self.footer,'Finish session',self.stop_feed,True)
                self.finish.pack(side='right')
            elif kind=='feed':
                if self.pipe:
                    self.requested=True
                    self.status.config(text=data)
                    self.info.config(text='Enable SplitForever in Products and play. Check F3 → Window for '+RELEASE+'. Close the game and TMLoader before finishing this session.')
                self.log.config(state='normal')
                self.log.insert('end',data+'\n')
                self.log.see('end')
                self.log.config(state='disabled')
            else:
                self.busy=False
                self.pipe=None
                self.bar.stop()
                self.bar.configure(mode='determinate',value=100 if kind=='done' else 0)
                self.status.config(text=data,fg=MINT if kind=='done' else '#ffae87')
                self.info.config(text='You can return to the start page or exit setup.')
                for w in self.footer.winfo_children():
                    w.destroy()
                self.button(self.footer,'←   Start page',self.home).pack(side='left')
                self.button(self.footer,'Exit',self.close,True).pack(side='right')
        self.root.after(75,self.poll)
    def stop_feed(self):
        self.finish.configure(state='disabled')
        self.status.config(text='Stopping the local server and checking configuration…')
        try:
            self.pipe.write('\n')
            self.pipe.flush()
        except (OSError,ValueError):
            pass
        self.pipe=None
    def close(self):
        if self.pipe:
            if messagebox.askyesno('Finish session','Have you closed TMUF and TMLoader? Finish the session now?'):
                self.stop_feed()
        elif self.busy:
            messagebox.showinfo('In progress','Wait for setup to finish or close the active HUD or demo first.')
        else:
            self.root.destroy()

if __name__=='__main__':
    root=tk.Tk()
    Wizard(root)
    root.mainloop()
