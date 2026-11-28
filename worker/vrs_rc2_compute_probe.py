"""RC2-05 experimental exact classifier comparator, not a production backend."""
import math
import statistics
import time

import vrs_recognition as rec
import vrs_hardware as hw


def compare(batches, inventories, models, *, device='cpu', repeats=3):
    """Compare frozen legacy scoring with local prepared tensors on identical batches.

    No cross-run cache, modified feature function, new thresholds or scientific
    acceptance. The CUDA variant retains the mandatory CPU comparison.
    Inputs are already verified by the caller. Timings exclude source decoding.
    """
    import torch
    import glyphs as g
    import numpy as np
    if device not in ('cpu','cuda') or type(repeats) is not int or not 1<=repeats<=10:
        raise ValueError('Invalid probe configuration')
    if not 1<=len(batches)<=32 or any(not 1<=len(boxes)<=64 or im.width*im.height>4_000_000 for im,boxes in batches):
        raise ValueError('Invalid bounded probe batches')
    binding=hw.cuda_binding(dict(gpu=hw.cuda_probe(torch,0))) if device=='cuda' else None
    def sync():
        if device=='cuda':torch.cuda.synchronize(0)
    def prepared():
        rows=[];times={k:0. for k in ('model_setup','preparation','transfer','cpu_score','cuda_score','parity')}
        def timed(key,fn):
            start=time.perf_counter();result=fn();sync() if key in ('model_setup','transfer','cuda_score') else None
            times[key]+=time.perf_counter()-start;return result
        def score(features,prototypes):
            out=[{} for _ in range(len(features))]
            for name,proto in prototypes.items():
                for row,(i,d,m) in zip(out,g.classify(features,proto)):
                    row[name]=dict(label=inventories[name][0][i],distance=d,margin=m)
            return out
        with torch.inference_mode():
            cpu=timed('model_setup',lambda:{name:torch.tensor(proto,dtype=torch.float32,device='cpu') for name,proto in models.items()})
            gpu=timed('model_setup',lambda:{name:p.to('cuda:0') for name,p in cpu.items()}) if device=='cuda' else None
            for im,boxes in batches:
                features=timed('preparation',lambda:torch.from_numpy(np.stack([g.feature(im.crop(b)) for b in boxes])))
                baseline=timed('cpu_score',lambda:score(features,cpu))
                if gpu is None:rows.extend(baseline);continue
                target=timed('transfer',lambda:features.to('cuda:0'))
                predicted=timed('cuda_score',lambda:score(target,gpu))
                rows.extend(timed('parity',lambda:rec.compare_candidate(baseline,predicted,inventories)))
        return rows,times
    def legacy():
        fn=rec.candidate if device=='cuda' else rec.classify
        return [row for im,boxes in batches for row in fn(boxes,im,inventories,models)]
    def assert_same(reference,actual):
        if reference!=actual:raise ValueError('Prepared classifier output differs from frozen reference')
    expected=legacy();sync();assert_same(expected,prepared()[0]);sync()
    measurements=[]
    for i in range(repeats):
        if binding is not None and hw.cuda_binding(dict(gpu=hw.cuda_probe(torch,0)))!=binding:
            raise ValueError('CUDA device/build changed during probe')
        for mode in (('legacy','prepared') if i%2==0 else ('prepared','legacy')):
            sync();start=time.perf_counter()
            if mode=='legacy':output=legacy();phases=None
            else:output,phases=prepared()
            sync();elapsed=time.perf_counter()-start
            assert_same(expected,output)
            measurements.append(dict(mode=mode,seconds=elapsed,phases=phases))
    n=sum(len(boxes) for _,boxes in batches)
    assert len(expected)==n
    return dict(schema=1,scope='EXPERIMENTAL_CLASSIFIER_SCORING_ONLY',scientific_status='UNADJUDICATED',
                backend=device,cuda_binding=binding,torch=str(torch.__version__),torch_threads=torch.get_num_threads(),
                batches=len(batches),candidates=n,repeats=repeats,exact_output_parity=True,
                cpu_gpu_parity='VERIFIED' if device=='cuda' else 'NOT_RUN',
                median_seconds={mode:statistics.median(x['seconds'] for x in measurements if x['mode']==mode) for mode in ('legacy','prepared')},
                measurements=measurements)


def compare_cpu_page(manifest, proposals, open_crop, inventories, models):
    """Streaming full-page CPU parity, one crop and <=64 feature rows at a time.

    Both paths see exactly the same verified decoded RGB crop and batch order.
    Alternate which path runs first. Include one-time prepared model setup;
    exclude file I/O and comparison from both timing totals. No persistent cache.
    """
    import torch
    import glyphs as g
    import numpy as np
    if len(manifest['regions'])!=len(proposals):
        raise ValueError('Region denominator mismatch')
    count=batches=0;legacy_seconds=prepared_seconds=0.
    start=time.perf_counter()
    with torch.inference_mode():
        prototypes={n:torch.tensor(p,dtype=torch.float32,device='cpu') for n,p in models.items()}
    setup=time.perf_counter()-start
    def prepared(im,boxes):
        with torch.inference_mode():
            features=torch.from_numpy(np.stack([g.feature(im.crop(b)) for b in boxes]))
            rows=[{} for _ in boxes]
            for name,proto in prototypes.items():
                for row,(i,d,gap) in zip(rows,g.classify(features,proto)):
                    row[name]=dict(label=inventories[name][0][i],distance=d,margin=gap)
            return rows
    for region,proposal in zip(manifest['regions'],proposals):
        if region['id']!=proposal['id']:raise ValueError('Region order mismatch')
        if not proposal['boxes']:continue
        with open_crop(region) as im:
            for offset in range(0,len(proposal['boxes']),64):
                boxes=proposal['boxes'][offset:offset+64]
                results={}
                for mode in ('legacy','prepared') if batches%2==0 else ('prepared','legacy'):
                    start=time.perf_counter()
                    results[mode]=rec.classify(boxes,im,inventories,models) if mode=='legacy' else prepared(im,boxes)
                    elapsed=time.perf_counter()-start
                    if mode=='legacy':legacy_seconds+=elapsed
                    else:prepared_seconds+=elapsed
                if len(results['legacy'])!=len(boxes) or results['legacy']!=results['prepared']:
                    raise ValueError('Full page CPU parity failed')
                count+=len(boxes);batches+=1
    return dict(scope='FULL_PAGE_STREAMING_CPU_SCORING',scientific_status='UNADJUDICATED',backend='cpu',
                candidates=count,batches=batches,legacy_seconds=legacy_seconds,prepared_seconds=prepared_seconds+setup,
                prepared_setup_seconds=setup,exact_output_parity=True,torch_threads=torch.get_num_threads())
