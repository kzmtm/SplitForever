"""Opt-in sync. Only durable, confirmed UID counters are replicated."""
import json, re, secrets, time, sqlite3, threading, queue
from pathlib import Path
from core import Ledger

UID=re.compile('[a-zA-Z0-9_-]{1,64}')
PID=re.compile('[1-9][0-9]{0,9}')
DEVICE=re.compile('[a-f0-9]{32}')
LIMIT=4*1024*1024

def ensure(ok):
    if not ok:
        raise ValueError('Invalid sync record')

def validate(doc,pid):
    ensure(isinstance(doc,dict) and set(doc)=={'version','pid','device','rev','maps','stars'})
    ensure(doc['version']==1 and doc['pid']==pid and PID.fullmatch(pid))
    ensure(DEVICE.fullmatch(doc['device']) and type(doc['rev']) is int and 0<doc['rev']<2**60)
    for key,width in [('maps',3),('stars',2)]:
        rows=doc[key]
        ensure(isinstance(rows,dict) and len(rows)<=40000)
        for uid,v in rows.items():
            ensure(UID.fullmatch(uid) and isinstance(v,list) and len(v)==width)
            ensure(all(type(n) is int and 0<=n<2**60 for n in v))
            if key=='stars':
                ensure(v[1] in (0,1))
    return doc

class ProfileLedger(Ledger):
    """Keep this PC's counters in maps. Never re-export other PCs' totals."""
    def __init__(self,path,pid):
        ensure(PID.fullmatch(pid))
        super().__init__(path)
        try:
            self._open_profile(pid)
        except Exception:
            self.db.close()
            raise

    def _open_profile(self,pid):
        self.pid=pid
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS owner(pid TEXT PRIMARY KEY, device TEXT, rev INTEGER)')
            self.db.execute('CREATE TABLE IF NOT EXISTS peers(device TEXT PRIMARY KEY, rev INTEGER, body TEXT)')
            self.db.execute('CREATE TABLE IF NOT EXISTS flags(uid TEXT PRIMARY KEY, clock INTEGER, enabled INTEGER)')
            if not self.db.execute('SELECT 1 FROM owner').fetchone():
                self.db.execute('INSERT INTO owner VALUES(?,?,0)',(pid,secrets.token_hex(16)))
            saved,self.device=self.db.execute('SELECT pid,device FROM owner').fetchone()
            if saved!=pid:
                self.db.rollback()
                raise ValueError('Wrong sync profile')
        self.remote={}
        self.rebuild()

    def import_local(self,ledger):
        # Explicit first-link operation only. Never import provisional title matches.
        ensure(not self.db.execute('SELECT rev FROM owner').fetchone()[0])
        with self.db:
            self.db.executemany('INSERT INTO maps VALUES(?,?,?,?)',ledger.db.execute('SELECT * FROM maps'))
            self.db.executemany('INSERT INTO finishes VALUES(?,?)',ledger.db.execute('SELECT * FROM finishes'))
            self.db.executemany('INSERT INTO flags VALUES(?,1,1)',[(u,) for u in ledger.favorites(self.pid) if UID.fullmatch(u)])
            self.db.execute('UPDATE owner SET rev=1')
        self.rebuild()

    def snapshot(self):
        with self.db:
            self.db.execute('UPDATE owner SET rev=rev+1')
            rev=self.db.execute('SELECT rev FROM owner').fetchone()[0]
            maps={u:[ms,r,n] for u,ms,r,n in self.db.execute(
                'SELECT uid,ms,resp,COALESCE(n,0) FROM maps LEFT JOIN finishes USING(uid)') if UID.fullmatch(u)}
            flags={u:[c,v] for u,c,v in self.db.execute('SELECT * FROM flags')}
        return validate(dict(version=1,pid=self.pid,device=self.device,rev=rev,maps=maps,stars=flags),self.pid)

    def merge(self,docs):
        changed=False
        with self.db:
            for doc in docs:
                validate(doc,self.pid)
                dev=doc['device']
                if dev==self.device:
                    continue
                old=self.db.execute('SELECT rev,body FROM peers WHERE device=?',(dev,)).fetchone()
                if old and old[0]>=doc['rev']:
                    continue
                if old:
                    for uid,counts in json.loads(old[1])['maps'].items():
                        ensure(uid in doc['maps'] and all(a<=b for a,b in zip(counts,doc['maps'][uid])))
                self.db.execute('INSERT OR REPLACE INTO peers VALUES(?,?,?)',(dev,doc['rev'],json.dumps(doc)))
                changed=True
        if changed:
            self.rebuild()
        return changed

    def rebuild(self):
        old=self.remote.get(self.uid,(0,0,0))
        self.remote={}
        self.flags={u:(c,self.device,v) for u,c,v in self.db.execute('SELECT * FROM flags')}
        for dev,body in self.db.execute('SELECT device,body FROM peers'):
            doc=json.loads(body)
            for u,v in doc['maps'].items():
                a=self.remote.setdefault(u,[0,0,0])
                for i,n in enumerate(v):
                    a[i]+=n
            for u,(c,v) in doc['stars'].items():
                self.flags[u]=max(self.flags.get(u,(0,'',0)),(c,dev,v))
        new=self.remote.get(self.uid,(0,0,0))
        for i in (0,1):
            self.total[i]+=new[i]-old[i]

    def bind(self,epoch,uid,estimated=False):
        if not super().bind(epoch,uid,estimated):
            return False
        for i,v in enumerate(self.remote.get(uid,())[:2]):
            self.total[i]+=v
        return True

    def stats(self,uid):
        ms,n=super().stats(uid)
        extra=self.remote.get(uid,(0,0,0))
        return ms+(0 if uid==self.uid and not self.estimated else extra[0]),n+extra[2]

    def browser_stats(self):
        data=super().browser_stats()
        for u,(ms,_,n) in self.remote.items():
            if u==self.uid and not self.estimated:
                continue
            a,b=data.get(u,(0,0))
            data[u]=(a+ms,b+n)
        return data

    def favorites(self,pid):
        if pid!=self.pid:
            return super().favorites(pid)
        return {u for u,(_,_,v) in self.flags.items() if v}

    def star(self,pid,uid):
        if pid!=self.pid:
            return super().star(pid,uid)
        ensure(UID.fullmatch(uid))
        c,_,v=self.flags.get(uid,(0,'',0))
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO flags VALUES(?,?,?)',(uid,c+1,1-v))
        self.flags[uid]=(c+1,self.device,1-v)

