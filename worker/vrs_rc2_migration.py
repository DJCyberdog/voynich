"""Prepare a private RC2 candidate from an approved RC1 snapshot; never activate it."""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path, PurePosixPath


GENERATED_TREES=('runtime','.venv','bootstrap','cache/downloads','cache/pyc','__pycache__','module_assets/__pycache__')


def need(ok,message):
    if not ok:raise ValueError(message)


def layout(inventory,old_sources,new_sources,profile):
    """Partition exact snapshot leaves. Excluded bytes remain in the verified snapshot."""
    need(profile in ('review','cpu','cuda'),'invalid profile')
    files=inventory['files'];dirs=inventory['dirs']
    old=set(old_sources);new=set(new_sources)
    need(old<=set(files),'snapshot missing managed source')
    generated={'config/portable.json','config/bootstrap-origin.json',f'config/install-{profile}.json'}
    def tree(n):
        n=n.casefold()
        return any(n==p.casefold() or n.startswith(p.casefold()+'/') for p in GENERATED_TREES)
    need(not any(tree(n) or n.casefold() in generated for n in old|new),'managed source in generated state')
    need(not any(n.casefold().startswith('config/install-') and n.casefold().endswith('.json') and n.casefold() not in generated for n in files),'multiple install plans require explicit migration')
    need(not any(n.casefold() in ('workspace/source-update/journal.json','workspace/source-update/rc2-receipt.json') for n in files),'pending or prior RC2 source transaction')
    reserved='config/rc2-handoff.json'
    def reserved_path(n):
        n=n.casefold()
        return n==reserved or n.startswith(reserved+'/') or n.startswith('config/portable.rc1-retired')
    need(not any(reserved_path(n) for n in set(files)|set(dirs)|old|new),'Reserved migration receipt path collision')
    excluded={n for n in files if n in old or n.casefold() in generated or tree(n)}
    kept={n:v for n,v in files.items() if n not in excluded}
    kept_dirs=[n for n in dirs if not tree(n)]
    state={n.casefold() for n in kept}|{n.casefold() for n in kept_dirs}
    leaves={n.casefold() for n in kept}
    for n in new:
        need(n.casefold() not in state,'candidate source collides with retained state')
        need(not any(str(p).casefold() in leaves for p in PurePosixPath(n).parents if str(p)!='.'),'candidate parent collides with retained file')
    subset=dict(dirs=sorted(kept_dirs),files=kept,bytes=sum(v['bytes'] for v in kept.values()))
    return subset,dict(retained_files=len(kept),retained_bytes=subset['bytes'],replaced_source_files=len(old),omitted_generated_files=len(excluded-old),omitted_generated_bytes=sum(files[n]['bytes'] for n in excluded-old))


def migration_plan(snapshot,approved,bundle,bundle_sha,target_sha):
    import vrs_rc_snapshot as snap
    import vrs_source_update as source
    from vrs_portable import local,load,digest
    snapshot=snap.existing_directory(snapshot)
    manifest=snap.verify(snapshot,approved);payload=local(snapshot,'payload')
    old,_=source.installed(payload)
    need(source.blob(old[source.MANIFEST])==source.RC1_BASE_BLOB,'wrong immutable RC1 base')
    new,_=source.read_bundle(bundle,bundle_sha)
    need(hashlib.sha256(new[source.MANIFEST]).hexdigest()==target_sha,'wrong target manifest')
    need(source.blob(new[source.MANIFEST])!=source.RC1_BASE_BLOB,'target still RC1')
    state=load(local(payload,'config/portable.json'))
    need(set(state)=={'schema','profile','root','plan','sha256'} and state['schema']==1 and state['profile'] in ('review','cpu','cuda'),'invalid installed receipt')
    profile=state['profile'];rel=f'config/install-{profile}.json'
    need(state['plan']==rel and digest(local(payload,rel))==state['sha256'],'old plan receipt mismatch')
    subset,counts=layout(manifest['inventory'],old,new,profile)
    need(isinstance(state['root'],str) and Path(state['root']).is_absolute(),'original installed root must be absolute')
    report=dict(schema=1,status='CANDIDATE_PREPARED',original_root=state['root'],original_receipt_sha256=digest(local(payload,'config/portable.json')),profile=profile,snapshot_sha256=approved,target_manifest_sha256=target_sha,bundle_sha256=bundle_sha,ledger_logical_sha256=manifest['ledger_logical_sha256'],counts=counts,execution_authorized=False,setup_required=True,activation_performed=False)
    return snapshot,manifest,new,subset,report


