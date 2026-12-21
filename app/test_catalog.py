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
                self.assertEqual(set(versions),{'0.1.1','0.5.0'}|{'0.2.'+str(i) for i in range(25)})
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
