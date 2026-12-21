from unittest import TestCase
from unittest.mock import Mock,MagicMock,patch
from types import SimpleNamespace
import sys
from input_window import steering,stick_axis,Panel,pedals
from input_panel import ACTIVE,levels

class SteeringTests(TestCase):
    def setUp(self):
        self.cfg=dict(steering='Auto',pedals='Auto',left='←',right='→',gas='↑',brake='↓',
                      keylabels=False,keyscale=100,showkeys=True)
    def test_all_arrows_without_telemetry(self):
        for mask in range(16):
            held={v for i,v in enumerate([37,39,38,40]) if mask&(1<<i)}
            sample=pedals(None,self.cfg,held.__contains__,None,True)
            sample=steering(sample,self.cfg,held.__contains__,None,True)
            self.assertEqual(sample,tuple(v in held for v in [37,39,38,40])+(0,))
    def test_auto_switch_and_release(self):
        game=(False,False,True,True,32768)
        self.assertEqual(steering(game,self.cfg,{37}.__contains__,None,True),(True,False,True,True,0))
        self.assertEqual(steering(game,self.cfg,set().__contains__,None,True),game)
        self.assertIsNone(steering(None,self.cfg,set().__contains__,None,True))
        self.assertEqual(levels(game)[0]['right'],.5)
    def test_keyboard_remap_and_game_pedals(self):
        self.cfg.update(steering='Keyboard',pedals='Game',left='A',right='d')
        game=(True,False,True,False,-35000)
        for code in [65,68,37,None]:
            actual=steering(game,self.cfg,lambda k:k==code,None,True)
            self.assertEqual(actual,(code==65,code==68,True,False,0))
    def test_focus_and_smooth(self):
        game=(False,False,True,False,-32768)
        pressed=Mock()
        self.assertEqual(steering(game,self.cfg,pressed,None,False),game)
        self.cfg['steering']='Smooth'
        self.assertEqual(steering(game,self.cfg,pressed,None,True),game)
        pressed.assert_not_called()
    def test_stick_and_fallback(self):
        self.cfg['steering']='Stick'
        game=(True,False,False,True,0)
        self.assertEqual(steering(game,self.cfg,None,lambda:None,True),game)
        for raw,value in [(-32768,-65536),(-16384,-32768),(0,0),(200,0),(32767,65536)]:
            self.assertEqual(steering(game,self.cfg,None,lambda:stick_axis(raw),True),
                             (False,False,False,True,value))
    def test_panel_redraw_during_race(self):
        tk=MagicMock()
        h=SimpleNamespace(cfg=self.cfg,demo=False,menu=None,host=11,game=SimpleNamespace(pid=45),
            juking=False,root=Mock(),clickthrough=Mock())
        win=Mock()
        win.screen.return_value=(0,0,1280,720)
        win.focused.return_value=45
        with patch.dict(sys.modules,{'windowing':win}):
            panel=Panel(h,tk)
            frame=SimpleNamespace(drive=True,inputs=None)
            for held,want in [({37,38},[62,5]),({39,40},[62,119]),(set(),[])]:
                panel.canvas.create_rectangle.reset_mock()
                win.key.side_effect=lambda k:0x8000 if k in held else 0
                panel.update(True,frame)
                lit=[r.args[0] for r in panel.canvas.create_rectangle.call_args_list if r.kwargs['fill']==ACTIVE]
                self.assertEqual(lit,want)
                self.assertIsNone(frame.inputs)
