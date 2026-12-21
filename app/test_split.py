import io,sys,tempfile,unittest,hashlib,json,zipfile,struct
from pathlib import Path
from unittest.mock import patch,MagicMock
from core import *
import services as svc
import setup_hud as installer

class Timing(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'maps.db'
        self.l=Ledger(self.path)
        self.addCleanup(self.l.db.close)
        self.t=0
    def sample(self,ms,resp=0,visit=1,drive=True):
        self.t+=0.1
        self.l.step(Frame((visit,1),'Same',ms,resp,drive=drive),self.t)
    def test_countdown(self):
        for ms in (-3000,-50,0,100,200,200,-3000,-100,0,100):
            self.sample(ms)
        self.assertEqual(self.l.pending,[300,0])
    def test_separate_and_reload(self):
        l=self.l
        self.sample(0)
        l.bind(l.epoch,'Map')
        self.sample(100,2)
        self.sample(0,0,2)
        l.bind(l.epoch,'map')
        self.sample(90,1,2)
        self.sample(0)
        self.sample(50)
        l.bind(l.epoch,'Map')
        self.assertEqual(l.session,{'Map':[150,2],'map':[90,1]})
        self.assertEqual(l.active,240)
        fresh=Ledger(self.path)
        self.addCleanup(fresh.db.close)
        fresh.step(Frame((1,1),'Same',0,0),0)
        fresh.bind(fresh.epoch,'Map')
        self.assertEqual(fresh.total,[150,2])
        self.assertEqual(fresh.session['Map'],[0,0])
    def test_late_link(self):
        self.sample(0)
        old=self.l.epoch
        self.sample(100)
        self.sample(100,0,3)
        self.assertFalse(self.l.bind(old,'A'))
        self.assertEqual(self.l.pending,[0,0])
        self.assertFalse(self.l.bind(self.l.epoch,'../file'))
    def test_pause_reset(self):
        self.sample(100)
        self.sample(200,1)
        self.sample(500,4,drive=False)
        self.sample(700,5)
        self.sample(800,6)
        self.sample(8000,1000)
        self.sample(-100)
        self.assertEqual(self.l.pending,[200,2])
    def test_optional_restart(self):
        self.l.restarts=True
        for x in (0,100,-3000,-2000,0,100):
            self.sample(x)
        self.assertEqual(self.l.pending,[200,1])
    def test_header_validation(self):
        buf=b'GBX<ident uid="Ab_12-4" name="A &amp; B" />'
        self.assertEqual(identity(buf,'A & B'),'Ab_12-4')
        self.assertIsNone(identity(buf,'Other'))
        self.assertIsNone(identity(buf+buf.replace(b'Ab',b'Cd'),'A & B'))

class Integrations(unittest.TestCase):
    def test_exchange(self):
        with patch.object(svc,'get',side_effect=[b'{"Results":[{"UId":"abc","TrackId":5}]}',
                                                b'{"Results":[{"UId":"ABC","TrackId":6}]}']):
            self.assertEqual(svc.exchange('ABC'),('https://tmuf.exchange/trackreplayshow/6',
                                                   'https://tmuf.exchange/trackshow/6/image/1'))
    def test_hunting(self):
        page='<tr><td>2022-04-20</td><td><a>Kackiest&nbsp;Kacky #41</a></td><td>245</td></tr><tr><td>Kackiest Kacky #0</td></tr>'
        self.assertEqual(svc.parse_kk(page),{'41':'Rank #245  /  2022-04-20','0':'Unfinished'})
    def test_discord(self):
        act=svc.activity('$f00Map',10000,5000,'image',1000)
        self.assertEqual(act['timestamps']['end'],1005)
        self.assertIn('00:00:10',act['state'])
        self.assertNotIn('timestamps',svc.activity('Map',0,0,'',1000))
        wire=io.BytesIO()
        svc.Presence.send(wire,1,act)
        wire.seek(0)
        self.assertEqual(svc.Presence.receive(None,wire),act)
    def test_feed(self):
        files=installer.resources()
        meta=json.loads(files['/index.json'])['products']['SplitForever']['versions']['0.5.0']
        data=files['/SplitForever-0.5.0.zip']
        self.assertEqual(meta['hash_sha256'],hashlib.sha256(data).hexdigest())
        dll=zipfile.ZipFile(io.BytesIO(data)).read(meta['executable'])
        pe=struct.unpack_from('<I',dll,60)[0]
        self.assertEqual(dll[pe:pe+6],b'PE\0\0L\1')
        self.assertIn('tmforever.exe'.encode('utf-16le'),dll)
    def test_windows_export(self):
        import verify
        dll=(installer.SRC/'SplitForever.dll').read_bytes()
        self.assertEqual(hashlib.sha256(dll).hexdigest(),verify.EXPECTED)
        pe=struct.unpack_from('<I',dll,60)[0]
        def u32(pos):
            return struct.unpack_from('<I',dll,pos)[0]
        def offset(rva):
            for i in range(struct.unpack_from('<H',dll,pe+6)[0]):
                hdr=pe+248+i*40
                if 0<=rva-u32(hdr+12)<u32(hdr+16):
                    return rva-u32(hdr+12)+u32(hdr+20)
            self.fail('unmapped RVA')
        table=offset(u32(pe+120))
        self.assertEqual(u32(table+16),1)
        self.assertEqual(u32(table+20),1)
        entry=offset(u32(offset(u32(table+28))))
        self.assertEqual(dll[entry],0xc3)
    def test_config(self):
        for raw in ('servers: []\n','servers:\n- old\n','servers:\n  - old\n','other: 1\n'):
            out=installer.configure(raw)
            self.assertEqual(installer.configure(out),out)
            self.assertIn(installer.URL,out)
            if 'old' in raw:
                self.assertIn('old',out)
        with self.assertRaises(ValueError):
            installer.configure('servers: [old]\n')
    def test_game_layout(self):
        import ctypes as c
        with patch.object(c,'WinDLL',MagicMock(),create=True):
            import telemetry
        game=object.__new__(telemetry.Game)
        game.base=0x400000
        for delta in (0,0x1660):
            b=game.base+delta
            mem={b+0x9560cc:100000,100000:200000,200000+28:300000,
                 300000+0x124:32768,b+0x968c44:400000,400000+0x454:500000,
                 b+0x972eb8:600000,600000+0x198:700000,300000+0x2b0:-2000,
                 500000+0x340:0,300000+0x33c:0,b+0x967524:200,500000+0x518:800000,
                 800000+0xc8:35000,700000+0x108:struct.pack('<II',4,900000),
                 900000:'Test'.encode('utf-16le')}
            def read(p,n):
                if p not in mem:
                    raise ValueError
                x=mem[p]
                return x if isinstance(x,bytes) else struct.pack('<i',x)
            game.read=read
            frame=game.frame()
            self.assertEqual((frame.name,frame.clock,frame.left),('Test',-2000,35000))
            mem[b+0x967524]=500
            self.assertFalse(game.frame().drive)
            mem[300000+0x124]=32
            self.assertIsNone(game.frame())

if __name__=='__main__':
    unittest.main()
