import unittest
import input_panel as keys
from core import controls

class KeyDisplay(unittest.TestCase):
    def paint(self,sample,**cfg):
        shapes,text=[],[]
        keys.draw(lambda *a:shapes.append(a),lambda *a:text.append(a),sample,cfg)
        return [r for r in shapes if r[-1]==keys.ACTIVE],[t[2] for t in text]

    def test_layout(self):
        p=keys.POSITIONS
        self.assertEqual(p['gas'][0],p['brake'][0])
        self.assertLess(p['gas'][1]+keys.HEIGHT,p['brake'][1])
        self.assertEqual(len({p[k][1] for k in ('left','brake','right')}),1)
        self.assertLess(p['left'][0]+keys.WIDTH,p['brake'][0])
        self.assertLess(p['brake'][0]+keys.WIDTH,p['right'][0])
        self.assertLess(p['right'][1]+keys.HEIGHT,keys.BOTTOM)
    def test_digital(self):
        for mask in range(16):
            sample=tuple(bool(mask & (1<<i)) for i in range(4))+(0,)
            shapes,text=self.paint(sample)
            self.assertEqual(len(shapes),mask.bit_count())
            self.assertEqual(text,[])
            for _,y,_,end,_ in shapes:
                self.assertEqual(end-y,keys.HEIGHT)
    def test_analog(self):
        for raw,key,fraction in [(0x2ffc000,'left',.25),(0x2008000,'right',.5),
                                 (0x2ff0000,'left',1),(0x2010000,'right',1)]:
            shapes,text=self.paint(controls(0,0,raw,0,0))
            x,y,right,end,_=shapes[0]
            self.assertEqual(x,keys.POSITIONS[key][0])
            self.assertEqual(end-y,keys.HEIGHT*fraction)
            self.assertEqual(text,[str(int(100*fraction))+'%'])
    def test_method_override(self):
        sample=(True,False,False,False,32768)
        self.assertEqual(keys.levels(sample,'Keyboard')[0]['left'],1)
        self.assertEqual(keys.levels(sample,'Auto')[0]['right'],.5)
        self.assertEqual(self.paint((True,False,False,False,0),steering='Smooth'),([],[]))
        self.assertEqual(self.paint(None),([],[]))
    def test_custom_labels(self):
        _,text=self.paint((False,False,True,False,-32768),keylabels=True,left='A',right='D',gas='W',brake='S')
        self.assertCountEqual(text,['W','A','S','D','50%'])
    def test_demo(self):
        self.assertEqual(self.paint(keys.demo(3200))[1],[])
        self.assertEqual(len(self.paint(keys.demo(3200))[0]),2)
        self.assertIn('100%',self.paint(keys.demo(9125))[1])
