"""Qt migration smoke using an actual disposable VRS ledger, not a mock queue."""
import sys
import tempfile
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
        from unittest.mock import patch
        f=fixtures.RuntimeTests();self.addCleanup(f.doCleanups)
        with patch.object(tempfile,'tempdir',str(Path(tempfile.gettempdir()).resolve())):f.setUp()
        from PIL import Image
        run=f.run_to_review();db=ReadLedger(f.root).db;before=sha(db)
        image=f.root/'glyph.png';Image.new('RGB',(20,30),'white').save(image)
        catalog=f.file('catalog.json',dict(schema=1,preview=True,schemes=[dict(id='Eva-',name='EVA',version='fixture',source='synthetic',coverage='subset',entries=[dict(label='a',samples=[dict(file=image.name,sha256=sha(image),source='fixture page')])])]))
        api=Desktop(f.root);cfg=api.settings();cfg.update(reviewer='fixture',interpreter=sys.executable,catalog=catalog['path']);api.save_settings(cfg)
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
            window.vectors_loaded((Image.new('RGB',(30,30),'white'),[1,1,5,5],[[(1,1),(5,5)]],1,dict(skeleton=[[(1.5,1.5),(2.5,2.5)]],nodes=[(2.5,2.5,3)],hypotheses={'splits':[('s1',[[1,1,3,5],[3,1,5,5]]),('s2',[[1,1,5,3],[1,3,5,5]])],'pairs':[],'compounds':[]})),'majority')
            self.assertTrue(any(i.data(0)=='vector-evidence' for i in window.canvas.scene_object.items()))
            window.layer.setCurrentText('skeleton');self.assertTrue(any(i.data(0)=='vector-node' for i in window.canvas.scene_object.items()))
            window.layer.setCurrentText('splits');self.assertEqual(sum(i.data(0)=='vector-hypothesis' for i in window.canvas.scene_object.items()),2)
            window.step_hypothesis(1);self.assertEqual(window.hypothesis,1);window.context(False)
            self.assertEqual(sha(db),before);self.assertEqual(f.app.ledger.outbox(),[])
            window.scheme.setCurrentText('Eva-');window.refs.setCurrentIndex(window.refmodel.index(0,0));settle()
            self.assertFalse(window.sample.pixmap().isNull());self.assertIn('PREVIEW',window.sample_meta.text())
            window.assign_reference();self.assertEqual(window.maps['Eva-'][0].currentText(),'mapped')
            self.assertEqual(window.maps['STA1'][0].currentText(),'unreviewed')
            window.save_decision(False);settle();self.assertFalse(api.drafts());self.assertIn('Unavailable',window.statusBar().currentMessage())
            window.maps['STA1'][0].setCurrentText('unknown');window.save_decision(False);settle();self.assertEqual(len(api.drafts()),1)
            self.assertEqual(sha(db),before)
            rows=api.candidate_drafts(window.item,window.queue['snapshot']);self.assertEqual(len(rows),1)
            window.reset_mappings();window.apply_draft(rows[0]);self.assertEqual(window.maps['Eva-'][1].currentData(),'a');self.assertEqual(window.maps['STA1'][0].currentText(),'unknown')
            stale=dict(rows[0],decision=dict(rows[0]['decision'],expected_revision=99));self.assertRaises(ValueError,window.apply_draft,stale)
            window.open_gallery();settle();self.assertIsNotNone(window.gallery);window.gallery.reject();app.processEvents();self.assertIsNone(window.gallery)
            self.assertEqual(sha(db),before)
            window.kind.setCurrentText('deferred');window.save_decision(True);settle();self.assertEqual(f.app.review_items(run)['snapshot']['deferred'],1)
            self.assertEqual(window.item['revision'],1);self.assertEqual(api.candidate_drafts(window.item,window.queue['snapshot']),[])
            window.show_revision();settle();self.assertIn('Previous committed revision 1',window.provenance.toPlainText())
            window.kind.setCurrentText('false_positive');window.save_decision(True);settle();self.assertEqual(f.app.review_items(run)['snapshot']['resolved'],1);self.assertEqual(f.app.ledger.outbox(),[])
        finally:
            settle();window.close();app.processEvents()


if __name__=='__main__':unittest.main()
