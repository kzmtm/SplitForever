"""Map identity, clock accounting and transactional local persistence."""
import html, re, sqlite3
from dataclasses import dataclass

def clean(s):
    return re.sub(r'\$(?:[0-9a-fA-F]{3}|[lhpLHP]\[[^\]]*\]|[a-zA-Z<>!])','',s).strip()

def identity(data, name):
    # Never derive a UID by normalizing a displayed title.
    found=set()
    for tag in re.findall(rb'<ident\s[^>]{1,4096}>', data):
        attrs={k.decode():html.unescape(v.decode('utf8','replace')) for k,_,v in
               re.findall(rb'''(\w+)\s*=\s*(["'])(.*?)\2''',tag)}
        uid=attrs.get('uid','')
        if attrs.get('name')==name and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',uid):
            found.add(uid)
    return found.pop() if len(found)==1 else None

def duration(ms):
    m,s=divmod(max(0,ms)//1000,60)
    return f'{m//60:02}:{m%60:02}:{s:02}'

@dataclass
class Frame:
    key:tuple
    name:str
    clock:int
    resp:int
    left:int=0
    drive:bool=True
    gear:int=-1
    rpm:int=0
    finished:bool=False
    online:bool=False
    inputs:tuple|None=None

def controls(left,right,raw,brake,gas):
    axis=0
    if 0x2000001<=raw<=0x2010000:
        axis=raw-0x2000000
    elif 0x2ff0000<=raw<=0x2ffffff:
        axis=raw-0x3000000
    return (bool(left&1),bool(right&1),bool(gas&1),bool(brake&1),axis)


class Ledger:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=1)
        self.db.execute('CREATE TABLE IF NOT EXISTS maps(uid TEXT PRIMARY KEY COLLATE BINARY,name TEXT,ms INTEGER,resp INTEGER)')
        self.db.execute('CREATE TABLE IF NOT EXISTS finishes(uid TEXT PRIMARY KEY COLLATE BINARY,n INTEGER NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS stars(pid TEXT,uid TEXT,PRIMARY KEY(pid,uid))')
        self.db.execute('CREATE TABLE IF NOT EXISTS title_visits(id INTEGER PRIMARY KEY,uid TEXT,name TEXT,ms INTEGER,resp INTEGER,fins INTEGER)')
        self.db.execute('CREATE INDEX IF NOT EXISTS title_lookup ON maps(name)')
        self.db.execute('CREATE INDEX IF NOT EXISTS visits_lookup ON title_visits(uid)')
        self.estimated=False
        self.visit_id=None
        self.title_session={}
        self.session={}
        self.pending_fins=0
        self.armed=False
        self.previous=self.key=self.uid=None
        self.pending=[0,0]
        self.total=[0,0]
        self.active=0
        self.restarts=False
        self.epoch=0
        self.dirty=False

    def clear_estimate(self):
        if self.estimated:
            if self.visit_id is not None:
                with self.db:
                    self.db.execute('DELETE FROM title_visits WHERE id=?',(self.visit_id,))
            self.uid=self.visit_id=None
            self.estimated=self.dirty=False
            self.total=[0,0]

    def known_title(self):
        if not clean(self.name):
            return None
        rows=self.db.execute('SELECT uid FROM maps WHERE name=? LIMIT 2',(self.name,)).fetchall()
        return rows[0][0] if len(rows)==1 else None

    def session_values(self):
        if not self.estimated:
            return self.session.get(self.uid,self.pending)
        return [sum(v) for v in zip(self.session.get(self.uid,(0,0)),
                                    self.title_session.get(self.uid,(0,0)),self.pending)]

    def flush(self):
        if self.estimated:
            if self.dirty:
                with self.db:
                    self.visit_id=self.db.execute('INSERT OR REPLACE INTO title_visits VALUES(?,?,?,?,?,?)',
                        (self.visit_id,self.uid,self.name,*self.pending,self.pending_fins)).lastrowid
                self.dirty=False
            return
        if self.uid and self.dirty:
            with self.db:
                if self.visit_id is not None:
                    self.db.execute('DELETE FROM title_visits WHERE id=?',(self.visit_id,))
                    self.visit_id=None
                self.db.execute('''INSERT INTO maps VALUES(?,?,?,?)
                  ON CONFLICT(uid) DO UPDATE SET name=excluded.name,
                  ms=maps.ms+excluded.ms,resp=maps.resp+excluded.resp''',
                  (self.uid,self.name,*self.pending))
                if self.pending_fins:
                    self.db.execute('INSERT INTO finishes VALUES(?,?) ON CONFLICT(uid) DO UPDATE SET n=n+excluded.n',(self.uid,self.pending_fins))
            self.pending_fins=0
            self.pending=[0,0]
            self.dirty=False

    def stats(self,uid):
        row=self.db.execute('SELECT ms FROM maps WHERE uid=?',(uid,)).fetchone()
        n=self.db.execute('SELECT n FROM finishes WHERE uid=?',(uid,)).fetchone()
        return (self.total[0] if uid==self.uid and not self.estimated else (row or [0])[0], (n or [0])[0]+(self.pending_fins if uid==self.uid and not self.estimated else 0))

    def browser_stats(self):
        stats={uid:(ms,n) for uid,ms,n in self.db.execute(
            'SELECT maps.uid,ms,COALESCE(n,0) FROM maps LEFT JOIN finishes USING(uid)')}
        if self.uid and not self.estimated:
            stats[self.uid]=self.stats(self.uid)
        return stats

    def favorites(self,pid):
        return {r[0] for r in self.db.execute('SELECT uid FROM stars WHERE pid=?',(pid,))}

    def star(self,pid,uid):
        with self.db:
            if uid in self.favorites(pid):
                self.db.execute('DELETE FROM stars WHERE pid=? AND uid=?',(pid,uid))
            else:
                self.db.execute('INSERT INTO stars VALUES(?,?)',(pid,uid))

    def bind(self,epoch,uid,estimated=False):
        if self.key is None or epoch!=self.epoch or (self.uid and (not self.estimated or estimated)) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',uid):
            return False
        prev=self.db.execute('SELECT ms,resp FROM maps WHERE uid=?',(uid,)).fetchone() or (0,0)
        self.uid=uid
        self.total=list(prev)
        self.estimated=estimated
        if estimated:
            extra=self.db.execute('SELECT SUM(ms),SUM(resp) FROM title_visits WHERE uid=?',(uid,)).fetchone()
            self.total=[v+(x or 0)+p for v,x,p in zip(prev,extra,self.pending)]
            self.dirty=bool(any(self.pending) or self.pending_fins)
            return True
        sess=self.session.setdefault(uid,[0,0])
        for i in range(2):
            self.total[i]+=self.pending[i]
            sess[i]+=self.pending[i]
        self.dirty=True
        self.flush()
        return True

    def step(self,f,now):
        key=(f.key,f.name) if f else None
        if key!=self.key:
            self.flush()
            if self.estimated:
                prior=self.title_session.setdefault(self.uid,[0,0])
                for i in range(2):
                    prior[i]+=self.pending[i]
            self.estimated=False
            self.visit_id=None
            self.epoch+=1
            self.key=key
            self.name=f.name if f else ''
            self.uid=self.previous=None
            self.pending=[0,0]
            self.total=[0,0]
            self.pending_fins=0
            self.armed=False
        if f and f.finished and self.armed:
            self.armed=False
            self.pending_fins+=1
            if self.uid:
                self.dirty=True
        elif f and f.drive and not f.finished and f.clock>=0:
            self.armed=True
        elif not f or not f.drive or f.clock<0:
            self.armed=False
        if (self.restarts and f and f.drive and self.previous and self.previous[0]>0
                and (f.clock<0 or f.clock+100<self.previous[0] and f.clock<200)):
            self.add(0,1)
        if not f or not f.drive or f.clock<0:
            self.previous=None
            return
        old=self.previous
        self.previous=(f.clock,f.resp,now)
        if old is None:
            return
        dt=f.clock-old[0]
        # Negative countdown, menu, clock reset, frozen clock and large jumps earn no time.
        if dt<=0 or dt>min(2000,(now-old[2])*1000+150):
            return
        dr=f.resp-old[1]
        if not 0<=dr<=max(3,dt//40):
            dr=0
        self.add(dt,dr)

    def add(self,dt,dr):
        self.active+=dt
        for i,x in enumerate((dt,dr)):
            self.pending[i]+=x
            if self.uid:
                self.total[i]+=x
                if not self.estimated:
                    self.session[self.uid][i]+=x
                self.dirty=True