def expected_inventory(new,subset,report):
    import vrs_rc_snapshot as snap
    expected_files=dict(subset['files'])
    expected_dirs=set(subset['dirs'])
    for name,data in {**new,'config/rc2-handoff.json':snap.encode(report)}.items():
        expected_files[name]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        expected_dirs.update(str(p) for p in PurePosixPath(name).parents if str(p)!='.')
    return dict(files=expected_files,dirs=sorted(expected_dirs),bytes=sum(v['bytes'] for v in expected_files.values()))


def verify_app(app,manifest,new,subset,report):
    """Verify every file and directory of the stopped, pre-setup candidate."""
    import vrs_rc_snapshot as snap
    import vrs_source_update as source
    app=snap.existing_directory(app)
    expected=expected_inventory(new,subset,report)
    need(snap.scan(app)==expected,'prepared candidate inventory mismatch')
    need(source.installed(app)[0]==new,'target source verification failed')
    need(snap.preflight(app)==manifest['ledger_logical_sha256'],'candidate ledger mismatch')


def candidate_app(snapshot,out,report):
    import vrs_rc_snapshot as snap
    from vrs_portable import local
    out=snap.existing_directory(out)
    need(not out.is_relative_to(snapshot) and not snapshot.is_relative_to(out),'Candidate must be separate from snapshot')
    need({p.name for p in out.iterdir()}=={'app','candidate.json'},'Unexpected or incomplete candidate members')
    receipt=local(out,'candidate.json')
    expected=snap.encode(report)
    need(receipt.is_file() and receipt.stat().st_nlink==1 and receipt.stat().st_size==len(expected) and receipt.read_bytes()==expected,'candidate receipt mismatch')
    return snap.existing_directory(local(out,'app'))


def verify_prepared(snapshot,approved,bundle,bundle_sha,target_sha,out):
    """Read-only pre-setup gate; no runtime installation or activation authority."""
    import vrs_rc_snapshot as snap
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    verify_app(candidate_app(snapshot,out,report),manifest,new,subset,report)
    need(snap.verify(snapshot,approved)==manifest,'snapshot changed')
    return dict(report,status='CANDIDATE_VERIFIED')


def verify_generated_additions(actual,expected,profile,installed=False):
    """Reject unclassified additions without modifying candidate data."""
    generated={'config/bootstrap-origin.json',f'config/install-{profile}.json','workspace/auto-setup.lock'}
    if installed:
        generated.add('config/portable.json')
    trees=GENERATED_TREES+('temp','cache/pip','cache/hf','cache/torch','cache/xdg','cache/cuda','cache/matplotlib','cache/triton','cache/inductor','cache/numba','cache/uv')
    def allowed(n):
        return n in generated or any(n==p or n.startswith(p+'/') for p in trees)
    need(all(allowed(n) for n in actual['files'].keys()-expected['files'].keys()),'Unexpected candidate files; preserve for manual review')
    # Directory names are inventory entries too, including empty directories.
    # Permit only generated trees and structural ancestors of generated paths.
    def allowed_dir(n):
        return any(n==p or n.startswith(p+'/') for p in trees) or any(p.startswith(n+'/') for p in (*trees,*generated))
    need(all(allowed_dir(n) for n in set(actual['dirs'])-set(expected['dirs'])),'Unexpected candidate directories; preserve for manual review')


