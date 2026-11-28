"""Qt migration smoke using an actual disposable VRS ledger, not a mock queue."""
import sys
import time
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6 import QtWidgets as W
from vrs_qt_desktop import ReviewWindow
from vrs_desktop_api import Desktop,ReadLedger
from vrs_core import sha
import test_vrs_runtime as fixtures


class QtReviewTests(unittest.TestCase):
    def test_actual_review_context_readonly(self):
        f=fixtures.RuntimeTests();f.setUp();self.addCleanup(f.doCleanups)
        run=f.run_to_review();db=ReadLedger(f.root).db;before=sha(db)
        app=W.QApplication.instance() or W.QApplication([])
        window=ReviewWindow(Desktop(f.root));window.show()
        def settle():
            deadline=time.monotonic()+30
            while time.monotonic()<deadline:
                app.processEvents()
                if window.task is None:app.processEvents();return
                time.sleep(.01)
            self.fail('Qt task timeout')
        try:
            settle();self.assertEqual(window.run,run);self.assertIsNotNone(window.crop)
            self.assertEqual(window.mode,'context')
            self.assertEqual(set(window.queue['inventory']),{'Eva-','STA1'})
            self.assertEqual(window.canvas.target.data(0),'candidate-box')
            window.open_page(False);settle();self.assertEqual(window.mode,'page')
            self.assertTrue(any(i.data(0)=='source-region' for i in window.canvas.scene_object.items()))
            self.assertEqual(window.page[0].size,(250,250))
            self.assertEqual(window.page[0].crop(window.page[1]).tobytes(),window.crop[0].crop(window.crop[1]).tobytes())
            window.open_page(True);settle();self.assertEqual(window.zone_page[2]['zone_status'],'UNAVAILABLE')
            window.canvas.locate();self.assertEqual(window.canvas.factor,4.)
            window.context(True);self.assertIsNone(window.canvas.target)
            window.open_locus();settle();self.assertIn('DECLARED',window.provenance.toPlainText())
            self.assertEqual(sha(db),before);self.assertEqual(f.app.ledger.outbox(),[])
        finally:
            settle();window.close();app.processEvents()


if __name__=='__main__':unittest.main()
