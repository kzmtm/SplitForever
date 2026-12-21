import unittest,tempfile
from pathlib import Path
from core import Ledger,Frame
from cloud_sync import ProfileLedger

class SyncTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home=Path(d.name)
        self.a=self.device('a')
        self.b=self.device('b')

    def device(self,n,pid='1234'):
        x=ProfileLedger(self.home/n,pid)
        self.addCleanup(x.db.close)
        return x

    def drive(self,x,uid,ms,resp,n,estimated=False):
        x.step(Frame((1,uid),'Same map name',0,0),1)
        self.assertTrue(x.bind(x.epoch,uid,estimated))
        x.add(ms,resp)
        x.pending_fins=n
        x.flush()

    def test_concurrent(self):
        a,b=self.a,self.b
        self.drive(a,'Ab',200,1,1)
        self.drive(b,'Ab',300,3,2)
        one=a.snapshot()
        b.merge([one,one])
        self.assertEqual(b.total,[500,4])
        self.assertEqual(b.session_values(),[300,3])
        self.assertEqual(b.browser_stats()['Ab'],(500,3))
        self.assertEqual(b.stats('Ab'),(500,3))
        a.merge([b.snapshot()])
        self.assertEqual(a.total,[500,4])
        a.add(50,1)
        a.flush()
        b.merge([a.snapshot(),one])
        self.assertEqual(b.total,[550,5])
        c=self.device('b')
        self.assertEqual(c.stats('Ab'),(550,3))
        self.assertEqual(c.stats('ab'),(0,0))
        self.drive(c,'Ab',10,1,0)
        self.assertEqual(c.total,[560,6])
        self.assertEqual(c.snapshot()['maps']['Ab'],[310,4,2])

    def test_provisional(self):
        self.drive(self.a,'XYZ',400,3,2,True)
        self.assertFalse(self.a.snapshot()['maps'])
        self.a.bind(self.a.epoch,'xyz')
        self.assertEqual(self.a.snapshot()['maps'],{'xyz':[400,3,2]})

    def test_favorites(self):
        a,b=self.a,self.b
        a.star('1234','A')
        b.star('1234','B')
        orig=a.snapshot()
        b.merge([orig])
        self.assertEqual(b.favorites('1234'),{'A','B'})
        b.star('1234','A')
        a.merge([b.snapshot()])
        self.assertEqual(a.favorites('1234'),{'B'})
        self.assertFalse(a.favorites('1'))
        b.merge([orig])
        self.assertEqual(b.favorites('1234'),{'B'})

    def test_wrong_account(self):
        x=self.device('x','12')
        with self.assertRaises(ValueError):
            self.a.merge([x.snapshot()])
        with self.assertRaises(ValueError):
            self.device('a','12')

    def test_import(self):
        l=Ledger(':memory:')
        self.addCleanup(l.db.close)
        self.drive(l,'A',100,2,1)
        l.star('1234','A')
        l.star('7','B')
        self.a.import_local(l)
        self.assertEqual(self.a.favorites('1234'),{'A'})
        self.assertEqual(self.a.stats('A'),(100,1))
        with self.assertRaises(ValueError):
            self.a.import_local(l)

    def test_directory(self):
        from cloud_sync import Sync,Folder
        a,b=Sync(self.a,Folder(self.home)),Sync(self.b,Folder(self.home))
        def sync(x):
            x.tick(0,True)
            x.running.join(2)
            x.tick(1)
        self.drive(self.a,'A',600,4,1)
        self.drive(self.b,'A',200,1,2)
        sync(a)
        sync(b)
        sync(a)
        self.assertEqual(self.a.total,[800,5])
        self.assertEqual(self.b.stats('A'),(800,3))
        self.assertEqual(len(list((self.home/'SplitForever'/'1234').glob('*.json'))),2)
        a.transport=Folder(self.home/'offline')
        self.a.add(40,2)
        sync(a)
        self.assertIn('failed',a.status)
        a.transport=Folder(self.home)
        sync(a)
        sync(b)
        self.assertEqual(self.b.total,[840,7])
        self.assertEqual(self.a.stats('A'),(840,3))

    def test_account_and_reconnect(self):
        from cloud_sync import first_link,set_player
        from types import SimpleNamespace
        local=Ledger(self.home/'maps.sqlite3')
        self.addCleanup(local.db.close)
        self.drive(local,'Map01',490,2,1)
        linked=first_link(self.home,'1234',local,True)
        h=SimpleNamespace(path=self.home/'settings.json',cfg={'sync_folders':{'1234':str(self.home)}},ledger=linked,cloud=None)
        set_player(h,'1234')
        self.assertEqual(h.ledger.stats('Map01'),(490,1))
        self.drive(h.ledger,'Map01',100,1,0)
        set_player(h,'99')
        self.assertIsNone(h.cloud)
        self.assertEqual(h.ledger.stats('Map01'),(490,1))
        other=first_link(self.home,'99',h.ledger,False)
        other.db.close()
        set_player(h,'99')
        self.assertEqual(h.ledger.stats('Map01'),(0,0))
        h.cfg['sync_folders'].clear()
        set_player(h,'1234')
        self.assertIsNone(h.cloud)
        self.assertEqual(h.ledger.stats('Map01'),(590,1))
        h.cfg['sync_folders']['1234']=str(self.home)
        set_player(h,'1234')
        self.assertIsNotNone(h.cloud)
        self.assertEqual(h.ledger.stats('Map01'),(590,1))
        h.ledger.db.close()

    def test_stale_and_corrupt(self):
        from cloud_sync import Folder
        self.drive(self.a,'M',100,1,1)
        a=self.a.snapshot()
        self.b.merge([a])
        with self.assertRaises(ValueError):
            self.b.merge([dict(a,rev=a['rev']+1,maps={})])
        self.assertEqual(self.b.stats('M'),(100,1))
        f=Folder(self.home)
        f.exchange(a)
        (self.home/'SplitForever'/'1234'/(self.a.device+'.json')).write_text('{')
        with self.assertRaises(ValueError):
            f.exchange(self.b.snapshot())
        self.assertEqual(self.b.stats('M'),(100,1))
