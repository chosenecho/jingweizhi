"""Cache restore must enter the worker pool with stable, confined parent paths."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.jingweizhi.sources import locks


class RestoreTest(unittest.TestCase):
    def test_parallel_first_restore_and_recheck(self):
        with tempfile.TemporaryDirectory() as temp:
            root, source = Path(temp) / 'new' / 'cache', Path(temp) / 'src'
            items = []
            for i in range(8):
                key, data = 'jp/sub/%05d' % i, bytes([i])
                (source / key).parent.mkdir(parents=True, exist_ok=True)
                (source / key).write_bytes(data)
                items.append(dict(path=key, size=1, sidecar='.json',
                                  receipt=dict(sha256=hashlib.sha256(data).hexdigest())))
            pool = locks.ThreadPoolExecutor

            def checked_pool(workers):
                self.assertTrue((root / 'jp/sub').is_dir())
                return pool(workers)

            with patch.object(locks, 'lock', return_value=items), patch.object(locks, 'ThreadPoolExecutor', checked_pool):
                locks.hydrate(root, source, workers=6)
                locks.hydrate(root, source)
                (root / items[0]['path']).write_bytes(b'x')
                with self.assertRaisesRegex(RuntimeError, 'Existing cache differs'):
                    locks.hydrate(root, source)

    def test_no_directory_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'cache'
            with patch.object(locks, 'lock', return_value=[dict(path='../escape/item')]):
                with self.assertRaisesRegex(ValueError, 'Invalid path'):
                    locks.hydrate(root)
            self.assertFalse((root.parent / 'escape').exists())
