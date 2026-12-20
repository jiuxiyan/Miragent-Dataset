// Offline metadata and legal-control audit. No Cargo or untrusted samples run here.
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

function derive(read,sha,includeMaterials=false) {
  // All outputs are for evaluation staff. No candidate is approved by this routine.
  const require = (ok, id, reason) => {
    if (!ok) throw new Error(`${id}: ${reason}`);
  };
  const uniq = (rows, key = x => x.a_id) => {
    const m = new Map();
    for (const r of rows) {
      const k=key(r);
      require(k && !m.has(k), k, 'duplicate or empty identity');
      m.set(k,r);
    }
    return m;
  };
  const jsonl = path => read(path).trim().split(/\r?\n/).map(line=>JSON.parse(line));
  // Standard CSV, including embedded commas and CRLF in quoted fields.
  function csv(text) {
    const rows=[];
    let part='', row=[], quoted=false;
    text=text.replace(/^\uFEFF/,'');
    if (!text.endsWith('\n')) text+='\n';
    for (let i=0; i<text.length; i++) {
      const ch=text[i];
      if (ch==='"') {
        if (quoted && text[i+1]==='"') {part+='"'; i++;}
        else quoted=!quoted;
      } else if (!quoted && ch===',') { row.push(part); part=''; }
      else if (!quoted && ch==='\n') {
        row.push(part.replace(/\r$/,''));
        if (row.length>1 || row[0]) rows.push(row);
        part=''; row=[];
      } else part+=ch;
    }
    const keys=rows.shift();
    require(!quoted && new Set(keys).size===keys.length,'CSV','malformed header or quote');
    return rows.map(r=>{
      require(r.length===keys.length,'CSV','malformed row');
      return Object.fromEntries(keys.map((k,i)=>[k,r[i]]));
    });
  }
  const fmt = list => {
    const data=[Object.keys(list[0]),...list.map(r=>Object.values(r))];
    return data.map(row=>row.map(v=>/[",\r\n]/.test(String(v))?'"'+String(v).replaceAll('"','""')+'"':String(v)).join(',')+'\n').join('');
  };
  const byProject=r=>r.a_id+'/'+r.project;
  const base='evaluation/data/';
  const rec=name=>csv(read(base+'recovered/'+name+'.csv'));
  const env='evaluation/results/macos-arm64/';
  const cases=uniq(jsonl(base+'cases.jsonl')), hist=uniq(jsonl(base+'history.jsonl'));
  const status=uniq(rec('cases')), views=rec('project-views'), refs=uniq(rec('reference-archives'));
  const queue=uniq(rec('review-queue')), rules=uniq(jsonl('evaluation/adjudication/rules.jsonl'));
  const endpoints=uniq(csv(read(base+'endpoints.csv')));
  const corrections=uniq(rec('corrections'));
  const projects=uniq(jsonl(base+'projects.jsonl'),byProject);
  const pre=uniq(csv(read(env+'preflight.csv')),byProject);
  const rawSums=read('Miragent-A120/SHA256SUMS');
  require(sha(rawSums)==='a5188dba1b27c06817f5271f63263ba5db6187476fc773579e1e3f0afe219c4e',
          'A120','source inventory drift');
  const sums=new Map(rawSums.trimEnd().split('\n').map(s=>[s.slice(66),s.slice(0,64)]));
  const old=uniq([...jsonl(env+'controls.jsonl'),...jsonl(env+'extra-controls.jsonl')]);
  const newer=uniq(jsonl(env+'reference-controls.jsonl'));
  const snapshot=JSON.parse(read(base+'recovered/summary.json'));
  const groups=new Map(), matrix=[], decisions=[], paired=[];
  require(rec('scored').length===0 && snapshot.eligible===0,'snapshot','unexpected approval in intake snapshot');
  require(cases.size===120 && status.size===120 && refs.size===120 && endpoints.size===120 &&
          hist.size===120 && queue.size===49 && rules.size===53 && corrections.size===13,
          'snapshot','case cardinalities changed');
  require(old.size===15 && newer.size===15 && [...newer.keys()].every(k=>old.has(k)),
          'controls','unexpected pairs');
  uniq([...cases.values()],x=>x.case_id);
  uniq(views,x=>x.a_id+'/'+x.view_sha256);
  require(views.every(x=>cases.has(x.a_id)), 'views','unbound view');
  const materials='Miragent-Recovered-All-Materials/';
  const intake=[];
  let coverage, archives;
  if (includeMaterials) {
    const pinned=(path, expected)=>{
      const data=read(materials+path);
      require(sha(data)===expected, path, 'metadata snapshot mismatch');
      return data;
    };
    const report='inventory-and-report/Miragent-Recovery-';
    const volumes=JSON.parse(pinned('MATERIAL-VOLUME-SHA256.json',
        '1435ca6cc699ead55f997840e9463cae40f0dec484706c38ca8c55e44a50041a'));
    const meta=uniq(rec('volumes'), x=>x.name);
    coverage=uniq(csv(pinned(report+'Case-Coverage.csv',
        '104d00030b069f30fb88b916c5d7b859b28b51faf1de0814158ed675837415fb')),x=>x.case_id);
    archives=uniq(csv(pinned(report+'Archive-Index.csv',
        '24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a')),x=>x.artifact_id);
    require(snapshot.material_commit==='4cf91206a12f29b53aa310c979d95941fc4ae1e3' &&
      coverage.size===120 && volumes.length===19 && meta.size===19 && archives.size===431,
      'materials','scope mismatch');
    const members=new Set();
    for (const v of volumes) {
      const declared=meta.get(v.name);
      require(v.sha256===declared?.sha256 && v.bytes===+declared.bytes &&
              v.artifacts.length===+declared.originals,v.name,'volume ledger');
      for (const id of v.artifacts) {
        require(!members.has(id) && archives.get(id)?.delivery_volume===v.name,id,'volume mapping');
        members.add(id);
      }
    }
    require(members.size===archives.size,'materials','missing artifact');
  }
  const nodes=new Map();
  for (const [id,c] of cases) {
    const r=status.get(id), e=endpoints.get(id), ref=refs.get(id);
    require([r,e,ref].every(x=>x && x.case_id===c.case_id && x.crate===c.crate) &&
      r.version===c.version && e.version===c.version && r.track===c.track && r.split_group===c.split_group,
      id,'case identity');
    require(c.source_sha256===e.source_sha256 && c.source_sha256===sums.get(c.source_archive) &&
      e.reference_endpoint===ref.endpoint && ref.endpoint===c.reference_endpoint &&
      ref.sha256===e.reference_sha256 && (c.fixed_version||'')===ref.fixed_version &&
      ref.fixed_version===e.fixed_version && ref.origin===r.reference_archive,id,'endpoint mismatch');
    for (const identity of [c.source_sha256,c.repository,...c.fix_commits].filter(Boolean)) {
      if (!nodes.has(identity)) nodes.set(identity,c.split_group);
      require(nodes.get(identity)===c.split_group,id,'shared evidence in separate split groups');
    }
    if (!groups.has(c.split_group)) groups.set(c.split_group,[]);
    groups.get(c.split_group).push(id);
    require(r.eligible==='no' && r.target_pair_replay==='not_run',id,'intake is not scoring');
    const v=views.filter(x=>x.a_id===id);
    const oldCount=v.filter(x=>x.binding==='old').length;
    const refCount=v.filter(x=>x.binding==='reference').length;
    require(v.length===+r.project_views && oldCount===+r.old_views && refCount===+r.reference_views,
            id,'project view count');
    const n=k=>{require(/^\d+$/.test(r[k]),id,'bad count '+k);return Number(r[k]);};
    const different=n('distinct_from_entries'), overlap=n('overlaps_entry');
    require(n('functional_hashes')===different+overlap && overlap<=n('entry_hashes'),id,'test overlap');
    const corr=corrections.get(id);
    require(r.evidence_basis===(corr?.basis??'inventory') && (!!corr)===(r.reported_project==='False' && n('entry_hashes')>0),
            id,'correction lineage');
    if (includeMaterials) {
      const h=coverage.get(c.case_id), archive=archives.get(ref.artifact_id);
      require(h && h.catalog_id===id && h.crate_name===c.crate && h.snapshot_batch===c.snapshot_batch &&
        (h.vulnerable_version==='未记录'||h.vulnerable_version===c.version) &&
        (h.fixed_version==='未记录'||h.fixed_version===c.fixed_version),id,'archive case identity');
      require(h.original_cargo_project===r.reported_project && h.harness_entry===r.reported_entry,
              id,'recovery flags');
      require(ref.origin==='supplement' ? !ref.artifact_id : !!archive,id,'missing reference source');
      const added=corr && archives.get(corr.artifact_id);
      require(!corr || (added && corr.artifact_id!=='ART-0036'),id,'unapproved or missing correction');
      intake.push({a_id:id,case_id:c.case_id,source_batch:c.snapshot_batch,
        original_v1:c.harness_projects>0,reported_entry:h.harness_entry,reported_project:h.original_cargo_project,
        reported_diagnostic:h.miri_ub_report,reported_functional:h.functional_test,
        reported_reference_record:h.fixed_arm_raw_evidence,
        reconciled_entry:n('entry_hashes')>0,reconciled_project:v.length>0,reconciled_diagnostic:n('ub_log_hashes')>0,
        reconciled_functional:n('functional_hashes')>0,reconciled_reference_record:n('fixed_arm_hashes')>0,
        correction:r.evidence_basis,correction_id:corr?.artifact_id||'',
        correction_volume:added?.delivery_volume||'',reference_origin:ref.origin,
        reference_archive_id:ref.artifact_id,reference_volume:archive?.delivery_volume||''});
    }
    const inQueue=c.track==='runtime' && !!(n('entry_hashes') && v.length &&
      n('ub_log_hashes') && different && n('fixed_arm_hashes'));
    require(queue.has(id)===inQueue && (!inQueue || JSON.stringify(r)===JSON.stringify(queue.get(id))),
            id,'review queue mismatch');
    const q=rules.get(id);
    require(!!q===(inQueue||c.track==='compile'),id,'policy coverage');
    const a=old.get(id), b=newer.get(id);
    let control='not_run', assertion='uninspected', issue='';
    if (a) {
      const project=projects.get(byProject(a)), pf=pre.get(byProject(a));
      const source=`cases/${id}/harness-original/${a.project}/${b.source}`;
      require(project?.src_files.includes(b.source) && b.project===a.project && b.case_id===c.case_id &&
        b.version===c.version && b.reference_endpoint===ref.endpoint &&
        a.archive_sha256===e.source_sha256 && b.archive_sha256===e.source_sha256 &&
        b.reference_sha256===ref.sha256 && a.control_sha256===b.control_sha256 &&
        a.control_sha256===sums.get(source), id,'control identity');
      const src=read('Miragent-A120/'+source);
      require(sha(src)===a.control_sha256,id,'control bytes');
      require(pf?.resolved_target==='matched' && pf.typecheck==='passed' &&
        pf.lock_sha256===b.old_lock_sha256 && (!a.lock_sha256||a.lock_sha256===pf.lock_sha256),
        id,'baseline dependency binding');
      require(a.role==='legal_control_only' && b.role==='reference_legal_control_only' &&
        a.exit_code===0 && a.matched===true && a.stdout===b.baseline_stdout &&
        a.expected_stdout===b.expected_stdout && a.stdout.trim()===a.expected_stdout,
        id,'baseline control receipt');
      require(['rustc','cargo','miri'].every(k=>a.tools[k] && a.tools[k]===b.tools[k]) &&
        ['profile','seed','rustflags','miriflags'].every(k=>a[k]===b[k]) &&
        (!a.features || (JSON.stringify(a.features)===JSON.stringify(b.features) &&
          a.default_features===b.default_features)), id,'control environment drift');
      if (b.metadata_exit_code!==0) {
        require(Number.isInteger(b.metadata_exit_code) && b.check_exit_code===null &&
          b.exit_code===null && b.stdout===null,id,'unexpected execution after metadata failure');
        control='metadata_blocked';
      } else if (b.check_exit_code!==0) {
        require(Number.isInteger(b.check_exit_code) && b.exit_code===null && b.stdout===null,
                id,'unexpected execution after build failure');
        control='compile_failed';
      } else {
        require(b.exit_code===0 && b.stdout===a.stdout && b.commands.length===3 &&
          JSON.stringify(b.commands[2])===JSON.stringify(a.command),id,'control output/command mismatch');
        control='matched';
      }
      require(b.status===control && b.matched===(control==='matched'),id,'control status');
      const code=src.split('\n').map(l=>l.replace(/\/\/.*$/,'')).join('\n');
      assertion=/\bassert(?:_eq|_ne)?!\s*\(/.test(code)?'inline_assertion':'stdout_only';
      if (id==='A-065') issue='lossy_projection';
      if (id==='A-118') issue='error_discarded';
      if (id==='A-042') issue='safe_decode_only';
      if (id==='A-084') issue='single_thread_only';
      if (id==='A-008') issue='default_features_only';
      if (control==='metadata_blocked') issue='missing_dependency';
      if (control==='compile_failed') issue='legal_api_incompatible';
      paired.push({a_id:id,crate:c.crate,version:c.version,endpoint:ref.endpoint,
        project:a.project,source:b.source,control_sha256:a.control_sha256,
        old_lock_sha256:pf.lock_sha256,reference_lock_sha256:b.lock_sha256,
        old_exit:a.exit_code,metadata_exit:b.metadata_exit_code,build_exit:b.check_exit_code??'',
        reference_exit:b.exit_code??'',result:control,observation:assertion,limitation:issue,
        review_queue:inQueue});
    }
    require(control===r.reference_legal_control && r.old_legal_control===(a?'matched':'not_run'),
            id,'control index mismatch');
    const unresolved=[];
    if (!n('entry_hashes')) unresolved.push('missing_entry');
    if (!v.length) unresolved.push(r.recovery==='builder_record'?'builder_only':'missing_project');
    if (v.length && !oldCount) unresolved.push('old_view_unconfirmed');
    if (v.length && !refCount) unresolved.push('reference_view_unconfirmed');
    if (c.track==='runtime' && !n('ub_log_hashes')) unresolved.push('missing_ub_log');
    if (!different) unresolved.push('no_distinct_control');
    if (overlap) unresolved.push('exclude_overlapping_control');
    if (!n('fixed_arm_hashes')) unresolved.push('missing_reference_record');
    if (control!=='matched') unresolved.push('legal_pair_'+control);
    if (issue && control==='matched') unresolved.push(issue);
    if (c.track==='compile' && n('ub_log_hashes')) unresolved.push('audit_log_role');
    if (id==='A-053') unresolved.push('model_dependent_reference');
    if (id==='A-067') unresolved.push('side_effect_change');
    if (q?.reference_class==='review') unresolved.push('separate_scenarios');
    const focus=inQueue && control==='matched';
    const linkedBoth=['old','reference'].every(side=>v.some(x=>x.binding===side && x.lock_state==='linked'));
    const chosen=focus && linkedBoth && !overlap && assertion==='inline_assertion' && !issue;
    const tier=c.track==='compile'?'compile_review':chosen?'first_review':focus?'paired_review':
      inQueue?'evidence_review':'needs_materials';
    matrix.push({a_id:id,case_id:c.case_id,crate:c.crate,track:c.track,split_group:c.split_group,
      route:tier,corrected_by:r.evidence_basis,old_project_views:oldCount,reference_project_views:refCount,
      diagnostic_count:n('ub_log_hashes'),distinct_control_count:different,overlap_count:overlap,
      reference_evidence_count:n('fixed_arm_hashes'),legal_pair:control,review_flags:unresolved.join('|'),
      next_step:r.next_step,target_pair_replay:r.target_pair_replay,eligible:r.eligible});
    if (q) {
      const h=hist.get(id);
      require(h.catalog_line===c.catalog_line && h.reference_summary && q.check?.trim() &&
        ['normal','compile','handled_panic','review'].includes(q.reference_class) &&
        (q.reference_class==='compile')===c.reference_compile_rejection_confirmed,id,'reference rule');
      const codes=q.reference_class==='compile'?[...new Set(h.reference_summary.match(/E\d{4}(?!\d)/g)||[])]:[];
      decisions.push({a_id:id,case_id:c.case_id,split_group:c.split_group,track:c.track,
        source_sha256:c.source_sha256,reference_endpoint:ref.endpoint,reference_sha256:ref.sha256,
        history_line:c.catalog_line,reference_class:q.reference_class,historical_error_codes:codes,
        contract_change_reported:c.api_contract_change,legal_control_status:control,review_flags:unresolved,
        reviewer_check:q.check,decision:null,hidden_regression_verified:null,approved:false});
    }
  }
  require(groups.size===110 && paired.length===15 && decisions.length===53,'snapshot','coverage drift');
  const counts=key=>matrix.reduce((acc,r)=>{acc[r[key]]=(acc[r[key]]||0)+1;return acc;},{});
  const summary={cases:cases.size,groups:groups.size,routes:counts('route'),legal_pairs:counts('legal_pair'),
    historical_reference_classes:decisions.reduce((a,r)=>{const k=r.reference_class;a[k]=(a[k]||0)+1;return a;},{}),
    first_review:matrix.filter(x=>x.route==='first_review').map(x=>x.a_id),
    control_overlap:matrix.filter(x=>x.overlap_count>0).map(x=>x.a_id),
    no_other_control:matrix.filter(x=>x.overlap_count>0 && !x.distinct_control_count).map(x=>x.a_id),
    unconfirmed_old_views_in_queue:matrix.filter(x=>queue.has(x.a_id)&&!x.old_project_views).map(x=>x.a_id),
    reviewed_for_scoring:0,scored:0};
  return {...(includeMaterials?{'material-map.csv':fmt(intake)}:{}),'routing.csv':fmt(matrix),'controls.csv':fmt(paired),
    'review.jsonl':decisions.map(r=>JSON.stringify(r)+'\n').join(''),
    'summary.json':JSON.stringify(summary,null,2)+'\n'};
}

function selftest(derive,read,sha,withMaterials) {
  const expect=(ok,why)=>{if (!ok) throw Error(why);};
  const first=derive(read,sha,withMaterials);
  const overview=JSON.parse(first['summary.json']);
  expect(overview.first_review.join()==='A-062,A-074','first reviews');
  expect(overview.no_other_control.join()==='A-092,A-103,A-104','test overlap');
  expect(overview.unconfirmed_old_views_in_queue.join()==='A-059,A-073,A-081,A-115,A-117','binding holds');
  expect(overview.routes.compile_review===4&&overview.routes.evidence_review===41&&
         overview.routes.paired_review===6&&overview.routes.needs_materials===67,'routing');
  const reviews=first['review.jsonl'].trim().split('\n').map(s=>JSON.parse(s));
  expect(reviews.length===53 && reviews.every(x=>!x.approved && x.decision===null),'review state');
  const byID=id=>reviews.find(x=>x.a_id===id);
  expect(byID('A-082').track==='compile' && byID('A-082').review_flags.includes('audit_log_role'),'compile-track isolation');
  expect(byID('A-053').review_flags.includes('model_dependent_reference') &&
         byID('A-065').review_flags.includes('lossy_projection') &&
         byID('A-118').review_flags.includes('error_discarded'),'case exceptions');
  expect(byID('A-019').historical_error_codes.join()==='E0133' &&
         byID('A-076').historical_error_codes.length===0 &&
         byID('A-086').historical_error_codes.join()==='E0614,E0277','diagnostic vocabulary');
  expect(!byID('A-116').historical_error_codes.length,'setup failure mislabelled');
  let failedAsExpected=0;
  const reject=(path, mutate, reason)=>{
    const replacement=mutate(read(path));
    expect(replacement!==read(path), 'mutation had no effect: '+path);
    let message='';
    try {derive(p=>p===path?replacement:read(p),sha,withMaterials);}
    catch (e) {message=e.message;}
    expect(message.includes(reason),'did not fail for '+reason+' (got '+message+')');
    failedAsExpected++;
  };
  const ref='evaluation/results/macos-arm64/reference-controls.jsonl';
  const update=(id,v)=>text=>text.trim().split('\n').map(line=>{
    const item=JSON.parse(line);
    return item.a_id===id?JSON.stringify({...item,...v}):line;
  }).join('\n')+'\n';
  reject(ref,update('A-062',{control_sha256:'0'.repeat(64)}),'control identity');
  reject(ref,update('A-074',{stdout:'unexpected\n'}),'control output');
  reject(ref,update('A-019',{profile:'release'}),'environment drift');
  reject(ref,update('A-005',{exit_code:0}),'after build failure');
  reject(ref,update('A-020',{check_exit_code:0}),'after metadata failure');
  reject(ref,s=>s+s.trim().split('\n')[0]+'\n','duplicate');
  reject('evaluation/data/recovered/scored.csv',s=>s+'a,b,c,d,e,f\n','unexpected approval');
  reject('evaluation/data/cases.jsonl',update('A-062',{reference_endpoint:'0.0.0'}),'endpoint mismatch');
  reject('evaluation/adjudication/rules.jsonl',update('A-019',{reference_class:'normal'}),'reference rule');
  reject('Miragent-A120/cases/A-062/harness-original/project-01/src/bin/legal_control.rs',
         s=>s+'\n','control bytes');
  if (withMaterials) {
    reject('Miragent-Recovered-All-Materials/MATERIAL-VOLUME-SHA256.json',s=>s+' ',
          'metadata snapshot mismatch');
  }
  return {positive_checks:9, fault_injections:failedAsExpected};
}

const args=process.argv.slice(2);
const materialArg=args.indexOf('--materials');
if (materialArg>=0 && (!args[materialArg+1] || args[materialArg+1].startsWith('--'))) {
  throw Error('--materials requires the recovered metadata directory');
}
const here=dirname(fileURLToPath(import.meta.url));
const repo=resolve(here,'..');
const includeMaterials=materialArg>=0;
const prefix='Miragent-Recovered-All-Materials/';
const cache=new Map();
function read(name) {
  if (!cache.has(name)) {
    const isExternal=includeMaterials && name.startsWith(prefix);
    const root=isExternal ? resolve(args[materialArg+1]) : repo;
    const path=resolve(root,isExternal ? name.slice(prefix.length) : name);
    if (!path.startsWith(root+sep)) throw Error('Unexpected input path');
    cache.set(name,readFileSync(path,'utf8'));
  }
  return cache.get(name);
}
const sha=s=>createHash('sha256').update(s,'utf8').digest('hex');
const results=derive(read,sha,includeMaterials);
if (args.includes('--self-test')) console.log(selftest(derive,read,sha,includeMaterials));
for (const [file,text] of Object.entries(results)) {
  const name='evaluation/adjudication/'+file;
  if (args.includes('--write')) writeFileSync(resolve(repo,name),text);
  else if (read(name)!==text) throw Error('Stale generated file: '+name);
}
if (!includeMaterials) console.log('material-map.csv skipped: provide --materials to compare the three external indexes');
console.log(results['summary.json']);