class Sync:
    """Only the HUD thread touches SQLite. Background jobs exchange plain copies."""
    def __init__(self,ledger,transport):
        self.ledger=ledger
        self.transport=transport
        self.events=queue.Queue()
        self.running=None
        self.due=0
        self.status='Ready to sync'
        self.previous=None
        self.last_ok=None

    def work(self,doc):
        try:
            docs=self.transport.exchange(doc)
            self.events.put((doc,docs))
        except Exception:
            self.events.put((None,None))

    def tick(self,now,force=False):
        changed=False
        if self.running:
            try:
                sent,docs=self.events.get_nowait()
            except queue.Empty:
                return False
            self.running=None
            try:
                ensure(sent is not None)
                changed=self.ledger.merge(docs)
                self.previous=sent
                self.last_ok=time.strftime('%H:%M:%S')
                self.status='Folder checked at '+self.last_ok+' • '+str(len(docs))+' other PC(s)'
            except Exception:
                self.status='Sync failed. Local stats kept. Retrying in 30 seconds.'
            self.due=now+30
        if force or now>=self.due:
            self.ledger.flush()
            doc=self.ledger.snapshot()
            if self.previous and all(doc[k]==self.previous[k] for k in ('maps','stars')):
                doc=self.previous
            self.running=threading.Thread(target=self.work,args=(doc,),daemon=True)
            self.status='Syncing…'
            self.running.start()
        return changed

    def close(self):
        # A stalled cloud provider cannot prevent saving locally or closing TMUF.
        self.ledger.flush()
        if self.running:
            self.running.join(1)
            if self.running.is_alive():
                return
        self.tick(time.monotonic(),True)
        self.running.join(1)

class Folder:
    """One writer per file. The user's desktop cloud client handles transfer."""
    def __init__(self,root):
        self.root=Path(root)
        ensure(self.root.is_absolute())

    def exchange(self,doc):
        from preferences import atomic
        pid=doc['pid']
        validate(doc,pid)
        if not self.root.is_dir():
            raise OSError('Cloud drive unavailable')
        directory=self.root/'SplitForever'/pid
        directory.mkdir(parents=True,exist_ok=True)
        ensure(directory.resolve().is_relative_to(self.root.resolve()))
        data=json.dumps(doc,sort_keys=True,separators=(',',':')).encode()
        ensure(len(data)<=LIMIT)
        own=directory/(doc['device']+'.json')
        def read(path):
            ensure(not path.is_symlink())
            with path.open('rb') as f:
                body=f.read(LIMIT+1)
            ensure(len(body)<=LIMIT)
            item=validate(json.loads(body),pid)
            ensure(item['device']==path.stem)
            return item
        if own.exists():
            old=read(own)
            ensure(old==doc or old['rev']<doc['rev'])
            for u,nums in old['maps'].items():
                ensure(u in doc['maps'] and all(a<=b for a,b in zip(nums,doc['maps'][u])))
            if old!=doc:
                atomic(own,data)
        else:
            atomic(own,data)
        results=[]
        for p in directory.glob('*.json'):
            if p!=own and DEVICE.fullmatch(p.stem):
                ensure(len(results)<32)
                results.append(read(p))
        return results

def open_profile(home,pid):
    if isinstance(pid,str) and PID.fullmatch(pid) and (home/('maps-'+pid+'.sqlite3')).exists():
        return ProfileLedger(home/('maps-'+pid+'.sqlite3'),pid)
    return Ledger(home/'maps.sqlite3')

