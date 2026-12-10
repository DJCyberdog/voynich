"""Hosted disposable migration fixture, optionally installing a real Windows runtime."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import vrs_rc2_migration as migration
import vrs_rc_snapshot as snap
import vrs_source_update as source
from vrs_build_portable import source_payload
from vrs_ledger import Ledger
from vrs_portable import digest
import vrs_portable as portable


@unittest.skipUnless(os.environ.get('VRS_RC1_SOURCE'),'explicit immutable RC1 checkout required')
class CandidateFixture(unittest.TestCase):
    def test_exact_source_and_retained_state(self):
        native_profile=os.environ.get('VRS_RC2_NATIVE_PROFILE')
        if native_profile is not None:
            self.assertIn(native_profile,('review','cpu'))
            self.assertEqual(os.name,'nt','Native migration rehearsal requires Windows')
        native=native_profile is not None
        historical=os.environ.get('VRS_RC2_HISTORICAL_LEDGER')=='1'
        profile=native_profile or ('cpu' if historical else 'cuda')
        old=source_payload(Path(os.environ['VRS_RC1_SOURCE']))
        self.assertEqual(source.blob(old[source.MANIFEST]),source.RC1_BASE_BLOB)
        new=source_payload(Path(__file__).resolve().parent)
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp).resolve();root=home/'rc1'
            if historical:
                # Run the immutable RC1 implementation, not RC2's fixture.
                # The hosted interpreter uses the audited RC2 CPU dependency
                # environment; this qualifies historical schema, not old wheels.
                script="""import json,shutil,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from test_vrs_runtime import RuntimeTests
from vrs_rc_preflight import inspect
f=RuntimeTests()
try:
    f.setUp()
    run=f.run_to_review()
    item=f.app.review_items(run)['items'][0]
    f.app.submit(f.decision(run,item,'deferred'))
    item=f.app.review_items(run)['items'][0]
    f.app.submit(f.decision(run,item,'glyph'))
    report=inspect(f.root)
    assert report['status']=='PREFLIGHT_PASS'
    assert report['counts']['runs']==1 and report['counts']['decision_revisions']==2
    shutil.copytree(f.root,sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(report,sort_keys=True),encoding='utf-8')
finally:
    f.doCleanups()
