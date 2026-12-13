// Manual plan-structure validator; no automated workflow, no experiment execution.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
function validateGraph(g){
  const issues=[],expected=[...Array.from({length:100},(_,i)=>"E"+String(i+1).padStart(3,"0")),...[["YLR-",28],["HISP-",8],["GRP-",12],["HISP×GRP-",4],["SDR-",12],["VIG-",10],["VMI-",8]].flatMap(([p,n])=>Array.from({length:n},(_,i)=>p+String(i+1).padStart(2,"0")))];
  const ids=g.phases.flatMap(p=>p.ids),inf=g.infrastructure.map(x=>x.id),nodes=[...ids,...inf],edges=new Map(nodes.map(id=>[id,[]]));
  if(ids.length!==182||new Set(ids).size!==182||expected.some(x=>!ids.includes(x))||g.scientific_top_level_count!==182)issues.push("scientific ID set");
  if(inf.length!==10||new Set(inf).size!==10||Array.from({length:10},(_,i)=>"VRI-"+String(i+1).padStart(2,"0")).some(x=>!inf.includes(x))||g.infrastructure_count!==10)issues.push("VRI ID set");
  if(g.phases.map(p=>p.id).join(",")!=="ORIGINAL,SDR,VIG,VMI"||g.phases.some((p,i)=>JSON.stringify(p.after)!==JSON.stringify(i?[g.phases[i-1].id]:[])))issues.push("phase order");
  if(g.phases.map(p=>p.ids.length).join(",")!=="152,12,10,8"||g.phases.some((p,i)=>p.ids.some(x=>i===0?/^(SDR|VIG|VMI)-/.test(x):!x.startsWith(p.id+"-"))))issues.push("phase membership");
  const phaseOf=new Map(g.phases.flatMap((p,i)=>p.ids.map(x=>[x,i])));
  for(const p of g.phases)for(const after of p.after){const pre=g.phases.find(x=>x.id===after);if(!pre){issues.push("unknown phase "+after);continue}for(const id of p.ids)edges.get(id).push(...pre.ids)}
  if(g.packages.length!==30||new Set(g.packages.map(x=>x.id)).size!==30||g.phases.slice(1).flatMap(p=>p.ids).some(id=>!g.packages.some(x=>x.id===id)))issues.push("package dependency coverage");
  for(const x of [...g.infrastructure,...g.packages]){if(!edges.has(x.id)){issues.push("unknown node "+x.id);continue}for(const d of x.depends_on){if(!edges.has(d)){issues.push("unknown dependency "+d);continue}if(inf.includes(x.id)&&!inf.includes(d))issues.push("infrastructure depends on science "+x.id);if(phaseOf.has(x.id)&&phaseOf.has(d)&&phaseOf.get(d)>phaseOf.get(x.id))issues.push("future phase dependency "+x.id);edges.get(x.id).push(d)}}
  const grey=new Set(),done=new Set();function visit(id){if(grey.has(id)){issues.push("cycle at "+id);return}if(done.has(id))return;grey.add(id);for(const d of edges.get(id)||[])visit(d);grey.delete(id);done.add(id)}for(const id of nodes)visit(id);
  if(!g.scope_frozen||Object.values(g.release).some(v=>v!==true)||Object.keys(g.release).length!==5)issues.push("release/scope flags");
  return issues;
}
function validateRegister(text,ids){
  const rows=text.trimEnd().split("\n"),issues=[];if(rows.shift()!=="experiment_id,title,execution_status,scientific_outcome,preregistration,evidence,blocker")issues.push("register header");
  const actual=rows.map(r=>r.split(",")[0]);if(actual.length!==ids.length||new Set(actual).size!==ids.length||ids.some(x=>!actual.includes(x)))issues.push("register IDs");
  for(const row of rows){const a=row.split(",");if(a.length!==7||a[2]!=="NOT_RUN"||a[3]||a[4]||a[5]||!a[6])issues.push("invalid initial row "+a[0])}return issues;
}
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
const g=JSON.parse(read('research/methodology/DEPENDENCIES.json'));
const issues=validateGraph(g);
issues.push(...validateRegister(read('research/vmi/EXPERIMENT_REGISTER.csv'),g.phases[3].ids));
const vri=read('research/vri/INFRASTRUCTURE_REGISTER.csv').trimEnd().split('\n');
if(vri.shift()!=='package_id,title,execution_status,acceptance_evidence,blocker'||vri.length!==10||vri.some((r,i)=>{const a=r.split(',');return a.length!==5||a[0]!==g.infrastructure[i].id||a[2]!=='NOT_RUN'||a[3]||!a[4]}))issues.push('VRI initial register');
const bad=JSON.parse(JSON.stringify(g));bad.packages[0].depends_on.push(bad.packages[0].id);if(!validateGraph(bad).some(x=>x.includes('cycle')))issues.push('cycle negative fixture not rejected');
if(issues.length){console.error(issues.join('\n'));process.exitCode=1}else console.log('Roadmap 2.0 structure valid: 182 science + 10 infrastructure; no evidence or completion claim.');
