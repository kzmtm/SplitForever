import unittest,sys,json
from types import SimpleNamespace
from unittest.mock import MagicMock,Mock,patch
import palette,input_panel,input_window,capture_panel

class Colors(unittest.TestCase):
    def test_saved_colors(self):
        theme=palette.load({'left':'#FA209a','gas':'336699','right':'red','bad':'#eeeeee'})
        self.assertEqual((theme['left'],theme['gas']),('#fa209a','#336699'))
        self.assertEqual(theme['right'],input_panel.ACTIVE)
        self.assertNotIn('bad',theme)
        self.assertEqual(palette.load(json.loads(json.dumps(theme))),theme)
        self.assertEqual(palette.load(None),palette.DEFAULTS)

    def test_tile_colors(self):
        cfg=dict(colors=palette.load(dict(left='#ffcc00',right='#00ccff',idle='#555555',
                                         gas='#00aa00',brake='#aa0000',ink='#123456')))
        for axis,expected in [(-32768,'#ffcc00'),(32768,'#00ccff')]:
            rects,text=[],[]
            input_panel.draw(lambda *args:rects.append(args),lambda *args:text.append(args),
                             (False,False,True,True,axis),cfg)
            self.assertEqual([r[-1] for r in rects].count('#555555'),4)
            for col in ('#00aa00','#aa0000',expected):
                self.assertIn(col,[r[-1] for r in rects])
            self.assertEqual(text[0][2],'50%')
            self.assertEqual(text[0][4],'#123456')
            self.assertEqual(next(r[3]-r[1] for r in rects if r[-1]==expected),31)

    def test_editor(self):
        tk=MagicMock()
        h=Mock(cfg={'colors':palette.load({})})
        buttons={}
        def make(parent,text,cb):
            buttons[text]=cb
            return MagicMock()
        with patch('palette.button',make):
            palette.build(tk,h,None,None)
            buttons['Brake']()
            tk.StringVar.return_value.get.return_value='FF8800'
            buttons['Apply hex']()
            self.assertEqual(h.cfg['colors']['brake'],'#ff8800')
            buttons['Undo changes']()
            self.assertEqual(h.cfg['colors'],palette.DEFAULTS)

class WindowPreset(unittest.TestCase):
    def test_restore(self):
        cfg=dict(embed=False,borderless=False,medal=True)
        self.assertEqual(capture_panel.layout(cfg),(False,False))
        cfg['medal']=False
        self.assertEqual(capture_panel.layout(cfg),(False,False))
        cfg['capture']=True
        self.assertEqual(capture_panel.layout(cfg),(False,False))

    def test_capture_keeps_real_keys_floating_on_left_monitor(self):
        for medal in (True,False):
            cfg=dict(keyscale=100,showkeys=True,keylabels=False,steering='Auto',
                gas='↑',brake='↓',left='←',right='→',colors=palette.load({}))
            h=SimpleNamespace(cfg=cfg,demo=False,host=81,menu=None,root=Mock(),medal_active=medal,
                              capture_active=not medal,juking=False,clickthrough=Mock())
            win=Mock()
            win.screen.return_value=(-1280,120,1280,720)
            with patch.dict(sys.modules,{'windowing':win}):
                panel=input_window.Panel(h,MagicMock())
                panel.update(True,None)
                win.position.assert_called_with(panel.window,81,1072,517,176,139)
                cfg.update(keyx=10,keyy=50,keyscale=200)
                panel.update(True,None)
                win.position.assert_called_with(panel.window,81,10,50,352,278)
                panel.hide()
                panel.update(True,None)
                self.assertTrue(panel.visible)
                win.attach.assert_not_called()

    def test_color_redraw(self):
        h=SimpleNamespace(cfg=dict(keyscale=100,showkeys=True,keylabels=False,steering='Auto',
            gas='↑',brake='↓',left='←',right='→',colors=palette.load({})),demo=True,root=MagicMock(),
            menu=None,juking=False,clickthrough=Mock())
        h.root.winfo_screenwidth.return_value=1280
        h.root.winfo_screenheight.return_value=720
        panel=input_window.Panel(h,MagicMock())
        panel.update(True,None)
        h.cfg['colors']['idle']='#888888'
        panel.update(True,None)
        self.assertEqual(panel.canvas.delete.call_count,2)
