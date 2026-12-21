"""Network and Discord helpers. No calls on the game or UI thread."""
import os, re, json, tempfile, subprocess, threading, time, uuid, struct
from pathlib import Path
from diagnostics import trace
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from html.parser import HTMLParser
from core import duration,clean

def get(url):
    req=Request(url,headers={'User-Agent':'SplitForever/0.1 (TMUF desktop HUD)'})
    with urlopen(req,timeout=7) as res:
        trace.event('tmx_response',status=res.status,image='/image/' in url)
        return res.read(2000000)

def exchange(uid):
    failures=0
    for host in ('tmnf.exchange','tmuf.exchange'):
        root='https://'+host
        query=urlencode({'uid':uid,'fields':'TrackId,UId'})
        try:
            obj=json.loads(get(root+'/api/tracks?'+query))
            for row in obj['Results']:
                if row['UId']==uid and int(row['TrackId'])>0:
                    tid=str(int(row['TrackId']))
                    return root+'/trackreplayshow/'+tid,root+'/trackshow/'+tid+'/image/1'
        except (OSError,ValueError,KeyError,TypeError) as exc:
            trace.error('tmx_response',exc)
            failures+=1
    raise ValueError('TMX lookup incomplete' if failures else 'No matching TMX UID')

def player_url(pid):
    if not re.fullmatch('[0-9]{1,10}',pid):
        raise ValueError('Enter a numeric Kacky player ID')
    return 'https://kackiestkacky.com/hunting/editions/players.php?pid='+pid+'&edition=0'

class Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.row=[]
        self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':
            self.row=[]
        if tag=='td':
            self.cell=''
    def handle_data(self,s):
        if self.cell is not None:
            self.cell+=s
    def handle_endtag(self,tag):
        if tag=='td' and self.cell is not None:
            self.row.append(' '.join(self.cell.split()))
            self.cell=None
        if tag=='tr' and self.row:
            self.rows.append(self.row)
            self.row=[]

def kk_number(name):
    m=re.search(r'kacky\s*#\s*(-?\d+)\b',clean(name),re.I)
    return m[1] if m else None

def parse_kk(page):
    table=Rows()
    table.feed(page)
    out={}
    for row in table.rows:
        if len(row)==3 and re.fullmatch(r'\d{4}-\d\d-\d\d',row[0]) and row[2].isdigit():
            out[kk_number(row[1])]='Rank #'+row[2]+'  /  '+row[0]
        elif len(row)==1:
            out[kk_number(row[0])]='Unfinished'
    out.pop(None,None)
    if not out:
        raise ValueError('No hunting rows. Open profile instead.')
    return out

def hunting(pid):
    # Page loads asynchronously. Use a temporary guest profile, never the user's cookies.
    url=player_url(pid)
    for env in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'):
        edge=Path(os.environ.get(env,'C:\\'))/'Microsoft/Edge/Application/msedge.exe'
        if edge.is_file():
            break
    else:
        raise ValueError('Edge unavailable. Open profile instead.')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        run=subprocess.run([str(edge),'--headless','--disable-extensions','--no-first-run',
                '--user-data-dir='+folder,'--virtual-time-budget=12000','--dump-dom',url],
                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=35,
                creationflags=subprocess.CREATE_NO_WINDOW)
        return parse_kk(run.stdout.decode('utf8','replace'))

def activity(name,active,left,image,now):
    state='Session '+duration(active)
    data={'details':('Driving '+clean(name)).encode()[:120].decode('utf8','ignore'),'state':state}
    if left>0:
        data['timestamps']={'end':int(now+left/1000)}
        data['state']+='   •   '+duration(left)+' left'
    if image:
        data['assets']={'large_image':image,'large_text':data['details']}
    return data

class Presence:
    def __init__(self,pid):
        self.pid=pid
        self.want=('',None)
        self.status='Off'
        threading.Thread(target=self.worker,daemon=True).start()
    def worker(self):
        pipe=None
        current=''
        while True:
            app,data=self.want
            try:
                if pipe and (app!=current or not data):
                    self.command(pipe,None)
                    pipe.close()
                    pipe=None
                if app and data:
                    if not pipe:
                        for i in range(10):
                            try:
                                pipe=open(r'\\.\pipe\discord-ipc-'+str(i),'r+b',buffering=0)
                                break
                            except OSError:
                                pass
                        if not pipe:
                            raise OSError
                        self.send(pipe,0,{'v':1,'client_id':app})
                        if self.receive(pipe).get('evt')!='READY':
                            raise ValueError
                        current=app
                    self.command(pipe,data)
                    self.status='Connected'
                else:
                    self.status='Off' if not app else 'Waiting for race'
            except Exception:
                self.status='Check Discord desktop and app ID'
                if pipe:
                    pipe.close()
                pipe=None
            time.sleep(15 if pipe else 3)
    def command(self,pipe,data):
        token=str(uuid.uuid4())
        self.send(pipe,1,{'cmd':'SET_ACTIVITY','nonce':token,'args':{'pid':self.pid,'activity':data}})
        while True:
            obj=self.receive(pipe)
            if obj.get('nonce')==token:
                if obj.get('evt')=='ERROR':
                    raise ValueError
                return
    @staticmethod
    def send(pipe,op,obj):
        b=json.dumps(obj).encode()
        pipe.write(struct.pack('<II',op,len(b))+b)
    def receive(self,pipe):
        def exact(n):
            buf=bytearray()
            while len(buf)<n:
                part=pipe.read(n-len(buf))
                if not part:
                    raise EOFError
                buf.extend(part)
            return bytes(buf)
        while True:
            op,n=struct.unpack('<II',exact(8))
            if n>1048576 or op==2:
                raise ValueError
            obj=json.loads(exact(n))
            if op==3:
                self.send(pipe,4,obj)
            elif op==1:
                return obj
