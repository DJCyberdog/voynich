import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from nakala_grabber import doi, safe_name, identifiers, verified, records, download

class TestGrabber(unittest.TestCase):
    def test_doi(self):
        self.assertEqual(doi('https://nakala.fr/collection/10.34847/nkl.93ee3ts1'), '10.34847/nkl.93ee3ts1')
        with self.assertRaises(ValueError): doi('../bad')
    def test_name(self):
        self.assertNotIn('/', safe_name('../../foo.xml'))
    def test_pages(self):
        pages = iter([{'data': [{'identifier':'10.1/a'}], 'total':2}, {'data':[{'identifier':'10.1/b'}], 'total':2}])
        self.assertEqual(list(identifiers('10.1/c', lambda _:next(pages))), ['10.1/a','10.1/b'])
    def test_short_pages(self):
        pages = iter([['10.1/a'], ['10.1/b'], []])
        self.assertEqual(list(identifiers('10.1/c', lambda _:next(pages))), ['10.1/a','10.1/b'])
    def test_repeated(self):
        with self.assertRaises(ValueError): list(identifiers('10.1/c', lambda _: {'data':['10.1/a']}))
    def test_unknown(self):
        with self.assertRaises(ValueError): records({'unexpected': []})
    def test_hash(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'data'; f.write_bytes(b'abc')
            self.assertTrue(verified(f, hashlib.sha1(b'abc').hexdigest(), 3))
            self.assertFalse(verified(f, hashlib.sha1(b'abc').hexdigest(), 4))
            self.assertFalse(verified(f, '0'*40, 3))
    def test_download_resume(self):
        data = b'<TEI/>'
        file = {'name':'test.xml', 'sha1':hashlib.sha1(data).hexdigest(), 'size':len(data)}
        with tempfile.TemporaryDirectory() as d, patch('nakala_grabber.request', return_value=io.BytesIO(data)) as get:
            first = download('10.1/test', file, Path(d))
            second = download('10.1/test', file, Path(d))
            self.assertEqual(first, second)
            self.assertEqual(first['sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(get.call_count, 1)
    def test_bad_download(self):
        file = {'name':'test.xml','sha1':'0'*40,'size':3}
        with tempfile.TemporaryDirectory() as d, patch('nakala_grabber.request', return_value=io.BytesIO(b'abc')):
            with self.assertRaises(ValueError): download('10.1/test', file, Path(d))
            self.assertTrue(all(p.suffix == '.part' for p in Path(d).iterdir()))

if __name__ == '__main__': unittest.main()
