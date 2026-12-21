from unittest import TestCase
from unittest.mock import MagicMock,patch
from types import SimpleNamespace
import kacky_wheel as kw
import club

class WheelTests(TestCase):
    def setUp(self):
        self.data={}
        for uid,n,count in [('A','200','75'),('a','-200','76'),('B','5','1,210'),('X','12',None),('C','3','0')]:
            self.data[uid]=dict(uid=uid,n=n,count=count,status='Unfinished',name='#'+n)
        self.data['finished']=dict(uid='finished',n='4',count='100',status='Rank #1',name='#4')
        self.records={1:{'a':('-200','76'),'B':('5','1,210')},2:{'A':('200','75')}}
    def ids(self,*args,excluded=()):
        rows,skipped=kw.eligible(self.data,kw.filters(*args),self.records,set(excluded))
        return {r['uid'] for r in rows},skipped
    def test_default_no_cutoff(self):
        self.assertEqual(self.ids(),({'A','a','B','X','C'},0))
    def test_user_minimum(self):
        self.assertEqual(self.ids('75'),({'A','a','B'},1))
        self.assertEqual(self.ids('76'),({'a','B'},1))
        self.assertEqual(self.ids('0','0'),({'C'},1))
        self.assertEqual(self.ids('','75'),({'A','C'},1))
        self.assertEqual(self.ids('76','76'),({'a'},1))
        self.assertEqual(self.ids('5000'),(set(),1))
    def test_editions(self):
        self.assertEqual(self.ids('','','1'),({'a','B'},0))
        self.assertEqual(self.ids('75','76','1,2'),({'a','A'},0))
        self.assertEqual(self.ids('','','1-2',excluded=['a']),({'A','B'},0))
        self.assertEqual(kw.filters('','','1, 3-5, 3')[2],[1,3,4,5])
    def test_invalid(self):
        for args in [('bad',),('-1',),('30','2'),('','','0'),('','','3-2'),('','','2,')]:
            with self.assertRaises(ValueError):
                kw.filters(*args)
    def test_pointer(self):
        for n in range(1,651):
            for i in (0,n//2,n-1):
                self.assertEqual(kw.pointer(kw.target(37.8,i,n)%360,n),i)
    def test_edition_links(self):
        rows=[(['Kacky #-200','author','WR','name','76'],[('maps.php?uid=a','')])]
        with patch('club.edge',lambda fn:fn(None)),patch('club.table',return_value=rows) as table:
            self.assertEqual(club.edition_records((2,)),{2:{'a':('-200','76')}})
            table.assert_called_once_with(None,club.BASE+'records.php?edition=2',True)
    def test_ui_spin_and_queue(self):
        h=SimpleNamespace(cfg={},demo=True,player=lambda:'999999',catalogue=lambda pid:self.data,
            drawn={},editions=self.records,updated={},loading_editions=False,queue_map=MagicMock())
        with patch('kacky_wheel.tk') as tk:
            tk.StringVar.side_effect=lambda value:MagicMock(get=lambda:value)
            tk.BooleanVar.return_value.get.return_value=True
            wheel=kw.Wheel(h,MagicMock())
            wheel.fields[0][1].get=lambda:'76'
            wheel.fields[1][1].get=lambda:'76'
            with patch('kacky_wheel.time.monotonic',side_effect=[0,4]):
                wheel.start()
            self.assertEqual(wheel.winner['n'],'-200')
            h.queue_map.assert_not_called()
            wheel.queue()
            h.queue_map.assert_called_once_with(self.data['a'])
            self.assertEqual(h.cfg['wheel']['min'],'76')
            wheel.refresh()
            self.assertEqual(wheel.pool,[])
            wheel.reset()
            self.assertEqual(len(wheel.pool),1)
            self.assertIsNone(wheel.winner)
