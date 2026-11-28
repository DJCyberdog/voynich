"""Actual Qt workspace smoke; no private source, remote calls or worker startup."""
import sys
import os
import tempfile
import time
import json
import math
import statistics
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6 import QtWidgets as W,QtCore as C,QtTest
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
        from PIL import Image
        run=f.run_to_review();api=Operations(f.root);db=ReadLedger(f.root).db;before=sha(db)
        image=f.root/'glyph.png';Image.new('RGB',(20,30),'white').save(image)
        catalog=f.file('guided-catalog.json',dict(schema=1,preview=True,schemes=[dict(id='Eva-',name='EVA',version='fixture',source='synthetic',coverage='subset',entries=[dict(label='a',samples=[dict(file=image.name,sha256=sha(image),source='fixture page')])])]))
        cfg=api.settings();cfg.update(reviewer='fixture',interpreter=sys.executable,catalog=catalog['path']);api.save_settings(cfg)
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
            settle(True);self.assertEqual(window.status_value['review'],'1');self.assertIsNone(window.tray)
            from vrs_tray_controls import Snapshot
            self.assertEqual(window.tray_view.review,1)
            if sys.platform=='win32' and W.QSystemTrayIcon.isSystemTrayAvailable():
                window.enable_tray();self.assertIsNotNone(window.tray);self.assertTrue(window.tray.isVisible())
                window.tray_view=Snapshot();window.update_tray();self.assertTrue(all(not a.isEnabled() for a in window.tray_actions.values()))
                window.enable_tray();self.assertFalse(window.isVisible());window.open_from_tray();self.assertTrue(window.isVisible())
                window.tray.hide();window.tray.deleteLater();window.tray=None
            print('QT_TRAY_SCOPE '+('HOSTED_NATIVE_API' if sys.platform=='win32' and W.QSystemTrayIcon.isSystemTrayAvailable() else 'UNAVAILABLE'),flush=True)
            item=window.item['id'];canvas=window.canvas
            window.navigate('Overview');settle()
            self.assertEqual(window.overview_table.item(0,0).text(),run)
            window.overview_table.selectRow(0);window.open_evidence('Overview');settle()
            self.assertIn('UNADJUDICATED',window.evidence_text.toPlainText())
            window.navigate('Jobs');settle();window.jobs_table.selectRow(0);window.load_job_detail();settle()
            self.assertIn('REVIEW_PENDING',window.job_detail.toPlainText())
            window.navigate('Sources');settle();self.assertEqual(window.source_table.rowCount(),0)
            window.navigate('Logs');settle()
            window.navigate('Settings');settle();window.language_choice.setCurrentIndex(window.language_choice.findData('en'));window.theme_choice.setCurrentIndex(window.theme_choice.findData('light'))
            with patch.object(api,'catalog',side_effect=AssertionError('No catalog revalidation for cosmetic preferences')):
                window.save_preferences();settle()
            self.assertEqual(api.settings()['theme'],'light');self.assertEqual(window.nav_buttons['Overview'].text(),'Overview')
            window.limit_widgets['cpu_threads'].setValue(2);window.save_limits();settle();self.assertEqual(api.settings_ops()['cpu_threads'],2)
            window.navigate('Review');settle();self.assertIs(window.canvas,canvas);self.assertEqual(window.item['id'],item)
            self.assertTrue(window.toolbar.isVisible())
            window.navigate('Identify');settle();g=window.guided
            g.scheme_box.setCurrentText('Eva-');settle();self.assertEqual(len(g.tiles),1);self.assertFalse(g.draft.isEnabled());self.assertFalse(g.tiles[0][1].isChecked())
            g.tiles[0][1].click();self.assertEqual(window.maps['Eva-'][1].currentData(),'a');self.assertFalse(g.draft.isEnabled());self.assertEqual(window.maps['STA1'][0].token(),'unreviewed')
            g.all_button.click();settle();self.assertEqual([n for n,_,_ in g.tiles],window.queue['inventory']['Eva-']);self.assertTrue(g.tiles[0][1].isChecked());self.assertFalse(g.tiles[1][2]);self.assertFalse(g.tiles[1][1].isEnabled())
            g.scheme_box.setCurrentText('STA1');settle();self.assertEqual(len(g.tiles),len(window.queue['inventory']['STA1']));self.assertTrue(all(not valid for _,_,valid in g.tiles));g.all_button.click();settle();self.assertEqual(len(g.tiles),0);g.unknown.click();self.assertTrue(g.draft.isEnabled());self.assertEqual(window.maps['STA1'][0].token(),'unknown')
            g.draft.click();settle();self.assertEqual(len(api.candidate_drafts(window.item,window.queue['snapshot'])),1)
            window.navigate('Review');settle();self.assertEqual(window.maps['Eva-'][1].currentData(),'a');self.assertEqual(window.maps['STA1'][0].token(),'unknown')
            window.navigate('Settings');settle();window.language_choice.setCurrentIndex(window.language_choice.findData('de'));window.save_preferences();settle()
            self.assertEqual(window.save_button.text(),'Entwurf speichern');self.assertEqual(window.maps['Eva-'][0].token(),'mapped');self.assertEqual(window.maps['Eva-'][0].currentText(),'Zugeordnet');self.assertEqual(window.maps['STA1'][0].token(),'unknown')
            window.navigate('Review');settle();self.assertEqual(window.item['id'],item)
            self.assertEqual(sha(db),before);self.assertEqual(f.app.ledger.outbox(),[])
            def inside(widget):
                self.assertTrue(widget.isVisible(),widget.objectName() or widget.text())
                self.assertGreater(widget.width(),0);self.assertGreater(widget.height(),0)
                parent=widget.parentWidget()
                while parent is not None:
                    rect=C.QRect(widget.mapTo(parent,C.QPoint(0,0)),widget.size())
                    self.assertTrue(parent.rect().contains(rect),f"{widget.text()} clipped: {rect} / {parent.rect()}")
                    if parent is window:break
                    parent=parent.parentWidget()
            for language in ('en','de'):
                window.config['language']=language;window.retranslate()
                for width,height in ((800,600),(1024,650),(1440,900),(1920,1080),(2560,1440),(3440,1440),(3840,2160)):
                    window.resize(width,height);app.processEvents()
                    for button in (window.save_button,window.submit_button,*window.nav_buttons.values()):inside(button)
                    window.reference_toggle.setFocus();QtTest.QTest.keyClick(window.reference_toggle,C.Qt.Key.Key_Space);app.processEvents()
                    self.assertFalse(window.reference_panel.isVisible())
                    for button in (window.save_button,window.submit_button):inside(button)
                    QtTest.QTest.keyClick(window.reference_toggle,C.Qt.Key.Key_Space);app.processEvents();self.assertTrue(window.reference_panel.isVisible())
                    screen=window.screen().availableGeometry()
                    print('QT_WORKSPACE_GEOMETRY '+json.dumps(dict(language=language,requested=[width,height],actual=[window.width(),window.height()],available=[screen.width(),screen.height()],dpr=window.devicePixelRatio(),scale=os.environ.get('QT_SCALE_FACTOR','default'),primary_inside=True,requested_match=(window.width(),window.height())==(width,height),native_owner=False)),flush=True)
            window.config['language']=api.settings()['language'];window.retranslate()
            window.resize(1024,650);app.processEvents()
            if os.environ.get('VRS_QT_LAYOUT_ONLY')=='1':return
            def profile(label):
                window.navigate('Review');settle()
                measurements={}
                for name,fn in [('theme',lambda:window.apply_theme('light')),('cached_region',lambda:window.context(False)),('zoom_pair',lambda:(window.canvas.zoom(1.25),window.canvas.zoom(.8))),('navigation',lambda:(window.navigate('Settings',False),window.navigate('Review',False)))]:
                    samples=[]
                    for _ in range(20):
                        started=time.perf_counter();fn();app.processEvents();samples.append((time.perf_counter()-started)*1000)
                    measurements[name]=dict(n=len(samples),p50_ms=statistics.median(samples),p95_ms=sorted(samples)[math.ceil(.95*len(samples))-1],max_ms=max(samples))
                print('QT_WORKSPACE_PROFILE '+json.dumps(dict(scope='hosted synthetic',worker=label,actual_size=[window.width(),window.height()],measurements=measurements)),flush=True)
            profile('stopped')
            window.navigate('Settings');settle();samples={k:[] for k in ('theme_save','language_save','simple_save','unchanged_save')}
            original_identity=window.identity.text()
            for name in samples:
                for _ in range(10):
                    if name=='theme_save':window.theme_choice.setCurrentIndex(1-window.theme_choice.currentIndex())
                    elif name=='language_save':window.language_choice.setCurrentIndex(1-window.language_choice.currentIndex())
                    elif name=='simple_save':window.identity.setText('fixture' if window.identity.text()!='fixture' else 'fixture-alt')
                    start=time.perf_counter();window.save_preferences();deadline=time.monotonic()+10
                    while window.task is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.001)
                    self.assertIsNone(window.task);app.processEvents();self.assertEqual(api.settings()['language'],window.language_choice.currentData());self.assertEqual(api.settings()['theme'],window.theme_choice.currentData());self.assertEqual(api.settings()['reviewer'],window.identity.text());samples[name].append((time.perf_counter()-start)*1000)
            window.identity.setText(original_identity);window.save_preferences();settle()
            print('QT_PREFERENCE_PROFILE '+json.dumps({k:dict(n=len(v),p50_ms=statistics.median(v),p95_ms=sorted(v)[math.ceil(.95*len(v))-1],max_ms=max(v)) for k,v in samples.items()}),flush=True)
            window.navigate('Jobs');settle(True);window.jobs_table.selectRow(0);window.update_job_actions()
            self.assertTrue(window.start_button.isEnabled());self.assertFalse(window.stop_button.isEnabled())
            window.start_worker();settle();self.assertEqual(api.session()['state'],'RUNNING');self.assertTrue(window.stop_button.isEnabled())
            profile('managed process running; parked fixture');window.navigate('Jobs');settle();window.update_job_actions()
            window.stop_worker();settle();self.assertIn(api.session()['state'],('STOP_REQUESTED','STOPPED'))
            deadline=time.monotonic()+30
            while api.session()['state']!='STOPPED' and time.monotonic()<deadline:app.processEvents();time.sleep(.05)
            self.assertEqual(api.session()['state'],'STOPPED');self.assertEqual(f.app.ledger.outbox(),[])
        finally:
            window.status_timer.stop();end=time.monotonic()+30
            while (window.task is not None or window.status_task is not None) and time.monotonic()<end:app.processEvents();time.sleep(.01)
            if api.session()['state'] in ('RUNNING','STOP_REQUESTED'):
                api.stop();deadline=time.monotonic()+30
                while api.session()['state']!='STOPPED' and time.monotonic()<deadline:time.sleep(.05)
            window.close();app.processEvents()


if __name__=='__main__':unittest.main()
