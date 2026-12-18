"""Static files on the loopback preview server and in local map benchmarks."""
from http.server import SimpleHTTPRequestHandler


class PreviewHandler(SimpleHTTPRequestHandler):
    # Reuse the browser's small connection pool across thousands of map shards.
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True
    timeout = 30

    def list_directory(self, path):
        self.send_error(403)
