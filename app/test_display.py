from dataclasses import replace
from unittest import TestCase
from unittest.mock import Mock
from display_mode import Mode, Window, border_style, POPUP, TRIM

class DisplayTests(TestCase):
    def setUp(self):
        self.d=Mock()
        self.original=Window(33,(-3000,130,1280,720),(-3440,0,3440,1440),0x16cf0000,0x100)
        self.full=replace(self.original,style=border_style(self.original.style),rect=self.original.target)
        self.d.inspect.return_value=self.original
        self.mode=Mode(self.d)
    def check(self,*ts):
        for t in ts:
            self.mode.tick(33,True,t)
    def test_trim(self):
        flags=border_style(self.original.style)
        self.assertEqual(flags & POPUP,POPUP)
        self.assertFalse(flags & TRIM)
        self.assertEqual(flags & 0x16000000,0x16000000)
    def test_monitor_and_restore(self):
        self.check(0,.25,.75)
        self.d.fill.assert_called_once_with(self.original)
        self.d.inspect.return_value=self.full
        self.check(1,2,3,4)
        self.d.fill.assert_called_once()
        self.mode.tick(33,False,5)
        self.mode.tick(33,False,6)
        self.d.restore.assert_called_once_with(self.original)
    def test_unfocused(self):
        self.check(0,.25)
        self.mode.tick(None,True,1)
        self.check(1.1,1.35)
        self.d.fill.assert_not_called()
    def test_exclusive_once(self):
        self.d.inspect.return_value=replace(self.full,exclusive=True)
        self.check(0,1,2,3,5,10,11)
        self.d.toggle.assert_called_once_with(33)
        self.d.fill.assert_not_called()
        self.d.inspect.return_value=self.original
        self.check(12,13)
        self.d.fill.assert_called_once_with(self.original)
    def test_already_full(self):
        self.d.inspect.return_value=self.full
        self.check(0,1,2)
        self.d.toggle.assert_not_called()
        self.d.fill.assert_not_called()
        self.mode.restore()
        self.d.restore.assert_not_called()
    def test_reset_on_map_change(self):
        self.check(0,1)
        self.d.inspect.return_value=self.full
        self.check(2,3)
        self.d.inspect.return_value=replace(self.full,rect=(10,20,640,480))
        self.check(4,5)
        self.assertEqual(self.d.fill.call_count,2)
        self.mode.restore()
        self.d.restore.assert_called_once_with(self.original)
    def test_failed_resize(self):
        self.d.fill.side_effect=OSError('denied')
        self.check(0,1,2,3)
        self.d.restore.assert_called_once_with(self.original)
        self.assertTrue(self.mode.fail)
    def test_bounded_retry(self):
        self.check(*range(12))
        self.assertTrue(self.mode.fail)
        self.assertEqual(self.d.fill.call_count,3)
    def test_minimized(self):
        self.d.inspect.return_value=None
        self.check(0,2,5)
        self.d.fill.assert_not_called()
        self.d.toggle.assert_not_called()
