"""Check real loopback requests, including reusing a socket between map shards."""
from functools import partial
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase

from src.jingweizhi.common.preview import PreviewHandler


class PreviewTests(TestCase):
    def test_static_keepalive_and_no_listing(self):
        with TemporaryDirectory() as root:
            (Path(root) / 'a.js').write_bytes(b'first')
            (Path(root) / 'b.js').write_bytes(b'second')
            handler = partial(PreviewHandler, directory=root)
            with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                client = HTTPConnection(*server.server_address, timeout=5)
                try:
                    client.connect()
                    original_socket = client.sock
                    for method, path, body in [('GET', '/a.js', b'first'),
                                               ('HEAD', '/b.js', b''),
                                               ('GET', '/b.js', b'second')]:
                        client.request(method, path)
                        response = client.getresponse()
                        self.assertEqual(response.status, 200)
                        self.assertEqual(response.read(), body)
                        self.assertIs(client.sock, original_socket)
                    client.request('GET', '/')
                    response = client.getresponse()
                    self.assertEqual(response.status, 403)
                    self.assertNotIn(b'a.js', response.read())
                finally:
                    client.close()
                    server.shutdown()
                    thread.join()
