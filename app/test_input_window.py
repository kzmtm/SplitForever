import sys,unittest
from unittest.mock import Mock,MagicMock,patch
from types import SimpleNamespace
from input_window import pedals,Panel,bounds
from input_panel import levels,ACTIVE

class IndependentInputs(unittest.TestCase):
    def setUp(self):
        self.cfg=dict(gas='↑',brake='↓',left='←',right='→',pedals='Auto',keyscale=100,
                      keylabels=False,showkeys=True,steering='Auto')
    def test_arrows_with_smooth(self):
        for held in [set(),{38},{40},{38,40}]:
            for raw in (-32768,0,16384):
                sample=(False,False,False,False,raw)
                actual=pedals(sample,self.cfg,held.__contains__,None,True)
                self.assertEqual(actual[2:4],(38 in held,40 in held))
                self.assertEqual(actual[-1],raw)
                self.assertEqual(levels(actual)[0]['left'],max(0,-raw/65536))
    def test_missing_sample_and_release(self):
        self.assertEqual(pedals(None,self.cfg,lambda k:True,None,True)[2:4],(True,True))
        self.assertEqual(pedals(None,self.cfg,lambda k:False,None,True)[2:4],(False,False))
    def test_modes(self):
        sample=(True,False,True,False,0)
        read=Mock(return_value=False)
        self.assertEqual(pedals(sample,self.cfg,read,None,False),sample)
        self.cfg['pedals']='Game'
        self.assertEqual(pedals(sample,self.cfg,read,None,True),sample)
        read.assert_not_called()
        self.cfg['pedals']='Keyboard'
        self.assertEqual(pedals(sample,self.cfg,read,None,True)[2:4],(False,False))
        self.cfg['pedals']='Triggers'
        self.assertEqual(pedals(sample,self.cfg,None,lambda:(False,True),True)[2:4],(False,True))
    def test_geometry(self):
        box=(-1920,0,1920,1080)
        first=bounds(self.cfg,box)
        self.cfg.update(scale=160,x=90,y=90)
        self.assertEqual(first,bounds(self.cfg,box))
        self.cfg.update(keyscale=200,keyx=10000,keyy=-100)
        self.assertEqual(bounds(self.cfg,box),(-352,0,352,278,2))
    def test_two_lit_tiles_and_hidden_on_alt_tab(self):
        tk=MagicMock()
        h=SimpleNamespace(cfg=self.cfg,demo=False,menu=None,host=11,game=SimpleNamespace(pid=45),
            juking=False,root=Mock(),clickthrough=Mock())
        win=Mock()
        win.screen.return_value=(0,0,1280,720)
        win.focused.return_value=45
        win.key.side_effect=lambda vk:0x8000 if vk in (38,40) else 0
        with patch.dict(sys.modules,{'windowing':win}):
            panel=Panel(h,tk)
            frame=SimpleNamespace(drive=True,inputs=(False,False,False,False,0))
            panel.update(True,frame)
            lit=[r for r in panel.canvas.create_rectangle.call_args_list if r.kwargs['fill']==ACTIVE]
            self.assertEqual(len(lit),2)
            self.assertEqual(frame.inputs,(False,False,False,False,0))
            win.key.reset_mock()
            h.menu=Mock()
            panel.update(True,frame)
            panel.update(False,frame)
            self.assertFalse(panel.visible)
            win.key.assert_not_called()
