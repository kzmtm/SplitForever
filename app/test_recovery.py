import importlib.util,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import setup_hud,wizard

class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('overlay_test',Path(__file__).with_name('overlay.py'))
        cls.mod=importlib.util.module_from_spec(spec)
        with patch.object(sys,'argv',['overlay.py','--demo']):
            spec.loader.exec_module(cls.mod)

    def setUp(self):
        h=self.h=self.mod.Dashboard.__new__(self.mod.Dashboard)
        h.root=Mock()
        h.game=Mock(pid=12345)
        h.embedded=False
        h.menu=Mock()
        h.menu_hidden=True
        h.menu_away=1
        h.clickthrough=Mock()
        h.geometry=Mock()
        h.cfg={}
        h.host=None

    def test_hud_focus_restores_before_menu(self):
        h=self.h
        h.root.state.return_value='withdrawn'
        h.sync_visibility(os.getpid(),8)
        h.root.deiconify.assert_called_once()
        h.menu.deiconify.assert_called_once()
        self.assertFalse(h.menu_hidden)
        h.root.withdraw.assert_not_called()
    def test_no_focus_gap(self):
        h=self.h
        h.sync_visibility(0,3)
        h.root.withdraw.assert_not_called()
    def test_alt_tab(self):
        h=self.h
        h.sync_visibility(99999999,3)
        h.root.withdraw.assert_called_once()
    def test_hotkey_restore(self):
        h=self.h
        h.menu=None
        h.root.state.return_value='iconic'
        h.show_hud(reset=True)
        h.root.deiconify.assert_called_once()
        h.root.lift.assert_called_once()
        h.geometry.assert_called_once()
        self.assertEqual(h.cfg,dict(x=24,y=64,scale=100))
    def test_layout_preserved(self):
        h=self.h
        h.saved_layout=dict(x=130,y=50,scale=80,embed=True)
        h.recover=True
        h.cfg.update(x=24,y=64,scale=100,embed=False,media=True)
        with tempfile.TemporaryDirectory() as d,patch.object(self.mod,'DEMO',False):
            h.path=Path(d)/'settings.json'
            h.save()
            self.assertEqual(json.loads(h.path.read_text()),dict(h.saved_layout,media=True))
        self.assertEqual(wizard.plan('recover')[0][1],['setup_hud.py','--direct','--floating','--recover'])
    def test_windowed_runtime_checked(self):
        with patch('setup_hud.subprocess.run') as run,patch('builtins.print'):
            run.return_value.returncode=0
            setup_hud.check_runtime(Path('install'))
            self.assertEqual([c.args[0][0].name for c in run.call_args_list],['python.exe','pythonw.exe'])
            for c in run.call_args_list:
                compile(c.args[0][-1],'<check>','exec')