def installed_locked(app,manifest,new,subset,report,plan_sha):
    """Validate installed state with the caller holding the stopped-app locks."""
    import vrs_rc_snapshot as snap
    import vrs_source_update as source
    from vrs_portable import active,plan,local,load,HEX
    need(isinstance(plan_sha,str) and HEX.fullmatch(plan_sha),'Exact installed plan digest required')
    expected=expected_inventory(new,subset,report)
    profile=report['profile'];rel=f'config/install-{profile}.json'
    state=active(app)
    need(state==dict(schema=1,profile=profile,root=str(app),plan=rel,sha256=plan_sha),'installed migration receipt mismatch')
    plan(app,profile,rel,plan_sha)
    origin=load(local(app,'config/bootstrap-origin.json'))
    need(origin.get('schema')==1 and origin.get('profile')==profile and origin.get('plan')==rel and origin.get('plan_sha256')==plan_sha,'bootstrap origin mismatch')
    actual=snap.scan(app,snap.LOCKS)
    need(all(actual['files'].get(n)==v for n,v in expected['files'].items()),'installed candidate retained bytes changed')
    need(set(expected['dirs'])<=set(actual['dirs']),'installed candidate retained directory missing')
    verify_generated_additions(actual,expected,profile,installed=True)
    need(source.installed(app)[0]==new,'target source verification failed')
    need(snap.preflight(app)==manifest['ledger_logical_sha256'],'candidate ledger mismatch')
    return actual


def verify_installed(snapshot,approved,bundle,bundle_sha,target_sha,out,plan_sha):
    """Verify retained bytes and installed receipt/plan, not authorize runtime execution."""
    import vrs_rc_snapshot as snap
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    app=candidate_app(snapshot,out,report)
    with snap.stopped(app):
        installed_locked(app,manifest,new,subset,report,plan_sha)
        need(snap.verify(snapshot,approved)==manifest,'snapshot changed')
    return dict(report,status='INSTALLED_STATE_VERIFIED',setup_required=False,installed_plan_sha256=plan_sha,runtime_execution_verified=False)


def verify_handoff(snapshot,approved,bundle,bundle_sha,target_sha,out,plan_sha):
    """Joint stopped-state handoff evidence; never authorize execution or switch roots."""
    import vrs_rc_snapshot as snap
    from vrs_portable import local,load
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    out=snap.existing_directory(out)
    app=candidate_app(snapshot,out,report)
    root=snap.existing_directory(Path(load(local(snapshot/'payload','config/portable.json'))['root']))
    for other in (snapshot,out):
        need(not root.is_relative_to(other) and not other.is_relative_to(root),'Original and handoff paths must be separate')
    with snap.stopped(root),snap.stopped(app):
        need(snap.scan(root,snap.LOCKS)==manifest['inventory'],'original changed since snapshot')
        need(snap.preflight(root)==manifest['ledger_logical_sha256'],'original ledger mismatch')
        actual=installed_locked(app,manifest,new,subset,report,plan_sha)
        # Recheck both before returning one evidence record. This fingerprints
        # generated bytes, but does not attest that those bytes are trustworthy.
        need(snap.scan(root,snap.LOCKS)==manifest['inventory'],'original changed during handoff verification')
        need(snap.scan(app,snap.LOCKS)==actual,'candidate changed during handoff verification')
        need(snap.verify(snapshot,approved)==manifest,'snapshot changed')
        inventory_sha=hashlib.sha256(snap.encode(actual)).hexdigest()
    return dict(report,status='HANDOFF_STATE_VERIFIED',setup_required=False,installed_plan_sha256=plan_sha,
                original_root=str(root),candidate_root=str(app),candidate_inventory_sha256=inventory_sha,
                runtime_execution_verified=False,locks_released=True)


def verify_original(snapshot,approved,bundle,bundle_sha,target_sha,root):
    """Check that the stopped original still matches the approved rollback snapshot."""
    import vrs_rc_snapshot as snap
    from vrs_portable import local,load
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    root=snap.existing_directory(root)
    need(not root.is_relative_to(snapshot) and not snapshot.is_relative_to(root),'Original must be separate from snapshot')
    # A relocated snapshot or copy is not the installed root identified by RC1.
    receipt=load(local(snapshot/'payload','config/portable.json'))
    need(receipt['root']==str(root),'original installed root mismatch')
    with snap.stopped(root):
        need(snap.scan(root,snap.LOCKS)==manifest['inventory'],'original changed since snapshot')
        need(snap.preflight(root)==manifest['ledger_logical_sha256'],'original ledger mismatch')
        need(snap.verify(snapshot,approved)==manifest,'snapshot changed')
    return dict(report,status='ORIGINAL_VERIFIED',setup_required=True)


