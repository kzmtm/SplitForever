import importlib.util,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import preferences

class Persistence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('hud_saved',Path(__file__).with_name('overlay.py'))
        cls.module=importlib.util.module_from_spec(spec)
        with patch.object(sys,'argv',['overlay.py','--demo']):
            spec.loader.exec_module(cls.module)

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h=self.h=self.module.Dashboard.__new__(self.module.Dashboard)
        h.path=Path(tmp.name)/'settings.json'
        h.cfg=dict(x=1550,y=725,scale=115,keyscale=145,keyx=1100,keyy=75,embed=True,
                   showstats=True,showkeys=True,media=False,medal=True,colors={'left':'#abcdef'})
        h.saved_layout=h.cfg.copy()
        h.root=Mock()
        h.host=7
        h.keys_panel=Mock()
        h.menu=None
        h.embedded=False
        h.medal_active=True
        h.copies=Mock()
        h.demo=h.recover=h.juking=False
        h.test_until=h.until=0
        h.clickthrough=Mock()
        h.popup=Mock()
        self.win=Mock()
        self.win.screen.return_value=(0,0,800,600)
        self.win.attach.return_value=True
        for ctx in [patch.object(self.module,'win',self.win,create=True),patch.object(self.module,'DEMO',False)]:
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_restart_and_resize(self):
        h=self.h
        before=h.cfg.copy()
        h.geometry()
        self.assertNotEqual(h.shown_xy,(1550,725))
        h.save()
        h.cfg=preferences.read(h.path)
        self.assertEqual(h.cfg,before)
        self.win.screen.return_value=(0,0,2560,1440)
        h.geometry()
        self.assertEqual(h.shown_xy,(1550,725))

    def test_refresh_reattaches_without_reset(self):
        h=self.h
        h.restore_visibility()
        self.win.attach.assert_not_called()
        self.assertFalse(h.embedded or h.use_embed)
        self.assertIsNone(h.keys_panel.current)
        self.assertEqual(h.cfg,h.saved_layout)
        h.restore_visibility()
        self.assertEqual(h.copies.reset.call_count,2)

    def test_explicit_reset_is_saved(self):
        h=self.h
        h.restore_visibility(reset=True)
        data=preferences.read(h.path)
        self.assertEqual((data['x'],data['y'],data['keyscale']),(24,64,100))
        self.assertTrue(data['medal'])

    def test_backup_and_interrupted_write(self):
        h=self.h
        h.save()
        h.cfg['scale']=95
        with patch.object(Path,'replace',side_effect=PermissionError):
            self.assertFalse(h.save())
        self.assertEqual(preferences.read(h.path)['scale'],115)
        self.assertTrue(h.save())
        self.assertEqual(preferences.read(h.path)['scale'],95)
        h.path.write_text('{')
        self.assertEqual(preferences.read(h.path)['scale'],115)

    def test_recovery_edits_only(self):
        h=self.h
        h.recover=True
        h.cfg.update(x=24,y=64,embed=False,keyscale=100)
        h.temporary_layout=h.cfg.copy()
        h.cfg.update(x=300,keyscale=130)
        h.save()
        data=preferences.read(h.path)
        self.assertEqual((data['x'],data['y'],data['keyscale'],data['embed']),(300,64,130,True))

    def test_menu_autosave(self):
        h=self.h
        h.menu=Mock()
        h.checks={'medal':Mock(),'showkeys':Mock()}
        for flag in h.checks.values():
            flag.get.return_value=False
        h.save()
        self.assertFalse(preferences.read(h.path)['medal'])
        self.assertFalse(preferences.read(h.path)['showkeys'])
