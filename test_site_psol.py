import http.client
import re
import threading
import unittest
from http.server import ThreadingHTTPServer
from acervo.servidor import DOMINIO, Manipulador, SITE_DIR


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path, host=DOMINIO):
        cliente = http.client.HTTPConnection(*self.server.server_address, timeout=40)
        try:
            cliente.request("GET", path, headers={"Host": host, "X-Forwarded-Proto": "https"})
            res = cliente.getresponse()
            data = res.read()
            self.assertEqual(res.status, 200, (path, data[-250:]))
            return data.decode() if "charset" in res.getheader("Content-Type") else data
        finally:
            cliente.close()

    @unittest.skipUnless((SITE_DIR / "index.html").exists(), "Site institucional não instalado")
    def test_inicio(self):
        home = self.get("/")
        self.assertIn("PSOL Taquarituba", home)
        for path in set(re.findall(r'(?:href|src)="(/[^"]+)"', home)) | {
                "/assets/BarlowCondensed-Black.ttf", "/transparencia/busca?q=escola"}:
            with self.subTest(path=path):
                page = self.get(path)
                if isinstance(page, str):
                    self.assertIn('href="/">PSOL Taquarituba', page)
                    self.assertNotRegex(page.replace('href="/"', ""), r'(?:href|action|src)="/(?!transparencia/)')
                    self.assertNotIn("/transparencia/transparencia/", page)

    def test_enderecos(self):
        self.assertIn('href="/busca', self.get("/", "transparencia.myall.net.br"))
        for path in ("/robots.txt", "/transparencia/api", "/transparencia/sitemap.xml"):
            self.assertIn("https://" + DOMINIO + "/transparencia/", self.get(path))

