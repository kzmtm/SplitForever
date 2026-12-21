import json, tempfile, unittest, sys, threading
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace as NS
from diagnostics import Trace,Samples,export
from core import Frame,Ledger

class Diagnostics(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.log=Trace()
        self.log.begin('hud',self.home)

    def read(self):
        return [json.loads(s) for s in export(self.home).read_text().splitlines()]

    def test_privacy_and_merge(self):
        setup=Trace()
        setup.begin('setup',self.home)
        setup.event('dll_pass')
        setup.stop()
        for name in ('error.log','settings.json','maps.sqlite3','hunting-123.json'):
            (self.home/name).write_text('PRIVATE')
        try:
            raise OSError(5,'PRIVATE login',r'C:\Users\PRIVATE')
        except OSError as exc:
            self.log.error('job',exc)
        data=self.read()
        self.assertNotIn('PRIVATE',json.dumps(data))
        self.assertIn('dll_pass',[x['event'] for x in data])
        self.assertEqual(data[-1]['errno'],5)
        self.assertEqual([x['utc'] for x in data],sorted(x['utc'] for x in data))

    def test_race(self):
        l=Ledger(':memory:')
        self.addCleanup(l.db.close)
        f=Frame((1,),'PRIVATE',-100,0,inputs=(False,True,True,False,32500))
        h=NS(f=f,ledger=l,mode=NS(last=NS(rect=(0,0,3440,1440),target=(0,0,3440,1440),
             exclusive=False),status='Borderless active',attempted=True),host=1,
             game=NS(stage='primary'),cfg={'borderless':True,'pid':'PRIVATE'},
             presence=NS(status='Off'),embedded=True,menu=None,juking=False)
        sm=Samples(self.log)
        l.step(f,0)
        l.bind(l.epoch,'Map_A')
        sm.update(h,0,True,(0,0,3440,1440))
        f.clock=0
        l.step(f,1)
        sm.update(h,1,True,(0,0,3440,1440))
        f.resp=1
        f.clock=100
        f.inputs=(True,False,False,True,-30000)
        l.step(f,1.1)
        sm.update(h,1.1,False,None)
        sm.update(h,1.5,False,None)
        data=self.read()
        self.assertNotIn('PRIVATE',json.dumps(data))
        self.assertEqual([x['steer'] for x in data if x['event']=='controls'],[32500])
        self.assertEqual([x['client'] for x in data if x['event']=='display'],[[0,0,3440,1440]])
        race=[x for x in data if x['event']=='race']
        self.assertEqual(race[0]['phase'],'countdown')
        self.assertEqual(race[-1]['total_ms_resp'],[100,1])
        self.assertEqual(race[-1]['uid'],'Map_A')

    def test_rotation_and_partial_line(self):
        with patch('diagnostics.LIMIT',550):
            for i in range(60):
                self.log.event('probe',n=i)
        with self.log.path.open('ab') as f:
            f.write(b'{"broken":')
        rows=self.read()
        self.assertEqual(rows[-1]['n'],59)
        self.assertLess(len(rows),60)
        self.assertTrue((self.home/'debug.log.1').exists())

    def test_missing_stop(self):
        second=Trace()
        second.begin('hud',self.home)
        second.stop()
        self.assertIn('previous_hud_stop_not_recorded',[r['event'] for r in self.read()])
        self.assertFalse((self.home/'hud.running').exists())

    def test_paused(self):
        self.log.enabled=False
        self.log.event('controls',steer=500)
        self.log.stop()
        self.assertEqual([r['event'] for r in self.read()],['start','stop'])

    def test_thread_writes(self):
        def job():
            for i in range(20):
                self.log.event('test',sample=i)
        workers=[threading.Thread(target=job) for _ in range(4)]
        for t in workers:t.start()
        for t in workers:t.join()
        self.assertEqual(len(self.read()),81)

    def test_setup_without_game(self):
        with tempfile.TemporaryDirectory() as d:
            setup=Trace()
            setup.begin('setup',Path(d))
            setup.error('dll_check',RuntimeError('PRIVATE'))
            self.assertIn('dll_check',export(Path(d)).read_text())
