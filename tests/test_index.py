from pathlib import Path
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'script/py'))
from file_index import scan_files


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rzu-index-test-')
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_supported_files_and_excluded_directories(self):
        (self.root / 'Notes.TXT').write_text('fixture', encoding='utf-8')
        (self.root / 'ignored.exe').write_text('not a document', encoding='utf-8')
        ignored = self.root / 'node_modules'
        ignored.mkdir()
        (ignored / 'hidden.txt').write_text('fixture', encoding='utf-8')
        entries, skipped = scan_files([str(self.root)], threading.Event(), lambda count: None)
        self.assertEqual([entry['name'] for entry in entries], ['Notes.TXT'])
        self.assertEqual(entries[0]['type'], 'Documents')
        self.assertEqual(skipped, 0)

    def test_cancel_before_scan(self):
        (self.root / 'notes.txt').write_text('fixture', encoding='utf-8')
        stop = threading.Event()
        stop.set()
        entries, skipped = scan_files([str(self.root)], stop, lambda count: None)
        self.assertEqual(entries, [])
        self.assertEqual(skipped, 0)

    def test_missing_folder_is_reported(self):
        entries, skipped = scan_files([str(self.root / 'missing')], threading.Event(), lambda count: None)
        self.assertEqual(entries, [])
        self.assertEqual(skipped, 1)


if __name__ == '__main__':
    unittest.main()
