import unittest
from unittest.mock import MagicMock,patch
import club, browser_panel
from core import Ledger,Frame

class BrowserFilters(unittest.TestCase):
    def setUp(self):
        self.data={}
        for uid,n,place,count,wr in [('A','200',10,'1,100','1:02.00'),('a','-200',2,'75','00:09.60'),
                                     ('B','4',None,'100','00:11.00'),('C','44',None,'—','—')]:
            self.data[uid]=dict(uid=uid,n=n,name='Kackiest Kacky #'+n,author='Bob' if uid=='A' else 'Alex',
                status=f'Rank #{place}  /  PB' if place else 'Unfinished',count=count,wr=wr)
        self.records={1:{'a':('-200','75'),'B':('4','100')},3:{'A':('200','1100'),'C':('44','—')}}
        self.local={'A':(120000,2),'a':(120001,6)}
    def ids(self,order='Map number',mode='All',favorite=False,query='',**fields):
        rows=club.browser_rows(self.data,{'a','B'},mode,query,favorite,club.browser_limits(fields),
                               self.records,order,self.local)
        return [r['uid'] for r in rows]
    def test_rank(self):
        self.assertEqual(self.ids('Best placement'),['a','A'])
        self.assertEqual(self.ids('Worst placement'),['A','a'])
        self.assertEqual(self.ids(rank0='3',rank1='10'),['A'])
    def test_counts(self):
        self.assertEqual(self.ids('Most finishers'),['A','B','a','C'])
        self.assertEqual(self.ids('Fewest finishers'),['a','B','A','C'])
        self.assertEqual(self.ids('Fastest WR'),['a','B','A','C'])
        self.assertEqual(self.ids('Slowest WR'),['A','B','a','C'])
        self.assertEqual(self.ids('Most local fins')[:2],['a','A'])
        self.assertEqual(self.ids('Most playtime')[:2],['a','A'])
    def test_combined(self):
        self.assertEqual(self.ids(mode='Finned',favorite=True,editions='1,3',query='Alex',local0='6'),['a'])
        self.assertEqual(self.ids(mode='Missing',editions='1',count0='100',count1='100'),['B'])
        self.assertEqual(self.ids(mode='Finned',ms0='2',ms1='2'),['A'])
        self.assertEqual(self.ids(editions='3',count0='0'),['A'])
        self.records[1]['A']=('-200','11')
        self.assertEqual(self.ids(editions='1',query='200'),['a'])
    def test_invalid(self):
        for fields in [dict(editions='3-1'),dict(rank0='0'),dict(count0='99',count1='12'),dict(ms0='-5')]:
            with self.assertRaises(ValueError):
                self.ids(**fields)
    def test_menu_queue_after_sort_and_reset(self):
        h=MagicMock()
        h.demo=False
        h.loading_editions=False
        h.editions={}
        h.public_maps={}
        h.index_busy=False
        h.player.return_value='999999'
        h.catalogue.return_value=self.data
        h.ledger.favorites.return_value={'a','B'}
        h.ledger.browser_stats.return_value=self.local
        h.ledger.stats.return_value=(0,0)
        tk=MagicMock()
        tk.Canvas.return_value.winfo_width.return_value=350
        def variable():
            v=MagicMock()
            v.get.return_value=''
            v.set.side_effect=lambda value:setattr(v.get,'return_value',value)
            return v
        tk.StringVar.side_effect=variable
        with patch.object(browser_panel,'tk',tk):
            m=browser_panel.Maps(h,MagicMock())
            self.assertEqual((m.mode,m.sort,len(m.rows)),('All','Edition',4))
            m.sort_by('Unfinned first')
            m.then_by('Most finishers')
            self.assertEqual([r['uid'] for r in m.rows],['B','C','A','a'])
            m.sort_by('Worst placement')
            self.assertEqual(m.uid,'A')
            m.select('Favorites')
            m.queue()
            self.assertEqual(h.queue_map.call_args.args[0]['uid'],'a')
            m.fields['editions'].set('3')
            m.apply_filters()
            self.assertEqual(m.rows,[])
            self.assertIsNone(m.uid)
            h.job.assert_called_once_with('editions',(3,),club.edition_records)
            h.loading_editions=False
            h.editions=self.records
            m.refresh()
            self.assertFalse(m.rows)
            m.select('Favorites')
            self.assertEqual(m.uid,'A')
            m.reset()
            self.assertEqual(len(m.rows),4)
    def test_verified_stats_only(self):
        ledger=Ledger(':memory:')
        self.addCleanup(ledger.db.close)
        ledger.step(Frame((1,1),'map',0,0),0)
        ledger.bind(ledger.epoch,'A')
        ledger.add(100,0)
        self.assertEqual(ledger.browser_stats(),{'A':(100,0)})
        ledger.step(Frame((2,2),'map',0,0),2)
        ledger.bind(ledger.epoch,'A',estimated=True)
        ledger.add(500,0)
        self.assertEqual(ledger.browser_stats(),{'A':(100,0)})

    def test_catalogue_and_edition_sort(self):
        def row(uid,n):
            return (['Kackiest Kacky #'+n,'Mapper','00:09','Player','72'],
                    [('maps.php?uid='+uid,'')])
        a,b,c=row('A','200'),row('a','-200'),row('Z','9')
        page=MagicMock()
        page.locator.return_value.evaluate_all.return_value=['?edition=2','?edition=10','?edition=0']
        with patch('club.edge',lambda fn:fn(page)),patch('club.table',side_effect=[[a,b,c],[a],[b]]) as get:
            public=club.inventory({})
            self.assertEqual(get.call_count,3)
        profile={'a':self.data['a'],'B':self.data['B']}
        data=club.combined(public,profile)
        self.assertEqual(data['a']['status'],profile['a']['status'])
        self.assertEqual(data['A']['status'],'Unknown')
        self.assertEqual(public['a']['status'],'Unknown')
        editions={}
        club.index_editions(public,editions)
        def ids(mode='All',sort='Edition',then=None):
            return [r['uid'] for r in club.browser_rows(data,set(),mode,'',False,([],{}),editions,sort,{},then)]
        self.assertEqual(ids(),['A','a','B','Z'])
        self.assertEqual(ids('Finned'),['a'])
        self.assertEqual(ids('Missing'),['B'])
        self.assertEqual(ids('All','Newest edition'),['a','A','B','Z'])
        self.assertEqual(ids('All','Unfinned first','Most finishers'),['B','a','Z','A'])
        self.assertEqual([r['uid'] for r in club.filtered(data,set(),'Missing','')],['B'])

    def test_combined_sort_within_editions(self):
        rows=club.browser_rows(self.data,set(),'All','',False,([],{}),self.records,'Edition',self.local,'Most finishers')
        self.assertEqual([r['uid'] for r in rows],['B','a','A','C'])
        rows=club.browser_rows(self.data,set(),'All','',False,([],{}),self.records,'Edition',self.local,'Most playtime')
        self.assertEqual([r['uid'] for r in rows],['a','B','A','C'])

    def test_player_rank_overrides_unfinished_duplicate(self):
        links=[('maps.php?uid=A','Kackiest Kacky #200')]
        rows=[(['date','track','#1,024'],links),(['missing'],links)]
        self.assertEqual(club.catalog(rows)['A']['status'],'Rank #1024  /  date')