def prepare(snapshot,approved,bundle,bundle_sha,target_sha,out):
    import vrs_rc_snapshot as snap
    from vrs_portable import local
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    out=snap.destination(out,snapshot)
    payload=local(snapshot,'payload')
    # Never create a candidate inside the live RC1 tree (including caches).
    # The snapshot receipt identifies the original even when it is offline.
    from vrs_portable import load
    original=Path(load(local(payload,'config/portable.json'))['root'])
    need(original.is_absolute(),'original installed root must be absolute')
    original=original.resolve()
    need(not out.is_relative_to(original) and not original.is_relative_to(out),'Candidate destination must be separate from original')
    need(shutil.disk_usage(out.parent).free>=subset['bytes']+sum(map(len,new.values()))+1024**2,'insufficient candidate storage')
    snap.private_directory(out)
    try:
        partial=out/'.partial';snap.copy_tree(payload,partial,subset)
        for name,data in sorted(new.items()):
            p=local(partial,name);p.parent.mkdir(parents=True,exist_ok=True);snap.write_new(p,data)
        marker=local(partial,'config/rc2-handoff.json');marker.parent.mkdir(parents=True,exist_ok=True);snap.write_new(marker,snap.encode(report))
        verify_app(partial,manifest,new,subset,report)
        need(snap.verify(snapshot,approved)==manifest,'snapshot changed')
        partial.rename(out/'app');snap.write_new(out/'candidate.json',snap.encode(report))
    except BaseException:
        shutil.rmtree(out);raise
    return report


def restart_candidate(snapshot,approved,bundle,bundle_sha,target_sha,interrupted,destination):
    """Create a fresh candidate after interrupted setup, preserving the old one.

    No deletion, rename, repair or execution of the interrupted runtime. Refuse
    completed installations and any changed retained data. The original RC1
    must still match the approved snapshot. Caller must close unmanaged writers.
    """
    import vrs_rc_snapshot as snap
    import vrs_source_update as source
    from vrs_portable import local,load
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    interrupted=snap.existing_directory(interrupted)
    app=candidate_app(snapshot,interrupted,report)
    original=snap.existing_directory(Path(load(local(snapshot/'payload','config/portable.json'))['root']))
    need(not interrupted.is_relative_to(original) and not original.is_relative_to(interrupted),'Interrupted candidate must be separate from original')
    destination=snap.destination(destination,snapshot)
    for existing in (interrupted,original):
        need(not destination.is_relative_to(existing) and not existing.is_relative_to(destination),'Restart destination must be separate')
    expected=expected_inventory(new,subset,report)
    with snap.stopped(original),snap.stopped(app):
        need(snap.scan(original,snap.LOCKS)==manifest['inventory'],'original changed since snapshot')
        need(snap.preflight(original)==manifest['ledger_logical_sha256'],'original ledger mismatch')
        need(not local(app,'config/portable.json').exists(),'Completed installation requires separate rollback policy')
        actual=snap.scan(app,snap.LOCKS)
        need(all(actual['files'].get(n)==v for n,v in expected['files'].items()),'interrupted candidate retained bytes changed')
        need(set(expected['dirs'])<=set(actual['dirs']),'interrupted candidate retained directory missing')
        need(source.installed(app)[0]==new,'target source verification failed')
        need(snap.preflight(app)==manifest['ledger_logical_sha256'],'candidate ledger mismatch')
        # Never silently discard new files outside known setup-generated paths.
        # They may contain post-migration research or private operator changes.
        verify_generated_additions(actual,expected,report['profile'])
        # The new destination is independent; prepare performs its own verified
        # copy and removes only its own incomplete output on handled failure.
        result=prepare(snapshot,approved,bundle,bundle_sha,target_sha,destination)
        need(snap.scan(app,snap.LOCKS)==actual,'Interrupted candidate changed during restart')
        need(snap.scan(original,snap.LOCKS)==manifest['inventory'],'Original changed during restart')
    return dict(result,status='CANDIDATE_RESTARTED',interrupted_preserved=True)