def first_link(home,pid,source,include):
    ensure(PID.fullmatch(pid))
    dest=home/('maps-'+pid+'.sqlite3')
    # Never overwrite a profile. Prepare the new DB before making it active.
    if not dest.exists():
        tmp=home/('profile-'+secrets.token_hex(12)+'.tmp')
        try:
            new=ProfileLedger(tmp,pid)
            try:
                if include:
                    ensure(not isinstance(source,ProfileLedger))
                    source.flush()
                    new.import_local(source)
            finally:
                new.db.close()
            if dest.exists():
                raise FileExistsError()
            tmp.rename(dest)
        finally:
            tmp.unlink(missing_ok=True)
    return open_profile(home,pid)

def set_player(h,pid):
    if h.cloud:
        h.cloud.close()
    h.ledger.flush()
    ledger=open_profile(h.path.parent,pid)
    h.ledger.db.close()
    h.ledger=ledger
    h.cloud=None
    h.checked_map=None
    if isinstance(ledger,ProfileLedger):
        path=h.cfg.get('sync_folders',{}).get(pid)
        if path:
            h.cloud=Sync(ledger,Folder(path))

def panel(h,top):
    import tkinter as tk
    from tkinter import filedialog,messagebox
    from browser_panel import BG,PANEL,WHITE,MINT,MUTED,button
    pid=h.player()
    top.configure(bg=BG,padx=20,pady=18)
    def line(text,color=WHITE):
        w=tk.Label(top,text=text,bg=BG,fg=color,justify='left',anchor='w',wraplength=450,font=('Segoe UI',10))
        w.pack(fill='x',pady=5)
        return w
    if h.demo:
        line('Cloud sync is available in the live HUD.',MINT)
        return
    if not PID.fullmatch(pid) or pid!=h.cfg['pid']:
        line('Enter your numeric Kacky player ID in Settings, save with F3, then reopen Cloud.',MINT)
        return
    line('Kacky player '+pid+'   •   Cloud sync',MINT)
    line('On both PCs, select the same private folder in OneDrive or Google Drive. Access comes from the drive account. Your Kacky ID only selects the profile.')
    line('Syncs confirmed map IDs, playtime, respawns, finishes and favorites. Current sessions and provisional totals stay on this PC.',MUTED)
    path=line('',MUTED)
    path.private_capture=True
    state=line('',MINT)
    def update():
        if not top.winfo_exists():
            return
        path.config(text=h.cfg.get('sync_folders',{}).get(pid,'No folder linked'))
        state.config(text=h.cloud.status if h.cloud else 'Sync off • local saving active')
        top.after(600,update)
    def link():
        folder=filedialog.askdirectory(parent=top,title='Choose a private cloud folder',mustexist=True)
        if not folder:
            return
        root=Path(folder).resolve()
        home=h.path.parent.resolve()
        if root==home or root.is_relative_to(home) or home.is_relative_to(root):
            messagebox.showerror('Cloud sync','Choose a dedicated folder outside the HUD data directory.',parent=top)
            return
        include=False
        if not isinstance(h.ledger,ProfileLedger):
            include=messagebox.askyesnocancel('Import local history?',
                'Import this PC’s confirmed totals and your favorites? Older totals may include other players. Choose No for a shared PC or if you copied this history from another PC. The original database stays intact.',parent=top)
            if include is None:
                return
        if not messagebox.askokcancel('Enable sync','Save the listed stats for player '+pid+' in '+str(root)+'? Anyone with folder access can read or edit them.',parent=top):
            return
        try:
            h.ledger.flush()
            if h.cloud:
                h.cloud.close()
            if not isinstance(h.ledger,ProfileLedger):
                previous=h.ledger
                h.ledger=first_link(home,pid,previous,include)
                if include and previous.uid and not previous.estimated:
                    # Preserve the active verified visit and session counters.
                    for attr in ('name','key','epoch','uid','active','session','total','previous','armed','restarts'):
                        setattr(h.ledger,attr,getattr(previous,attr))
                previous.db.close()
                h.checked_map=None
            h.cfg.setdefault('sync_folders',{})[pid]=str(root)
            h.cloud=None
            if not h.save():
                h.cfg['sync_folders'].pop(pid,None)
                raise OSError()
            h.cloud=Sync(h.ledger,Folder(root))
            h.cloud.tick(time.monotonic())
        except (ValueError,sqlite3.Error,OSError):
            messagebox.showerror('Cloud sync','Could not connect. Check the folder and local storage.',parent=top)
    def stop():
        if h.cloud:
            old=h.cfg['sync_folders'].pop(pid)
            if h.save():
                h.cloud=None
            else:
                h.cfg['sync_folders'][pid]=old
                messagebox.showerror('Cloud sync','Could not save the change.',parent=top)
    def now():
        if h.cloud:
            h.cloud.due=0
            if h.cloud.tick(time.monotonic(),True) and (h.onmaps or h.map_window):
                h.maps.refresh(True)
    row=tk.Frame(top,bg=PANEL)
    row.pack(fill='x',pady=8)
    for label,fn in [('Choose folder',link),('Sync now',now),('Disconnect',stop)]:
        button(row,label,fn).pack(side='left',expand=True)
    line('Disconnect stops future syncs. Files already shared and cached totals remain.',MUTED)
    update()
