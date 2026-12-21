import sys, unittest
from types import SimpleNamespace
from unittest.mock import MagicMock,patch
import menu
from browser_panel import Maps

class MenuTests(unittest.TestCase):
    def test_menu_independent_of_game_parent(self):
        win=MagicMock()
        win.screen.return_value=(100,60,1920,1080)
        with patch.dict(sys.modules,{'windowing':win}):
            for embedded in (True,False):
                m=MagicMock()
                menu.place_menu(SimpleNamespace(game=True,host=42,embedded=embedded),m)
                m.geometry.assert_called_once_with('920x680+600+260')
                m.deiconify.assert_called_once()
                m.focus_force.assert_not_called()
                self.assertLess([i[0] for i in m.method_calls].index('geometry'),
                                [i[0] for i in m.method_calls].index('deiconify'))
        win.attach.assert_not_called()
        win.position.assert_not_called()

    def test_brief_switch_does_not_hide(self):
        h=SimpleNamespace(menu=MagicMock(),menu_hidden=False,menu_away=None)
        for i in range(100):
            menu.menu_visibility(h,i%5==0,i*.02)
        h.menu.withdraw.assert_not_called()
        h.menu.deiconify.assert_not_called()
        for i in range(100,150):
            menu.menu_visibility(h,False,i*.02)
        h.menu.withdraw.assert_called_once()
        for i in range(150,200):
            menu.menu_visibility(h,True,i*.02)
        h.menu.deiconify.assert_called_once()

    def test_fields_change_only(self):
        h=SimpleNamespace(menu_values=None,maplabel=MagicMock(),status=MagicMock(),replaybtn=MagicMock())
        for _ in range(250):
            menu.update_fields(h,'x',None,'ready')
        h.maplabel.config.assert_called_once()
        h.status.config.assert_called_once()
        h.replaybtn.config.assert_called_once()
        menu.update_fields(h,'x',None,'loading')
        h.maplabel.config.assert_called_once()
        self.assertEqual(h.status.config.call_count,2)
        menu.update_fields(h,'y','url','loading')
        self.assertEqual(h.maplabel.config.call_count,2)
        h.replaybtn.config.assert_called_with(state='normal')

    def test_map_details_stable(self):
        maps=MagicMock()
        maps.last_detail=None
        maps.row.return_value={'name':'Example','status':'Unfinished'}
        maps.h.images={}
        maps.h.ledger.stats.return_value=(50,0)
        for _ in range(10):
            Maps.render(maps)
        maps.image.config.assert_called_once()
        maps.detail.config.assert_called_once()
        maps.h.ledger.stats.return_value=(1050,0)
        Maps.render(maps)
        self.assertEqual(maps.detail.config.call_count,2)

    def test_medal_browsing_and_entry_focus(self):
        win=MagicMock()
        win.screen.return_value=(0,0,1920,1080)
        win.focused.return_value=311
        m=MagicMock()
        h=SimpleNamespace(game=SimpleNamespace(pid=311),host=42,menu=m,
                          medal_active=True,mode=MagicMock())
        with patch.dict(sys.modules,{'windowing':win}):
            menu.place_menu(h,m)
            m.focus_set.assert_not_called()
            m.lift.assert_not_called()
            win.menu_focus.assert_called_with(m)
            event=MagicMock()
            event.widget.winfo_class.return_value='Button'
            menu.medal_menu_click(h,m,event)
            win.setfront.assert_not_called()
            event.widget.winfo_class.return_value='Entry'
            menu.medal_menu_click(h,m,event)
            win.menu_focus.assert_called_with(m,True)
            event.widget.focus_set.assert_called_once()
            event.widget.winfo_class.return_value='Frame'
            menu.medal_menu_click(h,m,event)
            win.menu_focus.assert_called_with(m)
            win.setfront.assert_called_once_with(42)
            h.keyboard_menu=True
            menu.place_menu(h,m)
            m.focus_set.assert_called_once()

class GeometryTests(unittest.TestCase):
    def test_fit(self):
        box=(-1600,0,1600,900)
        self.assertEqual(menu.fit(box,None),(340,110,920,680))
        self.assertEqual(menu.fit(box,[1500,-90,620,420]),(980,0,620,420))
        self.assertEqual(menu.fit(box,['x',0,0,0]),menu.fit(box,None))
        self.assertEqual(menu.fit((0,0,480,320),[0,0,960,720]),(0,0,480,320))
        self.assertEqual(menu.fit(box,[0,0,-50,0]),(0,0,500,350))

    def test_tabs(self):
        widths=[83,137,70,109,69,66,81,66]
        for w in range(435,1270):
            rows=menu.tab_rows(w,widths)
            self.assertEqual(sum(rows,[]),list(range(8)))
            self.assertTrue(all(sum(widths[i] for i in row)<=w for row in rows))
        self.assertEqual(len(menu.tab_rows(492,widths)),2)
        self.assertEqual(len(menu.tab_rows(892,widths)),1)