def restore_original_path(snapshot,approved,bundle,bundle_sha,target_sha,out,plan_sha,inventory_sha,destination):
    """Restore RC1 at its exact old Windows path, without replacing an existing root.

    Only for a stopped, unchanged installed candidate and an explicitly approved
    handoff inventory. Never delete or relocate an installed environment.
    The operator must close unmanaged processes and keep the destination parent
    quiescent. No launch, post-activation research merge or security approval.
    """
    import vrs_rc_snapshot as snap
    import vrs_source_update as source
    from vrs_portable import local,load,HEX,active
    need(os.name=='nt','Original-path restoration requires native Windows')
    need(isinstance(inventory_sha,str) and HEX.fullmatch(inventory_sha),'Exact candidate inventory digest required')
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    out=snap.existing_directory(out)
    app=candidate_app(snapshot,out,report)
    payload=local(snapshot,'payload')
    old_state=load(local(payload,'config/portable.json'))
    root=snap.destination(destination,snapshot)
    need(str(root)==old_state['root'],'original installed root mismatch')
    need(not root.is_relative_to(out) and not out.is_relative_to(root),'Restore destination must be separate from candidate')
    old,_=source.installed(payload)
    with snap.stopped(app):
        actual=installed_locked(app,manifest,new,subset,report,plan_sha)
        need(hashlib.sha256(snap.encode(actual)).hexdigest()==inventory_sha,'candidate changed since approved handoff')
        # A same-volume staging tree is never an accepted app. Windows rename
        # refuses an existing target; do not use replace or remove the target.
        with tempfile.TemporaryDirectory(dir=root.parent,prefix='.vrs-rc1-restore-') as tmp:
            stage=Path(tmp)/'app'
            snap.copy_tree(payload,stage,manifest['inventory'])
            need(source.installed(stage)[0]==old,'restored source mismatch')
            need(snap.preflight(stage)==manifest['ledger_logical_sha256'],'restored ledger mismatch')
            need(snap.verify(snapshot,approved)==manifest,'snapshot changed')
            need(snap.scan(app,snap.LOCKS)==actual,'candidate changed during restore')
            need(not root.exists(),'Original restore destination already exists')
            stage.rename(root)
        # If any final check fails, leave the published root for inspection.
        # Never delete a restored installation on error.
        need(snap.scan(root)==manifest['inventory'],'restored original inventory mismatch')
        need(snap.preflight(root)==manifest['ledger_logical_sha256'],'restored original ledger mismatch')
        need(active(root)==old_state,'restored original receipt mismatch')
        need(snap.scan(app,snap.LOCKS)==actual,'candidate changed during restore')
    return dict(report,status='ORIGINAL_PATH_RESTORED',original_root=str(root),
                candidate_preserved=True,candidate_inventory_sha256=inventory_sha,
                runtime_execution_verified=False,setup_required=False)


