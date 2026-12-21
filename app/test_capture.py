import unittest
from unittest.mock import Mock,patch
import capture_panel as cp

class CaptureTests(unittest.TestCase):
    def test_preset_preserves_choices(self):
        for embed in (True,False):
            for borderless in (True,False):
                cfg=dict(embed=embed,borderless=borderless)
                self.assertEqual(cp.layout(cfg),(embed,borderless))
                cfg['capture']=True
                self.assertEqual(cp.layout(cfg),(False,borderless))
                cfg['capture']=False
                self.assertEqual(cp.layout(cfg),(embed,borderless))

    def test_marker(self):
        self.assertEqual(cp.marker(15,5)[1],1)
        self.assertTrue(cp.marker(15,5)[0].endswith('10'))
        self.assertEqual(cp.marker(15,10)[1],.5)
        self.assertTrue(cp.marker(15,14.99)[0].endswith('01'))
        self.assertIsNone(cp.marker(15,15))
        self.assertIsNone(cp.marker(15,16))

    def test_save_before_countdown(self):
        h=Mock(menu=True,test_until=0)
        cp.start_test(h)
        self.assertEqual(h.test_until,0)
        h.menu=None
        with patch('time.monotonic',return_value=42):
            cp.start_test(h)
        self.assertEqual(h.test_until,52)

    def test_capture_panel(self):
        h=Mock(cfg={'capture':False},demo=False,capture_active=False,checks={})
        tk=Mock()
        tk.BooleanVar.return_value.get.return_value=False
        with patch('capture_panel.button'):
            cp.build(tk,h,Mock())
        self.assertIn('capture',h.checks)
        h.checks['capture'].get.return_value=True
        controls={c.kwargs['text']:c.kwargs['command'] for c in tk.Checkbutton.call_args_list}
        controls['Desktop capture   •   Floating panels']()
        self.assertIn('restart',tk.Label.return_value.config.call_args.kwargs['text'])

class MedalFrames(unittest.TestCase):
    def test_unchanged_and_clock(self):
        live=Mock()
        live.create_text.return_value=57
        copy=Mock()
        copy.create_text.return_value=11
        view=cp.Retained(copy)
        def frame(label):
            f=cp.Frame(live)
            f.create_rectangle(0,0,12,9,fill='blue')
            tag=f.create_text(10,10,text='long text',fill='white')
            f.itemconfigure(tag,text=label)
            return f
        view.present(frame('00:01'))
        self.assertEqual(copy.create_text.call_args.kwargs['text'],'00:01')
        copy.reset_mock()
        for _ in range(100):
            view.present(frame('00:01'))
        self.assertFalse(copy.mock_calls)
        view.present(frame('00:02'))
        copy.itemconfigure.assert_called_once_with(11,text='00:02')
        copy.delete.assert_not_called()

    def test_pressed_held_released(self):
        import input_panel
        live,copy=Mock(),Mock()
        copy.create_rectangle.side_effect=range(100)
        view=cp.Retained(copy)
        def draw(gas,axis=0):
            f=cp.Frame(live)
            input_panel.draw(lambda *a:f.create_rectangle(*a[:4],fill=a[4]),
                             lambda *a:f.create_text(*a[:2],text=a[2]),
                             (False,False,gas,False,axis),dict(gas='↑',left='←',right='→',brake='↓'))
            view.present(f)
        draw(True)
        self.assertEqual(len(view.items),9)
        copy.reset_mock()
        for _ in range(100):
            draw(True)
        self.assertFalse(copy.mock_calls)
        draw(False)
        self.assertEqual(len(view.items),8)
        copy.delete.assert_called_once()
        self.assertNotEqual(copy.delete.call_args.args[0],'all')
        draw(False,16384)
        draw(False,32768)
        self.assertTrue(copy.coords.called)
        self.assertEqual(view.items[-1][1][2]['text'],'50%')

    def test_replace_before_delete(self):
        from unittest.mock import call
        c=Mock()
        c.create_rectangle.return_value=1
        v=cp.Retained(c)
        a,b=cp.Frame(Mock()),cp.Frame(Mock())
        a.create_rectangle(0,0,10,10)
        b.create_text(0,0,text='new')
        v.present(a)
        c.reset_mock()
        v.present(b)
        self.assertEqual(c.mock_calls,[call.create_text(0,0,text='new'),call.delete(1)])

    def test_marker_while_browsing(self):
        h=Mock(medal_active=True,menu=True)
        with patch('capture_panel.time.monotonic',return_value=50):
            cp.test_open_menu(h)
        self.assertEqual(h.test_until,60)
        h.apply.assert_not_called()
        self.assertTrue(h.menu)
