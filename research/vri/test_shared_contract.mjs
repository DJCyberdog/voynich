// Run manually: node research/vri/test_shared_contract.mjs
import {canonicalJSON,isSha256,validateManifest,validateSplit,cacheInputs,sha256,cacheKey,verifyCachedArtifact} from './shared_contract.mjs';
function testPure(){
  const hash="a".repeat(64),cases=[];
  const check=(name,ok)=>{if(!ok)throw Error(name);cases.push(name)};
  check("canonical key ordering",canonicalJSON({b:2,a:1})===canonicalJSON({a:1,b:2}));
  let rejected=false;try{canonicalJSON({bad:NaN})}catch{rejected=true}check("nonfinite rejected",rejected);
  check("missing corpus fields",validateManifest("corpus",{id:"x"}).length>0);
  check("missing model fields",validateManifest("model",{id:"x"}).length>0);
  const rows=[{locus_id:"1r",group_id:"leaf1",related_group_ids:[],partition:"TRAIN"},{locus_id:"2r",group_id:"leaf2",related_group_ids:["parallel2"],partition:"FINAL"}];
  const exposure=[{group_id:"leaf2",status:"UNEXPOSED_VERIFIED",evidence_ref:"fixture"},{group_id:"parallel2",status:"UNEXPOSED_VERIFIED",evidence_ref:"fixture"}];
  check("valid synthetic split",validateSplit(rows,exposure,{requireFinal:true}).length===0);
  check("prior exposed FINAL rejected",validateSplit(rows,[{...exposure[0],status:"EXPOSED"},exposure[1]]).some(x=>x.includes("FINAL exposure")));
  check("related group crossover",validateSplit([...rows,{locus_id:"3r",group_id:"leaf3",related_group_ids:["parallel2"],partition:"TEST"}],exposure).some(x=>x.includes("cross-partition")));
  check("duplicate locus rejected",validateSplit([...rows,rows[0]],exposure).some(x=>x.includes("duplicate locus")));
  check("missing FINAL rejected",validateSplit([rows[0]],exposure,{requireFinal:true}).includes("FINAL absent"));
  const keys=["protocol_sha256","corpus_sha256","derived_sha256","normalization_sha256","split_sha256","exposure_sha256","model_sha256","code_sha256","config_sha256","environment_sha256","metric_sha256","cohort_sha256"];
  const m=Object.fromEntries(keys.map(k=>[k,hash]));m.seed=42;
  check("different split changes cache material",cacheInputs(m)!==cacheInputs({...m,split_sha256:"b".repeat(64)}));
  let fail=false;try{cacheInputs({...m,exposure_sha256:"bad"})}catch{fail=true}check("missing/invalid cache provenance",fail);
  return cases;
}
const cases=testPure();
const h='a'.repeat(64), keys=['protocol_sha256','corpus_sha256','derived_sha256','normalization_sha256','split_sha256','exposure_sha256','model_sha256','code_sha256','config_sha256','environment_sha256','metric_sha256','cohort_sha256'];
const m=Object.fromEntries(keys.map(k=>[k,h]));m.seed=42;
const bytes=Buffer.from('synthetic fixture');const record={key:cacheKey(m),artifact_sha256:sha256(bytes)};
if(!verifyCachedArtifact(m,record,bytes)||verifyCachedArtifact(m,record,Buffer.from('changed'))||verifyCachedArtifact({...m,seed:43},record,bytes))throw Error('cache verification failure');
console.log(cases.length+3+' synthetic assertions passed; no actual corpus qualification.');
