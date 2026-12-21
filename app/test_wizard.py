import io,queue,tempfile,unittest
from unittest.mock import patch,MagicMock
from pathlib import Path
import wizard,setup_hud
from test_setup import Host

class WizardTests(unittest.TestCase):
    def test_jobs(self):
        self.assertEqual([a for _,a in wizard.plan('loader',True,True,'some path/config.yaml')],
            [['setup_hud.py','--extras'],['setup_hud.py','--media'],['setup_hud.py','--config','some path/config.yaml']])
        self.assertEqual(wizard.plan('direct')[0][1],['setup_hud.py','--direct'])
        self.assertEqual(wizard.plan('floating')[0][1],['setup_hud.py','--direct','--floating'])
        self.assertEqual(wizard.plan('core')[0][1],['setup_hud.py','--core'])
        for key in wizard.TOOLS:
            self.assertEqual(wizard.plan(key,True,True),[wizard.TOOLS[key]])
    def test_entry(self):
        self.assertEqual([p.name for p in wizard.ROOT.parent.glob('*.cmd')],['Setup.cmd'])
        for item in setup_hud.MODULES:
            self.assertTrue((wizard.ROOT/item).is_file())
            self.assertNotIn(item,('maps.sqlite3','settings.json'))
    def test_gui_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/'config.yaml'
            for initial in (b'servers:\n  - example\n',('servers:\n  - '+setup_hud.URL+'\n').encode()):
                cfg.write_bytes(initial)
                host=Host()
                def finish():
                    self.assertTrue(host.running.wait(1))
                    self.assertEqual(cfg.read_text().count(setup_hud.URL),1)
                    cfg.write_bytes(cfg.read_bytes()+b'added: true\n')
                    return '\n'
                with patch('sys.stdin') as inp,patch('sys.stdout',new_callable=io.StringIO) as out:
                    inp.readline.side_effect=finish
                    setup_hud.feed_session(cfg,host,wizard=True)
                    self.assertIn('SF_FEED_READY',out.getvalue())
                self.assertEqual(cfg.read_bytes(),initial+b'added: true\n')
                self.assertTrue(host.completed.is_set())
    def test_stop_on_error(self):
        events=queue.Queue()
        with patch('wizard.subprocess.Popen') as proc:
            proc.return_value.__enter__.return_value.wait.return_value=1
            wizard.run(wizard.plan('loader',True,True),events)
            self.assertEqual(proc.call_count,1)
            self.assertEqual(list(events.queue)[-1][0],'error')
    def test_ready_and_success(self):
        events=queue.Queue()
        with patch('wizard.subprocess.Popen') as proc:
            child=proc.return_value.__enter__.return_value
            child.stdout=['test\n','SF_FEED_READY\n']
            child.wait.return_value=0
            wizard.run(wizard.plan('loader'),events)
            self.assertEqual([key for key,_ in events.queue],['step','log','ready','done'])
    def test_pages(self):
        with patch('wizard.tk') as tk,patch('wizard.ttk'),patch('wizard.ScrolledText'),patch('wizard.threading.Thread'):
            w=wizard.Wizard(MagicMock())
            for key in wizard.MODES:
                w.mode.get.return_value=key
                w.options()
                w.start(wizard.plan(key))
                stream=io.StringIO()
                w.events.put(('ready',stream))
                w.poll()
                w.stop_feed()
                self.assertEqual(stream.getvalue(),'\n')
                w.events.put(('done','ok'))
                w.poll()
                self.assertFalse(w.busy)
