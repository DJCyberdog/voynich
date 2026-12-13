// Manual research helpers; structural validation does not certify scientific truth or provenance.
import { createHash } from 'node:crypto';
export function canonicalJSON(value) {
  function normalize(v) {
    if(v===null||typeof v==="string"||typeof v==="boolean")return v;
    if(typeof v==="number"&&Number.isFinite(v))return v;
    if(Array.isArray(v))return v.map(normalize);
    if(v&&typeof v==="object"&&Object.getPrototypeOf(v)===Object.prototype)return Object.fromEntries(Object.keys(v).sort().map(k=>[k,normalize(v[k])]));
    throw Error("non-JSON or non-finite value");
  }
  return JSON.stringify(normalize(value));
}

export function isSha256(v){return typeof v==="string"&&/^[a-f0-9]{64}$/.test(v);}

export function validateManifest(kind,m) {
  const issues=[];
  const fields=kind==="corpus"?["id","source_id","origin","edition","date_scope","retrieved_at","rights","language","genre","witness","parser_version","normalization_version","group_manifest_ref","uncertainty_ref","exclusions_ref","qualification_ref"]:kind==="model"?["id","family","source_ref","rights","implementation_version","interface_version","fit_data_ref","complexity_ref","controls_ref","replay_ref","cohort_ref","unit"]:null;
  if(!fields)return ["unknown manifest kind"];
  for(const key of fields)if(typeof m[key]!=="string"||!m[key].trim())issues.push("missing "+key);
  const hashes=kind==="corpus"?["source_sha256","derived_sha256","parser_sha256","normalization_sha256","split_sha256"]:["code_sha256","config_sha256","fit_data_sha256","split_sha256","environment_sha256"];
  for(const key of hashes)if(!isSha256(m[key]))issues.push("invalid "+key);
  if(kind==="model"&&!Number.isSafeInteger(m.seed))issues.push("invalid seed");
  return issues;
}

export function validateSplit(rows,exposure,options={}){
  const issues=[],assign=new Map(),loci=new Set(),prior=new Map();
  if(!Array.isArray(rows)||!rows.length)return ["empty split"];
  if(!Array.isArray(exposure))return ["missing exposure register"];
  for(const e of exposure){
    if(typeof e.group_id!=="string"||!e.group_id||!["EXPOSED","UNEXPOSED_VERIFIED","UNKNOWN"].includes(e.status)||typeof e.evidence_ref!=="string"||!e.evidence_ref.trim()||prior.has(e.group_id)){issues.push("invalid exposure entry");continue}
    prior.set(e.group_id,e.status);
  }
  for(const r of rows){
    if(typeof r.locus_id!=="string"||!r.locus_id||typeof r.group_id!=="string"||!r.group_id||!["TRAIN","DEV","TEST","FINAL"].includes(r.partition)||!Array.isArray(r.related_group_ids)||r.related_group_ids.some(x=>typeof x!=="string"||!x)){issues.push("invalid split row");continue}
    if(loci.has(r.locus_id))issues.push("duplicate locus "+r.locus_id);loci.add(r.locus_id);
    for(const g of new Set([r.group_id,...r.related_group_ids])){
      if(assign.has(g)&&assign.get(g)!==r.partition)issues.push("cross-partition group "+g);
      assign.set(g,r.partition);
      if(r.partition==="FINAL"&&prior.get(g)!=="UNEXPOSED_VERIFIED")issues.push("FINAL exposure unverified "+g);
    }
  }
  if(options.requireFinal===true&&!rows.some(r=>r.partition==="FINAL"))issues.push("FINAL absent");
  return issues;
}

export function cacheInputs(m){
  const keys=["protocol_sha256","corpus_sha256","derived_sha256","normalization_sha256","split_sha256","exposure_sha256","model_sha256","code_sha256","config_sha256","environment_sha256","metric_sha256","cohort_sha256"];
  for(const k of keys)if(!isSha256(m[k]))throw Error("invalid "+k);
  if(!Number.isSafeInteger(m.seed))throw Error("invalid seed");
  return canonicalJSON(Object.fromEntries([...keys,"seed"].map(k=>[k,m[k]])));
}

export function sha256(bytes){ return createHash('sha256').update(bytes).digest('hex'); }
export function cacheKey(manifest){return sha256(cacheInputs(manifest));}
export function verifyCachedArtifact(manifest,record,bytes){return record.key===cacheKey(manifest)&&isSha256(record.artifact_sha256)&&record.artifact_sha256===sha256(bytes);}
