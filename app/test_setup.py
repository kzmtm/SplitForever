from unittest import TestCase
from unittest.mock import patch
import tempfile,threading
from pathlib import Path
import setup_hud as sh

class Host:
    def __init__(self):
        self.running=threading.Event()
        self.completed=threading.Event()
    def serve_forever(self):
        self.running.set()
        self.completed.wait(3)
    def shutdown(self):
        self.completed.set()

class Relaunch(TestCase):
    def run_session(self,cfg,initial,reuse,edit=False):
        host=Host()
        def respond(prompt):
            if 'Continue?' in prompt:
                self.assertFalse(reuse)
                return 'y'
            self.assertTrue(host.running.wait(1))
            if reuse:
                self.assertEqual(cfg.read_bytes(),initial)
            if edit:
                cfg.write_bytes(cfg.read_bytes()+b'newSetting: true\n')
            return ''
        with patch('builtins.input',side_effect=respond),patch('builtins.print'):
            sh.feed_session(cfg,host)
        self.assertTrue(host.completed.is_set())
        self.assertEqual(cfg.read_bytes(),initial+(b'newSetting: true\n' if edit else b''))
    def test_relaunch(self):
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/'config.yaml'
            for fmt in ["servers:\n- '{}'\n",'servers:\r\n  - "{}"\r\n','servers:\n  - {}\n','servers: [other, "{}"]\n']:
                old=fmt.format(sh.URL).encode()
                cfg.write_bytes(old)
                for _ in range(2):
                    self.run_session(cfg,old,True)
                self.assertFalse(cfg.with_name('config.before-SplitForever.yaml').exists())
    def test_normal(self):
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/'config.yaml'
            old=b'\xef\xbb\xbfservers:\r\n  - another\r\n'
            cfg.write_bytes(old)
            self.run_session(cfg,old,False)
            self.run_session(cfg,old,False,True)
    def test_comments(self):
        old='# '+sh.URL+'\nservers:\n  - another\nbackup:\n  - '+sh.URL+'\n'
        self.assertNotEqual(sh.configure(old),old)
        self.assertEqual(sh.without_feed(sh.configure(old)),old)