def original_launch_receipt(snapshot,approved,bundle,bundle_sha,target_sha,out,plan_sha,inventory_sha,*,reinstate=False,used_snapshot=None,used_approved=None):
    """Retire/reinstate the old managed launcher receipt, not the old runtime.

    Both roots must be quiescent, including unmanaged processes. Only the exact
    original receipt is renamed. This does not block explicit setup or direct
    entry points, nor does it authorize candidate execution or merge research.
    """
    import vrs_rc_snapshot as snap
    from vrs_portable import local,load,HEX,active
    need(os.name=='nt','Launch receipt transition requires native Windows')
    used=used_snapshot is not None
    need(used==bool(used_approved),'Both used-candidate snapshot and digest required')
    need(not used or reinstate,'Used-candidate rollback requires reinstatement')
    if used:
        need(inventory_sha is None and isinstance(used_approved,str) and HEX.fullmatch(used_approved),'Exact used-candidate snapshot digest required')
    else:
        need(isinstance(inventory_sha,str) and HEX.fullmatch(inventory_sha),'Exact candidate inventory digest required')
    snapshot,manifest,new,subset,report=migration_plan(snapshot,approved,bundle,bundle_sha,target_sha)
    out=snap.existing_directory(out)
    app=candidate_app(snapshot,out,report)
    old_state=load(local(snapshot/'payload','config/portable.json'))
    root=snap.existing_directory(Path(old_state['root']))
    need(str(root)==old_state['root'],'original installed root mismatch')
    for other in (snapshot,out):
        need(not root.is_relative_to(other) and not other.is_relative_to(root),'Original and candidate paths must be separate')
    if used:
        used_snapshot=snap.existing_directory(used_snapshot)
        for other in (root,snapshot,out):
            need(not used_snapshot.is_relative_to(other) and not other.is_relative_to(used_snapshot),'Used-candidate snapshot must be separate')
    from vrs_portable import retired_receipt_name
    live='config/portable.json';retired=retired_receipt_name(app)
    baseline=manifest['inventory']
    need(retired.casefold() not in {n.casefold() for n in (*baseline['files'],*baseline['dirs'])},'Reserved retired receipt path collision')
    retired_inventory=dict(baseline,files=dict(baseline['files']))
    retired_inventory['files'][retired]=retired_inventory['files'].pop(live)
    before,after=(retired_inventory,baseline) if reinstate else (baseline,retired_inventory)
    src,dst=(retired,live) if reinstate else (live,retired)
    with snap.stopped(root),snap.stopped(app):
        need(snap.scan(root,snap.LOCKS)==before,'Original launch receipt state or inventory mismatch')
        need(snap.preflight(root)==manifest['ledger_logical_sha256'],'original ledger mismatch')
        if used:
            # Unlike pristine rollback, permit changed private data only when
            # the entire current candidate is independently backed up and approved.
            import vrs_source_update as source
            from vrs_portable import plan,require_migration_handoff
            require_migration_handoff(app)
            profile=report['profile'];rel=f'config/install-{profile}.json'
            need(active(app)==dict(schema=1,profile=profile,root=str(app),plan=rel,sha256=plan_sha),'installed migration receipt mismatch')
            plan(app,profile,rel,plan_sha)
            need(local(app,'config/rc2-handoff.json').read_bytes()==snap.encode(report),'candidate handoff marker mismatch')
            need(source.installed(app)[0]==new,'target source verification failed')
            preserved=snap.verify(used_snapshot,used_approved)
            actual=snap.scan(app,snap.LOCKS)
            need(actual==preserved['inventory'],'Used candidate changed since approved snapshot')
            need(snap.preflight(app)==preserved['ledger_logical_sha256'],'Used candidate ledger mismatch')
            inventory_sha=hashlib.sha256(snap.encode(actual)).hexdigest()
        else:
            actual=installed_locked(app,manifest,new,subset,report,plan_sha)
            need(hashlib.sha256(snap.encode(actual)).hexdigest()==inventory_sha,'candidate changed since approved handoff')
        if not reinstate:need(active(root)==old_state,'original installed receipt mismatch')
        need(snap.verify(snapshot,approved)==manifest,'snapshot changed')
        need(snap.scan(root,snap.LOCKS)==before,'original changed during receipt transition')
        need(snap.scan(app,snap.LOCKS)==actual,'candidate changed during receipt transition')
        if used:need(snap.verify(used_snapshot,used_approved)==preserved,'Used candidate snapshot changed')
        source_path=local(root,src);destination_path=local(root,dst)
        need(source_path.is_file() and not destination_path.exists(),'Launch receipt transition collision')
        # A Windows rename within config is non-replacing. The existing receipt
        # itself is the durable state; no intermediate journal or copied receipt.
        source_path.rename(destination_path)
        need(snap.scan(root,snap.LOCKS)==after,'Original receipt transition inventory mismatch')
        need(snap.preflight(root)==manifest['ledger_logical_sha256'],'original ledger mismatch')
        need(snap.scan(app,snap.LOCKS)==actual,'candidate changed during receipt transition')
        if reinstate:need(active(root)==old_state,'reinstated original receipt mismatch')
        else:need(not local(root,live).exists(),'Original launch receipt still present')
    if used:
        return dict(report,status='ORIGINAL_REINSTATED_USED_CANDIDATE_PRESERVED',original_root=str(root),candidate_root=str(app),candidate_inventory_sha256=inventory_sha,used_candidate_snapshot_sha256=used_approved,used_candidate_ledger_logical_sha256=preserved['ledger_logical_sha256'],candidate_preserved=True,research_merged=False,original_managed_receipt_present=True,runtime_execution_verified=False,setup_required=False,locks_released=True)
    return dict(report,status='ORIGINAL_LAUNCH_RECEIPT_REINSTATED' if reinstate else 'ORIGINAL_LAUNCH_RECEIPT_RETIRED',
                original_root=str(root),candidate_root=str(app),candidate_inventory_sha256=inventory_sha,
                original_managed_receipt_present=reinstate,runtime_execution_verified=False,
                setup_required=False,locks_released=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('snapshot',type=Path);p.add_argument('bundle',type=Path);p.add_argument('destination',type=Path);p.add_argument('--snapshot-sha256',required=True);p.add_argument('--bundle-sha256',required=True);p.add_argument('--target-sha256',required=True);p.add_argument('--private-local',required=True,action='store_true');modes=p.add_mutually_exclusive_group();modes.add_argument('--verify-prepared',action='store_true');modes.add_argument('--verify-original',action='store_true');modes.add_argument('--verify-installed',action='store_true');modes.add_argument('--verify-handoff',action='store_true');modes.add_argument('--restart-candidate',type=Path,metavar='INTERRUPTED');modes.add_argument('--restore-original-from',type=Path,metavar='CANDIDATE');modes.add_argument('--retire-original',action='store_true');modes.add_argument('--reinstate-original',action='store_true');modes.add_argument('--rollback-used-candidate',action='store_true');p.add_argument('--used-candidate-snapshot',type=Path);p.add_argument('--used-candidate-snapshot-sha256');p.add_argument('--candidate-inventory-sha256');p.add_argument('--installed-plan-sha256');a=p.parse_args()
    action=verify_original if a.verify_original else verify_prepared if a.verify_prepared else prepare
    if bool(a.verify_installed or a.verify_handoff or a.restore_original_from or a.retire_original or a.reinstate_original or a.rollback_used_candidate) != bool(a.installed_plan_sha256):p.error('--installed-plan-sha256 is required only for installed verification, handoff or original-path restoration')
    if bool(a.restore_original_from or a.retire_original or a.reinstate_original)!=bool(a.candidate_inventory_sha256):p.error('--candidate-inventory-sha256 is required only with restore or receipt transition')
    if a.rollback_used_candidate!=bool(a.used_candidate_snapshot) or a.rollback_used_candidate!=bool(a.used_candidate_snapshot_sha256):p.error('Both used-candidate snapshot arguments required only with --rollback-used-candidate')
    args=(a.snapshot,a.snapshot_sha256,a.bundle,a.bundle_sha256,a.target_sha256,a.destination)
    result=original_launch_receipt(*args,a.installed_plan_sha256,None,reinstate=True,used_snapshot=a.used_candidate_snapshot,used_approved=a.used_candidate_snapshot_sha256) if a.rollback_used_candidate else original_launch_receipt(*args,a.installed_plan_sha256,a.candidate_inventory_sha256,reinstate=a.reinstate_original) if (a.retire_original or a.reinstate_original) else restore_original_path(*args[:-1],a.restore_original_from,a.installed_plan_sha256,a.candidate_inventory_sha256,args[-1]) if a.restore_original_from else restart_candidate(*args[:-1],a.restart_candidate,args[-1]) if a.restart_candidate else verify_handoff(*args,a.installed_plan_sha256) if a.verify_handoff else verify_installed(*args,a.installed_plan_sha256) if a.verify_installed else action(*args)
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':main()