"""
                evidence=home/'rc1-preflight.json'
                subprocess.run([sys.executable,'-I','-B','-c',script,str(Path(os.environ['VRS_RC1_SOURCE']).resolve()),str(root),str(evidence)],cwd=home,check=True,timeout=180)
                historical_report=json.loads(evidence.read_text(encoding='utf-8'))
            else:root.mkdir()
            for name,data in old.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);snap.write_new(p,data)
            sentinels={'data/pinned.pdf':b'fixture source','models/glyph.bin':b'fixture model','workspace/review.json':b'fixture review','config/private.json':b'fixture config','workspace/outbox/report.json':b'fixture outbox'}
            generated={f'runtime/{profile}/python.exe':b'old runtime',f'.venv/{profile}/Scripts/python.exe':b'old venv','bootstrap/python.exe':b'old bootstrap','cache/downloads/wheel':b'old wheel',f'config/install-{profile}.json':b'{}','config/bootstrap-origin.json':b'{}'}
            for name,data in {**sentinels,**generated}.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            (root/'config/portable.json').write_text(json.dumps(dict(schema=1,profile=profile,root=str(root),plan=f'config/install-{profile}.json',sha256=digest(root/f'config/install-{profile}.json'))),encoding='utf-8')
            (root/'workspace/empty-retained').mkdir()
            db=root/'workspace/vrs095/ledger.sqlite'
            if not historical:
                db.parent.mkdir();Ledger(root,db)
            logical=snap.preflight(root);self.assertIsNotNone(logical)
            if historical:
                self.assertEqual(logical,historical_report['logical_sha256'])
                self.assertEqual(digest(db),historical_report['ledger_sha256'])
                self.assertEqual(snap.inspect(root)['counts'],historical_report['counts'])
            archive=home/'candidate.zip'
            with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
                for name,data in new.items():z.writestr(source.PREFIX+name,data)
            snapshot=home/'snapshot';approved=snap.snapshot(root,snapshot)['manifest_sha256']
            baseline=snap.scan(root,snap.LOCKS)
            target=hashlib.sha256(new[source.MANIFEST]).hexdigest()
            nested=root/'workspace'/'nested-candidate'
            with self.assertRaisesRegex(ValueError,'Candidate destination must be separate from original'):
                migration.prepare(snapshot,approved,archive,digest(archive),target,nested)
            self.assertFalse(nested.exists())
            self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
            out=home/'candidate';report=migration.prepare(snapshot,approved,archive,digest(archive),target,out)
            self.assertEqual(report['status'],'CANDIDATE_PREPARED');self.assertFalse(report['execution_authorized']);self.assertTrue(report['setup_required'])
            self.assertEqual(source.installed(out/'app')[0],new)
            self.assertEqual(snap.preflight(out/'app'),logical)
            for name,data in sentinels.items():self.assertEqual((out/'app'/name).read_bytes(),data)
            for name in (*generated,'config/portable.json'):self.assertFalse((out/'app'/name).exists())
            args=(snapshot,approved,archive,digest(archive),target,out)
            verified=migration.verify_prepared(*args)
            self.assertEqual(verified['status'],'CANDIDATE_VERIFIED')
            self.assertFalse(verified['execution_authorized'])
            self.assertFalse(verified['activation_performed'])
            app=out/'app'
            receipt=out/'candidate.json';raw=receipt.read_bytes()
            marker=app/'config/rc2-handoff.json'
            self.assertEqual(marker.read_bytes(),raw)
            with self.assertRaisesRegex(ValueError,'must be retired'):portable.require_migration_handoff(app)
            marker.unlink()
            with self.assertRaisesRegex(ValueError,'Migration receipt missing'):portable.require_migration_handoff(app)
            marker.write_bytes(raw+b' ')
            with self.assertRaisesRegex(ValueError,'Migration receipt mismatch'):portable.require_migration_handoff(app)
            marker.write_bytes(raw)
            receipt.write_bytes(raw+b' ')
            with self.assertRaisesRegex(ValueError,'receipt mismatch'):
                migration.verify_prepared(*args)
            receipt.write_bytes(raw)
            receipt.unlink()
            with self.assertRaisesRegex(ValueError,'incomplete candidate'):
                migration.verify_prepared(*args)
            receipt.write_bytes(raw)
            empty=app/'workspace/empty-retained';empty.rmdir()
            with self.assertRaisesRegex(ValueError,'inventory mismatch'):
                migration.verify_prepared(*args)
            empty.mkdir()
            extra=app/'unexpected.txt';extra.write_bytes(b'unknown')
            with self.assertRaisesRegex(ValueError,'inventory mismatch'):
                migration.verify_prepared(*args)
            extra.unlink()
            for name in ('workspace/review.json',source.MANIFEST):
                with self.subTest(tampered=name):
                    p=app/name;original=p.read_bytes()
                    p.write_bytes(original+b'X')
                    with self.assertRaisesRegex(ValueError,'inventory mismatch'):
                        migration.verify_prepared(*args)
                    p.write_bytes(original)
            self.assertEqual(migration.verify_prepared(*args),verified)
            self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
            self.assertEqual(snap.verify(snapshot,approved)['inventory'],baseline)
            with self.assertRaisesRegex(ValueError,'wrong target manifest'):
                migration.prepare(snapshot,approved,archive,digest(archive),'0'*64,home/'wrong')
            self.assertFalse((home/'wrong').exists())
            self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
            original_args=(snapshot,approved,archive,digest(archive),target,root)
            original=migration.verify_original(*original_args)
            self.assertEqual(original['status'],'ORIGINAL_VERIFIED')
            self.assertFalse(original['execution_authorized'])
            self.assertFalse(original['activation_performed'])
            changed=root/'workspace/review.json';original_bytes=changed.read_bytes()
            changed.write_bytes(b'new owner decision')
            with self.assertRaisesRegex(ValueError,'original changed since snapshot'):
                migration.verify_original(*original_args)
            self.assertEqual(changed.read_bytes(),b'new owner decision')
            changed.write_bytes(original_bytes)
            self.assertEqual(migration.verify_original(*original_args),original)
            restore_dir=home/'rollback-rehearsal'
            self.assertEqual(snap.restore(snapshot,restore_dir,approved)['status'],'RESTORE_PASS')
            restored=restore_dir/'app'
            self.assertEqual(snap.scan(restored),baseline)
            self.assertEqual(source.installed(restored)[0],old)
            self.assertEqual(snap.preflight(restored),logical)
            if historical:
                for location in (root,app,restored,snapshot/'payload'):
                    observed=snap.inspect(location)
                    for key in ('status','counts','run_states','outbox_states','ledger_sha256','logical_sha256'):
                        self.assertEqual(observed[key],historical_report[key],key)
            with self.assertRaisesRegex(ValueError,'original installed root mismatch'):
                migration.verify_original(*original_args[:-1],restored)
            self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
            self.assertEqual(migration.verify_prepared(*args),verified)
            # Rehearse interrupted setup in a second disposable candidate,
            # preserving its partial runtime and never touching the valid one.
            interrupted=home/'interrupted';retry=home/'retry'
            migration.prepare(*args[:-1],interrupted)
            failed=interrupted/'app'
            (failed/'runtime'/profile).mkdir(parents=True)
            (failed/'runtime'/profile/'partial.exe').write_bytes(b'interrupted setup')
            (failed/'temp').mkdir(exist_ok=True)
            (failed/'temp'/'partial-download').write_bytes(b'partial')
            retry_args=(*args[:-1],interrupted,retry)
            private=failed/'workspace/review.json';saved=private.read_bytes()
            private.write_bytes(b'new private decision')
            with self.assertRaisesRegex(ValueError,'retained bytes changed'):
                migration.restart_candidate(*retry_args)
            self.assertFalse(retry.exists());private.write_bytes(saved)
            unexpected=failed/'workspace/new-research.json';unexpected.write_bytes(b'new research')
            with self.assertRaisesRegex(ValueError,'Unexpected candidate files; preserve for manual review'):
                migration.restart_candidate(*retry_args)
            self.assertFalse(retry.exists())
            self.assertEqual(unexpected.read_bytes(),b'new research')
            unexpected.unlink()
            portable.save(failed/'config/portable.json',dict(schema=1))
            with self.assertRaisesRegex(ValueError,'Completed installation'):
                migration.restart_candidate(*retry_args)
            self.assertFalse(retry.exists());(failed/'config/portable.json').unlink()
            interrupted_before=snap.scan(failed,snap.LOCKS)
            restarted=migration.restart_candidate(*retry_args)
            self.assertEqual(restarted['status'],'CANDIDATE_RESTARTED')
            self.assertTrue(restarted['interrupted_preserved'])
            self.assertFalse(restarted['execution_authorized'])
            self.assertEqual(snap.scan(failed,snap.LOCKS),interrupted_before)
            self.assertEqual(migration.verify_prepared(*args[:-1],retry),verified)
            self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
            with self.assertRaises(ValueError):migration.restart_candidate(*retry_args)
            if native:
                # The candidate is installed at its permanent test path. Never
                # move a populated venv; interpreter and receipt bind that path.
                before=snap.scan(app)
                system=Path(os.environ['SystemRoot'])
                ps=system/'System32/WindowsPowerShell/v1.0/powershell.exe'
                env=os.environ.copy()
                env['PATH']=os.pathsep.join(map(str,(system/'System32',system,ps.parent)))
                # Do not inherit PowerShell 7/hosted runner module paths into
                # Windows PowerShell 5.1. Use only its own standard modules.
                env['PSModulePath']=str(ps.parent/'Modules')
                command=[str(ps),'-NoProfile','-ExecutionPolicy','Bypass','-File',str(app/'Setup-Auto.ps1'),'-Profile',profile,'-AcceptDownloads']
                from vrs_auto_setup import BOOTSTRAP
                cached=app/'cache/downloads'/BOOTSTRAP['sha256']/BOOTSTRAP['file']
                cached.parent.mkdir(parents=True,exist_ok=True)
                # Same-size invalid cached archive: must fail at SHA256, before
                # extraction, without creating an installed runtime or receipt.
                with cached.open('xb') as f:f.truncate(BOOTSTRAP['size'])
                bad=subprocess.run(command,cwd=app,env=env,capture_output=True,text=True,timeout=120)
                self.assertNotEqual(bad.returncode,0)
                self.assertIn('Pinned Python download integrity failure.',bad.stdout+bad.stderr)
                self.assertFalse((app/'bootstrap').exists())
                self.assertFalse((app/'config/portable.json').exists())
                cached.unlink()
                subprocess.run(command,cwd=app,env=env,check=True,timeout=1200)
                state=portable.active(app)
                self.assertEqual(state['profile'],profile)
                self.assertEqual(state['plan'],f'config/install-{profile}.json')
                locked=portable.plan(app,profile,state['plan'],state['sha256'])
                self.assertTrue(locked['wheels'])
                self.assertEqual(portable.select_ui(app,state),'qt')
                portable.verify_interpreter(app,profile)
                smoke="import tkinter,PIL,psutil,PySide6,shiboken6; assert PIL.__version__=='13.0.0'; assert PySide6.__version__==shiboken6.__version__=='6.11.3'; print(tkinter.Tcl().eval('info patchlevel'))"
                if profile=='cpu':smoke+="; import torch,numpy,fitz; import importlib.metadata as md; assert md.version('filelock')=='4.3.3'; assert torch.__version__=='2.13.0+cpu' and torch.version.cuda is None; assert numpy.__version__=='2.3.5'; assert fitz.VersionBind=='1.26.7'; assert torch.ones(4,device='cpu').sum().item()==4"
                portable.invoke(app,[portable.exe(app,profile),'-s','-B','-c',smoke])
                installed=migration.verify_installed(*args,state['sha256'])
                self.assertEqual(installed['status'],'INSTALLED_STATE_VERIFIED')
                self.assertFalse(installed['execution_authorized'])
                self.assertFalse(installed['runtime_execution_verified'])
                with self.assertRaisesRegex(ValueError,'installed migration receipt mismatch'):
                    migration.verify_installed(*args,'0'*64)
                changed=app/'workspace/review.json';original_bytes=changed.read_bytes()
                changed.write_bytes(b'changed after setup')
                with self.assertRaisesRegex(ValueError,'retained bytes changed'):
                    migration.verify_installed(*args,state['sha256'])
                changed.write_bytes(original_bytes)
                unexpected=app/'workspace/new-research.json';unexpected.write_bytes(b'new research')
                with self.assertRaisesRegex(ValueError,'Unexpected candidate files; preserve for manual review'):
                    migration.verify_installed(*args,state['sha256'])
                self.assertEqual(unexpected.read_bytes(),b'new research')
                unexpected.unlink()
                self.assertEqual(migration.verify_installed(*args,state['sha256']),installed)
                handoff=migration.verify_handoff(*args,state['sha256'])
                self.assertEqual(handoff['status'],'HANDOFF_STATE_VERIFIED')
                self.assertFalse(handoff['execution_authorized'])
                self.assertFalse(handoff['activation_performed'])
                self.assertTrue(handoff['locks_released'])
                self.assertEqual(handoff['original_root'],str(root))
                self.assertEqual(handoff['candidate_root'],str(app))
                self.assertEqual(handoff['candidate_inventory_sha256'],hashlib.sha256(snap.encode(snap.scan(app,snap.LOCKS))).hexdigest())
                with portable.exclusive(root):
                    with self.assertRaisesRegex(ValueError,'Portable launcher busy'):migration.verify_handoff(*args,state['sha256'])
                with portable.exclusive(app):
                    with self.assertRaisesRegex(ValueError,'Portable launcher busy'):migration.verify_handoff(*args,state['sha256'])
                original_review=root/'workspace/review.json';original_bytes=original_review.read_bytes()
                original_review.write_bytes(b'changed original after setup')
                with self.assertRaisesRegex(ValueError,'original changed since snapshot'):migration.verify_handoff(*args,state['sha256'])
                original_review.write_bytes(original_bytes)
                candidate_review=app/'workspace/review.json';candidate_bytes=candidate_review.read_bytes()
                candidate_review.write_bytes(b'changed candidate after setup')
                with self.assertRaisesRegex(ValueError,'retained bytes changed'):migration.verify_handoff(*args,state['sha256'])
                candidate_review.write_bytes(candidate_bytes)
                self.assertEqual(migration.verify_handoff(*args,state['sha256']),handoff)
                after=snap.scan(app)
                for name,entry in before['files'].items():
                    self.assertEqual(after['files'].get(name),entry,name)
                self.assertTrue(set(before['dirs'])<=set(after['dirs']))
                self.assertEqual(source.installed(app)[0],new)
                self.assertEqual(snap.preflight(app),logical)
                self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
                self.assertEqual(snap.verify(snapshot,approved)['inventory'],baseline)
                self.assertEqual(snap.scan(restored),baseline)
                # Cutover rehearsal: retire only the original launcher receipt.
                transition=(*args,state['sha256'],handoff['candidate_inventory_sha256'])
                old_receipt=root/'config/portable.json'
                retired_receipt=root/portable.retired_receipt_name(app)
                old_bytes=old_receipt.read_bytes()
                with self.assertRaisesRegex(ValueError,'candidate changed since approved handoff'):
                    migration.original_launch_receipt(*transition[:-1],'0'*64)
                self.assertEqual(old_receipt.read_bytes(),old_bytes)
                self.assertFalse(retired_receipt.exists())
                with portable.exclusive(root):
                    with self.assertRaisesRegex(ValueError,'Portable launcher busy'):
                        migration.original_launch_receipt(*transition)
                retired=migration.original_launch_receipt(*transition)
                self.assertEqual(retired['status'],'ORIGINAL_LAUNCH_RECEIPT_RETIRED')
                self.assertFalse(retired['execution_authorized'])
                self.assertFalse(retired['activation_performed'])
                self.assertFalse(old_receipt.exists())
                self.assertEqual(retired_receipt.read_bytes(),old_bytes)
                with self.assertRaisesRegex(ValueError,'Run Setup first'):portable.active(root)
                self.assertEqual(portable.active(app),state)
                portable.require_migration_handoff(app)
                # The independently prepared restart candidate must not inherit
                # the active candidate's cutover, even with identical receipts.
                self.assertNotEqual(portable.retired_receipt_name(retry/'app'),portable.retired_receipt_name(app))
                with self.assertRaisesRegex(ValueError,'must be retired'):portable.require_migration_handoff(retry/'app')
                # Invoke the actual launcher with a blocked candidate before
                # reinstatement below; never open a desktop in this fixture.
                retired_receipt.write_bytes(old_bytes+b' ')
                with self.assertRaisesRegex(ValueError,'Retired RC1 receipt mismatch'):portable.require_migration_handoff(app)
                retired_receipt.write_bytes(old_bytes)
                old_receipt.write_bytes(old_bytes)
                with self.assertRaisesRegex(ValueError,'must be retired'):portable.require_migration_handoff(app)
                old_receipt.unlink()
                with self.assertRaisesRegex(ValueError,'inventory mismatch'):
                    migration.original_launch_receipt(*transition)
                # Refuse to reinstate RC1 after any candidate drift.
                changed=app/'workspace/review.json';saved=changed.read_bytes()
                changed.write_bytes(b'new post-handoff decision')
                with self.assertRaisesRegex(ValueError,'retained bytes changed'):
                    migration.original_launch_receipt(*transition,reinstate=True)
                self.assertFalse(old_receipt.exists())
                self.assertEqual(retired_receipt.read_bytes(),old_bytes)
                changed.write_bytes(saved)
                restored_receipt=migration.original_launch_receipt(*transition,reinstate=True)
                self.assertEqual(restored_receipt['status'],'ORIGINAL_LAUNCH_RECEIPT_REINSTATED')
                before_blocked=snap.scan(app,snap.LOCKS)
                for action in ('start','repository','collaboration','learning','modules'):
                    self.assertTrue((app/'vrs_process.py').is_file())
                    # Match Start.bat/VRS.bat: ignore environment and user site,
                    # but retain the trusted script directory for sibling imports.
                    env=os.environ.copy()
                    env.pop('PYTHONHOME',None);env.pop('PYTHONPATH',None)
                    blocked=subprocess.run([str(app/'bootstrap/python.exe'),'-E','-s','-B',str(app/'vrs_portable.py'),action],cwd=app,env=env,capture_output=True,text=True,timeout=60)
                    self.assertNotEqual(blocked.returncode,0)
                    self.assertIn('VRS migration handoff refused:',blocked.stderr)
                self.assertEqual(snap.scan(app,snap.LOCKS),before_blocked)
                self.assertTrue(restored_receipt['original_managed_receipt_present'])
                self.assertEqual(old_receipt.read_bytes(),old_bytes)
                self.assertFalse(retired_receipt.exists())
                self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
                self.assertEqual(migration.verify_handoff(*args,state['sha256']),handoff)
                # Rehearse exact old-path restoration with a simulated offline
                # RC1 installation. Do not move the installed RC2 venv.
                rollback_args=(*args,state['sha256'],handoff['candidate_inventory_sha256'],root)
                with self.assertRaises(ValueError):migration.restore_original_path(*rollback_args)
                self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
                offline=home/'offline-rc1'
                root.rename(offline)
                try:
                    with self.assertRaisesRegex(ValueError,'original installed root mismatch'):
                        migration.restore_original_path(*rollback_args[:-1],home/'wrong-restore-root')
                    self.assertFalse((home/'wrong-restore-root').exists())
                    with self.assertRaisesRegex(ValueError,'candidate changed since approved handoff'):
                        migration.restore_original_path(*rollback_args[:-2],'0'*64,root)
                    self.assertFalse(root.exists())
                    changed=app/'workspace/review.json';saved=changed.read_bytes()
                    changed.write_bytes(b'new review after handoff')
                    with self.assertRaisesRegex(ValueError,'retained bytes changed'):
                        migration.restore_original_path(*rollback_args)
                    self.assertFalse(root.exists());changed.write_bytes(saved)
                    # A generated-file change is also rejected by the full
                    # handoff fingerprint, even though its path is allowed.
                    extra=app/'temp'/'changed-after-handoff'
                    extra.write_bytes(b'new bytes')
                    with self.assertRaisesRegex(ValueError,'candidate changed since approved handoff'):
                        migration.restore_original_path(*rollback_args)
                    self.assertFalse(root.exists());extra.unlink()
                    result=migration.restore_original_path(*rollback_args)
                    self.assertEqual(result['status'],'ORIGINAL_PATH_RESTORED')
                    self.assertTrue(result['candidate_preserved'])
                    self.assertFalse(result['execution_authorized'])
                    self.assertFalse(result['runtime_execution_verified'])
                    self.assertEqual(snap.scan(root),baseline)
                    self.assertEqual(snap.scan(offline,snap.LOCKS),baseline)
                    self.assertEqual(source.installed(root)[0],old)
                    self.assertEqual(snap.preflight(root),logical)
                    self.assertEqual(portable.active(root)['root'],str(root))
                    self.assertEqual(migration.verify_handoff(*args,state['sha256']),handoff)
                    with self.assertRaises(ValueError):migration.restore_original_path(*rollback_args)
                finally:
                    if not root.exists():offline.rename(root)
                # Re-enter cutover, then run a real managed read-only command
                # through the installed bootstrap and venv, not a mock.
                migration.original_launch_receipt(*transition)
                env=os.environ.copy();env.pop('PYTHONHOME',None);env.pop('PYTHONPATH',None)
                launched=subprocess.run([str(app/'bootstrap/python.exe'),'-E','-s','-B',str(app/'vrs_portable.py'),'modules','--','list'],cwd=app,env=env,capture_output=True,text=True,timeout=120,check=False)
                self.assertEqual(launched.returncode,0,
                    f'Migrated managed launcher failed: stdout={launched.stdout[-4000:]!r}; stderr={launched.stderr[-4000:]!r}')
                catalog=json.loads(launched.stdout)
                from vrs_modules import SPECS,descriptor
                self.assertEqual(catalog,[descriptor(n) for n in SPECS])
                # Retain actual managed launcher logs in the used snapshot.
                self.assertTrue(list((app/'logs').glob('application-*.jsonl')))
                # Simulated private-state changes, not scientific processing.
                changed=app/'workspace/review.json'
                changed.write_bytes(b'new post-activation research')
                added=app/'workspace/new-research.json'
                added.write_bytes(b'new independent evidence')
                with self.assertRaisesRegex(ValueError,'retained bytes changed'):
                    migration.original_launch_receipt(*transition,reinstate=True)
                self.assertFalse(old_receipt.exists())
                used=home/'used-candidate-snapshot'
                used_approved=snap.snapshot(app,used)['manifest_sha256']
                used_args=(*args,state['sha256'],None)
                def rollback(approval=used_approved):
                    return migration.original_launch_receipt(*used_args,reinstate=True,used_snapshot=used,used_approved=approval)
                with self.assertRaisesRegex(ValueError,'Snapshot manifest approval mismatch'):
                    rollback('0'*64)
                self.assertFalse(old_receipt.exists())
                changed.write_bytes(b'newer unsaved snapshot state')
                with self.assertRaisesRegex(ValueError,'Used candidate changed since approved snapshot'):
                    rollback()
                self.assertFalse(old_receipt.exists())
                changed.write_bytes(b'new post-activation research')
                with portable.exclusive(app):
                    with self.assertRaisesRegex(ValueError,'Portable launcher busy'):rollback()
                used_result=rollback()
                self.assertEqual(used_result['status'],'ORIGINAL_REINSTATED_USED_CANDIDATE_PRESERVED')
                self.assertFalse(used_result['research_merged'])
                self.assertFalse(used_result['execution_authorized'])
                self.assertEqual(used_result['used_candidate_snapshot_sha256'],used_approved)
                self.assertEqual(snap.scan(root,snap.LOCKS),baseline)
                self.assertEqual(snap.scan(app,snap.LOCKS),snap.verify(used,used_approved)['inventory'])
                self.assertEqual(changed.read_bytes(),b'new post-activation research')
                self.assertEqual(added.read_bytes(),b'new independent evidence')
                self.assertEqual((used/'payload/workspace/review.json').read_bytes(),changed.read_bytes())
                self.assertEqual((used/'payload/workspace/new-research.json').read_bytes(),added.read_bytes())
                with self.assertRaisesRegex(ValueError,'must be retired'):portable.require_migration_handoff(app)
            print(json.dumps(dict(status='PASS',counts=report['counts'],empty_sqlite_ledger_preserved=not historical,historical_rc1_review_ledger_preserved=historical,decision_revisions=2 if historical else 0,original_verified=True,separate_rollback_rehearsed=True,native_installation=native,installed_profile=profile if native else None,activation=False,managed_module_list_executed=native,unique_candidate_cutover=native)),flush=True)

if __name__=='__main__':unittest.main()
