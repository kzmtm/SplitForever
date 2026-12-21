import hashlib,io,json,queue,threading,unittest,zipfile
from contextlib import redirect_stdout,redirect_stderr
from http.client import HTTPConnection
from http.server import HTTPServer
from urllib.parse import urlsplit
from unittest.mock import patch
import setup_hud as sh
import wizard,verify

class CatalogTests(unittest.TestCase):
    def test_catalog_over_http(self):
        output=io.StringIO()
        with redirect_stdout(output),redirect_stderr(io.StringIO()),patch.object(sh.trace,'event'),HTTPServer(('127.0.0.1',0),sh.handler(sh.resources())) as http:
            worker=threading.Thread(target=http.serve_forever,args=(.02,),daemon=True)
            worker.start()
            def get(path,method='GET'):
                client=HTTPConnection(*http.server_address,timeout=3)
                try:
                    client.request(method,path)
                    response=client.getresponse()
                    self.assertEqual(response.status,200)
                    self.assertIn('no-store',response.getheader('Cache-Control'))
                    return response.read()
                finally:
                    client.close()
            try:
                self.assertEqual(get('/','HEAD'),b'')
                index=get('/index.json?refresh=1')
                self.assertEqual(get('/'),index)
                versions=json.loads(index)['products']['SplitForever']['versions']
                self.assertEqual(set(versions),{'0.5.0'})
                self.assertEqual(next(iter(versions)),wizard.VERSION)
                hashes=set()
                for number,meta in versions.items():
                    url=meta['download_link']
                    self.assertEqual(url,sh.URL+'SplitForever-'+number+'.zip')
                    payload=get(urlsplit(url).path)
                    digest=hashlib.sha256(payload).hexdigest()
                    self.assertEqual(meta['hash_sha256'],digest)
                    hashes.add(digest)
                    with zipfile.ZipFile(io.BytesIO(payload)) as z:
                        self.assertEqual(z.namelist(),['SplitForever.dll'])
                        self.assertEqual(hashlib.sha256(z.read(meta['executable'])).hexdigest(),verify.EXPECTED)
                self.assertEqual(len(hashes),len(versions))
            finally:
                http.shutdown()
                worker.join()
        self.assertEqual(output.getvalue().count('SF_INDEX_SENT'),2)
        self.assertEqual(output.getvalue().count('SF_PACKAGE_SENT'),len(versions))

    def test_status(self):
        events=queue.Queue()
        with patch('wizard.subprocess.Popen') as proc:
            child=proc.return_value.__enter__.return_value
            child.stdout=['SF_FEED_READY\n','SF_INDEX_SENT\n','SF_PACKAGE_SENT SplitForever-0.5.0.zip\n']
            child.wait.return_value=0
            wizard.run(wizard.plan('loader'),events)
        self.assertEqual([key for key,_ in events.queue],['step','ready','feed','feed','done'])

class FreshPC(unittest.TestCase):
    sample="""servers:
  - 'https://modloader.tomashu.dev/modloader/TmForever/v1/'
  - 'https://tomashu.pages.dev/modloader/TmForever/v1/'
  - 'https://unlimiter.net/modloader/'
  - 'https://donadigo.com/modloader/'
  - 'http://127.0.0.1:48763/'
"""
    def test_original_listing(self):
        files=sh.resources(True)
        index=files['/index.json']
        self.assertEqual(hashlib.sha256(index).hexdigest(),'dfd7b1d3efcb888c9ef22903985d887f37ddb515a2087e7b4ab32a9c26d90695')
        meta=json.loads(index)['products']['SplitForever']['versions']['0.1.1']
        self.assertEqual(hashlib.sha256(files['/SplitForever-0.1.1.zip']).hexdigest(),meta['hash_sha256'])

    def test_session(self):
        from pathlib import Path
        import tempfile
        for legacy in (True,False):
            for text in (self.sample,sh.without_feed(self.sample),"servers: ['other'] # test\n"):
                with tempfile.TemporaryDirectory() as d,sh.ThreadingHTTPServer(('127.0.0.1',0),sh.handler(sh.resources(legacy))) as server:
                    cfg=Path(d)/'config.yaml'
                    original=b'\xef\xbb\xbf'+text.replace('\n','\r\n').encode()
                    cfg.write_bytes(original)
                    out=io.StringIO()
                    def inspect():
                        self.assertIn('SF_FEED_READY',out.getvalue())
                        self.assertNotIn('SF_INDEX_SENT',out.getvalue())
                        self.assertNotIn('SF_PACKAGE_SENT',out.getvalue())
                        staged=cfg.read_text(encoding='utf-8-sig')
                        self.assertEqual(staged.count(sh.URL),1)
                        self.assertEqual(staged.index('http'),staged.index(sh.URL))
                        if text==self.sample:
                            self.assertEqual(sh.without_feed(staged),sh.without_feed(text))
                        conn=HTTPConnection(*server.server_address,timeout=3)
                        conn.request('GET','/index.json')
                        self.assertEqual(conn.getresponse().read(),sh.resources(legacy)['/index.json'])
                        conn.close()
                        cfg.write_bytes(cfg.read_bytes()+b'other: 5\r\n')
                        return '\n'
                    with patch('sys.argv',['setup_hud.py']+(['--legacy'] if legacy else [])),patch('sys.stdin') as inp,redirect_stdout(out),redirect_stderr(io.StringIO()):
                        inp.readline.side_effect=inspect
                        sh.feed_session(cfg,server,True)
                    self.assertEqual(cfg.read_bytes(),original+b'other: 5\r\n')
                    self.assertEqual(out.getvalue().count('SF_INDEX_SENT'),1)

    def test_loader_path(self):
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as d,patch.dict('os.environ',SystemRoot=d),patch('wizard.subprocess.check_output') as tasks,patch('wizard.subprocess.Popen') as start:
            cfg=Path(d)/'config.yaml'
            cfg.write_text(self.sample)
            with self.assertRaises(ValueError):
                wizard.launch_loader(cfg)
            exe=cfg.with_name('TMLoader.exe')
            exe.touch()
            tasks.return_value=b'"TMLoader.exe","10"'
            with self.assertRaises(ValueError):
                wizard.launch_loader(cfg)
            start.assert_not_called()
            tasks.return_value=b''
            wizard.launch_loader(cfg)
            self.assertEqual(start.call_args.kwargs['cwd'],cfg.resolve().parent)
            self.assertEqual(start.call_args.args[0],[str(exe.resolve())])
            self.assertIn('127.0.0.1',start.call_args.kwargs['env']['NO_PROXY'])
            cfg.write_text('servers: []')
            with self.assertRaises(ValueError):
                wizard.launch_loader(cfg)
