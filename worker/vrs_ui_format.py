"""Presentation-only helpers; never modify evidence, infer scores or invoke compute."""
import json
import math
import os
import subprocess
from vrs_process import background_options
from pathlib import Path

def human(value):
    """Readable structured details; original JSON remains available separately."""
    lines=[]
    def walk(v,depth=0,key=None):
        pad='  '*depth; label=key.replace('_',' ') if key else None
        if isinstance(v,dict):
            if label:lines.append(pad+label.upper());depth+=1
            if not v:lines.append('  '*depth+'—')
            for k,x in v.items():walk(x,depth,str(k))
        elif isinstance(v,list):
            if label:lines.append(pad+label.upper());depth+=1
            if not v:lines.append('  '*depth+'—')
            for i,x in enumerate(v,1):walk(x,depth,str(i))
        else:lines.append(pad+((label+':  ') if label else '')+('—' if v is None else str(v)))
    walk(value)
    return '\n'.join(lines)

def parse_gpu(text):
    rows=[]
    for line in text.splitlines():
        parts=[p.strip() for p in line.split(',')]
        if len(parts)!=4:raise ValueError('Unexpected telemetry fields')
        index,util,used,total=map(float,parts)
        if not all(math.isfinite(x) for x in (index,util,used,total)) or not index.is_integer() or index<0 or not 0<=util<=100 or not 0<=used<=total or total<=0:raise ValueError('Invalid GPU telemetry')
        rows.append(dict(index=int(index),util=util,used_mib=used,total_mib=total))
    if not rows or len(rows)>32 or len({r['index'] for r in rows})!=len(rows):raise ValueError('Invalid GPU inventory')
    return rows

def gpu_telemetry():
    """Optional NVIDIA device-wide measurements, no ML import and no fallback guess."""
    if os.name=='nt':
        paths=[Path(r'C:\Windows\System32\nvidia-smi.exe'),Path(r'C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe')]
    else:paths=[Path('/usr/bin/nvidia-smi'),Path('/usr/local/bin/nvidia-smi')]
    exe=next((p for p in paths if p.is_file() and not p.is_symlink()),None)
    if exe is None:return None
    try:
        out=subprocess.run([str(exe),'--query-gpu=index,utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,encoding='utf-8',errors='strict',check=True,timeout=2,**background_options())
        return parse_gpu(out.stdout)
    except (OSError,ValueError,subprocess.SubprocessError):return None

def review_fraction(snapshot):
    if snapshot is None:return None
    counts=[snapshot[k] for k in ('pending','resolved','deferred')]
    if any(type(x) is not int or x<0 for x in counts):raise ValueError('Invalid review denominator')
    return counts[1],sum(counts)

def brand_icon(size=64):
    # Local deterministic V monogram; no downloaded font, asset or native dependency.
    from PIL import Image,ImageDraw
    if type(size) is not int or not 16<=size<=256:raise ValueError('Invalid icon size')
    im=Image.new('RGBA',(256,256),(0,0,0,0));d=ImageDraw.Draw(im)
    d.rounded_rectangle((4,4,252,252),radius=52,fill='#172231',outline='#3a4b60',width=5)
    d.polygon([(46,59),(85,59),(128,173),(171,59),(210,59),(146,210),(110,210)],fill='#5de2ca')
    d.line((190,175,212,175),fill='#86d6a4',width=7)
    return im.resize((size,size),Image.Resampling.LANCZOS)

def log_line(row):
    extra=' · '.join(f"{k}: {v}" for k,v in row.items() if k not in ('utc','level','module','event'))
    return f"{row['utc']}  |  {row['level']}  |  {row['module']}  |  {row['event']}"+('  ·  '+extra if extra else '')


def status_fields(rows,data,outbox):
    """Compact truthful metrics; no active backend inferred from configuration."""
    worker=data['worker']; active=[r for r in rows if r['locked']]
    stage=active[0] if len(active)==1 else None
    mode=worker.get('evidence_mode') if worker['state'] in ('RUNNING','STOP_REQUESTED') else None
    state=worker['state']+(' · '+mode if mode else '')
    progress=(stage['stage'] or 'DONE')+' '+str(stage['completed'])+'/'+str(stage['total'])+' · '+stage['backend'] if stage else ('MULTIPLE' if active else '—')
    ram=(data['ram_total']-data['ram_available'])/1024**3
    gpu=data.get('gpu_telemetry'); device=gpu[0] if gpu and len(gpu)==1 else None
    return dict(worker=state,phase=progress,cpu=f"{data['cpu_percent']:.0f}%",ram=f"{ram:.1f}/{data['ram_total']/1024**3:.1f} GiB",
                gpu=f"{device['util']:.0f}% · {device['used_mib']/1024:.1f}/{device['total_mib']/1024:.1f} GiB" if device else '—',
                review=str(sum(r['control']=='BLOCKED' and r['stage']=='exception_review' and r['reason']=='REVIEW_PENDING' for r in rows)),
                outbox=f"{outbox['PENDING']}/{outbox['SENDING']}/{outbox['SENT']}")

