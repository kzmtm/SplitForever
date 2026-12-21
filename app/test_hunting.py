import unittest,sys
from unittest.mock import MagicMock,patch,call
from types import SimpleNamespace
from core import Frame,Ledger,controls
import club,jukebox
class Hunting(unittest.TestCase):
    def test_profile_single_cell(self):
        values=club.catalog([(['all missing'],[('maps.php?uid=Ab','Kackiest Kacky #-200'),('maps.php?uid=AB','Kackiest Kacky #200')]),
                             (['date','name','8'],[('maps.php?uid=B','Kackiest Kacky #4')])])
        self.assertEqual(len(club.filtered(values,set(),'Missing','200')),2)
        self.assertEqual(club.filtered(values,{'Ab'},'Favorites','')[0]['n'],'-200')
        club.merge(values,[(['Kacky #200','Author200','00:11.34','Alice','247'],[('maps.php?uid=AB','')])])
        self.assertEqual(values['AB']['count'],'247')
        self.assertNotIn('count',values['Ab'])
    def test_hunting_fins(self):
        rows=[(['1','name','00:02.12','76'],[('players.php?pid=101&edition=0','name')])]
        self.assertEqual(club.personal(rows,'101'),76)
        self.assertIsNone(club.personal(rows,'10'))
    def test_favorites(self):
        l=Ledger(':memory:')
        l.star('42','abc')
        self.assertNotIn('abc',l.favorites('37'))
        self.assertIn('abc',l.favorites('42'))
        l.star('42','abc')
        self.assertEqual(l.favorites('42'),set())
        l.db.close()
    def test_finish_edge(self):
        l=Ledger(':memory:')
        def run(ms,end=False,k=1):
            l.step(Frame((k,),'map',ms,0,drive=not end,finished=end),ms/1000)
        run(0)
        run(100)
        run(200,True)
        run(200,True)
        l.bind(l.epoch,'A')
        self.assertEqual(l.stats('A'),(100,1))
        run(0)
        run(30,True)
        run(0,False,2)
        l.bind(l.epoch,'B')
        self.assertEqual(l.stats('B'),(0,0))
        self.assertEqual(l.stats('A'),(100,2))
        l.db.close()
    def test_analog(self):
        self.assertEqual(controls(0,1,0x2008000,1,1),(False,True,True,True,32768))
        self.assertEqual(controls(0,0,0x2ff0000,0,0)[-1],-65536)
        self.assertEqual(controls(1,0,0x2000000,0,1),(True,False,True,False,0))
    def test_id_bounds(self):
        for i in range(1,651):
            self.assertEqual(jukebox.command(i),f'/jukebox {i}')
        for i in (0,651,-200,'41'):
            with self.assertRaises(ValueError):
                jukebox.command(i)
        self.assertEqual(jukebox.lookup_command('-200'),'/list #–200')
        self.assertEqual(jukebox.MAX_PAGE,44)
    def simulate(self,lists,n,auto=True,chosen=None,arrows=True):
        win=MagicMock()
        win.focused.return_value=12
        win.foreground.return_value=90
        win.screen.return_value=(0,0,2048,857)
        win.key.return_value=0
        self.win=win
        reader=MagicMock()
        reader.scan.side_effect=lists
        reader.next_button.return_value=arrows
        reader.page_number.side_effect=lambda rows:(min(rows)-1)//15+1 if rows else None
        reader.find.side_effect=lambda rows,w:next((i for i,x in rows.items() if x==w),None)
        h=SimpleNamespace(f=SimpleNamespace(online=True),ledger=SimpleNamespace(epoch=5),
                          game=SimpleNamespace(pid=12),host=90,menu=None)
        with patch.dict(sys.modules,{'windowing':win,'reader':reader,'PIL':MagicMock()}),patch('jukebox.time.sleep'):
            return jukebox.perform(h,(n,5,auto,chosen))
    def test_exact_signed_chat(self):
        for n in range(1,651):
            for sign,symbol in [('-',chr(0x2013)),('','')]:
                line=jukebox.lookup_command(sign+str(n))
                self.assertEqual(line,f'/list #{symbol}{n}')
                self.assertTrue(jukebox.valid_chat(line))
            self.assertTrue(jukebox.valid_chat(jukebox.command(n)))
        for line in ('/list 169','/list #-169','/list #−169','/list #–169\n','/jukebox #3','/jukebox 651','/jukebox 0'):
            self.assertFalse(jukebox.valid_chat(line))

    def test_signed_queue(self):
        for wanted,line in [('-169','/list #–169'),('169','/list #169')]:
            rows={1:wanted}
            self.assertEqual(self.simulate([{},rows,rows],wanted),(1,True))
            self.assertEqual(self.win.chat.call_args_list,[call(90,12,line),call(90,12,'/jukebox 1')])
            h=MagicMock(demo=False)
            h.juking=False
            h.checks['send'].get.return_value=False
            jukebox.QueueActions.queue_map(h,{'n':wanted})
            h.root.clipboard_append.assert_called_once_with(line)

    def test_page_44(self):
        sequence=[{}]
        for first in range(1,651,15):
            page={i:str(i) for i in range(first,min(first+15,651))}
            sequence.extend([page,page])
        self.assertEqual(self.simulate(sequence,'650'),(650,True))
        self.assertEqual(self.win.next_page.call_count,43)
        self.assertEqual(self.win.chat.call_args_list,[call(90,12,'/list #650'),call(90,12,'/jukebox 650')])
    def test_wrong_sign(self):
        row={3:'-200',4:'200'}
        self.assertEqual(self.simulate([{},row,row],'-200'),(3,True))
        self.assertEqual(self.win.chat.call_args_list[-1],call(90,12,'/jukebox 3'))
        self.assertEqual(self.simulate([{},row,row],'200',False),(4,False))
        self.assertEqual(self.win.chat.call_count,1)
    def test_changed_list(self):
        with self.assertRaises(ValueError):
            self.simulate([{3:'200',4:'-200'}],'-200',False,3)
        self.win.chat.assert_not_called()
    def test_not_found(self):
        with self.assertRaises(ValueError):
            self.simulate([{}]+[{1:'309'}]*4,'200',arrows=False)
        self.assertEqual(self.win.chat.call_args_list,[call(90,12,'/list #200')])
    def test_assembly(self):
        import setup_hud
        for name in setup_hud.MODULES:
            self.assertTrue((setup_hud.SRC/name).is_file(),name)


    def test_partial_page_then_slow_server(self):
        first={1:'40',2:'-4',4:'401',7:'44',12:'49',15:'42'}
        second={16:'41',17:'4',18:'45'}
        frames=[{}]+[first]*6+[{},second,{17:'4',18:'45'}]
        self.assertEqual(self.simulate(frames,'4'),(17,True))
        self.win.next_page.assert_called_once()
        self.assertEqual(self.win.chat.call_args_list,[call(90,12,'/list #4'),call(90,12,'/jukebox 17')])

    def test_read_again_before_leaving_incomplete_page(self):
        partial={1:'41',3:'44',6:'-45',10:'4'}
        complete={**partial,2:'-4'}
        self.assertEqual(self.simulate([{},partial,partial,complete,complete],'-4'),(2,True))
        self.win.next_page.assert_not_called()

    def test_f8_page_two(self):
        first={i:str(40+i) for i in range(1,16)}
        last={16:'4',17:'-4'}
        self.assertEqual(self.simulate([{},first,first,last,last],'-4',False),(17,False))
        self.win.next_page.assert_called_once()
        self.win.chat.assert_called_once_with(90,12,'/list #–4')
        self.assertEqual(self.simulate([last],'-4',False,17),(17,True))
        self.win.chat.assert_called_once_with(90,12,'/jukebox 17')

    def test_duplicate_and_faint_arrow(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            self.simulate([{}]+[{1:'4',2:'4'}]*2,'4')
        self.assertEqual(self.win.chat.call_count,1)
        with self.assertRaisesRegex(ValueError,'No verified'):
            self.simulate([{}]+[{i:str(i+20) for i in range(1,16)}]*4,'4',arrows=False)
        self.win.next_page.assert_not_called()

class ProfileReader(unittest.TestCase):
    def test_racing_tables(self):
        page=MagicMock()
        page.goto.return_value.status=200
        rows=[(['missing'],[(f'maps.php?uid=m{i}',f'Kackiest Kacky #–{i}') for i in range(1,211)])]
        def finish_loading(*args,**kwargs):
            rows.extend((['date','map',str(i)],[(f'maps.php?uid=f{i}',f'Kackiest Kacky #{i}')]) for i in range(1,412))
        page.wait_for_function.side_effect=finish_loading
        page.locator.return_value.evaluate_all.side_effect=lambda script:list(rows)
        data=club.checked_profile(club.table(page,club.player_url('12')))
        page.evaluate.assert_not_called()
        self.assertEqual(club.profile_summary(data),'411 finished  •  210 unfinished  •  621 maps')
        self.assertEqual(data['m169']['n'],'-169')
        self.assertTrue(data['f411']['status'].startswith('Rank #411 '))

    def test_wait_failure(self):
        page=MagicMock()
        page.goto.return_value.status=200
        page.wait_for_function.side_effect=TimeoutError()
        with self.assertRaisesRegex(ValueError,'history'):
            club.table(page,club.player_url('12'))
        page.locator.assert_not_called()

    def test_unreadable_rank(self):
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            club.checked_profile([(['missing'],[('maps.php?uid=A','Kacky #1')]),
                (['date','map','loading'],[('maps.php?uid=B','Kacky #2')])])

    def test_unavailable_site(self):
        page=MagicMock()
        page.goto.return_value.status=503
        with self.assertRaisesRegex(ValueError,'HTTP 503'):
            club.table(page,club.player_url('12'))

    def test_pagination_javascript(self):
        import shutil,subprocess
        node=shutil.which('node')
        if not node:
            self.skipTest('JavaScript regression test requires Node.js')
        script="""
        const assert=require('node:assert/strict')
        let draws=[]
        const tables=[undefined,null,{pages:1},{pages:3,serverSide:true},{pages:4}].map(info=>({
            tBodies:[{}],page:{info:()=>info,len:n=>({draw:reset=>draws.push([n,reset])})}
        }))
        tables.push({tBodies:[]},{tBodies:[{}]})
        const document={querySelectorAll:()=>tables}
        const window={jQuery:Object.assign(el=>({DataTable:()=>el}),{fn:{dataTable:{isDataTable:()=>true}}})}
        const expand=""" + club.EXPAND_TABLES + """
        expand()
        assert.deepEqual(draws,[[-1,false]])
        const ready=""" + club.PROFILE_READY + """
        let values={}
        document.getElementById=id=>({tBodies:[{querySelector:()=>values[id]==='ok',innerText:values[id]}]})
        for(const first of ['history','missing']){
            values={history:'Loading...',missing:'Loading...'}
            values[first]='ok'
            assert.equal(ready(),false)
            const other=first==='history'?'missing':'history'
            values[other]='ok'
            assert.equal(ready(),true)
            values[other]='No data available in table'
            assert.equal(ready(),true)
        }
        """
        subprocess.run([node,'-e',script],check=True,timeout=15)
