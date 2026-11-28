"""Actual Qt workspace smoke; no private source, remote calls or worker startup."""
import sys
import tempfile
import time
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6 import QtWidgets as W
from vrs_qt_workspace import Workspace
from vrs_operations import Operations
from vrs_desktop_api import ReadLedger
from vrs_core import sha
import test_vrs_runtime as fixtures


class WorkspaceTests(unittest.TestCase):
    def test_workspace_navigation_and_preferences(self):
        from unittest.mock import patch
        f=fixtures.RuntimeTests();self.addCleanup(f.doCleanups)
        with patch.object(tempfile,'tempdir',str(Path(tempfile.gettempdir()).resolve())):f.setUp()
        run=f.run_to_review();api=Operations(f.root);db=ReadLedger(f.root).db;before=sha(db)
        app=W.QApplication.instance() or W.QApplication([])
        window=Workspace(api);window.show()
        def settle(status=False):
            end=time.monotonic()+30
            while time.monotonic()<end:
                app.processEvents()
                if window.task is None and (not status or window.status_value is not None):return
                time.sleep(.01)
            self.fail('Workspace timeout: '+window.statusBar().currentMessage())
        try:
            settle(True);self.assertEqual(window.status_value['review'],'1')
            item=window.item['id'];canvas=window.canvas
            window.navigate('Overview');settle()
            self.assertEqual(window.overview_table.item(0,0).text(),run)
            window.overview_table.selectRow(0);window.open_evidence('Overview');settle()
            self.assertIn('UNADJUDICATED',window.evidence_text.toPlainText())
            window.navigate('Jobs');settle();window.jobs_table.selectRow(0);window.load_job_detail();settle()
            self.assertIn('REVIEW_PENDING',window.job_detail.toPlainText())
            window.navigate('Sources');settle();self.assertEqual(window.source_table.rowCount(),0)
            window.navigate('Logs');settle()
            window.navigate('Settings');window.language_choice.setCurrentIndex(window.language_choice.findData('en'));window.theme_choice.setCurrentIndex(window.theme_choice.findData('light'))
            with patch.object(api,'catalog',side_effect=AssertionError('No catalog revalidation for cosmetic preferences')):
                window.save_preferences();settle()
            self.assertEqual(api.settings()['theme'],'light');self.assertEqual(window.nav_buttons['Overview'].text(),'Overview')
            window.navigate('Review');settle();self.assertIs(window.canvas,canvas);self.assertEqual(window.item['id'],item)
            self.assertTrue(window.toolbar.isVisible())
            self.assertEqual(sha(db),before);self.assertEqual(f.app.ledger.outbox(),[])
            window.resize(1024,650);app.processEvents()
            print('QT_WORKSPACE_GEOMETRY',window.width(),window.height(),window.review_panel.width(),window.review_panel.height(),flush=True)
            for button in (window.save_button,window.submit_button):self.assertTrue(button.isVisible())
        finally:
            window.status_timer.stop();end=time.monotonic()+30
            while (window.task is not None or window.status_task is not None) and time.monotonic()<end:app.processEvents();time.sleep(.01)
            window.close();app.processEvents()


if __name__=='__main__':unittest.main()
