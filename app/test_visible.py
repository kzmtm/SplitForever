import importlib.util,json,sys,tempfile,unittest
from unittest.mock import MagicMock,patch,Mock
from pathlib import Path
import setup_hud,preferences,shutil

class Visibility(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=Path(tmp.name)
        for filename in setup_hud.MODULES:
            shutil.copyfile(setup_hud.SRC/filename,home/filename)
        settings=dict(x=57,y=121,keyx=300,keyy=633,scale=90,keyscale=80,
                      dock_inputs=False,medal=True,embed=True,showkeys=True,showstats=True)
        preferences.write(home/'settings.json',settings)
        t=MagicMock()
        t.focused.return_value=311
        t.key.return_value=t.c.get_last_error.return_value=0
        t.api.return_value.return_value=1
        t.Game.return_value.frame.return_value=None
        t.Game.return_value.pid=311
        w=self.win=MagicMock()
        w.screen.return_value=(0,0,1920,1080)
        w.game_window.return_value=45
        w.attach.return_value=True
        w.detach.return_value=True
        w.Desktop.return_value.inspect.return_value=None
        w.focused.return_value=311
        tk=MagicMock()
        tk.Toplevel.side_effect=lambda *args:MagicMock()
        root=tk.Tk.return_value
        root.winfo_screenwidth.return_value=1920
        root.winfo_screenheight.return_value=1080
        root.state.return_value='normal'
        tk.Canvas.return_value.bbox.return_value=(1,1,5,5)
        for ctx in [patch.dict(sys.modules,{'telemetry':t,'windowing':w}),patch.object(sys,'argv',['overlay.py','311'])]:
            ctx.start()
            self.addCleanup(ctx.stop)
        spec=importlib.util.spec_from_file_location('installed_overlay',home/'overlay.py')
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.Presence=MagicMock()
        mod.Presence.return_value.status='Off'
        mod.tk=tk
        self.h=mod.Dashboard(root)
        self.addCleanup(self.h.ledger.db.close)

    def test_no_early_attachment(self):
        h=self.h
        self.assertTrue(h.keys_panel.visible)
        self.win.attach.assert_not_called()
        start=h.stable_since
        self.win.screen.return_value=(0,0,1280,720)
        h.settle_window(45,start+1.6)
        self.win.attach.assert_not_called()
        h.settle_window(45,start+3.3)
        h.keys_panel.update(True,None)
        self.assertFalse(h.embedded or h.keys_panel.attached)
        h.copies.sync(h,True)
        self.assertEqual(set(h.copies.views),{'HUD','inputs'})
        for call in self.win.attach.call_args_list:
            self.assertIsNot(call.args[0],h.root)
            self.assertIsNot(call.args[0],h.keys_panel.window)
        self.assertEqual(self.win.attach.call_count,2)

    def test_live_repair(self):
        h=self.h
        h.settle_window(45,h.stable_since+2)
        h.keys_panel.update(True,None)
        h.copies.sync(h,True)
        h.menu=Mock()
        h.refresh_capture=Mock()
        h.checks={k:Mock() for k in ('showkeys','showstats','capture','embed','medal','borderless')}
        for v in h.checks.values():
            v.set.side_effect=lambda val,v=v:setattr(v.get,'return_value',val)
        h.cfg.update(showstats=False,showkeys=False)
        h.show_panels()
        self.assertFalse(h.copies.views)
        self.win.detach.assert_not_called()
        self.assertFalse(h.embedded or h.medal_active or h.keys_panel.attached)
        h.keys_panel.update(True,None)
        self.assertTrue(h.keys_panel.visible)
        saved=preferences.read(h.path)
        self.assertTrue(saved['showstats'] and saved['showkeys'] and saved['borderless'])
        self.assertFalse(saved['medal'] or saved['capture'] or saved['embed'])
        self.assertEqual((saved['x'],saved['keyx'],saved['scale']),(57,300,90))
        h.menu=None
        h.settle_window(45,h.stable_since+10)
        self.assertEqual(self.win.attach.call_count,2)

    def test_failed_attach_keeps_input_floating(self):
        h=self.h
        self.win.attach.side_effect=[True,False]
        h.settle_window(45,h.stable_since+2)
        h.keys_panel.update(True,None)
        h.copies.sync(h,True)
        self.assertTrue(h.copies.failed)
        self.assertEqual(list(h.copies.views),['HUD'])
        self.win.attach.side_effect=None
        h.copies.retry_at['inputs']=0
        h.copies.sync(h,True)
        self.assertEqual(set(h.copies.views),{'HUD','inputs'})
        self.assertFalse(h.copies.failed)
        self.assertTrue(h.keys_panel.visible)
        self.assertFalse(h.embedded or h.keys_panel.attached)

    def test_docked_keys_below_playback(self):
        h=self.h
        h.cfg.update(media=True,dock_inputs=True,showkeys=True)
        h.cfg['colors'].update(gas='#00ff00',left='#ff66cc')
        h.geometry()
        h.keys_panel.update(True,None)
        self.assertFalse(h.keys_panel.visible)
        import core
        h.f=core.Frame((1,2),"Map",10,0,inputs=(False,False,False,False,0))
        self.win.key.side_effect=lambda vk:0x8000 if vk in (37,38) else 0
        h.canvas.create_rectangle.reset_mock()
        h.paint()
        keys=[x for x in h.canvas.create_rectangle.call_args_list if x.args[1]>=(128+68)*h.s]
        self.assertEqual(len(keys),10)
        fills=[k.kwargs['fill'] for k in keys]
        self.assertIn('#00ff00',fills)
        self.assertIn('#ff66cc',fills)
        self.assertTrue(h.cfg['medal'])

    def test_dock_and_separate_survive_save(self):
        h=self.h
        h.checks={'showkeys':Mock()}
        h.refresh_capture=Mock()
        h.cfg.update(showkeys=False,media=True)
        for dock in (True,False):
            h.toggle_inputs()
            h.keys_panel.update(True,None)
            saved=preferences.read(h.path)
            self.assertEqual(saved['dock_inputs'],dock)
            self.assertEqual(h.keys_panel.visible,not dock)
            self.assertTrue(all(saved[k] for k in ('medal','media','showkeys','showstats')))
            self.assertEqual((saved['keyx'],saved['keyy']),(300,633))

    def visit(self,name='Kackiest Kacky #200',online=True,live=None):
        from core import Frame
        h=self.h
        h.cfg.update(pid='999999',tmx=False)
        h.game.detect.return_value=live
        h.game.frame.return_value=Frame((1,2),name,0,0,online=online)
        h.tick()
        return h.ledger.uid

    def test_join_and_rotate_signed_maps(self):
        import club
        h=self.h
        data=club.catalog([(['missing'],[('maps.php?uid=Ab','Kackiest Kacky #-200'),
                                         ('maps.php?uid=AB','Kackiest Kacky #200')])])
        club.persist(h.path.parent,'999999',data)
        self.assertEqual(self.visit('$i$f00Kackiest Kacky #−200'),'Ab')
        self.assertEqual(self.visit(),'AB')
        self.assertEqual(self.visit('Kackiest Kacky #-200'),'Ab')
        self.assertIsNone(self.visit('Kackiest Kacky #20'))
        self.assertIsNone(self.visit('Kackiest Kacky #200 edit'))
        self.assertIsNone(self.visit('Copy Kackiest Kacky #200'))

    def test_local_history_and_online_transition(self):
        h=self.h
        h.ledger.db.execute("INSERT INTO maps VALUES('A','Kackiest Kacky #200',456,3)")
        self.assertIsNone(self.visit('$iKackiest Kacky #200',online=False))
        self.assertEqual(self.visit('$iKackiest Kacky #200'),'A')
        self.assertEqual(h.ledger.total,[456,3])

    def test_conflicts_and_live_precedence(self):
        h=self.h
        h.ledger.db.execute("INSERT INTO maps VALUES('A','Kackiest Kacky #200',456,3)")
        h.data['999999']={'a':dict(name='Kackiest Kacky #200',n='200',uid='a')}
        self.assertIsNone(self.visit())
        h.lastcheck-=5
        self.assertEqual(self.visit(live='Live'),'Live')

    def test_disable_auto_link(self):
        self.h.cfg.update(autoLink=False)
        self.h.ledger.db.execute("INSERT INTO maps VALUES('A','Kackiest Kacky #200',456,3)")
        self.assertIsNone(self.visit())
        self.assertEqual(self.visit('Kackiest Kacky #4',live='Live'),'Live')

    def test_partial_profile_keeps_cache(self):
        h=self.h
        h.cfg['pid']='12'
        h.data['12']={uid:dict(n=uid,uid=uid,status='Unfinished') for uid in ('1','2')}
        h.events.put(('kk','12',{'1':h.data['12']['1']},''))
        h.poll()
        self.assertEqual(len(h.data['12']),2)
        self.assertIn('Kept cached',h.profile_messages['12'])

    def test_updated_player_during_fetch(self):
        h=self.h
        h.job=MagicMock()
        h.cfg['pid']='12'
        h.loadkk()
        h.cfg['pid']='34'
        h.loadkk()
        h.events.put(('kk','12',None,'Failed'))
        h.poll()
        self.assertEqual(h.job.call_args.args[:2],('kk','34'))
        self.assertEqual(h.fetching,'34')

    def test_async_refresh_only_matches_current_visit(self):
        h=self.h
        self.assertIsNone(self.visit())
        h.events.put(('kk','999999',{'A':dict(name='Kackiest Kacky #200',n='200',uid='A',status='Unfinished')},''))
        self.assertIsNone(self.visit('Kackiest Kacky #4'))
        h.events.put(('kk','999999',{'B':dict(name='Kackiest Kacky #4',n='4',uid='B',status='Unfinished')},''))
        self.assertEqual(self.visit('Kackiest Kacky #4'),'B')

    def test_solo_and_server_title_lookup(self):
        h=self.h
        l=h.ledger
        l.db.execute("INSERT INTO maps VALUES('First','Desert',7000,9)")
        self.assertEqual(self.visit('Desert',online=False),'First')
        self.assertTrue(l.estimated)
        self.assertEqual(l.total,[7000,9])
        l.add(300,2)
        l.flush()
        l.add(100,0)
        l.flush()
        self.assertEqual(l.stats('First'),(7000,0))
        self.assertIsNone(self.visit('desert'))
        self.assertEqual(self.visit('Desert'),'First')
        self.assertEqual(l.total,[7400,11])
        self.assertEqual(l.session_values(),[400,2])
        h.canvas.create_text.reset_mock()
        h.paint()
        self.assertIn('TOTAL ~',[c.kwargs['text'] for c in h.canvas.create_text.call_args_list])

    def test_late_uid_corrects_same_title(self):
        h=self.h
        l=h.ledger
        l.db.execute("INSERT INTO maps VALUES('One','Same',1000,2)")
        self.assertEqual(self.visit('Same'),'One')
        l.add(300,1)
        l.pending_fins=1
        l.flush()
        h.lastcheck-=5
        self.assertEqual(self.visit('Same',live='Two'),'Two')
        self.assertFalse(l.estimated)
        self.assertEqual(l.stats('Two'),(300,1))
        self.assertEqual(l.stats('One'),(1000,0))
        self.assertEqual(l.db.execute('SELECT COUNT(*) FROM title_visits').fetchone()[0],0)
        self.assertIsNone(self.visit('Other'))
        self.assertIsNone(self.visit('Same'))

    def test_disable_mid_visit_retains_pending(self):
        h=self.h
        l=h.ledger
        l.db.execute("INSERT INTO maps VALUES('One','Same',1000,2)")
        self.assertEqual(self.visit('Same'),'One')
        l.add(100,1)
        l.flush()
        h.cfg['autoLink']=False
        self.assertIsNone(self.visit('Same'))
        self.assertEqual(l.pending,[100,1])
        self.assertEqual(l.stats('One'),(1000,0))

    def test_compact_hud(self):
        from core import Frame
        h=self.h
        h.cfg.update(media=True,showstats=True,dock_inputs=False)
        h.geometry()
        self.assertEqual(h.stats_size,128)
        for left in (0,90000):
            h.f=Frame((1,2),'Race',500,1,left=left,gear=3,rpm=6170)
            h.canvas.reset_mock()
            h.paint()
            texts=[c.kwargs['text'] for c in h.canvas.create_text.call_args_list]
            self.assertFalse(any('RPM' in t or 'No time limit' in t or 'G 3' in t for t in texts))
            self.assertEqual('00:01:30' in texts,bool(left))
            self.assertIn('SESSION',texts)
            self.assertIn('TOTAL',texts)
            self.assertTrue(any(c.args==(14*h.s,128*h.s,322*h.s,188*h.s)
                                for c in h.canvas.create_rectangle.call_args_list))

    def test_switch_presets_without_restart(self):
        h=self.h
        h.cfg.update(media=True,showstats=True,showkeys=True,borderless=False)
        h.cfg.update(medal=False,capture=False)
        h.switch_capture()
        h.settle_window(45,20)
        h.settle_window(45,22)
        self.assertTrue(h.embedded)
        for medal,desktop in [(True,False),(False,True),(True,False),(False,True)]:
            h.cfg.update(medal=medal,capture=desktop)
            h.switch_capture()
            h.settle_window(45,25)
            h.settle_window(45,27)
            if medal:
                h.copies.sync(h,True)
            self.assertEqual(bool(h.copies.views),medal)
            self.assertTrue(h.keys_panel.visible)
            self.assertFalse(h.embedded or h.keys_panel.attached or h.use_borderless)
            self.assertEqual(h.stats_size,128)
            self.assertTrue(h.cfg['media'])
            self.assertEqual((h.cfg['keyx'],h.cfg['keyy']),(300,633))
        self.win.detach.assert_called_once_with(h.root)

    def test_docked_capture_and_focus(self):
        h=self.h
        h.cfg.update(dock_inputs=True,media=True)
        h.geometry()
        h.keys_panel.update(True,None)
        h.settle_window(45,h.stable_since+2)
        h.copies.sync(h,True)
        self.assertEqual(list(h.copies.views),['HUD'])
        h.copies.sync(h,False)
        self.assertFalse(h.copies.views)
        h.copies.sync(h,True)
        self.assertEqual(list(h.copies.views),['HUD'])
        h.root.withdraw.assert_not_called()

    def test_medal_stable_placement(self):
        h=self.h
        h.settle_window(45,h.stable_since+2)
        h.paint()
        h.copies.sync(h,True)
        self.assertEqual(len(h.copies.views),2)
        self.win.position.reset_mock()
        for _ in range(20):
            h.paint()
            h.copies.sync(h,True)
        self.win.position.assert_not_called()
        h.cfg['x']+=10
        h.geometry()
        self.win.position.reset_mock()
        h.paint()
        h.copies.sync(h,True)
        self.win.position.assert_called_once()
        self.assertEqual(self.win.attach.call_count,2)

    def test_f3_keeps_medal_windows_through_focus_changes(self):
        import os
        h=self.h
        g=h.tick.__globals__
        h.cfg.update(media=True,tmx=False)
        h.geometry()
        h.settle_window(45,h.stable_since+2)
        h.paint()
        h.copies.sync(h,True)
        windows={k:v[0] for k,v in h.copies.views.items()}
        self.assertEqual(set(windows),{'HUD','inputs'})
        h.menu=MagicMock()
        h.menu_hidden=False
        h.onmaps=False
        h.refresh_music=Mock()
        h.checks={}
        h.inputs={k:Mock(get=Mock(return_value=h.cfg[k])) for k in ('pid','app','gas','brake','left','right')}
        h.maps=MagicMock(ticket=None)
        h.wheel=MagicMock()
        h.keys_panel.window.withdraw.reset_mock()
        with patch.object(g['menu'],'update_fields'),patch.dict(g,{'focused':Mock()}):
            for front in (311,0,os.getpid(),os.getpid(),311):
                g['focused'].return_value=front
                h.painted=0
                h.tick()
                self.assertTrue(h.keys_panel.visible)
                self.assertEqual({k:v[0] for k,v in h.copies.views.items()},windows)
            h.apply()
            self.assertIsNone(h.menu)
            for front in (0,os.getpid(),311):
                g['focused'].return_value=front
                h.painted=0
                h.tick()
                self.assertEqual({k:v[0] for k,v in h.copies.views.items()},windows)
            h.keys_panel.window.withdraw.assert_not_called()
            self.assertEqual(self.win.attach.call_count,2)
            g['focused'].return_value=99991
            h.painted=0
            h.tick()
            self.assertFalse(h.copies.views)
            self.assertFalse(h.keys_panel.visible)

    def test_f3_during_startup_with_docked_keys(self):
        h=self.h
        h.cfg.update(dock_inputs=True)
        h.geometry()
        h.keys_panel.update(True,None)
        h.menu=MagicMock()
        h.settle_window(45,h.stable_since+2)
        self.assertTrue(h.attach_ready)
        h.copies.sync(h,True)
        self.assertEqual(list(h.copies.views),['HUD'])

    def test_recording_copies_repaint_during_menu_only(self):
        h=self.h
        h.settle_window(45,h.stable_since+2)
        h.paint()
        h.copies.sync(h,True)
        self.win.refresh_copy.assert_not_called()
        h.menu=Mock()
        self.win.refresh_copy.return_value=True
        with patch('capture_panel.time.monotonic',side_effect=[100,100.02,100.12]):
            for _ in range(3):
                h.copies.sync(h,True)
        self.assertEqual(self.win.refresh_copy.call_count,4)
        self.assertEqual(self.win.attach.call_count,2)
        for call in self.win.refresh_copy.call_args_list:
            self.assertIn(call.args[0],[v[0] for v in h.copies.views.values()])
            self.assertNotIn(call.args[0],[h.root,h.keys_panel.window,h.menu])
        h.menu=None
        h.copies.sync(h,True)
        self.assertEqual(self.win.refresh_copy.call_count,4)

    def test_f3_transient_failure_preserves_recording(self):
        h=self.h
        h.settle_window(45,h.stable_since+2)
        h.paint()
        h.copies.sync(h,True)
        h.menu=Mock()
        h.menu_hidden=False
        h.attach_ready=False
        before=dict(h.copies.views)
        self.win.refresh_copy.side_effect=[OSError('temporary'),None,True,True]
        for _ in range(2):
            h.copies.refresh_at=0
            h.copies.sync(h,False)
        self.assertEqual(h.copies.views,before)
        self.assertEqual(self.win.attach.call_count,2)

    def test_f3_rebuilds_only_failed_panel(self):
        h=self.h
        h.settle_window(45,h.stable_since+2)
        h.paint()
        h.copies.sync(h,True)
        h.menu=Mock()
        before=dict(h.copies.views)
        self.win.refresh_copy.side_effect=lambda widget,host:widget is not before['inputs'][0]
        for _ in range(6):
            h.copies.refresh_at=0
            h.copies.sync(h,True)
        self.assertIs(h.copies.views['HUD'][0],before['HUD'][0])
        self.assertIsNot(h.copies.views['inputs'][0],before['inputs'][0])
        self.assertEqual(self.win.attach.call_count,3)

    def open_recorded_menu(self):
        h=self.h
        h.settle_window(45,h.stable_since+2)
        h.paint()
        h.copies.sync(h,True)
        h.menu=MagicMock(recordable_f3=True,current_page=None)
        h.menu_hidden=False
        h.menu.winfo_viewable.return_value=True
        h.menu.winfo_rootx.return_value=-1200
        h.menu.winfo_rooty.return_value=120
        h.menu.winfo_width.return_value=900
        h.menu.winfo_height.return_value=54
        self.win.screen.return_value=(-1280,120,1280,720)
        self.win.refresh_copy.return_value=True
        return h

    def test_f3_copy_independent_lifecycle(self):
        h=self.open_recorded_menu()
        before=dict(h.copies.views)
        h.copies.sync(h,True)
        self.assertEqual(set(h.copies.views),{'HUD','inputs','F3'})
        w,view,_=h.copies.views['F3']
        self.assertIsNot(w,h.menu)
        self.assertEqual(view.box,(80,0,900,54))
        self.assertIs(self.win.refresh_copy.call_args.args[0],w)
        self.assertTrue(all(c.args[0] is not h.menu for c in self.win.attach.call_args_list))
        h.menu.winfo_height.return_value=555
        h.copies.menu_at=0
        h.copies.sync(h,False)
        self.assertIs(w,h.copies.views['F3'][0])
        self.assertEqual(view.box,(80,0,900,555))
        h.menu_hidden=True
        h.copies.sync(h,True)
        self.assertEqual(h.copies.views,before)
        w.destroy.assert_called_once()
        h.menu_hidden=False
        h.copies.sync(h,True)
        self.assertIn('F3',h.copies.views)
        h.menu=None
        h.copies.sync(h,True)
        self.assertEqual(h.copies.views,before)

    def test_f3_opt_out_and_failure_keep_racing_copies(self):
        h=self.open_recorded_menu()
        before=dict(h.copies.views)
        h.cfg['record_menu']=False
        h.copies.sync(h,True)
        self.assertEqual(h.copies.views,before)
        h.cfg['record_menu']=True
        self.win.attach.return_value=False
        h.copies.sync(h,True)
        self.assertEqual(h.copies.views,before)
        self.assertIn('F3',h.copies.retry_at)
        self.win.attach.return_value=True
        h.copies.retry_at.clear()
        h.copies.menu_at=0
        h.copies.sync(h,True)
        self.assertIn('F3',h.copies.views)
        h.juking=True
        h.copies.sync(h,True)
        self.assertFalse(h.copies.views)
